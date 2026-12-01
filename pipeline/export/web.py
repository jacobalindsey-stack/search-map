"""Export map data for the app: TopoJSON geometry, county attributes, place labels and metadata.

Writes web/data/. Geometry is simplified and quantized with mapshaper (pinned in package.json).
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from pipeline.settings import ROOT, path, settings, state_fips

RAW = path("raw")
OUT = ROOT / "web" / "data"
CONTEXT_STATES = ["01", "12", "13", "21", "28", "37", "45", "47", "51", "54"]  # neighbors drawn as land
LABEL_PLACES = 45


def geometry(tmp: Path) -> None:
    counties = gpd.read_file(RAW / "boundaries" / "cb_2024_us_county_500k.zip")
    counties = counties[counties.STATEFP.isin(state_fips())][["GEOID", "geometry"]].rename(columns={"GEOID": "id"})
    states = gpd.read_file(RAW / "boundaries" / "cb_2024_us_state_500k.zip")
    states = states[states.STATEFP.isin(CONTEXT_STATES)][["STATEFP", "STUSPS", "geometry"]]
    states["core"] = states.STATEFP.isin(state_fips()).astype(int)
    roads = []
    for s in state_fips():
        r = gpd.read_file(RAW / "basemap" / f"tl_2024_{s}_prisecroads.zip")
        r = r[r.RTTYP.isin(["I", "U"])]
        roads.append(r[["RTTYP", "geometry"]])
    # TIGER splits roads into thousands of short segments (and divided highways into two carriageways).
    # Merge them into long lines and simplify to about 150 m, which is finer than the map ever shows.
    from shapely.ops import linemerge, unary_union
    roads = pd.concat(roads).to_crs(5070)
    merged = []
    for t, grp in roads.groupby("RTTYP"):
        geom = linemerge(unary_union(list(grp.geometry)))
        merged.append({"t": t, "geometry": geom.simplify(150)})
    roads = gpd.GeoDataFrame(merged, crs=5070)
    files = {}
    for name, g in (("counties", counties), ("states", states), ("roads", roads)):
        p = tmp / f"{name}.json"
        g.to_crs(4326).to_file(p, driver="GeoJSON")
        files[name] = p
    out = OUT / "geo.json"
    # Counties and states share edges, so they're simplified together in one topology.
    subprocess.run(["npx", "--no-install", "mapshaper", "-i", str(files["counties"]), str(files["states"]),
                    str(files["roads"]), "combine-files", "-simplify", "weighted", "8%", "keep-shapes",
                    "-o", str(out), "format=topojson", "quantization=100000"],
                   check=True, cwd=ROOT, capture_output=True)


def places() -> list[dict]:
    pop = pd.read_csv(RAW / "basemap" / "sub-est2025.csv", dtype=str, encoding="latin1")
    pop = pop[(pop.SUMLEV == "162") & pop.STATE.isin(state_fips())]
    pop["geoid"] = pop.STATE + pop.PLACE
    pop["pop"] = pd.to_numeric(pop.POPESTIMATE2025)
    pts = []
    for s in state_fips():
        g = gpd.read_file(RAW / "basemap" / f"cb_2024_{s}_place_500k.zip")
        pts.append(g[["GEOID", "NAME", "geometry"]])
    g = pd.concat(pts).to_crs(5070)
    g["geometry"] = g.representative_point()
    g = g.to_crs(4326).set_index("GEOID")
    pop = pop.sort_values("pop", ascending=False)
    abbr = {k: v["abbr"] for k, v in settings()["project"]["states"].items()}
    gm = g.to_crs(5070)
    # Tiers by state, skipping places within 30 km of a larger place already in a tier (so North Charleston
    # doesn't crowd Charleston): tier 1, the 5 largest per state, shown at every zoom; tier 2, the next 8;
    # tier 3, other large places shown when zoomed in.
    out, kept, count = [], [], {}
    for r in pop.itertuples():
        if r.geoid not in g.index:
            continue
        pt = gm.loc[r.geoid].geometry
        crowded = any(pt.distance(k) < 30_000 for k in kept)
        n = count.get(r.STATE, 0)
        if crowded:
            tier = 3
        else:
            tier = 1 if n < 5 else 2 if n < 12 else 3
            count[r.STATE] = n + 1
            kept.append(pt)
        if tier == 3 and len([o for o in out if o["tier"] == 3]) >= LABEL_PLACES:
            continue
        p = g.loc[r.geoid]
        out.append({"name": short_name(p.NAME), "st": abbr[r.STATE], "pop": int(r.pop), "tier": tier,
                    "lon": round(p.geometry.x, 4), "lat": round(p.geometry.y, 4)})
        if len(kept) >= 36 and tier == 3 and len(out) > 90:
            break
    return out


def short_name(name: str) -> str:
    """Augusta-Richmond County consolidated government (balance) -> Augusta; Athens-Clarke County -> Athens."""
    name = re.split(r" (?:consolidated|unified|metropolitan) government", name)[0]
    name = re.sub(r"-[A-Z][a-z]+ County$", "", name)
    return name.strip()


def clean(v):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return round(float(v), 3)
    return v


ATTR_COLUMNS = [
    "name", "state", "cbsa", "cbsa_title", "cbsa_type",
    "pop_2020", "pop_2025", "pop_growth_abs", "pop_growth_pct", "dom_mig_2021_2025", "dom_mig_rate",
    "hh_2020", "hh_2024", "hh_growth_abs", "hh_growth_pct", "hh_growth_moe",
    "iq75k_hh_growth_abs", "iq100k_hh_2020", "iq100k_hh_2024", "iq_hh_growth_abs", "iq_hh_growth_pct",
    "iq100k_hh_growth_moe", "iq150k_hh_growth_abs", "iq_unreliable", "iq_growth_within_moe",
    "med_income_2020", "med_income_2024", "income_growth_pct", "med_value_2024", "age65_growth_pct",
    "in_agi_per_return", "out_agi_per_return", "migrant_agi_ratio", "net_migrant_returns",
    "permits_units", "permits_sf_units", "est_new_hh", "permits_per_new_hh",
    "hpi_growth_pct", "price_vs_income_gap", "months_of_supply", "dom", "nri_risk",
]


def attributes() -> tuple[list[dict], dict]:
    m = pd.read_csv(path("processed") / "county_metrics.csv", dtype={"geoid": str, "cbsa": str}).set_index("geoid")
    s = pd.read_csv(path("processed") / "county_scores.csv", dtype={"geoid": str}).set_index("geoid")
    import geopandas as gpd
    c = gpd.read_file(RAW / "boundaries" / "cb_2024_us_county_500k.zip").set_index("GEOID")
    c = c.loc[m.index].to_crs(5070)
    pt = c.representative_point().to_crs(4326)
    bounds = c.to_crs(4326).bounds
    pcols = [x for x in s.columns if x.startswith("p_") or x.startswith("p3_")]
    rows = []
    for g in m.index:
        r = {"id": g}
        r.update({k: clean(m.at[g, k]) for k in ATTR_COLUMNS if k in m.columns})
        r.update({k: clean(s.at[g, k]) for k in pcols})
        for k in ("demand_score", "supply_gap_score", "screen_score", "risk_penalty", "gate_demand",
                  "gate_demand_reason", "gate_supply_gap", "gate_supply_gap_reason", "supply_tests_passed",
                  "supply_tests_available", "gates_passed", "rank_state", "rank_all"):
            r[k] = clean(s.at[g, k])
        r["lon"], r["lat"] = round(pt[g].x, 4), round(pt[g].y, 4)
        b = bounds.loc[g]
        r["bbox"] = [round(b.minx, 3), round(b.miny, 3), round(b.maxx, 3), round(b.maxy, 3)]
        rows.append(r)
    notes = json.loads((path("processed") / "county_metrics_notes.json").read_text())
    return rows, notes


def meta(notes: dict) -> dict:
    st = settings()
    w = st["demand"]["growth_window"]
    return {
        "built": date.today().isoformat(),
        "phase": 1,
        "notes": notes,
        "county_screen": st["county_screen"],
        "gates": st["scoring"]["gates"],
        "income_qualified_min": st["demand"]["income_qualified_min"],
        "acs_windows": [f"{int(w['start']) - 4}–{w['start']}", f"{int(w['end']) - 4}–{w['end']}"],
    }


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        geometry(Path(t))
    rows, notes = attributes()
    (OUT / "counties.json").write_text(json.dumps(rows, separators=(",", ":"), ensure_ascii=False))
    (OUT / "places.json").write_text(json.dumps(places(), separators=(",", ":"), ensure_ascii=False))
    (OUT / "meta.json").write_text(json.dumps(meta(notes), indent=1, ensure_ascii=False))
    for p in sorted(OUT.iterdir()):
        print(f"{p.name}: {p.stat().st_size / 1024:,.0f} KB")


if __name__ == "__main__":
    build()
