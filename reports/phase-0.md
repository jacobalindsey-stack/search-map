# Phase 0: scaffold

*December 1, 2026*

## Done
- Project set up: Python via `uv` (geopandas, rasterio, exactextract, libpysal and the rest), `mapshaper` 0.8.2 pinned for geometry, Makefile, settings file with every default marked as an assumption.
- Download framework: one module per source; each file cached once in `data/raw/` with a SHA-256 checksum. `docs/raw_files.csv` is the committed list of every file, its size and checksum.
- `docs/DATA_SOURCES.md` documents each Phase 1 source: URL, vintage, geography, fields, terms and caveats.
- Seed inputs in `data/manual/`. Every row is marked unverified until checked.
- 12 unit tests pass (download caching, key redaction, error pages, hand downloads, settings, and county and tract coverage).

## `make fetch` result
Every automatic Phase 1 source downloaded and checksummed (38 files, about 1.1 GB):
- boundaries
- ACS for both windows, 8 tables each
- population estimates, vintage 2025
- IRS migration, 2019–2020 through 2023–2024
- permits, 2020–2025
- FHFA county index

**Two sources wait on a hand download:**
- **Redfin county market tracker:** Redfin's server refuses scripted downloads.
- **FEMA National Risk Index:** the standalone NRI site has been retired, and its links now redirect to FEMA's Resilience Analysis and Planning Tool (RAPT).

## Findings that changed the plan
1. **The Census API refuses all keyless requests** from this workspace, not just tract queries. The bulk table files on www2.census.gov replace it for both ACS windows, with margins of error and no key.
2. **No tract crosswalk needed.** The 2016–2020 and 2020–2024 ACS cover exactly the same 6,791 tracts in GA, NC and SC (2,796, 2,672 and 1,323).
3. **FHFA moved its files** to `/hpi/download/annual/`. The county index runs through 2025 but covers 284 of 305 counties. The 21 without one are low-sales rural counties.
4. **The FEMA National Risk Index left its own site.** Until a file is in hand, Phase 1 can rank counties without the risk measure and mark it as pending.

## Open items
- Hand downloads: Redfin and the NRI county table, both uploaded to this session.
- Greenville County moratorium: the seed row is sourced to the September 2025 council agenda. The 12-month moratorium has probably expired; confirm its status.
- The luxury lens's default weights add to 90 plus a −10 risk penalty, not 100. Scores are rescaled, so this changes nothing unless you want different proportions.
- Still waiting on your decisions: growth window (question 3 in `PLAN.md`), luxury demand gate (question 4), back-test controls (question 5).
