"""Load and save tickers/{code}/meta.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

from .paths import meta_path, ticker_dir
from .schema import TickerMeta


def load_meta(code: str) -> TickerMeta:
    p = meta_path(code)
    if not p.exists():
        raise FileNotFoundError(f"meta.yaml not found for {code}: {p}")
    with p.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return TickerMeta(**raw)


def save_meta(meta: TickerMeta) -> Path:
    p = meta_path(meta.code)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        yaml.safe_dump(meta.model_dump(), f, allow_unicode=True, sort_keys=False)
    return p


def ensure_ticker_dirs(code: str) -> Path:
    """Create the full directory skeleton for a ticker."""
    root = ticker_dir(code)
    subdirs = [
        "raw/filings",
        "raw/transcripts",
        "raw/news",
        "raw/ir",
        "raw/press_releases",
        "prices",
        "fundamentals",
        "estimates",
        "ownership",
        "index/summaries",
        "analysis",
    ]
    for sub in subdirs:
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def gitkeep_for(directory: Path) -> None:
    """Create .gitkeep so empty directories are tracked."""
    keep = directory / ".gitkeep"
    if not keep.exists():
        keep.touch()
