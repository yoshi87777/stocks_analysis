"""Timezone helpers. Default: Asia/Tokyo (JST). All as_of stamps use JST."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

DEFAULT_TZ_NAME = os.getenv("DEFAULT_TIMEZONE", "Asia/Tokyo")
JST = ZoneInfo("Asia/Tokyo")
ET = ZoneInfo("America/New_York")
UTC = timezone.utc


def now_jst() -> datetime:
    return datetime.now(JST)


def now_iso_jst() -> str:
    """ISO 8601 with offset, e.g. '2026-05-25T14:23:00+09:00'."""
    return now_jst().isoformat(timespec="seconds")


def now_label_jst() -> str:
    """Human-friendly stamp for analysis memos, e.g. '2026-05-25 14:23 JST'."""
    return now_jst().strftime("%Y-%m-%d %H:%M JST")


def to_jst(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        # Naive datetimes are assumed UTC (yfinance convention) — convert to JST.
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(JST)


def tz_for_exchange(exchange: str) -> ZoneInfo:
    """Map exchange code → tzinfo. Extend when adding US support."""
    e = exchange.upper()
    if e in {"TSE", "TYO", "TOKYO", "XTKS"}:
        return JST
    if e in {"NASDAQ", "NYSE", "NYSEARCA", "AMEX"}:
        return ET
    return JST
