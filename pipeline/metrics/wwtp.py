"""Municipal wastewater plants (publicly owned treatment works) with capacity headroom.

Design flow comes from ICIS permits (TOTAL_DESIGN_FLOW_NMBR, MGD). Actual flow is the average of monthly-average
effluent flow (parameter 50050) reported on discharge monitoring reports over the configured window, summed over a
plant's outfalls for each month. Headroom % = 100 x (1 - actual / design).

Writes data/interim/wwtp.csv. Permit status codes kept: EFF (effective), ADC (administratively continued),
EXP (expired but in use pending renewal).
"""

from __future__ import annotations

import io
import zipfile

import numpy as np
import pandas as pd

from pipeline.settings import path, settings

RAW = path("raw") / "echo"
STATES = ("GA", "NC", "SC")
KEEP_STATUS = {"EFF", "ADC", "EXP"}


def plants() -> pd.DataFrame:
    z = zipfile.ZipFile(RAW / "npdes_downloads.zip")
    cols = ["EXTERNAL_PERMIT_NMBR", "VERSION_NMBR", "FACILITY_TYPE_INDICATOR", "PERMIT_TYPE_CODE", "PERMIT_STATUS_CODE",
            "TOTAL_DESIGN_FLOW_NMBR", "ACTUAL_AVERAGE_FLOW_NMBR", "PERMIT_NAME", "EXPIRATION_DATE"]
    parts = []
    with z.open("ICIS_PERMITS.csv") as f:
        for ch in pd.read_csv(f, usecols=cols, dtype=str, chunksize=500_000):
            ch = ch[ch.EXTERNAL_PERMIT_NMBR.str[:2].isin(STATES) & (ch.FACILITY_TYPE_INDICATOR == "POTW")]
            parts.append(ch)
    p = pd.concat(parts)
    p["VERSION_NMBR"] = pd.to_numeric(p.VERSION_NMBR, errors="coerce")
    p = p.sort_values("VERSION_NMBR").drop_duplicates("EXTERNAL_PERMIT_NMBR", keep="last")
    p = p[p.PERMIT_STATUS_CODE.isin(KEEP_STATUS)]
    p["design_mgd"] = pd.to_numeric(p.TOTAL_DESIGN_FLOW_NMBR, errors="coerce")
    # A "design flow" over 1,000 MGD is a value entered in gallons per day; convert.
    big = p.design_mgd > 1000
    p.loc[big, "design_mgd"] = p.loc[big, "design_mgd"] / 1e6
    p["design_source"] = np.where(p.design_mgd > 0, np.where(big, "permit design flow (entered in gallons, converted)",
                                                              "permit design flow"), "")
    p["permit_avg_mgd"] = pd.to_numeric(p.ACTUAL_AVERAGE_FLOW_NMBR, errors="coerce")

    fac_cols = ["NPDES_ID", "FACILITY_NAME", "CITY", "COUNTY_CODE", "STATE_CODE", "GEOCODE_LATITUDE", "GEOCODE_LONGITUDE"]
    with z.open("ICIS_FACILITIES.csv") as f:
        fac = pd.concat(ch[ch.NPDES_ID.isin(p.EXTERNAL_PERMIT_NMBR)]
                        for ch in pd.read_csv(f, usecols=fac_cols, dtype=str, chunksize=500_000))
    fac = fac.drop_duplicates("NPDES_ID")
    out = p.merge(fac, left_on="EXTERNAL_PERMIT_NMBR", right_on="NPDES_ID", how="left")
    out["lat"] = pd.to_numeric(out.GEOCODE_LATITUDE, errors="coerce")
    out["lon"] = pd.to_numeric(out.GEOCODE_LONGITUDE, errors="coerce")
    return out.rename(columns={"EXTERNAL_PERMIT_NMBR": "permit"})[
        ["permit", "PERMIT_NAME", "FACILITY_NAME", "CITY", "STATE_CODE", "PERMIT_STATUS_CODE", "design_mgd",
         "permit_avg_mgd", "lat", "lon"]]


def monthly_flows(permits: set[str]) -> tuple[pd.DataFrame, pd.Series]:
    """Monthly effluent flow per permit, and each permit's highest monthly-average flow limit (MGD)."""
    cache = path("interim") / "dmr_monthly_flows.csv"
    lcache = path("interim") / "dmr_flow_limits.csv"
    if cache.exists() and lcache.exists():
        d = pd.read_csv(cache, dtype={"EXTERNAL_PERMIT_NMBR": str})
        d["month"] = pd.PeriodIndex(d.month, freq="M")
        lim = pd.read_csv(lcache, dtype={"EXTERNAL_PERMIT_NMBR": str}).set_index("EXTERNAL_PERMIT_NMBR").limit_mgd
        return d, lim
    cols = ["EXTERNAL_PERMIT_NMBR", "PERM_FEATURE_NMBR", "PARAMETER_CODE", "STATISTICAL_BASE_TYPE_CODE",
            "MONITORING_LOCATION_CODE", "MONITORING_PERIOD_END_DATE", "DMR_VALUE_STANDARD_UNITS", "STANDARD_UNIT_CODE",
            "LIMIT_VALUE_STANDARD_UNITS"]
    rows = []
    for fy in ("fy2025", "fy2026"):
        z = zipfile.ZipFile(RAW / f"npdes_dmrs_{fy}.zip")
        name = z.namelist()[0]
        with z.open(name) as f:
            for ch in pd.read_csv(io.TextIOWrapper(f, encoding="latin1"), usecols=cols, dtype=str, chunksize=2_000_000):
                ch = ch[(ch.PARAMETER_CODE == "50050") & ch.EXTERNAL_PERMIT_NMBR.isin(permits)
                        & (ch.STATISTICAL_BASE_TYPE_CODE == "AVG") & (ch.MONITORING_LOCATION_CODE == "1")]
                if len(ch):
                    rows.append(ch)
    d = pd.concat(rows)
    lim = pd.to_numeric(d.LIMIT_VALUE_STANDARD_UNITS, errors="coerce").where(d.STANDARD_UNIT_CODE == "03")
    # Sum limits over outfalls (each outfall's highest limit), like flows.
    lim = (d.assign(lim=lim).groupby(["EXTERNAL_PERMIT_NMBR", "PERM_FEATURE_NMBR"]).lim.max()
           .groupby("EXTERNAL_PERMIT_NMBR").sum(min_count=1).rename("limit_mgd"))
    lim.reset_index().to_csv(lcache, index=False)
    d["mgd"] = pd.to_numeric(d.DMR_VALUE_STANDARD_UNITS, errors="coerce")
    d = d[d.STANDARD_UNIT_CODE == "03"].dropna(subset=["mgd"])            # 03 = million gallons per day
    d["month"] = pd.to_datetime(d.MONITORING_PERIOD_END_DATE, format="%m/%d/%Y").dt.to_period("M")
    # One value per outfall per month (some report duplicates), then summed over outfalls.
    d = d.groupby(["EXTERNAL_PERMIT_NMBR", "PERM_FEATURE_NMBR", "month"]).mgd.max().reset_index()
    d = d.groupby(["EXTERNAL_PERMIT_NMBR", "month"]).mgd.sum().reset_index()
    d.to_csv(cache, index=False)
    return d, lim


def build() -> pd.DataFrame:
    p = plants()
    m, lim = monthly_flows(set(p.permit))
    # Where the permit has no design flow, use the permitted monthly-average flow limit (normally the design capacity).
    p["flow_limit_mgd"] = p.permit.map(lim)
    use_lim = ~(p.design_mgd > 0) & (p.flow_limit_mgd > 0)
    p.loc[use_lim, "design_mgd"] = p.loc[use_lim, "flow_limit_mgd"]
    p.loc[use_lim, "design_source"] = "permitted monthly-average flow limit"
    # Hand-supplied capacities (from utilities, civil engineers or the EPA needs survey) override everything.
    man = path("manual") / "wwtp_capacity.csv"
    if man.exists():
        mc = pd.read_csv(man, dtype={"permit": str})
        mc = mc[pd.to_numeric(mc.design_mgd, errors="coerce") > 0].set_index("permit")
        hit = p.permit.isin(mc.index)
        if not hit.any():
            hit = None
    if man.exists() and hit is not None:
        p.loc[hit, "design_mgd"] = p.loc[hit, "permit"].map(mc.design_mgd.astype(float))
        p.loc[hit, "design_source"] = "hand-supplied: " + p.loc[hit, "permit"].map(mc.source.fillna("")).astype(str)
    p = p[p.design_mgd > 0]
    months = settings()["buildable"]["wwtp_flow_months"]
    last = m.month.max()
    m = m[m.month > last - months]
    agg = m.groupby("EXTERNAL_PERMIT_NMBR").agg(dmr_avg_mgd=("mgd", "mean"), dmr_months=("month", "nunique"))
    p = p.merge(agg, left_on="permit", right_index=True, how="left")
    p["headroom_pct"] = 100 * (1 - p.dmr_avg_mgd / p.design_mgd)
    p["flow_window"] = f"{(last - months + 1)} to {last}"
    # Too few months to judge: leave headroom unknown rather than guess.
    p.loc[~(p.dmr_months >= 12), "headroom_pct"] = np.nan
    # Reported flow more than twice design almost always means mixed units (gallons vs. million gallons per day),
    # not a plant running at 200%+; treat as unknown.
    p["flow_units_suspect"] = p.headroom_pct < -100
    p.loc[p.flow_units_suspect, "headroom_pct"] = np.nan
    p["headroom_ok"] = (p.headroom_pct >= settings()["buildable"]["wwtp_min_headroom_pct"]).astype(object)
    p.loc[p.headroom_pct.isna(), "headroom_ok"] = None
    p.to_csv(path("interim") / "wwtp.csv", index=False)
    return p


if __name__ == "__main__":
    p = build()
    print(len(p), "municipal plants;", int(p.headroom_pct.notna().sum()), "with 12+ months of flow;",
          int((p.headroom_ok == True).sum()), "with headroom >=", settings()["buildable"]["wwtp_min_headroom_pct"], "%")
    print(p.headroom_pct.describe().round(1).to_dict())
