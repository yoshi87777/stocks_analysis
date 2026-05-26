# {Ticker} {Company} — 分析メモ

**Data as of**: YYYY-MM-DD HH:MM JST
**Author**: {analyst / orchestrator}
**Type**: initial / update / pre-earnings / post-earnings / pair / event-driven
**Confidence (overall)**: high / med / low

---

## TL;DR

3-5 行でテーゼの骨子。

- **論点 1**: ...
- **論点 2**: ...
- **論点 3**: ...

---

## 1. 会社概要

- 事業内容: ...
- 主要セグメント: ...
- 上場市場 / 通貨: (meta.yaml より自動)
- 会計年度末: (meta.yaml より自動)
- 主要ピア: (meta.yaml より自動)

---

## 2. ファンダメンタルズ

### 売上・利益推移 (CYYYYY-CYYYYY)

| 年度 | 売上 | 営業利益 | 営業利益率 | EPS |
|---|---|---|---|---|
| CY2024 | ... | ... | ... | ... |

[source: ...]

### セグメント分解
...

### 主要 KPI
...

---

## 3. バリュエーション

| 指標 | 現在 | 5年平均 | 5年レンジ | ピア中央値 |
|---|---|---|---|---|
| PER | ... | ... | ... | ... |
| PBR | ... | ... | ... | ... |
| EV/EBITDA | ... | ... | ... | ... |

[source: prices/, fundamentals/, peer folders]

### 評価
- 過去レンジ比: 割安 / 中立 / 割高
- ピア比: 同じく ...

---

## 4. カタリスト (次 3-12ヶ月)

| 日付 | カタリスト | 影響度 | 確信度 | source |
|---|---|---|---|---|
| 2026-MM-DD | 決算発表 | high | high | shared/calendars/earnings.yaml |
| 2026-MM-DD | 新製品発表 | med | low | press release ... |

---

## 5. Bull case (強気論)

### 主張 1: ...
- 根拠: ... [source: ...]
- 影響: 株価 ~+30% (推測, confidence: low)

### 主張 2: ...

---

## 6. Bear case (弱気論)

### 主張 1: ...
- 根拠: ... [source: ...]
- 影響: 株価 ~-25%

### 主張 2: ...

---

## 7. リスク

| リスク | 影響度 | 顕在化確率 | mitigant | source |
|---|---|---|---|---|
| 規制リスク | high | low | 多市場展開 | ... |
| FX リスク | med | high | ヘッジ会計 | ... |

---

## 8. テクニカル (任意)

- トレンド: ...
- 直近の高値・安値: ...
- 出来高: ...

---

## 9. ピア比較

| 銘柄 | PER | 売上成長 (YoY) | 営業利益率 | 株価 YTD |
|---|---|---|---|---|
| 7203 | ... | ... | ... | ... |
| 7267 | ... | ... | ... | ... |

---

## 10. 結論

- 投資判断 (自分なりの): Long / Watch / Pass
- 確信度: high / med / low
- 想定保有期間: short (3M) / med (1Y) / long (3Y+)
- ストップロス / 目標株価 (任意)

---

## 11. 「テーゼが変わる条件」 (Pre-mortem)

このテーゼが間違いだったと分かる**具体的な観察事象**:

- [ ] {例: 営業利益率が次 Q で 8% を割る}
- [ ] {例: ピア A 社が同価格帯製品をシェア奪取}
- [ ] {例: CEO が交代する}

---

## 12. 追加調査タスク (未完項目)

- [ ] {例: 直近 IR Day 資料を ingest}
- [ ] {例: 7261 マツダの同期データと比較}

---

**Subagents used**: researcher × N, analyst × M, reviewer × K, monitor
**Monitor report**: PASS / WARN / FAIL — {summary}
