"""Phase 2 spatial sources that are fetched in pieces: land cover tiles, county flood maps, map-service layers
and elevation tiles. Each piece is cached and checksummed like any other file."""

from __future__ import annotations

import json
import math
import time

import requests

from pipeline.fetch import base
from pipeline.fetch.base import FetchError, FileSpec, Result, Source
from pipeline.settings import path

# ---------- NLCD land cover via MRLC's coverage service (WCS 2.0.1) ----------

NLCD_YEARS = (2016, 2021)
NLCD_WCS = "https://www.mrlc.gov/geoserver/mrlc_download/wcs"
TILE_M = 60_000          # 2,000 x 2,000 pixels at 30 m
GRID_OFFSET = 15         # NLCD pixel edges sit at 15 m past a multiple of 30 in EPSG:5070


def nlcd_tiles():
    """Tiles (x0, y0) on the NLCD grid that intersect the tract-scope counties."""
    from shapely.geometry import box
    from pipeline.geo.scope import scope_geometry
    g = scope_geometry(5070)
    shape = g.union_all().buffer(2_000)
    x0, y0, x1, y1 = shape.bounds
    sx = math.floor((x0 - GRID_OFFSET) / TILE_M) * TILE_M + GRID_OFFSET
    sy = math.floor((y0 - GRID_OFFSET) / TILE_M) * TILE_M + GRID_OFFSET
    out = []
    x = sx
    while x < x1:
        y = sy
        while y < y1:
            if shape.intersects(box(x, y, x + TILE_M, y + TILE_M)):
                out.append((int(x), int(y)))
            y += TILE_M
        x += TILE_M
    return out


def tiff_magic(head: bytes):
    return None if head[:4] in (b"II*\x00", b"MM\x00*") else "not a GeoTIFF (service error?)"


def nlcd_build(src: Source, force: bool) -> list[Result]:
    files = []
    for year in NLCD_YEARS:
        cov = f"mrlc_download__NLCD_{year}_Land_Cover_L48"
        for x, y in nlcd_tiles():
            url = (f"{NLCD_WCS}?service=WCS&version=2.0.1&request=GetCoverage&coverageId={cov}"
                   f"&subset=X({x},{x + TILE_M})&subset=Y({y},{y + TILE_M})&format=image/geotiff")
            files.append(FileSpec(url, f"nlcd_{year}_{x}_{y}.tif", tiff_magic))
    return _fetch_specs(src, files, force, quiet=True)


NLCD = Source(
    key="nlcd",
    name="NLCD land cover 2016 and 2021 (CONUS, 30 m), clipped to the tract scope in 60 km tiles",
    publisher="U.S. Geological Survey, Multi-Resolution Land Characteristics Consortium",
    phase=2,
    builder=nlcd_build,
)

# ---------- FEMA National Flood Hazard Layer, county downloads ----------


def nfhl_build(src: Source, force: bool) -> list[Result]:
    from pipeline.geo.scope import counties
    files = [FileSpec(f"https://msc.fema.gov/portal/downloadProduct?productID=NFHL_{c}C", f"NFHL_{c}C.zip",
                      lambda h: None if h[:2] == b"PK" else "not a zip file (no countywide product?)")
             for c in counties()]
    return _fetch_specs(src, files, force, quiet=True)


NFHL = Source(
    key="nfhl",
    name="FEMA National Flood Hazard Layer, countywide downloads (tract-scope counties)",
    publisher="Federal Emergency Management Agency",
    phase=2,
    builder=nfhl_build,
)

# ---------- ArcGIS feature services (paged GeoJSON) ----------


def arcgis_pages(layer_url: str, where: str, out_fields: str, page: int = 1000):
    s = requests.Session()
    s.headers["User-Agent"] = base.USER_AGENT
    offset = 0
    while True:
        params = {"where": where, "outFields": out_fields, "returnGeometry": "true", "outSR": 4326,
                  "f": "geojson", "resultOffset": offset, "resultRecordCount": page, "orderByFields": "OBJECTID"}
        for attempt in range(4):
            try:
                r = s.get(f"{layer_url}/query", params=params, timeout=(30, 300))
                r.raise_for_status()
                data = r.json()
                if "error" in data:
                    raise FetchError(str(data["error"]))
                break
            except (requests.RequestException, ValueError, FetchError) as e:
                if attempt == 3:
                    raise FetchError(f"{layer_url}: {e}")
                time.sleep(2 ** attempt)
        feats = data.get("features", [])
        yield feats
        if len(feats) < page and not data.get("properties", {}).get("exceededTransferLimit"):
            break
        offset += len(feats)


def arcgis_builder(layer_url: str, queries: dict[str, str], out_fields: str):
    def build(src: Source, force: bool) -> list[Result]:
        folder = path("raw") / src.key
        folder.mkdir(parents=True, exist_ok=True)
        manifest = base.load_manifest()
        out = []
        for name, where in queries.items():
            dest = folder / f"{name}.geojson"
            if not force and base.is_cached(manifest, dest):
                out.append(Result(src.key, dest.name, "cached"))
                continue
            try:
                feats = [f for page in arcgis_pages(layer_url, where, out_fields) for f in page]
            except FetchError as e:
                out.append(Result(src.key, dest.name, "failed", str(e)))
                continue
            dest.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
            base.record(manifest, dest, f"{layer_url}/query?where={where}", {"features": len(feats)})
            base.save_manifest(manifest)
            out.append(Result(src.key, dest.name, "downloaded", f"{len(feats):,} features"))
        return out
    return build


PADUS_URL = ("https://services.arcgis.com/v01gqwM5QqNysAAi/ArcGIS/rest/services/"
             "Protection_Mechanism_Category_PADUS/FeatureServer/0")
PADUS = Source(
    key="padus",
    name="PAD-US 4.1, protection mechanism category layer (fee and easement), GA, NC and SC",
    publisher="U.S. Geological Survey, Gap Analysis Project",
    phase=2,
    builder=arcgis_builder(PADUS_URL, {s: f"State_Nm='{s}' AND Category IN ('Fee','Easement')" for s in ("GA", "NC", "SC")},
                           "OBJECTID,Category,Own_Type,Mang_Type,Des_Tp,Unit_Nm,GAP_Sts,Pub_Access,GIS_Acres"),
)

CWS_URL = "https://services.arcgis.com/cJ9YHowT8TU7DUyn/arcgis/rest/services/Water_System_Boundaries/FeatureServer/0"
CWS = Source(
    key="cws",
    name="EPA public water system service area boundaries (community water systems), GA, NC and SC",
    publisher="U.S. Environmental Protection Agency",
    phase=2,
    builder=arcgis_builder(CWS_URL, {s: f"PWSID LIKE '{s}%'" for s in ("GA", "NC", "SC")},
                           "OBJECTID,PWSID,PWS_Name,Population_Served_Count,Service_Area_Type,Data_Provider_Type,"
                           "Model_Method,Verification_Status"),
)

# ---------- USGS 3DEP 1 arc-second elevation tiles ----------


def dem_build(src: Source, force: bool) -> list[Result]:
    from pipeline.geo.scope import bbox_4326
    x0, y0, x1, y1 = bbox_4326()
    files = []
    for lat in range(math.floor(y0) + 1, math.ceil(y1) + 1):        # tile name = its north edge
        for lon in range(math.floor(x0), math.ceil(x1)):             # and its west edge
            n = f"n{lat:02d}w{-lon:03d}"
            files.append(FileSpec(f"https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/{n}/USGS_1_{n}.tif",
                                  f"USGS_1_{n}.tif", tiff_magic))
    return _fetch_specs(src, files, force, quiet=True)


DEM = Source(
    key="dem",
    name="USGS 3DEP 1 arc-second (about 30 m) elevation tiles covering the tract scope",
    publisher="U.S. Geological Survey, 3D Elevation Program",
    phase=2,
    builder=dem_build,
)


def _fetch_specs(src: Source, files: list[FileSpec], force: bool, quiet: bool = False) -> list[Result]:
    from dataclasses import replace
    res = base.fetch_source(replace(src, builder=None, files=files), force)
    if not quiet:
        return res
    # Summarize: many small pieces.
    counts: dict[str, int] = {}
    for r in res:
        counts[r.status] = counts.get(r.status, 0) + 1
    # A missing piece (no countywide flood product, an all-ocean elevation tile) is "unavailable", not a failure.
    for r in res:
        if r.status == "failed" and ("HTTP 404" in r.detail or "not a zip" in r.detail or "not a GeoTIFF" in r.detail):
            r.status = "unavailable"
    out = [r for r in res if r.status in ("failed", "unavailable")]
    out.append(Result(src.key, f"{len(files)} pieces", "cached" if counts.get("cached") == len(files) else "downloaded",
                      ", ".join(f"{v} {k}" for k, v in counts.items())))
    return out
