import pytest

from battery_analysis.domain.test_info import TestInfo as Info
from battery_analysis.reports.statistics_utils import compute_list_cpt, compute_statistics
from battery_analysis.utils.quality_requirements import (
    build_expectations,
    qualification_applicability,
)
from battery_analysis.utils.report_coordinator import compute_report_content_base


def pouch(q=501, construction="Spiral Type", **kw):
    return Info(
        battery_type="Pouch Cell",
        specification_type="arbitrary",
        specification_method="1S1P",
        construction_method=construction,
        calculation_nominal_capacity=str(q),
        temperature_value="Room Temperature",
        required_usable_capacity="1",
        **kw,
    )


@pytest.mark.parametrize(
    "q,current",
    [
        (300, 30),
        (499, 30),
        (500, 30),
        (501, 30),
        (1199, 30),
        (1200, 60),
        (1999, 60),
        (2000, 100),
        (2999, 100),
        (3000, 150),
    ],
)
@pytest.mark.parametrize("construction,ratio", [("Spiral Type", 0.85), ("Laminate Type", 0.75)])
def test_capacity_boundaries_keep_exact_threshold(q, current, construction, ratio):
    exp = build_expectations(pouch(q, construction))[0]
    assert exp.threshold_mah == pytest.approx(q * (0.75 if q < 500 else ratio))
    assert (exp.current_ma, exp.cutoff_v) == (current, 2.25)


@pytest.mark.parametrize(
    "temp,method,capacity,current",
    [
        ("Room Temperature", "1S1P", 380, 30),
        ("Freezer Temperature", "1S1P", 280, 15),
        ("Freezer Temperature", "1S2P", 280, 30),
    ],
)
def test_coin_uses_normative_threshold_not_legacy_override(temp, method, capacity, current):
    info = Info(
        battery_type="Coin Cell",
        specification_type="CR2450",
        specification_method=method,
        calculation_nominal_capacity="550",
        required_usable_capacity="999",
        temperature_value=temp,
    )
    exp = build_expectations(info)[0]
    assert (exp.threshold_mah, exp.current_ma) == (capacity, current)


@pytest.mark.parametrize(
    "temp,aging",
    [("Room Temperature:45", 0), ("Room Temperature:0", 0), ("Room Temperature", 1), ("", 0)],
)
def test_unpublished_conditions_are_not_applicable(temp, aging):
    info = pouch(accelerated_aging=str(aging))
    info.temperature_value = temp
    assert qualification_applicability(info)[0] is False


def report(info, currents):
    info.current_levels = currents
    info.voltage_levels = [2.25]
    info.samples_qty = "3"
    info.test_profile = "test.xml"
    info.version = "1.0"
    info.manufacturer = "Audit"
    info.tested_by = "Audit"
    info.reported_by = "Audit"
    batteries = [
        [[1000.0] * len(currents) for _ in range(3)],
        ["A", "B", "C"],
        ["2026-12-11 09:00:00", "2026-12-11 18:00:00"],
    ]
    stats = compute_statistics(
        compute_list_cpt(batteries[0], 3, len(currents), 1), len(currents), 1
    )
    return compute_report_content_base(
        currents,
        len(currents),
        [2.25],
        1,
        info.to_list(),
        batteries,
        "result.xlsx",
        "sample.xlsx",
        "report.docx",
        stats,
    )


def test_missing_required_current_cannot_pass():
    assert report(pouch(920), [15, 6])["strResult"] == "Incomplete"


def test_aged_data_still_reports_statistics_without_pass_fail():
    assert (
        report(pouch(920, accelerated_aging="10"), [30, 26, 15, 6])["strResult"] == "NotApplicable"
    )


@pytest.mark.parametrize(
    "minimum,statistic,state", [(900, 890, "Incomplete"), (700, 890, "Fail"), (900, 700, "Fail")]
)
def test_partial_required_sample_coverage_cannot_pass(minimum, statistic, state):
    from battery_analysis.utils.quality_requirements import (
        evaluate_expectations,
        expected_requirement_text,
    )

    info = pouch(920)
    stats = {"min": [[minimum]], "mm2s": [[statistic]], "counts": [[1]]}
    verdict = evaluate_expectations(
        stats, [30], [2.25], build_expectations(info), expected_samples=2
    )[0]
    assert not verdict.passed
    assert verdict.incomplete
    assert verdict.measured_failure == (state == "Fail")
    if state == "Incomplete":
        assert "Verdict: Incomplete (1/2 samples)" in expected_requirement_text(verdict)


def test_report_partial_required_coverage_is_incomplete():
    info = pouch(920)
    info.current_levels = [30]
    info.voltage_levels = [2.25]
    info.test_profile = "test.xml"
    info.version = "1.0"
    batteries = [[[900.0], [None]], ["A", "B"], ["2026-12-11 09:00:00", "2026-12-11 18:00:00"]]
    stats = compute_statistics(compute_list_cpt(batteries[0], 2, 1, 1), 1, 1)
    result = compute_report_content_base(
        [30],
        1,
        [2.25],
        1,
        info.to_list(),
        batteries,
        "result.xlsx",
        "sample.xlsx",
        "report.docx",
        stats,
    )
    assert result["strResult"] == "Incomplete"
    assert "1/2 measured samples" in result["strRemarks"]


@pytest.mark.parametrize("construction", ["", "Laminate Type"])
def test_hermes_rejects_incompatible_construction(construction):
    info = pouch(4000, construction, requirement_profile="Hermes")
    with pytest.raises(ValueError, match="construction"):
        build_expectations(info)


@pytest.mark.parametrize(
    "kind,temperature,method,applicable",
    [
        ("Pouch Cell", "Room Temperature", "2S1P", False),
        ("Pouch Cell", "Room Temperature", "1S2P", False),
        ("Coin Cell", "Room Temperature", "1S2P", False),
        ("Coin Cell", "Freezer Temperature", "1S2P", True),
        ("Coin Cell", "Freezer Temperature", "2S1P", False),
    ],
)
def test_connection_scope_is_not_extrapolated(kind, temperature, method, applicable):
    info = pouch(920)
    info.battery_type = kind
    info.temperature_value = temperature
    info.specification_method = method
    assert qualification_applicability(info)[0] is applicable


def test_missing_connection_is_rejected():
    info = pouch()
    info.specification_method = ""
    with pytest.raises(ValueError, match="Specification Method"):
        build_expectations(info)


@pytest.mark.parametrize(
    "capacity,upper,cc,hours",
    [
        (300, 500, 1, 5),
        (499, 500, 1, 5),
        (500, 1200, 2, 10),
        (1199, 1200, 2, 10),
        (1200, 2000, 5, 4),
        (2000, 3000, 5, 4),
        (3000, float("inf"), 10, 2),
    ],
)
def test_shared_band_preserves_distinct_constant_current_parameters(capacity, upper, cc, hours):
    from battery_analysis.utils.pouch_profiles import pouch_band

    band = pouch_band(capacity)
    assert (band.upper_mah, band.cc_ma, band.cc_hours) == (upper, cc, hours)


@pytest.mark.parametrize("capacity", [300, 3599])
def test_hermes_rejects_capacity_below_its_absolute_requirement(capacity):
    info = pouch(capacity)
    info.requirement_profile = "Hermes"
    with pytest.raises(ValueError, match="Hermes nominal capacity conflicts"):
        build_expectations(info)
