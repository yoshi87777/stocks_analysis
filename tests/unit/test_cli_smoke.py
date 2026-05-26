"""CLI smoke tests: --help must not crash and new commands must be registered."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "scripts.cli", *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_top_level_help():
    r = _run("--help")
    assert r.returncode == 0, r.stderr
    out = r.stdout + r.stderr
    for cmd in ("portfolio-snapshot", "catalyst-feed", "peer-compare", "screen"):
        assert cmd in out


def test_portfolio_snapshot_help():
    r = _run("portfolio-snapshot", "--help")
    assert r.returncode == 0, r.stderr
    assert "watchlist" in (r.stdout + r.stderr).lower()


def test_screen_help():
    r = _run("screen", "--help")
    assert r.returncode == 0, r.stderr
    out = r.stdout + r.stderr
    assert "--rule" in out
    assert "--preset" in out


def test_catalyst_feed_help():
    r = _run("catalyst-feed", "--help")
    assert r.returncode == 0, r.stderr
    assert "--days" in (r.stdout + r.stderr)


def test_peer_compare_help():
    r = _run("peer-compare", "--help")
    assert r.returncode == 0, r.stderr
