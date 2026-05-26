"""Sanity check that every meta.yaml in tickers/ parses against TickerMeta."""
from pathlib import Path

import pytest
import yaml

from scripts.utils.paths import TICKERS_DIR
from scripts.utils.schema import TickerMeta


def _ticker_dirs():
    return [p for p in TICKERS_DIR.iterdir() if p.is_dir() and not p.name.startswith("_")]


@pytest.mark.parametrize("ticker_dir", _ticker_dirs(), ids=lambda p: p.name)
def test_meta_parses(ticker_dir: Path):
    p = ticker_dir / "meta.yaml"
    assert p.exists(), f"missing meta.yaml in {ticker_dir}"
    raw = yaml.safe_load(p.read_text(encoding="utf-8"))
    meta = TickerMeta(**raw)
    assert meta.code == ticker_dir.name
