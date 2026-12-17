# M2：損失趨避自動實驗（本機 Ollama）

## 這一版怎麼運作

1. `experiments/scenarios/loss_aversion_mixed_gambles.json` 提供 8 個 50/50 混合賭局。
2. Runner 對每個情境套用兩種配對 Prompt：`LA-N0`（中性基準）與 `LA-P1`（損失顯著性提醒）。
3. 每個條件重複呼叫同一個本機 Ollama 模型。預設 `qwen2.5:0.5b`、temperature 0.4、seed 42 起算；每次重複使用不同 seed。
4. 模型以 JSON 回答 `decision`（accept/reject）及 `reason`。
5. 程式保留完整 Prompt、原始回答、模型名稱、條件、情境、時間戳及解析是否有效，輸出到 `results/decision_logs.csv`。
6. 再使用摘要程式計算每組有效回答數、接受數及接受率。

預設 8 情境 × 2 Prompt 條件 × 5 次重複 = 80 筆呼叫。這是軟體先導測試設定，不是正式研究的統計樣本數論證。

## 安裝與執行

先安裝並啟動 Ollama：<https://ollama.com/>。在本機終端機下載模型：

```bash
ollama pull qwen2.5:0.5b
```

確認 Ollama 正在執行，再於專案根目錄執行：

```bash
python -m pip install -r requirements.txt
python experiments/runners/run_loss_aversion.py
```

指定更多重複次數：

```bash
python experiments/runners/run_loss_aversion.py --repeats 10
```

指定輸出位置：

```bash
python experiments/runners/run_loss_aversion.py --out results/LA_run_01.csv
```

## 產生摘要

```bash
python analysis/summarize_experiments.py results/decision_logs.csv --out results/experiment_summary.csv
```

`decision_logs.csv` 是逐次原始紀錄；`experiment_summary.csv` 是分組摘要。請保留原始檔，不要只留下摘要。

## 研究解讀限制

- `LA-N0` 與 `LA-P1` 比較的是中性提示與損失顯著性提示下的反應差異；`LA-P1` 是實驗操弄，不是自然偏誤的證據。
- 這組 50/50 混合賭局可以描述接受率與初步切換區間；單靠接受率不能直接宣稱估得完整 prospect-theory 的 loss-aversion λ。
- Ollama 的模型 tag 可能更新。正式研究需記錄 Ollama 版本、模型 digest、模型檔案雜湊、硬體、temperature、seed 與執行日期。此 runner 先把 tag 寫入紀錄，revision 欄標示尚未釘選。
- 固定 seed 不保證不同硬體或推論版本得到完全相同輸出。
- 若 API 呼叫失敗，該列會保留為 `valid=false`，不會假裝成模型的拒絕決策。
- 此 M2 只處理受控損失趨避情境；尚未連接歷史 0050 資料，也不會執行處分效果交易實驗。

## 常見問題

### 無法連線到 Ollama
確認 Ollama 已啟動，並可在本機連到 `http://localhost:11434`。若 Ollama 在另一台主機，使用 `--base-url` 指定該主機 API 位址。

### 模型不存在
執行 `ollama pull qwen2.5:0.5b`，並確認 `ollama list` 能看到該模型。

### Codespaces 可以跑嗎？
Runner 預設連線到執行它的同一台機器之 `localhost:11434`。Codespaces 裡不會自動有 Ollama；初次建置建議先在自己的電腦執行。若要在 Codespaces 執行，必須另外安裝、啟動 Ollama 並下載模型，且要考量記憶體與執行時間。
