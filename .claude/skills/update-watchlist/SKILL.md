---
name: update-watchlist
description: Refresh data for every ticker in a watchlist (shared/watchlists/{name}.yaml). Use for daily / weekly batch refresh of holdings or watchlist.
---

# update-watchlist — ウォッチリスト一括更新

## 起動条件

- "/update-watchlist"
- "保有銘柄全部更新して"
- "core ウォッチリスト一括 refresh"

## 動作

1. デフォルト watchlist は `shared/watchlists/core.yaml`
2. `python -m scripts.cli refresh-all --watchlist core` を実行
3. 各銘柄を順次更新 (researcher を並列起動するなら Task tool で 3-5 銘柄並行)
4. 終了後にダイジェストを表示:
   - 各銘柄の最新終値 + 取得日
   - 新規ニュース件数 (30日以内)
   - 新規 EDINET 開示件数 (180日以内)
   - 新規 TDnet 件数

## 並列化

13銘柄を逐次でやると遅い。Task tool で並列:

```
Task × 5 (1st wave: 1306, 2558, 2559, 4004, 4203)
Task × 5 (2nd wave: 6503, 6758, 6954, 6981, 7203)
Task × 3 (3rd wave: 7261, 9984, ...)
```

各 Task は `python -m scripts.cli refresh <code>` を実行するだけ。

## 出力

最後にダイジェストテーブル:

```
| Code | Name | Last close | News (30d) | New filings | Last refresh |
| 1306 | NEXT FUNDS TOPIX連動型 | ¥2,xxx | 3 | 0 | 2026-05-25 14:30 JST |
| ... |
```

## 注意

- ETF (`asset_class=ETF`) では EDINET/TDnet が空になる場合あり (運用会社開示は別の流れ)。エラーではなく「該当なし」表示
- 個別株分析と ETF の出力は分ける
