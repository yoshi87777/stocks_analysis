---
name: compare
description: Side-by-side peer comparison table (PER, growth, margins, YTD return). Pulls meta.yaml peers if no list provided. Use for valuation context or when deciding between similar names.
---

# compare — ピア比較

## 起動条件

- "/compare 7203 7267 7201"
- "自動車3社を横並びで"
- "ソニーをパナと比較"

## 動作

1. 引数が空なら meta.yaml の `peers` を読む
2. 各銘柄について、必要なら refresh (古ければ)
3. 共通フォーマットでテーブル化:

| 銘柄 | Last close | YTD% | 5Y vol | PER (LTM) | 売上 YoY | 営業利益率 |
|---|---|---|---|---|---|---|

4. データが取れない指標は "(n/a)" と明示。推測で埋めない。
5. 出典: `prices/daily.parquet` + `fundamentals/*.parquet` + manifest

## 出力

```markdown
# Peer compare: 7203 / 7267 / 7201 / 7269

Data as of: 2026-05-25 14:30 JST
Currency: ¥ JPY (all)

| 銘柄 | Last | YTD | Ann vol | VaR95 | MDD |
|---|---|---|---|---|---|
| 7203 トヨタ | ¥2,943 | +5.2% | 18.2% | 1.81% | -18.4% |
| ...
```

## 必ず守ること

- 全銘柄で **同じ期間** のデータを使う (起点を揃える)
- 通貨が異なるピア (米国株含む場合) は換算根拠を明示
- ファンダ指標が取れない時は (n/a) で空欄、決して捏造しない
