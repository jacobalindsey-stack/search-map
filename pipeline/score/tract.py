"""Tract model scoring: percentiles, three gates (with the luxury lens's own demand test), growth front, two lenses,
search zones, Venn counts, moratorium flags and the present-day back-test.

Reads data/processed/tract_metrics.csv. Writes data/processed/tract_scores.csv, zones.csv, zone_tracts.csv,
venn.json, backtest.csv.
"""

from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd

from pipeline.geo.tracts import neighbors, tracts
from pipeline.score.normalize import percentile
from pipeline.settings import path, settings

def ordinal(n: float) -> str:
    n = int(round(n))
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


INVERTED = {"permits_per_new_hh", "months_of_supply", "shore_dist_mi", "lake_dist_mi", "water_dist_mi",
            "amenity_dist_mi"}
MEASURES = ["iq_hh_growth_abs", "hh_growth_pct", "new_dev_acres_5yr", "jobs_within_commute", "permits_per_new_hh",
            "price_vs_income_gap", "months_of_supply", "developable_acres", "sewer_access_acres", "water_dist_mi",
            "amenity_dist_mi", "share_1m_plus", "share_1m_plus_change", "seasonal_share", "zhvi_top_tier",
            "nri_risk", "county_migrant_agi_ratio", "age65_growth_pct"]


def pctiles(m: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=m.index)
    for c in MEASURES:
        out[f"p_{c}"] = percentile(m[c], m.pgroup, invert=c in INVERTED)
    # Whole percentiles: the map ships these exact values, so the browser and the pipeline gate identically.
    return out.round(0)


def gates(m: pd.DataFrame, p: pd.DataFrame) -> pd.DataFrame:
    g = settings()["scoring"]["gates"]
    out = pd.DataFrame(index=m.index)
    d = g["demand"]
    iq_ok = p.p_iq_hh_growth_abs >= d["iq_hh_growth_abs_min_pctile"]
    hh_ok = m.hh_growth_abs > 0
    out["gate_demand"] = iq_ok & hh_ok
    out["gate_demand_reason"] = [
        "passes" if a and b else "; ".join(x for x in (
            None if a else f"income-qualified household growth at the {ordinal(pp)} percentile (needs {d['iq_hh_growth_abs_min_pctile']})",
            None if b else "households did not grow") if x)
        for a, b, pp in zip(iq_ok, hh_ok, p.p_iq_hh_growth_abs.fillna(0))]

    ld = g["luxury_demand"]
    lp = p[[f"p_{c}" for c in ld["measures"]]]
    out["luxury_demand_score"] = lp.mean(axis=1, skipna=True)
    out["gate_luxury_demand"] = out.luxury_demand_score >= ld["min_pctile"]
    out["gate_luxury_demand_reason"] = [
        "passes" if ok else f"luxury demand at the {ordinal(v)} percentile (needs {ld['min_pctile']})"
        for ok, v in zip(out.gate_luxury_demand, out.luxury_demand_score.fillna(0))]

    s = g["supply_gap"]
    tests = {"permits_per_new_hh": "permits_per_new_hh_min_pctile", "price_vs_income_gap": "price_vs_income_gap_min_pctile",
             "months_of_supply": "months_supply_min_pctile"}
    labels = {"permits_per_new_hh": "permits per new household", "price_vs_income_gap": "price growth minus income growth",
              "months_of_supply": "months of supply"}
    passed = sum((p[f"p_{c}"] >= s[k]).astype(int) for c, k in tests.items())
    avail = sum(p[f"p_{c}"].notna().astype(int) for c in tests)
    need = avail.clip(upper=s["require_n_of_3"])
    out["gate_supply_gap"] = (passed >= need) & (avail > 0)
    reasons = []
    for gid in m.index:
        why = []
        for c, k in tests.items():
            v = p.at[gid, f"p_{c}"]
            if pd.isna(v):
                why.append(f"{labels[c]}: no data")
            elif v < s[k]:
                why.append(f"{labels[c]} at the {ordinal(v)} percentile (needs {s[k]})")
        reasons.append(why)
    out["gate_supply_gap_reason"] = [f"passes {a} of {b} available tests" + ("" if ok else ": " + "; ".join(w))
                                     for a, b, ok, w in zip(passed, avail, out.gate_supply_gap, reasons)]

    b = g["buildable"]
    dev_ok = m.developable_acres >= b["min_developable_acres"]
    sew_ok = m.sewer_access_acres > b["min_sewer_access_acres"]
    out["gate_buildable"] = dev_ok & sew_ok
    out["gate_buildable_reason"] = [
        "passes" if a and c else "; ".join(x for x in (
            None if a else f"{dv:,.0f} developable acres (needs {b['min_developable_acres']})",
            None if c else "no developable land within reach of a sewer plant with headroom") if x)
        for a, c, dv in zip(dev_ok, sew_ok, m.developable_acres)]
    return out


def growth_front(m: pd.DataFrame, p: pd.DataFrame, nb: dict) -> pd.DataFrame:
    gf = settings()["scoring"]["growth_front"]
    q = gf["neighbor_top_quantile"] * 100
    hot = (p.p_hh_growth_pct >= q) | (p.p_new_dev_acres_5yr >= q)
    heat = p[["p_hh_growth_pct", "p_new_dev_acres_5yr"]].max(axis=1)

    # Neighbors: queen contiguity plus tracts whose representative points are within the distance.
    from scipy.spatial import cKDTree
    xy = m[["x", "y"]].to_numpy()
    tree = cKDTree(xy)
    near = tree.query_ball_point(xy, r=gf["neighbor_distance_miles"] * 1609.344)
    ids = m.index.to_numpy()
    dens_med = m.groupby("pgroup").housing_density.transform("median")
    min_dev = settings()["scoring"]["gates"]["buildable"]["min_developable_acres"]
    rows = []
    for i, gid in enumerate(ids):
        cand = set(nb.get(gid, [])) | {ids[j] for j in near[i]}
        cand.discard(gid)
        hot_n = [c for c in cand if hot.get(c, False)]
        own_val = m.at[gid, "med_value_2024"]
        cheaper = [c for c in hot_n if pd.notna(own_val) and pd.notna(m.at[c, "med_value_2024"])
                   and own_val < m.at[c, "med_value_2024"]]
        on = (bool(cheaper) and m.at[gid, "housing_density"] < dens_med[gid]
              and m.at[gid, "developable_acres"] > min_dev)
        if on:
            n_heat = float(np.mean([heat[c] for c in cheaper]))
            dev_share = min(1.0, m.at[gid, "developable_acres"] / max(m.at[gid, "land_acres"], 1))
            nv = float(np.mean([m.at[c, "med_value_2024"] for c in cheaper]))
            discount = max(0.0, 1 - own_val / nv)
            strength = n_heat / 100 * dev_share * discount
        else:
            n_heat = dev_share = discount = strength = np.nan
        rows.append((on, len(cheaper), strength, n_heat, discount))
    f = pd.DataFrame(rows, index=ids, columns=["growth_front", "front_neighbors", "front_raw", "front_neighbor_heat",
                                               "front_price_discount"])
    # Scale strength 0-100 within the percentile group among front tracts; off-front tracts get 0.
    f["growth_front_score"] = percentile(f.front_raw, m.pgroup).fillna(0)
    return f


def lens(p: pd.DataFrame, front: pd.Series, weights: dict) -> tuple[pd.Series, pd.Series]:
    parts = {
        "iq_hh_growth": p.p_iq_hh_growth_abs, "growth_front": front, "jobs_within_commute": p.p_jobs_within_commute,
        "permits_gap": p.p_permits_per_new_hh, "price_vs_income_gap": p.p_price_vs_income_gap,
        "sewer_access": p.p_sewer_access_acres, "developable_acres": p.p_developable_acres,
        "shore_or_lake_proximity": p.p_water_dist_mi, "amenity_proximity": p.p_amenity_dist_mi,
        "share_1m_plus": p[["p_share_1m_plus", "p_share_1m_plus_change"]].mean(axis=1),
        "zhvi_top_tier": p.p_zhvi_top_tier, "seasonal_share": p.p_seasonal_share, "nri_risk": p.p_nri_risk,
    }
    pos = {k: w for k, w in weights.items() if w > 0}
    num = sum(parts[k].fillna(0) * w for k, w in pos.items())
    den = sum(parts[k].notna() * w for k, w in pos.items())
    score = num / den.where(den > 0)
    for k, w in weights.items():
        if w < 0:
            score = score - (-w) * parts[k].fillna(0) / 100      # penalty grows with the measure's percentile
    coverage = den / sum(pos.values())
    return score.clip(lower=0), coverage


def zones(m: pd.DataFrame, s: pd.DataFrame, nb: dict, lens_key: str, demand_col: str) -> tuple[pd.DataFrame, pd.Series]:
    ok = s[demand_col] & s.gate_supply_gap & s.gate_buildable
    ids = set(m.index[ok])
    comp, zid = {}, 0
    for start in sorted(ids):
        if start in comp:
            continue
        zid += 1
        stack = [start]
        while stack:
            g = stack.pop()
            if g in comp:
                continue
            comp[g] = zid
            stack.extend(n for n in nb.get(g, []) if n in ids and n not in comp)
    zt = pd.Series(comp, name="zone")
    if zt.empty:
        return pd.DataFrame(), zt
    df = m.loc[zt.index, ["county_name", "state", "pgroup", "pgroup_title", "hh_2024", "developable_acres",
                          "jurisdiction"]].join(s.loc[zt.index, [lens_key]]).assign(zone=zt)
    w = df.hh_2024.clip(lower=1)
    agg = df.assign(ws=df[lens_key] * w, w=w).groupby("zone").agg(
        tracts=("ws", "size"), score_num=("ws", "sum"), wsum=("w", "sum"), households=("hh_2024", "sum"),
        developable_acres=("developable_acres", "sum"), state=("state", "first"),
        pgroup=("pgroup", lambda x: x.mode().iat[0]), metro=("pgroup_title", lambda x: x.mode().iat[0]),
        county=("county_name", lambda x: x.mode().iat[0]),
        place=("jurisdiction", lambda x: x[~x.str.contains("unincorporated")].mode().iat[0]
               if (~x.str.contains("unincorporated")).any() else ""))
    agg["score"] = agg.score_num / agg.wsum
    agg["name"] = [f"{p}, {c}" if p else f"{c} (unincorporated)" for p, c in zip(agg.place, agg.county)]
    agg = agg.drop(columns=["score_num", "wsum"])
    agg["rank_metro"] = agg.groupby("pgroup").score.rank(ascending=False, method="min").astype(int)
    agg["rank_all"] = agg.score.rank(ascending=False, method="min").astype(int)
    agg.index = [f"{'G' if lens_key == 'growth_edge' else 'L'}{i}" for i in agg.index]
    zt = zt.map(lambda i: f"{'G' if lens_key == 'growth_edge' else 'L'}{i}")
    return agg.sort_values("score", ascending=False), zt


def venn(s: pd.DataFrame, demand_col: str) -> dict:
    D, S, B = s[demand_col], s.gate_supply_gap, s.gate_buildable
    return {"D": int((D & ~S & ~B).sum()), "S": int((~D & S & ~B).sum()), "B": int((~D & ~S & B).sum()),
            "DS": int((D & S & ~B).sum()), "DB": int((D & ~S & B).sum()), "SB": int((~D & S & B).sum()),
            "DSB": int((D & S & B).sum()), "none": int((~D & ~S & ~B).sum()), "total": int(len(s))}


def moratoria(m: pd.DataFrame) -> pd.DataFrame:
    """Per tract: names of jurisdictions with an active or possibly active residential moratorium that cover it."""
    j = pd.read_csv(path("manual") / "jurisdictions.csv", dtype=str)
    j = j[(j.moratorium == "yes") & ~j.status.str.startswith(("expired", "probably expired"), na=False)]
    t = tracts().set_index("geoid")
    raw = path("raw")
    places = pd.concat([gpd.read_file(raw / "basemap" / f"cb_2024_{s}_place_500k.zip")[["NAME", "STUSPS", "geometry"]]
                        for s in ("13", "37", "45")]).to_crs(5070)
    hits = {g: [] for g in t.index}
    j = j[~j.type.str.contains("(part)", regex=False)]      # area-specific moratoria need their own boundaries
    for r in j.itertuples():
        label = f"{r.jurisdiction}, {r.state}: {r.moratorium_scope} ({r.status})"
        if r.type == "county":
            for g in m.index[(m.county_name == r.county) & (m.state == r.state)]:
                hits[g].append(label)
        else:
            pg = places[(places.NAME == r.jurisdiction) & (places.STUSPS == r.state)]
            if pg.empty:
                continue
            idx = t.index[t.intersects(pg.union_all()) & (t.intersection(pg.union_all()).area > 0.1 * t.area)]
            for g in idx:
                hits[g].append(label)
    return pd.Series({g: " | ".join(v) for g, v in hits.items()}, name="moratorium").reindex(m.index).fillna("")


def backtest(m: pd.DataFrame, s: pd.DataFrame, zt: dict) -> pd.DataFrame:
    pr = pd.read_csv(path("manual") / "precedents.csv", dtype=str)
    pr = pr[pr.verification.str.startswith("located", na=False)]
    t = tracts()
    pts = gpd.GeoDataFrame(pr, geometry=gpd.points_from_xy(pr.lon.astype(float), pr.lat.astype(float)), crs=4326).to_crs(5070)
    j = gpd.sjoin(pts, t[["geoid", "geometry"]], how="left", predicate="within")
    rows = []
    for r in j.itertuples():
        g = r.geoid if isinstance(r.geoid, str) else None
        if g is None or g not in s.index:
            rows.append({"name": r.name, "tract": "", "note": "outside the tract scope"})
            continue
        lux = "club" in str(r.type) or "luxury" in str(r.type) or "resort" in str(r.type)
        lk = "luxury" if lux else "growth_edge"
        grp = m.pgroup == m.at[g, "pgroup"]
        pct = 100 * (s.loc[grp, lk] < s.at[g, lk]).mean()
        rows.append({
            "name": r.name, "type": r.type, "tract": g, "metro": m.at[g, "pgroup_title"], "lens": lk,
            "lens_score": round(s.at[g, lk], 1), "lens_percentile_in_metro": round(pct, 1),
            "top_20pct": pct >= 80,
            "demand": bool(s.at[g, "gate_luxury_demand" if lux else "gate_demand"]),
            "supply_gap": bool(s.at[g, "gate_supply_gap"]), "buildable": bool(s.at[g, "gate_buildable"]),
            "zone": zt[lk].get(g, ""),
            "weak_measures": "; ".join(k.replace("p_", "") for k, v in s.loc[g, [c for c in s.columns if c.startswith("p_")]].items()
                                       if pd.notna(v) and v < 30),
        })
    return pd.DataFrame(rows)


def build() -> None:
    m = pd.read_csv(path("processed") / "tract_metrics.csv", dtype={"geoid": str, "county": str, "cbsa": str}).set_index("geoid")
    nb = neighbors()
    p = pctiles(m)
    s = p.join(gates(m, p))
    f = growth_front(m, p, nb)
    s = s.join(f)
    w = settings()["scoring"]["weights"]
    s["growth_edge"], s["growth_edge_coverage"] = lens(p, s.growth_front_score, w["growth_edge"])
    s["luxury"], s["luxury_coverage"] = lens(p, s.growth_front_score, w["luxury"])
    s["moratorium"] = moratoria(m)
    zg, ztg = zones(m, s, nb, "growth_edge", "gate_demand")
    zl, ztl = zones(m, s, nb, "luxury", "gate_luxury_demand")
    s["zone_growth_edge"] = ztg.reindex(s.index).fillna("")
    s["zone_luxury"] = ztl.reindex(s.index).fillna("")
    for z, key in ((zg, "zone_growth_edge"), (zl, "zone_luxury")):
        if len(z):
            mor = s[s[key] != ""].groupby(key).moratorium.apply(lambda x: " | ".join(sorted({y for v in x for y in v.split(" | ") if y})))
            z["moratorium"] = mor.reindex(z.index).fillna("")
    out = path("processed")
    s.to_csv(out / "tract_scores.csv")
    zs = pd.concat([zg.assign(lens="growth_edge"), zl.assign(lens="luxury")])
    zs.index.name = "zone"
    zs.to_csv(out / "zones.csv")
    (out / "venn.json").write_text(json.dumps({"growth_edge": venn(s, "gate_demand"),
                                               "luxury": venn(s, "gate_luxury_demand")}, indent=1))
    bt = backtest(m, s, {"growth_edge": ztg.to_dict(), "luxury": ztl.to_dict()})
    bt.to_csv(out / "backtest.csv", index=False)
    print(f"{len(s)} tracts; growth-edge zones {len(zg)}, luxury zones {len(zl)}")
    print("venn:", json.loads((out / "venn.json").read_text()))
    print(bt.to_string())


if __name__ == "__main__":
    build()
