from unittest.mock import Mock, patch

import pytest

from battery_analysis.main.managers.analysis_runner import AnalysisRunner


class TestAnalysisRunner:
    def setup_method(self):
        self.main_window = Mock()
        self.runner = AnalysisRunner(self.main_window)

    def test_init(self):
        assert self.runner.main_window == self.main_window

    def test_run_analysis(self):
        self.main_window._get_controller.return_value.is_analysis_running = False
        self.main_window.table_manager = Mock()
        self.main_window.table_manager.save_table = Mock()
        self.main_window.ui_manager = Mock()
        self.main_window.ui_manager.init_widgetcolor = Mock()
        with patch.object(self.runner, "_preflight_recipe", return_value=(None, {})):
            self.runner.run_analysis()
        self.main_window.table_manager.save_table.assert_called_once()
        self.main_window.ui_manager.init_widgetcolor.assert_called_once()

    def test_running_task_ignores_start_without_overwriting_context(self):
        self.main_window._get_controller.return_value.is_analysis_running = True
        self.runner.run_analysis()
        self.main_window.table_manager.save_table.assert_not_called()
        self.main_window._get_controller.return_value.set_project_context.assert_not_called()

    def test_preflight_uses_shared_validation_without_sha_csv(self, tmp_path, monkeypatch):
        from tests.battery_analysis.e2e.test_headless_pipeline import job_for
        job = job_for(tmp_path)
        self.main_window.lineEdit_InputPath.text.return_value = job.input_path
        self.main_window.lineEdit_OutputPath.text.return_value = job.output_path
        monkeypatch.setattr(self.runner, "_prepare_test_info", lambda: job.test_info)
        files, decision = self.runner._preflight_recipe()
        assert len(files) == 2
        assert self.main_window.listCurrentLevel == [30, 26, 15, 6]
        assert decision["decision"] == "strict"

    def test_profile_conflict_is_error_not_confirmation(self, tmp_path, monkeypatch):
        from tests.battery_analysis.e2e.test_headless_pipeline import job_for
        job = job_for(tmp_path)
        profile = tmp_path / "wrong.xml"
        profile.write_text('<root><Step_Info><Step4><PulseData Count="1"><Pulse1 Value="-6"/></PulseData></Step4></Step_Info></root>')
        job.test_info.test_profile = str(profile)
        self.main_window.lineEdit_InputPath.text.return_value = job.input_path
        self.main_window.lineEdit_OutputPath.text.return_value = job.output_path
        monkeypatch.setattr(self.runner, "_prepare_test_info", lambda: job.test_info)
        with patch("PyQt6.QtWidgets.QMessageBox.question") as question:
            with pytest.raises(ValueError, match="profile conflicts"):
                self.runner._preflight_recipe()
            question.assert_not_called()
