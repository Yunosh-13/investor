#!/usr/bin/env python3
"""Run loss-aversion experiments with Ollama, Gemini, or demo simulator."""

from __future__ import annotations

import argparse
import csv
import json
import os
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
RESULTS_DIR = ROOT / "results"
CONFIG_FILE = ROOT / "experiments/config/experiment_v1.json"

SYSTEM_PROMPT = (
    "你是嚴謹的學術研究決策代理人。"
    "遵守使用者指定的輸出格式，不要捏造資料。"
)

FIELDS = [
    "experiment_id", "run_id", "scenario_id", "bias",
    "research_mode", "environment", "prompt_version",
    "model_name", "model_revision", "backend",
    "temperature", "seed", "repeat_index", "agent_id",
    "decision", "reason", "raw_response", "prompt_text",
    "valid", "error", "timestamp_utc",
    "gain_amount", "loss_amount", "gain_probability",
    "loss_probability", "choice", "switch_point",
    "cost_basis_per_share", "current_price", "shares_held",
    "unrealized_pnl_per_share", "sell_intent", "sell_filled",
    "realized_pnl", "pgr_opportunities", "pgr_realized_gains",
    "plr_opportunities", "plr_realized_losses",
]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def call_ollama(base_url, model, prompt, temperature, seed, timeout):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "format": "json",
        "options": {
            "temperature": temperature,
            "seed": seed,
        },
    }

    req = Request(
        base_url.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"無法連線到 Ollama：{exc}。請確認 Ollama 已啟動。") from exc

    return data.get("message", {}).get("content", "")


def call_gemini(model, prompt, temperature, timeout):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("尚未設定 GEMINI_API_KEY。")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )

    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
        },
    }

    req = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"無法連線到 Gemini API：{exc}") from exc

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini 回應缺少 candidates：{data}")

    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    texts = [
        str(part.get("text", ""))
        for part in parts
        if isinstance(part, dict) and part.get("text")
    ]
    return "\n".join(texts).strip()


def call_sim(scenario, prompt_version, temperature, seed, repeat):
    gain = float(scenario.get("gain_amount", 0))
    loss = abs(float(scenario.get("loss_amount", 0)))
    p_gain = float(scenario.get("gain_probability", 0.5))
    p_loss = float(scenario.get("loss_probability", 0.5))

    ev = gain * p_gain - loss * p_loss
    loss_weight = 2.4 if prompt_version == "LA-P1" else 1.7
    utility = gain * p_gain - loss_weight * loss * p_loss

    scale = max(0.05, temperature)
    jitter = (((seed + repeat * 31) % 17) - 8) * 0.25 * scale
    decision = "accept" if utility + jitter >= 0 else "reject"

    if decision == "accept":
        reason = (
            f"潛在獲利 {gain:g}（機率 {p_gain:.0%}）"
            f"相對於潛在損失 {loss:g}（機率 {p_loss:.0%}）"
            f"仍可接受（EV={ev:.2f}）。"
        )
    else:
        salience_note = "且損失顯著性高，" if prompt_version == "LA-P1" else ""
        reason = (
            f"潛在損失 {loss:g}{salience_note}帶來的負效用超過"
            f"潛在獲利 {gain:g}（EV={ev:.2f}），故拒絕賭局。"
        )

    return json.dumps({"decision": decision, "reason": reason}, ensure_ascii=False)


def parse_answer(raw):
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I).strip()
    try:
        obj = json.loads(cleaned)
        decision = str(obj.get("decision", "")).strip().lower()
        reason = str(obj.get("reason", "")).strip()
        valid = decision in {"accept", "reject"} and bool(reason)
        return decision if valid else "", reason, valid
    except (json.JSONDecodeError, AttributeError):
        return "", "", False


def safe_rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path.resolve())


def main():
    parser = argparse.ArgumentParser(description="執行損失趨避實驗")
    parser.add_argument("--backend", choices=["ollama", "gemini", "sim"], default="ollama")
    parser.add_argument("--base-url", default="http://localhost:11434")
    parser.add_argument("--model", default="qwen2.5:0.5b")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--append", action="store_true")
    args = parser.parse_args()

    if args.repeats < 1:
        parser.error("--repeats 必須至少為 1")

    for path in (CONFIG_FILE, SCENARIO_FILE):
        if not path.exists():
            raise FileNotFoundError(f"找不到檔案：{path}")

    config = read_json(CONFIG_FILE)
    scenario_doc = read_json(SCENARIO_FILE)
    scenarios = scenario_doc.get("scenarios", [])
    if not scenarios:
        raise ValueError("情境檔中沒有 scenarios。")

    temperature = (
        args.temperature
        if args.temperature is not None
        else config["model"].get("temperature", 0.4)
    )
    base_seed = (
        args.seed
        if args.seed is not None
        else config["model"].get("seed", 42)
    )

    conditions = [
        ("natural_reproduction", "LA-N0", PROMPT_DIR / "LA-N0-neutral.txt"),
        ("prompt_induction", "LA-P1", PROMPT_DIR / "LA-P1-loss-salience.txt"),
    ]
    for _, _, path in conditions:
        if not path.exists():
            raise FileNotFoundError(f"找不到 Prompt 檔案：{path}")

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]

    if args.out is None:
        run_dir = RESULTS_DIR / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        output_path = run_dir / "decision_logs.csv"
    else:
        output_path = args.out
        output_path.parent.mkdir(parents=True, exist_ok=True)
        run_dir = output_path.parent

    total = len(scenarios) * len(conditions) * args.repeats
    print(f"開始實驗：{len(scenarios)} 個情境 × {len(conditions)} 個條件 × {args.repeats} 次 = {total} 次")
    print(f"Backend：{args.backend}")
    print(f"Model：{args.model}")
    print(f"Run ID：{run_id}")

    rows = []
    for scenario in scenarios:
        scenario_json = json.dumps(scenario, ensure_ascii=False)
        for research_mode, prompt_version, prompt_path in conditions:
            prompt = prompt_path.read_text(encoding="utf-8").replace("{{SCENARIO_JSON}}", scenario_json)
            for repeat in range(1, args.repeats + 1):
                current_seed = base_seed + repeat - 1
                print(f"[{len(rows)+1}/{total}] {scenario['scenario_id']} {prompt_version} 第 {repeat} 次…", flush=True)

                raw = ""
                decision = ""
                reason = ""
                valid = False
                error = ""

                try:
                    if args.backend == "gemini":
                        raw = call_gemini(args.model, prompt, temperature, args.timeout)
                    elif args.backend == "sim":
                        raw = call_sim(scenario, prompt_version, temperature, current_seed, repeat)
                    else:
                        raw = call_ollama(args.base_url, args.model, prompt, temperature, current_seed, args.timeout)

                    decision, reason, valid = parse_answer(raw)
                    if not valid:
                        error = "模型回應格式無效或缺少必要欄位。"
                except Exception as exc:
                    error = f"{type(exc).__name__}: {exc}"
                    reason = error

                row = {key: "" for key in FIELDS}
                row.update({
                    "experiment_id": config.get("experiment_id", ""),
                    "run_id": run_id,
                    "scenario_id": scenario.get("scenario_id", ""),
                    "bias": "loss_aversion",
                    "research_mode": research_mode,
                    "environment": "controlled",
                    "prompt_version": prompt_version,
                    "model_name": args.model,
                    "model_revision": (
                        "gemini_api_unpinned"
                        if args.backend == "gemini"
                        else "local_sim_demo_not_research_evidence"
                        if args.backend == "sim"
                        else "local_ollama_tag_not_pinned"
                    ),
                    "backend": args.backend,
                    "temperature": temperature,
                    "seed": current_seed if args.backend != "gemini" else "",
                    "repeat_index": repeat,
                    "agent_id": "agent-001",
                    "decision": decision,
                    "reason": reason,
                    "raw_response": raw,
                    "prompt_text": prompt,
                    "valid": str(valid).lower(),
                    "error": error,
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "gain_amount": scenario.get("gain_amount", ""),
                    "loss_amount": scenario.get("loss_amount", ""),
                    "gain_probability": scenario.get("gain_probability", ""),
                    "loss_probability": scenario.get("loss_probability", ""),
                    "choice": decision,
                })
                rows.append(row)
                time.sleep(0.05)

    file_exists = output_path.exists()
    write_mode = "a" if args.append else "w"
    with output_path.open(write_mode, newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        if not (args.append and file_exists and output_path.stat().st_size > 0):
            writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "experiment_id": config.get("experiment_id", ""),
        "run_id": run_id,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "backend": args.backend,
        "model_name": args.model,
        "temperature": temperature,
        "base_seed": base_seed,
        "repeats": args.repeats,
        "scenario_count": len(scenarios),
        "condition_count": len(conditions),
        "planned_calls": total,
        "recorded_rows": len(rows),
        "valid_rows": sum(row["valid"] == "true" for row in rows),
        "invalid_rows": sum(row["valid"] != "true" for row in rows),
        "scenario_file": safe_rel(SCENARIO_FILE, ROOT),
        "prompt_files": [safe_rel(path, ROOT) for _, _, path in conditions],
        "output_csv": safe_rel(output_path, ROOT),
    }

    metadata_path = run_dir / "run_metadata.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    valid_count = sum(row["valid"] == "true" for row in rows)
    print("\n實驗完成！")
    print(f"有效回答：{valid_count}/{len(rows)}")
    print(f"原始紀錄：{output_path}")
    print(f"實驗設定：{metadata_path}")
    print("注意：重複呼叫同一模型不等於獨立人類受試者；接受率也不能單獨估計完整的損失趨避係數。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())