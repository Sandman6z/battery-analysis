"""Exercise the real command-line process boundary, not mocked UI clicks."""
import json
import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from battery_analysis.pipeline import prepare_job
from tests.battery_analysis.e2e.test_headless_pipeline import job_for

ROOT = Path(__file__).resolve().parents[3]


def invoke(*jobs):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, "-m", "battery_analysis.cli", *map(str, jobs)], cwd=ROOT,
                          env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)


def test_real_cli_generates_verified_bundle_without_qapplication(tmp_path):
    job = job_for(tmp_path)
    data = asdict(job)
    data["input_path"], data["output_path"] = "input", "output"
    path = tmp_path / "job.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    process = invoke(path)
    assert process.returncode == 0, process.stderr
    result = json.loads(process.stdout)
    assert result["status"] == "completed"
    assert result["qualification"] == "Pass"
    assert Path(result["word_path"]).is_file()
    assert Path(result["result_path"]).is_dir()


def test_cli_timeout_cannot_wait_forever_for_reader_or_gui(tmp_path):
    job = job_for(tmp_path)
    job.timeout_seconds = .001
    path = tmp_path / "timeout.json"
    path.write_text(json.dumps(asdict(job)), encoding="utf-8")
    process = invoke(path)
    assert process.returncode == 124, process.stderr
    assert json.loads(process.stdout)["status"] == "timeout"
    assert not list(Path(job.output_path).glob(".analysis-*"))
    assert not list(Path(job.output_path).glob("run-*"))


def test_batch_reports_each_invalid_job_as_json_and_exits_nonzero(tmp_path):
    paths = [tmp_path / "bad.json", tmp_path / "also-bad.json"]
    for path in paths:
        path.write_text("{invalid", encoding="utf-8")
    process = invoke(*paths)
    assert process.returncode == 1
    rows = [json.loads(line) for line in process.stdout.splitlines()]
    assert len(rows) == 2 and all(row["status"] == "error" for row in rows)


def test_pouch_capacity_is_derived_without_user_basis_selection(tmp_path):
    job = job_for(tmp_path)
    job.test_info.datasheet_nominal_capacity = "320"
    job.test_info.calculation_nominal_capacity = "999"
    for legacy_basis in (None, "datasheet", "calculation"):
        job.capacity_basis = legacy_basis
        resolved, _, _ = prepare_job(job)
        assert resolved.calculation_nominal_capacity == "320"
        assert resolved.required_usable_capacity == "240"
