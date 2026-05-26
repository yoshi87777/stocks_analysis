"""Fundamentals fetcher via yfinance.

Pulls income / balance / cashflow (annual + quarterly) and writes long-format rows
into DuckDB table `fundamentals_quarterly` (and `_annual` companion).

Schema (per row):
  ticker, period_end (DATE), period_type ('Q' or 'A'),
  statement ('income'|'balance'|'cashflow'), metric (str), value (float),
  unit (default currency, no scaling implied), source, source_url, fetched_at

Notes:
- yfinance reports in *reporting currency* (JPY for JP issuers). Stored as-is.
- Numbers come back as raw yen (not millions). DuckDB stores DOUBLE.
- We DO NOT compute derived metrics here (margins, ratios). Analyst's job.
- Some tickers (esp. ETFs) return empty frames → fetcher returns 0 rows quietly.
"""

from __future__ import annotations

import pandas as pd

from ..db.timeseries import connect, init_db
from ..utils.io import build_source_meta
from ..utils.schema import SourceMeta
from ..utils.timezone import now_iso_jst


# ---------------------------------------------------------------- DDL extension

# Adds an annual table alongside the quarterly one. Idempotent.
_DDL = [
    """
    CREATE TABLE IF NOT EXISTS fundamentals_long (
        ticker      VARCHAR NOT NULL,
        period_end  DATE NOT NULL,
        period_type VARCHAR NOT NULL,  -- 'Q' or 'A'
        statement   VARCHAR NOT NULL,  -- 'income' / 'balance' / 'cashflow'
        metric      VARCHAR NOT NULL,
        value       DOUBLE,
        unit        VARCHAR,            -- reporting currency (JPY default)
        source      VARCHAR,
        source_url  VARCHAR,
        fetched_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        PRIMARY KEY (ticker, period_end, period_type, statement, metric)
    );
    """,
    "CREATE INDEX IF NOT EXISTS fundamentals_long_period_idx ON fundamentals_long(period_end);",
    "CREATE INDEX IF NOT EXISTS fundamentals_long_metric_idx ON fundamentals_long(metric);",
]


def _ensure_table() -> None:
    init_db()
    with connect() as c:
        for stmt in _DDL:
            c.execute(stmt)


# ---------------------------------------------------------------- yfinance access


def _to_yf_symbol(ticker: str) -> str:
    if ticker.isdigit() and len(ticker) == 4:
        return f"{ticker}.T"
    return ticker


def _statements(yf_ticker) -> dict[tuple[str, str], pd.DataFrame]:
    """Return mapping (statement, period_type) → wide DataFrame (metric × period_end)."""
    out: dict[tuple[str, str], pd.DataFrame] = {}
    for stmt_name, attr_a, attr_q in [
        ("income", "income_stmt", "quarterly_income_stmt"),
        ("balance", "balance_sheet", "quarterly_balance_sheet"),
        ("cashflow", "cashflow", "quarterly_cashflow"),
    ]:
        for ptype, attr in [("A", attr_a), ("Q", attr_q)]:
            try:
                df = getattr(yf_ticker, attr)
            except Exception:  # noqa: BLE001
                df = pd.DataFrame()
            if df is None or df.empty:
                continue
            out[(stmt_name, ptype)] = df
    return out


def _wide_to_long(df_wide: pd.DataFrame, *, ticker: str, statement: str, ptype: str,
                  unit: str, source: str, source_url: str, fetched_at: str) -> pd.DataFrame:
    """yfinance returns wide (metrics as rows, period_end as columns). Convert to long.

    Robust to: non-string metric labels, NaN values, datetime-typed columns.
    """
    if df_wide is None or df_wide.empty:
        return pd.DataFrame()
    records: list[dict] = []
    for col in df_wide.columns:
        try:
            period_end = pd.to_datetime(col).date()
        except Exception:  # noqa: BLE001
            continue
        series = df_wide[col]
        for metric, value in series.items():
            if value is None:
                continue
            if isinstance(value, float) and (value != value):  # NaN
                continue
            metric_str = str(metric).strip()
            if not metric_str:
                continue
            try:
                v = float(value)
            except (TypeError, ValueError):
                continue
            records.append({
                "ticker": ticker,
                "period_end": period_end,
                "period_type": ptype,
                "statement": statement,
                "metric": metric_str,
                "value": v,
                "unit": unit,
                "source": source,
                "source_url": source_url,
                "fetched_at": fetched_at,
            })
    if not records:
        return pd.DataFrame()
    return pd.DataFrame.from_records(records)


# ---------------------------------------------------------------- public API


def fetch_fundamentals(ticker: str, *, save: bool = True) -> tuple[pd.DataFrame, SourceMeta]:
    """Fetch annual + quarterly financials for `ticker` from yfinance, upsert into DB.

    Returns (long_df, source_meta). long_df is the union of all statements/periods.
    """
    import yfinance as yf  # local import

    _ensure_table()
    yt = yf.Ticker(_to_yf_symbol(ticker))

    # Try to detect reporting currency
    unit = "JPY"
    try:
        info = yt.info or {}
        unit = (info.get("financialCurrency") or info.get("currency") or unit).upper()
    except Exception:  # noqa: BLE001
        pass

    fetched_at = now_iso_jst()
    src_url = f"https://finance.yahoo.com/quote/{_to_yf_symbol(ticker)}/financials"
    statements = _statements(yt)

    rows: list[pd.DataFrame] = []
    for (stmt, ptype), wide in statements.items():
        long = _wide_to_long(
            wide,
            ticker=ticker,
            statement=stmt,
            ptype=ptype,
            unit=unit,
            source="yfinance",
            source_url=src_url,
            fetched_at=fetched_at,
        )
        if not long.empty:
            rows.append(long)

    if not rows:
        meta = build_source_meta(
            fetcher="scripts.fetchers.fundamentals",
            source_url=src_url,
            params={"ticker": ticker, "unit": unit, "rows": 0, "note": "empty (likely ETF or unsupported)"},
        )
        return pd.DataFrame(), meta

    long_all = pd.concat(rows, ignore_index=True)

    if save:
        _upsert(long_all)

    meta = build_source_meta(
        fetcher="scripts.fetchers.fundamentals",
        source_url=src_url,
        params={
            "ticker": ticker,
            "unit": unit,
            "rows": int(len(long_all)),
            "statements": sorted({(s, p) for (s, p) in statements}),
        },
        notes="stored in data/timeseries.duckdb (fundamentals_long)",
    )
    return long_all, meta


def _upsert(long_df: pd.DataFrame) -> int:
    if long_df.empty:
        return 0
    _ensure_table()
    work = long_df.copy()
    # Ensure types
    work["period_end"] = pd.to_datetime(work["period_end"]).dt.date
    with connect() as c:
        c.register("tmp_fund", work)
        # Delete the (ticker, period_end, period_type, statement, metric) overlap first.
        c.execute(
            """
            DELETE FROM fundamentals_long f
            USING tmp_fund t
            WHERE f.ticker = t.ticker
              AND f.period_end = t.period_end
              AND f.period_type = t.period_type
              AND f.statement = t.statement
              AND f.metric = t.metric
            """
        )
        c.execute("INSERT INTO fundamentals_long SELECT * FROM tmp_fund;")
        c.unregister("tmp_fund")
    return int(len(work))


# ---------------------------------------------------------------- readers


def get_fundamentals(
    ticker: str,
    *,
    statement: str | None = None,
    period_type: str | None = None,
    metric: str | None = None,
) -> pd.DataFrame:
    _ensure_table()
    sql = "SELECT * FROM fundamentals_long WHERE ticker = ?"
    params: list = [ticker]
    if statement:
        sql += " AND statement = ?"
        params.append(statement)
    if period_type:
        sql += " AND period_type = ?"
        params.append(period_type)
    if metric:
        sql += " AND metric = ?"
        params.append(metric)
    sql += " ORDER BY period_end"
    with connect(readonly=True) as c:
        return c.execute(sql, params).fetchdf()


def coverage_summary() -> pd.DataFrame:
    _ensure_table()
    with connect(readonly=True) as c:
        return c.execute(
            """
            SELECT ticker,
                   statement,
                   period_type,
                   COUNT(*)         AS rows,
                   MIN(period_end)  AS period_min,
                   MAX(period_end)  AS period_max,
                   MAX(fetched_at)  AS last_fetched_at
            FROM fundamentals_long
            GROUP BY ticker, statement, period_type
            ORDER BY ticker, statement, period_type
            """
        ).fetchdf()
