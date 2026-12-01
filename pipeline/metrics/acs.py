"""Read ACS table-based summary files for GA, NC and SC.

Estimates are `<TABLE>_E<nnn>`, margins of error (90%) `<TABLE>_M<nnn>`. Census annotation codes are negative
sentinels: a margin of -555555555 means the estimate is controlled (margin 0); any other negative value means
the estimate or margin isn't available, and becomes NaN.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from pipeline.settings import path, state_fips

LEVELS = {"county": "0500000US", "tract": "1400000US"}
Z90 = 1.645


@lru_cache(maxsize=64)
def table(year: int, name: str, level: str) -> pd.DataFrame:
    """Estimates and margins for one table, indexed by GEOID (5-digit county or 11-digit tract)."""
    p = path("raw") / "acs" / f"acsdt5y{year}-{name.lower()}.dat"
    prefix = LEVELS[level]
    states = tuple(state_fips())
    chunks = []
    for chunk in pd.read_csv(p, sep="|", dtype=str, chunksize=200_000):
        g = chunk["GEO_ID"]
        keep = g.str.startswith(prefix) & g.str[9:11].isin(states)
        if keep.any():
            chunks.append(chunk[keep])
    df = pd.concat(chunks)
    df.index = df.pop("GEO_ID").str[9:]
    df.index.name = "geoid"
    df = df.apply(pd.to_numeric, errors="coerce")
    est = [c for c in df.columns if "_E" in c]
    moe = [c for c in df.columns if "_M" in c]
    df[est] = df[est].where(df[est] >= 0)
    df[moe] = df[moe].mask(df[moe] == -555555555, 0).where(lambda x: x >= 0)
    return df


def col(df: pd.DataFrame, name: str, i: int, kind: str = "E") -> pd.Series:
    return df[f"{name}_{kind}{i:03d}"]


def sum_with_moe(df: pd.DataFrame, name: str, idx: list[int]) -> tuple[pd.Series, pd.Series]:
    """Sum of several estimates, with the Census approximation for the margin: sqrt(sum of squares)."""
    e = sum(col(df, name, i, "E") for i in idx)
    m = np.sqrt(sum(col(df, name, i, "M") ** 2 for i in idx))
    return e, m


def cv(est: pd.Series, moe: pd.Series) -> pd.Series:
    """Coefficient of variation. Zero estimates get NaN (undefined)."""
    return (moe / Z90) / est.where(est > 0)


# B19001 bracket lower bounds (dollars), items 2..17.
B19001_LOWER = {2: 0, 3: 10000, 4: 15000, 5: 20000, 6: 25000, 7: 30000, 8: 35000, 9: 40000, 10: 45000,
                11: 50000, 12: 60000, 13: 75000, 14: 100000, 15: 125000, 16: 150000, 17: 200000}

# B25075 bracket lower bounds (dollars), items 2..27; item 27 is $2,000,000+, 26 is $1,500,000-1,999,999,
# 25 is $1,000,000-1,499,999.
B25075_1M_PLUS = [25, 26, 27]

# B01001: 65 and over. Male items 20-25, female items 44-49.
B01001_65_PLUS = [20, 21, 22, 23, 24, 25, 44, 45, 46, 47, 48, 49]


def brackets_at_or_above(cutoff: int) -> list[int]:
    if cutoff not in B19001_LOWER.values():
        raise ValueError(f"income cutoff {cutoff} isn't a B19001 bracket edge; choose one of "
                         f"{sorted(set(B19001_LOWER.values()))}")
    return [i for i, lo in B19001_LOWER.items() if lo >= cutoff]
