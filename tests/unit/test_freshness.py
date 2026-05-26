from datetime import datetime, timedelta

from scripts.utils.freshness import age_label, is_fresh
from scripts.utils.timezone import JST


def test_is_fresh_recent():
    dt = (datetime.now(JST) - timedelta(hours=1)).isoformat()
    assert is_fresh(dt, max_age_days=1)


def test_is_stale():
    dt = (datetime.now(JST) - timedelta(days=40)).isoformat()
    assert not is_fresh(dt, max_age_days=30)


def test_age_label_format():
    dt = (datetime.now(JST) - timedelta(hours=3)).isoformat()
    assert age_label(dt).endswith("ago")
