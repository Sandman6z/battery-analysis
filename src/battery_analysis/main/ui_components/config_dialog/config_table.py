"""Compact configuration tables with headers fitted after Qt finishes layout."""
from PyQt6 import QtWidgets as QW
from PyQt6.QtCore import QEvent, QRect, QSize, Qt, QTimer


class _WrappedCellDelegate(QW.QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.textElideMode = Qt.TextElideMode.ElideNone
        option.features |= QW.QStyleOptionViewItem.ViewItemFeature.WrapText

    def sizeHint(self, option, index):
        option = QW.QStyleOptionViewItem(option)
        self.initStyleOption(option, index)
        width = max(32, self.parent().columnWidth(index.column()) - 24)
        rect = option.fontMetrics.boundingRect(QRect(0, 0, width, 10000), Qt.TextFlag.TextWordWrap, option.text)
        return QSize(width + 24, rect.height() + 14)


class _ConfigTable(QW.QTableWidget):
    def __init__(self, labels, *, compact=True, weights=None):
        super().__init__(0, len(labels))
        self.setHorizontalHeaderLabels(labels)
        self._labels = list(labels)
        self._compact = compact
        self._weights = weights or [1] * len(labels)
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.timeout.connect(self._fit_columns)
        self.model().rowsInserted.connect(lambda *_: self._fit_timer.start(0))
        self.model().rowsRemoved.connect(lambda *_: self._fit_timer.start(0))
        self.model().dataChanged.connect(lambda *_: self._fit_timer.start(0))
        self.horizontalHeader().setStretchLastSection(False)
        self.horizontalHeader().setMinimumSectionSize(48)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(32)
        self.setWordWrap(True)
        self.setVerticalScrollMode(QW.QAbstractItemView.ScrollMode.ScrollPerItem)
        self.setItemDelegate(_WrappedCellDelegate(self))
        if compact:
            self.setSizePolicy(QW.QSizePolicy.Policy.Expanding, QW.QSizePolicy.Policy.Fixed)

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

    @staticmethod
    def _wrap(label, metrics, width):
        lines = []
        for paragraph in label.splitlines():
            line = ""
            for word in paragraph.split():
                candidate = (line + " " + word).strip()
                if line and metrics.horizontalAdvance(candidate) > width:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
                while len(line) > 1 and metrics.horizontalAdvance(line) > width:
                    cut = len(line) - 1
                    while cut > 1 and metrics.horizontalAdvance(line[:cut]) > width:
                        cut -= 1
                    lines.append(line[:cut])
                    line = line[cut:]
            lines.append(line)
        return "\n".join(lines)

    def _fit_columns(self):
        header = self.horizontalHeader()
        metrics = header.fontMetrics()
        widths = []
        floors = []
        row_height = max(32, self.fontMetrics().height() + 12)
        for col, label in enumerate(self._labels):
            width = max(metrics.horizontalAdvance(text) for text in label.splitlines()) + 24
            floor = 56
            if self._compact and col == 0:
                content = max((self.fontMetrics().horizontalAdvance(self.item(row, col).text()) for row in range(self.rowCount()) if self.item(row, col)), default=0)
                floor = max(128, min(180, content + 20), width)
            for row in range(self.rowCount()):
                combo = self.cellWidget(row, col)
                if isinstance(combo, QW.QComboBox):
                    floor = max(floor, max((combo.fontMetrics().horizontalAdvance(combo.itemText(i)) for i in range(combo.count())), default=0) + 36)
                    row_height = max(row_height, combo.sizeHint().height() + 4)
            floors.append(floor)
            widths.append(max(floor, width))
        available = max(1, self.viewport().width())
        if sum(widths) > available:
            budget = max(0, available - sum(floors))
            flexible = sum(width - floor for width, floor in zip(widths, floors))
            widths = [floor + int(budget * (width - floor) / flexible) if flexible else floor
                      for width, floor in zip(widths, floors)]
        extra = max(0, available - sum(widths))
        total_weight = sum(self._weights)
        remaining = extra
        lines = 1
        for col, width in enumerate(widths):
            share = int(extra * self._weights[col] / total_weight)
            if col == len(widths) - 1:
                share = remaining
            remaining -= share
            width += share
            self.setColumnWidth(col, width)
            title = self._wrap(self._labels[col], metrics, width - 24)
            item = self.horizontalHeaderItem(col)
            if item.text() != title:
                item.setText(title)
            lines = max(lines, len(title.splitlines()))
        header.setFixedHeight(lines * metrics.height() + 14)
        self.verticalHeader().setDefaultSectionSize(row_height)
        self.resizeRowsToContents()
        for row in range(self.rowCount()):
            self.setRowHeight(row, max(row_height, self.rowHeight(row)))
        if self._compact:
            visible_rows = min(6, self.rowCount())
            body = sum(self.rowHeight(row) for row in range(visible_rows))
            body += max(0, 3 - visible_rows) * row_height
            height = min(320, header.height() + body + 12)
            if self.horizontalScrollBar().isVisible():
                height += self.horizontalScrollBar().sizeHint().height()
            if self.height() != height:
                self.setFixedHeight(height)
