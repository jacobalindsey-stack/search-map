# Methods

*Phase 2: tract model with three gates and two lenses, plus the Phase 1 county screen.*

## The idea
An area is a search zone only where three conditions overlap:
1. **Demand:** growth in households that can afford new homes.
2. **Supply gap:** local supply that isn't keeping up with that demand.
3. **Buildable:** undeveloped land without hard constraints, near sewer and water.

Zones that pass are scored two ways: **growth edge** (volume, sold to builders) and **luxury** (margin, sold to end buyers).

## Normalization
Each measure becomes a 0–100 percentile, ranked within its metro area for metro tracts and within its state for rural tracts, so the coast doesn't swamp the Upstate. Measures where lower is better (permits per new household, months of supply, distances, risk) are inverted.

## County screen (Phase 1)
All 305 counties in Georgia, North Carolina and South Carolina. Each measure is ranked within its state.

**Demand score.** A weighted mean of five percentiles:
- growth in households earning $100K+, ACS 2016–2020 to 2020–2024 (30)
- population growth, July 2020 to July 2025 (20)
- net domestic migration 2021–2025 as a share of 2020 population (20)
- average income of movers in divided by movers out, IRS filing years 2019–2020 to 2023–2024 (20)
- household growth (10)

**Supply gap score.** The mean of up to three percentiles:
- **Units permitted per new household (lower is a bigger gap):** permits for 2021–2025, divided by population change from July 2020 to July 2025 over 2020–2024 persons per household. Undefined where population fell.
- **Home price growth minus income growth:** FHFA county index 2020 to 2025, minus the change in ACS median household income between the two windows, in percentage points.
- **Months of supply (lower is a bigger gap):** Redfin, trailing 12 months, once downloaded.

**Screen score.** 60% demand plus 40% supply gap, minus up to 10 points for natural hazard risk once the FEMA data is in.

**Gates.**
- **Demand:** income-qualified household growth at the 60th percentile or above in its state, and households grew.
- **Supply gap:** at least two of the three supply tests at the 50th percentile or above. Where a test has no data, the gate needs every available test to pass, up to two.

Every weight and threshold is in `config/settings.yaml` and adjustable in the app.

## Tract model (Phase 2)
**Scope.** 3,625 census tracts (2020 boundaries): all of South Carolina plus every Georgia and North Carolina county in the Charlotte, Atlanta, Savannah and Augusta metro areas. Percentiles are ranked within each metro area (CBSA); tracts outside a metro area are ranked within "Rural SC" and so on.

**Gate 1, demand (growth-edge lens).** Two conditions:
- Growth in households earning $100K+ is at the 60th percentile or higher.
- Households grew.

Income is compared in constant dollars. The 2016–2020 count uses the cutoff deflated by CPI-U, about $82,500 for 2020 against $100,000 for 2024, interpolated within the ACS income bracket.

**Gate 1, luxury demand (luxury lens).** The mean percentile of three measures is 60 or higher:
- county mover income in divided by out (IRS)
- the change in the share of owner homes valued $1M+
- the share of seasonal homes

Approved Dec 2, 2026, because second-home and relocation buyers don't show up as local household growth.

**Gate 2, supply gap.** At least two of three tests at the 50th percentile or higher:
- permits per new household in the tract's permit-issuing jurisdiction (lower is a bigger gap)
- FHFA tract price growth 2020–2025 minus ACS median income growth
- Redfin months of supply, once downloaded (lower is a bigger gap)

Where a test has no data, the gate needs every available test to pass, up to two.

**Gate 3, buildable.** At least 100 developable acres, some within 3 miles of a municipal wastewater plant with 20%+ headroom.
- Developable = land minus developed land (NLCD 2021), open water, FEMA flood zones (A, AE, AH, AO, V, VE), National Wetlands Inventory wetlands, PAD-US fee and easement lands, and slopes over 15%.
- Overlaps are counted once.
- Everything is computed on the 30 m NLCD grid.
- Headroom = 1 − (24-month average flow ÷ design flow) from EPA discharge reports. Hand-supplied sewer service areas in `data/manual/sewer/` are added when present.

**Growth front.** A tract is on the front when all of these hold:
- It touches, or sits within 3 miles of, a tract in the top fifth of its metro for household growth or new developed land.
- That neighbor has a higher median home value.
- Its own housing density is below the metro median.
- It has more than 100 developable acres.

Strength = neighbor growth percentile × developable share × price discount, ranked 0–100 within the metro.

**Lenses.** Weighted means of percentiles over the measures a tract has.
- **Growth edge:** income-qualified growth 25, growth front 20, jobs within 45 minutes 15, permits gap 10, price vs. income 10, sewer access 10, developable land 10.
- **Luxury:** shore or lake proximity 20, club and resort proximity 20, $1M+ share and change 20, top-tier home values 15, income-qualified growth 10, seasonal homes 5, minus up to 10 for natural hazard risk once the FEMA data is in.

**Search zones.** Tracts that pass all three gates for a lens, joined where they touch (queen contiguity). Zone score = household-weighted mean of its tracts' lens scores. Zones are named for their most common city or town and county, and ranked within each metro and overall. The map rebuilds zones in the browser when weights or thresholds change.

**Moratoria.** Shown as an overlay and flagged on zones, not scored. They come from news and agenda research; the status column says which are confirmed.

**Back-test.** Each located precedent is placed in its tract, and the report gives its gate results, its lens percentile in the metro, and whether it falls in a zone.

## Known limits
- Income brackets are in nominal dollars, so growth in $100K+ households includes households carried over the line by inflation and wage growth. Percentiles within each state keep comparisons fair, but counts overstate real gains.
- ACS tract estimates are five-year averages with wide margins of error. They show direction, not precision. Estimates with a coefficient of variation above 30% are flagged.
- FHFA's county and tract price indexes are developmental and cover only Fannie Mae and Freddie Mac mortgages. 21 of the 305 counties have no county index.
- Sewer capacity is a proxy (distance to a treatment plant with headroom) until real service-area maps are added. Civil engineers are the authority.
- Permits are reported by issuing jurisdiction, not by tract, and lag construction. Where a county issues permits for a city (Charlotte), the city's tracts carry the county value.
- Land cover is from 2021, the latest NLCD edition available without a login. Development since 2021 isn't excluded.
- Jobs in neighboring states (Tennessee, Alabama, Florida, Virginia) aren't counted, which understates access near those borders.
- ZIP-level market data (Redfin, Zillow) is spread to tracts by area, which blurs edges.
- Public data can't show land pricing, owner motivation or the lot pipeline. The map narrows the search; it doesn't pick sites.
