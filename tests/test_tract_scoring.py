import numpy as np
import pandas as pd

from pipeline.score import tract as ts


def frame(n=6):
    ids = [f"45{i:09d}" for i in range(n)]
    cols = {
        "pgroup": ["A"] * n, "pgroup_title": ["Metro A"] * n, "state": ["SC"] * n, "county_name": ["Test County"] * n,
        "x": [i * 1000.0 for i in range(n)], "y": [0.0] * n,
        "hh_2024": [100] * n, "hh_growth_abs": [10, 10, 10, -5, 10, 10],
        "developable_acres": [500, 50, 500, 500, 500, 500], "sewer_access_acres": [10, 10, 0, 10, 10, 10],
        "land_acres": [1000] * n, "housing_density": [0.05, 0.1, 0.1, 0.1, 2.0, 0.1],
        "med_value_2024": [200, 300, 200, 200, 200, 400], "jurisdiction": ["Testville"] * n,
    }
    m = pd.DataFrame({k: v[:n] for k, v in cols.items()}, index=ids)
    return m, ids


def test_buildable_gate_reasons():
    m, ids = frame()
    p = pd.DataFrame(index=ids)
    for c in ts.MEASURES:
        p[f"p_{c}"] = 80.0
    g = ts.gates(m, p)
    assert g.loc[ids[0], "gate_buildable"]
    assert not g.loc[ids[1], "gate_buildable"] and "50 developable acres" in g.loc[ids[1], "gate_buildable_reason"]
    assert not g.loc[ids[2], "gate_buildable"] and "sewer" in g.loc[ids[2], "gate_buildable_reason"]
    assert not g.loc[ids[3], "gate_demand"] and "did not grow" in g.loc[ids[3], "gate_demand_reason"]


def test_supply_gate_uses_available_tests():
    m, ids = frame(2)
    p = pd.DataFrame(index=ids)
    for c in ts.MEASURES:
        p[f"p_{c}"] = np.nan
    p["p_permits_per_new_hh"] = [60, 40]
    p["p_price_vs_income_gap"] = [70, 70]
    g = ts.gates(m, p)
    assert g.loc[ids[0], "gate_supply_gap"]          # 2 of 2 available
    assert not g.loc[ids[1], "gate_supply_gap"]      # 1 of 2: needs both when only 2 have data


def test_lens_weights_and_penalty():
    p = pd.DataFrame({c: [np.nan] for c in [f"p_{m}" for m in ts.MEASURES]})
    p["p_iq_hh_growth_abs"] = 100.0
    p["p_jobs_within_commute"] = 0.0
    p["p_nri_risk"] = 50.0
    score, cov = ts.lens(p, pd.Series([np.nan]), {"iq_hh_growth": 30, "jobs_within_commute": 10, "nri_risk": -10})
    assert score.iat[0] == 75 - 5                    # weighted mean 75, minus 10 x 50%
    assert cov.iat[0] == 1.0


def test_growth_front():
    m, ids = frame()
    p = pd.DataFrame(index=ids)
    p["p_hh_growth_pct"] = [10, 95, 10, 10, 10, 10]  # tract 1 is hot and pricier than its neighbors 0 and 2
    p["p_new_dev_acres_5yr"] = 10.0
    nb = {ids[i]: [ids[j] for j in (i - 1, i + 1) if 0 <= j < len(ids)] for i in range(len(ids))}
    f = ts.growth_front(m, p, nb)
    assert f.loc[ids[0], "growth_front"]             # cheaper, low density, buildable, next to hot tract
    assert not f.loc[ids[1], "growth_front"]         # the hot tract itself has no hotter, pricier neighbor
    assert f.loc[ids[0], "growth_front_score"] > 0 and f.loc[ids[5], "growth_front_score"] == 0


def test_zones_join_touching_tracts():
    m, ids = frame()
    s = pd.DataFrame({"gate_demand": True, "gate_supply_gap": True, "gate_buildable": [True, True, False, True, True, True],
                      "growth_edge": [50, 60, 0, 70, 80, 90]}, index=ids)
    nb = {ids[i]: [ids[j] for j in (i - 1, i + 1) if 0 <= j < len(ids)] for i in range(len(ids))}
    z, zt = ts.zones(m, s, nb, "growth_edge", "gate_demand")
    assert len(z) == 2                               # tract 2 breaks the chain: {0,1} and {3,4,5}
    assert zt[ids[0]] == zt[ids[1]] and zt[ids[3]] == zt[ids[5]] and zt[ids[0]] != zt[ids[3]]
    assert z.score.max() == 80                       # equal households: mean of 70, 80, 90
