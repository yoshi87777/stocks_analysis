---
name: ingest
description: Ingest a local PDF/HTML file (e.g. an IR Day deck the user downloaded manually) into a ticker's raw/ folder. Extracts text, updates manifest, and produces a short summary.
---

# ingest — 手動ファイルの取り込み

## 起動条件

- "/ingest 7203 ~/Downloads/toyota_strategy.pdf"
- "このPDFを9984のフォルダに入れて"

## 動作

1. `python -m scripts.cli ingest <code> <file> --doc-type {filings|transcripts|news|ir|press_releases}` を実行
2. ファイルが `tickers/{code}/raw/{doc_type}/` にコピーされる
3. PDF の場合: テキスト抽出 + 表抽出 → `*.extracted.md` を生成
4. サイドカー `*.meta.json` を作成 (fetched_at, sha256, sizes)
5. manifest を再構築 (`rebuild_from_files`)
6. **Claude (あなた) が抽出された text を読んで、200-500 字の要約 + topic tags を生成し**、`tickers/{code}/index/summaries/{doc_id}.summary.json` に保存

## ヒューマンインザループ

- doc_type が分からないとき: ユーザーに「filings? ir? transcripts?」と確認
- ファイル名が日付不明 → ユーザーに公開日を確認 (manifest の pub_date を埋めるため)

## 要約フォーマット (Claude が書く)

`tickers/{code}/index/summaries/{stem}.summary.json`:

```json
{
  "doc_id": "{stem}",
  "path": "tickers/7203/raw/ir/2026-04-15_strategy.pdf",
  "doc_type": "ir",
  "title": "中期経営計画 2026-2030",
  "pub_date": "2026-04-15",
  "fetched_at": "2026-05-25T14:30:00+09:00",
  "summary": "...(200-500字)...",
  "topics": ["strategy", "ev", "earnings"],
  "key_figures": {
    "ev_target_2030": "30% of sales",
    "capex_total_2026_2030": "¥10T"
  },
  "quotes": [
    "「2030年までに...」(p.12)",
    "..."
  ]
}
```

## 出力

- 取り込み済みファイルパス
- 要約 (Claude が書いた)
- manifest 更新後のエントリ数
- 該当 topic タグ

## 禁止

- 抽出失敗を黙ってスキップ → 必ずエラー表示
- 要約をハルシネートする → 抽出 text にない情報を書かない
