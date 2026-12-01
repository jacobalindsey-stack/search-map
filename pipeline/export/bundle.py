"""Build the two app targets from web/src/app.html.

- web/index.html: local dev page (adds a doctype and head so it renders in standards mode).
- dist/artifact/: self-contained bundle for a claude.ai artifact: the page fragment plus data files.

Both inline the MapLibre stylesheet. The artifact build checks the constraints: scripts only from approved CDNs
at exact versions, no other remote loads, each data file under 5 MB and the bundle under 15 MB.
"""

from __future__ import annotations

import re
import shutil
import sys

from pipeline.settings import ROOT

SRC = ROOT / "web" / "src" / "app.html"
CSS = ROOT / "web" / "vendor" / "maplibre-gl-5.24.1.css"
DATA = ROOT / "web" / "data"
DIST = ROOT / "dist" / "artifact"
ALLOWED_SCRIPT = re.compile(r"^https://(cdnjs\.cloudflare\.com/ajax/libs|cdn\.jsdelivr\.net/npm|unpkg\.com)/[^\s\"']*\d+\.\d+\.\d+")
ALLOWED_STYLE = re.compile(r"^https://fonts\.googleapis\.com/")
ROBOTS = "User-agent: *\nDisallow: /\n"


def page() -> str:
    html = SRC.read_text(encoding="utf-8")
    return html.replace("/*MAPLIBRE_CSS*/", CSS.read_text(encoding="utf-8").strip())


def check(html: str) -> list[str]:
    problems = []
    for src in re.findall(r"<script[^>]+src=\"([^\"]+)\"", html):
        if not ALLOWED_SCRIPT.match(src):
            problems.append(f"script not from an approved CDN at an exact version: {src}")
    for href in re.findall(r"<link[^>]+rel=\"stylesheet\"[^>]+href=\"([^\"]+)\"", html):
        if not ALLOWED_STYLE.match(href):
            problems.append(f"stylesheet not allowed: {href}")
    for u in re.findall(r"url\((?!\s*['\"]?data:)[^)]*\)", html):
        problems.append(f"CSS url() that isn't a data: URI: {u[:60]}")
    if re.search(r"fetch\(\s*['\"`]https?:", html):
        problems.append("fetch() to a remote URL")
    if "localStorage" in html or "window.open" in html or "alert(" in html:
        problems.append("uses localStorage, window.open or alert()")
    if 'name="robots" content="noindex, nofollow"' not in html:
        problems.append("missing noindex, nofollow")
    return problems


def dev() -> None:
    html = page()
    head = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
    (ROOT / "web" / "index.html").write_text(head + html + "\n</html>\n", encoding="utf-8")
    (ROOT / "web" / "robots.txt").write_text(ROBOTS)
    print("web/index.html written; serve with: make serve")


def artifact() -> None:
    html = page()
    problems = check(html)
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "data").mkdir(parents=True)
    (DIST / "index.html").write_text(html, encoding="utf-8")
    total = (DIST / "index.html").stat().st_size
    for p in sorted(DATA.glob("*.json")):
        shutil.copy2(p, DIST / "data" / p.name)
        size = p.stat().st_size
        total += size
        if size > 5_000_000:
            problems.append(f"data/{p.name} is {size / 1e6:.1f} MB (limit 5)")
    if total > 15_000_000:
        problems.append(f"bundle is {total / 1e6:.1f} MB (limit 15)")
    for p in problems:
        print("PROBLEM:", p, file=sys.stderr)
    print(f"dist/artifact: {total / 1e6:.2f} MB, {len(list(DIST.rglob('*.*')))} files")
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    {"dev": dev, "artifact": artifact}[sys.argv[1]]()
