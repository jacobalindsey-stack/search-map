"""Hard constraints on the 30 m NLCD grid (EPSG:5070), summarized to tracts as acres.

For each 60 km land cover tile:
- developed (NLCD 2021 classes 21-24), open water (11),
- flood hazard (FEMA zones A, AE, AH, AO, V, VE, which include floodways),
- wetlands (National Wetlands Inventory, all types), protected land (PAD-US fee and easement),
- steep slope (over max_slope_pct, from 3DEP 1 arc-second elevation),
are combined so each pixel counts once. Developable = tract land minus all of them.
Also: new developed land 2016-2021, and developable land inside a public water service area and within
sewer_proximity_miles of a municipal plant with headroom (or inside a hand-supplied sewer area).

Writes data/interim/tract_constraints.csv and data/interim/constraint_coverage.json.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from shapely.geometry import box

from pipeline.fetch.spatial import NLCD_YEARS, TILE_M, nlcd_tiles
from pipeline.geo.tracts import SQM_PER_ACRE, tracts
from pipeline.settings import path, settings

RAW = path("raw")
PX_ACRES = 900 / SQM_PER_ACRE
LAYERS = ["developed", "water", "flood", "wetland", "protected", "steep"]


def load_vectors(scope) -> dict[str, gpd.GeoDataFrame]:
    bb4269 = tuple(gpd.GeoSeries([scope], crs=5070).to_crs(4269).total_bounds)
    v: dict[str, gpd.GeoDataFrame] = {}
    cov: dict[str, list] = {"nfhl_counties": [], "nfhl_missing": []}

    # FEMA flood hazard areas, county by county.
    zones = set(settings()["buildable"]["sfha_zones"])
    parts = []
    from pipeline.geo.scope import counties
    for c in counties():
        z = RAW / "nfhl" / f"NFHL_{c}C.zip"
        if not z.exists():
            cov["nfhl_missing"].append(c)
            continue
        layer = next((n for n in (pyogrio.list_layers(f"/vsizip/{z}")[:, 0]) if n.upper() == "S_FLD_HAZ_AR"), None)
        if layer is None:
            inner = [n for n in __import__("zipfile").ZipFile(z).namelist() if n.upper().endswith("S_FLD_HAZ_AR.SHP")]
            src = f"/vsizip/{z}/{inner[0]}" if inner else None
        else:
            src = f"/vsizip/{z}"
        if src is None:
            cov["nfhl_missing"].append(c)
            continue
        g = gpd.read_file(src, layer=layer, columns=["FLD_ZONE"]) if layer else gpd.read_file(src, columns=["FLD_ZONE"])
        g = g[g.FLD_ZONE.isin(zones)]
        parts.append(g.to_crs(5070)[["geometry"]])
        cov["nfhl_counties"].append(c)
    v["flood"] = pd.concat(parts) if parts else gpd.GeoDataFrame(geometry=[], crs=5070)

    # Wetlands.
    parts = []
    for s in ("GA", "NC", "SC"):
        z = RAW / "nwi" / f"{s}_geodatabase_wetlands.zip"
        if not z.exists():
            continue
        names = __import__("zipfile").ZipFile(z).namelist()
        gdb = sorted({re.match(r"(.*?\.gdb)/", n).group(1) for n in names if ".gdb/" in n})[0]
        lyr = [n for n in pyogrio.list_layers(f"/vsizip/{z}/{gdb}")[:, 0] if n.lower().endswith("_wetlands")][0]
        src = f"/vsizip/{z}/{gdb}"
        crs = pyogrio.read_info(src, layer=lyr)["crs"]
        bb = tuple(gpd.GeoSeries([scope], crs=5070).to_crs(crs).total_bounds)   # bbox must be in the layer's CRS
        g = pyogrio.read_dataframe(src, layer=lyr, columns=["WETLAND_TYPE"], bbox=bb)
        parts.append(g.to_crs(5070)[["geometry"]])
    v["wetland"] = pd.concat(parts)

    v["protected"] = pd.concat([gpd.read_file(RAW / "padus" / f"{s}.geojson") for s in ("GA", "NC", "SC")]).to_crs(5070)[["geometry"]]
    v["cws"] = pd.concat([gpd.read_file(RAW / "cws" / f"{s}.geojson") for s in ("GA", "NC", "SC")]).to_crs(5070)[["geometry"]]

    # Sewer proxy: municipal plants with headroom, buffered; hand-supplied service areas added on top.
    w = pd.read_csv(path("interim") / "wwtp.csv")
    w = w[(w.headroom_ok == True) & w.lat.notna()]
    miles = settings()["buildable"]["sewer_proximity_miles"]
    pts = gpd.GeoSeries(gpd.points_from_xy(w.lon, w.lat), crs=4326).to_crs(5070)
    sewer = [gpd.GeoDataFrame(geometry=pts.buffer(miles * 1609.344), crs=5070)]
    manual = sorted((path("manual") / "sewer").glob("*.geojson"))
    for m in manual:
        sewer.append(gpd.read_file(m).to_crs(5070)[["geometry"]])
    v["sewer"] = pd.concat(sewer)
    cov["sewer_manual_files"] = [m.name for m in manual]
    cov["wwtp_with_headroom"] = int(len(w))
    for k in v:
        v[k] = gpd.GeoDataFrame(v[k], geometry="geometry", crs=5070)
        v[k] = v[k][v[k].geometry.notna() & ~v[k].geometry.is_empty]
    return v, cov


def burn(gdf: gpd.GeoDataFrame, tile_box, shape, transform) -> np.ndarray:
    idx = list(gdf.sindex.query(tile_box, predicate="intersects"))
    if not idx:
        return np.zeros(shape, bool)
    geoms = [g for g in gdf.geometry.iloc[idx]]
    return rasterize(((g, 1) for g in geoms), out_shape=shape, transform=transform, fill=0, dtype="uint8").astype(bool)


def slope_pct(tile_box, shape, transform) -> np.ndarray | None:
    dem = np.full(shape, np.nan, dtype="float32")
    files = sorted((RAW / "dem").glob("USGS_1_*.tif"))
    hit = False
    for f in files:
        with rasterio.open(f) as src:
            b = gpd.GeoSeries([box(*src.bounds)], crs=src.crs).to_crs(5070).iloc[0]
            if not b.intersects(tile_box):
                continue
            hit = True
            tmp = np.full(shape, np.nan, dtype="float32")
            reproject(rasterio.band(src, 1), tmp, src_nodata=src.nodata, dst_transform=transform, dst_crs="EPSG:5070",
                      dst_nodata=np.nan, resampling=Resampling.bilinear)
            dem = np.where(np.isnan(dem), tmp, dem)
    if not hit:
        return None
    gy, gx = np.gradient(dem, 30.0)
    return 100 * np.hypot(gx, gy)


def build() -> pd.DataFrame:
    t = tracts().reset_index(drop=True)
    n = len(t)
    scope = t.union_all()
    vec, cov = load_vectors(scope)
    max_slope = settings()["buildable"]["max_slope_pct"]
    acc = {k: np.zeros(n + 1) for k in ["land", "new_dev", *LAYERS, "developable", "dev_water", "dev_sewer",
                                         "dev_water_sewer", "slope_known"]}
    tiles_used = 0
    for x, y in nlcd_tiles():
        f21 = RAW / "nlcd" / f"nlcd_{NLCD_YEARS[1]}_{x}_{y}.tif"
        f16 = RAW / "nlcd" / f"nlcd_{NLCD_YEARS[0]}_{x}_{y}.tif"
        if not (f21.exists() and f16.exists()):
            raise FileNotFoundError(f"missing land cover tile {f21.name}; run make fetch PHASE=2")
        with rasterio.open(f21) as r21, rasterio.open(f16) as r16:
            lc = r21.read(1)
            lc16 = r16.read(1)
            transform = r21.transform
        if lc16.shape != lc.shape:
            raise ValueError(f"tile {x},{y}: 2016 and 2021 grids differ")
        shape = lc.shape
        tile_box = box(transform.c, transform.f + transform.e * shape[0], transform.c + transform.a * shape[1], transform.f)
        tid_idx = list(t.sindex.query(tile_box, predicate="intersects"))
        if not tid_idx:
            continue
        tiles_used += 1
        tid = rasterize(((t.geometry.iloc[i], i + 1) for i in tid_idx), out_shape=shape, transform=transform,
                        fill=0, dtype="int32")
        dev21 = (lc >= 21) & (lc <= 24)
        dev16 = (lc16 >= 21) & (lc16 <= 24)
        water = lc == 11
        nodata = (lc == 0) | (lc == 250)
        m = {"developed": dev21, "water": water,
             "flood": burn(vec["flood"], tile_box, shape, transform),
             "wetland": burn(vec["wetland"], tile_box, shape, transform),
             "protected": burn(vec["protected"], tile_box, shape, transform)}
        sl = slope_pct(tile_box, shape, transform)
        m["steep"] = (sl > max_slope) if sl is not None else np.zeros(shape, bool)
        slope_known = ~np.isnan(sl) if sl is not None else np.zeros(shape, bool)
        blocked = np.zeros(shape, bool)
        for k in LAYERS:
            blocked |= m[k]
        land = (tid > 0) & ~nodata
        developable = land & ~blocked
        in_water = burn(vec["cws"], tile_box, shape, transform)
        in_sewer = burn(vec["sewer"], tile_box, shape, transform)
        new_dev = dev21 & ~dev16 & land

        def add(key, mask):
            acc[key] += np.bincount(tid[mask], minlength=n + 1)

        add("land", land)
        add("new_dev", new_dev)
        for k in LAYERS:
            add(k, m[k] & land)
        add("developable", developable)
        add("dev_water", developable & in_water)
        add("dev_sewer", developable & in_sewer)
        add("dev_water_sewer", developable & in_water & in_sewer)
        add("slope_known", slope_known & land)
        print(f"tile {x},{y} done", flush=True)

    out = pd.DataFrame({f"{k}_acres": acc[k][1:] * PX_ACRES for k in acc}, index=t.geoid.values)
    out.index.name = "geoid"
    out["slope_coverage"] = out.slope_known_acres / out.land_acres.where(out.land_acres > 0)
    out = out.drop(columns=["slope_known_acres"])
    out.to_csv(path("interim") / "tract_constraints.csv")
    cov["tiles"] = tiles_used
    (path("interim") / "constraint_coverage.json").write_text(json.dumps(cov, indent=1))
    return out


if __name__ == "__main__":
    o = build()
    print(o.describe().round(0).T)
