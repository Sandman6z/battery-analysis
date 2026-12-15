"""Rules 表格编辑器（按 Coin Cell / Pouch Cell 分栏）"""

from PyQt6 import QtWidgets as QW
from PyQt6.QtCore import QEvent, QPersistentModelIndex, QSignalBlocker, Qt, QTimer
from PyQt6.QtGui import QIntValidator

from battery_analysis.domain.battery_rule import MAX_CAPACITY_MAH, analysis_capacity
from battery_analysis.main.ui_components.config_dialog.config_table import _ConfigTable
from battery_analysis.main.ui_components.config_dialog.constants import (
    RULE_COLUMNS,
    SPEC_METHOD_COL,
)


class _RulesTable(_ConfigTable):
    def __init__(self):
        super().__init__(RULE_COLUMNS)


class _CapacityDelegate(QW.QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QW.QLineEdit(parent)
        editor.setValidator(QIntValidator(1, MAX_CAPACITY_MAH, editor))
        editor.setMaxLength(10)
        return editor

    def eventFilter(self, editor, event):
        if isinstance(editor, QW.QLineEdit) and not editor.hasAcceptableInput():
            confirming = event.type() == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            if event.type() == QEvent.Type.FocusOut or confirming:
                # Qt otherwise discards intermediate values such as 0 on focus loss.
                self.commitData.emit(editor)
                self.closeEditor.emit(editor, QW.QAbstractItemDelegate.EndEditHint.NoHint)
                return True
        return super().eventFilter(editor, event)

    def setModelData(self, editor, model, index):
        # Preserve an unfinished number so Save can explain it instead of saving the old value.
        model.setData(index, editor.text(), Qt.ItemDataRole.EditRole)


class _RulesEditor(QW.QGroupBox):
    """Rules 表格编辑器——按电池类型分成 Coin Cell / Pouch Cell 两个分栏，
    每一行一条规则，4列展示；兼容存储中的分析容量由后台派生"""

    def __init__(self, title: str = "Rules"):
        super().__init__(title)
        self._methods: list[str] = []
        vbox = QW.QVBoxLayout(self)
        vbox.setSpacing(8)
        vbox.setContentsMargins(10, 20, 10, 10)

        # 分栏形式与 Specifications 一致：Coin Cell / Pouch Cell
        self._tabs = QW.QTabWidget()
        self._table_coin = self._make_table()
        self._table_pouch = self._make_table()
        self._tabs.addTab(self._table_coin, "Coin Cell")
        self._tabs.addTab(self._table_pouch, "Pouch Cell")
        self.setSizePolicy(QW.QSizePolicy.Policy.Expanding, QW.QSizePolicy.Policy.Maximum)
        vbox.addWidget(self._tabs)
        self._table_unassigned = self._make_table()
        self._tabs.addTab(self._table_unassigned, "Unassigned (move to correct type)")
        self._tables = [self._table_coin, self._table_pouch, self._table_unassigned]
        note = QW.QLabel("Analysis: Coin 600 → 550mAh; Pouch = datasheet. Choose actual type/construction in the main window.")
        note.setWordWrap(True)
        vbox.addWidget(note)

        for table in self._tables:
            table.itemChanged.connect(lambda item, table=table: self._check_model_edit(table, item))

        btn_row = QW.QHBoxLayout()
        btn_add = QW.QPushButton("+ Add Rule")
        btn_remove = QW.QPushButton("× Remove")
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_remove)
        btn_row.addStretch()
        vbox.addLayout(btn_row)
        btn_add.clicked.connect(self._add_row)
        btn_remove.clicked.connect(self._remove_rows)
        for kind, target in (("Coin Cell", self._table_coin), ("Pouch Cell", self._table_pouch)):
            button = QW.QPushButton("Move to " + kind)
            btn_row.addWidget(button)
            button.clicked.connect(lambda checked=False, target=target: self._move_rows(target))

    def _move_rows(self, target):
        source = self._active_table()
        if source is target:
            return
        selected = sorted({i.row() for i in source.selectionModel().selectedRows()})
        if not selected:
            return
        combined = self._read_table(target) + self._read_table(source, selected)
        self._fill_table(target, combined)
        for row in reversed(selected):
            source.removeRow(row)

    @staticmethod
    def _make_table() -> QW.QTableWidget:
        table = _RulesTable()
        table.setHorizontalHeaderLabels(RULE_COLUMNS)
        vertical_header = table.verticalHeader()
        horizontal_header = table.horizontalHeader()
        if vertical_header is not None:
            vertical_header.hide()
        if horizontal_header is not None:
            horizontal_header.setStretchLastSection(False)
        table.setSelectionBehavior(QW.QAbstractItemView.SelectionBehavior.SelectRows)
        table.setVerticalScrollMode(QW.QAbstractItemView.ScrollMode.ScrollPerItem)
        for column, width in enumerate((180, 115, 190, 180)):
            table.setColumnWidth(column, width)
        for column in (2,):
            table.setItemDelegateForColumn(column, _CapacityDelegate(table))
        tips = ("Model identifier; does not determine construction or capacity band.",
                "Series/parallel connection. Published capacity limits may not cover every pack configuration.",
                f"Datasheet mAh: integer 1–{MAX_CAPACITY_MAH}. This is an application limit, not a PDF capacity ceiling.",
                "Standard: generic pouch or CR2450 protocol. Hermes: dedicated spiral protocol, not selected by model name.")
        for column, tip in enumerate(tips):
            table.horizontalHeaderItem(column).setToolTip(tip)
        # 设置表头背景颜色，避免黑色看不清
        table.setStyleSheet("QTableWidget::item { padding: 4px; } QHeaderView::section { background-color: #4a90d9; color: white; padding: 4px; border: 1px solid #357abd; }")
        return table

    def table_models(self) -> list:
        """两个表格的 model，供上层连接变更信号"""
        return [table.model() for table in self._tables]

    def set_methods(self, methods: list) -> None:
        """设置 Spec Method 列下拉框的可选项（来自 battery.specificationMethods，
        该列不可手输，只能从已有 method 中选择）"""
        self._methods = [str(m).strip() for m in methods if str(m).strip()]
        for table in self._tables:
            for row in range(table.rowCount()):
                widget = table.cellWidget(row, SPEC_METHOD_COL)
                if isinstance(widget, QW.QComboBox):
                    value = widget.currentText().strip()
                else:
                    item = table.item(row, SPEC_METHOD_COL)
                    value = item.text().strip() if item else ""
                self._set_method_combo(table, row, value)

    def _make_method_combo(self, value: str) -> QW.QComboBox:
        combo = QW.QComboBox()
        combo.setEditable(False)
        combo.setSizeAdjustPolicy(QW.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(0)
        combo.addItems(self._methods)
        if value:
            idx = combo.findText(value)
            if idx < 0:
                # 规则里已有但方法列表缺失的值：保留显示，避免静默丢数据
                combo.addItem(value)
                idx = combo.findText(value)
            combo.setCurrentIndex(idx)
        else:
            combo.setCurrentIndex(-1)
        return combo

    def _set_method_combo(self, table: QW.QTableWidget, row: int, value: str = "") -> None:
        table.setItem(row, SPEC_METHOD_COL, None)
        combo = self._make_method_combo(value)
        table.setCellWidget(row, SPEC_METHOD_COL, combo)
        index = QPersistentModelIndex(table.model().index(row, 0))
        combo.setProperty("previousMethod", combo.currentIndex())
        combo.currentIndexChanged.connect(
            lambda choice: self._check_method_edit(table, index, combo, choice)
        )

    def _duplicate(self, table, row):
        model = table.item(row, 0).text().strip().casefold()
        method = table.cellWidget(row, SPEC_METHOD_COL)
        if not model or method is None or not method.currentText().strip():
            return None
        for other in self._tables:
            for pos in range(other.rowCount()):
                item = other.item(pos, 0)
                combo = other.cellWidget(pos, SPEC_METHOD_COL)
                if (
                    (other is not table or pos != row)
                    and item is not None and item.text().strip().casefold() == model
                    and combo is not None and combo.currentText() == method.currentText()
                ):
                    return other, pos
        return None

    def _check_model_edit(self, table, item):
        if item.column() != 0:
            return
        duplicate = self._duplicate(table, item.row())
        role = Qt.ItemDataRole.UserRole + 2
        with QSignalBlocker(table):
            if duplicate:
                item.setText(item.data(role) or "")
            else:
                item.setData(role, item.text())
        if duplicate:
            self._show_duplicate(*duplicate)

    def _check_method_edit(self, table, index, combo, choice):
        if not index.isValid() or table.signalsBlocked():
            return
        duplicate = self._duplicate(table, index.row())
        if duplicate is None:
            combo.setProperty("previousMethod", choice)
            return
        with QSignalBlocker(combo):
            combo.setCurrentIndex(combo.property("previousMethod"))
        self._show_duplicate(*duplicate)

    def _show_duplicate(self, table, row):
        item = table.item(row, 0)
        method = table.cellWidget(row, SPEC_METHOD_COL).currentText()
        QW.QMessageBox.warning(
            self, "Duplicate rule",
            f"{item.text()} / {method} already exists. Edit the existing rule.",
        )
        self._tabs.setCurrentWidget(table)
        table.setCurrentCell(row, 0)
        table.scrollToItem(item)
        index = QPersistentModelIndex(table.model().index(row, 0))

        def highlight(selected):
            if index.isValid():
                if selected:
                    table.selectRow(index.row())
                else:
                    table.clearSelection()

        for delay, selected in ((180, False), (360, True), (540, False), (720, True)):
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda selected=selected: highlight(selected))
            timer.timeout.connect(timer.deleteLater)
            timer.start(delay)


    @staticmethod
    def _cell_type(rule: str) -> str:
        """读取规则中显式保存的类型，不从型号或容量推断。"""
        from battery_analysis.utils.battery_type_manager import BatteryTypeManager
        return BatteryTypeManager.rule_type(rule)

    def _active_table(self) -> QW.QTableWidget:
        return self._tables[self._tabs.currentIndex()]

    def _add_row(self):
        table = self._active_table()
        row = table.rowCount()
        table.insertRow(row)
        for col in range(len(RULE_COLUMNS)):
            table.setItem(row, col, QW.QTableWidgetItem(""))
        self._set_method_combo(table, row)
        self._set_profile_combo(table, row, "Standard")
        table.setCurrentCell(row, 0)
        table.editItem(table.item(row, 0))

    def _remove_rows(self):
        table = self._active_table()
        rows = sorted(
            {idx.row() for idx in table.selectionModel().selectedRows()}, reverse=True
        )
        for row in rows:
            table.removeRow(row)

    def _fill_table(self, table, rules):
        previous = table.blockSignals(True)
        table.setRowCount(0)
        for rule in rules:
            parts = str(rule).split("/")
            parts += [""] * (8 - len(parts))
            row = table.rowCount()
            table.insertRow(row)
            for col, index in enumerate((0, 1, 2, 7)):
                table.setItem(row, col, QW.QTableWidgetItem(parts[index]))
            table.item(row, 0).setData(Qt.ItemDataRole.UserRole + 2, parts[0])
            table.item(row, 0).setData(Qt.ItemDataRole.UserRole, parts[4])
            table.item(row, 0).setData(Qt.ItemDataRole.UserRole + 1, parts[5])
            self._set_method_combo(table, row, parts[1])
            self._set_profile_combo(table, row, parts[7] or "Standard")
        table.blockSignals(previous)

    def _read_table(self, table, rows=None):
        result = []
        kind = ("Coin Cell", "Pouch Cell", "Unassigned")[self._tables.index(table)]
        for row in range(table.rowCount()) if rows is None else rows:
            values = []
            for col in range(len(RULE_COLUMNS)):
                widget = table.cellWidget(row, col)
                item = table.item(row, col)
                values.append((widget.currentData() if col == 3 else widget.currentText().strip()) if isinstance(widget, QW.QComboBox) else item.text().strip() if item else "")
            if values[0]:
                legacy = table.item(row, 0).data(Qt.ItemDataRole.UserRole) or ""
                recorded_cc = table.item(row, 0).data(Qt.ItemDataRole.UserRole + 1) or ""
                calculated = str(analysis_capacity(kind, values[2])) if kind != "Unassigned" else values[2]
                result.append("/".join([*values[:3], calculated, legacy, recorded_cc, kind, values[3]]))
            elif values[2] or values[3] not in {"", "Standard"}:
                raise ValueError(f"Row {row + 1}: enter a model name or remove the unfinished row")
        return result

    def _set_profile_combo(self, table, row, value):
        combo = QW.QComboBox()
        choices = [("Generic pouch", "Standard"), ("Hermes (spiral)", "Hermes")] if table is self._table_pouch else [("CR2450 normal / freezer", "Standard")]
        if table is self._table_unassigned:
            choices = [("Unassigned: move to a category", value)]
            combo.setEnabled(False)
        for label, token in choices:
            combo.addItem(label, token)
        index = combo.findData(value)
        if index < 0:
            combo.addItem(value + " (invalid)", value)
            index = combo.count() - 1
        combo.setCurrentIndex(index)
        table.setCellWidget(row, 3, combo)

    def set_rules(self, rules):
        for table, kind in zip(self._tables, ("Coin Cell", "Pouch Cell", "Unassigned")):
            self._fill_table(table, [rule for rule in rules if self._cell_type(rule) == kind])

    def rules(self):
        return [rule for table in self._tables for rule in self._read_table(table)]
