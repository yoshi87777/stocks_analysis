"""PDF → text (+ tables when possible).

Uses pdfplumber. Tables are returned as list of list-of-strings (markdown rendered separately).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ExtractedPDF:
    path: str
    n_pages: int
    text: str  # concatenated page text with "\n\n--- page N ---\n\n" separators
    pages: list[str] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)  # [{page, table: [[...]]}]


def extract_pdf(path: Path, *, with_tables: bool = True, max_pages: int | None = None) -> ExtractedPDF:
    import pdfplumber

    pages: list[str] = []
    tables: list[dict] = []
    with pdfplumber.open(path) as pdf:
        n = len(pdf.pages)
        upto = n if max_pages is None else min(n, max_pages)
        for i in range(upto):
            p = pdf.pages[i]
            try:
                t = p.extract_text() or ""
            except Exception:  # noqa: BLE001
                t = ""
            pages.append(t)
            if with_tables:
                try:
                    ts = p.extract_tables() or []
                except Exception:  # noqa: BLE001
                    ts = []
                for table in ts:
                    if table:
                        tables.append({"page": i + 1, "table": table})

    sep = "\n\n--- page {n} ---\n\n"
    text = "".join((sep.format(n=i + 1) + pages[i]) for i in range(len(pages)))
    return ExtractedPDF(path=str(path), n_pages=len(pages), text=text, pages=pages, tables=tables)


def write_extracted_text(extracted: ExtractedPDF, out_dir: Path) -> Path:
    """Write extracted text as a .md alongside the PDF."""
    out_dir.mkdir(parents=True, exist_ok=True)
    src = Path(extracted.path)
    out = out_dir / (src.stem + ".extracted.md")
    body = (
        f"# Extracted text: {src.name}\n\n"
        f"- Pages: {extracted.n_pages}\n"
        f"- Tables: {len(extracted.tables)}\n\n"
        f"---\n\n{extracted.text}\n"
    )
    out.write_text(body, encoding="utf-8")
    return out
