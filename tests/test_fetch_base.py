import json

import pytest

from pipeline.fetch import base
from pipeline.fetch.base import FileSpec, Source


@pytest.fixture
def raw(tmp_path, monkeypatch):
    def fake_path(kind):
        p = tmp_path / kind
        p.mkdir(parents=True, exist_ok=True)
        return p
    monkeypatch.setattr(base, "path", fake_path)
    monkeypatch.setattr(base.time, "sleep", lambda s: None)
    return tmp_path / "raw"


class FakeResponse:
    def __init__(self, body: bytes, status=200):
        self.body, self.status_code, self.headers = body, status, {"ETag": "abc"}
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def iter_content(self, n): yield self.body


class FakeSession:
    def __init__(self, body=b"a,b\n1,2\n", status=200):
        self.body, self.status, self.calls, self.headers = body, status, 0, {}
    def get(self, url, **kw):
        self.calls += 1
        return FakeResponse(self.body, self.status)


def test_redact_removes_api_key():
    assert base.redact("https://x/y?get=A&key=SECRET&for=b") == "https://x/y?get=A&key=REDACTED&for=b"
    assert base.redact("https://x/y?key=SECRET") == "https://x/y?key=REDACTED"


def test_not_html_rejects_error_pages():
    assert base.not_html(b"  <!DOCTYPE html><html>") is not None
    assert base.not_html(b"GEO_ID|B1") is None


def test_download_then_cache(raw, monkeypatch):
    s = FakeSession()
    monkeypatch.setattr(base.requests, "Session", lambda: s)
    src = Source(key="demo", name="Demo", publisher="Test", phase=1,
                 files=[FileSpec("https://example.test/f.csv?key=SECRET", "f.csv")])
    r1 = base.fetch_source(src)
    assert [r.status for r in r1] == ["downloaded"]
    m = json.loads((raw / "manifest.json").read_text())
    entry = m["demo/f.csv"]
    assert entry["sha256"] == base.sha256(raw / "demo" / "f.csv")
    assert "SECRET" not in entry["url"]
    r2 = base.fetch_source(src)
    assert [r.status for r in r2] == ["cached"] and s.calls == 1
    base.fetch_source(src, force=True)
    assert s.calls == 2


def test_html_error_page_is_not_saved(raw, monkeypatch):
    monkeypatch.setattr(base.requests, "Session", lambda: FakeSession(b"<html>error</html>"))
    src = Source(key="demo", name="Demo", publisher="Test", phase=1, files=[FileSpec("https://e.test/f", "f")])
    r = base.fetch_source(src)
    assert r[0].status == "failed" and not (raw / "demo" / "f").exists()


def test_http_error_is_reported(raw, monkeypatch):
    monkeypatch.setattr(base.requests, "Session", lambda: FakeSession(status=404))
    src = Source(key="demo", name="Demo", publisher="Test", phase=1, files=[FileSpec("https://e.test/f", "f")])
    assert base.fetch_source(src)[0].status == "failed"


def test_manual_source_missing_then_recorded(raw):
    src = Source(key="hand", name="Hand", publisher="Test", phase=1, manual=True,
                 manual_pattern="tracker*", manual_instructions="download it")
    r = base.fetch_source(src)
    assert r[0].status == "missing" and r[0].detail == "download it"
    (raw / "hand" / "tracker.tsv").write_text("x\n")
    assert base.fetch_source(src)[0].status == "recorded"
    assert base.fetch_source(src)[0].status == "cached"
