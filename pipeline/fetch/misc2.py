"""Smaller Phase 2 sources: FHFA tract index (in fhfa.py), Zillow ZHVI, CPI, opportunity zones, NWI, ECHO."""

from pipeline.fetch.base import FileSpec, Source

ZILLOW = Source(
    key="zillow",
    name="Zillow Home Value Index (ZHVI), ZIP, top tier and middle tier, smoothed, seasonally adjusted",
    publisher="Zillow Research",
    phase=2,
    files=[FileSpec("https://files.zillowstatic.com/research/public_csvs/zhvi/Zip_zhvi_uc_sfrcondo_tier_0.67_1.0_sm_sa_month.csv",
                    "Zip_zhvi_top_tier.csv"),
           FileSpec("https://files.zillowstatic.com/research/public_csvs/zhvi/Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv",
                    "Zip_zhvi_mid_tier.csv")],
)

CPI = Source(
    key="cpi",
    name="Consumer Price Index for All Urban Consumers, not seasonally adjusted (CPIAUCNS), via FRED",
    publisher="U.S. Bureau of Labor Statistics (distributed by the Federal Reserve Bank of St. Louis)",
    phase=2,
    files=[FileSpec("https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS", "CPIAUCNS.csv")],
)

OZ = Source(
    key="oz",
    name="Opportunity Zones 1.0, designated tracts (2010 tract geography)",
    publisher="CDFI Fund, U.S. Department of the Treasury",
    phase=2,
    files=[FileSpec("https://www.cdfifund.gov/system/files/documents/opportunity-zones=8764.-9-10-2019.zip",
                    "opportunity-zones-2019.zip", lambda h: None if h[:2] == b"PK" else "not a zip file")],
)

NWI = Source(
    key="nwi",
    name="National Wetlands Inventory, state geodatabases",
    publisher="U.S. Fish and Wildlife Service",
    phase=2,
    files=[FileSpec(f"https://documentst.ecosphere.fws.gov/wetlands/data/State-Downloads/{s}_geodatabase_wetlands.zip",
                    f"{s}_geodatabase_wetlands.zip", lambda h: None if h[:2] == b"PK" else "not a zip file")
           for s in ("GA", "NC", "SC")],
)

ECHO = Source(
    key="echo",
    name="EPA ECHO NPDES downloads: facilities and permits, discharge monitoring reports FY2025 and FY2026",
    publisher="U.S. Environmental Protection Agency",
    phase=2,
    files=[FileSpec(f"https://echo.epa.gov/files/echodownloads/{f}", f, lambda h: None if h[:2] == b"PK" else "not a zip file")
           for f in ("npdes_downloads.zip", "npdes_dmrs_fy2025.zip", "npdes_dmrs_fy2026.zip")],
)
