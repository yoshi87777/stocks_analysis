---
name: analyze-stock
description: Produce a unified-format analysis memo for a ticker using retrieved docs. Always uses templates/thesis.md, always tags as_of, always cites sources, never hallucinates. Use after /refresh has populated data.
---

# analyze-stock — 統一フォーマット分析

## 起動条件

- "/analyze-stock 7203"
- "トヨタの分析メモを作って"
- "7203のテーゼをまとめて"

## 前提

- **先に `/refresh <code>` を実行済みであること** (実行されていなければ自動で呼ぶ)
- `meta.yaml` が存在すること

## 動作

### Step 1: 状況確認
```
python -m scripts.cli status <code>
```
データ鮮度を表示。古ければ refresh 推奨。

### Step 2: 並列リサーチ (Orchestrator がいる時)

```
Task(researcher, "fetch latest filings for 7203 if not fresh")
Task(researcher, "fetch latest news (max_age=30) for 7203")
Task(researcher, "ensure peer prices fresh: 7267, 7201, 7269")
```

### Step 3: 関連文書クエリ

```
python -m scripts.cli query <code> "ファンダメンタルズ"
python -m scripts.cli query <code> "ガイダンス"
python -m scripts.cli query <code> "リスク"
```

### Step 4: 並列 analyst 起動

```
Task(analyst, "produce fundamentals section for 7203")
Task(analyst, "produce valuation section for 7203 (peers: 7267,7201,7269)")
Task(analyst, "produce catalysts section for 7203 (next 12mo)")
Task(analyst, "produce risk section for 7203")
```

### Step 5: 並列 reviewer (Bull/Bear)

```
Task(reviewer, mode=bull, "review draft of 7203 thesis")
Task(reviewer, mode=bear, "review draft of 7203 thesis")
```

### Step 6: 統合 → ファイル保存

統合した分析を `templates/thesis.md` に沿って書き、

```
tickers/<code>/analysis/YYYY-MM-DD_{topic-slug}.md
```

に保存。**過去メモは上書きしない**、新規ファイルとして作る。

### Step 7: monitor を最後に必ず起動

```
Task(monitor, "review tickers/7203/analysis/<new-file>")
```

Monitor が FAIL を返したら直す → ユーザーに返す前にもう一度。

### Step 8: ユーザーへ返答

- 分析メモのパス
- TL;DR (3-5行)
- monitor verdict (PASS / WARN)
- 使用 Subagent 履歴

## 必ず守ること

1. 冒頭に `Data as of: YYYY-MM-DD HH:MM JST` (実データの最新取得日時)
2. 全数値に出典タグ
3. CY 表記 (FY 直書き禁止)
4. 通貨記号必須
5. `templates/thesis.md` のセクション順を踏襲
6. 「retrieved docs に無い情報は書かない」

## 出力例

```markdown
# 7203 トヨタ自動車 — 分析メモ

**Data as of**: 2026-05-25 14:32 JST
**Type**: initial
**Confidence**: med

## TL;DR
- 営業利益率は CY2024Q4 で 10.6% (前年 13.0%) [source: ...]
- 北米事業のリコール影響と FX 不利要因 [source: ...]
- 中期計画では EV 比率 30% を目標 [source: ...]

## 1. 会社概要
...
```

(後略、templates/thesis.md 全項目を埋める)
