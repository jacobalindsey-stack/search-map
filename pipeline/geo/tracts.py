"""Tract geometry for the tract model: 2020 tracts in the scope counties, with area, CBSA, percentile group,
neighbors and representative points. Writes data/interim/tracts.parquet (EPSG:5070)."""

from __future__ import annotations

from functools import lru_cache

import geopandas as gpd
import pandas as pd

from pipeline.geo.scope import counties as scope_counties
from pipeline.settings import path, settings, state_fips

SQM_PER_ACRE = 4046.8564224


@lru_cache(maxsize=1)
def tracts() -> gpd.GeoDataFrame:
    out = path("interim") / "tracts.parquet"
    if out.exists():
        return gpd.read_parquet(out)
    parts = []
    for s in state_fips():
        g = gpd.read_file(path("raw") / "tracts" / f"tl_2024_{s}_tract.zip")
        parts.append(g[["GEOID", "STATEFP", "COUNTYFP", "ALAND", "AWATER", "geometry"]])
    g = pd.concat(parts)
    g["county"] = g.STATEFP + g.COUNTYFP
    g = g[g.county.isin(scope_counties())].to_crs(5070).rename(columns={"GEOID": "geoid"})
    g["acres"] = g.geometry.area / SQM_PER_ACRE
    g["land_acres"] = g.ALAND / SQM_PER_ACRE
    states = settings()["project"]["states"]
    g["state"] = g.STATEFP.map(lambda s: states[s]["abbr"])

    d = pd.read_excel(path("raw") / "boundaries" / "list1_2023.xlsx", header=2, dtype=str)
    d = d.dropna(subset=["FIPS State Code", "FIPS County Code"])
    d["county"] = d["FIPS State Code"].str.zfill(2) + d["FIPS County Code"].str.zfill(3)
    metro = d[d["Metropolitan/Micropolitan Statistical Area"].str.startswith("Metropolitan")]
    g = g.merge(metro[["county", "CBSA Code", "CBSA Title"]].rename(columns={"CBSA Code": "cbsa", "CBSA Title": "cbsa_title"}),
                on="county", how="left")
    # Percentile group: the metro (CBSA) for metro tracts, "Rural SC" etc. for the rest (micropolitan counted as rural).
    g["pgroup"] = g.cbsa.fillna("rural-" + g.state)
    g["pgroup_title"] = g.cbsa_title.fillna("Rural " + g.state)
    pt = g.representative_point()
    g["x"], g["y"] = pt.x, pt.y
    ll = gpd.GeoSeries(pt, crs=5070).to_crs(4326)
    g["lon"], g["lat"] = ll.x.round(5), ll.y.round(5)
    g = g.drop(columns=["STATEFP", "COUNTYFP"]).sort_values("geoid").reset_index(drop=True)
    g = gpd.GeoDataFrame(g, geometry="geometry", crs=5070)
    g.to_parquet(out)
    return g


def neighbors(g: gpd.GeoDataFrame | None = None) -> dict[str, list[str]]:
    """Queen contiguity by tract GEOID."""
    from libpysal.weights import Queen
    g = tracts() if g is None else g
    w = Queen.from_dataframe(g, use_index=False, silence_warnings=True)
    ids = g.geoid.tolist()
    return {ids[i]: [ids[j] for j in w.neighbors[i]] for i in range(len(ids))}


if __name__ == "__main__":
    t = tracts()
    print(len(t), "tracts;", t.groupby("state").size().to_dict(), "; groups:", t.pgroup_title.value_counts().to_dict())
