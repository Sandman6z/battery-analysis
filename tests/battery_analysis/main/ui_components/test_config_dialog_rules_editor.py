"""_RulesEditor 的 Spec Method 列必须是下拉框（可选项来自 battery.specificationMethods）"""

from PyQt6.QtWidgets import QApplication, QComboBox

from battery_analysis.main.ui_components.config_dialog import (
    RULE_COLUMNS,
    SPEC_METHOD_COL,
    _RulesEditor,
)

METHODS = ["1S1P", "1S2P", "2S1P"]


class TestRulesEditorSpecMethodCombo:
    def test_no_editable_percentage_or_construction_column(self):
        assert len(RULE_COLUMNS) == 4
        assert "Required Useable Capacity" not in RULE_COLUMNS
        assert "Construction" not in RULE_COLUMNS
        assert "Battery Type" not in RULE_COLUMNS

    def test_ownership_survives_save_reload_and_move(self):
        rule = 'CR-custom/1S1P/300/300/75%/1/Pouch Cell/Standard'
        self.editor.set_rules([rule])
        assert self.editor._table_pouch.rowCount() == 1
        self.editor.set_rules(self.editor.rules())
        assert self.editor.rules() == [rule]
        self.editor._tabs.setCurrentIndex(1)
        self.editor._table_pouch.selectRow(0)
        self.editor._move_rows(self.editor._table_coin)
        assert self.editor.rules() == [rule.replace("Pouch Cell", "Coin Cell")]

    def test_untyped_rule_can_be_explicitly_assigned(self):
        self.editor.set_rules(["whatever/1S1P/300/300/75%/1"])
        assert self.editor._table_unassigned.rowCount() == 1
        self.editor._tabs.setCurrentIndex(2)
        self.editor._table_unassigned.selectRow(0)
        self.editor._move_rows(self.editor._table_pouch)
        assert self.editor.rules() == ['whatever/1S1P/300/300/75%/1/Pouch Cell/Standard']

    def setup_method(self):
        if QApplication.instance() is None:
            self._test_app = QApplication([])
        self.editor = _RulesEditor()
        self.editor.set_methods(METHODS)

    def test_battery_page_has_flat_editors(self):
        from unittest.mock import Mock

        from PyQt6.QtWidgets import QGroupBox

        from battery_analysis.main.ui_components.config_dialog.battery_config_page import (
            _BatteryConfigPage,
        )

        page = _BatteryConfigPage(Mock())
        assert page._rules_editor.parentWidget() is page._list_mfrs.parentWidget()
        assert not isinstance(page._rules_editor.parentWidget(), QGroupBox)
        page.load_data({"rules": ['CP5022121/1S1P/3500/3500/85%/10/Pouch Cell/Standard'],
                        "specificationMethods": METHODS, "manufacturers": ["Ewin"]})
        assert page._rules_editor.rules() == ['CP5022121/1S1P/3500/3500/85%/10/Pouch Cell/Standard']
        assert page._list_mfrs.items() == ["Ewin"]

    def test_dictionary_is_the_tab_name(self):
        from unittest.mock import Mock

        from PyQt6.QtWidgets import QMainWindow

        from battery_analysis.i18n.language_manager import _
        from battery_analysis.main.ui_components.config_dialog import ConfigDialog

        window = QMainWindow()
        window._get_service = Mock(return_value=Mock())
        dialog = ConfigDialog(window)
        assert dialog._tab_widget.tabText(0) == _("Test Data Dictionary")
        dialog.close()
        window.close()

    def test_spec_method_col_is_a_constant(self):
        assert RULE_COLUMNS[SPEC_METHOD_COL] == "Spec Method"

    def test_filled_rule_gets_readonly_combo(self):
        self.editor.set_rules(['CR2450/1S1P/600/550/380/1.0/Coin Cell/Standard'])
        table = self.editor._table_coin
        widget = table.cellWidget(0, SPEC_METHOD_COL)
        assert isinstance(widget, QComboBox)
        assert not widget.isEditable()
        assert widget.currentText() == "1S1P"
        assert widget.count() == len(METHODS)
        # 单元格 item 已被下拉框取代，不可再手输
        assert table.item(0, SPEC_METHOD_COL) is None

    def test_combo_options_come_from_methods(self):
        self.editor.set_rules(['CR2450/1S1P/600/550/380/1.0/Coin Cell/Standard'])
        widget = self.editor._table_coin.cellWidget(0, SPEC_METHOD_COL)
        assert [widget.itemText(i) for i in range(widget.count())] == METHODS

    def test_rules_roundtrip_preserves_value(self):
        rules = ['CR2450/1S1P/600/550/380/1.0/Coin Cell/Standard', 'CP305050/1S2P/2000/2000/80%/10/Pouch Cell/Standard']
        self.editor.set_rules(rules)
        assert self.editor.rules() == rules

    def test_unknown_method_kept_visible_not_dropped(self):
        # 规则里的 method 不在方法列表中：仍要显示出来，避免静默丢数据
        self.editor.set_rules(['CR2450/1S9P/600/550/380/1.0/Coin Cell/Standard'])
        widget = self.editor._table_coin.cellWidget(0, SPEC_METHOD_COL)
        assert widget.currentText() == "1S9P"

    def test_add_row_installs_combo(self):
        self.editor._add_row()  # 默认在 Coin Cell 分栏
        table = self.editor._table_coin
        table.item(0, 0).setText("New Model")
        widget = table.cellWidget(0, SPEC_METHOD_COL)
        assert isinstance(widget, QComboBox)
        widget.setCurrentText("2S1P")
        table.item(0, 2).setText("300")
        parts = self.editor.rules()[0].split("/")
        assert parts[SPEC_METHOD_COL] == "2S1P"

    def test_set_methods_refreshes_existing_rows(self):
        self.editor.set_rules(['CR2450/1S1P/600/550/380/1.0/Coin Cell/Standard'])
        self.editor.set_methods(["1S1P", "4S1P"])
        widget = self.editor._table_coin.cellWidget(0, SPEC_METHOD_COL)
        assert [widget.itemText(i) for i in range(widget.count())] == ["1S1P", "4S1P"]
        assert widget.currentText() == "1S1P"  # 已有值不丢


    def test_capacity_editors_reject_nonintegers(self):
        from PyQt6.QtGui import QValidator

        from battery_analysis.domain.battery_rule import MAX_CAPACITY_MAH
        self.editor.set_rules(['Model/1S1P/300/300//1/Pouch Cell/Standard'])
        table = self.editor._table_pouch
        editor = table.itemDelegateForColumn(2).createEditor(table, None, table.model().index(0, 2))
        for value in ["-1", "1.5", "nan", "1e3", str(MAX_CAPACITY_MAH + 1)]:
            assert editor.validator().validate(value, 0)[0] != QValidator.State.Acceptable
        assert editor.validator().validate("500", 0)[0] == QValidator.State.Acceptable

    def test_hidden_legacy_cc_survives_capacity_edit(self):
        self.editor.set_rules(['Model/1S1P/300/300//999/Pouch Cell/Standard'])
        self.editor._table_pouch.item(0, 2).setText("500")
        assert self.editor.rules()[0].split('/')[5] == '999'

    def test_scheme_is_closed_choice_and_survives_row_removal(self):
        self.editor.set_rules(['A/1S1P/4000/4000//50/Pouch Cell/Hermes',
                               'B/1S1P/4000/4000//10/Pouch Cell/Standard'])
        table = self.editor._table_pouch
        table.removeRow(0)
        combo = table.cellWidget(0, 3)
        assert not combo.isEditable()
        combo.setCurrentIndex(combo.findData("Hermes"))
        assert self.editor.rules()[0].endswith('/Hermes')

    def test_nameless_partial_row_is_not_silently_discarded(self):
        import pytest
        self.editor._add_row()
        self.editor._table_coin.item(0, 2).setText("300")
        with pytest.raises(ValueError, match="model name"):
            self.editor.rules()

    def test_invalid_row_blocks_save_before_replacing_configuration(self):
        from unittest.mock import Mock, patch

        from PyQt6.QtWidgets import QMainWindow

        from battery_analysis.main.ui_components.config_dialog import ConfigDialog
        window = QMainWindow()
        service = Mock()
        service.get_config_value.return_value = {"battery": {"rules": []}}
        window._get_service = Mock(return_value=service)
        dialog = ConfigDialog(window)
        editor = dialog._page_battery._rules_editor
        editor.set_rules(['A/1S1P/0/300//1/Pouch Cell/Standard'])
        with patch('PyQt6.QtWidgets.QMessageBox.critical') as error:
            dialog._on_save()
        error.assert_called_once()
        service.replace_all_config.assert_not_called()
        service.save_config.assert_not_called()
        dialog.close()
        window.close()

    def test_disk_save_failure_restores_previous_in_memory_configuration(self):
        from unittest.mock import Mock, patch

        from PyQt6.QtWidgets import QMainWindow

        from battery_analysis.main.ui_components.config_dialog import ConfigDialog
        window = QMainWindow()
        service = Mock()
        original = {"battery": {"rules": []}}
        service.get_config_value.return_value = original
        service.replace_all_config.return_value = True
        service.save_config.return_value = False
        window._get_service = Mock(return_value=service)
        dialog = ConfigDialog(window)
        with patch('PyQt6.QtWidgets.QMessageBox.critical') as error:
            dialog._on_save()
        error.assert_called_once()
        assert service.replace_all_config.call_count == 2
        assert service.replace_all_config.call_args.args[0] == original
        assert dialog.result() == 0
        dialog.close()
        window.close()

    def test_unfinished_number_is_not_silently_replaced_by_old_value(self):
        import pytest
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QLineEdit

        from battery_analysis.domain.battery_rule import validate_rules
        self.editor.set_rules(['A/1S1P/300/300//1/Pouch Cell/Standard'])
        self.editor._tabs.setCurrentIndex(1)
        self.editor.show()
        QTest.qWait(20)
        table = self.editor._table_pouch
        for value in ('0', '2147483648', ''):
            table.editItem(table.item(0, 2))
            QTest.qWait(10)
            line = next(w for w in table.findChildren(QLineEdit) if w.isVisible())
            QTest.keyClick(line, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
            QTest.keyClick(line, Qt.Key.Key_Backspace)
            QTest.keyClicks(line, value)
            QTest.keyClick(line, Qt.Key.Key_Return)
            QTest.qWait(10)
            assert table.item(0, 2).text() == value
            with pytest.raises(ValueError, match='capacity'):
                validate_rules(self.editor.rules())
        self.editor.close()

    def test_headers_refit_after_show_resize_and_font_change(self):
        import os

        from PyQt6.QtGui import QFont, QFontDatabase
        from PyQt6.QtTest import QTest
        self.editor.set_rules(['A/1S1P/300/300//1/Pouch Cell/Standard'])
        if os.name == "nt" and QApplication.instance().platformName() == "offscreen":
            assert QFontDatabase.addApplicationFont(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "segoeui.ttf")) >= 0
        self.editor.resize(1100, 500)
        self.editor.show()
        for font_size in (10, 14):
            self.editor.setFont(QFont('Segoe UI', font_size))
            for tab in (0, 1, 2):
                self.editor._tabs.setCurrentIndex(tab)
                QTest.qWait(20)
                table = self.editor._active_table()
                header = table.horizontalHeader()
                metrics = header.fontMetrics()
                for col in range(table.columnCount()):
                    lines = table.horizontalHeaderItem(col).text().splitlines()
                    assert table.columnWidth(col) >= max(metrics.horizontalAdvance(line) for line in lines) + 24
                assert header.height() >= metrics.height() * max(len(table.horizontalHeaderItem(c).text().splitlines()) for c in range(table.columnCount())) + 12
        self.editor.resize(1250, 500)
        QTest.qWait(20)
        table = self.editor._active_table()
        assert table.horizontalHeader().length() == table.viewport().width()
        self.editor.close()

    def test_hidden_analysis_capacity_is_derived_on_save_and_after_move(self):
        self.editor.set_rules(['A/1S1P/600/999//1/Pouch Cell/Standard'])
        assert all('Analysis' not in label for label in RULE_COLUMNS)
        assert self.editor.rules()[0].split('/')[3] == '600'
        self.editor._tabs.setCurrentIndex(1)
        self.editor._table_pouch.selectRow(0)
        self.editor._move_rows(self.editor._table_coin)
        assert self.editor.rules()[0].split('/')[3] == '550'

    def test_duplicate_method_is_rejected_and_existing_rule_flashes(self, monkeypatch):
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QMessageBox

        messages = []
        monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[-1]))
        self.editor.set_rules([
            "CR2450/1S1P/600/550/380/1/Coin Cell/Standard",
            "cr2450/1S2P/1200/1200//1/Coin Cell/Standard",
        ])
        table = self.editor._table_coin
        selections = []
        table.itemSelectionChanged.connect(lambda: selections.append(
            [index.row() for index in table.selectionModel().selectedRows()]
        ))

        combo = table.cellWidget(1, SPEC_METHOD_COL)
        combo.setCurrentText("1S1P")
        QTest.qWait(850)

        assert combo.currentText() == "1S2P"
        assert "CR2450 / 1S1P already exists" in messages[0]
        assert selections == [[0], [], [0], [], [0]]
