# Phase 1: county screen

*December 1, 2026*

## What's built
- **County metrics for all 305 counties** (`make build`): population, migration, households and income-qualified households with margins of error, IRS mover income, permits, prices.
- **County screen** (`make score`):
  - Each measure is ranked 0–100 within its state.
  - A demand score and a supply-gap score are blended 60/40 into a screen score.
  - The demand and supply-gap gates from the plan are applied at county level.
- **The map, in two versions from one page** (`make web`, `make artifact`):
  - `web/index.html` for local use (`make serve`).
  - `dist/artifact/` for claude.ai (1.1 MB, checked against the artifact rules).
- **What the map does:**
  - Shade counties by any score or measure, with outlines for counties that pass each gate.
  - A Venn panel with counts that filters the map.
  - A ranked table with state, metro and text search, plus copy-as-CSV.
  - A county panel showing values, percentiles, sources, gate results with reasons, the top three drivers and a satellite link.
  - Weight and threshold sliders that rescore in the browser.
  - A sources and limits panel.
  - It works on a phone, and every page is set to noindex.
- **Checks:**
  - 19 unit tests pass.
  - The browser's rescoring matches the pipeline on all 305 counties: same scores to 0.1 and same gate results.
  - The required fields have no missing values without a recorded reason.

## Acceptance
- **All 305 counties present, no missing FIPS:** yes (159 GA, 100 NC, 46 SC).
- **Jasper County, SC near the top for growth:**
  - **Growth:** yes, 2nd of 305 for population growth (+32.2%, 2020–2025), 3rd in SC on the demand score.
  - **Screen score:** only 16th in SC and 86th overall. It permits 1.7 units per new household, so supply is keeping up there by this measure, and its supply-gap score is 27. That's the model working as specified: Jasper shows strong demand that builders are already meeting. If the team reads Jasper as a target anyway, the supply-gap weighting needs a look.
- **Top 25 counties with metrics:** below.

## Top 25 counties
| Rank | County | Metro | Screen | Demand | Supply gap | Gates | Pop. growth 2020–2025 | $100K+ households, change | Mover income in ÷ out | Permits per new household | Price minus income growth (pts) |
|---:|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Union, GA | Rural GA | 83.3 | 87.0 | 77.8 | D S | +12.3% | +1,570 | 1.48 | 1.0 | 44.7 |
| 2 | Jasper, GA | Atlanta-Sandy Springs-Roswell | 83.2 | 81.0 | 86.5 | – S | +20.2% | +937 | 1.23 | 0.8 | 47.0 |
| 3 | Brunswick, NC | Wilmington | 82.0 | 95.1 | 62.3 | D – | +26.5% | +10,925 | 1.38 | 1.7 | 43.9 |
| 4 | Walton, GA | Atlanta-Sandy Springs-Roswell | 82.0 | 89.5 | 70.6 | D S | +16.0% | +6,083 | 1.15 | 0.8 | 37.3 |
| 5 | Lancaster, SC | Charlotte-Concord-Gastonia | 81.1 | 80.0 | 82.8 | D S | +18.3% | +5,695 | 1.17 | 0.8 | 40.6 |
| 6 | Pickens, GA | Atlanta-Sandy Springs-Roswell | 80.9 | 85.7 | 73.8 | D S | +11.4% | +2,249 | 1.33 | 1.2 | 46.7 |
| 7 | Stanly, NC | Albemarle | 80.8 | 70.9 | 95.8 | – S | +9.8% | +2,387 | 1.17 | 0.7 | 50.6 |
| 8 | Horry, SC | Myrtle Beach-Conway-North Myrtle Beach | 80.5 | 95.0 | 58.8 | D – | +20.9% | +22,321 | 1.49 | 1.1 | 34.8 |
| 9 | Jackson, GA | Jefferson | 79.8 | 91.8 | 61.8 | D S | +29.3% | +4,772 | 1.21 | 1.3 | 40.4 |
| 10 | Beaufort, SC | Hilton Head Island-Bluffton-Port Royal | 79.6 | 82.8 | 74.8 | D S | +8.8% | +11,520 | 1.73 | 1.3 | 52.7 |
| 11 | Cherokee, GA | Atlanta-Sandy Springs-Roswell | 79.5 | 88.3 | 66.2 | D S | +11.6% | +18,138 | 1.14 | 1.1 | 39.8 |
| 12 | Lee, NC | Sanford | 77.8 | 71.7 | 86.9 | D S | +10.8% | +2,645 | 1.15 | 0.9 | 44.1 |
| 13 | Spartanburg, SC | Spartanburg | 76.9 | 77.0 | 76.9 | D S | +15.6% | +15,894 | 1.06 | 0.8 | 39.1 |
| 14 | Union, NC | Charlotte-Concord-Gastonia | 76.6 | 79.3 | 72.6 | D S | +11.7% | +12,278 | 1.09 | 1.3 | 44.1 |
| 15 | Madison, GA | Athens-Clarke County | 76.6 | 70.8 | 85.3 | – S | +8.8% | +1,175 | 1.16 | 0.9 | 52.8 |
| 16 | Bryan, GA | Savannah | 76.4 | 86.4 | 61.5 | D – | +15.6% | +3,589 | 1.15 | 1.3 | 42.8 |
| 17 | Jackson, NC | Rural NC | 76.1 | 65.8 | 91.5 | – S | +6.9% | +1,620 | 1.24 | 1.1 | 55.9 |
| 18 | Morgan, GA | Atlanta-Sandy Springs-Roswell | 75.9 | 77.0 | 74.3 | – S | +9.4% | +924 | 1.34 | 1.2 | 51.9 |
| 19 | Barrow, GA | Atlanta-Sandy Springs-Roswell | 75.6 | 83.8 | 63.3 | D S | +18.7% | +4,907 | 1.06 | 1.2 | 39.8 |
| 20 | Macon, NC | Rural NC | 75.0 | 73.3 | 77.5 | – S | +5.8% | +2,001 | 1.30 | 0.9 | 41.3 |
| 21 | Hall, GA | Gainesville | 74.9 | 82.4 | 63.8 | D S | +11.4% | +10,153 | 1.12 | 1.2 | 41.0 |
| 22 | Hart, GA | Rural GA | 74.2 | 78.2 | 68.2 | – S | +10.7% | +1,180 | 1.29 | 0.9 | 36.6 |
| 23 | Forsyth, GA | Atlanta-Sandy Springs-Roswell | 73.8 | 79.2 | 65.6 | D S | +11.8% | +14,263 | 1.04 | 1.1 | 39.2 |
| 24 | Dawson, GA | Atlanta-Sandy Springs-Roswell | 73.8 | 84.7 | 57.4 | D S | +30.7% | +1,853 | 1.12 | 1.1 | 35.7 |
| 25 | Pender, NC | Wilmington | 73.5 | 88.2 | 51.5 | D – | +19.0% | +4,348 | 1.33 | 1.1 | 29.9 |

Gates: D passes demand, S passes supply gap. Supply gap currently uses two of its three tests; months of supply (Redfin) is pending.

**28 counties pass both county gates** (GA 15, SC 7, NC 6). Top 10 by state, ✓ = passes both:
- **SC:** Lancaster (81.1 ✓), Horry (80.5), Beaufort (79.6 ✓), Spartanburg (76.9 ✓), Berkeley (71.3), Greenville (70.9 ✓), Anderson (70.2 ✓), Oconee (67.6), Dorchester (66.1 ✓), Lexington (66.0 ✓)
- **GA:** Union (83.3 ✓), Jasper (83.2), Walton (82.0 ✓), Pickens (80.9 ✓), Jackson (79.8 ✓), Cherokee (79.5 ✓), Madison (76.6), Bryan (76.4), Morgan (75.9), Barrow (75.6 ✓)
- **NC:** Brunswick (82.0), Stanly (80.8), Lee (77.8 ✓), Union (76.6 ✓), Jackson (76.1), Macon (75.0), Pender (73.5), Moore (73.3), Lincoln (72.6), Franklin (72.2)

## Findings
1. **Income growth is in nominal dollars.**
   - Households earning $100K+ grew by a median of 54% across the 305 counties between the two ACS windows. Much of that is wages and inflation carrying households over a fixed line, not new affluent households.
   - Ranking within each state keeps the comparison fair, but the counts overstate real gains.
   - Decision for you: keep nominal, as specified, or compare against an inflation-adjusted cutoff (about $84K in 2016–2020 dollars against $100K in 2020–2024)? The adjustment can be interpolated from the published income brackets.
2. **Several of the fastest-growing counties fail the supply-gap gate.** In Jasper (SC), Horry and Brunswick, permits are keeping pace (1.1–1.7 units per new household). Berkeley fails on price growth relative to income instead. A volume builder may still want them. The growth-edge lens in Phase 2 will judge them on land and growth front rather than gap.
3. **Rural mountain counties rank high:** Union (GA), Pickens (GA), Jackson (NC), Macon (NC). Movers arriving there earn 24–48% more than those leaving, and building is light (under 1.2 units per new household). They look more like luxury-lens candidates than volume plays; the tract model will test that.
4. **Three tiny GA counties have no permit data** (Glascock, Taliaferro, Wilcox): they're outside the Building Permits Survey.

## Pending
- **Redfin county market tracker** (hand download): adds months of supply, the third supply-gap test.
- **FEMA National Risk Index** (hand download from RAPT): adds the risk penalty, up to 10 points.
- Rerun `make build score artifact` after either arrives; the app picks them up automatically.
