"""Census cartographic boundary files (states, counties, CBSAs) and the CBSA delineation list."""

from pipeline.fetch.base import FileSpec, Source

YEAR = 2024
BASE = f"https://www2.census.gov/geo/tiger/GENZ{YEAR}/shp"


def zip_magic(head: bytes):
    return None if head[:2] == b"PK" else "not a zip file"


SOURCE = Source(
    key="boundaries",
    name=f"Cartographic boundary files {YEAR} (1:500,000) and CBSA delineation (July 2023)",
    publisher="U.S. Census Bureau",
    phase=1,
    files=[
        FileSpec(f"{BASE}/cb_{YEAR}_us_state_500k.zip", f"cb_{YEAR}_us_state_500k.zip", zip_magic),
        FileSpec(f"{BASE}/cb_{YEAR}_us_county_500k.zip", f"cb_{YEAR}_us_county_500k.zip", zip_magic),
        FileSpec(f"{BASE}/cb_{YEAR}_us_cbsa_500k.zip", f"cb_{YEAR}_us_cbsa_500k.zip", zip_magic),
        FileSpec("https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/"
                 "delineation-files/list1_2023.xlsx", "list1_2023.xlsx", zip_magic),
    ],
)
