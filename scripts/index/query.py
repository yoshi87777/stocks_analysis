"""Query the manifest — return relevant file paths + summaries for a question.

Phase 1: simple keyword routing using manifest topics + filename text.
Phase 3 will add embeddings (sentence-transformers, local, free).
"""

from __future__ import annotations

import re
from pathlib import Path

from ..utils.paths import ticker_dir
from .manifest import load_manifest

# Topic synonyms — broaden the matcher. Add to this map liberally.
TOPIC_SYNONYMS: dict[str, list[str]] = {
    "earnings": ["決算", "earnings", "短信", "決算短信", "業績"],
    "guidance": ["ガイダンス", "業績予想", "修正", "guidance", "outlook"],
    "filings": ["filings", "有報", "有価証券報告書", "四半期報告書"],
    "buyback": ["自社株買い", "buyback", "repurchase"],
    "tob": ["公開買付", "TOB", "tender offer"],
    "dividend": ["配当", "dividend"],
    "ma": ["m&a", "ma", "合併", "買収", "merger", "acquisition"],
    "news": ["news", "ニュース"],
    "transcripts": ["transcripts", "説明会", "コール"],
    "ir": ["ir", "ir資料"],
    "strategy": ["戦略", "中期経営計画", "中計", "strategy"],
}


def _expand_query(q: str) -> list[str]:
    q = q.lower()
    hits: list[str] = []
    for topic, words in TOPIC_SYNONYMS.items():
        for w in words:
            if w.lower() in q:
                hits.append(topic)
                break
    if not hits:
        # fallback: split on whitespace and use raw terms
        return [t for t in re.split(r"\s+", q.strip()) if t]
    return hits


def query(code: str, question: str, *, max_results: int = 20) -> list[dict]:
    """Return [{path, doc_type, title, pub_date, topics, source_url, score}, ...]."""
    m = load_manifest(code)
    if not m.entries:
        return []

    keys = _expand_query(question)
    scored: list[tuple[int, dict]] = []
    for entry in m.entries:
        score = 0
        title_l = (entry.title or "").lower()
        topics_l = [t.lower() for t in entry.topics]
        for k in keys:
            if k in topics_l:
                score += 3
            if k in title_l:
                score += 2
            if k in entry.path.lower():
                score += 1
        if score > 0:
            scored.append((score, entry.model_dump()))

    scored.sort(key=lambda x: (-x[0], x[1].get("pub_date", "")), reverse=False)
    # higher score, newer first
    scored.sort(key=lambda x: (-x[0], -_date_sort_key(x[1].get("pub_date", ""))))
    return [{"score": s, **e} for s, e in scored[:max_results]]


def _date_sort_key(d: str) -> int:
    try:
        return int(d.replace("-", ""))
    except ValueError:
        return 0


def list_recent(code: str, doc_type: str | None = None, n: int = 10) -> list[dict]:
    m = load_manifest(code)
    items = m.entries
    if doc_type:
        items = [e for e in items if e.doc_type == doc_type]
    items = sorted(items, key=lambda e: _date_sort_key(e.pub_date), reverse=True)
    return [e.model_dump() for e in items[:n]]
