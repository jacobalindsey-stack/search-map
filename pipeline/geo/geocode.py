"""Locate the hand-maintained communities with OpenStreetMap's Nominatim geocoder, and verify each result.

A result is accepted only if its point falls inside the expected county (precedents) or state (luxury
communities), checked against Census county boundaries. Accepted rows get lat, lon, an OpenStreetMap source_url
and a verification note; rejected or missing ones stay "unverified" with the reason. Responses are cached in
data/raw/geocode/ so reruns don't query again. Nominatim's policy: one request per second, identifying agent.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import date

import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import Point

from pipeline.fetch.base import USER_AGENT
from pipeline.settings import path

URL = "https://nominatim.openstreetmap.org/search"
STATES = {"GA": "Georgia", "NC": "North Carolina", "SC": "South Carolina"}

# The Cliffs is several separate club communities; the seed row is replaced by one row per community.
CLIFFS = [
    ("The Cliffs at Glassy", "SC"), ("The Cliffs Valley", "SC"), ("The Cliffs at Mountain Park", "SC"),
    ("The Cliffs at Keowee Vineyards", "SC"), ("The Cliffs at Keowee Falls", "SC"),
    ("The Cliffs at Keowee Springs", "SC"), ("The Cliffs at Walnut Cove", "NC"),
]


def query(q: str) -> list[dict]:
    cache = path("raw") / "geocode"
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / (hashlib.sha1(q.encode()).hexdigest()[:16] + ".json")
    if f.exists():
        return json.loads(f.read_text())["results"]
    r = requests.get(URL, params={"q": q, "format": "jsonv2", "limit": 5, "countrycodes": "us", "addressdetails": 1},
                     headers={"User-Agent": USER_AGENT}, timeout=60)
    r.raise_for_status()
    time.sleep(1.1)
    f.write_text(json.dumps({"query": q, "results": r.json()}))
    return r.json()


def counties() -> gpd.GeoDataFrame:
    c = gpd.read_file(path("raw") / "boundaries" / "cb_2024_us_county_500k.zip")
    return c[c.STUSPS.isin(STATES)][["GEOID", "NAMELSAD", "STUSPS", "geometry"]].to_crs(4326)


def locate(name: str, state: str, city: str | None, county: str | None, cty: gpd.GeoDataFrame) -> dict:
    queries = [f"{name}, {city}, {STATES[state]}"] if city else []
    queries.append(f"{name}, {STATES[state]}")
    for q in queries:
        for hit in query(q):
            pt = Point(float(hit["lon"]), float(hit["lat"]))
            inside = cty[cty.contains(pt)]
            if inside.empty:
                continue
            got_state, got_county = inside.iloc[0].STUSPS, inside.iloc[0].NAMELSAD
            if got_state != state or (county and got_county != county):
                continue
            return {
                "lat": round(pt.y, 5), "lon": round(pt.x, 5),
                "source_url": f"https://www.openstreetmap.org/{hit['osm_type']}/{hit['osm_id']}",
                "verification": (f"located {date.today().isoformat()} via OpenStreetMap ({hit.get('type')}: "
                                 f"{hit.get('name') or hit.get('display_name', '')[:40]}); inside {got_county}, {got_state}"),
                "county_found": got_county,
            }
    return {"verification": f"unverified: no OpenStreetMap match inside {county + ', ' if county else ''}{state}"}


def run() -> None:
    cty = counties()
    man = path("manual")

    p = pd.read_csv(man / "precedents.csv", dtype=str)
    rows = []
    for r in p.to_dict("records"):
        if r["name"].startswith("The Cliffs (one row"):
            continue
        rows.append(r)
    have = {r["name"] for r in rows}
    for name, st in CLIFFS:
        if name not in have:
            rows.append({"name": name, "city": "", "county": "", "state": st, "type": "luxury club community"})
    out = []
    for r in rows:
        r = {k: ("" if pd.isna(v) else v) for k, v in r.items()}
        if r.get("lat") and str(r.get("verification", "")).startswith("located"):
            out.append(r)
            continue
        res = locate(r["name"], r["state"], r.get("city") or None, r.get("county") or None, cty)
        county_found = res.pop("county_found", None)
        if county_found and not r.get("county"):
            r["county"] = county_found
        r.update(res)
        out.append(r)
    cols = ["name", "city", "county", "state", "type", "launch_year", "lat", "lon", "source_url", "verification"]
    pd.DataFrame(out).reindex(columns=cols).to_csv(man / "precedents.csv", index=False)

    lux = pd.read_csv(man / "luxury_communities.csv", dtype=str)
    rows = [r for r in lux.to_dict("records") if not r["name"].startswith("The Cliffs (one row")]
    have = {r["name"] for r in rows}
    rows += [{"name": n, "state": s, "type": "club"} for n, s in CLIFFS if n not in have]
    out = []
    for r in rows:
        r = {k: ("" if pd.isna(v) else v) for k, v in r.items()}
        if r.get("lat") and str(r.get("verification", "")).startswith("located"):
            out.append(r)
            continue
        res = locate(r["name"], r["state"], None, None, cty)
        res.pop("county_found", None)
        r.update(res)
        out.append(r)
    cols = ["name", "state", "type", "lat", "lon", "source_url", "verification"]
    pd.DataFrame(out).reindex(columns=cols).to_csv(man / "luxury_communities.csv", index=False)


if __name__ == "__main__":
    run()
    for f in ("precedents.csv", "luxury_communities.csv"):
        d = pd.read_csv(path("manual") / f, dtype=str)
        ok = d.verification.str.startswith("located").sum()
        print(f"{f}: {ok} of {len(d)} located")
