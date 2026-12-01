"""Basemap layers: interstates and U.S. highways, places, and city population for place labels."""

from pipeline.fetch.base import FileSpec, Source
from pipeline.settings import state_fips

T = "https://www2.census.gov/geo/tiger"


def zip_magic(head: bytes):
    return None if head[:2] == b"PK" else "not a zip file"


SOURCE = Source(
    key="basemap",
    name="TIGER/Line 2024 primary and secondary roads, 2024 cartographic place boundaries, and city "
         "population estimates (vintage 2025)",
    publisher="U.S. Census Bureau",
    phase=1,
    files=(
        [FileSpec(f"{T}/TIGER2024/PRISECROADS/tl_2024_{s}_prisecroads.zip", f"tl_2024_{s}_prisecroads.zip", zip_magic)
         for s in state_fips()]
        + [FileSpec(f"{T}/GENZ2024/shp/cb_2024_{s}_place_500k.zip", f"cb_2024_{s}_place_500k.zip", zip_magic)
           for s in state_fips()]
        + [FileSpec("https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/"
                    "sub-est2025.csv", "sub-est2025.csv")]
    ),
)
