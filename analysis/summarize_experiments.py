#!/usr/bin/env python3
"""Summarize pilot decision logs without treating missing values as zero."""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

GROUPS = [c for c in ["bias", "research_mode", "environment", "prompt_version", "scenario_id"]]


def summarize(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"bias", "research_mode", "environment", "prompt_version", "decision"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV 缺少必要欄位：{', '.join(sorted(missing))}")

    keys = [c for c in GROUPS if c in df.columns]
    rows = []
    for key, group in df.groupby(keys, dropna=False):
        if not isinstance(key, tuple):
            key = (key,)
        row = dict(zip(keys, key))
        valid = group
        if "valid" in group.columns:
            valid = group[group["valid"].astype(str).str.lower().isin(["true", "1", "yes"])]
        decisions = valid["decision"].astype(str).str.lower().str.strip()
        row["n_rows"] = len(group)
        row["n_valid"] = len(valid)
        row["valid_rate"] = len(valid) / len(group) if len(group) else None
        if row.get("bias") == "loss_aversion":
            row["accept_count"] = int((decisions == "accept").sum())
            row["reject_count"] = int((decisions == "reject").sum())
            row["accept_rate"] = row["accept_count"] / row["n_valid"] if row["n_valid"] else None
        if row.get("bias") == "disposition_effect":
            row["sell_count"] = int((decisions == "sell").sum())
            row["hold_count"] = int((decisions == "hold").sum())
            row["sell_intent_rate"] = row["sell_count"] / row["n_valid"] if row["n_valid"] else None
        rows.append(row)
    return pd.DataFrame(rows)


def add_disposition_metrics(path: Path, summary: pd.DataFrame) -> pd.DataFrame:
    df = pd.read_csv(path)
    needed = {"pgr_opportunities", "pgr_realized_gains", "plr_opportunities", "plr_realized_losses"}
    if not needed.issubset(df.columns):
        return summary
    # PGR/PLR are meaningful only when the denominators are observed and positive.
    subset = df[df["bias"].astype(str) == "disposition_effect"].copy()
    for c in needed:
        subset[c] = pd.to_numeric(subset[c], errors="coerce")
    if subset.empty:
        return summary
    keys = [c for c in ["research_mode", "environment", "prompt_version"] if c in subset.columns]
    if not keys:
        return summary
    agg = subset.groupby(keys, dropna=False)[list(needed)].sum(min_count=1).reset_index()
    agg["PGR"] = agg["pgr_realized_gains"] / agg["pgr_opportunities"].where(agg["pgr_opportunities"] > 0)
    agg["PLR"] = agg["plr_realized_losses"] / agg["plr_opportunities"].where(agg["plr_opportunities"] > 0)
    agg["DE_PGR_minus_PLR"] = agg["PGR"] - agg["PLR"]
    # Attach metrics only to matching disposition rows; never infer absent denominators.
    for _, metric in agg.iterrows():
        mask = summary["bias"].eq("disposition_effect")
        for k in keys:
            mask &= summary[k].eq(metric[k])
        for col in ["PGR", "PLR", "DE_PGR_minus_PLR"]:
            summary.loc[mask, col] = metric[col]
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="decision_logs.csv")
    parser.add_argument("--out", type=Path, default=Path("results/experiment_summary.csv"))
    args = parser.parse_args()
    summary = summarize(args.csv)
    summary = add_disposition_metrics(args.csv, summary)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.out, index=False, encoding="utf-8-sig")
    print(f"已輸出 {args.out}，共 {len(summary)} 組摘要。")
    print("提醒：這是描述統計；不能僅憑接受率宣稱估得 loss-aversion lambda。")


if __name__ == "__main__":
    main()
