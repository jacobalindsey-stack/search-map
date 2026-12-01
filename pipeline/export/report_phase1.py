"""Write the data tables in reports/phase-1.md from the processed county files."""

from __future__ import annotations

import json

import pandas as pd

from pipeline.settings import ROOT, path


def table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---:" if df[c].dtype.kind in "if" else "---" for c in cols) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


def pct(v):
    return "–" if pd.isna(v) else f"{v:+.1f}%"


def num(v, d=1):
    return "–" if pd.isna(v) else f"{v:,.{d}f}"


def build() -> str:
    m = pd.read_csv(path("processed") / "county_metrics.csv", dtype={"geoid": str}).set_index("geoid")
    s = pd.read_csv(path("processed") / "county_scores.csv", dtype={"geoid": str}).set_index("geoid")
    d = m.join(s).sort_values("screen_score", ascending=False)

    top = d.head(25)
    t = pd.DataFrame({
        "Rank": top.rank_all.astype(int),
        "County": top.name.str.replace(" County", "") + ", " + top.state,
        "Metro": top.cbsa_title.str.replace(r",.*", "", regex=True),
        "Screen": top.screen_score.map(num),
        "Demand": top.demand_score.map(num),
        "Supply gap": top.supply_gap_score.map(num),
        "Gates": top.gate_demand.map({True: "D", False: "–"}) + " " + top.gate_supply_gap.map({True: "S", False: "–"}),
        "Pop. growth 2020–2025": top.pop_growth_pct.map(pct),
        "$100K+ households, change": top.iq_hh_growth_abs.map(lambda v: f"{v:+,.0f}"),
        "Mover income in ÷ out": top.migrant_agi_ratio.map(lambda v: num(v, 2)),
        "Permits per new household": top.permits_per_new_hh.map(num),
        "Price minus income growth (pts)": top.price_vs_income_gap.map(num),
    })

    both = d[d.gates_passed]
    by_state = []
    for st in ("SC", "GA", "NC"):
        x = d[d.state == st].head(10)
        by_state.append(f"**{st}:** " + ", ".join(
            f"{n.replace(' County', '')} ({num(v)}{' ✓' if g else ''})"
            for n, v, g in zip(x.name, x.screen_score, x.gates_passed)))

    growth = d.sort_values("pop_growth_pct", ascending=False)
    jasper = d.loc["45053"]
    j_growth_rank = int((growth.index.get_loc("45053")) + 1)
    sc = d[d.state == "SC"]
    j_demand_rank = int(sc.demand_score.rank(ascending=False).loc["45053"])

    notes = json.loads((path("processed") / "county_metrics_notes.json").read_text())
    return {
        "top25": table(t),
        "both_count": len(both),
        "both_by_state": both.groupby("state").size().to_dict(),
        "by_state": "\n".join(f"- {x}" for x in by_state),
        "jasper": dict(growth_rank=j_growth_rank, demand_rank_sc=j_demand_rank, rank_all=int(jasper.rank_all),
                       rank_sc=int(jasper.rank_state), pop_growth=jasper.pop_growth_pct,
                       permits=jasper.permits_per_new_hh, supply=jasper.supply_gap_score),
        "notes": notes,
        "iq_median_growth": d.iq_hh_growth_pct.median(),
    }


if __name__ == "__main__":
    r = build()
    print(json.dumps({k: v for k, v in r.items() if k not in ("top25",)}, indent=1, default=str))
    (ROOT / "reports" / "_phase1_top25.md").write_text(r["top25"] + "\n")
