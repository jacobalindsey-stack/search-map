# Southeast Search-Area Map: Build Plan

*Draft, December 1, 2026. Awaiting approval before any large download.*

## What this builds
A screening system for single-family land in Georgia, South Carolina and North Carolina, with South Carolina first. An area becomes a search zone only where three gates overlap: demand, supply gap and buildable. Zones are then scored under two lenses: growth edge (volume, sold to builders) and luxury (margin, sold to end buyers). The output is an interactive map in two forms: a local dev app, and a self-contained bundle that runs as a claude.ai artifact.

## Where the work runs
- The cloud workspace now has its own network setting, "search-map (public data hosts)", which allows the public data sites this build needs. It was approved Dec 1 and checked the same day (see the source table).
- The workspace is temporary. **Until the repo is pushed to GitHub, any work not pushed is lost when the session ends.** See blocking question 1.

## Anonymity and visibility rules
- No company, employer, client, consultant or personal names anywhere: code, config, commits, docs, reports or the app. Firms are described by role (for example, "civil engineers"), never by name.
- Precedent and amenity communities are public places and may be named; people may not.
- Not discoverable by search engines: every page carries `<meta name="robots" content="noindex, nofollow">`; any hosted copy also sends an `X-Robots-Tag: noindex, nofollow` header and a `robots.txt` that disallows all crawling. Nothing links to it from a public site.

## Phases and tasks

### Phase 0: scaffold
1. `uv` project (Python 3.11+ pinned), Makefile with `fetch`, `build`, `score`, `web`, `artifact`, `test` and `all`; Node `package.json` for mapshaper.
2. `config/settings.yaml` with every default below, each marked as a business assumption.
3. Fetch framework: one module per source; downloads cached in `data/raw/<source>/` with SHA-256 checksums and a manifest (URL, retrieved date, bytes). Cached files are never re-downloaded unless forced. `data/` is gitignored except `data/manual/`.
4. `docs/DATA_SOURCES.md` filled in for every Phase 1 source (name, publisher, URL, vintage, geography, date retrieved, terms, caveats).
5. `CLAUDE.md` with conventions, commands and decisions.
6. Manual input files with headers and seed rows (precedents, luxury communities, jurisdictions, sewer README, metro cores).
7. **Done when** `make fetch` retrieves and checksums every Phase 1 source.

### Phase 1: county screen (305 counties)
1. Boundaries: TIGER 2024 counties, states, CBSAs (or 2025 if field-compatible).
2. Metrics: population and household growth (Census population estimates, vintage 2025); IRS in-mover and leaver AGI ratio; permits per new household (Building Permits Survey, county annual 2020–2025); FHFA county HPI change vs. ACS county income change; Redfin county months of supply and days on market; FEMA National Risk Index.
3. Percentile scoring within state; county choropleth and ranked table in both app targets.
4. **Done when** all 305 county FIPS are present with no missing values left unexplained, Jasper County, SC ranks near the top for growth, and `reports/phase-1.md` lists the top 25 counties with their metrics.

### Phase 2: tract model
1. 2020 tracts for all 46 SC counties, plus Charlotte CBSA counties (NC) and Atlanta, Savannah and Augusta CBSA counties (GA).
2. ACS demand and luxury tables, both windows, with margins of error and CV flags.
3. Constraint raster at 30 m on the NLCD grid (EPSG:5070): developed land, water, flood hazard, wetlands, protected land and slope, counted once each, then summed to developable acres per tract.
4. Jobs within commute (LODES straight-line × 1.3 at 40 mph), NLCD new developed acres over 5 years, EPA water service share, wastewater plant proxy for sewer.
5. Gates, growth front, both lenses, zone dissolve, Venn counts, present-day back-test.
6. Full app: lens switch, gate toggles, Venn panel, sliders, tract panel, zone list, overlays, search, methods panel, phone layout.
7. **Done when** the map runs in both targets, every tract has gate results with reasons, the back-test table is in `reports/phase-2.md`, and low-reliability ACS values are flagged in the app.

### Phase 3: buildable detail and briefs
Wastewater plant headroom from ECHO permits and discharge monitoring reports; manual sewer polygons; large parcels (50+ acres) in the top 15 zones; jurisdiction scorecard; historical back-test if feasible; one-page zone briefs; a county-by-county sewer data gap list.

### Phase 4: upkeep
`make refresh` pulls new vintages, reruns the pipeline and writes a report of the zones that moved.

## Defaults in config (each is a business assumption; flagged for your review)
| Setting | Default | Alternates |
|---|---|---|
| `income_qualified_min` | $100,000 | $75K, $150K reported alongside |
| `commute_minutes` | 45 | 30 |
| `growth_window` | ACS 2016–2020 vs. 2020–2024 | see question 3 |
| `sewer_proximity_miles` | 3 | |
| `wwtp_min_headroom_pct` | 20 | |
| `min_developable_acres` | 100 per tract | |
| `percentile_scope` | within CBSA (metro tracts), within state (rural tracts) | |
| Demand gate | `iq_hh_growth_abs` percentile ≥ 60 and household growth > 0 | |
| Supply-gap gate | 2 of 3 (permits, price vs. income, months of supply) at percentile ≥ 50 | |
| Buildable gate | developable acres ≥ 100 and sewer-access acres > 0 | |
| Growth-front distance | queen-adjacent or within 3 miles of a top-quintile growth tract | |
| Lake minimum size | 1,000 acres | |
| Growth-edge weights | iq_hh_growth 25, growth_front 20, jobs 15, permits_gap 10, price_vs_income 10, sewer 10, developable 10 | |
| Luxury weights | shore or lake 20, amenity 20, $1M+ share and change 20, top-tier ZHVI 15, iq_hh_growth 10, seasonal 5, risk −10 | |

Income brackets: ACS table B19001 has bracket edges at $75K, $100K, $150K and $200K, so all three cutoffs are exact sums with no interpolation.

## Data sources: verification status (checked Dec 1, 2026)
"Verified" means the URL answered from this workspace and the file or field structure was confirmed. Full records go into `docs/DATA_SOURCES.md` in Phase 0.

| Source | Location found | Status |
|---|---|---|
| ACS 5-year 2020–2024, tables | `https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b19001.dat` (one file per table, all geographies, estimates and margins, no key needed) | Verified: B11001, B19001 and B25075 present; pipe-delimited with `GEO_ID` and `_E`/`_M` columns |
| ACS 5-year 2016–2020 | `https://www2.census.gov/programs-surveys/acs/summary_file/2020/data/5_year_by_state/` (older sequence-based format; no table-based files for 2020) | Folder verified; parser for sequence files needed |
| Census API | `api.census.gov` | Reachable. County queries work without a key; **tract queries are refused without one** (redirect to `missing_key.html`). The bulk files above avoid the key. |
| ACS 5-year 2021–2025 | Not on the API yet (404) | Release expected this month; see question 3 |
| TIGER/Line | `https://www2.census.gov/geo/tiger/TIGER2025/` and `TIGER2024/` | Verified folder; layer contents to check in Phase 0 |
| Population estimates, vintage 2025 | `https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv` | Verified |
| Building Permits Survey, county annual | `https://www2.census.gov/econ/bps/County/co2025a.txt` (2023 and 2024 also present) | Verified; place files to check |
| IRS SOI county migration | `https://www.irs.gov/statistics/soi-tax-stats-migration-data` | Page verified; latest year 2023–2024; file URLs to pin in Phase 0 |
| FHFA annual HPI, tract | `https://www.fhfa.gov/hpi/download/annual/hpi_at_tract.csv` (**moved**: prompt's `annually/hpi_at_bdl_tract.csv` is 404) | Verified; fields `tract, state_abbr, year, annual_change, hpi, hpi1990, hpi2000` |
| FHFA annual HPI, county | `https://www.fhfa.gov/hpi/download/annual/hpi_at_county.xlsx` | Link found; to download and check |
| LEHD LODES8 WAC | `https://lehd.ces.census.gov/data/lodes/LODES8/sc/wac/sc_wac_S000_JT00_2024.csv.gz` | Verified; latest year 2024 |
| Annual NLCD | `https://www.mrlc.gov/data`: Collection 1.2, now includes 2025 | Page verified; bundle URL to pin |
| USFWS NWI, state downloads | `https://documentst.ecosphere.fws.gov/wetlands/data/State-Downloads/SC_geodatabase_wetlands.zip` | Verified (zip responds) |
| EPA ECHO, NPDES and DMRs | `https://echo.epa.gov/files/echodownloads/` (e.g. `npdes_dmrs_fy2025.zip`) | Index verified; field names to check in Phase 3 |
| Zillow ZHVI, ZIP top tier | `https://files.zillowstatic.com/research/public_csvs/zhvi/Zip_zhvi_uc_sfrcondo_tier_0.67_1.0_sm_sa_month.csv` | Verified |
| CDFI Fund, OZ 1.0 | `https://www.cdfifund.gov/opportunity-zones` | Page verified |
| MapLibre GL JS | `https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.js` | Verified; will pin the newest stable release on cdnjs at least two weeks old |
| **Redfin Data Center** | `redfin-public-data.s3.us-west-2.amazonaws.com/redfin_market_tracker/...` | **Blocked**: the bucket returns "Access Denied" (from Redfin's side, not our network). Need the current download location. |
| **FEMA National Risk Index** | `hazards.fema.gov/nri/...` | **Blocked**: connection reset by FEMA's site. Will retry; fallback is the NRI on FEMA's ArcGIS hub. |
| FEMA NFHL | `msc.fema.gov` / `hazards.fema.gov` | Not yet checked (Phase 2) |
| PAD-US, EPA water service areas, 3DEP | `sciencebase.gov`, EPA | Not yet checked (Phase 2) |
| NHGIS crosswalk | Requires a free IPUMS account | Likely not needed: 2016–2020 ACS was the first 5-year release on 2020 tracts. Will confirm from Census documentation. |

## Risks
1. **No durable home for the repo yet.** The workspace is reclaimed after inactivity.
2. **Redfin and FEMA NRI are currently unreachable** (site-side refusals). Phase 1 needs both. If they stay blocked, the fallback is a one-time manual download that you upload.
3. **ACS 2021–2025 lands this month.** Building on 2020–2024 now means a rerun within weeks. The pipeline will take the window from config, so it's a rerun, not a rebuild.
4. **Luxury demand can fail Gate 1.** Second-home and relocation buyers aren't local household growth, so places like Kiawah may fail the demand gate and never get a luxury score. Changing this is a scoring-logic change, so it's yours to approve (question 4).
5. **Sewer is a proxy.** Plant headroom within 3 miles is weak, and SC 208 service areas are partly PDF maps. The gap gets listed county by county; the civils are the authority.
6. **Back-test bias.** All the precedents are successes and most are in the Lowcountry. A good result can't show the model separates winners from losers.
7. **Data volume.** NFHL, NWI and NLCD for three states are several GB, and the workspace disk allowance is fixed. Plan: process one state at a time and delete the raw state files after the interim layers are built (checksums kept so they can be re-fetched).
8. **Artifact size.** About 4,500 tracts in scope plus basemap layers have to fit under 15 MB. Plan: mapshaper simplification, coordinate quantization, geometry shipped once with attributes in a separate file.
9. **Permit data lag and jurisdiction mismatch**, **developmental tract HPI**, **ACS margins of error** and **ZIP-to-tract interpolation**: stated in the methods doc and in the app.

## Questions that block Phase 0
1. **Repo:** a separate private GitHub repo with a neutral name (for example `search-map`). It must be created on GitHub and added to this session. Without it, the work disappears when this workspace is reclaimed.
2. **Redfin:** do you, or does someone on the team, know a working Redfin Data Center download? If not, I'll pull it once from a browser download that you upload.

## Questions that can wait until Phase 1 or 2
3. **Growth window:** keep 2016–2020 vs. 2020–2024, or wait for 2021–2025 and compare it with 2016–2020 (non-overlapping, and current)? Recommendation: build on 2020–2024 now and switch when 2021–2025 is out.
4. **Luxury demand (scoring change):** let luxury zones pass Gate 1 on luxury demand (IRS high-income in-migration, $1M+ share change, seasonal share growth) instead of local income-qualified household growth? Recommendation: yes.
5. **Back-test controls:** can the team name three to five comparable communities that stalled or sold slowly, plus an Upstate and a GA or NC success?
6. **Census API key:** optional now that the bulk files work. If you want one later, it goes in `.env`, never in chat.
7. **Paid data:** is there access to Zonda, Regrid, CoStar or MLS access? Adapters will be built either way and stay off without credentials.
