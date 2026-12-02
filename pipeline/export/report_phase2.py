"""Generate the data sections of reports/phase-2.md from the processed tract files."""

from __future__ import annotations

import json

import pandas as pd

from pipeline.settings import ROOT, path


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---:" if df[c].dtype.kind in "if" else "---" for c in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(r[c]) else str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def build() -> dict:
    P = path("processed")
    m = pd.read_csv(P / "tract_metrics.csv", dtype={"geoid": str}).set_index("geoid")
    s = pd.read_csv(P / "tract_scores.csv", dtype={"geoid": str}).set_index("geoid")
    z = pd.read_csv(P / "zones.csv")
    bt = pd.read_csv(P / "backtest.csv")
    venn = json.loads((P / "venn.json").read_text())
    cov = json.loads((path("interim") / "constraint_coverage.json").read_text())
    out = {"venn": venn, "coverage": cov}

    def zt(lens):
        d = z[z.lens == lens].sort_values("score", ascending=False).head(15).copy()
        return md_table(pd.DataFrame({
            "Rank": d.rank_all, "Zone": d.name, "Metro": d.metro.str.replace(r",.*", "", regex=True),
            "Score": d.score.round(1), "Tracts": d.tracts, "Households": d.households.map("{:,.0f}".format),
            "Developable acres": d.developable_acres.map("{:,.0f}".format),
            "Moratorium": d.moratorium.fillna("").map(lambda x: "yes" if x else ""),
        }))
    out["zones_growth"] = zt("growth_edge")
    out["zones_luxury"] = zt("luxury")
    out["zone_counts"] = z.groupby("lens").size().to_dict()
    by_state = z.groupby(["lens", "state"]).size().unstack(fill_value=0)
    out["zones_by_state"] = by_state.to_dict("index")

    if len(bt):
        b = bt.copy()
        for c in ("demand", "supply_gap", "buildable", "top_20pct"):
            if c in b:
                b[c] = b[c].map({True: "yes", False: "no", "True": "yes", "False": "no"}).fillna("")
        cols = [c for c in ["name", "lens", "metro", "lens_percentile_in_metro", "top_20pct", "demand", "supply_gap",
                            "buildable", "zone", "weak_measures", "note"] if c in b]
        out["backtest"] = md_table(b[cols].rename(columns={"lens_percentile_in_metro": "percentile", "top_20pct": "top 20%",
                                                           "weak_measures": "measures under 30th percentile"}))
    # Gate pass counts and why tracts fail buildable.
    out["gates"] = {k: int(s[k].sum()) for k in ("gate_demand", "gate_luxury_demand", "gate_supply_gap", "gate_buildable")}
    out["no_sewer"] = int((m.developable_acres >= 100).sum() - s.gate_buildable.sum())
    out["front"] = int(s.growth_front.sum())
    # Sewer proxy coverage by county: developable land near a plant with headroom.
    g = m.groupby(["state", "county_name"]).agg(dev=("developable_acres", "sum"), sewer=("sewer_access_acres", "sum"))
    g["share"] = (100 * g.sewer / g.dev).round(0)
    out["sewer_low"] = g[g.share < 5].reset_index()[["state", "county_name", "share"]].values.tolist()
    out["unreliable_iq"] = int(m.iq_unreliable.sum())
    out["within_moe"] = int(m.iq_growth_within_moe.sum())
    return out


if __name__ == "__main__":
    r = build()
    print(json.dumps({k: v for k, v in r.items() if not isinstance(v, str)}, indent=1, default=str)[:4000])
