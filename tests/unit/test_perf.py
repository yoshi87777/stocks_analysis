"""Smoke tests for scripts.analyze.perf — pure-function checks against synthetic data."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from scripts.analyze import perf as P
from scripts.analyze.screen import RuleError, evaluate, resolve_preset


def _frame(prices: list[float], start: str = "2025-01-01") -> pd.DataFrame:
    dates = pd.bdate_range(start=start, periods=len(prices))
    return pd.DataFrame({"date": dates, "adj_close": prices})


def test_one_day_return_positive():
    df = _frame([100.0, 101.0])
    assert P.one_day_return(df) == pytest.approx(0.01, rel=1e-6)


def test_one_day_return_empty_or_single():
    assert math.isnan(P.one_day_return(_frame([])))
    assert math.isnan(P.one_day_return(_frame([100.0])))


def test_period_return_full_history():
    df = _frame([100.0, 110.0, 121.0])
    assert P.period_return(df, start=None) == pytest.approx(0.21, rel=1e-6)


def test_year_return_short_history_uses_first_price():
    df = _frame([100.0, 105.0, 110.0])
    # Only 3 points; year_return falls back to first.
    assert P.year_return(df) == pytest.approx(0.10, rel=1e-6)


def test_ann_vol_constant_returns_is_zero():
    # 100 days of exactly +1% per day → daily std = 0 → ann vol = 0.
    prices = [100.0 * (1.01 ** i) for i in range(100)]
    df = _frame(prices)
    assert P.ann_vol_window(df, window=90) == pytest.approx(0.0, abs=1e-10)


def test_ann_vol_known_value():
    # Construct returns alternating +sigma / -sigma → std = sigma exactly (population).
    sigma = 0.02
    prices = [100.0]
    for i in range(120):
        factor = 1 + sigma if i % 2 == 0 else 1 - sigma
        prices.append(prices[-1] * factor)
    df = _frame(prices)
    got = P.ann_vol_window(df, window=90)
    expected = sigma * math.sqrt(252)
    assert got == pytest.approx(expected, rel=0.05)


def test_mdd_window_known_drop():
    # peak=100 -> trough=80 → MDD = -0.20
    prices = [100.0, 110.0, 95.0, 80.0, 90.0]
    df = _frame(prices)
    assert P.mdd_window(df, window=10) == pytest.approx(-0.272727, rel=1e-3)


def test_ytd_return_crosses_year_boundary():
    # 5 bdays in late Dec then into Jan → YTD uses last Dec close as base.
    dates = pd.bdate_range("2024-12-25", periods=10)
    prices = list(np.linspace(100, 120, 10))
    df = pd.DataFrame({"date": dates, "adj_close": prices})
    expected = prices[-1] / prices[len(prices) - 1 - sum(d.year >= 2025 for d in dates)] - 1
    assert P.ytd_return(df) == pytest.approx(expected, rel=1e-6)


def test_summarize_returns_expected_keys():
    df = _frame([100.0, 101.0, 102.0, 103.0])
    s = P.summarize(df)
    for k in ["last_close", "last_date", "ret_1d", "ytd_return",
              "year_return", "vol_90d", "mdd_90d"]:
        assert k in s
    assert s["last_close"] == pytest.approx(103.0)


def test_summarize_empty_frame():
    s = P.summarize(_frame([]))
    assert s["last_close"] is None
    assert s["last_date"] is None
    assert math.isnan(s["ret_1d"])


# -------------------- screen / rule evaluator --------------------


def test_evaluate_simple():
    row = {"vol_90d": 0.40, "ytd_return": -0.15, "mdd_90d": -0.20}
    assert evaluate("vol_90d > 0.30", row) is True
    assert evaluate("ytd_return < 0", row) is True
    assert evaluate("vol_90d > 0.30 and ytd_return < 0", row) is True
    assert evaluate("vol_90d > 0.30 and ytd_return > 0", row) is False


def test_evaluate_nan_is_false():
    row = {"vol_90d": float("nan"), "ytd_return": 0.05}
    # Comparing NaN should not raise; just exclude.
    assert evaluate("vol_90d > 0.30", row) is False


def test_evaluate_unknown_var_raises():
    with pytest.raises(RuleError):
        evaluate("does_not_exist > 0", {"vol_90d": 0.1})


def test_evaluate_rejects_attribute_access():
    with pytest.raises(RuleError):
        evaluate("os.system", {})


def test_resolve_preset_known():
    assert "vol_90d" in resolve_preset("high-vol")


def test_resolve_preset_unknown_raises():
    with pytest.raises(RuleError):
        resolve_preset("does-not-exist")
