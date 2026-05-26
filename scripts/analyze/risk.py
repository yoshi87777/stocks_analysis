"""Risk metrics — vol, VaR (historical / parametric), drawdown.

Reads time-series from data/timeseries.duckdb (prices_daily).
Adapted from portfolio-tracker/src/portfolio/analysis/risk.py.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ..db.timeseries import get_prices_daily


def load_prices(code: str) -> pd.DataFrame:
    df = get_prices_daily(code)
    if df.empty:
        raise FileNotFoundError(
            f"No prices for {code} in data/timeseries.duckdb. "
            f"Run `sa refresh {code} --prices-only` first."
        )
    return df


def daily_returns(df: pd.DataFrame, col: str = "adj_close") -> pd.Series:
    s = df[col].astype(float).dropna()
    return s.pct_change().dropna()


def annualized_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
    if returns.empty:
        return float("nan")
    return float(returns.std(ddof=0) * math.sqrt(periods_per_year))


def historical_var(returns: pd.Series, alpha: float = 0.05) -> float:
    """Positive number = expected loss at `alpha` quantile."""
    if returns.empty:
        return float("nan")
    return float(-np.quantile(returns, alpha))


def historical_cvar(returns: pd.Series, alpha: float = 0.05) -> float:
    if returns.empty:
        return float("nan")
    threshold = np.quantile(returns, alpha)
    tail = returns[returns <= threshold]
    return float(-tail.mean()) if len(tail) else float("nan")


def parametric_var(returns: pd.Series, alpha: float = 0.05) -> float:
    if returns.empty:
        return float("nan")
    from scipy.stats import norm  # local import — heavy

    mu, sigma = float(returns.mean()), float(returns.std(ddof=0))
    return float(-(mu + sigma * norm.ppf(alpha)))


def max_drawdown(prices: pd.Series) -> dict:
    if prices.empty:
        return {"mdd": float("nan"), "peak": None, "trough": None}
    s = prices.astype(float).dropna()
    cummax = s.cummax()
    dd = s / cummax - 1.0
    trough_i = int(dd.idxmin()) if hasattr(dd, "idxmin") else dd.values.argmin()
    peak_i = int(s[:trough_i + 1].idxmax()) if hasattr(s, "idxmax") else 0
    return {
        "mdd": float(dd.min()),
        "peak_index": peak_i,
        "trough_index": trough_i,
    }


def summary(code: str) -> dict:
    """One-shot risk summary for a ticker."""
    df = load_prices(code)
    r = daily_returns(df)
    return {
        "ticker": code,
        "rows": int(len(df)),
        "last_date": str(df["date"].max())[:10] if len(df) else None,
        "ann_vol": annualized_volatility(r),
        "var_95": historical_var(r, 0.05),
        "var_99": historical_var(r, 0.01),
        "cvar_95": historical_cvar(r, 0.05),
        "max_drawdown": max_drawdown(df["adj_close"]),
    }
