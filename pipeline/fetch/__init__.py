"""Source registry. One module per source; each exposes SOURCE (and sometimes more)."""

from pipeline.fetch import acs, boundaries, bps, fhfa, irs, nri, popest, redfin

SOURCES = [
    boundaries.SOURCE,
    acs.SOURCE,
    popest.SOURCE,
    irs.SOURCE,
    bps.SOURCE,
    fhfa.SOURCE,
    redfin.SOURCE,
    nri.SOURCE,
    fhfa.TRACT,
]
