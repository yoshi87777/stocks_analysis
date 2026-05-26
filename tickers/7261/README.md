# 7261 マツダ

> 自動生成シード。詳細は会社 IR / 直近有報で確認すること。

## 基本情報 (meta.yaml より)
- コード / 上場: 7261 / 東証
- 通貨: JPY
- 会計年度末: 03-31
- セクター: 輸送用機器
- サブセクター: 自動車 (OEM, 中型)

## 事業概要 (一般知識のみ)
中型の自動車 OEM。乗用車中心で SUV (CX シリーズ) のラインアップが収益柱。北米市場への依存度が相対的に高く、為替・米国景気感応度が大きい。内燃機関 (SKYACTIV) と魂動デザインで差別化を図り、ロータリーをレンジエクステンダーとして再活用するなど独自性を維持。トヨタとの資本業務提携 (米国合弁工場 MTM 含む) を通じた電動化・スケール補完が継続論点。

## ピア (meta.yaml より)
- 7203: トヨタ
- 7267: ホンダ
- 7201: 日産
- 7269: スズキ
- 7270: SUBARU

## 主要観点 (銘柄固有)
- 北米販売台数とシェア (米国・カナダ・メキシコ)、ディーラー在庫日数
- 新車 ASP (平均販売単価) とインセンティブ水準
- CX シリーズ (特に CX-5 / CX-50 / CX-90) への依存度とモデルミックス
- 為替感応度 (USD/JPY、特に北米偏重ゆえ感応度大)
- 米国 MTM (Mazda Toyota Manufacturing) の稼働状況
- トヨタ・レクサスとの位置取り (中型プレミアム志向と価格帯の重複/差別化)
- 電動化遅れリスクと自社・他社プラットフォーム活用方針

## 出典・要確認
- 公式 IR: https://www.mazda.com/ja/investors/ (meta.yaml参照)
- 直近有報: `python -m scripts.cli refresh 7261 --filings-only`
- 適時開示: `python -m scripts.cli refresh 7261 --tdnet-only`
- 月次販売台数: マツダ公式リリース / 業界紙

## このフォルダの使い方
- 価格データ: DuckDB (data/timeseries.duckdb, prices_daily)
- 開示: raw/filings/, raw/filings/tdnet/
- 分析メモ: analysis/YYYY-MM-DD_{topic}.md
- 初回データ取得: `python -m scripts.cli refresh 7261`

## TODO (人間が埋める)
- [ ] 直近Q決算ハイライト
- [ ] 北米シェア推移と新車 ASP のトレンド整理
- [ ] CX-90 / Large Product Group の貢献度確認
- [ ] 為替前提・感応度と業績ガイダンスの整合性チェック

--- 自動生成シード v0.1
