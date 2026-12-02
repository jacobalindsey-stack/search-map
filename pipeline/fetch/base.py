"""Cached, checksummed downloads.

Every file lands in data/raw/<source key>/<filename>. data/raw/manifest.json records, for each file, the URL
(with any API key removed), SHA-256, size and retrieval time. A file that is already cached is never downloaded
again unless force=True. Files that must be downloaded by hand ("manual" sources) are checksummed and recorded
when they appear in their folder.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import requests

from pipeline.settings import path

USER_AGENT = "search-map-pipeline/0.1 (public-data research)"
TIMEOUT = (30, 300)
RETRIES = 4


class FetchError(RuntimeError):
    pass


@dataclass
class FileSpec:
    url: str
    filename: str
    # Optional check on the first bytes; returns an error message or None.
    validate: Callable[[bytes], str | None] | None = None


@dataclass
class Source:
    key: str
    name: str
    publisher: str
    phase: int
    files: list[FileSpec] = field(default_factory=list)
    manual: bool = False
    manual_pattern: str = "*"          # glob of the expected hand-downloaded file(s)
    manual_instructions: str = ""
    # For sources built by code rather than plain URLs (for example API pulls): returns FileSpecs + a writer.
    builder: Callable[["Source", bool], list["Result"]] | None = None


@dataclass
class Result:
    source: str
    file: str
    status: str            # downloaded | cached | recorded | missing | failed
    detail: str = ""


# ---------- manifest ----------

def manifest_path() -> Path:
    return path("raw") / "manifest.json"


def load_manifest() -> dict:
    p = manifest_path()
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def save_manifest(m: dict) -> None:
    p = manifest_path()
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(m, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def redact(url: str) -> str:
    """Strip API keys from a URL before it is written anywhere."""
    return re.sub(r"([?&]key=)[^&]+", r"\1REDACTED", url)


def rel(p: Path) -> str:
    return p.relative_to(path("raw")).as_posix()


def record(manifest: dict, dest: Path, url: str, extra: dict | None = None) -> None:
    entry = {
        "url": redact(url),
        "sha256": sha256(dest),
        "bytes": dest.stat().st_size,
        "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if extra:
        entry.update(extra)
    manifest[rel(dest)] = entry


def is_cached(manifest: dict, dest: Path) -> bool:
    entry = manifest.get(rel(dest)) if dest.exists() else None
    return bool(entry) and entry.get("bytes") == dest.stat().st_size


# ---------- downloads ----------

def not_html(head: bytes) -> str | None:
    h = head.lstrip()[:200].lower()
    if h.startswith(b"<!doctype html") or h.startswith(b"<html"):
        return "server returned an HTML page instead of a data file"
    return None


def download(url: str, dest: Path, validate: Callable[[bytes], str | None] | None = None,
             session: requests.Session | None = None) -> dict:
    """Stream url to dest via a .part file. Returns response metadata. Raises FetchError."""
    s = session or requests.Session()
    s.headers.setdefault("User-Agent", USER_AGENT)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    last = ""
    for attempt in range(RETRIES):
        try:
            with s.get(url, stream=True, timeout=TIMEOUT, allow_redirects=True) as r:
                if r.status_code != 200:
                    raise FetchError(f"HTTP {r.status_code} for {redact(url)}")
                with open(part, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                meta = {k: r.headers[h] for k, h in (("last_modified", "Last-Modified"), ("etag", "ETag"))
                        if h in r.headers}
            with open(part, "rb") as f:
                head = f.read(4096)
            for check in (not_html, validate):
                msg = check(head) if check else None
                if msg:
                    part.unlink(missing_ok=True)
                    raise FetchError(f"{msg}: {redact(url)}")
            if part.stat().st_size == 0:
                raise FetchError(f"empty response: {redact(url)}")
            part.replace(dest)
            return meta
        except FetchError as e:
            last = str(e)
            if "HTTP 4" in last or "HTML page" in last:
                break  # not transient
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 ** attempt)
    part.unlink(missing_ok=True)
    raise FetchError(redact(last))


def fetch_source(src: Source, force: bool = False) -> list[Result]:
    folder = path("raw") / src.key
    folder.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    out: list[Result] = []

    if src.manual:
        found = sorted(p for p in folder.iterdir()
                       if p.is_file() and fnmatch.fnmatch(p.name, src.manual_pattern) and not p.name.endswith(".part"))
        if not found:
            return [Result(src.key, src.manual_pattern, "missing", src.manual_instructions)]
        for p in found:
            if is_cached(manifest, p) and manifest[rel(p)]["sha256"] == sha256(p):
                out.append(Result(src.key, p.name, "cached"))
            else:
                record(manifest, p, "manual download (see DATA_SOURCES.md)", {"manual": True})
                out.append(Result(src.key, p.name, "recorded"))
        save_manifest(manifest)
        return out

    if src.builder:
        return src.builder(src, force)

    for spec in src.files:
        dest = folder / spec.filename
        if not force and is_cached(manifest, dest):
            out.append(Result(src.key, spec.filename, "cached"))
            continue
        if not force and dest.exists() and rel(dest) not in manifest:
            # A complete file from a parallel or interrupted run (downloads land via .part, so it is whole).
            record(manifest, dest, spec.url, {"adopted": True})
            save_manifest(manifest)
            out.append(Result(src.key, spec.filename, "recorded"))
            continue
        try:
            meta = download(spec.url, dest, spec.validate)
        except FetchError as e:
            out.append(Result(src.key, spec.filename, "failed", str(e)))
            continue
        record(manifest, dest, spec.url, meta)
        save_manifest(manifest)
        out.append(Result(src.key, spec.filename, "downloaded", f"{dest.stat().st_size:,} bytes"))
    return out
