# 實驗資料字典（v1）

## 每筆決策紀錄 `decision_logs.csv`

| 欄位 | 型別 | 說明 |
|---|---|---|
| experiment_id | string | 實驗識別碼 |
| run_id | string | 單次執行識別碼 |
| scenario_id | string | 情境識別碼 |
| bias | string | `loss_aversion` / `disposition_effect` |
| research_mode | string | `natural_reproduction` / `prompt_induction` |
| environment | string | `controlled` / `historical_0050` |
| prompt_version | string | 實際使用的 Prompt 版本 |
| model_name / model_revision | string | 模型名稱與固定版本 |
| temperature / seed | number / integer | 生成參數；若執行環境不支援 seed，需註明 |
| repeat_index | integer | 同情境重複次數索引 |
| agent_id | string | 代理人識別碼，不應當作真人身份 |
| decision | string | 模型決策，例如 `accept`、`reject`、`buy`、`sell`、`hold` |
| reason | string | 模型理由原文或整理欄位 |
| raw_response | string | 模型完整原始輸出 |
| prompt_text | string | 完整輸入 Prompt，供重現 |
| valid | boolean | 是否通過格式與邏輯驗證 |
| timestamp_utc | string | ISO-8601 UTC 時間 |

## 損失趨避欄位

- `gain_amount`、`loss_amount`、`gain_probability`、`loss_probability`：混合賭局的條件。
- `choice`：接受或拒絕混合賭局。
- `switch_point`：若使用多個金額比例，記錄由拒絕轉為接受的區間；沒有切換點時留空，不要自行補值。

## 處分效果欄位

- `cost_basis_per_share`、`current_price`、`shares_held`：決策前持倉條件。
- `unrealized_pnl_per_share`：當前價格相對成本的未實現損益。
- `sell_intent`：是否提出賣出意圖。
- `sell_filled`、`realized_pnl`：實際成交與實現損益，必須與意圖分開。
- `pgr_opportunities`、`pgr_realized_gains`、`plr_opportunities`、`plr_realized_losses`：計算 PGR/PLR 所需的機會數與實現數。

## 缺失值規則

沒有觀測到的資料使用空值，不得用 0 代替。無法解析的模型回答保留原文並標記 `valid=false`。不得只保存成功案例。
