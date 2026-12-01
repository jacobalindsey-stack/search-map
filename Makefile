# Southeast Search-Area Map. Run `make help` for targets.
PY := uv run python
PHASE ?= 1

.PHONY: help fetch build score web artifact test all refresh

help:
	@echo "fetch     download and checksum sources up to PHASE (default 1); cached files are skipped"
	@echo "build     build interim layers and metrics      (Phase 1+)"
	@echo "score     gates, lenses and zones               (Phase 1+)"
	@echo "web       export data for the dev app           (Phase 1+)"
	@echo "artifact  build the self-contained bundle       (Phase 1+)"
	@echo "test      run unit tests"
	@echo "all       fetch, build, score, web, artifact, test"

fetch:
	$(PY) -m pipeline.fetch --phase $(PHASE)

build score web artifact:
	@echo "make $@: not built yet (arrives in Phase 1)"; exit 1

test:
	uv run pytest -q

all: fetch build score web artifact test

refresh:
	@echo "make refresh: arrives in Phase 4"; exit 1
