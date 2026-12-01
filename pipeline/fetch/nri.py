"""FEMA National Risk Index, county table.

FEMA retired the standalone NRI site; its pages now redirect to the Resilience Analysis and Planning Tool
(RAPT) on fema.gov (checked Dec 1, 2026). This source tries the old direct URL and, if that fails, looks for a
file downloaded by hand.
"""

from __future__ import annotations

from dataclasses import replace

from pipeline.fetch.base import FileSpec, Result, Source, fetch_source

URL = ("https://hazards.fema.gov/nri/Content/StaticDocuments/DataDownload//NRI_Table_Counties/"
       "NRI_Table_Counties.zip")

INSTRUCTIONS = (
    "Download by hand: the NRI now lives in FEMA's Resilience Analysis and Planning Tool (https://www.fema.gov/rapt). "
    "Download the National Risk Index county table (CSV, all counties) and the census tract table if offered. "
    "Upload the file(s) to this session; they go in data/raw/nri/."
)


def build(src: Source, force: bool) -> list[Result]:
    manual = replace(src, manual=True, builder=None)
    found = fetch_source(manual)
    if found and found[0].status != "missing":
        return found
    auto = replace(src, builder=None, files=[FileSpec(URL, "NRI_Table_Counties.zip",
                                                      lambda h: None if h[:2] == b"PK" else "not a zip file")])
    res = fetch_source(auto, force)
    if res and res[0].status == "failed":
        why = ("the old link now redirects to FEMA's RAPT page" if "fema.gov" in res[0].detail
               else res[0].detail)
        return [Result(src.key, "NRI county table", "missing", f"Direct download failed ({why}). {INSTRUCTIONS}")]
    return res


SOURCE = Source(
    key="nri",
    name="National Risk Index, county table",
    publisher="Federal Emergency Management Agency",
    phase=1,
    manual_pattern="*",
    manual_instructions=INSTRUCTIONS,
    builder=build,
)
