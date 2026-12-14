"""Explicit Rules ownership; model names carry no battery-type semantics."""

TYPES = ("Coin Cell", "Pouch Cell")


class BatteryTypeManager:
    def __init__(self, rules):
        self.rules = [str(rule).split("/") for rule in rules or []]

    @staticmethod
    def rule_type(rule):
        parts = str(rule).split("/")
        return parts[6] if len(parts) > 6 and parts[6] in TYPES else "Unassigned"

    def specifications(self):
        for parts in self.rules:
            if self.rule_type("/".join(parts)) in TYPES:
                self.type_for(parts[0])
        result = {kind: [] for kind in TYPES}
        for parts in self.rules:
            kind = self.rule_type("/".join(parts))
            if kind in result and parts[0] not in result[kind]:
                result[kind].append(parts[0])
        return result

    def type_for(self, model):
        kinds = {self.rule_type("/".join(p)) for p in self.rules if p[0] == model}
        if len(kinds) != 1 or not kinds <= set(TYPES):
            raise ValueError(f"Configure a unique battery type in Rules for {model!r}")
        return kinds.pop()

    def profile_for(self, model, method):
        self.type_for(model)
        profiles = {p[7] if len(p) > 7 else "Standard" for p in self.rules if p[0] == model and p[1] == method}
        if len(profiles) != 1 or not profiles <= {"Standard", "Hermes"}:
            raise ValueError(f"Configure a unique requirement profile for {model!r}/{method}")
        return self.require_profile(profiles.pop(), self.type_for(model))

    @staticmethod
    def require_profile(profile, battery_type):
        if profile not in {"Standard", "Hermes"}:
            raise ValueError("Unknown requirement profile; select Standard or Hermes in Rules")
        if profile == "Hermes" and battery_type != "Pouch Cell":
            raise ValueError("Hermes requires Pouch Cell")
        return profile

    def validate(self):
        self.specifications()
        for parts in self.rules:
            if self.rule_type("/".join(parts)) in TYPES:
                self.profile_for(parts[0], parts[1])

    @staticmethod
    def require_type(value):
        if value not in TYPES:
            raise ValueError("Select a configured Coin Cell or Pouch Cell type in Rules")
        return value


def migrate_rule_types(rules):
    # Exact shipped defaults only. Custom model ownership cannot be reconstructed.
    defaults = {
        "CR2450/1S1P/600/550/380/1.0": "Coin Cell",
        "CR2450D/1S1P/600/550/280/1.0": "Coin Cell",
        "CR2450HE1/1S1P/600/550/380/1.0": "Coin Cell",
        "CR2450HE4/1S1P/600/550/280/1.0": "Coin Cell",
        "CP224642A/1S1P/920/920/85%|75%/2": "Pouch Cell",
        "CF583083/1S1P/4000/4000/3000/50": "Pouch Cell",
        "CP305050/1S1P/2000/2000/85%|75%/5": "Pouch Cell",
        "CP361730/1S1P/300/300/75%/1": "Pouch Cell",
    }
    result = []
    for rule in rules:
        parts = str(rule).split("/")
        if len(parts) < 7:
            parts += [""] * (6 - len(parts))
            parts.append(defaults.get("/".join(parts), "Unassigned"))
        if len(parts) < 8:
            parts.append("Hermes" if "/".join(parts[:6]) == "CF583083/1S1P/4000/4000/3000/50" else "Standard")
        result.append("/".join(parts))
    return result
