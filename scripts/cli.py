"""Unified CLI. Skills shell out to this. Use `sa --help` or `python -m scripts.cli --help`."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import typer
import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

# Load .env from repo root before any fetcher reads os.getenv()
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from .db.timeseries import (
    DB_PATH,
    coverage_summary,
    init_db as db_init,
    last_fetch,
    snapshot_to_parquet,
)
from .utils.meta import ensure_ticker_dirs, gitkeep_for, load_meta, save_meta
from .utils.paths import (
    REPO_ROOT,
    SHARED_DIR,
    TEMPLATES_DIR,
    raw_dir,
    ticker_dir,
    validate_code,
    watchlist_path,
)
from .utils.schema import TickerMeta
from .utils.timezone import now_label_jst

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="stocks_analysis CLI. Backbone for Claude Code Skills.",
)
console = Console()


# -------------------------------------------------------------------
# new-ticker
# -------------------------------------------------------------------
@app.command("new-ticker")
def new_ticker(
    code: str = typer.Argument(..., help="4-digit JP code or US symbol"),
    name: str = typer.Option("", help="Company name"),
    exchange: str = typer.Option("TSE", help="Exchange (TSE/NASDAQ/NYSE/...)"),
    market: str = typer.Option("JP", help="JP/US/OTHER"),
    currency: str = typer.Option("JPY", help="Currency"),
    sector: str = typer.Option("", help="Sector"),
    sub_sector: str = typer.Option("", help="Sub sector"),
    asset_class: str = typer.Option("EQUITY", help="EQUITY/ETF/REIT/BOND"),
    fy_end: str = typer.Option("03-31", help="Fiscal year end MM-DD"),
    peers: str = typer.Option("", help="Comma-separated peer codes"),
) -> None:
    """Scaffold a new ticker folder."""
    code = validate_code(code)
    meta = TickerMeta(
        code=code,
        name=name or code,
        exchange=exchange,
        market=market,
        currency=currency,
        sector=sector,
        sub_sector=sub_sector,
        asset_class=asset_class,
        fiscal_year_end=fy_end,
        peers=[p.strip() for p in peers.split(",") if p.strip()],
    )
    root = ensure_ticker_dirs(code)
    # gitkeep so empty dirs are tracked
    for sub in [
        "raw/filings",
        "raw/transcripts",
        "raw/news",
        "raw/ir",
        "raw/press_releases",
        "prices",
        "fundamentals",
        "estimates",
        "ownership",
        "index/summaries",
        "analysis",
    ]:
        gitkeep_for(root / sub)
    save_meta(meta)
    console.print(f"[green]✓[/] scaffolded {root.relative_to(REPO_ROOT)}")
    console.print(f"  meta.yaml: name={meta.name}, market={meta.market}, currency={meta.currency}")


# -------------------------------------------------------------------
# refresh
# -------------------------------------------------------------------
@app.command("refresh")
def refresh(
    code: str = typer.Argument(...),
    prices_only: bool = typer.Option(False, "--prices-only"),
    news_only: bool = typer.Option(False, "--news-only"),
    filings_only: bool = typer.Option(False, "--filings-only"),
    tdnet_only: bool = typer.Option(False, "--tdnet-only"),
    fundamentals_only: bool = typer.Option(False, "--fundamentals-only"),
    skip_fundamentals: bool = typer.Option(False, "--skip-fundamentals"),
    max_age: int = typer.Option(30, help="News max age in days"),
    lookback_days: int = typer.Option(400, help="Prices lookback in days"),
    filings_lookback: int = typer.Option(180, help="Filings lookback in days"),
) -> None:
    """Refresh data for one ticker. By default: prices + news + filings + tdnet + fundamentals."""
    code = validate_code(code)

    try:
        meta = load_meta(code)
    except FileNotFoundError:
        console.print(f"[red]✗[/] meta.yaml not found for {code}. Run `sa new-ticker {code}` first.")
        raise typer.Exit(2)

    flags = [prices_only, news_only, filings_only, tdnet_only, fundamentals_only]
    do_all = not any(flags)

    if do_all or prices_only:
        _do_prices(code, lookback_days)
    if do_all or news_only:
        _do_news(code, meta.name, max_age)
    if do_all or filings_only:
        _do_filings(code, filings_lookback)
    if do_all or tdnet_only:
        _do_tdnet(code, filings_lookback)
    if (do_all and not skip_fundamentals) or fundamentals_only:
        _do_fundamentals(code)


def _do_prices(code: str, lookback_days: int) -> None:
    from .fetchers.prices import fetch_prices

    console.print(f"[cyan]prices[/] {code} (lookback={lookback_days}d) → DuckDB")
    df, meta = fetch_prices(code, lookback_days=lookback_days)
    last_row = df.iloc[-1]
    last_date = pd.to_datetime(last_row["date"]).date().isoformat()
    console.print(
        f"  ✓ {len(df)} rows → prices_daily, "
        f"last close = {float(last_row['close']):.2f}, "
        f"as of {last_date}"
    )


def _do_news(code: str, company_name: str, max_age: int) -> None:
    from .fetchers.news import fetch_news

    console.print(f"[cyan]news[/] {code} (max_age={max_age}d)")
    items, meta = fetch_news(code, company_name=company_name, max_age_days=max_age)
    console.print(f"  ✓ {len(items)} items in window, saved as needed")


def _do_filings(code: str, lookback_days: int) -> None:
    from .fetchers.edinet import fetch_filings

    console.print(f"[cyan]edinet[/] {code} (lookback={lookback_days}d)")
    try:
        paths, meta = fetch_filings(code, lookback_days=lookback_days)
        console.print(f"  ✓ {len(paths)} filings")
    except Exception as e:  # noqa: BLE001
        console.print(f"  [yellow]![/] EDINET error: {e!r}")


def _do_tdnet(code: str, lookback_days: int) -> None:
    from .fetchers.tdnet import fetch_disclosures

    console.print(f"[cyan]tdnet[/] {code} (lookback={lookback_days}d)")
    try:
        items, meta = fetch_disclosures(code, lookback_days=lookback_days)
        console.print(f"  ✓ {len(items)} disclosures")
    except Exception as e:  # noqa: BLE001
        console.print(f"  [yellow]![/] TDnet error: {e!r}")


def _do_fundamentals(code: str) -> None:
    from .fetchers.fundamentals import fetch_fundamentals

    console.print(f"[cyan]fundamentals[/] {code} → DuckDB (fundamentals_long)")
    try:
        df, meta = fetch_fundamentals(code)
        if df.empty:
            console.print("  [yellow]·[/] no fundamentals (likely ETF or unsupported)")
        else:
            stmts = sorted(set(zip(df["statement"], df["period_type"])))
            console.print(f"  ✓ {len(df)} rows: {stmts}")
    except Exception as e:  # noqa: BLE001
        console.print(f"  [yellow]![/] fundamentals error: {e!r}")


# -------------------------------------------------------------------
# refresh-all
# -------------------------------------------------------------------
@app.command("refresh-all")
def refresh_all(
    watchlist: str = typer.Option("core", help="Watchlist name in shared/watchlists/"),
    prices_only: bool = typer.Option(False, "--prices-only"),
    max_age: int = typer.Option(30),
) -> None:
    """Refresh every ticker in a watchlist."""
    wp = watchlist_path(watchlist)
    if not wp.exists():
        console.print(f"[red]✗[/] watchlist not found: {wp}")
        raise typer.Exit(2)
    data = yaml.safe_load(wp.read_text(encoding="utf-8")) or {}
    tickers = data.get("tickers") or []
    console.print(f"refresh-all from {wp.name}: {len(tickers)} tickers")
    for t in tickers:
        code = t if isinstance(t, str) else t.get("code")
        if not code:
            continue
        try:
            refresh(  # type: ignore[misc]
                code=code,
                prices_only=prices_only,
                news_only=False,
                filings_only=False,
                tdnet_only=False,
                max_age=max_age,
                lookback_days=400,
                filings_lookback=180,
            )
        except SystemExit:
            continue
        except Exception as e:  # noqa: BLE001
            console.print(f"  [red]✗[/] {code}: {e!r}")


# -------------------------------------------------------------------
# ingest
# -------------------------------------------------------------------
@app.command("ingest")
def ingest(
    code: str = typer.Argument(...),
    file: Path = typer.Argument(..., help="Path to PDF/HTML to ingest"),
    doc_type: str = typer.Option("filings", help="filings/transcripts/news/ir/press_releases"),
    rebuild_manifest: bool = typer.Option(True),
) -> None:
    """Ingest a local PDF into the ticker's raw/ folder + extract text."""
    code = validate_code(code)
    if not file.exists():
        console.print(f"[red]✗[/] file not found: {file}")
        raise typer.Exit(2)

    target_dir = raw_dir(code, doc_type)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / file.name
    if target.resolve() != file.resolve():
        shutil.copy2(file, target)

    if file.suffix.lower() == ".pdf":
        from .ingest.pdf import extract_pdf, write_extracted_text
        from .utils.io import build_source_meta, sidecar_path, write_json_atomic

        ex = extract_pdf(target)
        write_extracted_text(ex, target_dir)
        sm = build_source_meta(
            fetcher="scripts.ingest.pdf",
            source_url="",
            params={
                "ticker": code,
                "doc_type": doc_type,
                "n_pages": ex.n_pages,
                "n_tables": len(ex.tables),
            },
            target=target,
        )
        write_json_atomic(sidecar_path(target), sm.model_dump())
        console.print(f"  ✓ extracted {ex.n_pages} pages, {len(ex.tables)} tables")

    if rebuild_manifest:
        from .index.manifest import rebuild_from_files

        m = rebuild_from_files(code)
        console.print(f"  ✓ manifest: {len(m.entries)} entries")


# -------------------------------------------------------------------
# query
# -------------------------------------------------------------------
@app.command("query")
def query_cmd(
    code: str = typer.Argument(...),
    question: str = typer.Argument(...),
    n: int = typer.Option(10),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Find relevant files in a ticker's index for a question."""
    code = validate_code(code)
    from .index.query import query as q

    hits = q(code, question, max_results=n)
    if as_json:
        typer.echo(json.dumps(hits, ensure_ascii=False, indent=2))
        return
    if not hits:
        console.print("(no matches)")
        return
    table = Table(title=f"Query: {question}  [{len(hits)} hits]")
    table.add_column("Score", justify="right")
    table.add_column("Type")
    table.add_column("Date")
    table.add_column("Title", overflow="fold")
    table.add_column("Path", overflow="fold")
    for h in hits:
        table.add_row(
            str(h.get("score", "")),
            h.get("doc_type", ""),
            h.get("pub_date", ""),
            h.get("title", "") or "",
            h.get("path", ""),
        )
    console.print(table)


# -------------------------------------------------------------------
# status
# -------------------------------------------------------------------
@app.command("status")
def status(code: str = typer.Argument(...)) -> None:
    """Show data freshness for one ticker."""
    code = validate_code(code)
    try:
        meta = load_meta(code)
    except FileNotFoundError:
        console.print(f"[red]✗[/] meta.yaml missing for {code}")
        raise typer.Exit(2)

    from .fetchers.prices import latest_close
    from .index.manifest import load_manifest

    last_px, last_dt = latest_close(code)
    lf = last_fetch(code) or {}
    m = load_manifest(code)

    table = Table(title=f"{code} {meta.name} — status @ {now_label_jst()}")
    table.add_column("Aspect")
    table.add_column("Value")
    table.add_row("Exchange", f"{meta.exchange} ({meta.market})")
    table.add_row("Currency", meta.currency)
    table.add_row("Sector", f"{meta.sector} / {meta.sub_sector}")
    table.add_row("FY end", meta.fiscal_year_end)
    table.add_row("Peers", ", ".join(meta.peers) or "(none)")
    table.add_row(
        "Last close (DB)",
        f"{last_px} on {last_dt}" if last_px is not None else "(no prices in DB yet — run refresh)",
    )
    if lf:
        table.add_row("Last DB fetch", f"{lf.get('source')} @ {lf.get('fetched_at')} ({lf.get('rows')} rows)")
    table.add_row("Manifest entries", str(len(m.entries)))
    table.add_row("Topics", ", ".join(sorted(m.topics.keys())) or "(none)")
    console.print(table)


# -------------------------------------------------------------------
# risk
# -------------------------------------------------------------------
@app.command("risk")
def risk_cmd(
    code: str = typer.Argument(...),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Quick risk summary (vol, VaR, drawdown)."""
    code = validate_code(code)
    from .analyze.risk import summary

    try:
        s = summary(code)
    except FileNotFoundError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)

    if as_json:
        typer.echo(json.dumps(s, ensure_ascii=False, indent=2, default=str))
        return
    table = Table(title=f"Risk: {code}")
    table.add_column("Metric")
    table.add_column("Value")
    table.add_row("Rows", str(s["rows"]))
    table.add_row("Last date", str(s["last_date"]))
    table.add_row("Annualized vol", f"{s['ann_vol']:.4f}" if s["ann_vol"] == s["ann_vol"] else "nan")
    table.add_row("Historical VaR (95%)", f"{s['var_95']:.4f}")
    table.add_row("Historical VaR (99%)", f"{s['var_99']:.4f}")
    table.add_row("CVaR (95%)", f"{s['cvar_95']:.4f}")
    table.add_row("Max drawdown", f"{s['max_drawdown']['mdd']:.4f}")
    console.print(table)


# -------------------------------------------------------------------
# rebuild-manifest
# -------------------------------------------------------------------
@app.command("rebuild-manifest")
def rebuild_manifest_cmd(code: str = typer.Argument(...)) -> None:
    code = validate_code(code)
    from .index.manifest import rebuild_from_files

    m = rebuild_from_files(code)
    console.print(f"  ✓ {len(m.entries)} entries, topics: {sorted(m.topics.keys())}")


# -------------------------------------------------------------------
# list-tickers
# -------------------------------------------------------------------
@app.command("list-tickers")
def list_tickers() -> None:
    from .utils.paths import TICKERS_DIR

    rows: list[tuple[str, str, str, str]] = []
    if not TICKERS_DIR.exists():
        console.print("(no tickers/ dir)")
        return
    for d in sorted(TICKERS_DIR.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        try:
            m = load_meta(d.name)
            rows.append((m.code, m.name, m.market, m.sector))
        except Exception:  # noqa: BLE001
            rows.append((d.name, "(meta missing)", "", ""))
    table = Table(title=f"Tickers in repo: {len(rows)}")
    table.add_column("Code")
    table.add_column("Name")
    table.add_column("Market")
    table.add_column("Sector")
    for r in rows:
        table.add_row(*r)
    console.print(table)


# -------------------------------------------------------------------
# db
# -------------------------------------------------------------------
db_app = typer.Typer(help="Time-series DB (DuckDB) management")
app.add_typer(db_app, name="db")


@db_app.command("init")
def db_init_cmd() -> None:
    """Initialize the DuckDB store (data/timeseries.duckdb) with tables."""
    p = db_init()
    console.print(f"[green]✓[/] DB initialized at {p.relative_to(REPO_ROOT)}")


@db_app.command("status")
def db_status_cmd() -> None:
    """Coverage summary across all tickers (prices + fundamentals)."""
    df = coverage_summary()
    if df.empty:
        console.print("(no price data — run `sa refresh <code>` first)")
    else:
        table = Table(title=f"prices_daily coverage @ {now_label_jst()}  ({DB_PATH.relative_to(REPO_ROOT)})")
        for col in ["ticker", "rows", "date_min", "date_max", "last_fetched_at"]:
            table.add_column(col)
        for _, row in df.iterrows():
            table.add_row(
                str(row["ticker"]),
                str(int(row["rows"])),
                str(row["date_min"]),
                str(row["date_max"]),
                str(row["last_fetched_at"]),
            )
        console.print(table)

    # Fundamentals coverage
    try:
        from .fetchers.fundamentals import coverage_summary as fund_cov

        fdf = fund_cov()
        if not fdf.empty:
            t2 = Table(title="fundamentals_long coverage")
            for col in ["ticker", "statement", "period_type", "rows", "period_min", "period_max"]:
                t2.add_column(col)
            for _, row in fdf.iterrows():
                t2.add_row(
                    str(row["ticker"]),
                    str(row["statement"]),
                    str(row["period_type"]),
                    str(int(row["rows"])),
                    str(row["period_min"]),
                    str(row["period_max"]),
                )
            console.print(t2)
    except Exception as e:  # noqa: BLE001
        console.print(f"[yellow]·[/] fundamentals table empty or error: {e!r}")


@db_app.command("snapshot")
def db_snapshot_cmd(code: str = typer.Argument(...)) -> None:
    """Export one ticker's prices to parquet (for LFS archive / sharing)."""
    code = validate_code(code)
    out = snapshot_to_parquet(code)
    console.print(f"  ✓ snapshot → {out.relative_to(REPO_ROOT)}")


# -------------------------------------------------------------------
# chart
# -------------------------------------------------------------------
chart_app = typer.Typer(help="Render analysis charts (matplotlib, PNG output)")
app.add_typer(chart_app, name="chart")


def _parse_ma(ma: str) -> list[int]:
    if not ma:
        return [20, 60, 200]
    return [int(x.strip()) for x in ma.split(",") if x.strip()]


@chart_app.command("price")
def chart_price_cmd(
    code: str = typer.Argument(..., help="Ticker code"),
    days: int = typer.Option(365, help="Lookback window in days"),
    ma: str = typer.Option("20,60,200", help="Comma-separated MA windows"),
    out: Path | None = typer.Option(None, help="Output PNG path (default under tickers/<code>/analysis/charts/)"),
    show: bool = typer.Option(False, "--show", help="Also display interactively (no-op on headless)"),
) -> None:
    """Render price + MA + volume chart for one ticker."""
    from .analyze.charts import price_chart

    code = validate_code(code)
    try:
        path = price_chart(code, days=days, out=out, ma=_parse_ma(ma), show=show)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)
    console.print(f"[green]✓[/] saved → {path.relative_to(REPO_ROOT)}")


@chart_app.command("returns")
def chart_returns_cmd(
    codes: list[str] = typer.Argument(..., help="One or more ticker codes"),
    days: int = typer.Option(365, help="Lookback window in days"),
    no_normalize: bool = typer.Option(False, "--no-normalize", help="Plot cumulative compounded returns instead of base=100"),
    out: Path | None = typer.Option(None, help="Output PNG path"),
) -> None:
    """Render cumulative-return comparison across multiple tickers."""
    from .analyze.charts import returns_chart

    try:
        path = returns_chart(codes, days=days, normalize=not no_normalize, out=out)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)
    console.print(f"[green]✓[/] saved → {path.relative_to(REPO_ROOT)}")


@chart_app.command("corr")
def chart_corr_cmd(
    codes: list[str] = typer.Argument(..., help="Two or more ticker codes"),
    days: int = typer.Option(365, help="Lookback window in days"),
    out: Path | None = typer.Option(None, help="Output PNG path"),
) -> None:
    """Render daily-return correlation heatmap across multiple tickers."""
    from .analyze.charts import correlation_heatmap

    try:
        path = correlation_heatmap(codes, days=days, out=out)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)
    console.print(f"[green]✓[/] saved → {path.relative_to(REPO_ROOT)}")


@chart_app.command("fundamental")
def chart_fundamental_cmd(
    code: str = typer.Argument(..., help="Ticker code"),
    statement: str = typer.Option("income", help="income / balance / cashflow"),
    metric: str = typer.Option("Total Revenue", help="Metric name as stored in fundamentals_long"),
    out: Path | None = typer.Option(None, help="Output PNG path"),
) -> None:
    """Render annual + quarterly bar chart for one fundamentals metric."""
    from .analyze.charts import revenue_history_chart

    code = validate_code(code)
    try:
        path = revenue_history_chart(code, statement=statement, metric=metric, out=out)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)
    console.print(f"[green]✓[/] saved → {path.relative_to(REPO_ROOT)}")


# -------------------------------------------------------------------
# cross-ticker analytics: portfolio-snapshot / catalyst-feed /
#                        peer-compare / screen
# -------------------------------------------------------------------


def _load_watchlist_codes(name: str) -> list[tuple[str, str, str]]:
    """Return [(code, name, sector_or_role), ...] for a watchlist file."""
    wp = watchlist_path(name)
    if not wp.exists():
        raise FileNotFoundError(f"watchlist not found: {wp}")
    data = yaml.safe_load(wp.read_text(encoding="utf-8")) or {}
    out: list[tuple[str, str, str]] = []
    for t in data.get("tickers") or []:
        if isinstance(t, str):
            out.append((t, t, ""))
            continue
        code = t.get("code")
        if not code:
            continue
        out.append((
            str(code),
            t.get("name") or "",
            t.get("sector") or t.get("role") or "",
        ))
    return out


def _fmt_pct(x: float | None) -> str:
    if x is None:
        return "(n/a)"
    try:
        if x != x:  # NaN
            return "(n/a)"
    except TypeError:
        return "(n/a)"
    return f"{x * 100:+.2f}%"


def _fmt_num(x: float | None, digits: int = 2) -> str:
    if x is None:
        return "(n/a)"
    try:
        if x != x:
            return "(n/a)"
    except TypeError:
        return "(n/a)"
    return f"{x:,.{digits}f}"


@app.command("portfolio-snapshot")
def portfolio_snapshot_cmd(
    watchlist: str = typer.Option("core", help="Watchlist name in shared/watchlists/"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """One-table summary of every ticker in a watchlist (price + return + risk)."""
    from .analyze import perf as P
    from .db.timeseries import get_prices_daily

    try:
        entries = _load_watchlist_codes(watchlist)
    except FileNotFoundError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)

    as_of = now_label_jst()
    rows: list[dict] = []
    for code, name, sector in entries:
        try:
            meta = load_meta(code)
            display_name = meta.name or name
            display_sector = meta.sector or sector
        except Exception:  # noqa: BLE001
            display_name = name
            display_sector = sector
        df = get_prices_daily(code)
        if df.empty:
            rows.append({
                "code": code,
                "name": display_name,
                "sector": display_sector,
                "last_close": None,
                "last_date": None,
                "ret_1d": float("nan"),
                "ytd_return": float("nan"),
                "year_return": float("nan"),
                "vol_90d": float("nan"),
                "mdd_90d": float("nan"),
            })
            continue
        s = P.summarize(df)
        rows.append({
            "code": code,
            "name": display_name,
            "sector": display_sector,
            **s,
        })

    if as_json:
        out = {"as_of": as_of, "watchlist": watchlist, "rows": rows}
        typer.echo(json.dumps(out, ensure_ascii=False, indent=2, default=str))
        return

    table = Table(title=f"Portfolio snapshot — {watchlist} ({len(rows)})  as of {as_of}")
    for col in ["Code", "Name", "Sector", "Last", "Date",
                "1D", "YTD", "1Y", "Vol90d", "MDD90d"]:
        justify = "right" if col in {"Last", "1D", "YTD", "1Y", "Vol90d", "MDD90d"} else "left"
        table.add_column(col, justify=justify, overflow="fold")
    for r in rows:
        table.add_row(
            r["code"],
            r["name"],
            r["sector"],
            _fmt_num(r["last_close"]),
            r["last_date"] or "(n/a)",
            _fmt_pct(r["ret_1d"]),
            _fmt_pct(r["ytd_return"]),
            _fmt_pct(r["year_return"]),
            _fmt_pct(r["vol_90d"]),
            _fmt_pct(r["mdd_90d"]),
        )
    console.print(table)


@app.command("catalyst-feed")
def catalyst_feed_cmd(
    watchlist: str = typer.Option("core", help="Watchlist name in shared/watchlists/"),
    days: int = typer.Option(30, help="Lookback in days"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Time-sorted TDnet disclosures across all tickers in a watchlist."""
    from .analyze.catalysts import collect_tdnet

    try:
        entries = _load_watchlist_codes(watchlist)
    except FileNotFoundError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)

    codes = [c for c, _, _ in entries]
    rows = collect_tdnet(codes, days=days)
    as_of = now_label_jst()

    if as_json:
        out = {
            "as_of": as_of,
            "watchlist": watchlist,
            "days": days,
            "count": len(rows),
            "rows": rows,
        }
        typer.echo(json.dumps(out, ensure_ascii=False, indent=2, default=str))
        return

    if not rows:
        console.print(f"(no TDnet disclosures in last {days} days)  as of {as_of}")
        return

    table = Table(
        title=f"Catalyst feed — {watchlist} · last {days}d "
              f"({len(rows)} items)  as of {as_of}"
    )
    table.add_column("Date")
    table.add_column("Code")
    table.add_column("Company")
    table.add_column("Title", overflow="fold")
    for r in rows:
        table.add_row(r["pub_at"], r["code"], r["company"], r["title"])
    console.print(table)


_PEER_FUND_METRICS = ["Total Revenue", "Operating Income", "Net Income"]


def _latest_annual_fundamentals(code: str) -> dict:
    """Pull latest annual income statement values for the metrics we care about."""
    from .fetchers.fundamentals import get_fundamentals

    try:
        df = get_fundamentals(code, statement="income", period_type="A")
    except Exception:  # noqa: BLE001
        df = None
    out: dict = {"period_end": None, "metrics": {m: None for m in _PEER_FUND_METRICS}}
    if df is None or df.empty:
        return out
    sub = df[df["metric"].isin(_PEER_FUND_METRICS)]
    if sub.empty:
        return out
    latest = sub["period_end"].max()
    out["period_end"] = str(latest)[:10]
    last = sub[sub["period_end"] == latest]
    for m in _PEER_FUND_METRICS:
        match = last[last["metric"] == m]
        if not match.empty:
            try:
                out["metrics"][m] = float(match.iloc[0]["value"])
            except (TypeError, ValueError):
                out["metrics"][m] = None
    return out


@app.command("peer-compare")
def peer_compare_cmd(
    codes: list[str] = typer.Argument(..., help="One or more ticker codes"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Side-by-side compare of price + fundamentals across tickers.

    If only one code is given, expands to peers from meta.yaml.
    """
    from .analyze import perf as P
    from .db.timeseries import get_prices_daily

    norm = [validate_code(c) for c in codes]
    if len(norm) == 1:
        try:
            base_meta = load_meta(norm[0])
        except FileNotFoundError:
            console.print(f"[red]✗[/] meta.yaml missing for {norm[0]}")
            raise typer.Exit(2)
        peers = [p for p in (base_meta.peers or []) if p]
        norm = [norm[0]] + peers

    as_of = now_label_jst()
    rows: list[dict] = []
    for code in norm:
        try:
            meta = load_meta(code)
            name = meta.name
        except Exception:  # noqa: BLE001
            name = code
        df = get_prices_daily(code)
        price_summary = P.summarize(df) if not df.empty else {
            "last_close": None,
            "last_date": None,
            "ret_1d": float("nan"),
            "ytd_return": float("nan"),
            "year_return": float("nan"),
            "vol_90d": float("nan"),
            "mdd_90d": float("nan"),
        }
        fund = _latest_annual_fundamentals(code)
        rows.append({
            "code": code,
            "name": name,
            **price_summary,
            "fund_period_end": fund["period_end"],
            "total_revenue": fund["metrics"]["Total Revenue"],
            "operating_income": fund["metrics"]["Operating Income"],
            "net_income": fund["metrics"]["Net Income"],
        })

    if as_json:
        out = {"as_of": as_of, "codes": norm, "rows": rows}
        typer.echo(json.dumps(out, ensure_ascii=False, indent=2, default=str))
        return

    table = Table(title=f"Peer compare ({len(rows)} tickers)  as of {as_of}")
    table.add_column("Code")
    table.add_column("Name")
    table.add_column("Last", justify="right")
    table.add_column("YTD", justify="right")
    table.add_column("1Y", justify="right")
    table.add_column("Vol90d", justify="right")
    table.add_column("MDD90d", justify="right")
    table.add_column("FY end")
    table.add_column("Revenue", justify="right")
    table.add_column("OpIncome", justify="right")
    table.add_column("NetIncome", justify="right")

    def _scale(v: float | None) -> str:
        if v is None:
            return "(n/a)"
        try:
            if v != v:
                return "(n/a)"
        except TypeError:
            return "(n/a)"
        # Show in billions (JPY base). Useful for JP issuers; works for any unit.
        return f"{v / 1e9:,.1f}B"

    for r in rows:
        table.add_row(
            r["code"],
            r["name"],
            _fmt_num(r["last_close"]),
            _fmt_pct(r["ytd_return"]),
            _fmt_pct(r["year_return"]),
            _fmt_pct(r["vol_90d"]),
            _fmt_pct(r["mdd_90d"]),
            r.get("fund_period_end") or "(n/a)",
            _scale(r["total_revenue"]),
            _scale(r["operating_income"]),
            _scale(r["net_income"]),
        )
    console.print(table)


@app.command("screen")
def screen_cmd(
    watchlist: str = typer.Option("core", help="Watchlist name"),
    rule: str = typer.Option("", "--rule", help="Expression e.g. 'vol_90d > 0.30 and ytd_return < 0'"),
    preset: str = typer.Option("", "--preset", help="Named preset (high-vol, oversold, drawdown, ...)"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Screen watchlist tickers against a rule expression or preset.

    Variables: last_close, ret_1d, ytd_return, year_return, vol_90d, mdd_90d.
    """
    from .analyze import perf as P
    from .analyze.screen import PRESETS, RuleError, evaluate, resolve_preset
    from .db.timeseries import get_prices_daily

    if not rule and not preset:
        console.print(
            "[red]✗[/] supply --rule or --preset (presets: "
            + ", ".join(sorted(PRESETS)) + ")"
        )
        raise typer.Exit(2)
    if preset:
        try:
            rule = resolve_preset(preset)
        except RuleError as e:
            console.print(f"[red]✗[/] {e}")
            raise typer.Exit(2)

    try:
        entries = _load_watchlist_codes(watchlist)
    except FileNotFoundError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(2)

    as_of = now_label_jst()
    hits: list[dict] = []
    for code, name, sector in entries:
        try:
            meta = load_meta(code)
            display_name = meta.name or name
            display_sector = meta.sector or sector
        except Exception:  # noqa: BLE001
            display_name = name
            display_sector = sector
        df = get_prices_daily(code)
        if df.empty:
            continue
        s = P.summarize(df)
        try:
            passed = evaluate(rule, s)
        except RuleError as e:
            console.print(f"[red]✗[/] rule error: {e}")
            raise typer.Exit(2)
        if not passed:
            continue
        hits.append({"code": code, "name": display_name, "sector": display_sector, **s})

    if as_json:
        out = {
            "as_of": as_of,
            "watchlist": watchlist,
            "rule": rule,
            "preset": preset or None,
            "count": len(hits),
            "rows": hits,
        }
        typer.echo(json.dumps(out, ensure_ascii=False, indent=2, default=str))
        return

    title_bits = [f"Screen — {watchlist}"]
    if preset:
        title_bits.append(f"preset={preset}")
    title_bits.append(f"rule=({rule})")
    title_bits.append(f"hits={len(hits)}")
    title_bits.append(f"as of {as_of}")
    table = Table(title=" · ".join(title_bits))
    for col in ["Code", "Name", "Sector", "Last", "Date",
                "YTD", "1Y", "Vol90d", "MDD90d"]:
        justify = "right" if col in {"Last", "YTD", "1Y", "Vol90d", "MDD90d"} else "left"
        table.add_column(col, justify=justify, overflow="fold")
    if not hits:
        console.print(f"(no tickers match: {rule})  as of {as_of}")
        return
    for r in hits:
        table.add_row(
            r["code"], r["name"], r["sector"],
            _fmt_num(r["last_close"]),
            r["last_date"] or "(n/a)",
            _fmt_pct(r["ytd_return"]),
            _fmt_pct(r["year_return"]),
            _fmt_pct(r["vol_90d"]),
            _fmt_pct(r["mdd_90d"]),
        )
    console.print(table)


if __name__ == "__main__":
    app()
