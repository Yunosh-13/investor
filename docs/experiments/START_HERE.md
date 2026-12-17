# 研究實驗模組：從這裡開始

這個資料夾是研究實驗的第一版可重現設計資產，**不是已完成的自動化實驗平台**。原有 0050 五日瀏覽器原型保留在 `prototype/`。

## 目前已加入

1. `experiments/config/experiment_v1.json`：固定模型與實驗條件的設定草案。
2. `experiments/scenarios/`：損失趨避混合賭局、處分效果配對持倉情境。
3. `experiments/prompts/`：中性基準與提示誘發版本。誘發 Prompt 是操弄條件，不應當作自然行為證據。
4. `experiments/templates/`：逐筆決策與持倉紀錄 CSV 欄位。
5. `analysis/summarize_experiments.py`：讀取決策 CSV，產生描述統計摘要。
6. `tests/`：檢查情境配對與設定檔。

## 實驗設計注意事項

### 損失趨避

使用相同機率的混合賭局，逐步改變潛在損失相對於潛在獲利的大小。先報告接受率與切換區間。接受率差異不能直接當成損失趨避係數 λ；若要估 λ，必須事先指定價值函數、機率權重與參數估計方法，並檢查識別性。

### 處分效果

同一配對內保持成本、持股數、現金及價格變動絕對幅度一致，只改變現價位於成本之上或之下。先分析賣出意圖；若有下一交易日成交資料，再另分析實際賣出。正式 PGR/PLR 必須有明確的可實現獲利／虧損機會分母，不能只用賣出次數代替。

### 自然重現 vs Prompt 誘發

- `natural_reproduction`：只使用中性基準 Prompt，觀察模型自發選擇。
- `prompt_induction`：使用對應的注意力提醒 Prompt，測試行為是否可被提示改變。
- 不可將 Prompt 明確要求模型「獲利就賣、虧損就抱」的結果稱為自然重現。

## 執行摘要分析

安裝 pandas 後，在專案根目錄執行：

```bash
python analysis/summarize_experiments.py experiments/templates/decision_logs.csv
```

目前模板只有欄位標題，因此摘要列會是空資料；請複製模板並填入真實實驗紀錄後再分析。

## 下一步開發順序

1. 確認模型與 Prompt 版本固定，並完成模型輸出 JSON 格式驗證。
2. 將情境檔逐筆送入同一模型，依 `repeat_index` 重複執行並保存完整輸入與原始輸出。
3. 先完成 controlled 環境的兩種偏誤，再串接 historical 0050。
4. historical 0050 必須使用當時可得資訊、交易日曆、價格調整、費用稅負與無前視偏誤規則。
5. 完成先導測試後，依變異程度與研究問題進行正式樣本數／統計方法規劃。

## 原型資料注意

`prototype/web/market.json` 與 `prototype/web/cohorts.json` 是本機研究匯出資料，仍依 `.gitignore` 排除，不要把私人或未授權資料推上 GitHub。原型網站需要這兩份檔案才可重播；新加入的實驗設計檔不會自動補出它們。
