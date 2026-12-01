"""Source registry. One module per source; each exposes SOURCE (and sometimes more)."""

from pipeline.fetch import acs, basemap, boundaries, bps, fhfa, irs, nri, popest, redfin

SOURCES = [
    boundaries.SOURCE,
    basemap.SOURCE,
    acs.SOURCE,
    acs.DOCS,
    popest.SOURCE,
    irs.SOURCE,
    bps.SOURCE,
    fhfa.SOURCE,
    redfin.SOURCE,
    nri.SOURCE,
    fhfa.TRACT,
]
