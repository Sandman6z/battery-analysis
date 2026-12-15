"""
测试数据处理器模块的功能
"""

import zipfile
from unittest.mock import MagicMock, Mock, patch

from battery_analysis.main.business_logic.data_processor import DataProcessor


class TestDataProcessor:
    """测试数据处理器类"""

    def setup_method(self):
        """设置测试环境"""
        # 创建模拟的主窗口对象
        self.mock_main_window = Mock()

        # 设置模拟的UI控件
        self.mock_main_window.lineEdit_InputPath = Mock()
        self.mock_main_window.statusBar_BatteryAnalysis = Mock()
        self.mock_main_window.comboBox_BatteryType = Mock()
        self.mock_main_window.comboBox_Specification_Type = Mock()
        self.mock_main_window.comboBox_Specification_Method = Mock()
        self.mock_main_window.comboBox_Manufacturer = Mock()
        self.mock_main_window.lineEdit_BatchDateCode = Mock()
        self.mock_main_window.lineEdit_SamplesQty = Mock()
        self.mock_main_window.lineEdit_DatasheetNominalCapacity = Mock()
        self.mock_main_window.lineEdit_CalculationNominalCapacity = Mock()
        self.mock_main_window.comboBox_ConstructionMethod = Mock()

        # 设置模拟方法
        self.mock_main_window.get_config = Mock(return_value=[])
        self.mock_main_window.check_specification = Mock()

        # 创建数据处理器实例
        self.processor = DataProcessor(self.mock_main_window)

    def test__set_specification_type(self):
        """测试设置规格类型的方法"""
        from battery_analysis.main.business_logic.filename_parser import set_specification_type

        # 设置模拟的comboBox_Specification_Type
        mock_combo = Mock()
        mock_combo.count.return_value = 3
        mock_combo.itemText.side_effect = lambda i: ["Capacity", "Voltage", "Resistance"][i]

        # 调用方法
        filename = "Test_Capacity_1C.xlsx"
        all_spec_types = ["Capacity", "Voltage", "Resistance"]
        set_specification_type(filename, all_spec_types, mock_combo)

        # 验证结果
        mock_combo.setCurrentIndex.assert_called_once_with(0)

    def test__extract_batch_date_code(self):
        """测试提取批次日期代码的方法"""
        from battery_analysis.main.business_logic.filename_parser import extract_batch_date_code

        # 调用方法（注意：正则表达式期望DC后面有逗号）
        filename = "Test_Battery_DC20240101,.xlsx"
        extract_batch_date_code(filename, self.mock_main_window.lineEdit_BatchDateCode)

        # 验证结果
        self.mock_main_window.lineEdit_BatchDateCode.setText.assert_called_once_with("20240101")

    def test__extract_pulse_current(self):
        """测试提取脉冲电流的方法"""
        from battery_analysis.main.business_logic.filename_parser import extract_pulse_current

        # 调用方法（正则预期匹配格式为 "(100-200mA)" 无闭括号在mA前）
        filename = "Test_Battery_(100-200)mA.xlsx"
        result = extract_pulse_current(filename)

        # 验证结果
        assert result == []

    def test__extract_cc_current(self):
        """测试提取恒流电流的方法"""
        from battery_analysis.main.business_logic.filename_parser import extract_cc_current

        # 调用方法
        filename = "Test_Battery_(100-200)mA,50mA,1000mAh).xlsx"
        result = extract_cc_current(filename)

        # 验证结果
        assert result == "50"

    def test_get_xlsxinfo_invalid_directory(self):
        """测试获取Excel文件信息时目录无效的情况"""
        # 设置模拟返回值
        self.mock_main_window.lineEdit_InputPath.text.return_value = "non_existent_directory"
        self.processor._task_manager = MagicMock()

        # 模拟FileValidator
        with patch("battery_analysis.utils.file_validator.FileValidator") as mock_file_validator:
            mock_validator_instance = Mock()
            mock_validator_instance.validate_input_directory.return_value = (
                False,
                "Directory not found",
            )
            mock_file_validator.return_value = mock_validator_instance

            # 调用方法
            self.processor.get_xlsxinfo()

            # 验证结果
            self.mock_main_window.statusBar_BatteryAnalysis.showMessage.assert_called()
            # 无效路径也推进代次并取消在途任务，防旧结果误接受（对齐 version_manager else 分支）
            assert self.processor._scan_generation == 1
            self.processor._task_manager.cancel_all.assert_called_once()

    def test_stale_result_after_invalid_dir_is_discarded(self):
        """无效路径早退推进代次并取消在途任务：旧代次 process 结果被丢弃"""
        self.mock_main_window.lineEdit_InputPath.text.return_value = "non_existent_directory"
        self.processor._scan_generation = 1  # gen 1 process 任务在途
        self.processor._task_manager = MagicMock()
        with patch("battery_analysis.utils.file_validator.FileValidator") as mock_file_validator:
            mock_validator_instance = Mock()
            mock_validator_instance.validate_input_directory.return_value = (
                False,
                "Directory not found",
            )
            mock_file_validator.return_value = mock_validator_instance
            self.processor.get_xlsxinfo()
        # 无效路径 → 推进到 gen 2 并取消在途任务（对齐 version_manager else 分支）
        assert self.processor._scan_generation == 2
        self.processor._task_manager.cancel_all.assert_called_once()
        # 旧代次（gen 1）process 结果此刻到达 → 守卫丢弃，不更新 UI 不解析首个文件
        with (
            patch.object(self.processor, "_update_ui_with_excel_info") as mock_ui,
            patch.object(self.processor, "_process_first_excel_file") as mock_first,
        ):
            self.processor._on_excel_files_processed(
                (["a.xlsx"], [{"filename": "a.xlsx"}], []), generation=1
            )
        mock_ui.assert_not_called()
        mock_first.assert_not_called()

    def test_get_xlsxinfo_valid_dir_cancels_inflight_tasks(self):
        """有效目录 → 先取消在途后台任务，避免旧目录结果误应用到新路径 UI"""
        self.mock_main_window.lineEdit_InputPath.text.return_value = "/fake/dir"
        self.processor._task_manager = MagicMock()
        with patch("battery_analysis.utils.file_validator.FileValidator") as mock_file_validator:
            mock_validator_instance = Mock()
            mock_validator_instance.validate_input_directory.return_value = (True, "ok")
            mock_file_validator.return_value = mock_validator_instance
            self.processor.get_xlsxinfo()
        self.processor._task_manager.cancel_all.assert_called_once()

    def test_get_xlsxinfo_valid_dir_advances_generation_before_dispatch(self):
        """有效路径请求时即推进 generation：切换路径后旧代次已入队结果被丢弃"""
        self.processor._task_manager = MagicMock()
        # 第一次请求（dirA）→ 请求时推进到 gen 1
        self.mock_main_window.lineEdit_InputPath.text.return_value = "/dir/a"
        with patch("battery_analysis.utils.file_validator.FileValidator") as mock_file_validator:
            mock_validator_instance = Mock()
            mock_validator_instance.validate_input_directory.return_value = (True, "ok")
            mock_file_validator.return_value = mock_validator_instance
            self.processor.get_xlsxinfo()
        assert self.processor._scan_generation == 1

        # 用户切到 dirB → 第二次请求再次推进 gen 到 2
        self.mock_main_window.lineEdit_InputPath.text.return_value = "/dir/b"
        with patch("battery_analysis.utils.file_validator.FileValidator") as mock_file_validator:
            mock_validator_instance = Mock()
            mock_validator_instance.validate_input_directory.return_value = (True, "ok")
            mock_file_validator.return_value = mock_validator_instance
            self.processor.get_xlsxinfo()
        assert self.processor._scan_generation == 2

        # dirA 的 process 结果（gen=1）此刻才被派发（信号已入队，cancel_all 无法撤销）
        # → 守卫 1 != 2 丢弃，不更新 UI 不解析首个文件
        with (
            patch.object(self.processor, "_update_ui_with_excel_info") as mock_ui,
            patch.object(self.processor, "_process_first_excel_file") as mock_first,
        ):
            self.processor._on_excel_files_processed(
                (["a.xlsx"], [{"filename": "a.xlsx"}], []), generation=1
            )
        mock_ui.assert_not_called()
        mock_first.assert_not_called()

    def test_on_scan_finished_dispatches_background_processing(self):
        """扫描完成 → TaskRunner 派发后台处理，主线程不阻塞"""
        self.mock_main_window.lineEdit_InputPath.text.return_value = "/fake/dir"
        self.processor._scan_generation = 1  # get_xlsxinfo 请求时已推进到 gen 1
        with patch.object(self.processor, "_run_async") as mock_run:
            self.processor._on_scan_finished(["a.xlsx", "b.xlsx"])
        mock_run.assert_called_once()
        task_func, on_finished, on_error, input_dir, excel_files = mock_run.call_args[0]
        assert task_func == self.processor._process_excel_files_task
        assert input_dir == "/fake/dir"
        assert excel_files == ["a.xlsx", "b.xlsx"]
        # _on_scan_finished 不再自增：仅捕获 get_xlsxinfo 已推进的当前值
        assert self.processor._scan_generation == 1
        # 回调是 closure：验证转发到同名方法并携带代次
        result = (["a.xlsx"], [{"filename": "a.xlsx"}], [])
        with patch.object(self.processor, "_on_excel_files_processed") as mock_processed:
            on_finished(result)
        mock_processed.assert_called_once_with(result, 1)
        with patch.object(self.processor, "_on_excel_files_process_error") as mock_error:
            on_error("boom")
        mock_error.assert_called_once_with("boom", 1)

    def test_on_scan_finished_empty_files_no_background(self):
        """无文件 → 走 _handle_no_excel_files，不派发后台任务"""
        with (
            patch.object(self.processor, "_handle_no_excel_files") as mock_handle,
            patch.object(self.processor, "_run_async") as mock_run,
        ):
            self.processor._on_scan_finished([])
        mock_handle.assert_called_once()
        mock_run.assert_not_called()

    def test_process_excel_files_task_returns_data_and_errors(self, tmp_path):
        """后台任务只读文件：返回 (excel_files, excel_data, error_files)，不碰 UI

        文件名须通过 validate_excel_filename（含 DC / mA / 逗号 / 温度），
        否则文件在内容校验前就被拒绝，无法测到读取路径。
        """
        valid = tmp_path / "channel1.ndax"
        with zipfile.ZipFile(valid, "w") as archive:
            archive.writestr("Step.xml", '<root><Step_Info><Step4><PulseData Count="1"><Pulse1 Value="-30"/></PulseData></Step4></Step_Info></root>')
            archive.writestr("TestInfo.xml", '<root><TestInfo StepName="room.xml"/></root>')
        invalid = tmp_path / "channel2.ndax"
        invalid.write_bytes(b"not a real ndax")
        result = self.processor._process_excel_files_task(
            str(tmp_path), ["channel1.ndax", "channel2.ndax"]
        )
        files, data, errors = result
        assert files == ["channel1.ndax", "channel2.ndax"]
        assert data == [{"filename": "channel1.ndax", "current_levels": [30.0], "temperature": "Room Temperature"}]
        assert len(errors) == 1
        assert errors[0][0] == "channel2.ndax"

    def test_on_excel_files_processed_success(self):
        """处理成功 → 更新 UI + 解析首个文件 + 重连规格信号"""
        self.processor._scan_generation = 5
        excel_files = ["a.xlsx"]
        excel_data = [{"filename": "a.xlsx", "temperature": "Room Temperature"}]
        with (
            patch.object(self.processor, "_update_ui_with_excel_info") as mock_ui,
            patch.object(self.processor, "_process_first_excel_file") as mock_first,
            patch.object(self.processor, "_reconnect_specification_signals") as mock_reconnect,
        ):
            self.processor._on_excel_files_processed((excel_files, excel_data, []), generation=5)
        mock_ui.assert_called_once_with(excel_files, excel_data)
        mock_first.assert_called_once_with("a.xlsx")
        mock_reconnect.assert_called_once()

    def test_on_excel_files_processed_no_valid_data_sets_error(self):
        """隔离 not excel_data 分支（无有效文件）→ 设置错误提示，不进入成功流程

        注：(['a.xlsx'], [], []) 是 _process_excel_files_task 不可能返回的组合
        （非空 excel_files 时每文件必进一个桶），此处仅用于隔离 not excel_data 分支。
        """
        self.processor._scan_generation = 5
        self.mock_main_window.checker_input_xlsx = Mock()
        with patch.object(self.processor, "_update_ui_with_excel_info") as mock_ui:
            self.processor._on_excel_files_processed((["a.xlsx"], [], []), generation=5)
        mock_ui.assert_not_called()
        self.mock_main_window.checker_input_xlsx.set_error.assert_called()
        self.mock_main_window.statusBar_BatteryAnalysis.showMessage.assert_called()

    def test_on_excel_files_processed_shows_error_in_checker_not_dialog(self):
        """存在错误文件 → 只在状态栏/checker 显示，不弹 QMessageBox（c0227fa 刻意移除弹窗）"""
        from battery_analysis.main.business_logic import data_processor as dp

        self.processor._scan_generation = 5
        self.mock_main_window.checker_input_xlsx = Mock()
        # excel_data 需非空：否则会落入 `if not excel_data` 通用分支覆盖 set_error
        valid_entry = {"filename": "b.xlsx", "temperature": "Room Temperature"}
        with (
            patch.object(dp, "show_countdown_notice") as mock_notice,
            patch.object(self.processor, "_process_first_excel_file"),
            patch.object(self.processor, "_reconnect_specification_signals"),
        ):
            self.processor._on_excel_files_processed(
                (["a.xlsx"], [valid_entry], [("a.xlsx", "bad format")]), generation=5
            )
        mock_notice.assert_not_called()
        err = self.mock_main_window.checker_input_xlsx.set_error.call_args[0][0]
        assert "a.xlsx" in err and "bad format" in err
        self.mock_main_window.statusBar_BatteryAnalysis.showMessage.assert_called()

    def test_stale_generation_result_is_discarded(self):
        """旧代次结果被丢弃（守卫拦截，UI 零访问）"""
        dp = DataProcessor()
        dp.main_window = MagicMock()
        dp._scan_generation = 5
        # 旧代次：守卫在触碰 main_window 之前 return——若守卫失效，
        # _update_ui_with_excel_info 会 setText lineEdit_SamplesQty，断言即失败。
        dp._on_excel_files_processed((["a.xlsx"], [{"filename": "a.xlsx"}], []), generation=4)
        dp.main_window.lineEdit_SamplesQty.assert_not_called()

    def test_on_excel_files_processed_discards_stale_result(self):
        """旧代次 → 丢弃解析结果，不更新 UI 不解析首个文件"""
        self.processor._scan_generation = 5
        with (
            patch.object(self.processor, "_update_ui_with_excel_info") as mock_ui,
            patch.object(self.processor, "_process_first_excel_file") as mock_first,
            patch.object(self.processor, "_reconnect_specification_signals") as mock_reconnect,
        ):
            self.processor._on_excel_files_processed(
                (["a.xlsx"], [{"filename": "a.xlsx"}], []), generation=4
            )
        mock_ui.assert_not_called()
        mock_first.assert_not_called()
        mock_reconnect.assert_not_called()

    def test_on_excel_files_process_error_discards_stale_result(self):
        """旧代次 → 错误兜底同样丢弃"""
        self.processor._scan_generation = 5
        with patch.object(self.processor.logger, "error") as mock_log:
            self.processor._on_excel_files_process_error("boom", generation=4)
        mock_log.assert_not_called()

    def test_on_excel_files_process_error_sets_ui_and_reconnects(self):
        """后台任务异常 → 记录日志 + checker/状态栏报错 + 重连规格信号"""
        self.processor._scan_generation = 5
        self.mock_main_window.checker_input_xlsx = Mock()
        with (
            patch.object(self.processor, "_reconnect_specification_signals") as mock_reconnect,
            patch.object(self.processor.logger, "error") as mock_log,
        ):
            self.processor._on_excel_files_process_error("boom", generation=5)
        mock_log.assert_called_once()
        self.mock_main_window.checker_input_xlsx.set_error.assert_called()
        self.mock_main_window.statusBar_BatteryAnalysis.showMessage.assert_called()
        mock_reconnect.assert_called_once()

    def test_on_excel_files_processed_mixed_valid_and_invalid(self):
        """部分成功部分失败 → 错误进 checker/状态栏（不弹框），仍用有效文件更新 UI"""
        from battery_analysis.main.business_logic import data_processor as dp

        self.processor._scan_generation = 5
        self.mock_main_window.checker_input_xlsx = Mock()
        with (
            patch.object(dp, "show_countdown_notice") as mock_notice,
            patch.object(self.processor, "_update_ui_with_excel_info") as mock_ui,
            patch.object(self.processor, "_process_first_excel_file") as mock_first,
            patch.object(self.processor, "_reconnect_specification_signals") as mock_reconnect,
        ):
            self.processor._on_excel_files_processed(
                (["a.xlsx", "b.xlsx"], [{"filename": "a.xlsx", "temperature": "Room Temperature"}], [("b.xlsx", "bad")]), generation=5
            )
        mock_notice.assert_not_called()
        self.mock_main_window.checker_input_xlsx.set_error.assert_called()
        mock_ui.assert_called_once_with(["a.xlsx", "b.xlsx"], [{"filename": "a.xlsx", "temperature": "Room Temperature"}])
        mock_first.assert_called_once_with("a.xlsx")  # Fix 4 生效后是 excel_data[0]['filename']
        mock_reconnect.assert_called_once()


class TestLookupPulseCurrentsFromTable:
    """_lookup_pulse_currents_from_table 容量查表兜底（BatteryQualityRequirements_v2.3 §7.1.1）"""

    RULES = ['CR2450/1S1P/600/550/380/1.0/Coin Cell/Standard', 'CP305050/1S1P/2000/2000/80%/1.0/Pouch Cell/Standard']

    def setup_method(self):
        self.mock_main_window = Mock()
        self.mock_main_window.comboBox_Specification_Type = Mock()
        self.mock_main_window.comboBox_Specification_Method = Mock()
        self.mock_main_window.config_manager = Mock()
        self.processor = DataProcessor(self.mock_main_window)
        self.mock_main_window.comboBox_Specification_Type.currentText.return_value = "CR2450"
        self.mock_main_window.comboBox_Specification_Method.currentText.return_value = "1S1P"
        self.mock_main_window.config_manager.get_config.return_value = self.RULES

    def test_coin_standard(self):
        result = self.processor._lookup_pulse_currents_from_table("Test_Battery.xlsx")
        assert result == [30, 26, 15, 6]

    def test_coin_freezer_single_cell(self):
        result = self.processor._lookup_pulse_currents_from_table("Test_Freezer.xlsx")
        assert result == [15, 13, 7.5, 3]

    def test_coin_freezer_1s2p_uses_standard(self):
        self.mock_main_window.comboBox_Specification_Method.currentText.return_value = "1S2P"
        self.mock_main_window.config_manager.get_config.return_value = [*self.RULES, 'CR2450/1S2P/600/550/380/1/Coin Cell/Standard']
        result = self.processor._lookup_pulse_currents_from_table("Test_Freezer.xlsx")
        assert result == [30, 26, 15, 6]

    def test_pouch_capacity_band(self):
        self.mock_main_window.comboBox_Specification_Type.currentText.return_value = "CP305050"
        result = self.processor._lookup_pulse_currents_from_table("Test.xlsx")
        assert result == [100, 60, 30, 15, 6]

    def test_error_returns_empty(self):
        self.mock_main_window.config_manager.get_config.side_effect = Exception("boom")
        assert self.processor._lookup_pulse_currents_from_table("Test.xlsx") == []


class TestProcessFirstExcelFilePulse:
    """_process_first_excel_file 脉冲电流：文件名优先，查表兜底，写回正确配置键"""

    RULES = ['CR2450/1S1P/600/550/380/1.0/Coin Cell/Standard']

    def setup_method(self):
        self.mock_main_window = Mock()
        for name in (
            "comboBox_ConstructionMethod",
            "comboBox_Specification_Type",
            "comboBox_Specification_Method",
            "comboBox_Manufacturer",
        ):
            combo = Mock()
            combo.count.return_value = 0
            setattr(self.mock_main_window, name, combo)
        self.mock_main_window.lineEdit_BatchDateCode = Mock()
        self.mock_main_window.config_manager = Mock()
        self.mock_cs = Mock()
        self.mock_main_window._get_service.return_value = self.mock_cs

        def get_config(key):
            return {
                "BatteryConfig/SpecificationTypeCoinCell": ["CR2450"],
                "BatteryConfig/SpecificationTypePouchCell": [],
                "BatteryConfig/SpecificationMethod": ["1S1P"],
                "BatteryConfig/Rules": self.RULES,
            }.get(key, [])

        self.mock_main_window.config_manager.get_config.side_effect = get_config
        self.mock_main_window.comboBox_Specification_Type.currentText.return_value = "CR2450"
        self.mock_main_window.comboBox_Specification_Method.currentText.return_value = "1S1P"
        self.processor = DataProcessor(self.mock_main_window)

    def test_recipe_levels_override_filename_without_persisting_config(self):
        self.mock_main_window.lineEdit_InputPath.text.return_value = "1_ndax"
        with patch("battery_analysis.ndax.reader.recipe_levels", return_value=[15, 13, 7.5, 3]) as recipe:
            self.processor._process_first_excel_file("Test_CR2450_(30-26-15-6mA).ndax")
        assert recipe.call_args.args[0].endswith("Test_CR2450_(30-26-15-6mA).ndax")
        assert self.mock_main_window.listCurrentLevel == [15, 13, 7.5, 3]
        self.mock_cs.set_config_value.assert_not_called()


class TestSpecMethodDefault1S1P:
    """文件名未提到规格方法时默认 1S1P + 确认提示（用户需求 m00254）"""

    def setup_method(self):
        self.mock_main_window = Mock()
        for name in (
            "comboBox_ConstructionMethod",
            "comboBox_Specification_Type",
            "comboBox_Specification_Method",
            "comboBox_Manufacturer",
        ):
            combo = Mock()
            combo.count.return_value = 0
            setattr(self.mock_main_window, name, combo)
        models = self.mock_main_window.comboBox_Specification_Type
        models.count.return_value = 2
        models.itemText.side_effect = ["CR2450", "CP5022121"].__getitem__
        self.mock_main_window.lineEdit_BatchDateCode = Mock()
        self.mock_main_window.config_manager = Mock()
        self.mock_cs = Mock()
        self.mock_main_window._get_service.return_value = self.mock_cs

        def get_config(key):
            return {
                "BatteryConfig/SpecificationTypeCoinCell": ["CR2450"],
                "BatteryConfig/SpecificationTypePouchCell": ["CP5022121"],
                "BatteryConfig/SpecificationMethod": ["1S1P", "1S2P"],
                "BatteryConfig/Rules": ['CP5022121/1S1P/3500/3500/85%/10/Pouch Cell/Standard'],
            }.get(key, [])

        self.mock_main_window.config_manager.get_config.side_effect = get_config
        self.processor = DataProcessor(self.mock_main_window)
        self.mock_main_window.lineEdit_InputPath.text.return_value = "1_ndax"
        self.recipe_patch = patch("battery_analysis.ndax.reader.recipe_levels", return_value=[30, 26, 15, 6])
        self.recipe_patch.start()

    def teardown_method(self):
        self.recipe_patch.stop()

    def test_project_model_used_when_ndax_name_only_has_channel(self):
        self.mock_main_window.lineEdit_InputPath.text.return_value = (
            "D:/tests/BTS83_CP5022121_DC2608/1_ndax"
        )
        self.processor._process_first_excel_file("83-1-1.ndax")
        assert self.processor._spec_missing_rules is False
        self.mock_main_window.comboBox_Specification_Type.setCurrentIndex.assert_called_with(1)

    def test_filename_model_takes_priority_over_project(self):
        self.mock_main_window.lineEdit_InputPath.text.return_value = (
            "D:/tests/CP5022121/1_ndax"
        )
        self.processor._process_first_excel_file("CR2450_1S1P.ndax")
        assert self.processor._spec_missing_rules is False
        self.mock_main_window.comboBox_Specification_Type.setCurrentIndex.assert_called_with(0)

    def test_does_not_match_unrelated_ancestor_folder(self):
        self.mock_main_window.lineEdit_InputPath.text.return_value = (
            "D:/tests/CP5022121/UnknownProject/1_ndax"
        )
        self.processor._process_first_excel_file("83-1-1.ndax")
        assert self.processor._spec_missing_rules is True

    def test_filename_without_method_defaults_to_1s1p(self):
        """文件名未提到 1S1P/1S2P → 默认选 1S1P 并置提示标志"""
        self.processor._process_first_excel_file(
            "BTS83_CP5022121 (Spiral Type), DC (2608), QA Test (150-100-60-30-15-6mA).xlsx"
        )
        self.mock_main_window.comboBox_Specification_Method.setCurrentIndex.assert_called_with(0)
        assert self.processor._spec_method_defaulted is True

    def test_filename_with_method_no_default(self):
        """文件名已提到 1S2P → 正常匹配，不置提示标志"""
        self.processor._process_first_excel_file(
            "BTS83_CP5022121_1S2P, DC (2608), QA Test (150-100-60-30-15-6mA).xlsx"
        )
        assert self.processor._spec_method_defaulted is False

    def test_notice_shown_after_processed_when_defaulted(self):
        """识别带出后（_spec_method_defaulted=True）→ 弹确认提示"""
        self.processor._scan_generation = 5
        with (
            patch.object(self.processor, "_update_ui_with_excel_info"),
            patch.object(self.processor, "_reconnect_specification_signals"),
            patch.object(self.processor, "_show_spec_notices") as mock_notices,
        ):
            self.processor._on_excel_files_processed(
                (["CR2450.xlsx"], [{"filename": "CR2450.xlsx", "temperature": "Room Temperature"}], []), generation=5
            )
        # 型号已匹配（missing_rules=False）+ 方法默认 1S1P → 统一入口收到 (False, True, filename)
        mock_notices.assert_called_once_with(False, True, "CR2450.xlsx")
        assert self.processor._spec_method_defaulted is False

    def test_no_notice_when_method_matched(self):
        """规格方法已识别 → 不弹提示"""
        self.processor._scan_generation = 5
        with (
            patch.object(self.processor, "_update_ui_with_excel_info"),
            patch.object(self.processor, "_process_first_excel_file"),
            patch.object(self.processor, "_reconnect_specification_signals"),
            patch.object(self.processor, "_show_spec_notices") as mock_notices,
        ):
            self.processor._on_excel_files_processed(
                (["a.xlsx"], [{"filename": "a.xlsx", "temperature": "Room Temperature"}], []), generation=5
            )
        mock_notices.assert_not_called()

    def test_notice_delegates_to_shared_countdown_component(self):
        """默认方法确认提示 → 复用共享倒计时组件（5 秒）"""
        from battery_analysis.main.business_logic import data_processor as dp

        with patch.object(dp, "show_countdown_notice") as mock_show:
            self.processor._show_spec_method_default_notice()
        mock_show.assert_called_once()
        kwargs = mock_show.call_args.kwargs
        assert kwargs["timeout_seconds"] == 5

    def test_no_excel_files_reconnects_signals(self):
        """无文件路径也重连规格信号（修复：此前手动选择规格不会触发规则填充）"""
        with patch.object(self.processor, "_reconnect_specification_signals") as mock_reconnect:
            self.processor._handle_no_excel_files("dir/2_xlsx")
        mock_reconnect.assert_called_once()


class TestMissingRulesNotice:
    """识别到的规格型号不在系统 rules 配置中 → 倒计时弹框提示补充配置（用户需求）"""

    def setup_method(self):
        self.mock_main_window = Mock()
        for name in (
            "comboBox_ConstructionMethod",
            "comboBox_Specification_Type",
            "comboBox_Specification_Method",
            "comboBox_Manufacturer",
        ):
            combo = Mock()
            combo.count.return_value = 0
            setattr(self.mock_main_window, name, combo)
        models = self.mock_main_window.comboBox_Specification_Type
        models.count.return_value = 2
        models.itemText.side_effect = ["CR2450", "CP5022121"].__getitem__
        self.mock_main_window.lineEdit_BatchDateCode = Mock()
        self.mock_main_window.config_manager = Mock()
        self.mock_cs = Mock()
        self.mock_main_window._get_service.return_value = self.mock_cs

        def get_config(key):
            return {
                "BatteryConfig/SpecificationTypeCoinCell": ["CR2450"],
                "BatteryConfig/SpecificationTypePouchCell": ["CP5022121"],
                "BatteryConfig/SpecificationMethod": ["1S1P", "1S2P"],
                "BatteryConfig/Rules": ['CR2450/1S1P/600/550/380/1.0/Coin Cell/Standard'],
            }.get(key, [])

        self.mock_main_window.config_manager.get_config.side_effect = get_config
        self.processor = DataProcessor(self.mock_main_window)
        self.mock_main_window.lineEdit_InputPath.text.return_value = "1_ndax"
        self.recipe_patch = patch("battery_analysis.ndax.reader.recipe_levels", return_value=[30, 26, 15, 6])
        self.recipe_patch.start()

    def teardown_method(self):
        self.recipe_patch.stop()

    def test_missing_type_sets_flag(self):
        """文件名不含已配置型号 → _spec_missing_rules 置位"""
        self.processor._process_first_excel_file("Test_NewModel_XYZ.xlsx")
        assert self.processor._spec_missing_rules is True

    def test_matched_type_clears_flag(self):
        """文件名含已配置型号 → 不置位"""
        self.processor._process_first_excel_file("Test_CR2450.xlsx")
        assert self.processor._spec_missing_rules is False

    def test_notice_after_processed_with_filename(self):
        """NDAX 转换/导入 XML 汇合后 → 统一入口收到缺失标志与文件名"""
        self.processor._scan_generation = 5
        with (
            patch.object(self.processor, "_update_ui_with_excel_info"),
            patch.object(self.processor, "_reconnect_specification_signals"),
            patch.object(self.processor, "_show_spec_notices") as mock_notices,
        ):
            self.processor._on_excel_files_processed(
                (["a.xlsx"], [{"filename": "a.xlsx", "temperature": "Room Temperature"}], []), generation=5
            )
        mock_notices.assert_called_once_with(True, True, "a.xlsx")
        assert self.processor._spec_missing_rules is False
        assert self.processor._spec_method_defaulted is False

    def test_notice_uses_shared_component_with_jump_button(self):
        """弹框 → 复用共享倒计时组件，默认 3 秒，带“前往配置”按钮"""
        from battery_analysis.main.business_logic import data_processor as dp

        with patch.object(dp, "show_countdown_notice") as mock_show:
            self.processor._show_missing_rules_notice("a.xlsx")
        mock_show.assert_called_once()
        kwargs = mock_show.call_args.kwargs
        assert kwargs["timeout_seconds"] == 3
        label, callback = kwargs["extra_button"]
        assert label
        callback()  # 回调可直接执行（内部另有异常兑底）
        self.mock_main_window.show_config_dialog.assert_called_once()

    def test_notice_configurable_timeout_and_disabled(self):
        """battery.missingRulesNotice.timeoutSeconds / enabled 生效"""
        from battery_analysis.main.business_logic import data_processor as dp

        self.mock_cs.get_config_value.return_value = {
            "enabled": True,
            "timeoutSeconds": 10,
        }
        with patch.object(dp, "show_countdown_notice") as mock_show:
            self.processor._show_missing_rules_notice("a.xlsx")
        assert mock_show.call_args.kwargs["timeout_seconds"] == 10

        self.mock_cs.get_config_value.return_value = {"enabled": False}
        with patch.object(dp, "show_countdown_notice") as mock_show:
            self.processor._show_missing_rules_notice("a.xlsx")
        mock_show.assert_not_called()

    def test_notice_merges_method_default_text(self):
        """同时默认了方法 → 合并进同一个弹框"""
        from battery_analysis.main.business_logic import data_processor as dp

        with patch.object(dp, "show_countdown_notice") as mock_show:
            self.processor._show_missing_rules_notice("a.xlsx", method_defaulted=True)
        mock_show.assert_called_once()
        assert "1S1P" in mock_show.call_args.kwargs["text"]

    def test_bad_notice_config_falls_back_to_defaults(self):
        """配置读取异常 → 回退 enabled=True/3 秒"""
        from battery_analysis.main.business_logic import data_processor as dp

        self.mock_cs.get_config_value.side_effect = RuntimeError("boom")
        with patch.object(dp, "show_countdown_notice") as mock_show:
            self.processor._show_missing_rules_notice("a.xlsx")
        mock_show.assert_called_once()
        assert mock_show.call_args.kwargs["timeout_seconds"] == 3
