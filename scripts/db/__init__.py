"""Centralized time-series storage. DuckDB (free, embedded, columnar, SQL).

Source of truth for: daily prices, future fundamentals, future intraday.
DB file: data/timeseries.duckdb (gitignored — rebuild via `sa db init` + `sa refresh`).
"""
