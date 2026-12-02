"""Tract-model scope: which counties get the Level 2 tract model.

All counties in `scope.tract_states_whole`, plus every GA, NC or SC county in a CBSA listed in
`scope.tract_cbsas` (July 2023 delineation).
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from pipeline.settings import path, settings, state_fips


@lru_cache(maxsize=1)
def counties() -> list[str]:
    sc = settings()["scope"]
    d = pd.read_excel(path("raw") / "boundaries" / "list1_2023.xlsx", header=2, dtype=str)
    d = d.dropna(subset=["FIPS State Code", "FIPS County Code"])
    d["geoid"] = d["FIPS State Code"].str.zfill(2) + d["FIPS County Code"].str.zfill(3)
    in_cbsa = set(d.loc[d["CBSA Code"].isin(sc["tract_cbsas"]) & d["FIPS State Code"].isin(state_fips()), "geoid"])
    import geopandas as gpd
    c = gpd.read_file(path("raw") / "boundaries" / "cb_2024_us_county_500k.zip", columns=["GEOID", "STATEFP"],
                      ignore_geometry=True)
    whole = set(c.loc[c.STATEFP.isin(sc["tract_states_whole"]), "GEOID"])
    return sorted(whole | in_cbsa)


def bbox_4326(pad: float = 0.05) -> tuple[float, float, float, float]:
    import geopandas as gpd
    c = gpd.read_file(path("raw") / "boundaries" / "cb_2024_us_county_500k.zip")
    c = c[c.GEOID.isin(counties())]
    x0, y0, x1, y1 = c.total_bounds
    return x0 - pad, y0 - pad, x1 + pad, y1 + pad


def scope_geometry(crs: int = 5070):
    import geopandas as gpd
    c = gpd.read_file(path("raw") / "boundaries" / "cb_2024_us_county_500k.zip")
    return c[c.GEOID.isin(counties())].to_crs(crs)
