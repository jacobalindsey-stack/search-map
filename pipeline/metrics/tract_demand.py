"""Tract demand and housing-market measures from the ACS (both windows), with margins and reliability flags.

Income-qualified households: households at or above the cutoff in the end window, compared with households at or
above the same cutoff deflated to start-window dollars (CPI-U annual averages), when income_real_dollars is on.
A cutoff that falls inside an income bracket is handled by linear interpolation within that bracket.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from pipeline.metrics import acs
from pipeline.settings import path, settings

B19001_EDGES = [(i, lo, hi) for (i, lo), hi in zip(
    sorted(acs.B19001_LOWER.items()),
    [10000, 15000, 20000, 25000, 30000, 35000, 40000, 45000, 50000, 60000, 75000, 100000, 125000, 150000, 200000, None])]


def cpi_ratio(y0: int, y1: int) -> float:
    c = pd.read_csv(path("raw") / "cpi" / "CPIAUCNS.csv")
    c.columns = ["date", "cpi"]
    c["year"] = c.date.str[:4].astype(int)
    a = c.groupby("year").cpi.mean()
    if y0 not in a.index or y1 not in a.index or (c.year == y1).sum() < 12:
        raise ValueError(f"CPI annual averages for {y0} and {y1} not available")
    return float(a[y1] / a[y0])


def households_at_or_above(df: pd.DataFrame, cutoff: float, level: str = "") -> tuple[pd.Series, pd.Series]:
    """Households with income >= cutoff, interpolating linearly inside the bracket that contains the cutoff."""
    total = 0
    moe_sq = 0
    for i, lo, hi in B19001_EDGES:
        e = acs.col(df, "B19001", i)
        m = acs.col(df, "B19001", i, "M")
        if lo >= cutoff:
            share = 1.0
        elif hi is not None and lo < cutoff < hi:
            share = (hi - cutoff) / (hi - lo)
        else:
            continue
        total = total + share * e
        moe_sq = moe_sq + (share * m) ** 2
    return total, np.sqrt(moe_sq)


def build(level: str = "tract") -> pd.DataFrame:
    st = settings()["demand"]
    y0, y1 = int(st["growth_window"]["start"]), int(st["growth_window"]["end"])
    cutoff = st["income_qualified_min"]
    ratio = cpi_ratio(y0, y1) if st.get("income_real_dollars") else 1.0
    out = {}
    for y in (y0, y1):
        hh = acs.table(y, "B11001", level)
        inc = acs.table(y, "B19001", level)
        age = acs.table(y, "B01001", level)
        ten = acs.table(y, "B25003", level)
        vac = acs.table(y, "B25004", level)
        val = acs.table(y, "B25075", level)
        out[f"hh_{y}"] = acs.col(hh, "B11001", 1)
        out[f"hh_{y}_moe"] = acs.col(hh, "B11001", 1, "M")
        c = cutoff / ratio if y == y0 else cutoff
        out[f"iq_hh_{y}"], out[f"iq_hh_{y}_moe"] = households_at_or_above(inc, c)
        out[f"iq_hh_nominal_{y}"], _ = households_at_or_above(inc, cutoff)
        out[f"age65_{y}"], _ = acs.sum_with_moe(age, "B01001", acs.B01001_65_PLUS)
        out[f"pop_{y}"] = acs.col(age, "B01001", 1)
        owner = acs.col(ten, "B25003", 2)
        occupied = acs.col(ten, "B25003", 1)
        units = occupied + acs.col(vac, "B25004", 1)
        out[f"units_{y}"] = units
        out[f"owner_units_{y}"] = owner
        out[f"seasonal_{y}"] = acs.col(vac, "B25004", 6)
        e1m, m1m = acs.sum_with_moe(val, "B25075", acs.B25075_1M_PLUS)
        out[f"owner_1m_plus_{y}"] = e1m
        out[f"owner_1m_plus_{y}_moe"] = m1m
        out[f"owner_valued_{y}"] = acs.col(val, "B25075", 1)
        out[f"med_income_{y}"] = acs.col(acs.table(y, "B19013", level), "B19013", 1)
        out[f"med_value_{y}"] = acs.col(acs.table(y, "B25077", level), "B25077", 1)
    d = pd.DataFrame(out)
    d["hh_growth_abs"] = d[f"hh_{y1}"] - d[f"hh_{y0}"]
    d["hh_growth_pct"] = 100 * d.hh_growth_abs / d[f"hh_{y0}"].where(d[f"hh_{y0}"] > 0)
    d["hh_growth_moe"] = np.sqrt(d[f"hh_{y0}_moe"] ** 2 + d[f"hh_{y1}_moe"] ** 2)
    d["iq_hh_growth_abs"] = d[f"iq_hh_{y1}"] - d[f"iq_hh_{y0}"]
    d["iq_hh_growth_pct"] = 100 * d.iq_hh_growth_abs / d[f"iq_hh_{y0}"].where(d[f"iq_hh_{y0}"] > 0)
    d["iq_hh_growth_nominal"] = d[f"iq_hh_nominal_{y1}"] - d[f"iq_hh_nominal_{y0}"]
    moe = np.sqrt(d[f"iq_hh_{y0}_moe"] ** 2 + d[f"iq_hh_{y1}_moe"] ** 2)
    d["iq_hh_growth_moe"] = moe
    d["iq_unreliable"] = acs.cv(d[f"iq_hh_{y1}"], d[f"iq_hh_{y1}_moe"]) > st["acs_cv_unreliable"]
    d["iq_growth_within_moe"] = d.iq_hh_growth_abs.abs() < moe
    d["age65_growth_pct"] = 100 * (d[f"age65_{y1}"] / d[f"age65_{y0}"].where(d[f"age65_{y0}"] > 0) - 1)
    d["share_1m_plus"] = 100 * d[f"owner_1m_plus_{y1}"] / d[f"owner_valued_{y1}"].where(d[f"owner_valued_{y1}"] > 0)
    share0 = 100 * d[f"owner_1m_plus_{y0}"] / d[f"owner_valued_{y0}"].where(d[f"owner_valued_{y0}"] > 0)
    d["share_1m_plus_change"] = d.share_1m_plus - share0
    d["seasonal_share"] = 100 * d[f"seasonal_{y1}"] / d[f"units_{y1}"].where(d[f"units_{y1}"] > 0)
    d["seasonal_share_change"] = d.seasonal_share - 100 * d[f"seasonal_{y0}"] / d[f"units_{y0}"].where(d[f"units_{y0}"] > 0)
    d["income_growth_pct"] = 100 * (d[f"med_income_{y1}"] / d[f"med_income_{y0}"] - 1)
    d["cpi_ratio"] = ratio
    d["iq_cutoff_start_dollars"] = round(cutoff / ratio)
    return d
