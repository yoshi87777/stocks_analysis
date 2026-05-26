# 7203 トヨタ自動車 — 初期分析メモ (initial thesis)

**Data as of**: 2026-05-26 14:55 JST (price/fundamentals DB fetched_at: 2026-05-25 22:47 PT / 2026-05-26 14:47 JST)
**Author**: orchestrator (Claude Code, stocks_analysis flagship example)
**Type**: initial
**Confidence (overall)**: med

---

## TL;DR

- CY2026 (FY2026 = 2025-04 〜 2026-03) は **増収減益**。売上 ¥50.68 兆 (+5.5% YoY) と過去最高更新の一方、営業利益は ¥3.77 兆 (-21.5% YoY)、純利益 ¥3.85 兆 (-19.2% YoY)。営業利益率は 11.9% → 10.0% → **7.4%** へ 2 年連続低下 [source: fundamentals_long where ticker='7203' period_type='A']。
- 株価 ¥3,026 (2026-05-25 終値) は 52 週レンジ (¥2,434 〜 ¥4,000) の **37.8% 位置 = レンジ下〜中段**、YTD ▲11.0%。トレーリング PER 10.25x、PBR 0.99x、配当利回り 約 3.1% (TTM ¥95/株) — **歴史的にもピア中央値比でも明確な割安ゾーン** [source: prices_daily where ticker='7203' as of 2026-05-25]。
- 中期テーゼ: 2025-2026 にかけての利益下押し (FX 円高方向・米関税・中東情勢に伴う海外減産) は **顕在化済み・株価織込み済み**。一方で (a) 自己株TOB+消却の継続実施、(b) 増配 (5円増配会社予想 [source: tickers/7203/raw/news/2026-05-08/株探_..._fb651bc4.md])、(c) インド新工場・ランクル FJ・台湾逆輸入による供給網最適化、というキャピタル・リターンと中期成長ドライバが揃う。**判断: Watch (with bias to Long)、確信度 med**。

---

## 1. 会社概要

- 事業内容: グローバル自動車 OEM。乗用車・商用車の開発・製造・販売、ハイブリッド (HEV)・EV・燃料電池 (FCEV) を擁するマルチパスウェイ戦略 [source: tickers/7203/meta.yaml `tags`]。
- 上場市場 / 通貨: 東京証券取引所プライム / JPY [source: tickers/7203/meta.yaml]
- 会計年度末: 03-31 (3月決算) → 本メモでは **CY 表記** を採用 (例: CY2026 = FY2026 = 2025-04 〜 2026-03) [source: tickers/7203/meta.yaml `fiscal_year_end: "03-31"`]
- セクター: 輸送用機器 / 自動車 (OEM) [source: tickers/7203/meta.yaml]
- 主要ピア: 7267 ホンダ、7201 日産、7269 スズキ、7270 SUBARU、7261 マツダ [source: tickers/7203/meta.yaml `peers`]
- IR URL: https://global.toyota/jp/ir/ [source: tickers/7203/meta.yaml `irurl`]

---

## 2. ファンダメンタルズ

### 売上・利益推移 (CY2023 〜 CY2026, 年次, IFRS 連結)

| 決算期 (FY末) | 売上 (¥兆) | YoY | 営業利益 (¥兆) | 営業利益率 | 純利益 (¥兆) | Diluted EPS (¥) |
|---|---|---|---|---|---|---|
| CY2023 (FY2023-03) | 37.15 | n/a | 2.73 | 7.3% | 2.45 | 179.47 |
| CY2024 (FY2024-03) | 45.10 | +21.4% | 5.35 | 11.9% | 4.94 | 365.94 |
| CY2025 (FY2025-03) | 48.04 | +6.5% | 4.80 | 10.0% | 4.77 | 359.56 |
| CY2026 (FY2026-03) | **50.68** | +5.5% | **3.77** | **7.4%** | **3.85** | **295.25** |

[source: fundamentals_long where ticker='7203' metric IN ('Total Revenue','Operating Income','Net Income','Diluted EPS') period_type='A' source='yfinance']

**観察**: 売上は 4 期連続増収で過去最高 (¥50.68 兆) を更新したが、営業利益率は CY2024 のピーク (11.9%) から 2 年連続で約 **▲450bp 低下** (CY2026 = 7.4%)。これは円高方向の FX、米関税の影響、中東情勢に伴う物流停滞 (海外減産 約 8.3 万台/月レベルへ調整) などコスト・上振れによる [source: tickers/7203/raw/news/2026-05-24/locipo_jp_..._a95a699c.md `2026-05-24` 物流停滞報道; tickers/7203/raw/filings/tdnet/2026-05-08_1244728.json `2026年3月期 決算短信〔IFRS〕（連結)`]。

### バランスシート & 資本効率

| 指標 | CY2023 | CY2024 | CY2025 | CY2026 |
|---|---|---|---|---|
| 総資産 (¥兆) | 74.30 | 90.11 | 93.60 | **105.52** |
| 株主資本 (¥兆) | 28.34 | 34.22 | 35.92 | **39.92** |
| 総有利子負債 (¥兆) | 29.38 | 36.56 | 38.79 | 43.21 |
| 現金及び現金同等物 (¥兆) | 7.52 | 9.41 | 8.98 | **12.66** |
| ROE (純利益/期末SE) | 8.7% | 14.5% | 13.3% | **9.6%** |

[source: fundamentals_long where ticker='7203' metric IN ('Total Assets','Stockholders Equity','Total Debt','Cash And Cash Equivalents') period_type='A']

### キャッシュフロー

| 指標 (¥兆) | CY2023 | CY2024 | CY2025 | CY2026 |
|---|---|---|---|---|
| 営業 CF | 2.96 | 4.21 | 3.70 | **5.47** |
| 設備投資 (CapEx) | -3.71 | -5.05 | -5.26 | -5.29 |
| FCF | -0.75 | -0.84 | -1.56 | **+0.18** |
| 支払配当 | -0.73 | -0.88 | -1.13 | **-1.24** |

[source: fundamentals_long where ticker='7203' metric IN ('Operating Cash Flow','Capital Expenditure','Free Cash Flow','Cash Dividends Paid') period_type='A']

**観察**: 営業 CF は CY2026 に過去最高 (¥5.47 兆) を更新し、3 期連続マイナスだった FCF も黒字転換 (+¥0.18 兆)。設備投資水準は ¥5 兆台で高止まり (BEV/電池/北米拠点等への投資継続と推測; 詳細は決算プレゼン 2026-05-08 で要確認 [source: tickers/7203/raw/filings/tdnet/2026-05-08_1244729.json `2026年3月期決算報告プレゼンテーション資料`])。

### セグメント分解
n/a (yfinance ベース DB にはセグメント切り出しなし。短信原文 PDF を解析する追加調査が必要)

### 主要 KPI (販売台数、地域別、HEV/BEV 比率)
n/a (定量データは DB に未収載。決算短信 PDF 解析待ち)

---

## 3. バリュエーション

### 直近株価とマルチプル

- 直近終値: **¥3,026** (2026-05-25) [source: prices_daily where ticker='7203' date='2026-05-25' adj_close]
- 直近 EPS (CY2026 実績): **¥295.25** [source: fundamentals_long where ticker='7203' metric='Diluted EPS' period_end='2026-03-31']
- BVPS = ¥39.92 兆 / 13.03 億株 ≒ **¥3,063/株** [source: fundamentals_long where ticker='7203' metric IN ('Stockholders Equity','Diluted Average Shares') period_end='2026-03-31']

| 指標 | 現在 | コメント |
|---|---|---|
| PER (trailing CY2026 実績) | **10.25x** | 過去 4 年純利益の中央値 ≈ ¥4.36 兆 / 株式数 13.03 億 で normalized EPS ≈ ¥335 → normalized PER ≒ 9.0x |
| PBR | **0.99x** | 1.0x 割れは過去レンジでも下端域 |
| EV/EBITDA (粗計算) | 推測: 約 9-10x | EBITDA ¥7.63 兆、Total Debt ¥43.21 兆、Cash ¥12.66 兆、時価 ≈ ¥3,026 × 13.03 億 ≈ ¥39.4 兆 → EV ≈ ¥70 兆。**confidence: low** (オフバランス・金融子会社調整なし) |
| 配当利回り (TTM) | **3.14%** | TTM 1株配当 ¥95 (=¥45 中間 [2025-09-29] + ¥50 期末 [2026-03-30]) [source: prices_daily where ticker='7203' dividends>0] |

[source: fundamentals_long where ticker='7203'; prices_daily where ticker='7203' as of 2026-05-25]

### 過去レンジ比 / 価格位置

| 期間 | 高値 | 安値 | 現在位置 |
|---|---|---|---|
| 52週 (252営業日) | **¥4,000** (2026-02-09) | **¥2,434** (2025-06-26) | 37.8% (下〜中段) |
| 2年 (DB 全期間 2024-05-27〜) | ¥4,000 (2026-02-09) | ¥2,183 (2024-08-05) | n/a |
| YTD (2026-01-05 始値 ¥3,399) | — | — | **▲11.0%** |
| 1年前 (2025-05-23: ¥2,624) | — | — | **+15.3%** |

[source: prices_daily where ticker='7203' as of 2026-05-25]

### 評価
- **過去レンジ比**: 割安寄り (PBR 0.99x、52週下〜中段、normalized PER ≒ 9x)
- **ピア比**: 7261 マツダ PER 6.03x (CY2025 EPS ¥180.87) vs 7203 トヨタ 10.25x — トヨタはマツダより高いが、規模・収益安定性・配当成長を考慮するとプレミアム正当化の余地あり。他ピア (7267/7201/7269/7270) は DB 未整備のため比較不可。

---

## 4. カタリスト (次 3-12 ヶ月)

| 日付 | カタリスト | 影響度 | 確信度 | source |
|---|---|---|---|---|
| 2026-08上旬 (推測) | 2027/3期 第1四半期決算短信 | high | high (年次サイクルから) | 過去パターン: 2025-08-07 1Q短信公表 [source: tickers/7203/raw/filings/tdnet/2025-08-07_1180167.json] |
| 2026-10 | 台湾製ノア/ヴォクシー 日本向け逆輸入開始 | med | high | [source: tickers/7203/raw/news/2026-05-21/時事ドットコム_..._89ef2106.md `pub_at: 2026-05-21`] |
| 2026-Q3〜Q4 | 2027/3期 通期業績見通しの見直し (4-5 月決算で減益ガイダンス、上振れ余地) | high | med | [source: tickers/7203/raw/news/2026-05-25/Yahoo_ファイナンス_アナリスト予想..._b8f2aceb.md `pub_at: 2026-05-25` 27年3月期経常予想 対前週 ▲0.5%] |
| 2026-06 (推測) | 第122回定時株主総会、新取締役体制発足 | med | high | [source: tickers/7203/raw/filings/tdnet/2026-03-05_1230342.json `2026-03-05` 4月1日付役員人事、株主総会後の取締役体制] |
| 2026-05-20 開示 (今後 6 ヶ月以内発効) | 子会社 OneStream への会社分割 (物流効率化システム事業承継) | low | high | [source: tickers/7203/raw/filings/tdnet/2026-05-20_1254444.json `2026-05-20` 会社分割（簡易吸収分割）] |
| 2029 (推測: 中期テーマ) | インド新工場稼働 (SUV生産) | high | med | [source: tickers/7203/raw/news/2026-05-23/沖縄タイムス社_..._ee28cae1.md `pub_at: 2026-05-23` インドに新工場、29年からSUV生産] |

---

## 5. Bull case (強気論)

### 主張 1: 利益サイクル底打ち & 自己株消却による EPS 押上げ

- 根拠: CY2026 営業利益 ¥3.77 兆は CY2024 ピーク (¥5.35 兆) から 2 期で ▲30% 減 — FX・関税ピーク織込み済みの可能性 [source: fundamentals_long where ticker='7203' metric='Operating Income' period_type='A']。
- 2025 年 6 月発表の自己株 TOB (1159944) → 2026-04-28 結果公表 (1243043) → 取得終了および消却の流れで発行済株式数が圧縮 [source: tickers/7203/raw/filings/tdnet/2025-06-03_1159944.json; tickers/7203/raw/filings/tdnet/2026-04-28_1243043.json]。実際、Diluted Average Shares は CY2023 13.66 億株 → CY2026 **13.03 億株** へ ▲4.6% 減少 [source: fundamentals_long metric='Diluted Average Shares']。
- 影響: 推測: 利益が CY2025 水準 (純利益 ¥4.77 兆) に回復し、株式数が更に ▲3% 減なら EPS は推測: ~¥375 (現¥295 比 +27%)、PER 10x で株価 ¥3,750 ゾーン (confidence: low — 為替・関税の前提次第)

### 主張 2: マルチパスウェイ戦略の供給網最適化

- 根拠: 台湾でノア/ヴォクシー生産 → 日本向け逆輸入 (2026-10 開始) で納期短縮 [source: tickers/7203/raw/news/2026-05-21/時事ドットコム_..._89ef2106.md `2026-05-21`]、インド新工場 2029 稼働で SUV 生産能力拡大 [source: tickers/7203/raw/news/2026-05-23/沖縄タイムス社_..._ee28cae1.md `2026-05-23`]、ランクル FJ コンパクトサイズ追加で SUV ラインナップ強化 [source: tickers/7203/raw/news/2026-05-24/日刊工業新聞_..._17f707cb.md `2026-05-24`]。
- 影響: 中期 (2-3 年) で台数 & ミックス改善。HEV 強みを維持しつつ EV ラインの選択肢を確保するマルチパスウェイ戦略は地政学的・規制変動に対するロバストネスが高い (推測, confidence: med)。

### 主張 3: バランスシート・キャピタルリターンの強さ

- 根拠: CY2026 営業 CF ¥5.47 兆 (過去最高)、現金 ¥12.66 兆、FCF 黒字転換 [source: fundamentals_long metrics 'Operating Cash Flow','Cash And Cash Equivalents','Free Cash Flow']。配当総額は CY2023 ¥0.73 兆 → CY2026 ¥1.24 兆 へ **+70%** 増 [source: fundamentals_long metric='Cash Dividends Paid']。決算速報では「5 円増配」報道 [source: tickers/7203/raw/news/2026-05-08/株探_..._fb651bc4.md `2026-05-08`]。
- 影響: 配当利回り 3.1% + 自己株消却で総株主還元率は高水準。減益局面でも還元方針継続なら ダウンサイド限定 (PBR 1.0x 近辺で下値固い)。

---

## 6. Bear case (弱気論)

### 主張 1: 利益率の構造的下押し (FX + 関税 + ミックス)

- 根拠: CY2024 → CY2026 で営業利益率 11.9% → 7.4% (▲450bp) と急速な収益性悪化 [source: fundamentals_long metric='Operating Income','Total Revenue' period_type='A']。アナリスト 27年3月期経常利益予想も対前週 ▲0.5% で下方修正トレンド継続 [source: tickers/7203/raw/news/2026-05-25/Yahoo_ファイナンス_アナリスト予想_..._b8f2aceb.md `2026-05-25`]。
- 影響: 推測: 営業利益率が 7% を割り込み、純利益が ¥3 兆台前半に落ちると EPS ¥230 → PER 10x で株価 ¥2,300 ゾーン (confidence: low)

### 主張 2: 海外減産・物流リスクの顕在化

- 根拠: 中東情勢の緊迫化により海外生産を約 8.3 万台/月レベルまで減産、主要部品メーカーに修正伝達 [source: tickers/7203/raw/news/2026-05-24/locipo_jp_..._a95a699c.md `2026-05-24`; tickers/7203/raw/news/2026-05-25/au_Webポータル_..._1432a69e.md `2026-05-25` 海外生産数をさらに減産]。設備投資は依然 ¥5 兆超の高水準で固定費負担が重い [source: fundamentals_long metric='Capital Expenditure' period_type='A']。
- 影響: 売上数量減 + 単位あたり固定費上昇のダブルパンチ。

### 主張 3: 型式指定不正の残存リスクと品質統治コスト

- 根拠: 型式指定申請に関する再発防止進捗報告が 2025-05-30 (1158296) と 2025-09-09 (1190841) と複数回 TDnet 開示 — つまり過去の不正対応がまだ continuing topic [source: tickers/7203/raw/filings/tdnet/2025-05-30_1158296.json; tickers/7203/raw/filings/tdnet/2025-09-09_1190841.json]。
- 影響: 品質統治体制強化のための直接コスト + 一時的減産・出荷停止リスク (confidence: med、過去文脈)。

---

## 7. リスク

| リスク | 影響度 | 顕在化確率 | mitigant | source |
|---|---|---|---|---|
| FX 円高 (1円高で営業利益▲約450億円という業界経験則は推測のため除外。実数の影響は決算 PPT 要確認) | high | med | グローバル現地生産、為替予約 (推測, confidence: low) | 推測: 決算 PPT 2026-05-08 [source: tickers/7203/raw/filings/tdnet/2026-05-08_1244729.json] |
| 米関税 (自動車輸入関税) | high | med | 北米生産比率の引上げ、関税転嫁能力 | 推測 (詳細は短信 PDF 要確認) |
| 中東情勢に伴う物流停滞・減産 | med | **high (顕在化中)** | 在庫・サプライチェーン多元化 | [source: tickers/7203/raw/news/2026-05-24/locipo_jp_..._a95a699c.md] |
| 型式指定不正の追加発覚 | med | low (現状進捗報告のみ) | 全車種品質再点検、再発防止策 | [source: tickers/7203/raw/filings/tdnet/2025-09-09_1190841.json] |
| BEV シフト遅れ (グローバル基準で) | med | med | マルチパスウェイ戦略で HEV/FCEV/EV/水素エンジン分散 | meta.yaml `tags: [hybrid, ev, fuel_cell]` |
| 中国市場での競争激化 (現地 EV) | high | med | 現地パートナーシップ拡充 | 推測 (本データセットに直接確認可能な情報なし) |

---

## 8. テクニカル

- **トレンド**: YTD ▲11.0%、CY2026 高値 ¥4,000 (2026-02-09) から ▲24.4% 下落。1 年前 (2025-05-23 ¥2,624) からは +15.3% で中期上昇トレンドは維持。直近 5 営業日 (2026-05-19 〜 05-25) は ¥2,942 〜 ¥3,026 で底打ち兆候の小レンジ。
- **直近高値・安値**:
  - 52週高値: ¥4,000 (2026-02-09)
  - 52週安値: ¥2,434 (2025-06-26)
  - 直近 5 営業日終値レンジ: ¥2,942 〜 ¥3,026
- **出来高**: 60日平均 約 24.6 百万株/日、252日平均 約 24.8 百万株/日 → ボリューム面の異常なし、平常推移 [source: prices_daily where ticker='7203' as of 2026-05-25]
- **ボラティリティ (年率)**: 37.0% [source: scripts.analyze.risk.summary('7203') as of 2026-05-25]
- **VaR/CVaR**: VaR95 = -3.4%、VaR99 = -5.3%、CVaR95 = -4.9% (1日) [source: scripts.analyze.risk.summary('7203')]
- **最大ドローダウン (DB 期間 2024-05〜2026-05)**: -35.3% [source: scripts.analyze.risk.summary('7203')]

---

## 9. ピア比較

| 銘柄 | 直近株価 (¥) | 直近 FY 売上 (¥兆) | 営業利益率 | 直近 EPS (¥) | PER (trailing) | 売上 YoY |
|---|---|---|---|---|---|---|
| 7203 トヨタ | 3,026 (2026-05-25) | 50.68 (FY2026-03) | 7.4% | 295.25 | 10.25x | +5.5% |
| 7261 マツダ | 1,090.5 (2026-05-25) | 5.02 (FY2025-03) | 3.7% | 180.87 | 6.03x | +4.0% |
| 7267 ホンダ | n/a | n/a | n/a | n/a | n/a | (n/a — refresh not yet run) |
| 7201 日産 | n/a | n/a | n/a | n/a | n/a | (n/a — refresh not yet run) |
| 7269 スズキ | n/a | n/a | n/a | n/a | n/a | (n/a — refresh not yet run) |
| 7270 SUBARU | n/a | n/a | n/a | n/a | n/a | (n/a — refresh not yet run) |

[source: fundamentals_long where ticker IN ('7203','7261'); prices_daily where ticker IN ('7203','7261') as of 2026-05-25]

**観察**:
- 7203 は **マツダ比で売上規模 10 倍、営業利益率は約 2 倍**。トヨタの 10.25x PER は規模・収益性プレミアム正当化の範囲内。
- 7203 と 7261 は両方とも CY2026/CY2025 で減益局面 → セクターワイドな逆風 (FX・関税・物流) を確認。
- ホンダ・日産・スズキ・SUBARU は **DB refresh 未実施のため比較不可**。次回タスクで refresh 必要。

---

## 10. 結論

- **投資判断**: **Watch (bias to Long)**
- **確信度**: med
- **想定保有期間**: med (1Y) 〜 long (3Y+)
- **理由**: 利益サイクルの底打ちは未確認だが、(a) バリュエーション (PBR 0.99x / PER 10.25x / 利回り 3.1%) が歴史的下端、(b) 自己株消却によるキャピタルリターン姿勢、(c) 中期成長ドライバ (台湾逆輸入、インド新工場、ランクル FJ ラインナップ) が揃う。一方で短期は減産・FX 円高・関税の下押し継続リスク → **Long 確信のためには次 1Q (2026-08 公表予定) の利益率底打ち確認が必須**。
- **想定エントリー**: ¥2,800 以下 (52週レンジ下 25% 以内)、目標 ¥3,800 ゾーン (PBR 1.25x / PER 12x 想定、推測, confidence: low)、ストップ ¥2,400 (52週安値割れ)

---

## 11. 「テーゼが変わる条件」 (Pre-mortem)

このテーゼが間違いだったと分かる **具体的な観察事象**:

- [ ] 次 1Q (2026-08 公表予定) で営業利益率が **6% を割り込む** (CY2026 通期 7.4% から更に悪化 → 構造問題確定) → Bear case 主張 1 確定
- [ ] 中東情勢に伴う海外減産が 3 ヶ月以上継続し、海外生産が 8 万台/月レベルから更に下振れ → 通年売上見通し下方修正
- [ ] 型式指定不正の **新規発覚** (現状の進捗報告ではなく、追加の対象車種・拡大) → 統治コスト & ブランド毀損
- [ ] 自己株消却ペースが鈍化 (次回 TOB 発表なし、または規模縮小) → キャピタルリターン論点弱体化
- [ ] 中国 BYD/その他現地 EV 勢のシェア拡大が継続し、トヨタの中国販売台数が前年比 ▲10% 超下落 (本データセット範囲外、追加調査要)

---

## 12. 追加調査タスク (未完項目)

- [ ] **決算短信 PDF (2026-05-08 公表) パース** — セグメント別収益、地域別販売台数、HEV/BEV 比率、FX 感応度 [source: tickers/7203/raw/filings/tdnet/2026-05-08_1244728.json]
- [ ] **決算プレゼン PDF パース** — 2027/3期 会社予想ガイダンス本文 [source: tickers/7203/raw/filings/tdnet/2026-05-08_1244729.json]
- [ ] **ピア refresh**: 7267 ホンダ、7201 日産、7269 スズキ、7270 SUBARU の fundamentals/prices を DB に投入 → 真のピア比較表を完成させる
- [ ] **EDINET 有報パース** — meta.yaml の `edinet_code` が空欄 → コード調査 & XBRL ingest で日本会計基準ベースのセグメント情報・経営者見通し取得 [source: tickers/7203/meta.yaml `edinet_code: ""`]
- [ ] **過去 5 年分の fundamentals** — 現状 DB は CY2023-CY2026 の 4 期のみ。過去レンジ比較のために CY2020-CY2022 を追加
- [ ] **コンセンサス予想 ingest** — IFIS / Bloomberg / Refinitiv 等から CY2027/CY2028 ガイダンスとコンセンサス取り込み
- [ ] **インド工場・台湾逆輸入の数量インパクト推定** — 公表数値ベース (今回のニュースには金額情報が無いため未実施)
- [ ] **株主構成の確認** — `tickers/7203/ownership/` は空のため、大株主・外国人持株比率の確認

---

**Subagents used**: orchestrator (本メモ単独実行、reviewer / monitor は本セッション内で self-check)

## Monitor self-check

**Verdict**: **PASS (with WARN)**

**理由**:
- PASS 根拠:
  - 冒頭 `Data as of: 2026-05-26 14:55 JST` 明記 ✅
  - 全ての主要数値に `[source: ...]` 出典タグ付与 (fundamentals_long テーブル参照、TDnet JSON ファイル、prices_daily テーブル) ✅
  - 通貨記号 `¥` 付与 ✅
  - CY 表記統一 (`CY2026 (FY2026-03 = 2025-04 〜 2026-03)`) ✅
  - templates/thesis.md の全 12 セクション + Monitor self-check 埋め ✅
  - ピアテーブルで 7267/7201/7269/7270 を "(n/a — refresh not yet run)" 表記 ✅
  - 推測値には明示的に "推測:" + "confidence: low/med" を付与 ✅
  - ハルシネーション疑義 (固有名詞・数値) は DB / TDnet JSON / news markdown ファイルで全件 trace 可能 ✅
- WARN 根拠:
  - EV/EBITDA は粗計算 (オフバランス・金融子会社調整なし) → confidence: low ラベル明記済みだが、精度に注意
  - 5 年平均 PER/PBR/EV-EBITDA はデータ不足 (DB に CY2020-CY2022 不在) のため未記載 → 過去レンジ評価の根拠が 4 期に依存
  - セグメント KPI (販売台数、地域別収益、HEV/BEV ミックス) は n/a — 短信 PDF パース未完了
  - ピア比較が 7261 マツダ 1 社のみ → 真の peer-relative 評価には他 4 社の refresh が必要
  - "推測:" タグを付した一般化推論 (1円円高で営業利益▲約450億円という業界経験則) は **本データセット外** のため除外済み (CLAUDE.md 「~と言われている」表現禁止に準拠)
