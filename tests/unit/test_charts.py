"""Tests for scripts.analyze.charts.

Most tests verify import / signature integrity (no DB required).
Tests marked `@pytest.mark.live` actually render PNGs and require the
DuckDB store at data/timeseries.duckdb to be populated.
"""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest


def test_module_imports():
    from scripts.analyze import charts  # noqa: F401

    assert hasattr(charts, "price_chart")
    assert hasattr(charts, "returns_chart")
    assert hasattr(charts, "correlation_heatmap")
    assert hasattr(charts, "revenue_history_chart")


def test_price_chart_signature():
    from scripts.analyze.charts import price_chart

    sig = inspect.signature(price_chart)
    params = sig.parameters
    assert "code" in params
    assert "days" in params
    assert "out" in params
    assert "ma" in params
    assert "show" in params
    assert params["days"].default == 365


def test_returns_chart_signature():
    from scripts.analyze.charts import returns_chart

    sig = inspect.signature(returns_chart)
    params = sig.parameters
    assert "codes" in params
    assert "days" in params
    assert "normalize" in params
    assert "out" in params
    assert params["normalize"].default is True


def test_correlation_heatmap_signature():
    from scripts.analyze.charts import correlation_heatmap

    sig = inspect.signature(correlation_heatmap)
    params = sig.parameters
    assert "codes" in params
    assert "days" in params
    assert "out" in params


def test_revenue_history_chart_signature():
    from scripts.analyze.charts import revenue_history_chart

    sig = inspect.signature(revenue_history_chart)
    params = sig.parameters
    assert "code" in params
    assert "statement" in params
    assert "metric" in params
    assert params["statement"].default == "income"
    assert params["metric"].default == "Total Revenue"


def test_returns_chart_empty_codes_raises():
    from scripts.analyze.charts import returns_chart

    with pytest.raises(ValueError):
        returns_chart([])


def test_correlation_heatmap_single_code_raises():
    from scripts.analyze.charts import correlation_heatmap

    with pytest.raises(ValueError):
        correlation_heatmap(["7203"])


def test_price_chart_unknown_code_raises():
    """If the ticker has zero rows, must raise FileNotFoundError (no silent fail)."""
    from scripts.analyze.charts import price_chart

    with pytest.raises((FileNotFoundError, ValueError)):
        # A clearly-unused JP code, will have no rows in prices_daily.
        price_chart("0000", days=30)


# ---------------------------------------------------------------- live tests


@pytest.mark.live
def test_live_price_chart(tmp_path: Path):
    from scripts.analyze.charts import price_chart

    out = tmp_path / "price.png"
    p = price_chart("7203", days=180, out=out)
    assert p.exists()
    assert p.stat().st_size > 1000  # >1KB sanity check


@pytest.mark.live
def test_live_returns_chart(tmp_path: Path):
    from scripts.analyze.charts import returns_chart

    out = tmp_path / "returns.png"
    p = returns_chart(["7203", "7261"], days=180, out=out)
    assert p.exists()
    assert p.stat().st_size > 1000


@pytest.mark.live
def test_live_correlation_heatmap(tmp_path: Path):
    from scripts.analyze.charts import correlation_heatmap

    out = tmp_path / "corr.png"
    p = correlation_heatmap(["7203", "7261", "6758"], days=180, out=out)
    assert p.exists()
    assert p.stat().st_size > 1000


@pytest.mark.live
def test_live_revenue_history_chart(tmp_path: Path):
    from scripts.analyze.charts import revenue_history_chart

    out = tmp_path / "rev.png"
    p = revenue_history_chart("7203", out=out)
    assert p.exists()
    assert p.stat().st_size > 1000
