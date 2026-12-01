# Southeast Search-Area Map. Run `make help` for targets.
PY := uv run python
PHASE ?= 1

.PHONY: help fetch build score web artifact serve test all refresh

help:
	@echo "fetch     download and checksum sources up to PHASE (default 1); cached files are skipped"
	@echo "build     compute metrics"
	@echo "score     percentiles, gates and scores"
	@echo "web       export map data and build web/index.html"
	@echo "artifact  build the self-contained bundle in dist/artifact"
	@echo "serve     serve the dev app at http://localhost:8000"
	@echo "test      run unit tests"
	@echo "all       fetch, build, score, web, artifact, test"

fetch:
	$(PY) -m pipeline.fetch --phase $(PHASE)

build:
	$(PY) -m pipeline.metrics.county

score:
	$(PY) -m pipeline.score.county

web:
	$(PY) -m pipeline.export.web
	$(PY) -m pipeline.export.bundle dev

artifact: web
	$(PY) -m pipeline.export.bundle artifact

serve:
	@echo "Open http://localhost:8000"; cd web && python3 -m http.server 8000

test:
	uv run pytest -q

all: fetch build score web artifact test

refresh:
	@echo "make refresh: arrives in Phase 4"; exit 1
