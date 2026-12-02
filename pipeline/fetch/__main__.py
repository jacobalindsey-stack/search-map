"""Fetch sources: python -m pipeline.fetch [--phase N] [--only KEY ...] [--force]

Exit codes: 0 all present; 2 only hand downloads missing; 1 any automatic download failed.
"""

from __future__ import annotations

import argparse
import sys

from pipeline.fetch import SOURCES
from pipeline.fetch.base import fetch_source, load_manifest
from pipeline.settings import ROOT


def write_file_list() -> None:
    """Commit-friendly copy of the manifest: docs/raw_files.csv (no secrets; URLs are already redacted)."""
    m = load_manifest()
    lines = ["path,bytes,sha256,retrieved_utc,url"]
    for k in sorted(m):
        e = m[k]
        lines.append(f"{k},{e['bytes']},{e['sha256']},{e['retrieved_utc']},{e['url']}")
    (ROOT / "docs" / "raw_files.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", type=int, default=1, help="fetch sources needed up to and including this phase")
    ap.add_argument("--only", nargs="*", help="source keys")
    ap.add_argument("--force", action="store_true", help="re-download even if cached")
    a = ap.parse_args(argv)

    chosen = [s for s in SOURCES if (a.only and s.key in a.only) or (not a.only and s.phase <= a.phase)]
    if a.only and len(chosen) != len(set(a.only)):
        known = ", ".join(s.key for s in SOURCES)
        print(f"Unknown source key. Known: {known}", file=sys.stderr)
        return 1

    failed = missing = 0
    for src in chosen:
        print(f"\n{src.name} [{src.key}]")
        for r in fetch_source(src, a.force):
            print(f"  {r.status:<10} {r.file}" + (f"  ({r.detail})" if r.detail and r.status != "missing" else ""))
            if r.status == "unavailable":
                print(f"             {r.detail}")
            if r.status == "missing":
                print(f"             {r.detail}")
            failed += r.status == "failed"
            missing += r.status == "missing"

    write_file_list()
    print(f"\nSummary: {failed} failed, {missing} waiting on a hand download (unavailable pieces are listed above).")
    return 1 if failed else (2 if missing else 0)


if __name__ == "__main__":
    sys.exit(main())
