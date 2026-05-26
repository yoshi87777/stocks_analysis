---
name: pre-earnings
description: Generate a pre-earnings checklist using templates/pre-earnings.md. Pulls prior earnings, consensus, recent news, and notable KPIs for the upcoming reporting date. Use 1-7 days before earnings.
---

# pre-earnings — 決算前チェックリスト

## 起動条件

- "/pre-earnings 7203"
- "今週決算のソニーをプレ"
- カレンダーから自動 (Phase 3)

## 動作

1. `/refresh <code>` (まだなら)
2. 前回決算を `query-docs` で特定 → 実績・ガイダンスを抽出
3. 直近 90日のニュース (`--max-age 90`) を取得
4. ピア銘柄の最近の決算反応を参考に (`shared/calendars/earnings.yaml`)
5. `templates/pre-earnings.md` に沿って埋める
6. 保存先: `tickers/<code>/analysis/YYYY-MM-DD_pre-earnings-{Q}.md`
7. monitor チェック後、ユーザーに返答

## 必ず含める

- 前回サプライズ (実績 vs コンセンサス)
- 前回ガイダンス
- 直近 30-90 日でのコンセンサスリビジョン (取れれば)
- 注目セグメント / KPI
- 想定シナリオ (Beat & Raise / In-line / Miss & Cut の確率)
- 決算翌日チェック項目リスト

## データ取れない場合

- コンセンサスは無料データだと粗い (みんかぶ/kabutan スクレイプは Phase 2)
- Phase 1 では「コンセンサス: データ未取得 (confidence: low)」と明示する
