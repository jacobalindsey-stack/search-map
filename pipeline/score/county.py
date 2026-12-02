"""Phase 1 county screen: percentiles, county-level gates and a ranked screen score.

Reads data/processed/county_metrics.csv; writes data/processed/county_scores.csv.
"""

from __future__ import annotations

import pandas as pd

from pipeline.score.normalize import percentile, weighted_mean
from pipeline.settings import path, settings


def ordinal(n: float) -> str:
    n = int(round(n))
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

INVERTED = {"permits_per_new_hh", "months_of_supply", "dom", "nri_risk"}
SUPPLY_TESTS = {  # measure -> gate threshold setting
    "permits_per_new_hh": "permits_per_new_hh_min_pctile",
    "price_vs_income_gap": "price_vs_income_gap_min_pctile",
    "months_of_supply": "months_supply_min_pctile",
}


def score(m: pd.DataFrame) -> pd.DataFrame:
    cs = settings()["county_screen"]
    gates = settings()["scoring"]["gates"]
    group = m["state"] if cs["percentile_scope"] == "state" else None
    measures = sorted(set(cs["demand_weights"]) | set(cs["supply_gap_weights"]) | {"nri_risk", "dom"})
    out = pd.DataFrame(index=m.index)
    for c in measures:
        out[f"p_{c}"] = percentile(m[c], group, invert=c in INVERTED)
        out[f"p3_{c}"] = percentile(m[c], None, invert=c in INVERTED)   # rank across all three states

    def pct(c):
        return out[f"p_{c}"]

    out["demand_score"], out["demand_coverage"] = weighted_mean(
        out.rename(columns=lambda c: c[2:] if c.startswith("p_") else c), cs["demand_weights"])
    out["supply_gap_score"], out["supply_gap_coverage"] = weighted_mean(
        out.rename(columns=lambda c: c[2:] if c.startswith("p_") else c), cs["supply_gap_weights"])
    w = cs["screen_weights"]
    base = (w["demand"] * out.demand_score + w["supply_gap"] * out.supply_gap_score.fillna(0)) / (
        w["demand"] + w["supply_gap"] * out.supply_gap_score.notna())
    risk = pct("nri_risk")      # inverted: high percentile = low risk
    penalty = (cs["risk_penalty_max"] * (100 - risk) / 100).fillna(0)
    out["risk_penalty"] = penalty
    out["screen_score"] = (base - penalty).clip(lower=0)

    # Gates, as in the tract model, applied to counties.
    d = gates["demand"]
    iq_ok = pct("iq_hh_growth_abs") >= d["iq_hh_growth_abs_min_pctile"]
    hh_ok = m["hh_growth_abs"] > 0 if d["hh_growth_must_be_positive"] else True
    out["gate_demand"] = iq_ok & hh_ok
    out["gate_demand_reason"] = [
        "; ".join(r for r in (
            None if a else f"income-qualified household growth at the {ordinal(p)} percentile (needs {d['iq_hh_growth_abs_min_pctile']})",
            None if b else "households did not grow") if r) or "passes"
        for a, b, p in zip(iq_ok, pd.Series(hh_ok, index=m.index), pct("iq_hh_growth_abs"))]

    s = gates["supply_gap"]
    passed, avail, reasons = 0, 0, {g: [] for g in m.index}
    for c, key in SUPPLY_TESTS.items():
        p = pct(c)
        ok = p >= s[key]
        passed = passed + ok.astype(int)
        avail = avail + p.notna().astype(int)
        for g in m.index:
            if pd.isna(p[g]):
                reasons[g].append(f"{c.replace('_', ' ')}: no data")
            elif not ok[g]:
                reasons[g].append(f"{c.replace('_', ' ')} at the {ordinal(p[g])} percentile (needs {s[key]})")
    need = avail.clip(upper=s["require_n_of_3"])
    out["supply_tests_passed"] = passed
    out["supply_tests_available"] = avail
    out["gate_supply_gap"] = (passed >= need) & (avail > 0)
    out["gate_supply_gap_reason"] = [
        f"passes {p} of {a} tests" + ("" if ok else ": " + "; ".join(reasons[g]))
        for g, p, a, ok in zip(m.index, passed, avail, out.gate_supply_gap)]
    out["gates_passed"] = out.gate_demand & out.gate_supply_gap

    out["rank_state"] = out.groupby(m["state"])["screen_score"].rank(ascending=False, method="min")
    out["rank_all"] = out["screen_score"].rank(ascending=False, method="min")
    return out


def build() -> pd.DataFrame:
    m = pd.read_csv(path("processed") / "county_metrics.csv", dtype={"geoid": str, "cbsa": str}).set_index("geoid")
    s = score(m)
    s.to_csv(path("processed") / "county_scores.csv")
    return s


if __name__ == "__main__":
    s = build()
    print(f"{len(s)} counties scored; {int(s.gates_passed.sum())} pass both county gates")
