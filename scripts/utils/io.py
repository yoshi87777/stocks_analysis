"""Small IO helpers — atomic JSON write, sidecar .meta.json, hashing."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .schema import SourceMeta
from .timezone import now_iso_jst


def write_json_atomic(path: Path, data: dict[str, Any]) -> Path:
    """Write JSON atomically (write to temp, fsync, rename)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name, dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise
    return path


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def sidecar_path(p: Path) -> Path:
    """For `foo.pdf`, returns `foo.pdf.meta.json`."""
    return p.with_suffix(p.suffix + ".meta.json")


def write_sidecar(target: Path, meta: SourceMeta) -> Path:
    return write_json_atomic(sidecar_path(target), meta.model_dump())


def build_source_meta(
    *,
    fetcher: str,
    source_url: str = "",
    params: dict[str, Any] | None = None,
    target: Path | None = None,
    notes: str = "",
) -> SourceMeta:
    sha = ""
    nbytes = 0
    if target is not None and target.exists():
        sha = sha256_file(target)
        nbytes = target.stat().st_size
    return SourceMeta(
        fetched_at=now_iso_jst(),
        fetcher=fetcher,
        source_url=source_url,
        params=params or {},
        sha256=sha,
        bytes=nbytes,
        notes=notes,
    )
