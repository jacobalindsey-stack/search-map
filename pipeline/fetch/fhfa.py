"""FHFA House Price Index, annual, county (Phase 1) and tract (Phase 2, developmental)."""

from pipeline.fetch.base import FileSpec, Source

BASE = "https://www.fhfa.gov/hpi/download/annual"

SOURCE = Source(
    key="fhfa",
    name="FHFA annual House Price Index, county",
    publisher="Federal Housing Finance Agency",
    phase=1,
    files=[FileSpec(f"{BASE}/hpi_at_county.xlsx", "hpi_at_county.xlsx")],
)

TRACT = Source(
    key="fhfa_tract",
    name="FHFA annual House Price Index, census tract (developmental)",
    publisher="Federal Housing Finance Agency",
    phase=2,
    files=[FileSpec(f"{BASE}/hpi_at_tract.csv", "hpi_at_tract.csv")],
)
