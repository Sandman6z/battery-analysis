"""电池类型与规格验证规则（从 validation_manager.py 拆出）

check_batterytype / check_specification 及其辅助查询。"""

from typing import TYPE_CHECKING

from battery_analysis.main.handlers.temperature_handler import TemperatureType

if TYPE_CHECKING:
    from battery_analysis.main.main_window import Main
from battery_analysis.utils.battery_type_manager import BatteryTypeManager
from battery_analysis.utils.pulse_currents import (
    FREEZER_REQUIRED_CAPACITY_MAH,
    required_useable_capacity_from_rule,
)


class ValidationSpecRulesMixin:
    """电池类型、规格（Specification）、施工方式相关验证"""

    main_window: Main

    def check_batterytype(self) -> None:
        """
        检查电池类型并更新相关UI组件
        """
        self.main_window.checker_battery_type.clear()
        current_type = self.main_window.comboBox_BatteryType.currentText()

        if not current_type:
            # 未选择电池类型 → 禁用相关控件
            self.main_window.comboBox_ConstructionMethod.setEnabled(False)
            self.main_window.comboBox_ConstructionMethod.setCurrentIndex(-1)
            self.main_window.lineEdit_DatasheetNominalCapacity.setText("")
            self.main_window.lineEdit_CalculationNominalCapacity.setText("")
            self.main_window.lineEdit_RequiredUseableCapacity.setText("")
            try:
                self.main_window.comboBox_Specification_Type.currentIndexChanged.disconnect(
                    self.main_window.check_specification
                )
                self.main_window.comboBox_Specification_Method.currentIndexChanged.disconnect(
                    self.main_window.check_specification
                )
            except (TypeError, AttributeError):
                pass
            self.main_window.comboBox_Specification_Type.clear()
            self.main_window.comboBox_Specification_Type.setEnabled(False)
            self.main_window.comboBox_Specification_Method.setEnabled(False)
            self.main_window.comboBox_Specification_Type.setCurrentIndex(-1)
            self.main_window.comboBox_Specification_Method.setCurrentIndex(-1)
            self.main_window.comboBox_Specification_Type.currentIndexChanged.connect(
                self.main_window.check_specification
            )
            self.main_window.comboBox_Specification_Method.currentIndexChanged.connect(
                self.main_window.check_specification
            )
            return

        # 构造方法：仅需要的电池类型（如 Pouch Cell）启用，其他类型禁用并清空
        requires_construction = current_type in self._get_types_requiring_construction()
        self.main_window.comboBox_ConstructionMethod.setEnabled(requires_construction)
        self.main_window.comboBox_ConstructionMethod.setCurrentIndex(-1)
        self._restore_parsed_construction()
        self.main_window.lineEdit_DatasheetNominalCapacity.setText("")
        self.main_window.lineEdit_CalculationNominalCapacity.setText("")
        self.main_window.lineEdit_RequiredUseableCapacity.setText("")
        try:
            self.main_window.comboBox_Specification_Type.currentIndexChanged.disconnect(
                self.main_window.check_specification
            )
            self.main_window.comboBox_Specification_Method.currentIndexChanged.disconnect(
                self.main_window.check_specification
            )
        except (TypeError, AttributeError):
            pass
        self.main_window.comboBox_Specification_Type.clear()
        self.main_window.comboBox_Specification_Type.addItems(self._get_all_specifications())
        self.main_window.comboBox_Specification_Type.setEnabled(True)
        self.main_window.comboBox_Specification_Method.setEnabled(True)
        self.main_window.comboBox_Specification_Type.setCurrentIndex(-1)
        # 先恢复选中项（信号仍断开，不会触发 check_specification）
        for t in range(self.main_window.comboBox_Specification_Type.count()):
            if (
                self.main_window.specification_type
                == self.main_window.comboBox_Specification_Type.itemText(t)
            ):
                self.main_window.comboBox_Specification_Type.setCurrentIndex(t)
                break
        # 再重连信号
        self.main_window.comboBox_Specification_Type.currentIndexChanged.connect(
            self.main_window.check_specification
        )
        self.main_window.comboBox_Specification_Method.currentIndexChanged.connect(
            self.main_window.check_specification
        )

    def _restore_parsed_construction(self) -> None:
        """Construction is explicitly selected by the user in the main UI."""
        return

    def _get_all_specifications(self) -> list:
        """从配置中获取所有规格型号（不分电池类型）"""
        coin = (
            self.main_window.config_manager.get_config("BatteryConfig/SpecificationTypeCoinCell")
            or []
        )
        pouch = (
            self.main_window.config_manager.get_config("BatteryConfig/SpecificationTypePouchCell")
            or []
        )
        return coin + pouch

    def check_specification(self) -> None:
        """Model selection fills data; actual battery type/construction stay manual."""
        mw = self.main_window
        mw.specification_type = mw.comboBox_Specification_Type.currentText()
        if not mw.specification_type or not mw.comboBox_Specification_Method.currentText():
            self._clear_spec_rule_fields()
            return
        mw.comboBox_ConstructionMethod.setEnabled(mw.comboBox_BatteryType.currentText() == "Pouch Cell")
        self._apply_specification_rules()

    def _clear_spec_rule_fields(self) -> None:
        """清空「标称 / 计算 / 要求可用容量」三个字段"""
        self.main_window.lineEdit_DatasheetNominalCapacity.setText("")
        self.main_window.lineEdit_CalculationNominalCapacity.setText("")
        self.main_window.lineEdit_RequiredUseableCapacity.setText("")

    def _fill_spec_rule_fields(self, rule_parts: list) -> None:
        """Fill nominal capacities and display the standard-derived threshold."""
        self.main_window.lineEdit_DatasheetNominalCapacity.setText(f"{rule_parts[2]}")
        self.main_window.lineEdit_CalculationNominalCapacity.setText(f"{rule_parts[3]}")
        required = required_useable_capacity_from_rule(
            "/".join(rule_parts),
            self.main_window.comboBox_ConstructionMethod.currentText(),
        )
        from battery_analysis.utils.quality_requirements import build_expectations
        info = [""] * 20
        info[0] = self.main_window.comboBox_BatteryType.currentText() if hasattr(self.main_window, "comboBox_BatteryType") else rule_parts[6]
        info[1:4] = [self.main_window.comboBox_ConstructionMethod.currentText(), rule_parts[0], rule_parts[1]]
        info[7], info[9], info[17] = self.main_window.comboBox_Temperature.currentText(), rule_parts[3], str(required or "")
        info[19] = rule_parts[7] if len(rule_parts) > 7 else "Standard"
        try:
            expectations = build_expectations(info)
        except ValueError:
            # Selecting model/type/construction is a multi-step UI operation.
            self.main_window.lineEdit_RequiredUseableCapacity.setText("")
            return
        value = expectations[0].threshold_mah if expectations else None
        self.main_window.lineEdit_RequiredUseableCapacity.setText(f"{value:.12g}" if value is not None else "")

    def _apply_specification_rules(self) -> None:
        """按规格、成组方式和 NDAX 温度匹配容量规则。

        仅读取温度，不反向修改温度或型号；供规格、构造及配方温度更新共用。
        """
        spec = self.main_window.comboBox_Specification_Type.currentText()
        method = self.main_window.comboBox_Specification_Method.currentText()
        if not spec or not method:
            return
        rules = self.main_window.config_manager.get_config("BatteryConfig/Rules") or []
        candidates = [str(rule).split("/") for rule in rules]
        candidates = [p for p in candidates if len(p) >= 5 and p[0] and p[0] == spec]
        self._clear_spec_rule_fields()
        if not candidates:
            return
        # 精确型号优先；兼容带厂商后缀的型号时只使用最长匹配，不串用其他型号。
        matched_spec = max((p[0] for p in candidates), key=len)
        for parts in candidates:
            if parts[0] != matched_spec or parts[1] != method:
                continue
            rule = "/".join(parts)
            required = required_useable_capacity_from_rule(rule)
            if BatteryTypeManager(rules).type_for(matched_spec) == "Coin Cell" and required in (FREEZER_REQUIRED_CAPACITY_MAH, 380):
                temperature = self.main_window.comboBox_Temperature.currentText()
                # 旧配置用 280/380 区分冷冻/常温；温度权威始终是 NDAX StepName。
                rule_temperature = (
                    TemperatureType.FREEZER.value if required == FREEZER_REQUIRED_CAPACITY_MAH
                    else TemperatureType.ROOM.value
                )
                if temperature != rule_temperature:
                    continue
            self._fill_spec_rule_fields(parts)
            return

    def check_construction(self) -> None:
        """Recompute the standard threshold after a manual construction change."""
        self._apply_specification_rules()

    def _get_types_requiring_construction(self) -> list:
        """返回需要填写构造方法的电池类型名称列表。

        业务约定：仅 Pouch Cell（软包电池）需要填写构造方法；
        Coin Cell（纽扣电池）不需要，且下拉框禁用。
        """
        return ["Pouch Cell"]
