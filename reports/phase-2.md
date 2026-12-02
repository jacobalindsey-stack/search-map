# Phase 2: tract model

*December 2, 2026*

## What's built
- **Scope:** 3,625 census tracts (2020 boundaries) covering all of South Carolina plus the Georgia and North Carolina counties of the Charlotte, Atlanta, Savannah and Augusta metros (91 counties). Every measure is ranked within its metro, or within "Rural SC" for tracts outside one.
- **Demand gate:** income-qualified household growth in constant dollars, per your Dec 2 decision. The 2016–2020 households are counted at the $100K cutoff deflated by CPI-U, about $82,500.
- **Luxury demand gate:** your Dec 2 decision. It uses mover income in vs. out, the change in the $1M+ home share, and the share of seasonal homes.
- **Supply-gap gate:** permits per new household by permit-issuing jurisdiction, and FHFA tract price growth minus income growth. Redfin months of supply plugs in when downloaded.
- **Buildable gate:**
  - **Land:** developable acres from a 30 m land screen that removes developed land, water, FEMA flood zones (all 91 counties), wetlands, PAD-US protected land and slopes over 15%.
  - **Sewer:** developable land within 3 miles of a municipal wastewater plant with 20%+ headroom. Headroom comes from 24 months of EPA discharge reports at 949 plants; 569 have 20% or more.
- **Growth front, both lenses, search zones** (touching tracts that pass all three gates), Venn counts, moratorium flags and the present-day back-test.
- **Map v2** in both targets (`web/index.html` and `dist/artifact/`, 4.4 MB):
  - Tract and county views, and the growth-edge or luxury lens.
  - Gate outlines, a three-circle Venn panel that filters the map, and a ranked zone list with filters and copy-as-CSV.
  - A tract panel with gate reasons, drivers, a land budget and a satellite link.
  - Weight and threshold sliders that rescore and rebuild the zones in the browser.
  - Overlays for moratoria, precedents, luxury communities, Opportunity Zones and sewer plants.
  - Place, county and ZIP search, and a sources panel.
- **Checks:**
  - 24 unit tests pass.
  - The browser rebuilds exactly the pipeline's counts: 76 growth-edge and 55 luxury zones, and every Venn cell.
  - Every tract has gate results with reasons.
  - Low-reliability ACS values are flagged in the tract panel: 672 tracts have a margin of error over 30% on income-qualified households, and 3303 have a change smaller than its margin.

## Gate results
| | Demand | Supply gap | Buildable | All three |
|---|---:|---:|---:|---:|
| Growth-edge lens | 1,207 | 1,265 | 944 | 114 |
| Luxury lens | 1,010 (luxury demand) | 1,265 | 944 | 126 |

76 growth-edge zones (GA 44, SC 22, NC 10) and 55 luxury zones (GA 33, SC 17, NC 5). 1,220 tracts sit on the growth front.

## Top 15 growth-edge zones
| Rank | Zone | Metro | Score | Tracts | Households | Developable acres | Moratorium |
|---:|---|---|---:|---:|---|---|---|
| 1 | Port Wentworth, Chatham County | Savannah | 81.0 | 1 | 3,349 | 2,943 |  |
| 2 | Forsyth County (unincorporated) | Atlanta-Sandy Springs-Roswell | 78.3 | 1 | 2,550 | 1,198 | yes |
| 3 | Newton County (unincorporated) | Atlanta-Sandy Springs-Roswell | 76.6 | 1 | 1,820 | 3,677 |  |
| 4 | Fort Mill town, York County | Charlotte-Concord-Gastonia | 76.5 | 1 | 4,181 | 3,184 | yes |
| 5 | Cherokee County (unincorporated) | Atlanta-Sandy Springs-Roswell | 74.9 | 1 | 2,761 | 3,565 |  |
| 6 | Coweta County (unincorporated) | Atlanta-Sandy Springs-Roswell | 74.6 | 1 | 2,403 | 2,091 |  |
| 7 | Forsyth County (unincorporated) | Atlanta-Sandy Springs-Roswell | 71.0 | 2 | 5,329 | 4,037 | yes |
| 8 | Pickens County (unincorporated) | Atlanta-Sandy Springs-Roswell | 70.7 | 1 | 1,933 | 10,179 |  |
| 9 | Mecklenburg County (unincorporated) | Charlotte-Concord-Gastonia | 67.5 | 1 | 2,199 | 578 |  |
| 10 | Cherokee County (unincorporated) | Atlanta-Sandy Springs-Roswell | 67.3 | 1 | 2,041 | 2,819 |  |
| 11 | Berkeley County (unincorporated) | Charleston-North Charleston | 66.9 | 3 | 11,668 | 10,678 | yes |
| 12 | Mecklenburg County (unincorporated) | Charlotte-Concord-Gastonia | 66.1 | 1 | 1,106 | 3,241 |  |
| 13 | Jasper County (unincorporated) | Hilton Head Island-Bluffton-Port Royal | 66.0 | 1 | 2,001 | 15,761 |  |
| 14 | Cherokee County (unincorporated) | Atlanta-Sandy Springs-Roswell | 65.9 | 2 | 4,828 | 835 | yes |
| 15 | Newberry County (unincorporated) | Rural SC | 65.9 | 1 | 2,011 | 33,480 |  |

## Top 15 luxury zones
| Rank | Zone | Metro | Score | Tracts | Households | Developable acres | Moratorium |
|---:|---|---|---:|---:|---|---|---|
| 1 | Colleton County (unincorporated) | Rural SC | 83.3 | 2 | 1,967 | 62,216 |  |
| 2 | Gwinnett County (unincorporated) | Atlanta-Sandy Springs-Roswell | 79.9 | 1 | 3,555 | 1,059 |  |
| 3 | Columbia County (unincorporated) | Augusta-Richmond County | 79.5 | 2 | 2,651 | 1,471 |  |
| 4 | Mecklenburg County (unincorporated) | Charlotte-Concord-Gastonia | 77.6 | 1 | 977 | 2,135 |  |
| 5 | Oconee County (unincorporated) | Rural SC | 74.6 | 2 | 4,296 | 16,022 | yes |
| 6 | Fort Mill town, York County | Charlotte-Concord-Gastonia | 74.6 | 1 | 4,181 | 3,184 | yes |
| 7 | Columbia County (unincorporated) | Augusta-Richmond County | 72.6 | 1 | 3,189 | 2,284 |  |
| 8 | McDuffie County (unincorporated) | Augusta-Richmond County | 72.3 | 1 | 1,342 | 17,408 |  |
| 9 | Jasper County (unincorporated) | Atlanta-Sandy Springs-Roswell | 69.8 | 3 | 3,451 | 103,869 |  |
| 10 | Kershaw County (unincorporated) | Columbia | 69.1 | 1 | 635 | 18,990 |  |
| 11 | Lincoln County (unincorporated) | Charlotte-Concord-Gastonia | 68.2 | 1 | 3,344 | 4,909 |  |
| 12 | Oconee County (unincorporated) | Rural SC | 68.1 | 1 | 1,497 | 3,909 | yes |
| 13 | Lancaster County (unincorporated) | Charlotte-Concord-Gastonia | 67.9 | 2 | 4,128 | 2,233 |  |
| 14 | Newton County (unincorporated) | Atlanta-Sandy Springs-Roswell | 66.9 | 1 | 2,199 | 1,531 |  |
| 15 | Canton, Forsyth County | Atlanta-Sandy Springs-Roswell | 66.2 | 40 | 76,056 | 34,086 | yes |

"Moratorium" means the zone touches a jurisdiction with an active or unconfirmed residential moratorium (see `docs/MORATORIA.md`).

## Back-test (present day)
| name | lens | metro | percentile | top 20% | demand | supply_gap | buildable | zone | measures under 30th percentile |
|---|---|---|---:|---|---|---|---|---:|---|
| Trilith | growth_edge | Atlanta-Sandy Springs-Roswell, GA | 95.9 | yes | yes | no | yes |  | jobs_within_commute |
| Nexton | growth_edge | Charleston-North Charleston, SC | 77.5 | no | yes | no | no |  | jobs_within_commute; price_vs_income_gap; amenity_dist_mi |
| Palmetto Bluff | luxury | Hilton Head Island-Bluffton-Port Royal, SC | 82.0 | yes | yes | yes | no |  |  |
| Kiawah River | luxury | Charleston-North Charleston, SC | 96.1 | yes | yes | no | no |  | jobs_within_commute; permits_per_new_hh; price_vs_income_gap |
| Verdae | growth_edge | Greenville-Anderson-Greer, SC | 58.9 | no | no | no | yes |  | permits_per_new_hh |
| The Cliffs at Glassy | luxury | Greenville-Anderson-Greer, SC | 99.6 | yes | yes | no | yes |  | hh_growth_pct; new_dev_acres_5yr |

Six precedents could be located; Latitude Margaritaville, Heron Pointe, The Bower and six Cliffs communities could not (see below).

**What it shows:**
- **Ranking works:** five of six precedent tracts rank in or near the top fifth of their metro under the matching lens: Trilith 96th, Kiawah River 96th, The Cliffs at Glassy 99.6th, Palmetto Bluff 82nd, Nexton 77th.
- **The gates are strict:** only Palmetto Bluff passes the supply-gap gate, and none of the six sits in a zone. The causes, by measure:
  - **Supply gap:** with months of supply missing, the gate needs both remaining tests to pass.
    - Nexton, Verdae and The Cliffs at Glassy pass one test and fail the other.
    - Trilith and Kiawah River fail both. Kiawah River's price growth vs. income is at the 4th percentile, so prices there grew more slowly than incomes, and permits are high relative to new households.
  - **Buildable:** Nexton, Palmetto Bluff and Kiawah River fail only the sewer test. No plant with known headroom is within 3 miles, because most Lowcountry plants have no design flow in EPA's permit data. These communities do have sewer; the data just can't show capacity.
- **No tuning yet.** Per the plan, weights and thresholds were not changed to make precedents pass. The two fixes most likely to help are data: Redfin months of supply (restores 2-of-3 for supply gap) and plant capacities (below). After that, if precedents still miss, the supply-gap rule is the place to look.

## Sewer data gap, county by county
Developable land within reach of a plant with known headroom is under 5% in these counties:
- **SC:** Abbeville County 4%; Aiken County 2%; Allendale County 0%; Bamberg County 0%; Beaufort County 4%; Calhoun County 0%; Charleston County 0%; Chester County 4%; Chesterfield County 0%; Clarendon County 3%; Colleton County 1%; Dillon County 1%; Dorchester County 0%; Fairfield County 2%; Florence County 2%; Georgetown County 0%; Hampton County 1%; Horry County 2%; Jasper County 0%; Kershaw County 3%; Laurens County 4%; Lee County 0%; Lexington County 0%; McCormick County 1%; Sumter County 0%; Union County 2%; York County 3%
- **GA:** Bryan County 4%; Dawson County 0%; DeKalb County 3%; Effingham County 4%

**Why:**
- 111 of 195 South Carolina municipal plant permits have no design flow in EPA's permit table. The fallback, the permitted flow limit on discharge reports, recovered 26 plants across the three states.
- The large Charleston-area plants (Charleston Water, North Charleston, Summerville) and most Lowcountry plants still lack a capacity.

**Fix:**
- EPA's 2022 Clean Watersheds Needs Survey publishes design flows. It's a browser download (see below).
- Any capacity can also be entered in `data/manual/wwtp_capacity.csv`.
- Sewer service-area polygons in `data/manual/sewer/` override the proxy entirely.

Until then, read buildable results in these counties as "sewer unknown", not "no sewer".

## Moratoria (new)
- **Recorded:** 25 jurisdictions in `data/manual/jurisdictions.csv`, each with a source and status.
- **Active:** Forsyth, Clayton and Meriwether (GA); Berkeley, plus part of Charleston County (SC); Troutman and part of Mooresville (NC).
- **Likely active:** Oconee (SC).
- **Need confirmation:** about a dozen more.
- **On the map:** shown and flagged on zones, not scored.
- **Method:** `docs/MORATORIA.md`.

## Changes from the plan, and why
- **Land cover:** NLCD 2016 and 2021 instead of Annual NLCD through 2025, because the annual files sit behind a login-gated USGS file manager. New development since 2021 isn't excluded yet.
- **Protected land:** PAD-US comes from the USGS map service (same 4.1 data) instead of the gated file.
- **Jobs:** within a straight-line radius (v1, as planned). Jobs in Tennessee, Alabama, Florida and Virginia aren't counted.
- **Zone names:** each zone is named for its most common city or town, or "(unincorporated)", plus the county.

## Open items for Phase 3
- **Plant capacities:** fill them from the needs survey, then rebuild.
- **Months of supply:** add Redfin, then rerun the back-test.
- **Missing precedents:** locate the remaining precedents and add launch years for the historical back-test.
- **Moratoria:** confirm statuses, and decide whether an active moratorium should fail the buildable gate.
- **Phase 3 work:** large parcels, zone briefs, sewer service areas for the top zones.
