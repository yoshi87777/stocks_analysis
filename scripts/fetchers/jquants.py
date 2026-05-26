"""J-Quants Free API client. Token refresh + daily quotes.

Free tier is delayed 12 weeks. Suitable for backtests, not real-time.

Adapted from portfolio-tracker/src/portfolio/data/jquants.py.
"""

from __future__ import annotations

import os
import time
from datetime import date
from typing import Any

import pandas as pd
import requests

BASE = "https://api.jquants.com/v1"
_id_token_cache: dict[str, Any] = {"token": None, "expiry": 0.0}


def _refresh_id_token() -> str:
    rt = os.getenv("JQUANTS_REFRESH_TOKEN", "").strip()
    if not rt:
        raise RuntimeError(
            "JQUANTS_REFRESH_TOKEN is not set. Sign up at https://jpx-jquants.com/ "
            "and add it to .env"
        )
    if _id_token_cache["token"] and time.time() < _id_token_cache["expiry"]:
        return _id_token_cache["token"]
    r = requests.post(f"{BASE}/token/auth_refresh", params={"refreshtoken": rt}, timeout=30)
    r.raise_for_status()
    tok = r.json().get("idToken")
    if not tok:
        raise RuntimeError("J-Quants returned empty idToken")
    _id_token_cache["token"] = tok
    _id_token_cache["expiry"] = time.time() + 23 * 3600
    return tok


def _normalize_code(code: str) -> str:
    """J-Quants uses 5-digit code: '6954' → '69540'."""
    if code.isdigit() and len(code) == 4:
        return f"{code}0"
    return code


def daily_quotes(
    code: str,
    *,
    start: date | str | None = None,
    end: date | str | None = None,
) -> pd.DataFrame:
    """Return daily OHLCV for `code` from J-Quants Free."""
    token = _refresh_id_token()
    params: dict[str, str] = {"code": _normalize_code(code)}
    if start:
        params["from"] = start if isinstance(start, str) else start.isoformat()
    if end:
        params["to"] = end if isinstance(end, str) else end.isoformat()

    r = requests.get(
        f"{BASE}/prices/daily_quotes",
        headers={"Authorization": f"Bearer {token}"},
        params=params,
        timeout=60,
    )
    r.raise_for_status()
    data = r.json().get("daily_quotes", [])
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    if "Date" in df.columns:
        df["date"] = pd.to_datetime(df["Date"]).dt.normalize()
    rename = {
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
        "AdjustmentClose": "adj_close",
    }
    df = df.rename(columns=rename)
    cols = ["date", "open", "high", "low", "close", "adj_close", "volume"]
    for c in cols:
        if c not in df.columns:
            df[c] = None
    return df[cols].sort_values("date").reset_index(drop=True)
