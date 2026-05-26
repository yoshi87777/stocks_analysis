---
name: audit-freshness
description: Audit data freshness across all tickers (or a watchlist). Reports which tickers need a refresh based on last fetched_at. Use before analyzing or before a refresh-all batch.
---

# audit-freshness — 鮮度監査

## 起動条件

- "/audit-freshness"
- "保有銘柄のデータ鮮度を見て"
- 分析セッションの開始時

## 動作

1. `tickers/` 配下を走査 (or `shared/watchlists/core.yaml` のみ)
2. 各銘柄について以下を集計:
   - 株価最新取得日 vs 直近営業日
   - 30日以内のニュース件数
   - 180日以内の EDINET 開示件数
   - manifest 最終更新
3. しきい値:
   - 株価が3営業日以上古い → "stale"
   - ニュース 0件 → "needs refresh"
   - manifest が30日以上更新なし → "stale"
4. テーブル化して表示

## 出力例

```
| Code | Name | Prices age | News (30d) | Manifest age | Verdict |
| 7203 | トヨタ | 1d | 12 | 2d | FRESH |
| 9984 | SBG | 8d | 0 | 30d | STALE → /refresh 9984 |
```

## 監視としての位置づけ

このSkillは **monitor agent の入力にもなる**。
分析を書く前に走らせて、STALE が混ざっていれば先に refresh。
