"""温度 UI：类型仅由 NDAX 内嵌配方决定。"""

from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from battery_analysis.main.main_window import Main


TEMPERATURE_MAX_C = 120


class TemperatureType(Enum):
    ROOM = "Room Temperature"
    FREEZER = "Freezer Temperature"


class TemperatureHandler:
    def __init__(self, main_window: Main | None = None) -> None:
        self.main_window: Main | None = main_window

    def get_temperature_value(self) -> str:
        if self.main_window is None:
            raise RuntimeError("TemperatureHandler requires a main window")
        temperature_type = self.main_window.comboBox_Temperature.currentText()
        if not temperature_type:
            return ""
        return f"{temperature_type}:{self.main_window.spinBox_Temperature.value()}"

    def clear_temperature_ui(self):
        self.main_window.comboBox_Temperature.setCurrentIndex(-1)
        self.main_window.comboBox_Temperature.setEnabled(False)
        self.main_window.spinBox_Temperature.setValue(0)
        self.main_window.spinBox_Temperature.setEnabled(False)

    def update_temperature_ui(self, temperature_type: TemperatureType):
        if self.main_window is None:
            raise RuntimeError("TemperatureHandler requires a main window")
        previous = self.main_window.comboBox_Temperature.currentText()
        self.main_window.comboBox_Temperature.setCurrentText(temperature_type.value)
        self.main_window.comboBox_Temperature.setEnabled(False)
        is_freezer = temperature_type == TemperatureType.FREEZER
        self.main_window.spinBox_Temperature.setMaximum(0 if is_freezer else TEMPERATURE_MAX_C)
        self.main_window.spinBox_Temperature.setEnabled(True)
        # Recipe names identify a use case, not the test's measured temperature.
        if previous != temperature_type.value:
            self.main_window.spinBox_Temperature.setValue(-20 if is_freezer else 23)
        # 扫描和 Run 前复核都从这里更新温度，同时刷新容量，避免沿用常温规则。
        self.main_window.check_construction()

    def on_temperature_type_changed(self):
        self.main_window.spinBox_Temperature.setEnabled(
            self.main_window.comboBox_Temperature.currentText() in {t.value for t in TemperatureType}
        )
