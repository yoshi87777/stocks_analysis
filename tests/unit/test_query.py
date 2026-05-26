from scripts.index.query import _expand_query


def test_expand_jp():
    out = _expand_query("決算について")
    assert "earnings" in out


def test_expand_en():
    out = _expand_query("buyback timing")
    assert "buyback" in out


def test_expand_fallback():
    out = _expand_query("xyz123")
    assert out  # falls back to raw tokens
