"""Percentile normalization."""

from __future__ import annotations

import pandas as pd


def percentile(values: pd.Series, groups: pd.Series | None = None, invert: bool = False) -> pd.Series:
    """0-100 percentile (Hazen: (rank - 0.5) / n), computed within each group. Ties share the average rank.

    Missing values stay missing and don't count toward n. With invert=True, lower values score higher.
    A group with a single non-missing value gets 50.
    """
    v = -values if invert else values

    def one(s: pd.Series) -> pd.Series:
        n = s.notna().sum()
        return 100 * (s.rank(method="average") - 0.5) / n if n else s * float("nan")

    if groups is None:
        return one(v)
    return v.groupby(groups, group_keys=False).apply(one).reindex(values.index)


def weighted_mean(pctiles: pd.DataFrame, weights: dict[str, float]) -> tuple[pd.Series, pd.Series]:
    """Weighted mean over the measures each row actually has. Returns (score, share of total weight present)."""
    w = pd.Series(weights, dtype=float)
    p = pctiles[w.index]
    present = p.notna()
    wsum = present.mul(w, axis=1).sum(axis=1)
    score = p.fillna(0).mul(w, axis=1).sum(axis=1) / wsum.where(wsum > 0)
    return score, wsum / w.sum()
