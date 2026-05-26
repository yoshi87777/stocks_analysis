"""Pydantic schemas — meta.yaml, source_meta, manifest, summary, envelope."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class TickerMeta(BaseModel):
    """Schema for tickers/{code}/meta.yaml."""

    code: str = Field(..., description="Ticker code: 4-digit JP or US symbol")
    name: str
    exchange: str = "TSE"
    market: Literal["JP", "US", "OTHER"] = "JP"
    currency: str = "JPY"
    timezone: str = "Asia/Tokyo"
    fiscal_year_end: str = Field(
        "03-31",
        description="MM-DD. Most JP companies are 03-31.",
    )
    asset_class: Literal["EQUITY", "ETF", "REIT", "BOND", "OTHER"] = "EQUITY"
    sector: str = ""
    sub_sector: str = ""
    industry: str = ""
    peers: list[str] = Field(default_factory=list, description="Peer ticker codes")
    tags: list[str] = Field(default_factory=list)

    # Data source preferences (override per-ticker)
    data_sources: dict[str, str] = Field(
        default_factory=lambda: {
            "prices": "yfinance",
            "filings": "edinet",
            "disclosures": "tdnet",
            "news": "google_news_rss",
        }
    )

    # Price adjustment policy
    price_adjustment: Literal["split_and_dividend_adjusted", "split_adjusted", "unadjusted"] = (
        "split_and_dividend_adjusted"
    )

    # Display fields
    irurl: str = Field("", description="IR site URL")
    edinet_code: str = Field("", description="EDINET edinetCode (E0...). Optional, autodetectable")

    @field_validator("code")
    @classmethod
    def _code_nonempty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("code is required")
        return v


class SourceMeta(BaseModel):
    """Sidecar metadata for every fetched raw artifact."""

    fetched_at: str  # ISO 8601 with offset
    fetcher: str  # e.g. "scripts.fetchers.edinet"
    fetcher_version: str = "0.1.0"
    source_url: str = ""
    params: dict[str, Any] = Field(default_factory=dict)
    sha256: str = ""
    bytes: int = 0
    notes: str = ""


class ManifestEntry(BaseModel):
    path: str  # repo-relative
    doc_type: str  # filing / transcript / news / ir / press_release / other
    title: str = ""
    pub_date: str = ""  # YYYY-MM-DD (publication, not fetch)
    topics: list[str] = Field(default_factory=list)
    fetched_at: str = ""
    source_url: str = ""


class Manifest(BaseModel):
    """tickers/{code}/index/manifest.json — topic → file routing table."""

    ticker: str
    updated_at: str
    entries: list[ManifestEntry] = Field(default_factory=list)
    # Topic → list of entry paths
    topics: dict[str, list[str]] = Field(default_factory=dict)


class DocSummary(BaseModel):
    """tickers/{code}/index/summaries/{doc_id}.summary.json — per-document summary."""

    doc_id: str
    path: str
    doc_type: str
    title: str = ""
    pub_date: str = ""
    fetched_at: str = ""
    summary: str = ""  # 200-500 chars in JP/EN
    topics: list[str] = Field(default_factory=list)
    key_figures: dict[str, str] = Field(default_factory=dict)
    quotes: list[str] = Field(default_factory=list)


class AgentEnvelope(BaseModel):
    """Universal response shape for any agent / fetcher / analysis."""

    agent: str
    schema_name: str
    schema_version: str = "1.0.0"
    confidence: int = Field(0, ge=0, le=100)
    uncertainty_flags: list[str] = Field(default_factory=list)
    source_refs: list[str] = Field(default_factory=list)
    as_of: str = ""
    data: dict[str, Any] = Field(default_factory=dict)
    notes: str = ""


def parse_yyyymmdd(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()
