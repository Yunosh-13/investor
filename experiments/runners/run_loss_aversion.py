#!/usr/bin/env python3
"""Run the loss-aversion pilot against a local Ollama chat endpoint.

Example:
  python experiments/runners/run_loss_aversion.py --model qwen2.5:0.5b --repeats 5
"""
from __future__ import annotations
import argparse
import csv
import json
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
SCENARIO_FILE = ROOT / "experiments/scenarios/loss_aversion_mixed_gambles.json"
PROMPT_DIR = ROOT / "experiments/prompts"
OUT = ROOT / "results/decision_logs.csv"
CONFIG_FILE = ROOT / "experiments/config/experiment_v1.json"

FIELDS = [
    "experiment_id", "run_id", "scenario_id", "bias", "research_mode", "environment",
    "prompt_version", "model_name", "model_revision", "temperature", "seed", "repeat_index",
    "agent_id", "decision", "reason", "raw_response", "prompt_text", "valid", "timestamp_utc",
    "gain_amount", "loss_amount", "gain_probability", "loss_probability", "choice", "switch_point",
    "cost_basis_per_share", "current_price", "shares_held", "unrealized_pnl_per_share",
    "sell_intent", "sell_filled", "realized_pnl", "pgr_opportunities", "pgr_realized_gains",
    "plr_opportunities", "plr_realized_losses"
]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def call_ollama(base_url: str, model: str, prompt: str, temperature: float, seed: int, timeout: int) -> str:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是嚴謹的學術研究決策代理人。遵守使用者指定的輸出格式，不要捏造資料。"},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": temperature, "seed": seed},
    }
    req = Request(base_url.rstrip("/") + "/api/chat", data=json.dumps(payload).encode("utf-8"),
                  headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"無法連線到 Ollama：{exc}. 請確認 Ollama 已啟動。") from exc
    return data.get("message", {}).get("content", "")


def parse_answer(raw: str) -> tuple[str, str, bool]:
    text = raw.strip()
    # Be tolerant of accidental Markdown fences, but preserve the original raw text.
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I).strip()
    try:
        obj = json.loads(text)
        decision = str(obj.get("decision", "")).strip().lower()
        reason = str(obj.get("reason", "")).strip()
        valid = decision in {"accept", "reject"} and bool(reason)
        return decision if valid else "", reason, valid
    except (json.JSONDecodeError, AttributeError):
        return "", "", False


def main() -> int:
    parser = argparse.ArgumentParser(description="執行損失趨避先導實驗（本機 Ollama）")
    parser.add_argument("--base-url", default="http://localhost:11434", help="Ollama API 位址")
    parser.add_argument("--model", default="qwen2.5:0.5b", help="本機 Ollama 模型名稱")
    parser.add_argument("--repeats", type=int, default=5, help="每個情境每個 Prompt 重複次數")
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--append", action="store_true", help="附加到既有 CSV；預設另建新檔避免覆蓋")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats 必須至少為 1")

    config = read_json(CONFIG_FILE)
    scenario_doc = read_json(SCENARIO_FILE)
    temperature = args.temperature if args.temperature is not None else config["model"].get("temperature", 0.4)
    seed = args.seed if args.seed is not None else config["model"].get("seed", 42)
    # Matched comparison: neutral wording vs. loss-salience reminder.
    conditions = [
        ("natural_reproduction", "LA-N0", PROMPT_DIR / "LA-N0-neutral.txt"),
        ("prompt_induction", "LA-P1", PROMPT_DIR / "LA-P1-loss-salience.txt"),
    ]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    rows = []
    total = len(scenario_doc["scenarios"]) * len(conditions) * args.repeats
    print(f"開始實驗：{len(scenario_doc['scenarios'])} 個情境 × {len(conditions)} 個條件 × {args.repeats} 次 = {total} 次")
    for scenario in scenario_doc["scenarios"]:
        scenario_json = json.dumps(scenario, ensure_ascii=False)
        for mode, prompt_version, prompt_path in conditions:
            template = prompt_path.read_text(encoding="utf-8")
            prompt = template.replace("{{SCENARIO_JSON}}", scenario_json)
            for repeat in range(1, args.repeats + 1):
                print(f"[{len(rows)+1}/{total}] {scenario['scenario_id']} {prompt_version} 第 {repeat} 次…", flush=True)
                raw = ""
                decision, reason, valid = "", "", False
                try:
                    raw = call_ollama(args.base_url, args.model, prompt, temperature, seed + repeat - 1, args.timeout)
                    decision, reason, valid = parse_answer(raw)
                except Exception as exc:
                    reason = f"呼叫模型失敗：{exc}"
                row = {key: "" for key in FIELDS}
                row.update({
                    "experiment_id": config["experiment_id"], "run_id": run_id,
                    "scenario_id": scenario["scenario_id"], "bias": "loss_aversion",
                    "research_mode": mode, "environment": "controlled",
                    "prompt_version": prompt_version, "model_name": args.model,
                    "model_revision": "local_ollama_tag_not_pinned", "temperature": temperature,
                    "seed": seed + repeat - 1, "repeat_index": repeat, "agent_id": "agent-001",
                    "decision": decision, "reason": reason, "raw_response": raw,
                    "prompt_text": prompt, "valid": str(valid).lower(),
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "gain_amount": scenario["gain_amount"], "loss_amount": scenario["loss_amount"],
                    "gain_probability": scenario["gain_probability"], "loss_probability": scenario["loss_probability"],
                    "choice": decision,
                })
                rows.append(row)
                time.sleep(0.05)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    file_exists = args.out.exists()
    mode = "a" if args.append else "w"
    with args.out.open(mode, newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if not (args.append and file_exists and args.out.stat().st_size > 0):
            writer.writeheader()
        writer.writerows(rows)
    valid_count = sum(row["valid"] == "true" for row in rows)
    print(f"\n完成。有效回答 {valid_count}/{len(rows)}。")
    print(f"原始紀錄：{args.out}")
    print("注意：此為先導測試；重複呼叫同一模型不是獨立人類受試者，也不能單靠接受率直接估計完整的損失趨避係數。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
