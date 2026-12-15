"""Validated Rules rows; legacy string storage remains backward compatible."""

import re
from dataclasses import dataclass

from battery_analysis.utils.battery_type_manager import BatteryTypeManager
from battery_analysis.utils.pouch_profiles import HERMES_REQUIREMENTS

MAX_CAPACITY_MAH = 2_147_483_647  # Same limit as Qt's integer editor.


def nominal_capacity(value, label="Capacity") -> int:
    text = str(value)
    if not re.fullmatch(r"[0-9]{1,10}", text) or not 1 <= int(text) <= MAX_CAPACITY_MAH:
        raise ValueError(f"{label} must be an integer from 1 to {MAX_CAPACITY_MAH} mAh")
    return int(text)


def analysis_capacity(battery_type: str, datasheet) -> int:
    """User-confirmed engineering basis, not an IEC/PDF derating rule."""
    BatteryTypeManager.require_type(battery_type)
    capacity = nominal_capacity(datasheet, "Datasheet capacity")
    return 550 if battery_type == "Coin Cell" and capacity == 600 else capacity


@dataclass(frozen=True)
class BatteryRule:
    model: str
    connection: str
    datasheet_mah: int
    calculation_mah: int
    battery_type: str
    profile: str

    @classmethod
    def parse(cls, value: str):
        if not isinstance(value, str):
            raise ValueError("Rule must be a string")
        parts = value.split("/")
        if len(parts) != 8:
            raise ValueError(
                "Rule must contain exactly 8 fields; '/' is not allowed in model names"
            )
        model, method, datasheet, _legacy_calculation, _, _, kind, profile = parts
        if not model or model != model.strip() or re.search(r'[<>:"/\\|?*\x00-\x1f]', model):
            raise ValueError(
                "Model is required and must not contain filename separators or control characters"
            )
        if not re.fullmatch(r"[1-9][0-9]*S[1-9][0-9]*P", method):
            raise ValueError("Connection must use positive counts, e.g. 1S1P or 1S2P")
        capacities = [nominal_capacity(datasheet, "Datasheet capacity"), analysis_capacity(kind, datasheet)]
        BatteryTypeManager.require_type(kind)
        BatteryTypeManager.require_profile(profile, kind)
        if profile == "Hermes" and min(capacities) < max(row[2] for row in HERMES_REQUIREMENTS):
            raise ValueError(
                "Hermes capacities conflict with its 3600mAh usable-capacity requirement"
            )
        return cls(model, method, *capacities, kind, profile)


def validate_rules(rules):
    if not isinstance(rules, (list, tuple)):
        raise ValueError("Rules must be a list")
    seen = set()
    owners = {}
    for number, text in enumerate(rules, 1):
        try:
            rule = BatteryRule.parse(text)
            key = (rule.model.casefold(), rule.connection)
            if key in seen:
                raise ValueError("Duplicate model and connection; keep a single rule")
            if owners.setdefault(rule.model, rule.battery_type) != rule.battery_type:
                raise ValueError("A model cannot belong to both battery categories")
            seen.add(key)
        except ValueError as exc:
            raise ValueError(f"Rule {number}: {exc}") from exc
