"""TDnet (timely disclosure) fetcher via Yanoshin WEB-API.

Docs: https://webapi.yanoshin.jp/tdnet/

Free, no key required. We're polite: ≤1 req/sec, User-Agent set, dedupe by id.
TDnet contains decision-grade events: 決算短信, TOB, 自社株買い, 業績予想修正, 配当, etc.
"""

from __future__ import annotations

import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests

from ..utils.io import build_source_meta, sidecar_path, write_json_atomic
from ..utils.paths import raw_dir
from ..utils.schema import SourceMeta

BASE = "https://webapi.yanoshin.jp/webapi/tdnet"
_UA = "stocks_analysis/0.1 (+https://github.com/yoshi87777/stocks_analysis)"


def _list_by_ticker(ticker: str, limit: int = 100) -> dict:
    """Yanoshin lets us filter by company_code (4-digit JP code)."""
    url = f"{BASE}/list/{ticker}.json"
    r = requests.get(url, headers={"User-Agent": _UA}, params={"limit": limit}, timeout=30)
    r.raise_for_status()
    return r.json()


def fetch_disclosures(
    ticker: str,
    *,
    lookback_days: int = 365,
    limit: int = 100,
) -> tuple[list[dict], SourceMeta]:
    """Fetch TDnet timely disclosures for `ticker`, save metadata as JSON.

    We do NOT auto-download PDFs here because TDnet PDFs include short-lived URLs;
    instead we save the manifest entry with the URL — the user can ingest on demand.
    """
    if not (ticker.isdigit() and len(ticker) == 4):
        # TDnet is JP-only. Skip silently for non-JP codes.
        return [], build_source_meta(
            fetcher="scripts.fetchers.tdnet",
            source_url=BASE,
            params={"ticker": ticker, "skipped_reason": "non_jp_code"},
        )

    raw = _list_by_ticker(ticker, limit=limit)
    items_raw = raw.get("items") or []
    cutoff = date.today() - timedelta(days=lookback_days)

    out: list[dict] = []
    base = raw_dir(ticker, "filings") / "tdnet"
    base.mkdir(parents=True, exist_ok=True)

    for entry in items_raw:
        t = entry.get("Tdnet") or {}
        pub_at = (t.get("pubdate") or "")[:10]
        if not pub_at:
            continue
        try:
            pub_d = date.fromisoformat(pub_at)
        except ValueError:
            continue
        if pub_d < cutoff:
            continue
        rec = {
            "id": t.get("id"),
            "pub_at": pub_at,
            "company_code": t.get("company_code"),
            "company_name": t.get("company_name"),
            "title": t.get("title"),
            "document_url": t.get("document_url"),
            "summary_url": t.get("summary_url"),
            "xbrl_url": t.get("xbrl_url"),
        }
        out.append(rec)

        # Save metadata-only file (do not fetch PDF here)
        fname = f"{pub_at}_{rec['id']}.json"
        path = base / fname
        if not path.exists():
            write_json_atomic(path, rec)
            sm = build_source_meta(
                fetcher="scripts.fetchers.tdnet",
                source_url=rec["document_url"] or "",
                params={"ticker": ticker, "id": rec["id"], "title": rec["title"]},
                target=path,
            )
            write_json_atomic(sidecar_path(path), sm.model_dump())
        time.sleep(0.1)

    meta = build_source_meta(
        fetcher="scripts.fetchers.tdnet",
        source_url=BASE,
        params={
            "ticker": ticker,
            "lookback_days": lookback_days,
            "items_in_window": len(out),
        },
    )
    return out, meta
