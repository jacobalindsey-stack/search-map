"""Export the tract model for the map: tract geometry (TopoJSON), compact attributes with percentiles for in-browser
rescoring, neighbor lists for zone rebuilding, and overlays (opportunity zones, moratoria, wastewater plants,
precedents, luxury communities, ZIP search points). Writes web/data/tracts_*.json and overlays.json."""

from __future__ import annotations

import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from pipeline.export.web import OUT, clean
from pipeline.geo.tracts import neighbors, tracts
from pipeline.settings import ROOT, path, settings

RAW = path("raw")

# Raw values shipped per tract (rounded); percentiles are shipped for every p_ column.
VALUES = {
    "hh_2024": 0, "hh_growth_abs": 0, "hh_growth_pct": 1, "iq_hh_growth_abs": 0, "iq_hh_growth_pct": 1,
    "iq_hh_growth_nominal": 0, "iq_hh_growth_moe": 0, "med_income_2024": 0, "med_value_2024": 0, "income_growth_pct": 1,
    "age65_growth_pct": 1, "jobs_within_commute": 0, "jobs_within_30min": 0, "permits_per_new_hh": 2,
    "jur_permits_2021_2025": 0, "jur_est_new_hh": 0, "hpi_growth_pct": 1, "price_vs_income_gap": 1,
    "months_of_supply": 1, "zhvi_top_tier": 0, "land_acres": 0, "developable_acres": 1, "sewer_access_acres": 1,
    "dev_water_acres": 0, "developed_acres": 0, "flood_acres": 0, "wetland_acres": 0, "protected_acres": 0,
    "steep_acres": 0, "water_acres": 0, "new_dev_acres_5yr": 0, "in_water_service": 2, "slope_coverage": 2,
    "shore_dist_mi": 1, "lake_dist_mi": 1, "amenity_dist_mi": 1, "share_1m_plus": 1, "share_1m_plus_change": 1,
    "seasonal_share": 1, "county_migrant_agi_ratio": 2, "housing_density": 2, "nri_risk": 1,
}
FLAGS = ["iq_unreliable", "iq_growth_within_moe"]
TEXT = ["county", "county_name", "state", "pgroup", "pgroup_title", "jurisdiction"]
SCORES = ["growth_front", "growth_front_score", "moratorium"]   # gates, lenses and reasons are rebuilt in the browser


def geometry() -> None:
    t = tracts()[["geoid", "geometry"]].rename(columns={"geoid": "id"}).to_crs(4326)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "tracts.json"
        t.to_file(p, driver="GeoJSON")
        subprocess.run(["npx", "--no-install", "mapshaper", "-i", str(p), "-simplify", "weighted", "6%", "keep-shapes",
                        "-o", str(OUT / "tracts_geo.json"), "format=topojson", "quantization=100000"],
                       check=True, cwd=ROOT, capture_output=True)


def attributes() -> list[dict]:
    m = pd.read_csv(path("processed") / "tract_metrics.csv", dtype={"geoid": str, "county": str, "pgroup": str}).set_index("geoid")
    s = pd.read_csv(path("processed") / "tract_scores.csv", dtype={"geoid": str}).set_index("geoid")
    s["moratorium"] = s.moratorium.fillna("")
    nb = neighbors()
    pcols = [c for c in s.columns if c.startswith("p_")]
    rows = []
    for g in m.index:
        r = {"id": g, "lon": m.at[g, "lon"], "lat": m.at[g, "lat"]}
        for k in TEXT:
            r[k] = clean(m.at[g, k])
        for k, nd in VALUES.items():
            v = m.at[g, k] if k in m.columns else np.nan
            r[k] = None if pd.isna(v) else (int(round(v)) if nd == 0 else round(float(v), nd))
        for k in FLAGS:
            r[k] = bool(m.at[g, k]) if pd.notna(m.at[g, k]) else False
        for k in pcols:
            v = s.at[g, k]
            r[k] = None if pd.isna(v) else int(round(float(v)))
        for k in SCORES:
            v = s.at[g, k]
            r[k] = clean(v) if not isinstance(v, (float, np.floating)) else (None if pd.isna(v) else round(float(v), 1))
        r["nb"] = nb.get(g, [])
        rows.append(r)
    return rows


def oz_tracts() -> list[str]:
    z = zipfile.ZipFile(RAW / "oz" / "opportunity-zones-2019.zip")
    x = pd.read_excel(io.BytesIO(z.read("Designated QOZs.12.14.18.xlsx")), header=4, dtype=str)
    x.columns = [str(c).strip() for c in x.columns]
    oz10 = set(x["Census Tract Number"].dropna().str.zfill(11))
    rel = pd.read_csv(RAW / "tracts" / "tab20_tract20_tract10_natl.txt", sep="|", dtype=str, encoding="utf-8-sig")
    rel = rel[rel.GEOID_TRACT_20.isin(tracts().geoid)]
    rel["part"] = pd.to_numeric(rel.AREALAND_PART)
    rel["land20"] = pd.to_numeric(rel.AREALAND_TRACT_20)
    rel["oz"] = rel.GEOID_TRACT_10.isin(oz10)
    share = rel[rel.oz].groupby("GEOID_TRACT_20").part.sum() / rel.groupby("GEOID_TRACT_20").land20.first()
    return sorted(share[share >= 0.5].index)


def overlays() -> dict:
    t = tracts()
    out: dict = {}
    w = pd.read_csv(path("interim") / "wwtp.csv")
    x0, y0, x1, y1 = t.to_crs(4326).total_bounds
    w = w[w.lat.between(y0, y1) & w.lon.between(x0, x1)]
    out["wwtp"] = [{"name": str(r.FACILITY_NAME).title(), "permit": r.permit, "lon": round(r.lon, 4), "lat": round(r.lat, 4),
                    "design": clean(r.design_mgd), "actual": clean(r.dmr_avg_mgd), "headroom": clean(r.headroom_pct),
                    "ok": bool(r.headroom_ok) if pd.notna(r.headroom_ok) else None} for r in w.itertuples()]
    out["oz"] = oz_tracts()
    bt = pd.read_csv(path("processed") / "backtest.csv", dtype=str) if (path("processed") / "backtest.csv").exists() else pd.DataFrame()
    pr = pd.read_csv(path("manual") / "precedents.csv", dtype=str)
    pr = pr[pr.verification.str.startswith("located", na=False)]
    btd = bt.set_index("name").to_dict("index") if len(bt) else {}
    out["precedents"] = [{"name": r.name, "type": r.type, "lon": float(r.lon), "lat": float(r.lat),
                          "bt": {k: clean(v) for k, v in btd.get(r.name, {}).items()}} for r in pr.itertuples()]
    lc = pd.read_csv(path("manual") / "luxury_communities.csv", dtype=str)
    lc = lc[lc.verification.str.startswith("located", na=False)]
    out["luxury"] = [{"name": r.name, "type": r.type, "lon": float(r.lon), "lat": float(r.lat)} for r in lc.itertuples()]

    # Moratoria: jurisdiction outlines (county or place), simplified.
    j = pd.read_csv(path("manual") / "jurisdictions.csv", dtype=str)
    j = j[j.moratorium.isin(["yes", "pending"]) & ~j.type.str.contains("(part)", regex=False)]
    cty = gpd.read_file(RAW / "boundaries" / "cb_2024_us_county_500k.zip")
    places = pd.concat([gpd.read_file(RAW / "basemap" / f"cb_2024_{s}_place_500k.zip") for s in ("13", "37", "45")])
    feats = []
    for r in j.itertuples():
        if r.type == "county":
            g = cty[(cty.NAMELSAD == r.county) & (cty.STUSPS == r.state)]
        else:
            g = places[(places.NAME == r.jurisdiction) & (places.STUSPS == r.state)]
        if g.empty:
            continue
        geom = g.to_crs(5070).geometry.simplify(150).to_crs(4326).union_all()
        feats.append({"type": "Feature", "geometry": json.loads(gpd.GeoSeries([geom]).to_json())["features"][0]["geometry"],
                      "properties": {"name": f"{r.jurisdiction}, {r.state}", "scope": r.moratorium_scope,
                                     "dates": r.moratorium_dates, "status": r.status, "source": r.source_url,
                                     "active": not str(r.status).startswith(("expired", "probably expired"))}})
    out["moratoria"] = {"type": "FeatureCollection", "features": feats}

    # ZIP search points (ZCTAs whose center falls in the scope).
    z = gpd.read_file(RAW / "zcta" / "cb_2020_us_zcta520_500k.zip", bbox=(x0, y0, x1, y1))
    z = z.to_crs(5070)
    z["pt"] = z.representative_point()
    zp = gpd.GeoDataFrame(z[["ZCTA5CE20"]], geometry=z.pt, crs=5070)
    zp = gpd.sjoin(zp, t[["geometry"]], predicate="within").drop_duplicates("ZCTA5CE20").to_crs(4326)
    out["zips"] = [[r.ZCTA5CE20, round(r.geometry.x, 4), round(r.geometry.y, 4)] for r in zp.itertuples()]
    return out


def meta() -> dict:
    st = settings()
    notes = json.loads((path("processed") / "tract_metrics_notes.json").read_text())
    return {"weights": st["scoring"]["weights"], "gates": st["scoring"]["gates"], "notes": notes,
            "venn": json.loads((path("processed") / "venn.json").read_text()),
            "cpi_cutoff": int(pd.read_csv(path("processed") / "tract_metrics.csv", usecols=["iq_cutoff_start_dollars"]).iloc[0, 0]),
            "income_qualified_min": st["demand"]["income_qualified_min"], "commute_minutes": st["demand"]["commute_minutes"]}


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    geometry()
    rows = attributes()
    cols = list(rows[0].keys())
    # Columnar: {"cols": [...], "rows": [[...], ...]}; the app turns rows back into objects.
    (OUT / "tracts.json").write_text(json.dumps({"cols": cols, "rows": [[r[c] for c in cols] for r in rows]},
                                                separators=(",", ":"), ensure_ascii=False))
    (OUT / "overlays.json").write_text(json.dumps(overlays(), separators=(",", ":"), ensure_ascii=False))
    (OUT / "tracts_meta.json").write_text(json.dumps(meta(), indent=1, ensure_ascii=False, default=str))
    for p in sorted(OUT.glob("*.json")):
        print(f"{p.name}: {p.stat().st_size / 1024:,.0f} KB")


if __name__ == "__main__":
    build()
