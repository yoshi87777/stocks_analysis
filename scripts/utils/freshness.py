"""Freshness helpers — assert that fetched data is recent enough for analysis."""

from __future__ import annotations

from datetime import datetime, timedelta

from .timezone import JST, now_jst


def is_fresh(fetched_at: str, max_age_days: int) -> bool:
    """Return True if `fetched_at` (ISO 8601) is within `max_age_days` of now."""
    try:
        dt = datetime.fromisoformat(fetched_at)
    except ValueError:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=JST)
    return (now_jst() - dt) <= timedelta(days=max_age_days)


def age_label(fetched_at: str) -> str:
    """Human-readable age, e.g. '2h ago', '3d ago', '2 weeks ago'."""
    try:
        dt = datetime.fromisoformat(fetched_at)
    except ValueError:
        return "(unknown age)"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=JST)
    delta = now_jst() - dt
    s = delta.total_seconds()
    if s < 3600:
        return f"{int(s // 60)}m ago"
    if s < 86400:
        return f"{int(s // 3600)}h ago"
    if s < 86400 * 14:
        return f"{int(s // 86400)}d ago"
    if s < 86400 * 60:
        return f"{int(s // 86400 // 7)}w ago"
    return f"{int(s // 86400 // 30)}mo ago"
