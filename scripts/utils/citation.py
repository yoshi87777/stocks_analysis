"""Citation helpers. Use to format [source: ...] tags consistently."""

from __future__ import annotations

from pathlib import Path

from .paths import REPO_ROOT


def cite_file(path: str | Path, anchor: str = "") -> str:
    """Format a citation tag like `[source: tickers/7203/raw/filings/2025-Q1.pdf#p12]`."""
    p = Path(path)
    if p.is_absolute():
        try:
            p = p.relative_to(REPO_ROOT)
        except ValueError:
            pass
    tag = f"[source: {p.as_posix()}"
    if anchor:
        tag += f"#{anchor.lstrip('#')}"
    tag += "]"
    return tag


def cite_url(url: str, accessed: str = "") -> str:
    if accessed:
        return f"[source: {url} (accessed {accessed})]"
    return f"[source: {url}]"
