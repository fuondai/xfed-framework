from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from typing import Any
import csv
import json

import torch


def prepare_run_dir(base: str | Path, run_name: str) -> Path:
    root = Path(base)
    run_dir = root / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def save_round_model(run_dir: str | Path, round_index: int, state: "OrderedDict[str, torch.Tensor]") -> Path:
    models_dir = Path(run_dir) / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    path = models_dir / f"round_{round_index:04d}.pt"
    torch.save(state, path)
    return path


def write_json(path: str | Path, payload: Any) -> None:
    with Path(path).open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def write_rounds_csv(path: str | Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError("cannot write empty round table")
    columns = list(rows[0].keys())
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def write_readiness_report(path: str | Path, summary: dict[str, Any]) -> None:
    lines = [
        f"# XFedAgent Run Readiness Report",
        "",
        f"Run: `{summary['run_name']}`",
        f"Configuration digest: `{summary['config_digest']}`",
        "",
        "## Smoke Evidence",
        "",
        f"- Final accuracy: {summary['final_metrics']['accuracy']:.4f}",
        f"- Final AUC-ROC: {summary['final_metrics']['auc_roc']:.4f}",
        f"- Accepted updates: {summary['accepted_updates']}",
        f"- Rejected updates: {summary['rejected_updates']}",
        f"- Malicious rejection rate: {summary['malicious_rejection_rate']:.4f}",
        f"- Honest false-reject rate: {summary['honest_false_reject_rate']:.4f}",
        f"- Mean modeled proof seconds: {summary['modeled_proof_seconds']['mean']:.4f}",
        f"- Mean modeled energy Wh per accepted update: {summary['energy_wh']['mean']:.6f}",
        "",
        "## Q1 Readiness Assessment",
        "",
    ]
    if summary["readiness"]["smoke_passed"]:
        lines.append("The framework passes the local smoke run and produces reproducible round-level artifacts.")
    else:
        lines.append("The framework did not pass the local smoke run. Inspect `summary.json` before any cloud run.")
    lines.extend(
        [
            "",
            "The local smoke run is not Q1 evidence by itself. It validates the execution path, deterministic configuration, PoV admission semantics, reputation updates, relay accounting, and artifact export. Full Q1 evidence requires the full configuration on cloud hardware with the real MIMIC-III preprocessing pipeline, Circom/SnarkJS proof generation, Hardhat/IPFS services, repeated seeds, and statistical reporting.",
            "",
        ]
    )
    Path(path).write_text("\n".join(lines), encoding="utf-8")

