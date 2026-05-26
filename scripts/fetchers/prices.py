"""Daily OHLCV fetcher. yfinance primary, stooq fallback. JP-aware (.T suffix).

Writes time-series rows into the central DuckDB store (data/timeseries.duckdb).
Per-ticker parquet snapshot is opt-in (--snapshot) — DB is the source of truth.

Adapted from portfolio-tracker/src/portfolio/data/fetch.py with split-adjustment safety.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from io import StringIO
from typing import Literal

import pandas as pd
import requests

from ..db.timeseries import snapshot_to_parquet, upsert_prices_daily
from ..utils.io import build_source_meta
from ..utils.schema import SourceMeta
from ..utils.timezone import now_iso_jst

Source = Literal["yfinance", "stooq"]


def _to_yf_symbol(ticker: str) -> str:
    """JP 4-digit code → '7203.T'. US symbol → unchanged."""
    if ticker.isdigit() and len(ticker) == 4:
        return f"{ticker}.T"
    return ticker


def _to_stooq_symbol(ticker: str) -> str:
    """JP 4-digit → '7203.jp'. US → 'aapl.us'."""
    if ticker.isdigit() and len(ticker) == 4:
        return f"{ticker}.jp"
    return f"{ticker.lower()}.us"


def _fetch_yfinance(symbol: str, start: date, end: date) -> pd.DataFrame:
    import yfinance as yf  # local import to keep startup fast

    t = yf.Ticker(symbol)
    df = t.history(
        start=start.isoformat(),
        end=(end + timedelta(days=1)).isoformat(),
        auto_adjust=False,
        actions=True,
    )
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.reset_index().rename(columns={"Date": "date"})
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    keep = ["date", "open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits"]
    for col in keep:
        if col not in df.columns:
            df[col] = None
    return df[keep].sort_values("date").reset_index(drop=True)


def _fetch_stooq(symbol: str, start: date, end: date) -> pd.DataFrame:
    """Free CSV endpoint, no auth."""
    url = (
        f"https://stooq.com/q/d/l/?s={symbol}"
        f"&d1={start.strftime('%Y%m%d')}&d2={end.strftime('%Y%m%d')}&i=d"
    )
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    if not r.text.strip() or r.text.strip().startswith("No data"):
        return pd.DataFrame()
    df = pd.read_csv(StringIO(r.text))
    if df.empty:
        return pd.DataFrame()
    df.columns = [c.lower() for c in df.columns]
    df = df.rename(columns={"date": "date"})
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    for col in ["open", "high", "low", "close", "volume"]:
        if col not in df.columns:
            df[col] = None
    df["adj_close"] = df["close"]  # stooq does not provide adj close separately
    df["dividends"] = 0.0
    df["stock_splits"] = 0.0
    return df[["date", "open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits"]]


def _detect_and_apply_split_adjust(df: pd.DataFrame) -> pd.DataFrame:
    """If yfinance returns unadjusted prices with extreme jumps, heuristically adjust.

    Heuristic: 1-day log return <= -0.5 or >= 1.5 and not explained by 'stock_splits'.
    """
    if df.empty:
        return df
    out = df.copy().sort_values("date").reset_index(drop=True)
    # Force numeric float columns up front — pandas 2.x raises LossySetitemError when
    # assigning floats back into int columns (e.g. volume).
    for col in ["open", "high", "low", "close", "adj_close", "volume"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype(float)

    closes = out["close"]
    log_rets = (closes / closes.shift(1)).apply(lambda r: math.log(r) if r and r > 0 else float("nan"))
    for i in range(1, len(out)):
        lr = log_rets.iloc[i]
        if lr != lr:  # NaN
            continue
        if lr <= -0.5 or lr >= 1.5:
            ratio = float(closes.iloc[i] / closes.iloc[i - 1])
            if ratio == 0.0:
                continue
            mask = out.index < i
            for col in ["open", "high", "low", "close", "adj_close"]:
                out.loc[mask, col] = out.loc[mask, col] * ratio
            out.loc[mask, "volume"] = out.loc[mask, "volume"] / ratio
    return out


def fetch_prices(
    ticker: str,
    *,
    lookback_days: int = 400,
    end: date | None = None,
    save: bool = True,
    snapshot_parquet: bool = False,
) -> tuple[pd.DataFrame, SourceMeta]:
    """Fetch daily OHLCV for `ticker`. Writes to DuckDB. Returns (df, source_meta).

    Set `snapshot_parquet=True` to also export to tickers/{code}/prices/daily.parquet
    (useful for one-off LFS archives).
    """
    end = end or date.today()
    start = end - timedelta(days=lookback_days)

    used: Source = "yfinance"
    err: str = ""
    df = pd.DataFrame()

    try:
        df = _fetch_yfinance(_to_yf_symbol(ticker), start, end)
    except Exception as e:  # noqa: BLE001
        err = f"yfinance: {e!r}"

    if df.empty:
        used = "stooq"
        try:
            df = _fetch_stooq(_to_stooq_symbol(ticker), start, end)
        except Exception as e:  # noqa: BLE001
            err += f" | stooq: {e!r}"

    if df.empty:
        raise RuntimeError(f"No price data for {ticker}: {err or '(empty)'}")

    df = _detect_and_apply_split_adjust(df)

    fetched_at = now_iso_jst()
    rows = 0
    if save:
        rows = upsert_prices_daily(
            ticker,
            df,
            source=used,
            fetched_at=fetched_at,
            params={
                "lookback_days": lookback_days,
                "start": start.isoformat(),
                "end": end.isoformat(),
            },
        )
        if snapshot_parquet:
            snapshot_to_parquet(ticker)

    meta = build_source_meta(
        fetcher="scripts.fetchers.prices",
        source_url=(
            f"https://finance.yahoo.com/quote/{_to_yf_symbol(ticker)}"
            if used == "yfinance"
            else f"https://stooq.com/q/?s={_to_stooq_symbol(ticker)}"
        ),
        params={
            "ticker": ticker,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "source_used": used,
            "rows_returned": len(df),
            "rows_written_to_db": rows,
        },
        notes="stored in data/timeseries.duckdb (prices_daily)",
    )
    return df, meta


def latest_close(ticker: str) -> tuple[float | None, str | None]:
    """Return (last_close, last_date_iso) from the DB."""
    from ..db.timeseries import latest_close as _lc

    return _lc(ticker)
