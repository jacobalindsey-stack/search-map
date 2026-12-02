"""Assemble every tract measure into data/processed/tract_metrics.csv (one row per tract in scope)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from pipeline.geo.tracts import tracts
from pipeline.metrics import tract_access as ta
from pipeline.metrics import tract_demand
from pipeline.settings import path, settings


def redfin_zip(notes: dict) -> pd.Series | None:
    files = sorted((path("raw") / "redfin").glob("zip_code_market_tracker*"))
    if not files:
        notes["months_of_supply"] = ("Redfin ZIP market tracker not downloaded; months of supply is blank, so the "
                                     "supply-gap gate uses the tests that have data.")
        return None
    import gzip
    p = files[0]
    with (gzip.open(p, "rt") if p.suffix == ".gz" else open(p)) as fh:
        r = pd.read_csv(fh, sep="\t", dtype=str)
    r.columns = [c.lower() for c in r.columns]
    r = r[r.property_type.str.lower().str.startswith("all residential")]
    r["period_end"] = pd.to_datetime(r.period_end)
    r = r[r.period_end > r.period_end.max() - pd.DateOffset(months=12)]
    r["zip"] = r.region.str.extract(r"(\d{5})")[0]
    r["months_of_supply"] = pd.to_numeric(r.months_of_supply, errors="coerce")
    notes["months_of_supply"] = f"Redfin ZIP tracker, trailing 12 months to {r.period_end.max():%Y-%m-%d}."
    return r.groupby("zip").months_of_supply.mean()


def build() -> pd.DataFrame:
    notes: dict = {}
    t = tracts()
    base = pd.DataFrame(t.drop(columns="geometry")).set_index("geoid")
    d = base.join(tract_demand.build("tract"))
    cm = pd.read_csv(path("processed") / "county_metrics.csv", dtype={"geoid": str}).set_index("geoid")
    d["county_name"] = d.county.map(cm["name"])
    d["county_migrant_agi_ratio"] = d.county.map(cm.migrant_agi_ratio)
    d["county_pop_growth_pct"] = d.county.map(cm.pop_growth_pct)

    st = settings()["demand"]
    d["jobs_within_commute"] = ta.jobs_within(st["commute_minutes"])
    d[f"jobs_within_{st['commute_minutes_alternate']}min"] = ta.jobs_within(st["commute_minutes_alternate"])

    d = d.join(ta.jurisdiction_permits(cm))
    h = ta.fhfa_tract()
    d = d.join(h)
    d["price_vs_income_gap"] = d.hpi_growth_pct - d.income_growth_pct
    notes["hpi"] = f"FHFA tract index {h.attrs['years'][0]}-{h.attrs['years'][1]} (developmental)."

    rf = redfin_zip(notes)
    d["months_of_supply"] = ta.zip_to_tract(rf) if rf is not None else np.nan
    z, month = ta.zillow_top_tier()
    d["zhvi_top_tier"] = ta.zip_to_tract(z)
    notes["zhvi"] = f"Zillow top-tier home value index, {month}, ZIP spread to tracts by area."

    c = pd.read_csv(path("interim") / "tract_constraints.csv", dtype={"geoid": str}).set_index("geoid")
    d = d.join(c.rename(columns={"land_acres": "raster_land_acres"}))   # land_acres stays the Census land area
    d["developable_acres"] = d.developable_acres
    d["sewer_access_acres"] = d.dev_sewer_acres
    d["in_water_service"] = d.dev_water_acres / d.developable_acres.where(d.developable_acres > 0)
    d["new_dev_acres_5yr"] = d.new_dev_acres
    d["housing_density"] = d[f"units_{st['growth_window']['end']}"] / d.land_acres.where(d.land_acres > 0)

    shore, lakes = ta.water_layers()
    geoms = t.set_index("geoid").geometry
    d["shore_dist_mi"] = ta.distance_mi(geoms, shore)
    d["lake_dist_mi"] = ta.distance_mi(geoms, lakes)
    d["water_dist_mi"] = d[["shore_dist_mi", "lake_dist_mi"]].min(axis=1)
    lux = ta.luxury_communities()
    d["amenity_dist_mi"] = ta.distance_mi(geoms, lux)
    notes["amenity"] = f"{len(lux)} located luxury communities (see data/manual/luxury_communities.csv)."

    nri = sorted(p for p in (path("raw") / "nri").glob("*") if p.is_file())
    d["nri_risk"] = np.nan
    if not nri:
        notes["nri"] = "FEMA National Risk Index not downloaded; the luxury risk penalty is off."
    notes["coverage"] = json.loads((path("interim") / "constraint_coverage.json").read_text())

    validate(d)
    out = path("processed")
    d.to_csv(out / "tract_metrics.csv")
    (out / "tract_metrics_notes.json").write_text(json.dumps(notes, indent=1, default=str))
    return d


def validate(d: pd.DataFrame) -> None:
    if not d.index.is_unique:
        raise AssertionError("duplicate tract GEOIDs")
    for c in ("hh_2024", "jobs_within_commute", "developable_acres", "land_acres"):
        if d[c].isna().any():
            bad = d.index[d[c].isna()].tolist()[:5]
            raise AssertionError(f"{c} missing for {d[c].isna().sum()} tracts, e.g. {bad}")


if __name__ == "__main__":
    d = build()
    print(len(d), "tracts written")
