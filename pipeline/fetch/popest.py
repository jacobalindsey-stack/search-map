"""Census Population Estimates, county totals and components of change, vintage 2025."""

from pipeline.fetch.base import FileSpec, Source

SOURCE = Source(
    key="popest",
    name="Population Estimates, county totals and components of change, vintage 2025",
    publisher="U.S. Census Bureau",
    phase=1,
    files=[FileSpec("https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/"
                    "co-est2025-alldata.csv", "co-est2025-alldata.csv")],
)
