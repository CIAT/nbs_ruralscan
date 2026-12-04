"""Method decision t3t6_hazard_year_increment: derived hazard-year benefit gate."""

import json

from nbs_ruralscan.schema_tools.check_numbers import (
    _floats,
    _nums,
    _rel_nums,
    derivation_arithmetic,
    derivation_problems,
)

QUOTE = (
    "shelterbelts increase yields of winter barley by 17-18% in dry years "
    "and 13-15% in normal years"
)
CTX = {"normal_year_reference": "present", "hazard_type": "drought"}


def rel(**over):
    base = {
        "metric": "pct_change",
        "direction": "positive",
        "outcome_raw": "barley yield gain larger in dry years than in normal years",
        "magnitude_low": 2,
        "magnitude_high": 5,
        "derivation": {
            "rule": "t3t6_hazard_year_increment",
            "hazard": {"low": 17, "high": 18},
            "normal": {"low": 13, "high": 15},
        },
    }
    base.update(over)
    return base


def missing(relationship, quote=QUOTE):
    q = _nums(quote)
    return sorted(
        n
        for n in _rel_nums(json.dumps(relationship))
        if n not in q and not (_floats({n}) & _floats(q))
    )


def test_conservative_range_difference_passes():
    r = rel()
    assert derivation_problems(r, CTX) == []
    assert missing(r) == []


def test_single_values_use_magnitude():
    r = rel(
        derivation={
            "rule": "t3t6_hazard_year_increment",
            "hazard": {"value": 18},
            "normal": {"value": 13.5},
        },
        magnitude=4.5,
    )
    del r["magnitude_low"], r["magnitude_high"]
    assert derivation_problems(r, CTX) == []
    assert missing(r, QUOTE + " (mean 13.5)") == []


def test_value_that_does_not_reproduce_fails_and_is_not_exempt():
    r = rel(magnitude_high=4)
    assert any("does not reproduce" in p for p in derivation_arithmetic(r))
    assert "4" in missing(r)


def test_midpoint_difference_is_not_the_rule():
    # naive endpoint-wise difference (17-13, 18-15) is not conservative
    r = rel(magnitude_low=4, magnitude_high=3)
    assert derivation_arithmetic(r)


def test_source_figures_must_be_in_quote():
    r = rel(
        derivation={
            "rule": "t3t6_hazard_year_increment",
            "hazard": {"low": 17, "high": 19},
            "normal": {"low": 13, "high": 15},
        },
        magnitude_high=6,
    )
    assert derivation_arithmetic(r) == []
    assert missing(r) == ["19"]


def test_context_required():
    assert any(
        "normal_year_reference" in p
        for p in derivation_problems(rel(), {"hazard_type": "drought"})
    )
    assert any(
        "hazard_type" in p
        for p in derivation_problems(rel(), {"normal_year_reference": "present"})
    )


def test_wrong_rule_and_shape_rejected():
    bad_rule = rel()
    bad_rule["derivation"] = {**bad_rule["derivation"], "rule": "other"}
    assert derivation_arithmetic(bad_rule)
    assert derivation_arithmetic(rel(derivation={"rule": "t3t6_hazard_year_increment"}))
    assert derivation_arithmetic(rel(metric="narrative"))


def test_extra_derived_field_rejected():
    assert derivation_arithmetic(rel(magnitude=3))


def test_without_derivation_unchanged():
    r = rel()
    del r["derivation"]
    assert derivation_problems(r, CTX) == []
    assert missing(r) == ["2", "5"]
