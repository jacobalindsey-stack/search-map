# Data sources

Every number in the map traces to a row here. Exact files, sizes and SHA-256 checksums are in `docs/raw_files.csv`, written by `make fetch`. Raw files are cached in `data/raw/<key>/`, which is not in git.

Retrieval date for all automatic downloads below: December 1, 2026.

## Phase 1 sources

### Boundaries (`boundaries`)
- **Name:** Cartographic boundary files, 1:500,000: states, counties, core-based statistical areas (CBSAs); CBSA delineation list
- **Publisher:** U.S. Census Bureau
- **URLs:**
  - https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip
  - https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip
  - https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_cbsa_500k.zip
  - https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx
- **Vintage:** 2024 boundaries; CBSA delineation of July 2023
- **Geography:** state, county, CBSA
- **Fields used:** `STATEFP`, `COUNTYFP`, `GEOID`, `NAME`, `ALAND`, `AWATER` (counties); `CBSAFP`, `NAME` (CBSAs); delineation columns `CBSA Code`, `CBSA Title`, `Metropolitan/Micropolitan Statistical Area`, `FIPS State Code`, `FIPS County Code`, `Central/Outlying County` (header on row 3)
- **Checked:** 159 GA, 100 NC and 46 SC counties present. All four tract-scope CBSAs found: 16740 Charlotte-Concord-Gastonia, NC-SC; 12060 Atlanta-Sandy Springs-Roswell, GA; 42340 Savannah, GA; 12260 Augusta-Richmond County, GA-SC.
- **Terms:** U.S. government work, public domain
- **Caveats:** Cartographic files are generalized for display; areas for analysis come from TIGER/Line or are computed in EPSG:5070.

### American Community Survey 5-year estimates (`acs`)
- **Publisher:** U.S. Census Bureau
- **URLs:** one file per table and year:
  - 2020–2024: `https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-<table>.dat`
  - 2016–2020: `https://www2.census.gov/programs-surveys/acs/summary_file/2020/prototype/5YRData/acsdt5y2020-<table>.dat`
- **Tables:** B01001 (age), B11001 (households), B19001 (income brackets), B19013 (median household income), B25003 (tenure), B25004 (vacancy status), B25075 (owner value brackets), B25077 (median value)
- **Vintage:** 2016–2020 and 2020–2024 5-year estimates
- **Geography:** every summary level nationwide; the pipeline keeps county (`0500000US` + 5-digit FIPS) and tract (`1400000US` + 11-digit GEOID)
- **Format:** pipe-delimited; `GEO_ID`, then `<TABLE>_E<nnn>` (estimate) and `<TABLE>_M<nnn>` (margin of error, 90% confidence)
- **Checked:** both years have 159 GA, 100 NC and 46 SC counties, and 2,796 GA, 2,672 NC and 1,323 SC tracts (6,791). The two years have identical tract GEOID sets, so both are on 2020 tract geography and no crosswalk is needed.
- **Terms:** public domain
- **Caveats:**
  - Five-year averages with wide margins at tract level. CV above 30% is flagged as unreliable.
  - The 2016–2020 files sit in a folder Census labels "prototype": the official 2020 release was in the older sequence-based format, and these are the same estimates in the newer table layout.
  - The two windows share the year 2020.
  - The Census API (api.census.gov) refuses all requests without a key from this workspace, so it isn't used.
  - The 2021–2025 release is expected this month and would replace 2020–2024.

### Population estimates (`popest`)
- **Name:** County population totals and components of change, vintage 2025
- **Publisher:** U.S. Census Bureau
- **URL:** https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv
- **Vintage:** July 1 estimates for 2020–2025 (vintage 2025)
- **Geography:** state and county (`SUMLEV` 40 and 50)
- **Fields used:** `STATE`, `COUNTY`, `POPESTIMATE2020`…`POPESTIMATE2025`, `NPOPCHG*`, `NATURALCHG*`, `DOMESTICMIG*`, `INTERNATIONALMIG*`, `NETMIG*`
- **Checked:** 159 / 100 / 46 counties
- **Terms:** public domain
- **Caveats:** Latin-1 encoded; population only, not households (county household change comes from ACS)

### IRS county-to-county migration (`irs`)
- **Name:** SOI Tax Stats, county-to-county migration data
- **Publisher:** Internal Revenue Service, Statistics of Income
- **URLs:** `https://www.irs.gov/pub/irs-soi/countyinflow<yy><yy>.csv` and `countyoutflow<yy><yy>.csv`, for 1920, 2021, 2122, 2223 and 2324
- **Vintage:** filing-year pairs 2019–2020 through 2023–2024 (latest published)
- **Geography:** county to county
- **Fields:** `y2_statefips`, `y2_countyfips`, `y1_statefips`, `y1_countyfips`, `y1_state`, `y1_countyname`, `n1` (returns), `n2` (exemptions or individuals), `agi` (thousands of dollars)
- **Terms:** public domain
- **Caveats:**
  - The first column name carries a UTF-8 byte-order mark; read with `utf-8-sig`.
  - Summary rows use state codes 96, 97 and 98 (total, U.S., foreign).
  - Small flows are suppressed.
  - It covers tax filers only, so retirees who don't file are missed.

### Building Permits Survey (`bps`)
- **Name:** Building Permits Survey, county annual files
- **Publisher:** U.S. Census Bureau
- **URLs:** `https://www2.census.gov/econ/bps/County/co<year>a.txt`, 2020–2025
- **Vintage:** annual 2020–2025
- **Geography:** county (all permit-issuing places in the county combined)
- **Format:** comma-separated with a two-row header. Columns: survey date, state FIPS, county FIPS, region, division, county name, then buildings, units and value for 1-unit, 2-unit, 3–4-unit and 5+-unit structures, then the same four groups as "rep" (reported only, not imputed)
- **Terms:** public domain
- **Caveats:**
  - Permits are by issuing jurisdiction.
  - County files include imputation for non-reporting places; the "rep" columns exclude it.
  - Place-level files are needed for tract allocation in Phase 2.

### FHFA House Price Index, county (`fhfa`)
- **Name:** HPI for counties (all-transactions index), annual
- **Publisher:** Federal Housing Finance Agency
- **URL:** https://www.fhfa.gov/hpi/download/annual/hpi_at_county.xlsx (the older `.../annually/hpi_at_bdl_county.csv` path no longer exists)
- **Vintage:** through 2025; file "Last updated: March 31, 2026"
- **Geography:** county
- **Fields:** `State`, `County`, `FIPS code`, `Year`, `Annual Change (%)`, `HPI`, `HPI with 1990 base`, `HPI with 2000 base` (header on row 6; missing values are ".")
- **Checked:** 284 of 305 GA, NC and SC counties have an index; all 284 have a 2025 value. The 21 counties without one have too few sales.
- **Terms:** public domain
- **Caveats:**
  - FHFA calls the county series developmental.
  - It is based on Fannie Mae and Freddie Mac mortgages only.
  - The values are nominal.

### Redfin Data Center (`redfin`): downloaded by hand
- **Name:** Market tracker, county
- **Publisher:** Redfin
- **Where:** https://www.redfin.com/news/data-center/ (downloadable data section, County market tracker, `county_market_tracker.tsv000.gz`)
- **Why by hand:** Redfin's file server returns "Access Denied" to scripted downloads (Dec 1, 2026).
- **Status:** waiting for the file. Place it in `data/raw/redfin/`; `make fetch` then checksums it.
- **Terms:** Redfin requires attribution with a link back. Copy the exact wording from the Data Center page when downloading and record it here; the app's sources panel will carry it.
- **Caveats:**
  - MLS coverage varies by county; small counties have gaps.
  - Months of supply and days on market are monthly; the pipeline uses a trailing 12-month average.

### FEMA National Risk Index (`nri`): downloaded by hand
- **Publisher:** Federal Emergency Management Agency
- **Where:** FEMA retired the standalone NRI website. Its pages now redirect to the Resilience Analysis and Planning Tool (RAPT), https://www.fema.gov/rapt. RAPT shows the risk of 18 natural hazards at county and tract level.
- **Why by hand:** www.fema.gov isn't reachable from this workspace, and RAPT has no known direct file link.
- **Status:** waiting for the file (county table, plus tract table if offered). Place it in `data/raw/nri/`.
- **Terms:** public domain
- **Caveats:** record the NRI version shown in RAPT when downloading.

### Basemap (`basemap`)
- **Name:** TIGER/Line 2024 primary and secondary roads (per state); cartographic place boundaries 2024 (1:500,000, per state); city and town population estimates, vintage 2025
- **Publisher:** U.S. Census Bureau
- **URLs:**
  - `https://www2.census.gov/geo/tiger/TIGER2024/PRISECROADS/tl_2024_<state>_prisecroads.zip`
  - `https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_<state>_place_500k.zip`
  - https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv
- **Use:**
  - Interstates (`RTTYP` I) and U.S. highways (U), merged and simplified to about 150 m.
  - Place labels: the largest incorporated places (`SUMLEV` 162), positioned at an interior point of each place.
- **Terms:** public domain

### ACS table shells (`acs_docs`)
- **Files:** `ACS20245YR_Table_Shells.txt` (2024 table-based documentation folder) and `ACS2020_Table_Shells.csv` (2020 prototype folder)
- **Use:** confirms the line numbers the pipeline sums in both years:
  - B19001: 13 is $75K–99,999, 14–17 are $100K and up
  - B25075: 25–27 are $1M and up
  - B01001: 20–25 and 44–49 are 65 and over
  - B25004: 6 is seasonal or occasional use

## Phase 2 sources (tract model)

Retrieved December 2, 2026 unless noted. Exact files, sizes and checksums: `docs/raw_files.csv`.

| Key | Source and publisher | Where | Vintage | Geography | Use and caveats |
|---|---|---|---|---|---|
| `tracts` | TIGER/Line tracts; cartographic tracts; 2020-to-2010 tract relationship file. U.S. Census Bureau | `www2.census.gov/geo/tiger/TIGER2024/TRACT/`, `GENZ2024/shp/`, `geo/docs/maps-data/data/rel2020/tract/` | 2024 files (2020 tracts) | Tract | 3,625 tracts in scope (SC plus the Charlotte, Atlanta, Savannah and Augusta metros) |
| `zcta` | ZIP Code Tabulation Areas, cartographic. U.S. Census Bureau | `GENZ2020/shp/cb_2020_us_zcta520_500k.zip` | 2020 | ZCTA | Spreads ZIP-level values to tracts by area |
| `water` | TIGER/Line coastline and area water. U.S. Census Bureau | `TIGER2024/COASTLINE/`, `TIGER2024/AREAWATER/` (one file per scope county) | 2024 | Line, polygon | Shoreline = coastline plus bay, estuary, sound and ocean polygons (MTFCC H2051, H2053); lakes = H2030 and H2040 merged, 1,000+ acres |
| `bps_place` | Building Permits Survey, place annual files, South Region. U.S. Census Bureau | `econ/bps/Place/South%20Region/so<year>a.txt` | 2020–2025 | Permit-issuing place; place code 99990 = county unincorporated, 00000 = countywide issuer | Units = 1, 2, 3–4 and 5+ unit columns. Charlotte's permits are issued by Mecklenburg County, so its tracts share the county value |
| `fhfa_tract` | House Price Index, annual, tract (developmental). FHFA | `www.fhfa.gov/hpi/download/annual/hpi_at_tract.csv` | through 2025 | Tract | 2020–2025 change; 3,589 of 3,625 scope tracts have values |
| `lodes` | LEHD LODES8 workplace area characteristics (all jobs, C000) and block crosswalk. U.S. Census Bureau | `lehd.ces.census.gov/data/lodes/LODES8/<st>/` | 2024 | Block | Jobs within a straight-line radius (40 mph, 1.3 circuity). GA, NC and SC jobs only |
| `zillow` | Zillow Home Value Index, ZIP, top tier (0.67–1.0) and middle tier. Zillow Research | `files.zillowstatic.com/research/public_csvs/zhvi/` | monthly, latest month | ZIP | Attribution: "Data from Zillow Research" |
| `cpi` | CPI-U, all items, not seasonally adjusted (CPIAUCNS). U.S. BLS, via FRED | `fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS` | monthly | US | 2020 to 2024 annual averages: ratio 1.212, so $100K in 2020–2024 dollars = about $82,500 in 2016–2020 dollars. Census's own ACS adjustment uses a closely related CPI series, so figures can differ slightly |
| `oz` | Designated Qualified Opportunity Zones (OZ 1.0). CDFI Fund | `www.cdfifund.gov/system/files/documents/opportunity-zones=8764.-9-10-2019.zip` | Dec 2018 list | 2010 tract | Mapped to 2020 tracts where designated 2010 tracts cover half or more of the land. OZ 2.0 nominations are not yet in a public file |
| `nwi` | National Wetlands Inventory, state geodatabases. U.S. Fish and Wildlife Service | `documentst.ecosphere.fws.gov/wetlands/data/State-Downloads/` | current download | Polygon | All wetland and deepwater types treated as a hard constraint |
| `echo` | ECHO NPDES downloads: permits, facilities, discharge monitoring reports FY2025 and FY2026. U.S. EPA | `echo.epa.gov/files/echodownloads/` | data through Sept 2026 | Facility | Municipal plants (POTW). Design flow from permits; actual = monthly-average effluent flow (parameter 50050), summed over outfalls, averaged over 24 months. Plants reporting flow above twice design are treated as unit errors (headroom unknown) |
| `padus` | PAD-US 4.1, protection mechanism category layer. USGS Gap Analysis Project | `services.arcgis.com/v01gqwM5QqNysAAi/.../Protection_Mechanism_Category_PADUS/FeatureServer/0` (USGS-hosted service) | 4.1 (2025) | Polygon | Fee and easement lands. The PAD-US file download sits behind a login-gated USGS file manager, so the public map service is used |
| `cws` | Public water system service areas (community water systems). U.S. EPA | `services.arcgis.com/cJ9YHowT8TU7DUyn/.../Water_System_Boundaries/FeatureServer/0` | updated May 2026 | Polygon | Some boundaries are modeled, not utility-supplied (see `Model_Method`) |
| `nlcd` | National Land Cover Database 2016 and 2021, CONUS. USGS / MRLC | WCS GetCoverage at `www.mrlc.gov/geoserver/mrlc_download/wcs`, coverages `NLCD_2016_Land_Cover_L48` and `NLCD_2021_Land_Cover_L48`, 60 km tiles | 2016, 2021 | 30 m raster | Annual NLCD (through 2025) is only downloadable through a login-gated file manager, so the 2016 and 2021 editions are used. New developed land = developed in 2021 (classes 21–24), not in 2016 |
| `dem` | 3DEP 1 arc-second elevation tiles. USGS | `prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/` | current | about 30 m | Slope over 15% excluded. Three all-ocean tiles don't exist (expected) |
| `nfhl` | National Flood Hazard Layer, countywide downloads. FEMA | `msc.fema.gov/portal/downloadProduct?productID=NFHL_<county>C` | effective dates vary by county (late 2026) | Polygon | Zones A, AE, AH, AO, V, VE (floodways sit inside AE). Counties with no countywide product are listed in `data/interim/constraint_coverage.json` |
| `geocode` | Community locations. OpenStreetMap contributors via Nominatim (ODbL) | `nominatim.openstreetmap.org` | Dec 2, 2026 | Point | Accepted only inside the expected county or state; responses cached |

## Hand-maintained inputs
- `data/manual/precedents.csv`, `luxury_communities.csv`: located with OpenStreetMap where possible; the rest stay unverified.
- `data/manual/jurisdictions.csv`: moratoria from news and agenda research (Dec 2, 2026). Each row carries a source, a status and a verification note; most need confirmation from the jurisdiction.

## Earlier planning notes (superseded by the table above)
| Source | Starting point | Status |
|---|---|---|
| FHFA HPI, tract (developmental) | https://www.fhfa.gov/hpi/download/annual/hpi_at_tract.csv | Verified Dec 1; fields `tract, state_abbr, year, annual_change, hpi, hpi1990, hpi2000` |
| LEHD LODES8 WAC | https://lehd.ces.census.gov/data/lodes/LODES8/ (2024 latest) | Index verified |
| Annual NLCD Collection 1.2 (through 2025) | https://www.mrlc.gov/data | Page verified; bundle URL to pin |
| USFWS NWI, state geodatabases | https://documentst.ecosphere.fws.gov/wetlands/data/State-Downloads/ | SC file verified |
| FEMA NFHL | msc.fema.gov / hazards.fema.gov | To check |
| PAD-US, EPA water service areas, 3DEP | sciencebase.gov, EPA, USGS | To check |
| EPA ECHO NPDES and DMRs | https://echo.epa.gov/files/echodownloads/ | Index verified |
| Zillow ZHVI, ZIP top tier | https://files.zillowstatic.com/research/public_csvs/zhvi/Zip_zhvi_uc_sfrcondo_tier_0.67_1.0_sm_sa_month.csv | Verified. Attribution: "Data from Zillow Research" |
| CDFI Fund OZ 1.0 tracts | https://www.cdfifund.gov/opportunity-zones | Page verified |
| Building Permits Survey, place | https://www2.census.gov/econ/bps/Place/ | To check |
