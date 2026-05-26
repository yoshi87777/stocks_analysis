"""DuckDB time-series store.

Tables
------
prices_daily            — daily OHLCV per (ticker, date).
prices_daily_meta       — per-fetch provenance (source, fetched_at).
fundamentals_quarterly  — placeholder for Phase 2; columns may evolve.

Why DuckDB:
- Single file, no server, free
- Columnar, fast on time-series scans
- Native parquet read/write (snapshot/export easy)
- SQL — easier than raw pandas across many tickers
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator

import duckdb
import pandas as pd

from ..utils.paths import REPO_ROOT
from ..utils.timezone import now_iso_jst

DB_PATH = REPO_ROOT / "data" / "timeseries.duckdb"


def _ensure_parent() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def connect(readonly: bool = False, *, retries: int = 12, backoff: float = 1.0) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open DuckDB. On lock conflict (multi-process write), retry with backoff."""
    import time as _t

    _ensure_parent()
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            conn = duckdb.connect(str(DB_PATH), read_only=readonly)
            break
        except duckdb.IOException as e:
            last_err = e
            if "lock" in str(e).lower() or "another process" in str(e).lower():
                _t.sleep(backoff * (1.5 ** attempt))
                continue
            raise
    else:
        raise RuntimeError(f"could not acquire DuckDB lock after {retries} retries: {last_err!r}")
    try:
        yield conn
    finally:
        conn.close()


# ---------------------------------------------------------------- schema

DDL = [
    """
    CREATE TABLE IF NOT EXISTS prices_daily (
        ticker      VARCHAR NOT NULL,
        date        DATE    NOT NULL,
        open        DOUBLE,
        high        DOUBLE,
        low         DOUBLE,
        close       DOUBLE,
        adj_close   DOUBLE,
        volume      DOUBLE,
        dividends   DOUBLE,
        stock_splits DOUBLE,
        source      VARCHAR,
        fetched_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        PRIMARY KEY (ticker, date)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS prices_daily_date_idx ON prices_daily(date);
    """,
    """
    CREATE TABLE IF NOT EXISTS prices_daily_fetch_log (
        ticker      VARCHAR NOT NULL,
        fetched_at  TIMESTAMP WITH TIME ZONE NOT NULL,
        source      VARCHAR,
        rows        INTEGER,
        date_min    DATE,
        date_max    DATE,
        params_json VARCHAR
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS fundamentals_quarterly (
        ticker      VARCHAR NOT NULL,
        period_end  DATE NOT NULL,
        metric      VARCHAR NOT NULL,
        value       DOUBLE,
        unit        VARCHAR,
        source      VARCHAR,
        source_url  VARCHAR,
        fetched_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        PRIMARY KEY (ticker, period_end, metric)
    );
    """,
]


def init_db() -> Path:
    """Create the DB and tables if not already present."""
    with connect() as c:
        for stmt in DDL:
            c.execute(stmt)
    return DB_PATH


# ---------------------------------------------------------------- writers


def upsert_prices_daily(
    ticker: str,
    df: pd.DataFrame,
    *,
    source: str = "yfinance",
    fetched_at: str | None = None,
    params: dict | None = None,
) -> int:
    """Insert or replace daily price rows for `ticker`. Returns rows written."""
    if df is None or df.empty:
        return 0
    fetched = fetched_at or now_iso_jst()

    work = df.copy()
    # Normalize date to date type
    work["date"] = pd.to_datetime(work["date"]).dt.date
    for col in ["open", "high", "low", "close", "adj_close", "volume", "dividends", "stock_splits"]:
        if col not in work.columns:
            work[col] = None
    work["ticker"] = ticker
    work["source"] = source
    work["fetched_at"] = fetched
    work = work[
        [
            "ticker",
            "date",
            "open",
            "high",
            "low",
            "close",
            "adj_close",
            "volume",
            "dividends",
            "stock_splits",
            "source",
            "fetched_at",
        ]
    ]

    init_db()
    with connect() as c:
        c.register("tmp_prices", work)
        # delete existing rows for this ticker in the incoming date range, then insert
        c.execute(
            """
            DELETE FROM prices_daily
            WHERE ticker = ?
              AND date >= (SELECT MIN(date) FROM tmp_prices)
              AND date <= (SELECT MAX(date) FROM tmp_prices)
            """,
            [ticker],
        )
        c.execute("INSERT INTO prices_daily SELECT * FROM tmp_prices;")
        c.execute(
            """
            INSERT INTO prices_daily_fetch_log(ticker, fetched_at, source, rows, date_min, date_max, params_json)
            SELECT ?, CAST(? AS TIMESTAMP WITH TIME ZONE), ?, ?,
                   (SELECT MIN(date) FROM tmp_prices),
                   (SELECT MAX(date) FROM tmp_prices),
                   ?
            """,
            [ticker, fetched, source, int(len(work)), __import__("json").dumps(params or {})],
        )
        c.unregister("tmp_prices")
    return int(len(work))


# ---------------------------------------------------------------- readers


def get_prices_daily(
    ticker: str,
    *,
    start: date | str | None = None,
    end: date | str | None = None,
) -> pd.DataFrame:
    """Return daily prices for one ticker as a DataFrame."""
    sql = "SELECT * FROM prices_daily WHERE ticker = ?"
    params: list = [ticker]
    if start:
        sql += " AND date >= ?"
        params.append(start)
    if end:
        sql += " AND date <= ?"
        params.append(end)
    sql += " ORDER BY date"
    init_db()
    with connect(readonly=True) as c:
        return c.execute(sql, params).fetchdf()


def latest_close(ticker: str) -> tuple[float | None, str | None]:
    init_db()
    with connect(readonly=True) as c:
        row = c.execute(
            "SELECT date, close FROM prices_daily WHERE ticker = ? ORDER BY date DESC LIMIT 1",
            [ticker],
        ).fetchone()
    if not row:
        return None, None
    return float(row[1]) if row[1] is not None else None, row[0].isoformat()


def last_fetch(ticker: str) -> dict | None:
    init_db()
    with connect(readonly=True) as c:
        row = c.execute(
            """
            SELECT fetched_at, source, rows, date_min, date_max
            FROM prices_daily_fetch_log
            WHERE ticker = ?
            ORDER BY fetched_at DESC LIMIT 1
            """,
            [ticker],
        ).fetchone()
    if not row:
        return None
    return {
        "fetched_at": row[0].isoformat() if row[0] is not None else None,
        "source": row[1],
        "rows": row[2],
        "date_min": row[3].isoformat() if row[3] is not None else None,
        "date_max": row[4].isoformat() if row[4] is not None else None,
    }


def list_tickers() -> list[str]:
    init_db()
    with connect(readonly=True) as c:
        return [r[0] for r in c.execute("SELECT DISTINCT ticker FROM prices_daily ORDER BY ticker").fetchall()]


def coverage_summary() -> pd.DataFrame:
    init_db()
    with connect(readonly=True) as c:
        return c.execute(
            """
            SELECT ticker,
                   COUNT(*)         AS rows,
                   MIN(date)        AS date_min,
                   MAX(date)        AS date_max,
                   MAX(fetched_at)  AS last_fetched_at
            FROM prices_daily
            GROUP BY ticker
            ORDER BY ticker
            """
        ).fetchdf()


# ---------------------------------------------------------------- snapshot


def snapshot_to_parquet(ticker: str, out_dir: Path | None = None) -> Path:
    """Export one ticker's daily prices to parquet (for sharing / LFS archive)."""
    from ..utils.paths import ticker_dir

    out_dir = out_dir or (ticker_dir(ticker) / "prices")
    out_dir.mkdir(parents=True, exist_ok=True)
    df = get_prices_daily(ticker)
    out = out_dir / "daily.parquet"
    df.to_parquet(out, index=False)
    return out
