"""Census Building Permits Survey, annual county files."""

from pipeline.fetch.base import FileSpec, Source
from pipeline.settings import settings

YEARS = settings()["supply_gap"]["permit_years"]

SOURCE = Source(
    key="bps",
    name="Building Permits Survey, county annual",
    publisher="U.S. Census Bureau",
    phase=1,
    files=[FileSpec(f"https://www2.census.gov/econ/bps/County/co{y}a.txt", f"co{y}a.txt") for y in YEARS],
)
