# GitHub 更新與啟動步驟（繁體中文）

## A. 先備份原專案

1. 開啟你的 GitHub 儲存庫 `investor-agent-simulation`。
2. 建議先下載目前版本 ZIP，或在 GitHub 建立一個備份分支。
3. 解壓縮本次提供的更新 ZIP。確認最外層看到 `README.md`、`app.py`、`prototype/`、`experiments/` 等項目。

## B. 上傳更新檔案

1. 進入 GitHub 儲存庫首頁，確認分支是 `main`。
2. 點 **Add file → Upload files**。
3. 把解壓縮後資料夾「裡面的所有檔案與資料夾」拖曳到上傳區，不要只拖最外層資料夾的空殼。
4. 等待檔案上傳完成，往下找到 Commit changes。
5. Commit 訊息可填：`Add behavioral bias experiment framework`。
6. 點 **Commit changes**。

若 GitHub 網頁無法一次上傳整個資料夾，可使用 GitHub Desktop：Clone 儲存庫、將更新檔案複製到本機儲存庫、Commit、Push。

## C. 在 Codespaces 驗收 Python 專案

1. 回到儲存庫首頁，點綠色 **Code** → **Codespaces** → **Create codespace on main**。
2. Codespaces 開啟後，選單 **Terminal → New Terminal**。
3. 執行：

```bash
pip install -r requirements.txt
pytest -q
python analysis/summarize_experiments.py experiments/templates/decision_logs.csv
```

4. 若測試通過，代表新增的設定檔與情境檔基本格式正常。模板目前沒有實驗資料，所以分析結果不會有研究結論。
5. 啟動原本 Streamlit 首頁：

```bash
streamlit run app.py --server.address 0.0.0.0
```

6. Codespaces 會提示 8501 Port，選 **Open in Browser**。

## D. 重要：原型重播資料

原本 `prototype/` 的五日重播功能需要 `prototype/web/market.json` 和 `prototype/web/cohorts.json`。這兩個檔案是本機研究匯出資料，刻意不放在 GitHub ZIP，也不應在未確認授權／隱私前公開。若你要執行原型重播，需由研究團隊使用有權限的原始匯出檔在本機準備；不要自行建立假行情或假結果代替。

## E. 如何知道這次上傳成功

- GitHub 檔案列表看得到 `experiments/config/experiment_v1.json`。
- 看得到 `experiments/prompts/`、`experiments/scenarios/`、`analysis/`、`tests/`。
- Codespaces 的 `pytest -q` 顯示測試通過。
- Streamlit 首頁可正常開啟。這只驗證原有首頁能啟動，不代表完整研究實驗已經自動執行。
