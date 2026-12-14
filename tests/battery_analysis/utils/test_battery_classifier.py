"""测试电池分类工具"""

from battery_analysis.utils.battery_classifier import (
    derive_specifications,
    extract_capacity,
    extract_spec_name,
)


class TestExtractSpecName:
    def test_first_part_of_rule(self):
        assert extract_spec_name("CR2450/1S1P/600/550/380/1.0") == "CR2450"

    def test_empty_string(self):
        assert extract_spec_name("") == ""

    def test_single_part(self):
        assert extract_spec_name("CR2450") == "CR2450"


class TestExtractCapacity:
    def test_third_part_of_rule(self):
        assert extract_capacity("CR2450/1S1P/600/550/380/1.0") == 600

    def test_not_a_number(self):
        assert extract_capacity("CR2450/1S1P/abc/550/380/1.0") == 0

    def test_too_few_parts(self):
        assert extract_capacity("CR2450/1S1P") == 0


class TestDeriveSpecifications:
    def test_mixed_rules(self):
        rules = [
            "CR2450/1S1P/600/550/380/1.0",
            "CR2450D/1S1P/600/550/280/1.0",
            'CP224642A/1S1P/920/920/75%/2/Pouch Cell/Standard',
            'CF583083/1S1P/4000/4000/3000/50/Pouch Cell/Hermes',
            'CP305050/1S1P/2000/2000/75%/5/Pouch Cell/Standard',
        ]
        from battery_analysis.utils.battery_type_manager import migrate_rule_types
        result = derive_specifications(migrate_rule_types(rules))
        assert "CR2450" in result["Coin Cell"]
        assert "CR2450D" in result["Coin Cell"]
        assert "CP224642A" in result["Pouch Cell"]
        assert "CF583083" in result["Pouch Cell"]
        assert "CP305050" in result["Pouch Cell"]

    def test_duplicate_specs_are_deduplicated(self):
        rules = [
            "CR2450/1S1P/600/550/380/1.0",
            'CR2450/1S2P/600/550/380/1.0/Coin Cell/Standard',
        ]
        from battery_analysis.utils.battery_type_manager import migrate_rule_types
        result = derive_specifications(migrate_rule_types(rules))
        assert result["Coin Cell"].count("CR2450") == 1

    def test_empty_rules(self):
        assert derive_specifications([]) == {"Coin Cell": [], "Pouch Cell": []}
