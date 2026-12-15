"""Real binary decoder -> statistics -> charts -> Excel/Word/JSON, no GUI clicks."""
import hashlib
import json
from pathlib import Path

import pytest

from battery_analysis.domain.test_info import TestInfo as Info
from battery_analysis.pipeline import AnalysisJob, run_job
from tests.fixtures.synthetic_ndax import write_synthetic_ndax


def job_for(tmp_path):
    source = tmp_path / 'input'
    for index in range(2):
        write_synthetic_ndax(source / f'synthetic-{index}.ndax')
    return AnalysisJob(str(source), str(tmp_path / 'output'), Info(
        battery_type='Pouch Cell', construction_method='Spiral Type',
        specification_type='SYNTHETIC300', specification_method='1S1P',
        manufacturer='SYNTHETIC', datasheet_nominal_capacity='300',
        calculation_nominal_capacity='300', temperature_value='Room Temperature:23',
        accelerated_aging='0', tested_by='Automated test', reported_by='Automated test',
        version='1.0',
    ))


def bundle_hashes(path):
    return {str(p.relative_to(path)): hashlib.sha256(p.read_bytes()).hexdigest() for p in path.rglob('*') if p.is_file()}


def test_real_binary_to_all_report_formats(tmp_path):
    job = job_for(tmp_path)
    job.test_info.calculation_nominal_capacity = "4000"  # Obsolete value cannot change the 300mAh band.
    result = run_job(job)
    assert result['status'] == 'completed'
    assert result['qualification'] == 'Pass'
    assert result['resolved_test_info']['current_levels'] == [30, 26, 15, 6]
    assert result['resolved_test_info']['required_usable_capacity'] == '225'
    root, reports = Path(result['bundle_path']), Path(result['result_path'])
    assert len(list(reports.glob('*.xlsx'))) == 2
    assert Path(result['word_path']).is_file()
    assert all(list(reports.glob('*' + ext)) for ext in ['.png', '.svg', '.json', '.csv'])
    saved = json.loads((root / 'job-result.json').read_text(encoding='utf-8'))
    assert saved['qualification'] == 'Pass'
    assert len(saved['input_sha256']) == 2


def test_corrupt_ndax_rejected_without_publishing(tmp_path):
    job = job_for(tmp_path)
    Path(job.input_path, 'synthetic-0.ndax').write_bytes(b'not a zip')
    with pytest.raises(ValueError):
        run_job(job)
    assert not list(Path(job.output_path).glob('run-*'))


def test_missing_required_pulse_rejected_without_waiting_for_gui(tmp_path):
    job = job_for(tmp_path)
    for path in Path(job.input_path).glob('*.ndax'):
        write_synthetic_ndax(path, omit_measured=(30,))
    with pytest.raises(ValueError):
        run_job(job)
    assert not list(Path(job.output_path).glob('run-*'))
    assert not list(Path(job.output_path).glob('.analysis-*'))


def test_identical_job_is_not_overwritten(tmp_path):
    job = job_for(tmp_path)
    result = run_job(job)
    root = Path(result['bundle_path'])
    before = bundle_hashes(root)
    with pytest.raises(FileExistsError):
        run_job(job)
    assert bundle_hashes(root) == before
    assert not list(Path(job.output_path).glob('.analysis-*'))


def test_output_validation_failure_preserves_previous_bundle(tmp_path, monkeypatch):
    job = job_for(tmp_path)
    previous = run_job(job)
    root = Path(previous['bundle_path'])
    before = bundle_hashes(root)
    job.test_info.version = '2.0'
    def fail(*args, **kwargs):
        raise ValueError('deliberate output validation failure')
    monkeypatch.setattr('battery_analysis.pipeline.validate_outputs', fail)
    with pytest.raises(ValueError, match='deliberate'):
        run_job(job)
    assert bundle_hashes(root) == before
    assert len(list(Path(job.output_path).glob('run-*'))) == 1
    assert not list(Path(job.output_path).glob('.analysis-*'))


@pytest.mark.parametrize("scenario", ["aged", "partial"])
def test_report_verdict_for_nonreference_or_partial_samples(tmp_path, scenario):
    job = job_for(tmp_path)
    if scenario == "aged":
        job.test_info.accelerated_aging = "1"
        expected = "NotApplicable"
    else:
        write_synthetic_ndax(Path(job.input_path) / 'synthetic-0.ndax', omit_measured=(30,))
        job.anomaly_policy = "report_incomplete"
        expected = "Incomplete"
    result = run_job(job)
    assert result['qualification'] == expected
    assert result['qualification_applicable'] == (scenario != "aged")
    if scenario == "aged":
        assert result['judgment_cells'] == []
        assert result['reference_judgment_cells']


def test_desktop_reports_use_original_date_and_version_layout(tmp_path):
    job = job_for(tmp_path)
    output = Path(job.output_path)
    result = run_job(job, desktop_layout=True)
    expected = output / f"{result['test_date']}_v1.0"
    assert Path(result["result_path"]) == expected
    assert len(list(expected.glob("*.xlsx"))) == 2
    assert Path(result["word_path"]).parent == output
    assert Path(result["word_path"]).name.endswith("_v1.0.docx")
    assert set(output.iterdir()) == {expected, Path(result["word_path"])}
