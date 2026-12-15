from unittest.mock import Mock

import pytest

from battery_analysis.main.managers.analysis_runner import AnalysisRunner
from battery_analysis.utils.config_migration import run_migrations
from battery_analysis.utils.quality_requirements import build_expectations


@pytest.mark.parametrize("qnom,construction,threshold,current", [
    (300, "Spiral Type", 225, 30), (300, "Laminate Type", 225, 30),
    (500, "Spiral Type", 425, 30), (920, "Spiral Type", 782, 30),
    (920, "Laminate Type", 690, 30), (1500, "Spiral Type", 1275, 60),
    (2500, "Laminate Type", 1875, 100), (3500, "Spiral Type", 2975, 150),
])
def test_manual_selection_and_capacity_override_legacy_rule(qnom, construction, threshold, current):
    window = Mock()
    window.comboBox_Specification_Type.currentText.return_value = "arbitrary"
    window.comboBox_Specification_Method.currentText.return_value = "1S1P"
    window.comboBox_BatteryType.currentText.return_value = "Pouch Cell"
    window.comboBox_ConstructionMethod.currentText.return_value = construction
    window.lineEdit_DatasheetNominalCapacity.text.return_value = str(qnom)
    window.lineEdit_CalculationNominalCapacity.text.return_value = "999"
    window.lineEdit_RequiredUseableCapacity.text.return_value = "1"
    window.config_manager.get_config.return_value = [f"arbitrary/1S1P/{qnom}/{qnom}/1%/1/Pouch Cell/Standard"]
    info = AnalysisRunner(window)._prepare_test_info()
    assert info.construction_method == construction
    assert float(info.required_usable_capacity) == threshold
    expectation = build_expectations(info)[0]
    assert (expectation.threshold_mah, expectation.current_ma, expectation.cutoff_v) == (threshold, current, 2.25)


def test_experimental_configuration_is_removed_on_upgrade():
    result = run_migrations({"version": 9, "battery": {"capacityRequirements": [{"value": 1}], "rules": ["X/1S1P/300/300/75%/1/Pouch Cell/Standard/Spiral Type"]}})
    assert "capacityRequirements" not in result["battery"]
    assert len(result["battery"]["rules"][0].split("/")) == 8

@pytest.mark.parametrize(("configured", "selected"), [
    ("Coin Cell", "Pouch Cell"),
    ("Pouch Cell", "Coin Cell"),
])
def test_analysis_rejects_model_assigned_to_other_type(configured, selected):
    window = Mock()
    window.config_manager.get_config.return_value = [
        f"Model-X/1S1P/600/600///{configured}/Standard"
    ]
    window.comboBox_Specification_Type.currentText.return_value = "Model-X"
    window.comboBox_Specification_Method.currentText.return_value = "1S1P"
    window.comboBox_BatteryType.currentText.return_value = selected
    window.comboBox_ConstructionMethod.currentText.return_value = "Spiral Type"

    with pytest.raises(ValueError, match="does not belong to the selected battery type"):
        AnalysisRunner(window)._prepare_test_info()
