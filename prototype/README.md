# 0050 五日瀏覽器原型

來源為 Sites 版本 ea99379。此資料夾保存當時的 HTML、CSS、JavaScript 交易與決策流程，以及 wllama 2.3.7 單執行緒瀏覽器引擎與授權。根目錄的 Streamlit app.py 仍是獨立入口。

## 本機啟動

1. 請有權限的組員從[現有展示站](https://invest-behavior-lab-0050-ccu.intacttetra4.chatgpt.site)勾選全部五群及三種偏好，確認重播共 75 筆，按「下載完整紀錄 JSON」。團隊可透過有權限的共用資料夾取得同一份檔案。行情及結果留在本機，請勿提交。
2. 在儲存庫根目錄執行 `python prototype/run.py "下載的完整紀錄.json"`，開啟 http://127.0.0.1:8765 。後續可直接執行 `python prototype/run.py`。再次指定檔案會替換本機重播資料。
3. 預設重播只讀取既有模型回答。按「開始新模擬」會在瀏覽器載入 Qwen2.5-0.5B-Instruct，首次約下載 491 MB。請依團隊核定的計畫決定是否執行新實驗。
4. 若有 Node.js 20 以上，匯入後可在根目錄執行 `node prototype/scripts/check.mjs` 核對逐筆輸入、成交、資產與指定買賣。

## 協作位置

- 畫面與樣式位於 web/index.html、web/style.css。
- 操作、進度、比較和匯出位於 web/ui.mjs。
- 人物、提示、記憶、指令驗證和撮合位於 web/engine.mjs。這是五日研究原型，暫定費稅與年齡分界仍需核定。
- run.py 只處理本機資料準備及靜態服務。正式 Python 交易引擎另依研究規格驗收。修改 GitHub 後需另行部署才會反映至 Sites。
