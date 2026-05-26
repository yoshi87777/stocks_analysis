from scripts.utils.schema import AgentEnvelope, ManifestEntry, TickerMeta


def test_ticker_meta_defaults():
    m = TickerMeta(code="7203", name="トヨタ自動車")
    assert m.exchange == "TSE"
    assert m.currency == "JPY"
    assert m.timezone == "Asia/Tokyo"
    assert m.asset_class == "EQUITY"


def test_ticker_meta_us():
    m = TickerMeta(code="AAPL", name="Apple", exchange="NASDAQ", market="US", currency="USD", timezone="America/New_York", fiscal_year_end="09-30")
    assert m.market == "US"


def test_manifest_entry_round_trip():
    e = ManifestEntry(path="tickers/7203/raw/filings/2025-05-12_x.pdf", doc_type="filings", topics=["earnings"])
    d = e.model_dump()
    assert d["doc_type"] == "filings"
    assert "earnings" in d["topics"]


def test_envelope_bounds():
    e = AgentEnvelope(agent="researcher", schema_name="news_fetch", confidence=50, as_of="2026-05-25T14:00:00+09:00")
    assert 0 <= e.confidence <= 100
