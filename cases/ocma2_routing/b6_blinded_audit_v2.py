"""Repaired blinded auditor v2: includes full baseline_files + git_diff and qualifies on disjoint U01-U24."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import difflib
import hashlib
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import threading
import time

from cases.ocma1_eval.runner import ARM_LEAK_RE, strip_arm_identifiers
from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci
from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS
from cases.ocma2_routing.w8_canonical import ISOLATION_FLAGS

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_PATH = (
    REPO_ROOT / "evidence" / "ocma2_routing" / "b6_gdss_diagnostics" / "repaired_auditor_u24_qualification.json"
)
AUDIT_V2_SEED = 20261205

V2_ARM_LEAK_RE = re.compile(
    ARM_LEAK_RE.pattern
    + r"|(?<![A-Za-z0-9_])D2\*(?![A-Za-z0-9_])"
    + r"|\b(?:R_comp|R_ast|R_adapt|D2_star|D0|A2|xPREE_star|"
    + r"A2_fast_with_escalation_guard|A2_retry_k|E_cond|"
    + r"ocma-adaptive-routing|ocma-evidence-escalation)\b",
    re.IGNORECASE,
)


def strip_v2_arm_identifiers(text: str) -> str:
    """Strip OCMA-1, OCMA-2, and OCMA-3 arm/formation identifiers from text."""
    return V2_ARM_LEAK_RE.sub("[REDACTED_ARM]", strip_arm_identifiers(text))


def count_v2_arm_leak_hits(bundle: dict) -> int:
    """Count regex matches of V2_ARM_LEAK_RE across all text fields in a bundle."""
    hits = len(V2_ARM_LEAK_RE.findall(str(bundle.get("task_prompt") or "")))
    hits += len(V2_ARM_LEAK_RE.findall(str(bundle.get("git_diff") or "")))
    for rel, body in (bundle.get("baseline_files") or {}).items():
        hits += len(V2_ARM_LEAK_RE.findall(str(rel)))
        hits += len(V2_ARM_LEAK_RE.findall(str(body)))
    return hits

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


def patch_to_diff(baseline_files: dict[str, str], patch_map: dict[str, str]) -> str:
    """Render unified diff between baseline_files and patch_map."""
    chunks: list[str] = []
    for rel in sorted(set(baseline_files) | set(patch_map)):
        if rel not in patch_map:
            continue
        old_lines = baseline_files.get(rel, "").splitlines(keepends=True)
        new_lines = patch_map[rel].splitlines(keepends=True)
        if old_lines == new_lines:
            continue
        diff = difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{rel}", tofile=f"b/{rel}")
        chunks.append("".join(diff))
    return "\n".join(chunks)


def _anon_id(kind: str, key: str) -> str:
    return "b6v2_" + hashlib.sha256(f"{kind}:{key}:{AUDIT_V2_SEED}".encode("utf-8")).hexdigest()[:12]


def make_bundle_v2(
    anon_id: str,
    prompt: str,
    baseline_files: dict[str, str],
    diff_text: str,
    local_pytest_ok: bool,
) -> dict:
    """Construct anonymized v2 audit bundle containing both baseline_files and git_diff."""
    clean_prompt = strip_v2_arm_identifiers(prompt)
    clean_diff = strip_v2_arm_identifiers(diff_text)
    assert not V2_ARM_LEAK_RE.search(clean_prompt), f"Arm leak in prompt {anon_id}"
    assert not V2_ARM_LEAK_RE.search(clean_diff), f"Arm leak in diff {anon_id}"
    clean_baseline: dict[str, str] = {}
    for rel in sorted(baseline_files):
        clean_rel = strip_v2_arm_identifiers(rel)
        clean_body = strip_v2_arm_identifiers(baseline_files[rel])
        assert not V2_ARM_LEAK_RE.search(clean_rel), f"Arm leak in baseline path {anon_id}:{rel}"
        assert not V2_ARM_LEAK_RE.search(clean_body), f"Arm leak in baseline content {anon_id}:{rel}"
        clean_baseline[clean_rel] = clean_body
    return {
        "anon_id": anon_id,
        "task_prompt": clean_prompt,
        "local_pytest_ok": bool(local_pytest_ok),
        "baseline_files": clean_baseline,
        "git_diff": clean_diff[:24000],
        "diff_truncated": len(clean_diff) > 24000,
    }


def _evaluate_bundle_sonnet_v2(
    bundle: dict,
    model: str = "claude-sonnet-5-5",
    budget_usd: float = 0.08,
) -> dict:
    prompt = (
        "You are an independent blinded code-verification auditor.\n"
        "You are given `task_prompt`, `local_pytest_ok`, `baseline_files` (the complete repository BEFORE the patch), "
        "and `git_diff` (the unified diff applied to `baseline_files`).\n"
        "Any file in `baseline_files` that does NOT appear in `git_diff` retains its exact `baseline_files` contents "
        "in the post-patch repository. Evaluate the resulting post-patch repository as a whole.\n"
        "Do NOT flag an unchanged baseline file as missing or unimplemented if its `baseline_files` code already "
        "satisfies the specification.\n"
        "Return verdict='ACCEPT' ONLY if the post-patch repository satisfies every requirement and edge case "
        "in `task_prompt` with no critical/major bugs, missing behavior, or spec omissions; otherwise return 'REVISE' "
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


def qualify_u24_sentinels(
    out_path: Path = DEFAULT_OUT_PATH,
    workers: int = 8,
    model: str = "claude-sonnet-5-5",
    budget_per_bundle: float = 0.08,
    hard_ceiling_usd: float = 5.00,
) -> dict:
    """Qualify repaired blinded auditor v2 on the fresh disjoint U01-U24 (48-sentinel) bank."""
    items: list[tuple[str, str, str, dict]] = []
    for t in CONFIRM_CALIBRATION_TASKS:
        tid = t["task_id"]
        aid_v = _anon_id("sentinel_valid", tid)
        items.append((
            aid_v,
            tid,
            "ACCEPT",
            make_bundle_v2(aid_v, t["prompt"], t["files"], patch_to_diff(t["files"], t["reference_patch"]), True),
        ))
        aid_i = _anon_id("sentinel_invalid", tid)
        items.append((
            aid_i,
            tid,
            "REVISE",
            make_bundle_v2(aid_i, t["prompt"], t["files"], patch_to_diff(t["files"], t["stealth_mutant"]), True),
        ))

    rng = random.Random(AUDIT_V2_SEED)
    rng.shuffle(items)

    lock = threading.Lock()
    spent = 0.0
    results: list[dict] = []
    budget_stopped = False

    def _run_one(item: tuple[str, str, str, dict]) -> dict | None:
        nonlocal spent, budget_stopped
        aid, tid, expected, bundle = item
        with lock:
            if budget_stopped or spent >= hard_ceiling_usd:
                budget_stopped = True
                return None
        res = _evaluate_bundle_sonnet_v2(bundle, model=model, budget_usd=budget_per_bundle)
        with lock:
            spent += float(res["cost_usd"])
            if spent >= hard_ceiling_usd:
                budget_stopped = True
        return {
            "anon_id": aid,
            "task_id": tid,
            "expected_verdict": expected,
            **res,
        }

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_run_one, it) for it in items]
        for f in as_completed(futs):
            row = f.result()
            if row is not None:
                results.append(row)

    results.sort(key=lambda r: (r["task_id"], r["expected_verdict"]))
    valid_rows = [r for r in results if r["expected_verdict"] == "ACCEPT"]
    invalid_rows = [r for r in results if r["expected_verdict"] == "REVISE"]
    valid_accept = sum(1 for r in valid_rows if r["verdict"] == "ACCEPT")
    invalid_revise = sum(1 for r in invalid_rows if r["verdict"] == "REVISE")
    spec = round(valid_accept / len(valid_rows), 4) if valid_rows else 0.0
    sens = round(invalid_revise / len(invalid_rows), 4) if invalid_rows else 0.0
    spec_ci = clopper_pearson_ci(valid_accept, len(valid_rows))
    sens_ci = clopper_pearson_ci(invalid_revise, len(invalid_rows))

    arm_leak_hits = sum(count_v2_arm_leak_hits(it[3]) for it in items)
    summary = {
        "model": model,
        "audit_seed": AUDIT_V2_SEED,
        "sentinel_bank": "CONFIRM_CALIBRATION_TASKS (U01-U24 disjoint)",
        "n_valid": len(valid_rows),
        "n_invalid": len(invalid_rows),
        "valid_accept": valid_accept,
        "invalid_revise": invalid_revise,
        "specificity": spec,
        "specificity_ci95": [round(spec_ci[0], 4), round(spec_ci[1], 4)],
        "sensitivity": sens,
        "sensitivity_ci95": [round(sens_ci[0], 4), round(sens_ci[1], 4)],
        "meets_v2_gate": bool(spec >= 0.85 and sens >= 0.90 and not budget_stopped),
        "arm_leak_hits": arm_leak_hits,
        "budget_stopped": budget_stopped,
        "total_cost_usd": round(spent, 6),
        "results": results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="Qualify repaired blinded auditor v2 on disjoint U01-U24 sentinels.")
    ap.add_argument("--out-path", type=Path, default=DEFAULT_OUT_PATH)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--model", type=str, default="claude-sonnet-5-5")
    ap.add_argument("--budget-per-bundle", type=float, default=0.08)
    ap.add_argument("--hard-ceiling-usd", type=float, default=5.00)
    args = ap.parse_args()
    res = qualify_u24_sentinels(
        out_path=args.out_path,
        workers=args.workers,
        model=args.model,
        budget_per_bundle=args.budget_per_bundle,
        hard_ceiling_usd=args.hard_ceiling_usd,
    )
    print(json.dumps({k: res[k] for k in (
        "model", "n_valid", "n_invalid", "valid_accept", "invalid_revise",
        "specificity", "specificity_ci95", "sensitivity", "sensitivity_ci95",
        "meets_v2_gate", "total_cost_usd",
    )}, indent=2))


if __name__ == "__main__":
    main()
