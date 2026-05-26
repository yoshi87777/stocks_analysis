---
name: post-earnings
description: Generate a post-earnings review using templates/post-earnings.md. Compares actuals vs consensus, captures guidance changes, surveys management tone from the transcript, and updates the thesis.
---

# post-earnings — 決算後レビュー

## 起動条件

- "/post-earnings 7203"
- "ソニーの決算レビューを書いて"
- 決算翌日

## 動作

1. `/refresh <code>` (短信 PDF / 適時開示が新しく入っているはず)
2. `/ingest` で決算短信 / Q&A の PDF を読み込み (もし手動 DL 必要なら)
3. 関連文書を `/query-docs <code> "決算"` で取得
4. `templates/post-earnings.md` に沿って:
   - 実績 vs コンセンサス
   - セグメント別実績
   - ガイダンス変化
   - 経営トーン (Q&A から引用、確認できなければ skip)
   - 株価反応
   - テーゼ更新点
5. 元のテーゼメモがあれば diff:
   - `tickers/<code>/analysis/` から最新の `*-thesis.md` を探す
   - 「強まった論点」「弱まった論点」「新規論点」を整理
6. 保存先: `tickers/<code>/analysis/YYYY-MM-DD_post-earnings.md`
7. monitor チェック後、ユーザーに返答

## 必ず守ること

- 「市場が懸念」のような曖昧表現は禁止 (出典付きの具体的反応を書く)
- 株価反応の数値は実データから (取得日時付きで)
- 経営者発言は引用形式 + ページ番号 (transcripts に該当部があれば)
