"""Chart module — matplotlib + japanize-matplotlib only.

Renders PNGs from DuckDB (prices_daily, fundamentals_long). No network calls.
All figures stamped with `as_of` (YYYY-MM-DD JST) in the bottom-right corner.

Public API
----------
- price_chart(code, ...)               → price + MA + volume subplot
- returns_chart(codes, ...)            → multi-ticker cumulative returns
- correlation_heatmap(codes, ...)      → daily-return correlation matrix
- revenue_history_chart(code, ...)     → annual + quarterly metric bars
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless backend — no GUI required

try:
    import japanize_matplotlib  # noqa: F401  — registers Japanese fonts on import
except ModuleNotFoundError:
    # japanize-matplotlib still uses distutils, removed in Py3.12+.
    # If it's missing, we still proceed; Japanese chars may render as boxes.
    pass

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..db.timeseries import connect, get_prices_daily
from ..utils.paths import analysis_dir, validate_code
from ..utils.timezone import now_jst

DPI = 110


# ---------------------------------------------------------------- helpers


def _charts_dir(code: str) -> Path:
    d = analysis_dir(code) / "charts"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _as_of_label() -> str:
    return now_jst().strftime("%Y-%m-%d JST")


def _stamp_as_of(fig: plt.Figure) -> None:
    fig.text(
        0.995,
        0.005,
        f"as_of {_as_of_label()}",
        ha="right",
        va="bottom",
        fontsize=8,
        color="#666666",
    )


def _load_prices_window(code: str, days: int) -> pd.DataFrame:
    df = get_prices_daily(code)
    if df.empty:
        raise FileNotFoundError(
            f"No prices for {code} in DuckDB. Run `sa refresh {code} --prices-only` first."
        )
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    if days and days > 0:
        cutoff = df["date"].max() - pd.Timedelta(days=days)
        df = df[df["date"] >= cutoff]
    if df.empty:
        raise ValueError(f"No price rows for {code} within last {days} days.")
    return df


def _save(fig: plt.Figure, out: Path, *, show: bool = False) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    if show:
        plt.show()
    plt.close(fig)
    return out


# ---------------------------------------------------------------- price chart


def price_chart(
    code: str,
    *,
    days: int = 365,
    out: Path | None = None,
    ma: list[int] | None = None,
    show: bool = False,
) -> Path:
    """銘柄の価格チャート + 移動平均 + 出来高サブプロット.

    Returns: 保存先 PNG。デフォルト
        tickers/{code}/analysis/charts/price_YYYY-MM-DD.png
    """
    code = validate_code(code)
    ma = list(ma) if ma is not None else [20, 60, 200]

    df = _load_prices_window(code, days)
    if "close" not in df.columns:
        raise ValueError(f"prices_daily for {code} missing 'close' column")

    last_date = df["date"].max().date()
    out = out or (_charts_dir(code) / f"price_{last_date.isoformat()}.png")

    fig, (ax_p, ax_v) = plt.subplots(
        2,
        1,
        figsize=(12, 7),
        sharex=True,
        gridspec_kw={"height_ratios": [3, 1], "hspace": 0.05},
    )

    ax_p.plot(df["date"], df["close"], label="終値", color="#1f77b4", linewidth=1.4)

    # Compute MAs on a longer underlying series so windows don't go NaN at the
    # left edge of the window. We use the full series, then clip to the window.
    full = get_prices_daily(code).copy()
    full["date"] = pd.to_datetime(full["date"])
    full = full.sort_values("date")
    palette = ["#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
    for i, w in enumerate(ma):
        if w <= 0:
            continue
        ma_series = full["close"].rolling(window=w, min_periods=max(1, w // 2)).mean()
        clipped = pd.DataFrame({"date": full["date"], "ma": ma_series})
        clipped = clipped[clipped["date"] >= df["date"].min()]
        ax_p.plot(
            clipped["date"],
            clipped["ma"],
            label=f"MA{w}",
            color=palette[i % len(palette)],
            linewidth=1.0,
            alpha=0.9,
        )

    ax_p.set_title(f"{code} 価格チャート (直近 {days} 日)")
    ax_p.set_ylabel("価格")
    ax_p.grid(True, alpha=0.3)
    ax_p.legend(loc="upper left", fontsize=9)

    if "volume" in df.columns:
        ax_v.bar(df["date"], df["volume"].fillna(0), color="#888888", width=1.0)
    ax_v.set_ylabel("出来高")
    ax_v.set_xlabel("日付")
    ax_v.grid(True, alpha=0.3)

    fig.autofmt_xdate()
    _stamp_as_of(fig)
    return _save(fig, out, show=show)


# ---------------------------------------------------------------- returns chart


def _build_close_panel(codes: list[str], days: int) -> pd.DataFrame:
    """Return a wide DataFrame of close prices, index=date, columns=ticker."""
    series: dict[str, pd.Series] = {}
    for c in codes:
        c = validate_code(c)
        df = _load_prices_window(c, days)
        s = df.set_index(pd.to_datetime(df["date"]))["close"].astype(float)
        series[c] = s
    panel = pd.DataFrame(series).sort_index()
    panel = panel.dropna(how="all")
    if panel.empty:
        raise ValueError(f"No overlapping price data for {codes}")
    return panel


def returns_chart(
    codes: list[str],
    *,
    days: int = 365,
    normalize: bool = True,
    out: Path | None = None,
) -> Path:
    """複数銘柄の累積リターン折線 (基準日=100 で正規化)."""
    if not codes:
        raise ValueError("returns_chart requires at least one ticker code")
    codes = [validate_code(c) for c in codes]

    panel = _build_close_panel(codes, days)
    # Forward-fill so different listing histories still line up, then drop
    # leading rows where any ticker is still NaN.
    panel = panel.ffill().dropna(how="any")
    if panel.empty:
        raise ValueError("No overlapping price rows across requested tickers")

    if normalize:
        base = panel.iloc[0]
        norm = panel.divide(base) * 100.0
        ylabel = "指数化リターン (基準日=100)"
    else:
        norm = panel.pct_change().fillna(0).add(1).cumprod() * 100.0
        ylabel = "累積リターン (基準=100)"

    last_date = panel.index.max().date()
    if out is None:
        first = codes[0]
        out = _charts_dir(first) / f"returns_{'_'.join(codes)}_{last_date.isoformat()}.png"

    fig, ax = plt.subplots(figsize=(12, 6))
    for c in codes:
        ax.plot(norm.index, norm[c], label=c, linewidth=1.4)
    ax.axhline(100.0, color="#888888", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.set_title(f"累積リターン 比較 (直近 {days} 日, 基準=100)")
    ax.set_xlabel("日付")
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="best", fontsize=9, ncol=min(len(codes), 4))
    fig.autofmt_xdate()
    _stamp_as_of(fig)
    return _save(fig, out)


# ---------------------------------------------------------------- correlation


def correlation_heatmap(
    codes: list[str],
    *,
    days: int = 365,
    out: Path | None = None,
) -> Path:
    """日次リターン相関行列のヒートマップ."""
    if not codes or len(codes) < 2:
        raise ValueError("correlation_heatmap requires at least 2 tickers")
    codes = [validate_code(c) for c in codes]

    panel = _build_close_panel(codes, days).ffill().dropna(how="any")
    if panel.empty or len(panel) < 3:
        raise ValueError("Not enough overlapping rows to compute correlation")
    rets = panel.pct_change().dropna(how="any")
    if rets.empty:
        raise ValueError("Could not compute daily returns from price panel")
    corr = rets.corr()

    last_date = panel.index.max().date()
    if out is None:
        out = _charts_dir(codes[0]) / f"corr_{'_'.join(codes)}_{last_date.isoformat()}.png"

    n = len(codes)
    fig, ax = plt.subplots(figsize=(max(6, 0.7 * n + 3), max(5, 0.7 * n + 2)))
    im = ax.imshow(corr.values, vmin=-1, vmax=1, cmap="RdBu_r", aspect="auto")
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(corr.columns, rotation=45, ha="right")
    ax.set_yticklabels(corr.index)
    for i in range(n):
        for j in range(n):
            ax.text(
                j,
                i,
                f"{corr.values[i, j]:.2f}",
                ha="center",
                va="center",
                color="black" if abs(corr.values[i, j]) < 0.6 else "white",
                fontsize=9,
            )
    ax.set_title(f"日次リターン相関 (直近 {days} 日)")
    fig.colorbar(im, ax=ax, shrink=0.85, label="相関係数")
    _stamp_as_of(fig)
    return _save(fig, out)


# ---------------------------------------------------------------- fundamentals


def _load_fundamental_series(code: str, statement: str, metric: str) -> pd.DataFrame:
    sql = """
        SELECT period_end, period_type, value, unit
        FROM fundamentals_long
        WHERE ticker = ?
          AND statement = ?
          AND metric = ?
        ORDER BY period_end
    """
    with connect(readonly=True) as c:
        df = c.execute(sql, [code, statement, metric]).fetchdf()
    return df


def revenue_history_chart(
    code: str,
    *,
    statement: str = "income",
    metric: str = "Total Revenue",
    out: Path | None = None,
) -> Path:
    """fundamentals_long から annual + quarterly の特定 metric を時系列で棒グラフ表示."""
    code = validate_code(code)
    df = _load_fundamental_series(code, statement, metric)
    if df.empty:
        raise FileNotFoundError(
            f"No fundamentals rows for ticker={code} statement={statement!r} "
            f"metric={metric!r}. Run `sa refresh {code} --fundamentals-only`."
        )

    df["period_end"] = pd.to_datetime(df["period_end"])
    annual = df[df["period_type"] == "A"].sort_values("period_end")
    quarterly = df[df["period_type"] == "Q"].sort_values("period_end")

    unit = ""
    for u in df["unit"]:
        if isinstance(u, str) and u:
            unit = u
            break

    # Scale large monetary values into 兆/億 for readability.
    sample_vals = df["value"].dropna().abs()
    scale = 1.0
    scale_label = unit
    if not sample_vals.empty:
        m = float(sample_vals.max())
        if m >= 1e12:
            scale = 1e12
            scale_label = f"兆 {unit}".strip()
        elif m >= 1e8:
            scale = 1e8
            scale_label = f"億 {unit}".strip()
        elif m >= 1e6:
            scale = 1e6
            scale_label = f"百万 {unit}".strip()

    last_period = df["period_end"].max().date()
    if out is None:
        safe_metric = metric.replace(" ", "_").replace("/", "_")
        out = _charts_dir(code) / f"fundamental_{statement}_{safe_metric}_{last_period.isoformat()}.png"

    has_a = not annual.empty
    has_q = not quarterly.empty
    nrows = (1 if has_a else 0) + (1 if has_q else 0)
    if nrows == 0:
        raise ValueError(f"No annual or quarterly rows for {metric} ({code})")
    fig, axes = plt.subplots(nrows, 1, figsize=(11, 3.2 * nrows + 1.5))
    if nrows == 1:
        axes = [axes]
    ax_iter = iter(axes)

    if has_a:
        ax = next(ax_iter)
        years = annual["period_end"].dt.strftime("%Y-%m")
        vals = annual["value"].astype(float) / scale
        ax.bar(years, vals, color="#1f77b4", edgecolor="white")
        for x, y in zip(years, vals):
            ax.text(x, y, f"{y:,.2f}", ha="center", va="bottom", fontsize=8)
        ax.set_title(f"{code} — {metric} (年次, {statement})")
        ax.set_ylabel(scale_label or "value")
        ax.grid(True, alpha=0.3, axis="y")

    if has_q:
        ax = next(ax_iter)
        qlabels = quarterly["period_end"].dt.strftime("%Y-%m")
        vals = quarterly["value"].astype(float) / scale
        ax.bar(qlabels, vals, color="#ff7f0e", edgecolor="white")
        for x, y in zip(qlabels, vals):
            ax.text(x, y, f"{y:,.2f}", ha="center", va="bottom", fontsize=8)
        ax.set_title(f"{code} — {metric} (四半期, {statement})")
        ax.set_ylabel(scale_label or "value")
        ax.set_xlabel("期末")
        ax.grid(True, alpha=0.3, axis="y")
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right")

    fig.tight_layout()
    _stamp_as_of(fig)
    return _save(fig, out)
