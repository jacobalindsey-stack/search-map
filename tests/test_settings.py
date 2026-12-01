from pipeline.settings import settings


def test_states_and_county_counts():
    states = settings()["project"]["states"]
    assert set(states) == {"13", "37", "45"}
    assert sum(s["counties"] for s in states.values()) == 305


def test_growth_edge_weights_sum_to_100():
    assert sum(settings()["scoring"]["weights"]["growth_edge"].values()) == 100


def test_gate_thresholds_are_percentiles():
    g = settings()["scoring"]["gates"]
    for v in (g["demand"]["iq_hh_growth_abs_min_pctile"], g["supply_gap"]["permits_per_new_hh_min_pctile"],
              g["supply_gap"]["price_vs_income_gap_min_pctile"], g["supply_gap"]["months_supply_min_pctile"]):
        assert 0 <= v <= 100
