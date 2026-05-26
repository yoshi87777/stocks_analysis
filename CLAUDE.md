# Claude 指示書 — stocks_analysis

このリポジトリで作業する Claude (Claude Code / Subagent) は、以下の規約に従うこと。

## 1. このプロジェクトの目的

日本株 (今後米国株に拡張) の分析を、フォルダ管理 + Skills 化することで:

- 時系列・通貨・会計年度の取り違えを防ぐ
- 古いニュースの混入を防ぐ
- 出典を必ず付ける
- 横断的に同じフォーマットで分析する

## 2. 守るべき絶対ルール

### 2-1. データ鮮度 (`as_of`)

- 株価・ニュース・財務データの**全ての引用に取得日時を付ける**。
- 分析メモの冒頭に必ず "**Data as of: YYYY-MM-DD HH:MM JST**" を明記。
- ファイル名規約: `news/YYYY-MM-DD/source-slug.md`、`filings/{doc_type}/YYYY-MM-DD_{doc_id}.{ext}`。
- ニュース取得時は `--max-age` を必ず指定 (デフォルト 30日)。それより古いニュースは「過去の文脈」として明示。

### 2-2. 出典 (`source`)

- **retrieved docs に書かれていないことは書かない**。一般知識からの推論は明示的に「推測:」と前置き。
- 数値・固有名詞・引用には `[source: tickers/7203/raw/filings/2025Q1.pdf#p12]` 形式で出典を付ける。
- 出典なしの数字は使わない。

### 2-3. 時系列・通貨・会計年度

- 銘柄ごとの `meta.yaml` に `exchange / currency / timezone / fiscal_year_end` が明示してある。**必ず読む**。
- FY表記 (FY2024等) は禁止。`CY2024Q3` (暦年四半期) で統一。FY が必要な場合は `FY2024 (Apr-2024 to Mar-2025)` のように期間明示。
- 異通貨を混ぜない。混ぜる場合は `(¥X / $Y @ FX YYYY-MM-DD)` のように換算根拠を明示。
- 株価は調整済み (split + dividend) を既定。未調整を使う時はラベル必須。

### 2-4. 不確実性の表明

- 推定値・古いデータ・粗いコンセンサスには `confidence: low/med/high` を付ける。
- 「分からない」「データが不足」を明示することは美徳。**埋めるな**。

### 2-5. ハルシネーション禁止

- 存在しないファイル・銘柄コード・人物・数値を生成しない。
- 不確かなら `grep` / `Read` で確認する。確認できないなら明示的に「未確認」とラベルする。

## 3. ファイル / フォルダ規約

### 3-1. 銘柄フォルダ (`tickers/{code}/`)

- `{code}` は日本株なら 4桁数字 (例: 7203)。米国株なら大文字シンボル (例: AAPL)。将来用に拡張可能な命名。
- 各銘柄フォルダには必ず `meta.yaml` を置く。
- 個人ポジション情報 (保有株数・取得単価) は**絶対にこのリポジトリに置かない**。`portfolio-tracker` リポジトリの管轄。

### 3-1.5. 時系列データ (DuckDB)

- 株価および将来的に四半期ファンダなどの時系列データは `data/timeseries.duckdb` (table: `prices_daily` 他、PK: ticker + date) に集約する。
- 取得は必ず `scripts.fetchers.*` 経由で upsert する。**直接 SQL INSERT は禁止**。
- 読み出しは `scripts.db.timeseries` モジュール (スキーマ定義もここ) を経由する。
- **DB ファイル自体はコミットしない** (`.gitignore`)。ローカルで `sa db init` により再構築する。
- 分析メモで DB の数値を引用する時は `[source: prices_daily where ticker='7203' as of YYYY-MM-DD]` のような citation を許可する。
- クロスティッカークエリは `scripts.db.timeseries.connect()` を readonly で OPEN して SQL を書く。

### 3-2. 生データ

- `raw/` 配下は git-lfs 管理。PDF / 画像 / 音声 / parquet 等。
- 取得時の URL・取得日時を `raw/{type}/{date}_{slug}.meta.json` に必ず残す。
- 容量管理: LFS 無料枠は 1GB ストレージ / 月 1GB 帯域。逼迫しそうな時は `git lfs prune` で古い四半期の生PDFを整理 (要約は別途残す)。

### 3-3. 抽象化層 (`tickers/{code}/index/`)

- `manifest.json`: トピック → 該当ファイルパス のルーティング表
- `summaries/{doc_id}.summary.json`: 文書ごとのメタ + 要約
- 全文を毎回読まない。クエリは `query-docs` Skill 経由。

### 3-4. 分析メモ (`tickers/{code}/analysis/`)

- ファイル名: `YYYY-MM-DD_{topic-slug}.md` (例: `2026-05-25_initial-thesis.md`)
- テンプレ: `templates/thesis.md` を必ず使う
- 過去メモは絶対に書き換えない。新規メモを作る (テーゼの軌跡を残すため)。

## 4. コード規約

- Python 3.11+, ruff line-length 100。
- データ取得関数は `(data, source_meta)` を返す (source_meta に取得日時・URL・パラメータ)。
- ネットワーク呼び出しには必ず timeout を設定し、retry/backoff を実装する。
- 環境変数は `.env` で管理、コードにハードコードしない。
- 個人情報・APIキー・トークンは絶対にコミットしない。

## 5. Subagent 役割分担

このリポジトリには 6 つの Subagent が定義されている (`.claude/agents/`)。複雑タスクは Orchestrator から並列起動する。

| Agent | 役割 |
|---|---|
| `orchestrator` | タスク分解、各 Agent への dispatch、結果集約 |
| `researcher` | データ取得、開示資料スクレイプ、ニュース収集、要約 |
| `architect` | スキーマ・Skill 仕様策定 |
| `coder` | Skill / Fetcher の実装 |
| `reviewer` | 分析の Bull/Bear クリティーク (Devil's Advocate) |
| `monitor` | データ鮮度・出典・整合性チェック |

並列実行は Task tool 経由。並列対象は独立した銘柄・観点に限る。

## 6. やってはいけないこと

- 個人ポジション情報 (`portfolio_current.csv` 等) をこのリポジトリにコミット
- `git push --force` を main に
- `--no-verify` でフック skip
- 古いニュース (30日超) を「最新」として扱う
- 通貨記号なしの数値
- 出典なしの引用
- 「~と言われている」「~とのこと」のような曖昧伝聞表現
- 推測を事実として書く

## 7. データ取り違え防止チェックリスト (分析メモ書く前に)

- [ ] `meta.yaml` を読んだ
- [ ] `as_of` を確認した (古ければ refresh する)
- [ ] 通貨は何か
- [ ] 会計年度の換算 (もし他社と比較する場合)
- [ ] 株価は調整済みか
- [ ] ピアリストは `shared/sectors/` 経由
- [ ] 出典の付け方は `[source: ...]`

このチェックを通らない分析は投稿しない。

## 8. 全体での `~/.claude/CLAUDE.md` との関係

このファイルはユーザーグローバル `~/.claude/CLAUDE.md` の規約を**拡張する**。グローバル側に書かれている security policy / config-agent / auto-sync の規則は全てそのまま適用される。
