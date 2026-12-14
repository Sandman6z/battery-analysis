"""可增删的行级列表编辑器（配置对话框通用组件）"""

from PyQt6 import QtCore as QC
from PyQt6 import QtWidgets as QW


class _ListEditor(QW.QGroupBox):
    """可增删的行级列表编辑器（Manufacturers 等列表类配置使用）"""

    def __init__(self, title: str, editable: bool = True, visible_rows: int = 5):
        super().__init__(title)
        self._visible_rows = visible_rows
        self.setSizePolicy(QW.QSizePolicy.Policy.Expanding, QW.QSizePolicy.Policy.Maximum)
        vbox = QW.QVBoxLayout(self)
        vbox.setSpacing(8)
        vbox.setContentsMargins(10, 20, 10, 10)
        self._lw = QW.QListWidget()
        self._lw.setAlternatingRowColors(True)
        self._lw.setMinimumHeight(96)
        self._lw.setWordWrap(True)
        self._lw.setTextElideMode(QC.Qt.TextElideMode.ElideNone)
        self._lw.setSpacing(1)
        self._lw.setVerticalScrollMode(QW.QAbstractItemView.ScrollMode.ScrollPerItem)
        self._lw.setResizeMode(QW.QListView.ResizeMode.Adjust)
        self._fit_timer = QC.QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.timeout.connect(self._fit_height)
        self._lw.viewport().installEventFilter(self)
        self._lw.model().rowsInserted.connect(lambda *_: self._fit_timer.start(0))
        self._lw.model().rowsRemoved.connect(lambda *_: self._fit_timer.start(0))
        self._lw.model().dataChanged.connect(lambda *_: self._fit_timer.start(0))
        if editable:
            self._lw.itemDoubleClicked.connect(lambda item: self._lw.editItem(item))
        vbox.addWidget(self._lw)
        if editable:
            btn_row = QW.QHBoxLayout()
            btn_add = QW.QPushButton("+")
            btn_add.setMinimumSize(32, 30)
            btn_remove = QW.QPushButton("×")
            btn_remove.setMinimumSize(32, 30)
            btn_row.addWidget(btn_add)
            btn_row.addWidget(btn_remove)
            btn_row.addStretch()
            vbox.addLayout(btn_row)
            btn_add.clicked.connect(self._add_item)
            btn_remove.clicked.connect(self._remove_item)

    def event(self, event):
        result = super().event(event)
        if event.type() in (QC.QEvent.Type.Show, QC.QEvent.Type.FontChange, QC.QEvent.Type.StyleChange):
            if hasattr(self, "_fit_timer"):
                self._fit_timer.start(0)
        return result

    def eventFilter(self, watched, event):
        if event.type() == QC.QEvent.Type.Resize:
            self._fit_timer.start(0)
        return super().eventFilter(watched, event)

    def _fit_height(self):
        self._lw.doItemsLayout()
        count = min(self._lw.count(), self._visible_rows)
        height = sum(self._lw.sizeHintForRow(row) + 2 * self._lw.spacing() for row in range(count)) + 12
        height = max(72, min(320, height))
        if self._lw.height() != height:
            self._lw.setFixedHeight(height)

    def _add_item(self):
        item = QW.QListWidgetItem("")
        item.setFlags(item.flags() | QC.Qt.ItemFlag.ItemIsEditable)
        self._lw.addItem(item)
        self._lw.editItem(item)

    def _remove_item(self):
        for item in self._lw.selectedItems():
            self._lw.takeItem(self._lw.row(item))

    def set_items(self, items) -> None:
        self._lw.clear()
        for value in items:
            item = QW.QListWidgetItem(str(value))
            item.setFlags(item.flags() | QC.Qt.ItemFlag.ItemIsEditable)
            self._lw.addItem(item)

    def items(self) -> list:
        return [
            item.text().strip()
            for i in range(self._lw.count())
            if (item := self._lw.item(i)) is not None and item.text().strip()
        ]
