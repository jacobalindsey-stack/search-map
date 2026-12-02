# search-map: conventions

A screening map for single-family land in Georgia, South Carolina and North Carolina (SC first). Three gates (demand, supply gap, buildable) and two lenses (growth edge, luxury). Plan: `PLAN.md`. Method: `docs/METHODS.md`. Sources: `docs/DATA_SOURCES.md`.

## Hard rules
- **No names.** No company, employer, client, consultant or personal names anywhere: code, config, comments, commits, docs, reports, the app or seed data. Describe firms by role ("civil engineers", "the team"). Public places (communities, counties, cities) may be named.
- **No search engines.** Every HTML page carries `<meta name="robots" content="noindex, nofollow">`. Any hosted copy also sends `X-Robots-Tag: noindex, nofollow` and serves a `robots.txt` that disallows everything. Never link to it from a public site.
- **Never invent data.** If a source can't be reached or a field doesn't exist, stop and report it. No guessed values, coordinates or dates. Unverified seed rows say so in their `verification` column.
- **Ask before** spending money, signing up for anything beyond a free API key, or changing the scoring logic in `PLAN.md` and `config/settings.yaml`.
- **Secrets** go in `.env` (gitignored), never in code, config, logs, commits or chat. API keys are redacted from URLs before they're written anywhere (`pipeline/fetch/base.py: redact`).
- **Writing style:** plain language. Say "Southeast", never "the South" or "SE". Never zero-pad numbers in prose or the app (1, not 01). FIPS codes and GEOIDs keep their leading zeros: they're identifiers, not numbers, so always read them as strings.

## Commands
- `make fetch` (`PHASE=2 make fetch` for later sources): download and checksum. Cached files are skipped; `uv run python -m pipeline.fetch --only <key> --force` re-downloads one source. Exit code 2 means only hand downloads are missing.
- `make test`: unit tests (`uv run pytest -q`).
- `make build`, `make score`, `make web`, `make artifact`: county screen and tract model (see Makefile). `make serve` runs the dev app.
- Slow steps: `pipeline.metrics.constraints` (30 m raster, about 15–30 minutes) and `pipeline.metrics.wwtp` (first run streams about 20 GB of discharge reports; later runs use `data/interim/dmr_monthly_flows.csv`).
- Python via `uv` (`uv sync`); Node only for `mapshaper` (pinned in `package.json`).

## Data layout
- `data/raw/<source>/`: untouched downloads; `data/raw/manifest.json` holds URL, SHA-256, size and date. `docs/raw_files.csv` is the committed copy.
- `data/interim/`, `data/processed/`: pipeline outputs. All of `data/` is gitignored except `data/manual/`.
- `data/manual/`: hand-maintained inputs, in git.
- Hand downloads (Redfin, FEMA Risk Index): put the file in `data/raw/<key>/` and rerun `make fetch`.

## Geography
- States: GA 13, NC 37, SC 45. Expected counties: 159, 100, 46 (305).
- 2020 tract geography throughout. ACS 2016–2020 and 2020–2024 share the same 6,791 tract GEOIDs in these states, so no crosswalk.
- Store geometry in EPSG:4326; compute areas and distances in EPSG:5070.
- CBSA from the July 2023 delineation; tracts outside a CBSA are "rural" plus their state.

## Decisions log
- Dec 1, 2026: ACS comes from bulk table-based summary files, not the Census API, which refuses keyless requests from this workspace. The 2016–2020 files are in Census's "prototype" folder (same estimates, newer layout).
- Dec 1, 2026: FHFA files moved to `/hpi/download/annual/`.
- Dec 1, 2026: The FEMA National Risk Index standalone site is retired (redirects to RAPT on fema.gov), so NRI is a hand download. Redfin is also a hand download (its file server refuses scripts).
- Dec 2, 2026: Income-qualified growth compares in constant dollars (CPI-U deflated cutoff for the start window), approved.
- Dec 2, 2026: The luxury lens passes Gate 1 on luxury demand (county mover income ratio, $1M+ share change, seasonal share), approved.
- Dec 2, 2026: Moratoria are researched by hand into `data/manual/jurisdictions.csv`, shown on the map and flagged on zones, not scored. Making them a hard gate needs approval.
- Dec 2, 2026: Annual NLCD and PAD-US file downloads sit behind a login-gated USGS file manager; use NLCD 2016/2021 via MRLC's coverage service and PAD-US via the USGS map service instead. Don't reverse-engineer the file manager.
- Dec 1, 2026: Network access for this workspace runs through the "search-map (public data hosts)" cloud environment; add hosts there, not by workarounds.
