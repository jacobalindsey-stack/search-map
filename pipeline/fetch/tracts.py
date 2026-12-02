"""Phase 2 Census geography: 2020 tracts (TIGER/Line 2024), display tracts, ZCTAs, coastline, area water for
tract-scope counties, the 2010-to-2020 tract relationship file, and place-level permits."""

from pipeline.fetch.base import FileSpec, Source
from pipeline.settings import settings, state_fips

T = "https://www2.census.gov/geo/tiger"


def zip_magic(head: bytes):
    return None if head[:2] == b"PK" else "not a zip file"


def _areawater_files():
    from pipeline.geo.scope import counties
    return [FileSpec(f"{T}/TIGER2024/AREAWATER/tl_2024_{c}_areawater.zip", f"tl_2024_{c}_areawater.zip", zip_magic)
            for c in counties()]


TRACTS = Source(
    key="tracts",
    name="TIGER/Line 2024 census tracts (2020 tracts) and 2024 cartographic tracts",
    publisher="U.S. Census Bureau",
    phase=2,
    files=([FileSpec(f"{T}/TIGER2024/TRACT/tl_2024_{s}_tract.zip", f"tl_2024_{s}_tract.zip", zip_magic)
            for s in state_fips()]
           + [FileSpec(f"{T}/GENZ2024/shp/cb_2024_{s}_tract_500k.zip", f"cb_2024_{s}_tract_500k.zip", zip_magic)
              for s in state_fips()]
           + [FileSpec("https://www2.census.gov/geo/docs/maps-data/data/rel2020/tract/tab20_tract20_tract10_natl.txt",
                       "tab20_tract20_tract10_natl.txt")]),
)

ZCTA = Source(
    key="zcta",
    name="Cartographic ZIP Code Tabulation Areas, 2020",
    publisher="U.S. Census Bureau",
    phase=2,
    files=[FileSpec(f"{T}/GENZ2020/shp/cb_2020_us_zcta520_500k.zip", "cb_2020_us_zcta520_500k.zip", zip_magic)],
)

WATER = Source(
    key="water",
    name="TIGER/Line 2024 coastline and area water (tract-scope counties)",
    publisher="U.S. Census Bureau",
    phase=2,
    files=[FileSpec(f"{T}/TIGER2024/COASTLINE/tl_2024_us_coastline.zip", "tl_2024_us_coastline.zip", zip_magic)],
)

PLACE_PERMITS = Source(
    key="bps_place",
    name="Building Permits Survey, place annual files, South Region",
    publisher="U.S. Census Bureau",
    phase=2,
    files=[FileSpec(f"https://www2.census.gov/econ/bps/Place/South%20Region/so{y}a.txt", f"so{y}a.txt")
           for y in settings()["supply_gap"]["permit_years"]],
)


def add_areawater():
    WATER.files += _areawater_files()
