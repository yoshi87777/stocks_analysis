from scripts.utils.paths import is_jp_code, is_us_symbol, validate_code


def test_jp_codes():
    assert is_jp_code("7203")
    assert is_jp_code("0001")
    assert not is_jp_code("720")
    assert not is_jp_code("72030")


def test_us_symbols():
    assert is_us_symbol("AAPL")
    assert is_us_symbol("BRK.B")
    assert is_us_symbol("V")
    assert not is_us_symbol("aapl")  # must be uppercase per regex


def test_validate_code_normalizes():
    assert validate_code("7203") == "7203"
    assert validate_code(" aapl ") == "AAPL"
    import pytest

    with pytest.raises(ValueError):
        validate_code("12abc")  # digits + letters not allowed in either format
