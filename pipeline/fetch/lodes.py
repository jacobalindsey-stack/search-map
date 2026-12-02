"""LEHD LODES8 workplace area characteristics (all jobs) and block geography crosswalk (block coordinates)."""

from pipeline.fetch.base import FileSpec, Source
from pipeline.settings import settings

YEAR = 2024
B = "https://lehd.ces.census.gov/data/lodes/LODES8"
STATES = ["ga", "nc", "sc"]

SOURCE = Source(
    key="lodes",
    name=f"LODES8 workplace area characteristics {YEAR}, all jobs, and block crosswalk",
    publisher="U.S. Census Bureau, Longitudinal Employer-Household Dynamics",
    phase=2,
    files=([FileSpec(f"{B}/{s}/wac/{s}_wac_S000_JT00_{YEAR}.csv.gz", f"{s}_wac_S000_JT00_{YEAR}.csv.gz") for s in STATES]
           + [FileSpec(f"{B}/{s}/{s}_xwalk.csv.gz", f"{s}_xwalk.csv.gz") for s in STATES]),
)
