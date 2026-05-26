"""EDINET API v2 fetcher. Free; requires Subscription-Key for downloads.

Docs: https://api.edinet-fsa.go.jp/

This module focuses on:
- listing filings by date range
- locating filings for a given 4-digit JP code (via EDINET securitiesCode field)
- downloading PDF (type=2) by doc_id
"""

from __future__ import annotations

import os
import time
from datetime import date, timedelta
from pathlib import Path

import requests

from ..utils.io import build_source_meta, sidecar_path, write_json_atomic
from ..utils.paths import raw_dir
from ..utils.schema import SourceMeta

BASE = "https://disclosure.edinet-fsa.go.jp/api/v2"
_UA = "stocks_analysis/0.1 (+https://github.com/yoshi87777/stocks_analysis)"

# Doc type codes worth pulling by default
DOC_TYPE_DEFAULTS = [
    "120",  # 有価証券報告書
    "140",  # 四半期報告書
    "160",  # 半期報告書
    "180",  # 訂正有価証券報告書
    "350",  # 大量保有報告書 (上位5%株主)
]


def _headers() -> dict[str, str]:
    h = {"User-Agent": _UA, "Accept": "application/json"}
    key = os.getenv("EDINET_SUBSCRIPTION_KEY", "").strip()
    if key:
        h["Ocp-Apim-Subscription-Key"] = key
    return h


def _normalize_sec_code(code: str) -> str:
    """EDINET uses 5-char securitiesCode: '7203' → '72030'."""
    if code.isdigit() and len(code) == 4:
        return f"{code}0"
    return code


def list_documents(d: date, type_code: int = 2) -> dict:
    """Return raw JSON from /documents.json for a given date."""
    url = f"{BASE}/documents.json"
    params = {"date": d.isoformat(), "type": type_code}
    r = requests.get(url, params=params, headers=_headers(), timeout=60)
    r.raise_for_status()
    return r.json()


def find_filings(
    ticker: str,
    *,
    lookback_days: int = 400,
    doc_type_codes: list[str] | None = None,
) -> list[dict]:
    """Walk back day-by-day and collect filings for `ticker`."""
    sec_code = _normalize_sec_code(ticker)
    keep_codes = set(doc_type_codes or DOC_TYPE_DEFAULTS)

    out: list[dict] = []
    today = date.today()
    for i in range(lookback_days + 1):
        d = today - timedelta(days=i)
        try:
            data = list_documents(d)
        except requests.HTTPError as e:
            # rate limit / transient — back off and continue
            if e.response is not None and e.response.status_code in {429, 502, 503, 504}:
                time.sleep(2.0)
                continue
            raise
        for doc in data.get("results", []):
            if doc.get("secCode") == sec_code and doc.get("docTypeCode") in keep_codes:
                out.append(doc)
        time.sleep(0.2)  # be polite
    return out


def download_pdf(doc_id: str, dest: Path) -> Path:
    """Download PDF (type=2) for a doc_id."""
    url = f"{BASE}/documents/{doc_id}"
    r = requests.get(url, params={"type": 2}, headers=_headers(), timeout=120)
    r.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    return dest


def fetch_filings(
    ticker: str,
    *,
    lookback_days: int = 180,
    doc_type_codes: list[str] | None = None,
) -> tuple[list[Path], SourceMeta]:
    """Find & download recent filings for `ticker`. Returns (paths, source_meta).

    Skips already-downloaded files (based on filename = {date}_{docID}.pdf).
    """
    docs = find_filings(ticker, lookback_days=lookback_days, doc_type_codes=doc_type_codes)
    out_paths: list[Path] = []
    base = raw_dir(ticker, "filings")

    for doc in docs:
        doc_id = doc["docID"]
        sub_date = (doc.get("submitDateTime") or "")[:10] or "0000-00-00"
        filename = f"{sub_date}_{doc_id}.pdf"
        path = base / filename
        if path.exists():
            out_paths.append(path)
            continue
        try:
            download_pdf(doc_id, path)
        except requests.HTTPError as e:
            # 404 sometimes — skip
            if e.response is not None and e.response.status_code == 404:
                continue
            raise
        sm = build_source_meta(
            fetcher="scripts.fetchers.edinet",
            source_url=f"{BASE}/documents/{doc_id}?type=2",
            params={
                "ticker": ticker,
                "doc_id": doc_id,
                "doc_type_code": doc.get("docTypeCode"),
                "doc_description": doc.get("docDescription"),
                "submit_datetime": doc.get("submitDateTime"),
            },
            target=path,
        )
        write_json_atomic(sidecar_path(path), sm.model_dump())
        out_paths.append(path)
        time.sleep(1.0)  # EDINET rate limit advisory

    meta = build_source_meta(
        fetcher="scripts.fetchers.edinet",
        source_url=BASE,
        params={
            "ticker": ticker,
            "lookback_days": lookback_days,
            "doc_type_codes": list(doc_type_codes or DOC_TYPE_DEFAULTS),
            "found": len(docs),
            "downloaded_or_cached": len(out_paths),
        },
    )
    return out_paths, meta
