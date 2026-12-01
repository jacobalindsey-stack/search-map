import numpy as np
import pandas as pd
import pytest

from pipeline.metrics import acs
from pipeline.score import county
from pipeline.score.normalize import percentile, weighted_mean


def test_percentile_hazen_and_invert():
    s = pd.Series([10, 20, 30, 40])
    assert percentile(s).tolist() == [12.5, 37.5, 62.5, 87.5]
    assert percentile(s, invert=True).tolist() == [87.5, 62.5, 37.5, 12.5]


def test_percentile_within_groups_and_missing():
    s = pd.Series([1, 2, 100, np.nan, 5])
    g = pd.Series(["a", "a", "b", "b", "b"])
    p = percentile(s, g)
    assert p.tolist()[:2] == [25.0, 75.0]
    assert p[2] == 75.0 and p[4] == 25.0 and np.isnan(p[3])


def test_percentile_ties_share_rank():
    p = percentile(pd.Series([5, 5, 9]))
    assert p[0] == p[1]


def test_weighted_mean_skips_missing():
    df = pd.DataFrame({"a": [100, 100], "b": [0, np.nan]})
    score, cov = weighted_mean(df, {"a": 1, "b": 3})
    assert score.tolist() == [25.0, 100.0]
    assert cov.tolist() == [1.0, 0.25]


def test_income_brackets():
    assert acs.brackets_at_or_above(100000) == [14, 15, 16, 17]
    assert acs.brackets_at_or_above(75000) == [13, 14, 15, 16, 17]
    with pytest.raises(ValueError):
        acs.brackets_at_or_above(90000)


def make_counties():
    # Two states, three counties each; values chosen so percentiles are easy to read.
    return pd.DataFrame({
        "state": ["GA"] * 3 + ["SC"] * 3,
        "iq_hh_growth_abs": [10, 20, 30, 300, 200, 100],
        "hh_growth_abs": [5, 5, -1, 5, 5, 5],
        "pop_growth_pct": [1, 2, 3, 3, 2, 1],
        "dom_mig_rate": [1, 2, 3, 3, 2, 1],
        "migrant_agi_ratio": [1, 1.1, 1.2, 1.2, 1.1, 1],
        "hh_growth_pct": [1, 2, 3, 3, 2, 1],
        "permits_per_new_hh": [3, 2, 1, 1, np.nan, 3],
        "price_vs_income_gap": [10, 20, 30, 30, 20, 10],
        "months_of_supply": [np.nan] * 6,
        "nri_risk": [np.nan] * 6,
        "dom": [np.nan] * 6,
    }, index=["13001", "13003", "13005", "45001", "45003", "45005"])


def test_county_gates():
    s = county.score(make_counties())
    # Top county in each state on income-qualified growth: GA's fails because households fell.
    assert not s.loc["13005", "gate_demand"] and "did not grow" in s.loc["13005", "gate_demand_reason"]
    assert s.loc["45001", "gate_demand"]
    # Supply gap: with months of supply missing, both remaining tests must pass.
    assert s.loc["13005", "gate_supply_gap"] and s.loc["13005", "supply_tests_available"] == 2
    assert not s.loc["13001", "gate_supply_gap"]
    # One test unavailable and one passing: 45003 has only price_vs_income (50th percentile) -> passes 1 of 1.
    assert s.loc["45003", "supply_tests_available"] == 1 and s.loc["45003", "gate_supply_gap"]
    assert s.gates_passed.sum() == 1 and s.loc["45001", "gates_passed"]


def test_county_score_ranks():
    s = county.score(make_counties())
    assert set(s.rank_state.unique()) == {1, 2, 3}
    assert s.screen_score.between(0, 100).all()
