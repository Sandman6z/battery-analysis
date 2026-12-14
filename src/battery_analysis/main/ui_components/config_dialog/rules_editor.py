"""Rules 表格编辑器（按 Coin Cell / Pouch Cell 分栏）"""

from PyQt6 import QtWidgets as QW
from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtGui import QIntValidator

from battery_analysis.domain.battery_rule import MAX_CAPACITY_MAH
from battery_analysis.main.ui_components.config_dialog.constants import (
    RULE_COLUMNS,
    SPEC_METHOD_COL,
)
from battery_analysis.utils.pouch_profiles import pouch_band


class _RulesTable(QW.QTableWidget):
    """Fit columns after Qt has applied the actual theme font and viewport size."""

    def __init__(self):
        super().__init__(0, len(RULE_COLUMNS))
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.timeout.connect(self._fit_columns)

    def event(self, event):
        result = super().event(event)
        if event.type() in (QEvent.Type.Show, QEvent.Type.Resize, QEvent.Type.FontChange, QEvent.Type.StyleChange):
            if hasattr(self, "_fit_timer"):
                self._fit_timer.start(0)
        return result

    def viewportEvent(self, event):
        result = super().viewportEvent(event)
        if event.type() == QEvent.Type.Resize and hasattr(self, "_fit_timer"):
            self._fit_timer.start(0)
        return result

    def _fit_columns(self):
        header = self.horizontalHeader()
        metrics = header.fontMetrics()
        widths = []
        lines = 1
        for col in range(self.columnCount()):
            item = self.horizontalHeaderItem(col)
            if item is None:
                return
            labels = item.text().splitlines()
            lines = max(lines, len(labels))
            width = max(metrics.horizontalAdvance(text) for text in labels) + 28
            for row in range(self.rowCount()):
                combo = self.cellWidget(row, col)
                if isinstance(combo, QW.QComboBox):
                    width = max(width, max((combo.fontMetrics().horizontalAdvance(combo.itemText(i)) for i in range(combo.count())), default=0) + 48)
            widths.append(max(100, width))
        extra = max(0, self.viewport().width() - sum(widths))
        share, remainder = divmod(extra, len(widths))
        for col, width in enumerate(widths):
            self.setColumnWidth(col, width + share + (1 if col < remainder else 0))
        header.setFixedHeight(lines * metrics.height() + 18)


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
    每一行一条规则，6 列与 rule_parts[0..5] 对应"""

    def __init__(self, title: str = "Rules"):
        super().__init__(title)
        self._methods: list[str] = []
        vbox = QW.QVBoxLayout(self)
        vbox.setSpacing(12)
        vbox.setContentsMargins(12, 18, 12, 12)

        # 分栏形式与 Specifications 一致：Coin Cell / Pouch Cell
        self._tabs = QW.QTabWidget()
        self._table_coin = self._make_table()
        self._table_pouch = self._make_table()
        self._tabs.addTab(self._table_coin, "Coin Cell")
        self._tabs.addTab(self._table_pouch, "Pouch Cell")
        self._tabs.setMinimumHeight(180)
        vbox.addWidget(self._tabs)
        self._table_unassigned = self._make_table()
        self._tabs.addTab(self._table_unassigned, "Unassigned (move to correct type)")
        self._tables = [self._table_coin, self._table_pouch, self._table_unassigned]
        note = QW.QLabel("Model names are labels. Select actual category and construction in the main window. "
                           "Analysis Capacity drives capacity bands and limits. Reference CC is read-only; NDAX records the actual test.")
        note.setWordWrap(True)
        vbox.addWidget(note)
        for table in self._tables:
            table.itemChanged.connect(lambda item, table=table: self._refresh_reference(table, item.row()))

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
        table.setMinimumHeight(230)
        table.verticalHeader().setDefaultSectionSize(36)
        table.setVerticalScrollMode(QW.QAbstractItemView.ScrollMode.ScrollPerItem)
        table.horizontalHeader().setMinimumSectionSize(100)
        for column, width in enumerate((180, 115, 190, 200, 135, 140)):
            table.setColumnWidth(column, width)
        for column in (2, 3):
            table.setItemDelegateForColumn(column, _CapacityDelegate(table))
        tips = ("Model identifier; does not determine construction or capacity band.",
                "Series/parallel connection. Published capacity limits may not cover every pack configuration.",
                f"Datasheet mAh: integer 1–{MAX_CAPACITY_MAH}. This is an application limit, not a PDF capacity ceiling.",
                f"Analysis mAh: integer 1–{MAX_CAPACITY_MAH}. Drives bands and percentage limits; verify differences from the datasheet.",
                "General performance CC reference from the standard, not a command sent to the tester.",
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
        table.setCellWidget(row, SPEC_METHOD_COL, self._make_method_combo(value))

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
        self._refresh_reference(table, row)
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
            for col, index in enumerate((0, 1, 2, 3, 5, 7)):
                table.setItem(row, col, QW.QTableWidgetItem(parts[index]))
            table.item(row, 0).setData(Qt.ItemDataRole.UserRole, parts[4])
            table.item(row, 0).setData(Qt.ItemDataRole.UserRole + 1, parts[5])
            self._set_method_combo(table, row, parts[1])
            self._set_profile_combo(table, row, parts[7] or "Standard")
            self._refresh_reference(table, row)
        table.blockSignals(previous)

    def _read_table(self, table, rows=None):
        result = []
        kind = ("Coin Cell", "Pouch Cell", "Unassigned")[self._tables.index(table)]
        for row in range(table.rowCount()) if rows is None else rows:
            values = []
            for col in range(len(RULE_COLUMNS)):
                widget = table.cellWidget(row, col)
                item = table.item(row, col)
                values.append((widget.currentData() if col == 5 else widget.currentText().strip()) if isinstance(widget, QW.QComboBox) else item.text().strip() if item else "")
            if values[0]:
                legacy = table.item(row, 0).data(Qt.ItemDataRole.UserRole) or ""
                recorded_cc = table.item(row, 0).data(Qt.ItemDataRole.UserRole + 1) or values[4]
                result.append("/".join([*values[:4], legacy, recorded_cc, kind, values[5]]))
            elif any(values[2:4]) or values[5] not in {"", "Standard"}:
                raise ValueError(f"Row {row + 1}: enter a model name or remove the unfinished row")
        return result

    def _set_profile_combo(self, table, row, value):
        combo = QW.QComboBox()
        choices = [("Generic pouch (capacity bands)", "Standard"), ("Hermes (dedicated spiral)", "Hermes")] if table is self._table_pouch else [("CR2450 standard / freezer", "Standard")]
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
        combo.currentTextChanged.connect(lambda: self._refresh_reference(
            table, next((r for r in range(table.rowCount()) if table.cellWidget(r, 5) is combo), table.rowCount())))
        table.setCellWidget(row, 5, combo)

    def _refresh_reference(self, table, row):
        if row >= table.rowCount():
            return
        previous = table.blockSignals(True)
        item = table.item(row, 4)
        if item is not None:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            try:
                profile = table.cellWidget(row, 5)
                capacity = int(table.item(row, 3).text())
                current = (50 if profile and profile.currentData() == "Hermes" else
                           pouch_band(capacity).cc_ma if table is self._table_pouch else
                           1 if table is self._table_coin else None)
                item.setText(str(current) if current is not None else "")
            except (ValueError, AttributeError):
                item.setText("")
        table.blockSignals(previous)

    def set_rules(self, rules):
        for table, kind in zip(self._tables, ("Coin Cell", "Pouch Cell", "Unassigned")):
            self._fill_table(table, [rule for rule in rules if self._cell_type(rule) == kind])

    def rules(self):
        return [rule for table in self._tables for rule in self._read_table(table)]
