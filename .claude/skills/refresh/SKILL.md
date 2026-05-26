---
name: refresh
description: Refresh price / news / filings / TDnet disclosures for a ticker. Always tags fetched_at. News uses max_age (default 30 days). Use whenever the user wants up-to-date data before analyzing.
---

# refresh — データ更新

## 起動条件

- "/refresh 7203"
- "7203のデータを最新に"
- 分析を始める前 (常に最初に呼ぶべき)

## 動作

1. `python -m scripts.cli refresh <code>` を実行
2. デフォルト: 価格・ニュース (30日)・EDINET 開示・TDnet 適時開示 を全て更新
3. オプション:
   - `--prices-only`
   - `--news-only --max-age 14`
   - `--filings-only`
   - `--tdnet-only`
4. 各ソースのエラーは個別表示 (1つ失敗しても他は続行)
5. 完了後、`python -m scripts.cli status <code>` で鮮度サマリーを表示

## 失敗時の対処

- EDINET 403/401: `.env` に `EDINET_SUBSCRIPTION_KEY` を設定するようユーザーに案内
- J-Quants 必要時: `JQUANTS_REFRESH_TOKEN` 案内 (デフォルトは yfinance なので通常は不要)
- ネットワーク失敗: retry 後もダメなら原因を表示、ユーザーへ判断委ねる

## 並列実行

複数銘柄なら、Task tool で researcher を並列起動:

```
Task(subagent_type=researcher, prompt="refresh 7203 (prices+news+filings)")
Task(subagent_type=researcher, prompt="refresh 7267 (prices+news+filings)")
Task(subagent_type=researcher, prompt="refresh 7269 (prices+news+filings)")
```

## 出力

- 取得件数の要約
- ファイルパス (新規ダウンロード分)
- 全ファイルに `.meta.json` サイドカーが付いていることを保証
- `Data as of: YYYY-MM-DD HH:MM JST` を最後に表示
