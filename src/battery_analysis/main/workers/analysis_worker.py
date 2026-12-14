"""Qt adapter around the same explicit job service used by the CLI."""
import logging
from copy import deepcopy

from battery_analysis.main.workers.task_runner import TaskCancelled, TaskRunner

logger = logging.getLogger("battery_analysis.analysis_worker")


class AnalysisWorker(TaskRunner):
    def __init__(self, signals=None):
        super().__init__(lambda: None, signals=signals)
        self.str_path = self.str_input_path = self.str_output_path = ""
        self.list_test_info = []
        self.b_thread_run = self.b_cancel_requested = False
        self.progress_value = 0
        self.str_error_battery = self.str_error_xlsx = self.str_test_date = ""
        self.profile_validation = {}
        self.equipment_info = {}
        self.delivered_report_path = self.delivered_result_dir = ""
        self.anomaly_policy = "reject"
        self.timeout_seconds = 600

    def set_info(self, str_path, str_input_path, str_output_path, test_info):
        self.str_path, self.str_input_path, self.str_output_path = str_path, str_input_path, str_output_path
        self.list_test_info = deepcopy(test_info)

    def request_cancel(self):
        self.b_cancel_requested = True
        self.cancel()

    def _emit_progress(self, value, status):
        self.progress_value = value
        if self.b_cancel_requested or self._cancelled:
            raise TaskCancelled
        self.signals.progress.emit(value, status)
        if self.b_cancel_requested or self._cancelled:
            raise TaskCancelled

    def run(self):
        from battery_analysis.domain.test_info import TestInfo
        from battery_analysis.pipeline import AnalysisJob, run_job
        self.b_thread_run = True
        self.str_error_battery = self.str_error_xlsx = ""
        try:
            self._emit_progress(0, "Preparing analysis...")
            self.signals.info.emit(True, 0, "status:run")
            info = self.list_test_info if isinstance(self.list_test_info, TestInfo) else TestInfo.from_list(self.list_test_info)
            result = run_job(AnalysisJob(
                self.str_input_path, self.str_output_path, info,
                capacity_basis="calculation", anomaly_policy=self.anomaly_policy,
                timeout_seconds=self.timeout_seconds, equipment_info=self.equipment_info,
            ), progress_callback=self._emit_progress)
            self.delivered_report_path, self.delivered_result_dir = result["word_path"], result["result_path"]
            self.str_test_date = result["test_date"]
            self.progress_value = 100
            self.signals.progress.emit(100, "Analysis complete!")
            self.signals.info.emit(False, 0, "status:success" + ("\n" + result["warning_summary"] if result["warning_summary"] else ""))
            self.signals.rename_path.emit(self.str_test_date)
            self.signals.analysis_succeeded.emit()
            self._start_visualizer()
        except TaskCancelled:
            self.signals.info.emit(False, 0, "status:cancelled")
        except Exception as exc:
            logger.exception("Analysis job failed")
            self.str_error_xlsx = str(exc)
            self.signals.info.emit(False, 2, self.str_error_xlsx)
        finally:
            self.b_thread_run = False
            self.signals.thread_end.emit()

    def _start_visualizer(self):
        if self.delivered_result_dir and not (self.b_cancel_requested or self._cancelled):
            self.signals.start_visualizer.emit()
