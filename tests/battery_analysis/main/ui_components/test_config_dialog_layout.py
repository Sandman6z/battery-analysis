"""Configuration remains bounded; long data wraps instead of widening the window."""
from copy import deepcopy
from unittest.mock import Mock

import pytest
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMainWindow, QPushButton

from battery_analysis.main.ui_components.config_dialog import ConfigDialog
from battery_analysis.utils.config_defaults import DEFAULT_CONFIG

_app = None


@pytest.fixture
def dialog():
    global _app
    _app = QApplication.instance() or QApplication([])
    import os
    if os.name == "nt" and _app.platformName() == "offscreen":
        QFontDatabase.addApplicationFont(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "segoeui.ttf"))
    window = QMainWindow()
    service = Mock()
    service.get_config_value.return_value = deepcopy(DEFAULT_CONFIG)
    window._get_service = Mock(return_value=service)
    config = ConfigDialog(window)
    config.show()
    QTest.qWait(40)
    yield config
    config.close()
    window.close()


def test_window_and_sidebar_are_compact_and_bounded(dialog):
    assert dialog.width() <= 1080
    assert dialog.height() <= 560
    assert dialog.maximumWidth() <= 1200
    assert dialog.maximumHeight() <= 740
    page = dialog._page_battery
    assert page._rules_editor.y() == page._list_mfrs.y()
    assert page._rules_editor.x() < page._list_mfrs.x()
    for button in dialog.findChildren(QPushButton):
        if button.isVisible():
            assert button.width() >= button.fontMetrics().horizontalAdvance(button.text()) + 12
            assert button.height() >= button.fontMetrics().height() + 4


def test_rule_and_list_heights_are_capped_for_large_dictionaries(dialog):
    page = dialog._page_battery
    editor = page._rules_editor
    editor.set_rules([f"Model{i}/1S1P/300/300//1/Pouch Cell/Standard" for i in range(40)])
    editor._tabs.setCurrentIndex(1)
    page._list_mfrs.set_items([f"Manufacturer {i}" for i in range(40)])
    QTest.qWait(40)
    table = editor._table_pouch
    assert table.height() <= 340
    assert table.height() <= table.horizontalHeader().height() + sum(table.rowHeight(row) for row in range(6)) + 28
    assert page._list_mfrs._lw.height() <= 320
    assert dialog.height() <= dialog.maximumHeight()


def test_equipment_wraps_body_and_grows_rows_without_horizontal_expansion(dialog):
    dialog._tab_widget.setCurrentIndex(2)
    table = dialog._page_equipment._table
    table.setRowCount(1)
    from PyQt6.QtWidgets import QTableWidgetItem
    for col, value in enumerate(("1", "Lab", "Long equipment description " * 12, "Model-A Model-B " * 12)):
        table.setItem(0, col, QTableWidgetItem(value))
    QTest.qWait(40)
    assert table.horizontalHeader().length() <= table.viewport().width()
    assert table.rowHeight(0) > table.verticalHeader().defaultSectionSize()
    for col in range(table.columnCount()):
        item = table.horizontalHeaderItem(col)
        width = max(table.horizontalHeader().fontMetrics().horizontalAdvance(line) for line in item.text().splitlines())
        assert width + 20 <= table.columnWidth(col)
