"""IRS Statistics of Income county-to-county migration, inflow and outflow files."""

from pipeline.fetch.base import FileSpec, Source
from pipeline.settings import settings

PAIRS = settings()["demand"]["irs_migration_years"]
BASE = "https://www.irs.gov/pub/irs-soi"

SOURCE = Source(
    key="irs",
    name="SOI Tax Stats, county-to-county migration",
    publisher="Internal Revenue Service, Statistics of Income",
    phase=1,
    files=[FileSpec(f"{BASE}/county{d}{p}.csv", f"county{d}{p}.csv") for p in PAIRS for d in ("inflow", "outflow")],
)
