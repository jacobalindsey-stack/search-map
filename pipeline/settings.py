"""Settings, paths and environment for the pipeline."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def settings() -> dict:
    with open(ROOT / "config" / "settings.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def path(kind: str) -> Path:
    """Absolute path for a configured data folder: raw, interim, processed or manual."""
    p = ROOT / settings()["paths"][kind]
    p.mkdir(parents=True, exist_ok=True)
    return p


def state_fips() -> list[str]:
    return sorted(settings()["project"]["states"])


def env(name: str) -> str | None:
    """Read a secret from the environment or .env. Never log the value."""
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env", override=False)
    except ImportError:  # pragma: no cover
        pass
    value = os.environ.get(name)
    return value or None
