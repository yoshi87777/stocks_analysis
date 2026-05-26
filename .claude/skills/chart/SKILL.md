---
name: chart
description: Generate visual charts (price + MA + volume, multi-ticker normalized returns, correlation heatmap, fundamental history bars) from DuckDB data. Saves PNG to tickers/{code}/analysis/charts/ and Claude reads it back for narrative interpretation. Use whenever a visual is requested or would clarify analysis.
---

# chart — チャート生成

## 起動条件

- "/chart price 7203"
- "/chart returns 7203 7261 6758 9984"
- "7203のチャート見せて"
- "ピア4社の相関を見たい"

## 4 つのサブコマンド

### 1. price chart (個別銘柄 + 移動平均 + 出来高)
```
.venv/bin/python -m scripts.cli chart price <code> [--days 365] [--ma 20,60,200] [--out FILE]
```
- 上段: adj_close 価格 + 指定 MA
- 下段: 出来高バーチャート
- デフォルト保存先: `tickers/{code}/analysis/charts/price_YYYY-MM-DD.png`

### 2. returns chart (複数銘柄の累積リターン)
```
.venv/bin/python -m scripts.cli chart returns <code1> <code2> ... [--days 365] [--no-normalize]
```
- 各銘柄を基準日 = 100 に正規化した累積リターン折線
- デフォルト保存先: `tickers/{先頭code}/analysis/charts/returns_<codes>_YYYY-MM-DD.png`

### 3. corr (相関ヒートマップ)
```
.venv/bin/python -m scripts.cli chart corr <code1> <code2> ... [--days 365]
```
- 日次リターン相関行列、heatmap
- 銘柄数は 2 以上、推奨 10 以下

### 4. fundamental (財務時系列バーチャート)
```
.venv/bin/python -m scripts.cli chart fundamental <code> [--metric "Total Revenue"] [--statement income]
```
- fundamentals_long テーブルから annual + quarterly を bar で
- メトリクス例: "Total Revenue", "Operating Income", "Net Income", "Total Assets"

## 動作

1. 該当コマンドを実行
2. PNG ファイルパスを取得
3. **Claude が `Read` で PNG を画像として読み込み**、内容を 3-5 行で解釈してユーザーに返す:
   - トレンド (上昇/下降/レンジ)
   - 主要転換点 (日付付き)
   - 移動平均との関係
   - 出来高の特異点
   - 相関なら高/低相関ペア

## 出力フォーマット

```markdown
## Chart: 7203 トヨタ自動車 (price, 365d)

![chart](tickers/7203/analysis/charts/price_2026-05-26.png)

Data as of: 2026-05-26 14:30 JST

**所感**:
- 直近30日で +5.2% (¥2,800 → ¥2,943)
- 20日 MA を上抜け、200日 MA は下値支持
- 出来高は 5/8 決算で急増、その後正常化
```

## 必ず守ること

- PNG 右下に as_of スタンプ (charts.py が自動付与)
- ファイル名に日付 (YYYY-MM-DD) を含める
- 読み込んだ画像の内容を捏造しない (見えるものだけ言及)
- 数値読み取りはチャートからではなく DB から取って併記

## 失敗時

- データなし: `python -m scripts.cli refresh <code> --prices-only` を提案
- メトリクスなし: 利用可能メトリクス一覧を提示 (`python -m scripts.cli db status` で確認可能)
- 描画エラー: 詳細をユーザーに見せて判断委ねる

## 並列実行

ピア比較で複数銘柄のチャートを同時に欲しい時は Task tool で並列起動:

```
Task(researcher, "chart price 7203")
Task(researcher, "chart price 7267")
Task(researcher, "chart price 7201")
```
