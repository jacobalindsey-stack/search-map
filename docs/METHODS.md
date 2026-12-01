# Methods

*Phase 1: county screen. The tract model (Phase 2) adds the buildable gate and the two lenses.*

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

## Known limits
- Income brackets are in nominal dollars, so growth in $100K+ households includes households carried over the line by inflation and wage growth. Percentiles within each state keep comparisons fair, but counts overstate real gains.
- ACS tract estimates are five-year averages with wide margins of error. They show direction, not precision. Estimates with a coefficient of variation above 30% are flagged.
- FHFA's county and tract price indexes are developmental and cover only Fannie Mae and Freddie Mac mortgages. 21 of the 305 counties have no county index.
- Sewer capacity is a proxy (distance to a treatment plant with headroom) until real service-area maps are added. Civil engineers are the authority.
- Permits are reported by issuing jurisdiction, not by tract, and lag construction.
- ZIP-level market data (Redfin, Zillow) is spread to tracts by area, which blurs edges.
- Public data can't show land pricing, owner motivation or the lot pipeline. The map narrows the search; it doesn't pick sites.
