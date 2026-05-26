"""tickers/{code}/index/manifest.json read/update."""

from __future__ import annotations

import json
from pathlib import Path

from ..utils.io import write_json_atomic
from ..utils.paths import manifest_path, ticker_dir
from ..utils.schema import Manifest, ManifestEntry
from ..utils.timezone import now_iso_jst


def load_manifest(code: str) -> Manifest:
    p = manifest_path(code)
    if not p.exists():
        return Manifest(ticker=code, updated_at=now_iso_jst(), entries=[], topics={})
    with p.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return Manifest(**raw)


def save_manifest(m: Manifest) -> Path:
    p = manifest_path(m.ticker)
    p.parent.mkdir(parents=True, exist_ok=True)
    m.updated_at = now_iso_jst()
    write_json_atomic(p, m.model_dump())
    return p


def add_or_update_entry(code: str, entry: ManifestEntry) -> Manifest:
    m = load_manifest(code)
    # dedupe by path
    m.entries = [e for e in m.entries if e.path != entry.path]
    m.entries.append(entry)
    # topic index
    for topic in entry.topics:
        bucket = m.topics.setdefault(topic, [])
        if entry.path not in bucket:
            bucket.append(entry.path)
    save_manifest(m)
    return m


def rebuild_from_files(code: str) -> Manifest:
    """Scan tickers/{code}/raw/ and rebuild the manifest from disk + sidecars."""
    root = ticker_dir(code)
    m = Manifest(ticker=code, updated_at=now_iso_jst(), entries=[], topics={})
    raw = root / "raw"
    if not raw.exists():
        save_manifest(m)
        return m

    for sub in raw.iterdir():
        if not sub.is_dir():
            continue
        doc_type = sub.name  # filings / transcripts / news / ir / press_releases
        for p in sub.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix in {".meta.json"}:
                continue
            if p.name.endswith(".meta.json"):
                continue
            entry = ManifestEntry(
                path=str(p.relative_to(root.parents[1])),  # repo-relative
                doc_type=doc_type,
                title=p.stem,
                pub_date=_guess_date_from_name(p.name),
                topics=[doc_type],
                fetched_at=_read_sidecar_field(p, "fetched_at"),
                source_url=_read_sidecar_field(p, "source_url"),
            )
            m.entries.append(entry)
            for topic in entry.topics:
                m.topics.setdefault(topic, []).append(entry.path)
    save_manifest(m)
    return m


def _guess_date_from_name(name: str) -> str:
    """Extract YYYY-MM-DD from filenames like '2025-05-12_S100ABCD.pdf'."""
    head = name[:10]
    if len(head) == 10 and head[4] == "-" and head[7] == "-":
        return head
    return ""


def _read_sidecar_field(target: Path, field: str) -> str:
    side = target.with_suffix(target.suffix + ".meta.json")
    if not side.exists():
        return ""
    try:
        d = json.loads(side.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ""
    v = d.get(field, "")
    return v if isinstance(v, str) else str(v)
