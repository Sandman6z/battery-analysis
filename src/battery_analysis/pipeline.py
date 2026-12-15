"""Shared, UI-independent NDAX -> validated report job.

All inputs are snapshots. No user configuration, QApplication or dialog is needed.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import time
import uuid
import zipfile
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from battery_analysis.domain.battery_rule import analysis_capacity, nominal_capacity
from battery_analysis.domain.test_info import TestInfo


@dataclass
class AnalysisJob:
    input_path: str
    output_path: str
    test_info: TestInfo
    capacity_basis: str | None = None  # Legacy manifests only; cannot override the fixed policy.
    anomaly_policy: str = "reject"
    timeout_seconds: float = 600
    equipment_info: dict = field(default_factory=dict)
    standard_version: str = "v2.3+supplier-small-pouch"

    @classmethod
    def from_dict(cls, data):
        values = dict(data)
        values["test_info"] = TestInfo(**values["test_info"])
        return cls(**values)


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prepare_job(job: AnalysisJob, *, hash_inputs=True):
    """Validate explicit metadata against every recorded recipe, without side effects."""
    from battery_analysis.ndax.reader import profile_levels, recipe_levels, recipe_temperature
    from battery_analysis.utils.file_finder import scan_sorted_ndax
    from battery_analysis.utils.input_validator import parse_version
    from battery_analysis.utils.quality_requirements import (
        PDF_CUTOFF_VOLTAGES,
        PDF_HERMES_CUTOFF_VOLTAGES,
        build_expectations,
        qualification_applicability,
    )

    info = deepcopy(job.test_info)
    if job.standard_version != "v2.3+supplier-small-pouch":
        raise ValueError("Unsupported standard_version")
    if job.anomaly_policy not in {"reject", "report_incomplete"}:
        raise ValueError("anomaly_policy must be reject or report_incomplete")
    if not math.isfinite(job.timeout_seconds) or job.timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive and finite")
    for name in ("battery_type", "specification_type", "specification_method", "manufacturer", "tested_by", "reported_by", "temperature_value"):
        value = getattr(info, name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing test_info.{name}")
    for name in ("specification_type", "specification_method", "manufacturer", "batch_date_code"):
        if re.search(r'[<>:"/\\|?*\x00-\x1f]', str(getattr(info, name))):
            raise ValueError(f"Unsafe filename characters in {name}")
    nominal_capacity(info.datasheet_nominal_capacity, "datasheet_nominal_capacity")
    if job.capacity_basis not in {None, "datasheet", "calculation"}:
        raise ValueError("Invalid legacy capacity_basis")
    # Keep accepting old manifests, but their independent capacity/basis no longer overrides policy.
    info.calculation_nominal_capacity = str(analysis_capacity(info.battery_type, info.datasheet_nominal_capacity))
    # The recipe records a use-case class, not the actual environmental temperature.
    if ":" not in info.temperature_value:
        raise ValueError("Provide explicit temperature_value, e.g. Room Temperature:23 or Freezer Temperature:-20")
    temperature_class, number = info.temperature_value.rsplit(":", 1)
    if temperature_class not in {"Room Temperature", "Freezer Temperature"} or not math.isfinite(float(number)):
        raise ValueError("Invalid temperature_value")
    input_path, output_path = Path(job.input_path).resolve(), Path(job.output_path).resolve()
    if not input_path.is_dir():
        raise ValueError(f"Input directory does not exist: {input_path}")
    if output_path == input_path or output_path.is_relative_to(input_path):
        raise ValueError("Output directory must be outside the input directory")
    files = [str(Path(p).resolve()) for p in scan_sorted_ndax(str(input_path))]
    if not files:
        raise ValueError("Input directory has no NDAX files")
    levels = recipe_levels(files[0])
    for path in files:
        if recipe_levels(path) != levels:
            raise ValueError(f"Mixed NDAX pulse recipes: {Path(path).name}")
        if recipe_temperature(path) != temperature_class:
            raise ValueError(f"NDAX temperature conflicts with task: {Path(path).name}")
    if info.current_levels and list(info.current_levels) != levels:
        raise ValueError("Declared currents conflict with NDAX recipe")
    info.current_levels = levels
    if info.test_profile:
        if profile_levels(info.test_profile) != levels:
            raise ValueError("External test profile conflicts with NDAX recipe")
    expected_voltages = list(PDF_HERMES_CUTOFF_VOLTAGES if info.requirement_profile == "Hermes" else PDF_CUTOFF_VOLTAGES)
    if not info.voltage_levels:
        info.voltage_levels = expected_voltages
    else:
        info.voltage_levels = [float(v) for v in info.voltage_levels]
        if len(set(info.voltage_levels)) != len(info.voltage_levels) or not all(math.isfinite(v) and v > 0 for v in info.voltage_levels):
            raise ValueError("Invalid cutoff voltage levels")
        if not set(expected_voltages) <= set(info.voltage_levels):
            raise ValueError("Missing required cutoff voltage levels")
    if info.samples_qty and int(info.samples_qty) != len(files):
        raise ValueError("Declared sample count conflicts with input files")
    info.samples_qty = str(len(files))
    info.version = str(info.version or "1.0")
    parse_version(info.version)
    expectations = build_expectations(info)
    if not expectations:
        raise ValueError("No exact judgment requirements available for the task")
    missing = [exp.current_ma for exp in expectations if not any(abs(exp.current_ma - c) < 1e-6 for c in levels)]
    applicable, _ = qualification_applicability(info)
    if missing and applicable:
        raise ValueError(f"Required judgment currents absent from recipe: {missing}")
    info.required_usable_capacity = f"{expectations[0].threshold_mah:.12g}"
    hashes = {str(Path(path).relative_to(input_path)): _sha256(path) for path in files} if hash_inputs else {}
    return info, files, hashes


def validate_outputs(root, info, battery_info, expected_result):
    """Read the delivered contents, not just filename extensions or file sizes."""
    import openpyxl
    from docx import Document
    from PIL import Image
    root = Path(root)
    result_dir = root / (datetime.fromisoformat(str(battery_info[2][0])).strftime("%Y%m%d") + "_v" + info.version)
    workbooks = list(result_dir.glob("*.xlsx"))
    documents = list(root.glob("*.docx"))
    if len(workbooks) != 2 or len(documents) != 1:
        raise ValueError("Both Excel workbooks and exactly one Word report are required")
    texts = []
    for path in workbooks:
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() is not None:
                raise ValueError(f"Corrupt Excel file: {path.name}")
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            if not ({"overview", "result"} <= set(workbook.sheetnames) or {"word", "excel"} <= set(workbook.sheetnames)):
                raise ValueError(f"Missing Excel sheets: {path.name}")
            texts.append("\n".join(str(value) for sheet in workbook for row in sheet.values for value in row if value is not None))
        finally:
            workbook.close()
    document = Document(documents[0])
    word_text = "\n".join([p.text for p in document.paragraphs] + [cell.text for table in document.tables for row in table.rows for cell in row.cells])
    if info.specification_type not in word_text or expected_result not in word_text:
        raise ValueError("Word report metadata or verdict does not match computed result")
    if not any(expected_result in text for text in texts):
        raise ValueError("Excel verdict does not match computed result")
    for name in ("Info_Plot.json", "Info_Image.csv"):
        if not (result_dir / name).is_file() or not (result_dir / name).stat().st_size:
            raise ValueError(f"Missing analysis artifact: {name}")
    metadata = json.loads((result_dir / "Info_Plot.json").read_text(encoding="utf-8"))
    if not isinstance(metadata, dict):
        raise ValueError("Invalid plotting metadata")
    exports = [p for p in result_dir.glob("*.json") if p.name != "Info_Plot.json"]
    if len(exports) != 1:
        raise ValueError("Exactly one measurement JSON export is required")
    exported = json.loads(exports[0].read_text(encoding="utf-8"))
    if exported.get("batteryModel") != info.specification_type or len(exported.get("testRuns", [])) != len(battery_info[1]):
        raise ValueError("JSON export metadata or sample count differs")
    for prefix in ["Image_FilteredLoadVoltageOverCharge", "Image_UnfilteredLoadVoltageOverCharge"] + [f"Image_UseableCapacityOverCutoffVoltage{current}mALoad" for current in info.current_levels]:
        with Image.open(result_dir / (prefix + ".png")) as image:
            image.verify()
        import xml.etree.ElementTree as ET
        if not ET.parse(result_dir / (prefix + ".svg")).getroot().tag.endswith("svg"):
            raise ValueError(f"Invalid SVG: {prefix}")
    return result_dir, documents[0]


def run_job(
    job: AnalysisJob, *, progress_callback=None, decision_callback=None, run_id=None,
    desktop_layout=False,
):
    """Run one task and publish its reports after validation."""
    from battery_analysis.analysis.battery_analysis import BatteryAnalysis
    from battery_analysis.reports.statistics_utils import compute_list_cpt, compute_statistics
    from battery_analysis.utils.file_writer import write_all
    from battery_analysis.utils.report_coordinator import compute_report_content_base

    started = time.monotonic()
    run_id = run_id or uuid.uuid4().hex
    if not re.fullmatch(r"[0-9a-f]{32}", run_id):
        raise ValueError("Invalid internal run ID")
    def progress(value, message):
        if time.monotonic() - started > job.timeout_seconds:
            raise TimeoutError("Analysis task timed out")
        if progress_callback:
            progress_callback(value, message)
    info, files, hashes = prepare_job(job)
    progress(3, "Input validation complete")
    output = Path(job.output_path).resolve()
    output.mkdir(parents=True, exist_ok=True)
    staging = output / (".analysis-" + run_id)
    assert staging.parent == output
    staging.mkdir()
    profile_hash = _sha256(info.test_profile) if info.test_profile else None
    fingerprint = hashlib.sha256(json.dumps({"input": hashes, "info": asdict(info), "submitted_info": asdict(job.test_info), "equipment": job.equipment_info, "basis": job.capacity_basis, "anomaly_policy": job.anomaly_policy, "profile_hash": profile_hash, "standard": job.standard_version}, sort_keys=True).encode()).hexdigest()
    destination = output / ("run-" + fingerprint[:16] + "-v" + info.version)
    try:
        if not desktop_layout and destination.exists():
            raise FileExistsError(f"Identical task output already exists: {destination}")
        (staging / ("v" + info.version)).mkdir()
        def anomalies(items):
            if decision_callback is not None:
                return bool(decision_callback(items))
            if job.anomaly_policy == "reject":
                raise ValueError("Data-quality issues require review: " + json.dumps(items, ensure_ascii=False))
            return True
        analysis = BatteryAnalysis(str(Path(job.input_path).resolve()), str(staging), info, progress_callback=progress,
                                   decision_callback=anomalies, input_files=files)
        if analysis.UBA_GetErrorLog():
            raise ValueError(analysis.UBA_GetErrorLog())
        battery_info = analysis.UBA_GetBatteryInfo()
        date = datetime.fromisoformat(str(battery_info[2][0])).strftime("%Y%m%d")
        battery_info[3] = date
        result_dir = staging / (date + "_v" + info.version)
        (staging / ("v" + info.version)).rename(result_dir)
        progress(60, "Generating reports")
        write_all(str(staging), info, battery_info, job.equipment_info, str(result_dir), date)
        cpt = compute_list_cpt(battery_info[0], len(battery_info[1]), len(info.current_levels), len(info.voltage_levels))
        stats = compute_statistics(cpt, len(info.current_levels), len(info.voltage_levels))
        content = compute_report_content_base(info.current_levels, len(info.current_levels), info.voltage_levels, len(info.voltage_levels), info.to_list(), battery_info, str(result_dir / "sample.xlsx"), str(result_dir / "result.xlsx"), str(staging / "report.docx"), stats)
        progress(92, "Checking delivered report contents")
        result_dir, word_path = validate_outputs(staging, info, battery_info, content["strResult"])
        if {_name: _sha256(path) for _name, path in zip(hashes, files)} != hashes:
            raise ValueError("Input files changed while the analysis was running")
        if info.test_profile and _sha256(info.test_profile) != profile_hash:
            raise ValueError("External test profile changed while the analysis was running")
        from battery_analysis.utils.quality_requirements import (
            build_expectations,
            qualification_applicability,
        )
        applicable, applicability_reason = qualification_applicability(info)
        summary = dict(status="completed", run_id=run_id, qualification=content["strResult"], remarks=content["strRemarks"],
                       input_sha256=hashes, fingerprint=fingerprint, standard_version=job.standard_version,
                       profile_sha256=profile_hash, anomaly_policy=job.anomaly_policy, equipment_info=job.equipment_info,
                       qualification_applicable=applicable, applicability_reason=applicability_reason,
                       judgment_cells=[asdict(exp) for exp in build_expectations(info)] if applicable else [],
                       reference_judgment_cells=[asdict(exp) for exp in build_expectations(info)],
                       capacity_basis="Coin 600mAh -> 550mAh; otherwise datasheet", submitted_test_info=asdict(job.test_info),
                       resolved_test_info=asdict(info), warning_summary=getattr(analysis, "warning_summary", ""),
                       test_date=date, result_directory=result_dir.name, word_report=word_path.name)
        if desktop_layout:
            progress(99, "Publishing verified reports")
            result_path = output / result_dir.name
            published_word = output / word_path.name
            if result_path.exists():
                raise FileExistsError(f"Result directory already exists: {result_path}")
            # Exclusive creation protects existing reports, including concurrent runs.
            report = published_word.open("xb")
            try:
                with report, word_path.open("rb") as source:
                    shutil.copyfileobj(source, report)
                result_dir.rename(result_path)
            except OSError:
                published_word.unlink()
                raise
            return {**summary, "bundle_path": str(output), "result_path": str(result_path), "word_path": str(published_word)}
        (staging / "job-result.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        progress(99, "Publishing verified reports")
        staging.rename(destination)
        return {**summary, "bundle_path": str(destination), "result_path": str(destination / result_dir.name), "word_path": str(destination / word_path.name)}
    finally:
        if staging.exists():
            assert staging.parent.resolve() == output and staging.name == ".analysis-" + run_id
            shutil.rmtree(staging)
