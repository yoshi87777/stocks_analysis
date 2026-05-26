---
name: new-ticker
description: Scaffold a new ticker folder with meta.yaml, directory skeleton, and gitkeep placeholders. Use when the user wants to start tracking a new stock.
---

# new-ticker — 新規銘柄フォルダ生成

## 起動条件

ユーザーが新しい銘柄を分析対象に追加したい時。例:
- "新しく 4063 信越化学を追加して"
- "/new-ticker 9432"

## 動作

1. ユーザーから銘柄コード (4桁の数字 or US シンボル) を受け取る
2. 名前・セクター・ピアが省略されていれば、可能なら yfinance / Wikipedia から推測 (推測した値は確認を求める)
3. `python -m scripts.cli new-ticker <code>` を実行
   - 名前等のオプションが分かっていれば `--name "..." --sector "..." --peers "X,Y,Z"` を付ける
4. 結果を表示
5. 続けて `/refresh <code>` を提案

## 引数

- `code` (必須): 4桁の数字 (例: 7203) または US シンボル (例: AAPL)
- 他は対話的に確認しながら埋める

## 出力

- `tickers/{code}/meta.yaml` (新規)
- `tickers/{code}/{raw,prices,fundamentals,...}/.gitkeep`
- 完了メッセージ

## エラー処理

- コードが既に存在 → `meta.yaml` を見せて「上書きするか?」を確認
- 不正なコード形式 → エラーを表示してユーザーに修正を求める

## 例

```
User: 6594 ニデック を追加して、ピアは 6981, 6841
Assistant:
  python -m scripts.cli new-ticker 6594 \
    --name "ニデック" \
    --sector "電気機器" \
    --peers "6981,6841"

  ✓ scaffolded tickers/6594
  次は /refresh 6594 でデータ取得をどうぞ
```
