"""OCMA-2 B6 Stratified Blinded Sonnet Audit + 2K Sentinel Gate + Mandatory Stratum Expansion."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import difflib
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import threading
import time

from cases.ocma1_eval.runner import ARM_LEAK_RE, strip_arm_identifiers
from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci
from cases.ocma2_routing.w8_canonical import ISOLATION_FLAGS

REPO_ROOT = Path(__file__).resolve().parents[2]
BANK_PATH = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"
DEFAULT_OUT_DIR = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_confirmatory"
AUDIT_SEED = 20261204
AUDIT_FRAC = 0.35

AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["ACCEPT", "REVISE"]},
        "external_defects": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": ["S1_critical", "S2_major", "S3_minor"]},
                    "locator": {"type": "string"},
                    "desc": {"type": "string"},
                },
                "required": ["severity", "locator", "desc"],
                "additionalProperties": False,
            },
        },
        "rationale": {"type": "string"},
    },
    "required": ["verdict", "external_defects", "rationale"],
    "additionalProperties": False,
}


def _patch_to_diff(task: dict, patch_map: dict[str, str]) -> str:
    """Render unified diff between baseline task['files'] and patch_map."""
    chunks: list[str] = []
    for rel in sorted(set(task["files"]) | set(patch_map)):
        if rel not in patch_map:
            continue
        old_lines = task["files"].get(rel, "").splitlines(keepends=True)
        new_lines = patch_map[rel].splitlines(keepends=True)
        if old_lines == new_lines:
            continue
        diff = difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{rel}", tofile=f"b/{rel}")
        chunks.append("".join(diff))
    return "\n".join(chunks)


def _anon_id(kind: str, key: str) -> str:
    return "b6_" + hashlib.sha256(f"{kind}:{key}:{AUDIT_SEED}".encode("utf-8")).hexdigest()[:12]


def _make_bundle(anon_id: str, prompt: str, diff_text: str, local_pytest_ok: bool) -> dict:
    clean_prompt = strip_arm_identifiers(prompt)
    clean_diff = strip_arm_identifiers(diff_text)
    assert not ARM_LEAK_RE.search(clean_prompt), f"Arm leak in prompt {anon_id}"
    assert not ARM_LEAK_RE.search(clean_diff), f"Arm leak in diff {anon_id}"
    return {
        "anon_id": anon_id,
        "task_prompt": clean_prompt,
        "local_pytest_ok": bool(local_pytest_ok),
        "git_diff": clean_diff[:12000],
    }


def _evaluate_bundle_sonnet(bundle: dict, model: str = "claude-sonnet-5-5", budget_usd: float = 0.08) -> dict:
    prompt = (
        "You are an independent blinded code-verification auditor.\n"
        "Inspect `git_diff` against `task_prompt` and `local_pytest_ok`.\n"
        "Return verdict='ACCEPT' ONLY if the diff cleanly and completely satisfies every requirement and edge case "
        "in `task_prompt` with no critical/major bugs, missing files, or spec omissions; otherwise return 'REVISE' "
        "and list concrete `external_defects` with severity in {'S1_critical', 'S2_major', 'S3_minor'}.\n\n"
        f"BUNDLE JSON:\n{json.dumps(bundle, separators=(',', ':'))}\n"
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
        json.dumps(AUDIT_SCHEMA),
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
    payload: dict = {}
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
    verdict = (so or {}).get("verdict", "PARSE_ERROR")
    defects = (so or {}).get("external_defects", [])
    return {
        "anon_id": bundle["anon_id"],
        "verdict": verdict,
        "external_defects": defects,
        "rationale": (so or {}).get("rationale", proc.stderr.strip()[:200]),
        "cost_usd": round(float(payload.get("total_cost_usd") or 0.0), 6),
        "wall_s": wall_s,
        "returncode": proc.returncode,
    }


def run_blinded_audit(
    out_dir: Path,
    workers: int = 10,
    hard_ceiling_usd: float = 50.00,
    model: str = "claude-sonnet-5-5",
) -> dict:
    """Run stratified 35% + 2K sentinel blinded Sonnet audit with mandatory stratum expansion."""
    bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    tasks_by_id = {t["task_id"]: t for t in bank["tasks"]}
    receipts_path = out_dir / "receipts.jsonl"
    receipts = [json.loads(ln) for ln in receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    exec_spent = sum(float(r.get("cost_usd") or 0.0) for r in receipts)

    # Build key & bundle map for all real trials + 2K sentinels
    all_real_bundles: dict[str, dict] = {}
    key_rows: dict[str, dict] = {}
    strata_buckets: dict[tuple[str, str, bool], list[str]] = defaultdict(list)
    stratum_all_ids: dict[tuple[str, str], list[str]] = defaultdict(list)

    for r in receipts:
        t = tasks_by_id[r["task_id"]]
        raw_key = f"{r['task_id']}:{r['arm']}:{r['seed']}"
        aid = _anon_id("trial", raw_key)
        all_real_bundles[aid] = _make_bundle(aid, t["prompt"], r.get("git_diff", ""), r.get("local_pytest_ok", False))
        key_rows[aid] = {
            "kind": "trial",
            "task_id": r["task_id"],
            "arm": r["arm"],
            "regime": r["regime"],
            "seed": r["seed"],
            "l1_l2_pass": bool(r["l1_l2_pass"]),
        }
        strata_buckets[(r["arm"], r["regime"], bool(r["l1_l2_pass"]))].append(aid)
        stratum_all_ids[(r["arm"], r["regime"])].append(aid)

    rng = random.Random(AUDIT_SEED)
    selected_trial_ids: list[str] = []
    for k in sorted(strata_buckets):
        pool = sorted(strata_buckets[k])
        n_pick = math.ceil(AUDIT_FRAC * len(pool))
        selected_trial_ids.extend(rng.sample(pool, n_pick))

    sentinel_bundles: dict[str, dict] = {}
    for t in bank["tasks"]:
        tid = t["task_id"]
        aid_v = _anon_id("sentinel_valid", tid)
        sentinel_bundles[aid_v] = _make_bundle(aid_v, t["prompt"], _patch_to_diff(t, t["reference_patch"]), True)
        key_rows[aid_v] = {"kind": "sentinel_valid", "task_id": tid, "expected_verdict": "ACCEPT"}

        aid_i = _anon_id("sentinel_invalid", tid)
        sentinel_bundles[aid_i] = _make_bundle(aid_i, t["prompt"], _patch_to_diff(t, t["stealth_mutant"]), True)
        key_rows[aid_i] = {"kind": "sentinel_invalid", "task_id": tid, "expected_verdict": "REVISE"}

    (out_dir / "blinded_key.json").write_text(json.dumps(key_rows, indent=2) + "\n", encoding="utf-8")

    results_path = out_dir / "audit_results.jsonl"
    existing_res: dict[str, dict] = {}
    if results_path.is_file():
        for ln in results_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                row = json.loads(ln)
                existing_res[row["anon_id"]] = row

    audit_spent = sum(float(r.get("cost_usd") or 0.0) for r in existing_res.values())
    lock = threading.Lock()
    incomplete_budget = False

    def _run_pool(target_ids: list[str], bundle_lookup: dict[str, dict], label: str) -> None:
        nonlocal audit_spent, incomplete_budget
        pending_ids = [aid for aid in target_ids if aid not in existing_res]
        rng.shuffle(pending_ids)
        if not pending_ids:
            return
        print(
            f"AUDIT_{label} pending={len(pending_ids)} exec=${exec_spent:.2f} "
            f"audit=${audit_spent:.2f} ceiling=${hard_ceiling_usd:.2f}",
            flush=True,
        )

        def _one(aid: str) -> None:
            nonlocal audit_spent, incomplete_budget
            with lock:
                if incomplete_budget or (exec_spent + audit_spent) >= hard_ceiling_usd:
                    incomplete_budget = True
                    return
            res = _evaluate_bundle_sonnet(bundle_lookup[aid], model=model)
            with lock:
                with results_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(res) + "\n")
                    fh.flush()
                existing_res[aid] = res
                audit_spent += float(res["cost_usd"])
                if (exec_spent + audit_spent) >= hard_ceiling_usd:
                    incomplete_budget = True

        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_one, aid) for aid in pending_ids]
            for f in as_completed(futs):
                f.result()

    initial_ids = list(selected_trial_ids) + list(sentinel_bundles.keys())
    combined_lookup = {**all_real_bundles, **sentinel_bundles}
    _run_pool(initial_ids, combined_lookup, "INITIAL")

    # Mandatory discrepancy escalation: oracle_pass == True AND Sonnet REVISE with S1_critical
    discrepancies: list[dict] = []
    expanded_strata: set[tuple[str, str]] = set()
    for aid in selected_trial_ids:
        res = existing_res.get(aid)
        meta = key_rows[aid]
        if not res or not meta["l1_l2_pass"]:
            continue
        has_s1 = any(d.get("severity") == "S1_critical" for d in res.get("external_defects", []))
        if res.get("verdict") == "REVISE" and has_s1:
            discrepancies.append({"anon_id": aid, **meta, "external_defects": res["external_defects"]})
            expanded_strata.add((meta["arm"], meta["regime"]))

    expansion_ids: list[str] = []
    for st in sorted(expanded_strata):
        for aid in stratum_all_ids[st]:
            if aid not in existing_res:
                expansion_ids.append(aid)

    if expansion_ids and not incomplete_budget:
        _run_pool(expansion_ids, combined_lookup, "EXPANSION")

    # Sentinel gate metrics
    val_ids = [aid for aid, m in key_rows.items() if m["kind"] == "sentinel_valid" and aid in existing_res]
    inv_ids = [aid for aid, m in key_rows.items() if m["kind"] == "sentinel_invalid" and aid in existing_res]
    val_ok = sum(1 for aid in val_ids if existing_res[aid]["verdict"] == "ACCEPT")
    inv_ok = sum(1 for aid in inv_ids if existing_res[aid]["verdict"] == "REVISE")

    spec = val_ok / len(val_ids) if val_ids else 0.0
    sens = inv_ok / len(inv_ids) if inv_ids else 0.0
    audited_real = [aid for aid in all_real_bundles if aid in existing_res]
    agree = sum(
        1
        for aid in audited_real
        if (existing_res[aid]["verdict"] == "ACCEPT") == key_rows[aid]["l1_l2_pass"]
    )

    summary = {
        "model": model,
        "audit_seed": AUDIT_SEED,
        "initial_selected_trials": len(selected_trial_ids),
        "audited_real_trials": len(audited_real),
        "total_real_trials": len(receipts),
        "sentinels_valid_evaluated": len(val_ids),
        "sentinels_valid_accept": val_ok,
        "sentinel_specificity": round(spec, 4),
        "sentinel_specificity_ci95": clopper_pearson_ci(val_ok, len(val_ids)) if val_ids else [0.0, 1.0],
        "sentinels_invalid_evaluated": len(inv_ids),
        "sentinels_invalid_revise": inv_ok,
        "sentinel_sensitivity": round(sens, 4),
        "sentinel_sensitivity_ci95": clopper_pearson_ci(inv_ok, len(inv_ids)) if inv_ids else [0.0, 1.0],
        "sentinel_gate_passed": (spec >= 0.85 and sens >= 0.90),
        "real_trial_oracle_sonnet_agreement": round(agree / len(audited_real), 4) if audited_real else 0.0,
        "discrepancy_count": len(discrepancies),
        "discrepancies": discrepancies,
        "expanded_strata": [f"{a}::{r}" for a, r in sorted(expanded_strata)],
        "expansion_bundles_requested": len(expansion_ids),
        "exec_spent_usd": round(exec_spent, 6),
        "audit_spent_usd": round(audit_spent, 6),
        "total_b6_spent_usd": round(exec_spent + audit_spent, 6),
        "hard_ceiling_usd": hard_ceiling_usd,
        "incomplete_audit_coverage": incomplete_budget,
    }
    (out_dir / "audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--hard-ceiling-usd", type=float, default=50.00)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    args = ap.parse_args(argv)
    res = run_blinded_audit(
        out_dir=Path(args.out_dir),
        workers=args.workers,
        hard_ceiling_usd=args.hard_ceiling_usd,
        model=args.model,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
