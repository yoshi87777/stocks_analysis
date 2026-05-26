"""Cross-ticker catalyst feed.

Reads tickers/{code}/raw/filings/tdnet/*.json (TDnet disclosure dumps) and
returns a unified, time-sorted list across many tickers — used by the
`sa catalyst-feed` CLI command.

Each TDnet JSON file looks like:
  {
    "id": "...",
    "pub_at": "YYYY-MM-DD",
    "company_code": "...",
    "company_name": "...",
    "title": "...",
    "document_url": "...",
    ...
  }

We DO NOT re-fetch from network here — DB / local files only.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable

from ..utils.paths import ticker_dir


def _tdnet_dir(code: str) -> Path:
    return ticker_dir(code) / "raw" / "filings" / "tdnet"


def _parse_one(path: Path, code: str) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    pub_at = data.get("pub_at") or ""
    title = data.get("title") or ""
    if not pub_at or not title:
        return None
    return {
        "pub_at": pub_at,
        "code": code,
        "company": data.get("company_name") or "",
        "title": title,
        "url": data.get("document_url") or "",
        "id": data.get("id") or "",
        "source": "tdnet",
        "path": str(path),
    }


def collect_tdnet(codes: Iterable[str], *, days: int = 30,
                  as_of: date | None = None) -> list[dict]:
    """Collect TDnet disclosures for the given codes within last `days` days.

    Returns rows sorted by pub_at desc, then by code.
    """
    cutoff = (as_of or date.today()) - timedelta(days=days)
    rows: list[dict] = []
    for code in codes:
        d = _tdnet_dir(code)
        if not d.exists():
            continue
        for p in d.iterdir():
            if not p.is_file() or not p.name.endswith(".json"):
                continue
            if p.name.endswith(".meta.json"):
                continue
            rec = _parse_one(p, code)
            if rec is None:
                continue
            try:
                pub = datetime.strptime(rec["pub_at"][:10], "%Y-%m-%d").date()
            except ValueError:
                continue
            if pub < cutoff:
                continue
            rec["_pub_date"] = pub
            rows.append(rec)
    rows.sort(key=lambda r: (r["_pub_date"], r["code"]), reverse=True)
    for r in rows:
        r.pop("_pub_date", None)
    return rows
