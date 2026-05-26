"""Google News RSS fetcher. Free, no key required. Always honors max_age."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import feedparser
import requests

from ..utils.io import build_source_meta, sidecar_path, write_json_atomic
from ..utils.paths import raw_dir
from ..utils.schema import SourceMeta
from ..utils.timezone import JST, now_iso_jst

_UA = "stocks_analysis/0.1 (+https://github.com/yoshi87777/stocks_analysis)"


def _slugify(s: str, maxlen: int = 60) -> str:
    s = re.sub(r"[^\w\-]+", "_", s, flags=re.UNICODE)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:maxlen] or "item"


def _query_for(ticker: str, company_name: str | None) -> str:
    """Compose Google News query — JP 4-digit codes alone return noise, so add the name."""
    q_parts: list[str] = []
    if company_name:
        q_parts.append(f'"{company_name}"')
    if ticker.isdigit() and len(ticker) == 4:
        q_parts.append(f'"{ticker}"')
    else:
        q_parts.append(ticker)
    return " OR ".join(q_parts)


def fetch_news(
    ticker: str,
    *,
    company_name: str | None = None,
    max_age_days: int = 30,
    language: str = "ja",
    country: str = "JP",
    limit: int = 50,
) -> tuple[list[dict], SourceMeta]:
    """Fetch recent news from Google News RSS. Filters by max_age_days."""
    query = _query_for(ticker, company_name)
    url = (
        f"https://news.google.com/rss/search?q={quote(query)}"
        f"&hl={language}&gl={country}&ceid={country}:{language}"
    )

    r = requests.get(url, headers={"User-Agent": _UA}, timeout=30)
    r.raise_for_status()
    feed = feedparser.parse(r.text)

    cutoff = datetime.now(JST) - timedelta(days=max_age_days)
    items: list[dict] = []
    for entry in feed.entries[:limit]:
        published = entry.get("published_parsed") or entry.get("updated_parsed")
        if not published:
            continue
        pub_dt = datetime(*published[:6], tzinfo=JST)
        if pub_dt < cutoff:
            continue
        items.append(
            {
                "title": entry.get("title", "").strip(),
                "link": entry.get("link", ""),
                "published": pub_dt.isoformat(),
                "source": (entry.get("source", {}) or {}).get("title", ""),
                "summary": entry.get("summary", "")[:500],
            }
        )

    # Save to disk: one .md file per item under raw/news/YYYY-MM-DD/{slug}.md
    base = raw_dir(ticker, "news")
    written: list[str] = []
    for it in items:
        pub_date = it["published"][:10]
        day_dir = base / pub_date
        day_dir.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha1(it["link"].encode("utf-8")).hexdigest()[:8]
        slug = f"{_slugify(it['source'] or 'src')}_{_slugify(it['title'])}_{h}"
        path = day_dir / f"{slug}.md"
        if path.exists():
            continue
        body = (
            f"# {it['title']}\n\n"
            f"- Source: {it['source']}\n"
            f"- Published: {it['published']}\n"
            f"- Link: {it['link']}\n\n"
            f"---\n\n{it['summary']}\n"
        )
        path.write_text(body, encoding="utf-8")
        # Sidecar
        sm = build_source_meta(
            fetcher="scripts.fetchers.news",
            source_url=it["link"],
            params={"ticker": ticker, "query": query, "max_age_days": max_age_days},
            target=path,
        )
        write_json_atomic(sidecar_path(path), sm.model_dump())
        written.append(str(path))

    meta = build_source_meta(
        fetcher="scripts.fetchers.news",
        source_url=url,
        params={
            "ticker": ticker,
            "company_name": company_name,
            "max_age_days": max_age_days,
            "items_in_window": len(items),
            "items_saved": len(written),
        },
    )
    return items, meta
