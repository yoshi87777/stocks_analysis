# 9984 ソフトバンクグループ

> 自動生成シード。詳細は会社 IR / 直近有報で確認すること。

## 基本情報 (meta.yaml より)
- コード / 上場: 9984 / 東証
- 通貨: JPY
- 会計年度末: 03-31
- セクター: 情報・通信業
- サブセクター: 投資持株 (Vision Fund / Arm)

## 事業概要 (一般知識のみ)
投資持株会社。連結ベースの事業会社というより、保有株式 (Arm、Alibaba、T-Mobile、国内通信子会社のソフトバンク株式会社、Vision Fund ポートフォリオ等) のポートフォリオ価値が企業価値の本質。Arm 上場以降は時価会計の影響で四半期損益のボラティリティが極めて大きく、PL より NAV (保有資産時価) と NAV ディスカウント率が主な評価軸。財務戦略は LTV (Loan-to-Value) を一定レンジ内に保つ運用が基本方針。

## ピア (meta.yaml より)
- 9433: KDDI
- 9434: ソフトバンク (子会社、通信事業)
- ARM: Arm Holdings (子会社、Nasdaq 上場)
- 8316: 三井住友FG (時価総額比較目的)

## 主要観点 (銘柄固有)
- NAV (Net Asset Value) と株価ディスカウント率の推移
- Arm の時価 (株価・保有持分の評価) と Arm 業績モメンタム
- Alibaba 保有株の残高・ヘッジ・売却スケジュール、T-Mobile 保有株の扱い
- Vision Fund (SVF1 / SVF2) の評価損益、未上場ポートフォリオの公正価値方針
- LTV (Loan-to-Value) ratio と手元流動性、社債・劣後債の償還スケジュール
- 自社株買い枠の有無・進捗 (ディスカウント縮小ドライバー)
- 四半期決算のボラティリティ (会計上の損益とキャッシュフローの乖離)

## 出典・要確認
- 公式 IR: https://group.softbank/ir (meta.yaml参照)
- 直近有報: `python -m scripts.cli refresh 9984 --filings-only`
- 適時開示: `python -m scripts.cli refresh 9984 --tdnet-only`
- NAV / LTV: 決算説明会資料 (四半期、IRサイト)

## このフォルダの使い方
- 価格データ: DuckDB (data/timeseries.duckdb, prices_daily)
- 開示: raw/filings/, raw/filings/tdnet/
- 分析メモ: analysis/YYYY-MM-DD_{topic}.md
- 初回データ取得: `python -m scripts.cli refresh 9984`

## TODO (人間が埋める)
- [ ] 直近Q決算ハイライト (NAV / LTV / 投資損益)
- [ ] Arm 株価と保有時価のトラッキング設定
- [ ] Vision Fund 公正価値変動の四半期推移整理
- [ ] 自社株買い枠と NAV ディスカウント縮小の関係性レビュー

--- 自動生成シード v0.1
