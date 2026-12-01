"""Checks on downloaded files. Skipped when the data isn't present (for example in a fresh clone)."""

import pandas as pd
import pytest

from pipeline.settings import ROOT, settings

RAW = ROOT / "data" / "raw"
EXPECTED = {k: v["counties"] for k, v in settings()["project"]["states"].items()}


def need(p):
    if not p.exists():
        pytest.skip(f"{p.relative_to(ROOT)} not downloaded")
    return p


@pytest.mark.parametrize("year", [2020, 2024])
def test_acs_county_and_tract_coverage(year):
    p = need(RAW / "acs" / f"acsdt5y{year}-b11001.dat")
    ids = pd.read_csv(p, sep="|", dtype=str, usecols=["GEO_ID"]).GEO_ID
    counties = ids[ids.str.match(r"0500000US(13|37|45)")].str[9:11].value_counts().to_dict()
    assert counties == EXPECTED
    tracts = ids[ids.str.match(r"1400000US(13|37|45)")]
    assert tracts.is_unique and len(tracts) == 6791


def test_popest_counties():
    p = need(RAW / "popest" / "co-est2025-alldata.csv")
    d = pd.read_csv(p, encoding="latin1", dtype={"STATE": str, "COUNTY": str})
    got = d[(d.SUMLEV == 50) & d.STATE.isin(EXPECTED)].groupby("STATE").size().to_dict()
    assert got == EXPECTED
