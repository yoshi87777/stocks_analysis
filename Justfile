# Stocks Analysis — common commands
# Run `just` to list. Run `just <task>` to execute.

set shell := ["bash", "-uc"]

default:
    @just --list

# --- Setup ---
install:
    python3 -m venv .venv
    .venv/bin/pip install -U pip
    .venv/bin/pip install -e ".[dev,analysis]"

# --- Daily ops ---
# Refresh all data for one ticker (prices + news + filings)
refresh ticker:
    .venv/bin/python -m scripts.cli refresh {{ticker}}

# Refresh prices only for one ticker
prices ticker:
    .venv/bin/python -m scripts.cli refresh {{ticker}} --prices-only

# Refresh news only (last 30 days by default)
news ticker max_age="30":
    .venv/bin/python -m scripts.cli refresh {{ticker}} --news-only --max-age {{max_age}}

# Refresh filings (EDINET) only
filings ticker:
    .venv/bin/python -m scripts.cli refresh {{ticker}} --filings-only

# Refresh fundamentals (yfinance income/balance/cashflow) only
fundamentals ticker:
    .venv/bin/python -m scripts.cli refresh {{ticker}} --fundamentals-only

# Scaffold a new ticker folder
new-ticker ticker:
    .venv/bin/python -m scripts.cli new-ticker {{ticker}}

# Refresh all tickers in shared/watchlists/core.yaml
refresh-all:
    .venv/bin/python -m scripts.cli refresh-all

# --- Indexing ---
ingest ticker file:
    .venv/bin/python -m scripts.cli ingest {{ticker}} {{file}}

query ticker question:
    .venv/bin/python -m scripts.cli query {{ticker}} "{{question}}"

# --- Dev ---
test:
    .venv/bin/pytest

lint:
    .venv/bin/ruff check scripts tests

format:
    .venv/bin/ruff format scripts tests

# --- LFS sanity ---
lfs-status:
    git lfs status
    git lfs ls-files | head -20

lfs-usage:
    @echo "Local LFS size:"; du -sh .git/lfs 2>/dev/null || echo "(no LFS objects yet)"
