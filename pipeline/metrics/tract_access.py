"""Jobs within commute, supply-gap and luxury measures for tracts.

- Jobs: LODES workplace jobs (all jobs, C000) at block points, summed within a straight-line radius of each
  tract's representative point. Radius = speed x minutes / circuity (defaults 40 mph, 45 minutes, 1.3).
  Jobs in other states are not counted (GA, NC and SC only).
- Permits per new household: by permit-issuing jurisdiction. A tract takes the value of the city or town that
  covers most of its land if that place issues permits; otherwise its county's unincorporated area.
- Price vs. income: FHFA tract index change (5 years to the latest year) minus ACS median income change.
- ZIP measures (Zillow top tier now; Redfin months of supply once downloaded) are spread to tracts by the share
  of each tract's area in each ZIP Code Tabulation Area.
- Luxury: distance to ocean or tidal shoreline, to lakes of at least lake_min_acres, and to the nearest
  located luxury community.
"""

from __future__ import annotations

import gzip

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from pipeline.geo.tracts import SQM_PER_ACRE, tracts
from pipeline.settings import path, settings, state_fips

M_PER_MI = 1609.344
RAW = path("raw")


# ---------------- jobs ----------------

def jobs_within(minutes: float) -> pd.Series:
    d = settings()["demand"]
    radius_m = d["commute_speed_mph"] * minutes / 60 / d["commute_circuity"] * M_PER_MI
    pts, jobs = [], []
    for s in ("ga", "nc", "sc"):
        wac = pd.read_csv(RAW / "lodes" / f"{s}_wac_S000_JT00_2024.csv.gz", dtype={"w_geocode": str},
                          usecols=["w_geocode", "C000"])
        with gzip.open(RAW / "lodes" / f"{s}_xwalk.csv.gz", "rt") as f:
            xw = pd.read_csv(f, dtype={"tabblk2020": str}, usecols=["tabblk2020", "blklatdd", "blklondd"])
        m = wac.merge(xw, left_on="w_geocode", right_on="tabblk2020", how="left")
        if m.blklatdd.isna().any():
            raise ValueError(f"{s}: {m.blklatdd.isna().sum()} job blocks have no coordinates")
        pts.append(gpd.points_from_xy(m.blklondd, m.blklatdd, crs=4326).to_crs(5070))
        jobs.append(m.C000.values)
    xy = np.concatenate([np.c_[p.x, p.y] for p in pts])
    j = np.concatenate(jobs)
    tree = cKDTree(xy)
    t = tracts()
    idx = tree.query_ball_point(np.c_[t.x, t.y], r=radius_m)
    return pd.Series([j[i].sum() for i in idx], index=t.geoid.values)


# ---------------- permits by jurisdiction ----------------

def place_permits() -> pd.DataFrame:
    yrs = [y for y in settings()["supply_gap"]["permit_years"] if y >= 2021]
    frames = []
    for y in yrs:
        f = pd.read_csv(RAW / "bps_place" / f"so{y}a.txt", header=None, skiprows=3, dtype=str)
        f = f[f[1].isin(state_fips())]
        units = f[[18, 21, 24, 27]].apply(pd.to_numeric, errors="coerce").sum(axis=1)
        frames.append(pd.DataFrame({"state": f[1], "county3": f[3].str.strip(), "place": f[5].str.strip(),
                                    "name": f[16].str.strip(), "units": units, "year": y}))
    p = pd.concat(frames)
    return p.groupby(["state", "county3", "place"]).agg(name=("name", "last"), units=("units", "sum"),
                                                          years=("year", "nunique")).reset_index()


def jurisdiction_permits(county_metrics: pd.DataFrame) -> pd.DataFrame:
    """One row per tract: jurisdiction name, permits 2021-2025, estimated new households, permits per new hh."""
    t = tracts()
    perm = place_permits()
    perm["county"] = perm.state + perm.county3
    pep = pd.read_csv(RAW / "basemap" / "sub-est2025.csv", dtype=str, encoding="latin1")
    pep = pep[pep.STATE.isin(state_fips())]
    for c in ("POPESTIMATE2020", "POPESTIMATE2025"):
        pep[c] = pd.to_numeric(pep[c])
    pep["chg"] = pep.POPESTIMATE2025 - pep.POPESTIMATE2020
    whole = pep[pep.SUMLEV == "162"].assign(placefp=lambda x: x.STATE + x.PLACE).set_index("placefp").chg
    parts = pep[pep.SUMLEV == "157"].assign(placefp=lambda x: x.STATE + x.PLACE, county=lambda x: x.STATE + x.COUNTY)

    # Places that issue their own permits (and appear in the place estimates).
    issuing = perm[~perm.place.isin(["00000", "99990"])].copy()
    issuing["placefp"] = issuing.state + issuing.place
    issuing = issuing[issuing.placefp.isin(whole.index)]

    # Tract -> place by largest land overlap (>= 50% of the tract).
    places = pd.concat([gpd.read_file(RAW / "basemap" / f"cb_2024_{s}_place_500k.zip")[["GEOID", "geometry"]]
                        for s in state_fips()]).to_crs(5070)
    places = places[places.GEOID.isin(issuing.placefp)]
    ov = gpd.overlay(t[["geoid", "geometry"]], places, how="intersection", keep_geom_type=True)
    ov["a"] = ov.area
    ov = ov.sort_values("a", ascending=False).drop_duplicates("geoid")
    ov = ov.merge(t[["geoid", "acres"]], on="geoid")
    ov = ov[ov.a / SQM_PER_ACRE >= 0.5 * ov.acres]
    tract_place = ov.set_index("geoid").GEOID

    pphh = county_metrics.persons_per_hh
    rows = {}
    # Place jurisdictions.
    for r in issuing.itertuples():
        rows[("place", r.placefp)] = {"jurisdiction": r.name, "units": r.units, "pop_change": whole[r.placefp],
                                      "pphh": pphh.get(r.county)}
    # County remainder: county change minus the parts of issuing places inside the county.
    for county in t.county.unique():
        cm = county_metrics.loc[county]
        issuing_here = set(issuing.placefp)
        in_parts = parts[(parts.county == county) & parts.placefp.isin(issuing_here)].chg.sum()
        rem = perm[(perm.county == county) & perm.place.isin(["00000", "99990"])]
        units = rem.units.sum() if len(rem) else np.nan
        rows[("county", county)] = {"jurisdiction": f"{cm['name']} (unincorporated and non-issuing places)",
                                    "units": units, "pop_change": cm.pop_growth_abs - in_parts, "pphh": pphh[county]}
    j = pd.DataFrame.from_dict(rows, orient="index")
    j["est_new_hh"] = j.pop_change / j.pphh
    j["permits_per_new_hh"] = (j.units / j.est_new_hh).where(j.est_new_hh > 25)   # tiny bases are unstable
    keys = [("place", tract_place[g]) if g in tract_place.index else ("county", c) for g, c in zip(t.geoid, t.county)]
    out = j.loc[keys].reset_index(drop=True)
    out.index = t.geoid.values
    return out[["jurisdiction", "units", "est_new_hh", "permits_per_new_hh"]].rename(
        columns={"units": "jur_permits_2021_2025", "est_new_hh": "jur_est_new_hh"})


# ---------------- prices ----------------

def fhfa_tract() -> pd.DataFrame:
    f = pd.read_csv(RAW / "fhfa_tract" / "hpi_at_tract.csv", dtype={"tract": str})
    f = f[f.tract.str[:2].isin(state_fips())]
    f["hpi"] = pd.to_numeric(f.hpi, errors="coerce")
    last = int(f.year.max())
    w = f.pivot_table(index="tract", columns="year", values="hpi")
    out = pd.DataFrame({"hpi_growth_pct": 100 * (w[last] / w[last - 5] - 1)})
    out.attrs["years"] = (last - 5, last)
    return out


def zip_to_tract(values: pd.Series) -> pd.Series:
    """Area-weighted mean of ZIP-level values over each tract (ZCTA 2020 boundaries)."""
    t = tracts()[["geoid", "geometry"]]
    z = gpd.read_file(RAW / "zcta" / "cb_2020_us_zcta520_500k.zip", bbox=tuple(t.to_crs(4269).total_bounds))
    z = z[["ZCTA5CE20", "geometry"]].to_crs(5070)
    z = z[z.ZCTA5CE20.isin(values.dropna().index)]
    ov = gpd.overlay(t, z, how="intersection", keep_geom_type=True)
    ov["w"] = ov.area
    ov["v"] = ov.ZCTA5CE20.map(values)
    g = ov.groupby("geoid").apply(lambda d: np.average(d.v, weights=d.w), include_groups=False)
    return g.reindex(t.geoid.values)


def zillow_top_tier() -> tuple[pd.Series, str]:
    z = pd.read_csv(RAW / "zillow" / "Zip_zhvi_top_tier.csv", dtype={"RegionName": str})
    z = z[z.State.isin(["GA", "NC", "SC"])]
    months = [c for c in z.columns if c[:2] == "20"]
    last = max(months)
    s = z.set_index(z.RegionName.str.zfill(5))[last]
    return s, last


# ---------------- luxury distances ----------------

def water_layers() -> tuple[gpd.GeoSeries, gpd.GeoSeries]:
    t = tracts()
    files = sorted((RAW / "water").glob("tl_2024_*_areawater.zip"))
    aw = pd.concat([gpd.read_file(f)[["MTFCC", "FULLNAME", "geometry"]] for f in files]).to_crs(5070)
    tidal = aw[aw.MTFCC.isin(["H2051", "H2053"])].geometry          # bay/estuary/sound, ocean/sea
    coast = gpd.read_file(RAW / "water" / "tl_2024_us_coastline.zip",
                          bbox=tuple(t.to_crs(4269).total_bounds)).to_crs(5070).geometry
    shore = pd.concat([tidal.boundary, coast])
    lakes = aw[aw.MTFCC.isin(["H2030", "H2040"])]                   # lake/pond, reservoir
    merged = gpd.GeoSeries(lakes.geometry.union_all(), crs=5070).explode(index_parts=False)
    big = merged[merged.area / SQM_PER_ACRE >= settings()["luxury"]["lake_min_acres"]]
    return gpd.GeoSeries(shore.values, crs=5070), big


def distance_mi(geoms: gpd.GeoSeries, target: gpd.GeoSeries) -> pd.Series:
    if target.empty:
        return pd.Series(np.nan, index=geoms.index)
    # Split multi-part shapes and simplify to 50 m so the spatial index can prune candidates.
    tgt = gpd.GeoDataFrame(geometry=target.values, crs=5070).explode(index_parts=False)
    tgt["geometry"] = tgt.geometry.simplify(50)
    src = gpd.GeoDataFrame(geometry=geoms.values, crs=5070)
    j = gpd.sjoin_nearest(src, tgt, distance_col="d").groupby(level=0).d.min()
    return (j / M_PER_MI).reindex(range(len(geoms))).set_axis(geoms.index)


def luxury_communities() -> gpd.GeoSeries:
    d = pd.read_csv(path("manual") / "luxury_communities.csv", dtype=str)
    d = d[d.verification.str.startswith("located", na=False)]
    return gpd.GeoSeries(gpd.points_from_xy(d.lon.astype(float), d.lat.astype(float)), crs=4326).to_crs(5070)
