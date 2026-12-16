import pytest

from battery_analysis.utils.battery_type_manager import BatteryTypeManager, migrate_rule_types
from battery_analysis.utils.quality_requirements import build_expectations


def test_names_and_capacity_do_not_determine_type():
    manager = BatteryTypeManager([
        'CR-arbitrary/1S1P/300/300/75%/1/Pouch Cell/Standard',
        'CP-arbitrary/1S1P/4000/4000/380/1/Coin Cell/Standard',
    ])
    assert manager.type_for("CR-arbitrary") == "Pouch Cell"
    assert manager.type_for("CP-arbitrary") == "Coin Cell"
    assert manager.specifications() == {"Coin Cell": ["CP-arbitrary"], "Pouch Cell": ["CR-arbitrary"]}


def test_missing_and_conflicting_ownership_rejected():
    with pytest.raises(ValueError):
        BatteryTypeManager(["CP-custom/1S1P/300/300/75%/1"]).type_for("CP-custom")
    with pytest.raises(ValueError):
        BatteryTypeManager(["X/1S1P/300/300/75%/1/Pouch Cell", "X/1S2P/300/300/75%/1/Coin Cell"]).specifications()


def test_custom_legacy_rule_is_not_guessed():
    rules = migrate_rule_types(["CP-custom/1S1P/300/300/75%/1"])
    assert rules[0].split("/")[6] == "Unassigned"
    assert migrate_rule_types(rules) == rules


def test_migration_keeps_existing_explicit_ownership():
    from battery_analysis.utils.config_migration import CURRENT_CONFIG_VERSION, run_migrations
    config = {"version": 3, "battery": {
        "rules": ["CR-custom/1S1P/300/300/75%/1"],
        "specifications": {"Pouch Cell": ["CR-custom"], "Coin Cell": []},
    }}
    result = run_migrations(config)
    assert BatteryTypeManager(result["battery"]["rules"]).type_for("CR-custom") == "Pouch Cell"
    assert result["version"] == CURRENT_CONFIG_VERSION


def test_changed_builtin_legacy_rule_is_unassigned():
    rule = "CP361730/1S1P/310/310/75%/1"
    assert migrate_rule_types([rule])[0].split("/")[6] == "Unassigned"


@pytest.mark.parametrize("name", ["CR-anything", "CP361730", "anything"])
def test_analysis_uses_explicit_type_independent_of_name(name):
    info = [""] * 20
    info[0], info[1], info[2], info[3], info[9] = "Pouch Cell", "Spiral Type", name, "1S1P", "300"
    exp = build_expectations(info)[0]
    assert (exp.current_ma, exp.threshold_mah) == (30, 225)


def test_hermes_is_an_explicit_profile():
    info = [""] * 20
    info[0], info[1], info[2], info[9], info[19] = "Pouch Cell", "Spiral Type", "unrelated-name", "4000", "Hermes"
    info[3] = "1S1P"
    assert len(build_expectations(info)) == 4
    info[2], info[19] = "CF583083", "Standard"
    assert len(build_expectations(info)) == 1
