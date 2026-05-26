# stocks_analysis

日本株メインの銘柄分析システム。Claude Code Skills + Subagents で運用する、フォルダ管理ベースの分析基盤。

## なぜこれを作るか

普通のチャットで銘柄分析を頼むと、

- 時系列データを取り違える
- 古すぎるニュースを混ぜる
- 出典が曖昧
- 同じ分析でも切り口がバラバラ

これらが起きる。原因は「データの鮮度と出典がメモリに乗らないこと」「フォーマットが毎回違うこと」。

そこで:

- **銘柄ごとにフォルダ**を持ち、生データ・要約・分析メモを集約
- **Skills で統一フォーマット**化、横断的に同じ切り口で見られる
- **Subagent 並列**でリサーチ / 設計 / コード / 評価 / 監視を分担
- **全部無料データソース** (J-Quants Free, EDINET, TDnet, yfinance, Google News RSS)
- **git-lfs** で PDF・parquet を扱う

## ディレクトリ構成

```
.claude/
├── agents/          # 6 Subagent (researcher / architect / coder / reviewer / monitor / orchestrator)
├── skills/          # ユーザー or Orchestrator が叩く Skill
│   ├── new-ticker/        # フォルダ雛形生成
│   ├── refresh/           # 価格・ニュース・開示の更新
│   ├── ingest/            # PDF/HTML 取り込み + 要約 + manifest 更新
│   ├── query-docs/        # 抽象化層への問い合わせ
│   ├── analyze-stock/     # 統一フォーマット分析
│   └── update-watchlist/  # ウォッチリスト一括更新
└── commands/

scripts/             # Python 実装本体 (データ取得・整形のみ、LLM 推論は Skill 内 Claude が担う)
├── fetchers/        # prices / edinet / tdnet / news / jquants
├── ingest/          # pdf / html / transcript
├── index/           # manifest / summarize / query
├── analyze/         # risk / valuation / compare
├── db/              # DuckDB スキーマ・接続 (timeseries.py 等)
├── utils/           # schema / timezone / freshness / citation / paths / meta
└── cli.py           # `sa` コマンドのエントリ

data/                # ローカル DB 置き場 (.gitignore、`sa db init` で再構築)
└── timeseries.duckdb

config/
├── prompts/         # Skill 用プロンプトテンプレ (バージョン管理)
└── sources/         # データソース設定

tickers/
├── _template/       # 新規追加時のひな型
└── {4桁コード}/
    ├── meta.yaml          # 取引所/通貨/FY/セクター/ピア
    ├── raw/               # ← git-lfs (PDF, 画像)
    │   ├── filings/
    │   ├── transcripts/
    │   ├── news/
    │   └── ir/
    ├── prices/            # ← git-lfs (parquet)
    ├── fundamentals/
    ├── index/             # 抽象化層 (manifest.json + summaries/)
    └── analysis/          # 分析メモ (YYYY-MM-DD-{topic}.md)

shared/
├── watchlists/      # core / monitoring / pass
├── sectors/         # ピアリスト・業界 KPI
└── calendars/       # 決算・配当
```

## 思想

1. **Python は配管、Claude が分析者**
   - Python は「データを取って整える」だけ。LLM 推論はしない。
   - Skill が起動された時に Claude (このリポジトリの中で動いている) が分析する。
   - これにより「無料」で完結する (Skill 実行コストは Claude Code に内包)。

2. **全データに `as_of` を付ける**
   - ファイル名 or サイドカー JSON に取得日時。
   - 分析の冒頭に必ず "Data as of YYYY-MM-DD HH:MM JST" を表示。

3. **出典なき主張は書かない**
   - 数値・固有名詞は `[source: tickers/7203/raw/filings/...]` 付き。
   - retrieved docs にないことは書かない (詳細は `CLAUDE.md`)。

4. **時系列・通貨・会計年度の固定**
   - `meta.yaml` に exchange / currency / timezone / fiscal_year_end を明示。
   - FY 表記ではなく `CY2024Q3` で統一 (日本3月決算と米国12月決算の混同回避)。

5. **時系列は DuckDB に集約**
   - 株価などの時系列データは per-ticker parquet ではなく `data/timeseries.duckdb` 1ファイルに集約。
   - 理由: クロスティッカー SQL が高速、無料、ファイル1個で取り回しが楽。

## セットアップ

```bash
# 依存導入
just install

# 環境変数 (.env)
cp .env.example .env
# 必要に応じて EDINET_SUBSCRIPTION_KEY 等を埋める (yfinance + Google News だけなら空でOK)

# 時系列 DB の初期化 (初回のみ)
python -m scripts.cli db init

# 新規銘柄を追加
just new-ticker 7203

# データ更新
just refresh 7203
```

## 使い方 (Claude Code 内)

```
/new-ticker 7203
/refresh 7203
/analyze-stock 7203
```

各 Skill が裏で Python の `sa` CLI を呼び、Claude が retrieved context をもとに分析を組み立てる。

## データソース (全て無料)

| 種類 | ソース | 備考 |
|---|---|---|
| 日次株価 | yfinance + stooq fallback | `.T` サフィックス、split 自動調整 |
| 日次株価 (代替) | J-Quants Free | 12週遅延、バックテスト用 |
| 開示資料 | EDINET API | 有報・四半期報告書、要 Subscription Key |
| 適時開示 | TDnet (Yanoshin) | 決算短信・TOB・自社株買い |
| ニュース | Google News RSS | `--max-age` 必須 |
| マクロ | 日銀統計, FRED (無料) | Phase 2 |

## データアーキテクチャ

データを性質ごとに別ストアに置き分けている:

| データ種別 | 置き場所 | 備考 |
|---|---|---|
| 時系列 (prices / 将来的に四半期ファンダ) | DuckDB (`data/timeseries.duckdb`) | クロスティッカー SQL、`.gitignore` でローカル再構築 |
| 文書 (filings / transcripts / news / IR) | `tickers/{code}/raw/` (git-lfs) | PDF・HTML・音声などのバイナリ生データ |
| 抽象化層 (manifest / summaries) | `tickers/{code}/index/` (JSON ファイル) | 文書ルーティングと要約 |
| 個人ポジション | このリポジトリには含めない | `portfolio-tracker` リポジトリ管轄 |

時系列 DB の操作は `sa db init` / `sa db status` / `sa db snapshot <code>` の CLI subcommand 経由。

## ロードマップ

- **Phase 0**: 骨格 + 規約 + Subagent 定義 + `new-ticker` Skill + Push  ← *現在*
- **Phase 1**: 全 Skill + 12 保有銘柄フォルダ + 7203 で end-to-end
- **Phase 2**: TDnet, 決算短信 PDF 表抽出, コンセンサスデータ
- **Phase 3**: 決算説明会音声 (whisper.cpp), embeddings によるセマンティック検索, LangGraph 移行
- **Phase 4**: 米国株拡張 (SEC EDGAR), watchlist daily digest

## ライセンス

個人利用。コードは MIT 相当だが現状ライセンスファイルなし。
