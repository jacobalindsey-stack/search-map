"""American Community Survey 5-year estimates, bulk table-based summary files.

One pipe-delimited file per table, covering every geography in the country (county and tract included), with
estimates (_E) and margins of error (_M). No API key needed. The Census API was tried first but refuses all
keyless requests from this workspace (redirect to missing_key.html, Dec 1, 2026).

- 2020-2024: summary_file/2024/table-based-SF/data/5YRData/
- 2016-2020: summary_file/2020/prototype/5YRData/ (Census published the table-based format for 2020 as a
  "prototype"; the official 2020 release is the older sequence-based format).
"""

from __future__ import annotations

from pipeline.fetch.base import FileSpec, Source
from pipeline.settings import settings

BASE = "https://www2.census.gov/programs-surveys/acs/summary_file"

TABLES = {
    "B01001": "Sex by age (65+ is summed from it)",
    "B11001": "Households",
    "B19001": "Household income brackets",
    "B19013": "Median household income",
    "B25003": "Tenure",
    "B25004": "Vacancy status (seasonal or occasional use)",
    "B25075": "Owner-occupied value brackets ($1M+)",
    "B25077": "Median owner-occupied value",
}


def folder(year: int) -> str:
    if year == 2020:
        return f"{BASE}/2020/prototype/5YRData"
    return f"{BASE}/{year}/table-based-SF/data/5YRData"


def header_check(head: bytes):
    return None if head.startswith(b"GEO_ID|") else "unexpected header (expected GEO_ID|...)"


def windows() -> list[int]:
    w = settings()["demand"]["growth_window"]
    return [int(w["start"]), int(w["end"])]


SOURCE = Source(
    key="acs",
    name="American Community Survey 5-year estimates, table-based summary files",
    publisher="U.S. Census Bureau",
    phase=1,
    files=[FileSpec(f"{folder(y)}/acsdt5y{y}-{t.lower()}.dat", f"acsdt5y{y}-{t.lower()}.dat", header_check)
           for y in windows() for t in TABLES],
)

DOCS = Source(
    key="acs_docs",
    name="ACS table shells (line labels for both windows)",
    publisher="U.S. Census Bureau",
    phase=1,
    files=[
        FileSpec(f"{BASE}/2024/table-based-SF/documentation/ACS20245YR_Table_Shells.txt", "ACS20245YR_Table_Shells.txt"),
        FileSpec(f"{BASE}/2020/prototype/ACS2020_Table_Shells.csv", "ACS2020_Table_Shells.csv"),
    ],
)
