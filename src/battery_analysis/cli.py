"""Run explicit JSON jobs without creating QApplication or opening dialogs."""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import multiprocessing
import queue
import shutil
import sys
import time
import uuid
from pathlib import Path


def _execute(job, run_id, results):
    from battery_analysis.pipeline import run_job
    try:
        # Third-party parsers may print; stdout remains a JSON-lines API in the parent.
        with contextlib.redirect_stdout(sys.stderr):
            results.put(run_job(job, run_id=run_id))
    except Exception as exc:
        results.put(dict(status="error", error_type=type(exc).__name__, message=str(exc)))


def execute_with_timeout(job):
    """A process boundary enforces timeouts even while a reader has no callbacks."""
    if not math.isfinite(job.timeout_seconds) or job.timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive and finite")
    context = multiprocessing.get_context("spawn")
    results = context.Queue()
    run_id = uuid.uuid4().hex
    process = context.Process(target=_execute, args=(job, run_id, results))
    process.start()
    deadline = time.monotonic() + job.timeout_seconds
    result = None
    while time.monotonic() < deadline:
        try:
            result = results.get(timeout=min(.1, max(.001, deadline - time.monotonic())))
            break
        except queue.Empty:
            if not process.is_alive():
                break
    if result is not None:
        process.join(5)
    timed_out = process.is_alive()
    if timed_out:
        process.terminate()
        process.join(5)
        if process.is_alive():
            process.kill()
            process.join(5)
    try:
        if result is not None:
            return result
        try:
            return results.get(timeout=1)
        except queue.Empty:
            # Publication is atomic: a completed bundle remains valid if the child
            # was terminated just before sending its completion notification.
            output = Path(job.output_path).resolve()
            for path in output.glob("run-*/job-result.json"):
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (ValueError, OSError):
                    continue
                if data.get("run_id") == run_id:
                    return {**data, "bundle_path": str(path.parent), "result_path": str(path.parent / data["result_directory"]), "word_path": str(path.parent / data["word_report"])}
            return dict(status="timeout" if timed_out else "error", error_type="TimeoutError" if timed_out else "WorkerExited", message="Task exceeded its timeout" if timed_out else f"Worker exited without a result ({process.exitcode})")
    finally:
        results.close()
        results.join_thread()
        # Only this invocation's private staging directory can be removed.
        output = Path(job.output_path).resolve()
        staging = output / (".analysis-" + run_id)
        if staging.exists():
            assert staging.parent.resolve() == output and staging.name == ".analysis-" + run_id
            if staging.is_symlink():
                staging.unlink()
            else:
                shutil.rmtree(staging)


def load_job(filename):
    from battery_analysis.pipeline import AnalysisJob
    path = Path(filename).resolve()
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    for key in ("input_path", "output_path"):
        value = Path(data[key])
        data[key] = str(value if value.is_absolute() else (path.parent / value).resolve())
    profile = data.get("test_info", {}).get("test_profile")
    if profile:
        value = Path(profile)
        data["test_info"]["test_profile"] = str(value if value.is_absolute() else (path.parent / value).resolve())
    return AnalysisJob.from_dict(data)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Analyze NDAX jobs and produce verified report bundles, without GUI interaction.")
    parser.add_argument("jobs", nargs="+", help="JSON task files; relative paths resolve against each task file")
    args = parser.parse_args(argv)
    code = 0
    for filename in args.jobs:
        try:
            result = execute_with_timeout(load_job(filename))
        except Exception as exc:
            result = dict(status="error", error_type=type(exc).__name__, message=str(exc))
        print(json.dumps({"job_file": str(Path(filename).resolve()), **result}, ensure_ascii=False), flush=True)
        if result["status"] != "completed":
            code = max(code, 124 if result["status"] == "timeout" else 1)
    return code


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
