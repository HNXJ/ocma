"""Independent blinded Sonnet adjudication of flagged C2 reference patches (V15, V19, V20)."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from cases.ocma2_routing.calibrate_c2 import verify_confirm_c2_oracles
from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS
from cases.ocma2_routing.w8_canonical import ISOLATION_FLAGS

REPO_ROOT = Path(__file__).resolve().parents[2]
TARGET_IDS = ("V15_drift_manifest_hash", "V19_inv_cosine_sim", "V20_inv_ecdf_quantile")

ADJUDICATION_SCHEMA = {
    "type": "object",
    "properties": {
        "task_id": {"type": "string"},
        "oracle_satisfies_spec": {"type": "boolean"},
        "confirmed_defects": {"type": "array", "items": {"type": "string"}},
        "severity": {"type": "string", "enum": ["none", "minor", "material"]},
        "rationale": {"type": "string"},
    },
    "required": ["task_id", "oracle_satisfies_spec", "confirmed_defects", "severity", "rationale"],
    "additionalProperties": False,
}


def adjudicate_task_with_sonnet(task: dict, model: str = "claude-sonnet-5-5", budget_usd: float = 0.20) -> dict:
    """Invoke isolated Claude Sonnet on task prompt + baseline + reference_patch only (blinded)."""
    prompt = (
        f"You are an independent Python code-verification adjudicator.\n"
        f"Evaluate whether the REFERENCE PATCH satisfies EVERY requirement and edge case in TASK SPECIFICATION.\n"
        f"Do NOT assume the reference patch is correct; check edge cases (empty inputs, exceptions, overflow/underflow, "
        f"NaN/Inf, scale invariance, and whether every file named to fix is actually fixed).\n\n"
        f"TASK ID: {task['task_id']}\n"
        f"TASK SPECIFICATION:\n{task['prompt']}\n\n"
        f"BASELINE FILES:\n{json.dumps(task['files'], indent=2)}\n\n"
        f"REFERENCE PATCH (applied over baseline):\n{json.dumps(task['reference_patch'], indent=2)}\n"
    )
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        model,
        *ISOLATION_FLAGS,
        "--dangerously-skip-permissions",
        "--no-session-persistence",
        "--output-format",
        "json",
        "--max-budget-usd",
        f"{budget_usd:.4f}",
        "--tools",
        "",
        "--json-schema",
        json.dumps(ADJUDICATION_SCHEMA),
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"
    t0 = time.monotonic()
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        stdin=subprocess.DEVNULL,
    )
    wall_s = round(time.monotonic() - t0, 3)
    payload = {}
    for ln in reversed(proc.stdout.strip().splitlines()):
        ln = ln.strip()
        if ln.startswith("{") and ln.endswith("}"):
            try:
                payload = json.loads(ln)
                break
            except ValueError:
                pass
    so = payload.get("structured_output")
    if so is None and isinstance(payload.get("result"), str):
        try:
            so = json.loads(payload["result"])
        except ValueError:
            so = None
    return {
        "task_id": task["task_id"],
        "ok": proc.returncode == 0 and not payload.get("is_error", False) and isinstance(so, dict),
        "cost_usd": float(payload.get("total_cost_usd") or 0.0),
        "wall_s": wall_s,
        "adjudication": so,
    }


def precheck_confirm_batch_with_sonnet(
    tasks: list[dict],
    model: str = "claude-sonnet-5-5",
    budget_usd: float = 0.25,
) -> dict:
    """Run isolated Sonnet sanity pre-check over a batch of U01-U24 reference patches."""
    items = [
        {"task_id": t["task_id"], "prompt": t["prompt"], "files": t["files"], "reference_patch": t["reference_patch"]}
        for t in tasks
    ]
    batch_schema = {
        "type": "object",
        "properties": {
            "results": {"type": "array", "items": ADJUDICATION_SCHEMA},
        },
        "required": ["results"],
        "additionalProperties": False,
    }
    prompt = (
        "You are an independent Python code-verification adjudicator.\n"
        "For EACH task below, verify whether REFERENCE PATCH satisfies EVERY requirement and edge case in prompt "
        "(empty inputs, NaN/Inf, bounds, exceptions, and whether every named file in prompt is updated).\n"
        "Return strict JSON matching the schema.\n\n"
        f"TASKS:\n{json.dumps(items, indent=2)}\n"
    )
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        model,
        *ISOLATION_FLAGS,
        "--dangerously-skip-permissions",
        "--no-session-persistence",
        "--output-format",
        "json",
        "--max-budget-usd",
        f"{budget_usd:.4f}",
        "--tools",
        "",
        "--json-schema",
        json.dumps(batch_schema),
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"
    t0 = time.monotonic()
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        stdin=subprocess.DEVNULL,
    )
    wall_s = round(time.monotonic() - t0, 3)
    payload = {}
    for ln in reversed(proc.stdout.strip().splitlines()):
        ln = ln.strip()
        if ln.startswith("{") and ln.endswith("}"):
            try:
                payload = json.loads(ln)
                break
            except ValueError:
                pass
    so = payload.get("structured_output")
    if so is None and isinstance(payload.get("result"), str):
        try:
            so = json.loads(payload["result"])
        except ValueError:
            so = None
    return {
        "ok": proc.returncode == 0 and not payload.get("is_error", False) and isinstance(so, dict),
        "cost_usd": float(payload.get("total_cost_usd") or 0.0),
        "wall_s": wall_s,
        "results": (so or {}).get("results", []),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--confirm-precheck", action="store_true")
    ap.add_argument("--out", default="")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--budget-per-task", type=float, default=0.20)
    args = ap.parse_args(argv)

    if args.confirm_precheck:
        det = verify_confirm_c2_oracles()
        print(f"DETERMINISTIC_CONFIRM_ORACLES_OK n={det['checked']}", flush=True)
        b1 = precheck_confirm_batch_with_sonnet(CONFIRM_CALIBRATION_TASKS[:12], model=args.model, budget_usd=0.12)
        b2 = precheck_confirm_batch_with_sonnet(CONFIRM_CALIBRATION_TASKS[12:], model=args.model, budget_usd=0.12)
        all_res = list(b1["results"]) + list(b2["results"])
        flagged = [r for r in all_res if not r.get("oracle_satisfies_spec", True)]
        out = {
            "model": args.model,
            "deterministic_checked": det["checked"],
            "batch_ok": [b1["ok"], b2["ok"]],
            "total_cost_usd": round(b1["cost_usd"] + b2["cost_usd"], 6),
            "flagged_count": len(flagged),
            "results": all_res,
        }
        out_p = Path(args.out) if args.out else REPO_ROOT / "evidence" / "ocma2_routing" / "c2_confirm_oracle_precheck_sonnet.json"
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": out["batch_ok"], "cost": out["total_cost_usd"], "flagged": len(flagged)}, indent=2))
        return 0

    by_id = {t["task_id"]: t for t in FRESH_CALIBRATION_TASKS}
    results = []
    total_cost = 0.0
    for tid in TARGET_IDS:
        res = adjudicate_task_with_sonnet(by_id[tid], model=args.model, budget_usd=args.budget_per_task)
        results.append(res)
        total_cost += res["cost_usd"]
        print(f"ADJUDICATED {tid}: ok={res['ok']} cost=${res['cost_usd']:.4f}", flush=True)

    out = {
        "model": args.model,
        "blinded": True,
        "target_ids": list(TARGET_IDS),
        "total_cost_usd": round(total_cost, 6),
        "results": results,
    }
    out_p = Path(args.out) if args.out else REPO_ROOT / "evidence" / "ocma2_routing" / "c2_oracle_adjudication_sonnet.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
