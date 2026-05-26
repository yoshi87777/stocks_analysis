"""Performance / return computations used by cross-ticker analytics.

Pure functions over pandas DataFrames / Series — no DB I/O here. Callers pass
in a price frame (as produced by `scripts.db.timeseries.get_prices_daily`).

Conventions:
- Returns are decimal (0.05 = 5%), not percent.
- adj_close is the canonical price column for return / vol math.
- "YTD" is from the last trading day of the previous calendar year.
- "1Y" is the close from ~252 trading days ago (or earliest available).
- Volatility annualized with sqrt(252).
- Drawdown is negative (e.g. -0.18 for an 18% peak-to-trough fall).
"""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Optional

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252


# --------------------------------------------------------------- helpers


def _prep(df: pd.DataFrame, col: str = "adj_close") -> pd.DataFrame:
    """Return a clean (date, price) frame sorted ascending, no NaN prices."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["date", col])
    out = df[["date", col]].copy()
    out["date"] = pd.to_datetime(out["date"])
    out = out.dropna(subset=[col]).sort_values("date").reset_index(drop=True)
    return out


# --------------------------------------------------------------- core


def daily_returns(df: pd.DataFrame, col: str = "adj_close") -> pd.Series:
    """Simple daily returns from adj_close. Index = date."""
    p = _prep(df, col)
    if p.empty:
        return pd.Series(dtype=float)
    s = p.set_index("date")[col].astype(float)
    return s.pct_change().dropna()


def period_return(df: pd.DataFrame, *, start: pd.Timestamp | str | date | None,
                  col: str = "adj_close") -> float:
    """Total return from the first price on/after `start` to the last price.

    Returns nan if no data on either end.
    """
    p = _prep(df, col)
    if p.empty:
        return float("nan")
    if start is not None:
        start_ts = pd.Timestamp(start)
        sub = p[p["date"] >= start_ts]
        if sub.empty:
            return float("nan")
        first = float(sub.iloc[0][col])
    else:
        first = float(p.iloc[0][col])
    last = float(p.iloc[-1][col])
    if first <= 0:
        return float("nan")
    return last / first - 1.0


def ytd_return(df: pd.DataFrame, *, as_of: pd.Timestamp | None = None,
               col: str = "adj_close") -> float:
    """Return from last close of the previous calendar year to latest available."""
    p = _prep(df, col)
    if p.empty:
        return float("nan")
    last_ts = p["date"].iloc[-1] if as_of is None else pd.Timestamp(as_of)
    year_start = pd.Timestamp(year=last_ts.year, month=1, day=1)
    prev = p[p["date"] < year_start]
    if prev.empty:
        # No data before this year — use earliest available as baseline.
        return period_return(df, start=None, col=col)
    base = float(prev.iloc[-1][col])
    last = float(p.iloc[-1][col])
    if base <= 0:
        return float("nan")
    return last / base - 1.0


def year_return(df: pd.DataFrame, *, window: int = TRADING_DAYS_PER_YEAR,
                col: str = "adj_close") -> float:
    """Trailing N-trading-day return (default ~1Y)."""
    p = _prep(df, col)
    if len(p) < 2:
        return float("nan")
    if len(p) <= window:
        base = float(p.iloc[0][col])
    else:
        base = float(p.iloc[-(window + 1)][col])
    last = float(p.iloc[-1][col])
    if base <= 0:
        return float("nan")
    return last / base - 1.0


def one_day_return(df: pd.DataFrame, col: str = "adj_close") -> float:
    p = _prep(df, col)
    if len(p) < 2:
        return float("nan")
    a = float(p.iloc[-2][col])
    b = float(p.iloc[-1][col])
    if a <= 0:
        return float("nan")
    return b / a - 1.0


def ann_vol_window(df: pd.DataFrame, *, window: int = 90,
                   col: str = "adj_close") -> float:
    """Annualized vol over last `window` trading days. nan if not enough data."""
    r = daily_returns(df, col=col)
    if r.empty:
        return float("nan")
    tail = r.tail(window)
    if len(tail) < 2:
        return float("nan")
    return float(tail.std(ddof=0) * math.sqrt(TRADING_DAYS_PER_YEAR))


def mdd_window(df: pd.DataFrame, *, window: int = 90,
               col: str = "adj_close") -> float:
    """Max drawdown over last `window` trading days. Negative number."""
    p = _prep(df, col)
    if p.empty:
        return float("nan")
    s = p.tail(window)[col].astype(float)
    if len(s) < 2:
        return float("nan")
    cummax = s.cummax()
    dd = s / cummax - 1.0
    return float(dd.min())


def last_close(df: pd.DataFrame, col: str = "adj_close") -> tuple[Optional[float], Optional[str]]:
    p = _prep(df, col)
    if p.empty:
        return None, None
    return float(p.iloc[-1][col]), p["date"].iloc[-1].date().isoformat()


def summarize(df: pd.DataFrame, *, vol_window: int = 90,
              mdd_w: int = 90) -> dict:
    """Bundle the metrics used by portfolio-snapshot / screen / peer-compare."""
    px, dt = last_close(df)
    return {
        "last_close": px,
        "last_date": dt,
        "ret_1d": one_day_return(df),
        "ytd_return": ytd_return(df),
        "year_return": year_return(df),
        "vol_90d": ann_vol_window(df, window=vol_window),
        "mdd_90d": mdd_window(df, window=mdd_w),
    }
