---
name: query-docs
description: Query a ticker's abstraction layer (manifest + summaries) for documents relevant to a question. Returns ranked paths and summaries, NOT the full doc bodies. Use as the entry point before reading any source PDF/text.
---

# query-docs — 抽象化層への問い合わせ

## 起動条件

- "/query-docs 7203 直近のEV戦略"
- "9984 の自社株買い履歴を引きたい"
- 分析する前に「どの文書を読むべきか」を判断したい時

## 動作

1. `python -m scripts.cli query <code> "<question>"` を実行
2. ランク付きで関連ファイルパスを返す (topic 一致 + タイトル一致 + パス一致でスコア)
3. 上位 5-10 件について `index/summaries/*.summary.json` があれば要約を表示
4. ない場合は、Claude が `Read` で extract された text を読み、簡易要約を生成

## 使い方の指針

- **このSkillは「どの文書を読めば答えが出るか」を返す**。実際の本文は別途 Read する
- 全文を一度に読まないこと (context を食い潰す)
- 5件以上ヒットしたら、最も新しい1-3件のみ深く読み、残りは要約のみ参考に

## 出力

```markdown
# Query: "直近のEV戦略" on 7203

3 relevant docs found:

1. [score 5] `tickers/7203/raw/ir/2026-04-15_strategy.pdf` (pub: 2026-04-15)
   summary: "...EV比率を2030年までに30%へ..."
   topics: strategy, ev, capex

2. [score 4] `tickers/7203/raw/transcripts/2025Q4_qa.md` (pub: 2025-05-12)
   summary: "...CEO発言: EV戦略の進捗..."
   topics: earnings, ev

3. [score 3] `tickers/7203/raw/news/2026-04-16/...md`
   summary: "...日経記事..."
   topics: news, ev
```

## 拡張 (Phase 3)

- embeddings によるセマンティック検索 (sentence-transformers ローカル)
- query → 該当ページ番号まで返す
