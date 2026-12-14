import pytest

from battery_analysis.domain.battery_rule import MAX_CAPACITY_MAH, BatteryRule, validate_rules
from battery_analysis.utils.config_defaults import DEFAULT_CONFIG

BASE = "Model/1S1P/300/300//1/Pouch Cell/Standard"


def test_shipped_rules_are_valid():
    validate_rules(DEFAULT_CONFIG["battery"]["rules"])


@pytest.mark.parametrize(
    "value", ["0", "-1", "1.5", "nan", "inf", "1e3", "", "2147483648", "9" * 100]
)
@pytest.mark.parametrize("column", [2])
def test_capacity_rejects_invalid_input(value, column):
    parts = BASE.split("/")
    parts[column] = value
    with pytest.raises(ValueError, match="capacity"):
        BatteryRule.parse("/".join(parts))


@pytest.mark.parametrize("capacity", [1, 499, 500, MAX_CAPACITY_MAH])
def test_integer_boundaries(capacity):
    rule = BatteryRule.parse(BASE.replace("300/300", f"{capacity}/{capacity}"))
    assert rule.calculation_mah == capacity


@pytest.mark.parametrize("bad", ["A/B", "A\\B", "A:1", "A\nB", "", " A"])
def test_model_is_safe_identifier(bad):
    with pytest.raises(ValueError):
        BatteryRule.parse(BASE.replace("Model", bad))


@pytest.mark.parametrize(
    "column,value", [(1, "0S1P"), (1, "foo"), (6, "Unassigned"), (7, "Anything"), (7, "Hermes")]
)
def test_explicit_enums_and_connections(column, value):
    parts = BASE.split("/")
    parts[column] = value
    with pytest.raises(ValueError):
        BatteryRule.parse("/".join(parts))


def test_duplicate_and_cross_category_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        validate_rules([BASE, BASE])
    with pytest.raises(ValueError, match="both battery"):
        validate_rules([BASE, BASE.replace("1S1P", "1S2P").replace("Pouch Cell", "Coin Cell")])


@pytest.mark.parametrize("field", ["datasheet_nominal_capacity", "calculation_nominal_capacity"])
@pytest.mark.parametrize("value", ["0", "2147483648", "nan", "1.5"])
def test_main_validation_uses_same_nominal_capacity_bounds(field, value):
    from battery_analysis.utils.input_validator import FieldValues, InputValidator
    values = FieldValues()
    setattr(values, field, value)
    assert field in InputValidator._validate_capacity_fields(values).field_errors


def test_runtime_rule_selection_rejects_duplicate_rows():
    from battery_analysis.utils.battery_type_manager import BatteryTypeManager
    with pytest.raises(ValueError, match="duplicates"):
        BatteryTypeManager([BASE, BASE]).profile_for("Model", "1S1P")


@pytest.mark.parametrize("kind,nominal,expected", [
    ("Coin Cell", 600, 550), ("Coin Cell", 599, 599), ("Coin Cell", 601, 601),
    ("Pouch Cell", 600, 600), ("Pouch Cell", 300, 300), ("Pouch Cell", 500, 500),
])
def test_confirmed_capacity_policy_overrides_legacy_field(kind, nominal, expected):
    rule = BatteryRule.parse(f"A/1S1P/{nominal}/999//1/{kind}/Standard")
    assert rule.calculation_mah == expected
