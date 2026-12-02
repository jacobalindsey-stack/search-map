"""Source registry. One module per source; each exposes SOURCE (and sometimes more)."""

from pipeline.fetch import acs, basemap, boundaries, bps, fhfa, irs, lodes, misc2, nri, popest, redfin, spatial, tracts

tracts.add_areawater()

SOURCES = [
    # Phase 1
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
    # Phase 2
    tracts.TRACTS,
    tracts.ZCTA,
    tracts.WATER,
    tracts.PLACE_PERMITS,
    fhfa.TRACT,
    lodes.SOURCE,
    misc2.ZILLOW,
    misc2.CPI,
    misc2.OZ,
    misc2.NWI,
    misc2.ECHO,
    spatial.PADUS,
    spatial.CWS,
    spatial.NLCD,
    spatial.DEM,
    spatial.NFHL,
]
