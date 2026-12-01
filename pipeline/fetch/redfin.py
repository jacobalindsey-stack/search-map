"""Redfin Data Center market tracker, county level. Downloaded by hand: Redfin's file server refuses scripts."""

from pipeline.fetch.base import Source

SOURCE = Source(
    key="redfin",
    name="Redfin Data Center, market tracker, county",
    publisher="Redfin",
    phase=1,
    manual=True,
    manual_pattern="county_market_tracker*",
    manual_instructions=(
        "Download by hand: open https://www.redfin.com/news/data-center/ in a browser, find the "
        "downloadable data section, and download the County market tracker file "
        "(county_market_tracker.tsv000.gz). Upload it to this session; it goes in data/raw/redfin/."
    ),
)
