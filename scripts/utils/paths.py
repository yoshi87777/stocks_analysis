"""Path resolution for ticker folders and shared resources."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

TICKERS_DIR = REPO_ROOT / "tickers"
SHARED_DIR = REPO_ROOT / "shared"
TEMPLATES_DIR = REPO_ROOT / "templates"
CONFIG_DIR = REPO_ROOT / "config"

_JP_CODE = re.compile(r"^\d{4}$")
_US_SYMBOL = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")


def is_jp_code(code: str) -> bool:
    return bool(_JP_CODE.match(code))


def is_us_symbol(code: str) -> bool:
    return bool(_US_SYMBOL.match(code))


def validate_code(code: str) -> str:
    """Validate ticker code. Returns normalized code or raises ValueError."""
    code = code.strip()
    if is_jp_code(code):
        return code
    if is_us_symbol(code.upper()):
        return code.upper()
    raise ValueError(f"Invalid ticker code: {code!r} (expected 4-digit JP or 1-10 char US symbol)")


def ticker_dir(code: str) -> Path:
    return TICKERS_DIR / validate_code(code)


def raw_dir(code: str, subdir: str | None = None) -> Path:
    base = ticker_dir(code) / "raw"
    return base / subdir if subdir else base


def meta_path(code: str) -> Path:
    return ticker_dir(code) / "meta.yaml"


def manifest_path(code: str) -> Path:
    return ticker_dir(code) / "index" / "manifest.json"


def analysis_dir(code: str) -> Path:
    return ticker_dir(code) / "analysis"


def watchlist_path(name: str = "core") -> Path:
    return SHARED_DIR / "watchlists" / f"{name}.yaml"
