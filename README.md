# search-map

A screening map for single-family land in Georgia, South Carolina and North Carolina, built from public data.

- **County screen:** all 305 counties ranked on demand and supply gap.
- **Tract model:** 3,625 tracts (all of SC plus the Charlotte, Atlanta, Savannah and Augusta metros). Three gates (demand, supply gap, buildable), two lenses (growth edge, luxury), search zones, and overlays for moratoria, precedents, opportunity zones and sewer plants.

## Use
```
uv sync && npm install
make fetch      # downloads (cached, checksummed); Redfin and FEMA risk data are hand downloads
make build      # metrics, including the 30 m land constraint raster (slow)
make score      # gates, lenses, zones, back-test
make artifact   # web/index.html for local use, dist/artifact/ for a claude.ai artifact
make serve      # http://localhost:8000
make test
```

Plan: `PLAN.md`. Method: `docs/METHODS.md`. Sources: `docs/DATA_SOURCES.md`. Moratorium research: `docs/MORATORIA.md`. Phase reports: `reports/`. Conventions: `CLAUDE.md`.

Not for search engines: pages carry `noindex, nofollow`.
