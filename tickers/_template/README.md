# `_template/`

新規銘柄を追加する時のひな型。**直接データを入れない**。

- `meta.yaml`: ベーススキーマ (`scripts/utils/schema.py:TickerMeta`)
- `raw/`: git-lfs 管理。生 PDF/画像はここ
- 価格データ: `data/timeseries.duckdb` (table: `prices_daily`) に集約 (per-ticker parquet ではない)
- `fundamentals/`: parquet (LFS) — 将来 DuckDB 化予定
- `index/`: 抽象化層 — manifest + 文書要約
- `analysis/`: 分析メモ (`YYYY-MM-DD_{topic-slug}.md`)

新規追加:

```bash
just new-ticker 4063
# または
python -m scripts.cli new-ticker 4063 --name "信越化学工業" --sector 化学 --peers "4004,4188"
```

初回データ取得:

```bash
python -m scripts.cli db init  # 初回のみ (時系列 DB の初期化)
```
