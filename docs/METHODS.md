# Methods

*Draft. Filled in phase by phase; Phase 1 adds the county screen.*

## The idea
An area is a search zone only where three conditions overlap:
1. **Demand:** growth in households that can afford new homes.
2. **Supply gap:** local supply that isn't keeping up with that demand.
3. **Buildable:** undeveloped land without hard constraints, near sewer and water.

Zones that pass are scored two ways: **growth edge** (volume, sold to builders) and **luxury** (margin, sold to end buyers).

## Normalization
Each measure becomes a 0–100 percentile, ranked within its metro area for metro tracts and within its state for rural tracts, so the coast doesn't swamp the Upstate. Measures where lower is better (permits per new household, months of supply, distances, risk) are inverted.

## Known limits
- ACS tract estimates are five-year averages with wide margins of error. They show direction, not precision. Estimates with a coefficient of variation above 30% are flagged.
- FHFA's county and tract price indexes are developmental and cover only Fannie Mae and Freddie Mac mortgages. 21 of the 305 counties have no county index.
- Sewer capacity is a proxy (distance to a treatment plant with headroom) until real service-area maps are added. Civil engineers are the authority.
- Permits are reported by issuing jurisdiction, not by tract, and lag construction.
- ZIP-level market data (Redfin, Zillow) is spread to tracts by area, which blurs edges.
- Public data can't show land pricing, owner motivation or the lot pipeline. The map narrows the search; it doesn't pick sites.
