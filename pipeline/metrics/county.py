"""County metrics for the Phase 1 screen (all 305 counties in GA, NC and SC).

Writes data/processed/county_metrics.csv: one row per county with every measure, the inputs behind it and
reliability flags. Measures that need a hand-downloaded source (Redfin, FEMA risk) are blank, with the reason
recorded in data/processed/county_metrics_notes.json, until the file is in data/raw/.
"""

from __future__ import annotations

import gzip
import io
import json
import zipfile

import numpy as np
import pandas as pd

from pipeline.metrics import acs
from pipeline.settings import path, settings, state_fips

RAW = path("raw")


def counties() -> pd.DataFrame:
    import geopandas as gpd

    g = gpd.read_file(RAW / "boundaries" / "cb_2024_us_county_500k.zip")
    g = g[g.STATEFP.isin(state_fips())]
    states = settings()["project"]["states"]
    out = pd.DataFrame({
        "geoid": g.GEOID.values,
        "name": g.NAMELSAD.values,
        "state": [states[s]["abbr"] for s in g.STATEFP],
        "land_sq_mi": g.ALAND.values / 2_589_988.11,
    }).set_index("geoid")
    return out.join(cbsa_lookup())


def cbsa_lookup() -> pd.DataFrame:
    d = pd.read_excel(RAW / "boundaries" / "list1_2023.xlsx", header=2, dtype=str)
    d = d.dropna(subset=["FIPS State Code", "FIPS County Code"])
    d["geoid"] = d["FIPS State Code"].str.zfill(2) + d["FIPS County Code"].str.zfill(3)
    d = d[d["FIPS State Code"].isin(state_fips())].set_index("geoid")
    kind = d["Metropolitan/Micropolitan Statistical Area"].str.replace(" Statistical Area", "", regex=False)
    return pd.DataFrame({"cbsa": d["CBSA Code"], "cbsa_title": d["CBSA Title"], "cbsa_type": kind,
                         "cbsa_central": d["Central/Outlying County"]})


def population() -> pd.DataFrame:
    p = pd.read_csv(RAW / "popest" / "co-est2025-alldata.csv", encoding="latin1",
                    dtype={"STATE": str, "COUNTY": str})
    p = p[(p.SUMLEV == 50) & p.STATE.isin(state_fips())]
    p.index = p.STATE + p.COUNTY
    yrs = range(2021, 2026)
    out = pd.DataFrame({
        "pop_2020": p.POPESTIMATE2020,
        "pop_2025": p.POPESTIMATE2025,
        "dom_mig_2021_2025": sum(p[f"DOMESTICMIG{y}"] for y in yrs),
        "intl_mig_2021_2025": sum(p[f"INTERNATIONALMIG{y}"] for y in yrs),
    })
    out["pop_growth_abs"] = out.pop_2025 - out.pop_2020
    out["pop_growth_pct"] = 100 * out.pop_growth_abs / out.pop_2020
    out["dom_mig_rate"] = 100 * out.dom_mig_2021_2025 / out.pop_2020
    return out


def acs_demand() -> pd.DataFrame:
    w = settings()["demand"]["growth_window"]
    y0, y1 = int(w["start"]), int(w["end"])
    cutoffs = [settings()["demand"]["income_qualified_min"], *settings()["demand"]["income_qualified_alternates"]]
    out = {}
    for y in (y0, y1):
        hh = acs.table(y, "B11001", "county")
        inc = acs.table(y, "B19001", "county")
        med = acs.table(y, "B19013", "county")
        val = acs.table(y, "B25077", "county")
        age = acs.table(y, "B01001", "county")
        out[f"hh_{y}"] = acs.col(hh, "B11001", 1)
        out[f"hh_{y}_moe"] = acs.col(hh, "B11001", 1, "M")
        out[f"acs_pop_{y}"] = acs.col(age, "B01001", 1)
        for c in cutoffs:
            e, m = acs.sum_with_moe(inc, "B19001", acs.brackets_at_or_above(c))
            out[f"iq{c // 1000}k_hh_{y}"] = e
            out[f"iq{c // 1000}k_hh_{y}_moe"] = m
        out[f"med_income_{y}"] = acs.col(med, "B19013", 1)
        out[f"med_value_{y}"] = acs.col(val, "B25077", 1)
        e65, _ = acs.sum_with_moe(age, "B01001", acs.B01001_65_PLUS)
        out[f"age65_{y}"] = e65
    d = pd.DataFrame(out)
    d["hh_growth_abs"] = d[f"hh_{y1}"] - d[f"hh_{y0}"]
    d["hh_growth_pct"] = 100 * d.hh_growth_abs / d[f"hh_{y0}"]
    d["hh_growth_moe"] = np.sqrt(d[f"hh_{y0}_moe"] ** 2 + d[f"hh_{y1}_moe"] ** 2)
    for c in cutoffs:
        k = f"iq{c // 1000}k"
        d[f"{k}_hh_growth_abs"] = d[f"{k}_hh_{y1}"] - d[f"{k}_hh_{y0}"]
        d[f"{k}_hh_growth_pct"] = 100 * d[f"{k}_hh_growth_abs"] / d[f"{k}_hh_{y0}"].where(d[f"{k}_hh_{y0}"] > 0)
        moe = np.sqrt(d[f"{k}_hh_{y0}_moe"] ** 2 + d[f"{k}_hh_{y1}_moe"] ** 2)
        d[f"{k}_hh_growth_moe"] = moe
        d[f"{k}_unreliable"] = acs.cv(d[f"{k}_hh_{y1}"], d[f"{k}_hh_{y1}_moe"]) > settings()["demand"]["acs_cv_unreliable"]
    main = f"iq{settings()['demand']['income_qualified_min'] // 1000}k"
    d["iq_hh_growth_abs"] = d[f"{main}_hh_growth_abs"]
    d["iq_hh_growth_pct"] = d[f"{main}_hh_growth_pct"]
    d["iq_unreliable"] = d[f"{main}_unreliable"]
    # A change is "not distinguishable from zero" when its 90% margin is larger than the change itself.
    d["iq_growth_within_moe"] = d.iq_hh_growth_abs.abs() < d[f"{main}_hh_growth_moe"]
    d["income_growth_pct"] = 100 * (d[f"med_income_{y1}"] / d[f"med_income_{y0}"] - 1)
    d["age65_growth_pct"] = 100 * (d[f"age65_{y1}"] / d[f"age65_{y0}"] - 1)
    d["persons_per_hh"] = d[f"acs_pop_{y1}"] / d[f"hh_{y1}"]
    return d


def migration() -> pd.DataFrame:
    """Average AGI per return of in-movers vs. out-movers, summed over the configured tax-year pairs.

    Uses the IRS summary rows "Total Migration-US and Foreign" (state code 96). Suppressed values (-1) are
    treated as missing.
    """
    tot = {"in_n": 0, "in_agi": 0, "out_n": 0, "out_agi": 0}
    frames = {k: [] for k in tot}
    for pair in settings()["demand"]["irs_migration_years"]:
        for direction, here, there in (("in", "y2", "y1"), ("out", "y1", "y2")):
            # Encodings vary by year (some have a UTF-8 byte-order mark, some Latin-1 names like Doña Ana).
            f = pd.read_csv(RAW / "irs" / f"county{direction}flow{pair}.csv", dtype=str, encoding="latin1")
            f.columns = [c.replace("\xef\xbb\xbf", "").strip() for c in f.columns]
            for c in ("y1_statefips", "y2_statefips", "y1_countyfips", "y2_countyfips"):
                f[c] = f[c].str.strip().str.zfill(3 if "county" in c else 2)   # some years drop leading zeros
            f = f[(f[f"{there}_statefips"] == "96") & (f[f"{here}_statefips"].isin(state_fips()))]
            f.index = f[f"{here}_statefips"] + f[f"{here}_countyfips"]
            n = pd.to_numeric(f.n1, errors="coerce").where(lambda x: x >= 0)
            agi = pd.to_numeric(f.agi, errors="coerce").where(lambda x: x >= 0) * 1000
            frames[f"{direction}_n"].append(n.rename(pair))
            frames[f"{direction}_agi"].append(agi.rename(pair))
    d = pd.DataFrame({k: pd.concat(v, axis=1).sum(axis=1, min_count=len(v)) for k, v in frames.items()})
    d["in_agi_per_return"] = d.in_agi / d.in_n
    d["out_agi_per_return"] = d.out_agi / d.out_n
    d["migrant_agi_ratio"] = d.in_agi_per_return / d.out_agi_per_return
    d["net_migrant_agi"] = d.in_agi - d.out_agi
    d["net_migrant_returns"] = d.in_n - d.out_n
    return d


def permits() -> pd.DataFrame:
    """Units permitted by year (imputed totals, all structure types) and single-family units."""
    cols = {}
    for y in settings()["supply_gap"]["permit_years"]:
        f = pd.read_csv(RAW / "bps" / f"co{y}a.txt", header=None, skiprows=3, dtype=str)
        f = f[f[1].isin(state_fips())]
        f.index = f[1] + f[2]
        n = f[[7, 10, 13, 16]].apply(pd.to_numeric)
        cols[f"units_{y}"] = n.sum(axis=1)
        cols[f"sf_units_{y}"] = n[7]
    return pd.DataFrame(cols)


def fhfa() -> pd.DataFrame:
    f = pd.read_excel(RAW / "fhfa" / "hpi_at_county.xlsx", header=5, dtype={"FIPS code": str})
    f = f[f["FIPS code"].str[:2].isin(state_fips())]
    f["HPI"] = pd.to_numeric(f.HPI, errors="coerce")
    w = f.pivot_table(index="FIPS code", columns="Year", values="HPI")
    last = int(w.columns.max())
    first = last - 5
    return pd.DataFrame({f"hpi_{first}": w[first], f"hpi_{last}": w[last],
                         "hpi_growth_pct": 100 * (w[last] / w[first] - 1)}).rename_axis("geoid")


def redfin(notes: dict) -> pd.DataFrame:
    """Trailing 12-month averages of months of supply and median days on market, all residential types."""
    files = sorted((RAW / "redfin").glob("county_market_tracker*"))
    if not files:
        notes["redfin"] = "Redfin county market tracker not downloaded yet; months of supply and days on market are blank."
        return pd.DataFrame()
    p = files[0]
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", encoding="utf-8") as fh:
        r = pd.read_csv(fh, sep="\t", dtype=str)
    r.columns = [c.lower() for c in r.columns]
    need = {"period_end", "property_type", "months_of_supply", "median_dom", "table_id"}
    missing = need - set(r.columns)
    if missing:
        raise ValueError(f"Redfin file is missing expected columns: {sorted(missing)}")
    r = r[r.property_type.str.lower().str.startswith("all residential")]
    if "is_seasonally_adjusted" in r.columns:
        r = r[r.is_seasonally_adjusted.str.lower() == "false"]
    r["period_end"] = pd.to_datetime(r.period_end)
    latest = r.period_end.max()
    r = r[r.period_end > latest - pd.DateOffset(months=12)]
    # table_id is Redfin's region id; map to FIPS through the region name ("Jasper County, SC").
    r["key"] = r["region"].str.strip()
    for c in ("months_of_supply", "median_dom"):
        r[c] = pd.to_numeric(r[c], errors="coerce")
    g = r.groupby("key")[["months_of_supply", "median_dom"]].mean()
    notes["redfin"] = f"Trailing 12 months ending {latest:%Y-%m-%d}."
    return g.rename(columns={"median_dom": "dom"})


def nri(notes: dict) -> pd.DataFrame:
    files = [p for p in (RAW / "nri").glob("*") if p.is_file() and not p.name.endswith(".part")]
    if not files:
        notes["nri"] = "FEMA National Risk Index not downloaded yet; risk is blank."
        return pd.DataFrame()
    p = files[0]
    if p.suffix == ".zip":
        z = zipfile.ZipFile(p)
        name = next(n for n in z.namelist() if n.lower().endswith(".csv") and "count" in n.lower())
        d = pd.read_csv(io.BytesIO(z.read(name)), dtype={"STCOFIPS": str})
    else:
        d = pd.read_csv(p, dtype={"STCOFIPS": str})
    if "STCOFIPS" not in d.columns or "RISK_SCORE" not in d.columns:
        raise ValueError("NRI file lacks STCOFIPS or RISK_SCORE; check which table was downloaded.")
    d = d[d.STCOFIPS.str[:2].isin(state_fips())].set_index("STCOFIPS")
    keep = {"RISK_SCORE": "nri_risk"}
    for h in ("HRCN", "CFLD", "RFLD"):
        if f"{h}_RISKS" in d.columns:
            keep[f"{h}_RISKS"] = f"nri_{h.lower()}"
    notes["nri"] = f"From {p.name}."
    return d[list(keep)].rename(columns=keep)


def build() -> pd.DataFrame:
    notes: dict = {}
    c = counties()
    d = (c.join(population()).join(acs_demand()).join(migration()).join(permits()).join(fhfa()))

    # Permits per new household, both measured over the same five years (mid-2020 to mid-2025):
    # new households are estimated as population change divided by current persons per household.
    yrs = [y for y in settings()["supply_gap"]["permit_years"] if y >= 2021]
    d["permits_units"] = sum(d[f"units_{y}"] for y in yrs)
    no_bps = d.index[d.permits_units.isna()].tolist()
    if no_bps:
        notes["permits"] = ("Not in the Building Permits Survey in any year, so permits are blank: "
                            + ", ".join(f"{d.at[g, 'name']}, {d.at[g, 'state']}" for g in no_bps) + ".")
    d["permits_sf_units"] = sum(d[f"sf_units_{y}"] for y in yrs)
    d["est_new_hh"] = d.pop_growth_abs / d.persons_per_hh
    d["permits_per_new_hh"] = (d.permits_units / d.est_new_hh).where(d.est_new_hh > 0)
    d["price_vs_income_gap"] = d.hpi_growth_pct - d.income_growth_pct

    rf = redfin(notes)
    if not rf.empty:
        d["redfin_key"] = d["name"] + ", " + d["state"]
        d = d.join(rf, on="redfin_key")
        d["redfin_matched"] = d.months_of_supply.notna()
    else:
        d["months_of_supply"] = np.nan
        d["dom"] = np.nan
    rk = nri(notes)
    if not rk.empty:
        d = d.join(rk)
    else:
        d["nri_risk"] = np.nan

    d["cbsa_type"] = d.cbsa_type.fillna("Rural")
    d["cbsa_title"] = d.cbsa_title.fillna("Rural " + d.state)
    validate(d)
    out = path("processed")
    d.sort_index().to_csv(out / "county_metrics.csv")
    (out / "county_metrics_notes.json").write_text(json.dumps(notes, indent=2) + "\n")
    return d


def validate(d: pd.DataFrame) -> None:
    expected = {v["abbr"]: v["counties"] for v in settings()["project"]["states"].values()}
    got = d.groupby("state").size().to_dict()
    if got != expected:
        raise AssertionError(f"county counts {got} != {expected}")
    if not d.index.is_unique:
        raise AssertionError("duplicate county GEOIDs")
    # permits_units is not required: three small GA counties (Glascock, Taliaferro, Wilcox) are outside the
    # Building Permits Survey universe in every year; they're left blank with a recorded reason.
    required = ["pop_2020", "pop_2025", "hh_2020", "hh_2024", "iq_hh_growth_abs", "med_income_2024",
                "in_n", "out_n"]
    nulls = {c: d.index[d[c].isna()].tolist() for c in required if d[c].isna().any()}
    if nulls:
        raise AssertionError(f"required fields missing: {nulls}")


if __name__ == "__main__":
    df = build()
    print(f"{len(df)} counties written")
