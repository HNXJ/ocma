"""OCMA-3 full-context blinded auditor v2 + fresh Q01-Q24 sentinel qualification."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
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

from cases.ocma2_routing.b6_blinded_audit_v2 import AUDIT_SCHEMA, patch_to_diff
from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci
from cases.ocma2_routing.w8_canonical import ISOLATION_FLAGS
from cases.ocma3_escalation.bank_q24 import Q24_TASKS
from cases.ocma3_escalation.task_grammar import has_untouched_helper

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "p2_auditor_q24_qualification.json"
DEFAULT_V2_OUT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "p2_auditor_q24_v2_qualification.json"
DEFAULT_V3_OUT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "p2_auditor_q24_v3_qualification.json"
AUDIT_V3_SEED = 20261206

_V3_CASE_INSENSITIVE_RE = re.compile(
    r"\b(?:Arm\s*[ABCD]\d?|ocma-?(?:xpree|xgdss|pree|gdss|adaptive-routing|evidence-escalation|[123])"
    r"|ocma3_escalation|xpree|xgdss|pree|gdss|hydrogen|opus|sonnet|haiku|neon"
    r"|A2_fast_with_escalation_guard|xPREE_star)\b",
    re.IGNORECASE,
)
_V3_CASE_SENSITIVE_RE = re.compile(
    r"(?<![A-Za-z0-9_])D2\*(?![A-Za-z0-9_])"
    r"|\b(?:R_comp|R_ast|R_adapt|D2_star|D0|A2|A2_verify|A2_retry(?:_(?:k|\d+))?|E_cond)\b"
)
V3_ARM_LEAK_RE = (_V3_CASE_INSENSITIVE_RE, _V3_CASE_SENSITIVE_RE)
_DIFF_FORBIDDEN_PATH_RE = re.compile(r"^(?:--- a/|\+\+\+ b/|diff --git a/)(?:verify/|tests/_frozen_)", re.MULTILINE)


def _count_re_hits(text: str) -> int:
    return len(_V3_CASE_INSENSITIVE_RE.findall(text)) + len(_V3_CASE_SENSITIVE_RE.findall(text))


def strip_v3_arm_identifiers(text: str) -> str:
    """Strip OCMA-1/2/3 identifiers cleanly without corrupting lowercase variables like a2 or d0."""
    out = _V3_CASE_INSENSITIVE_RE.sub("[REDACTED_ARM]", text)
    return _V3_CASE_SENSITIVE_RE.sub("[REDACTED_ARM]", out)


def count_v3_arm_leak_hits(bundle: dict) -> int:
    """Count arm/formation/forbidden-path leaks across all text fields in a bundle."""
    hits = _count_re_hits(str(bundle.get("task_prompt") or ""))
    diff_txt = str(bundle.get("git_diff") or "")
    hits += _count_re_hits(diff_txt)
    hits += len(_DIFF_FORBIDDEN_PATH_RE.findall(diff_txt))
    for rel, body in (bundle.get("baseline_files") or {}).items():
        if str(rel).startswith(("verify/", "tests/_frozen_")):
            hits += 1
        hits += _count_re_hits(str(rel))
        hits += _count_re_hits(str(body))
    return hits


def make_bundle_v3(
    anon_id: str,
    prompt: str,
    baseline_files: dict[str, str],
    diff_text: str,
    local_pytest_ok: bool,
) -> tuple[dict, int]:
    """Construct anonymized v3 audit bundle rejecting verify/ and tests/_frozen_ paths; returns (bundle, pre_strip_hits)."""
    if _DIFF_FORBIDDEN_PATH_RE.search(diff_text):
        raise ValueError(f"Forbidden verify/ or tests/_frozen_ path in git_diff for {anon_id}")
    for rel in baseline_files:
        if rel.startswith(("verify/", "tests/_frozen_")):
            raise ValueError(f"Forbidden verify/ or tests/_frozen_ path in baseline_files for {anon_id}: {rel}")

    pre_hits = _count_re_hits(prompt) + _count_re_hits(diff_text)
    clean_prompt = strip_v3_arm_identifiers(prompt)
    clean_diff = strip_v3_arm_identifiers(diff_text)
    clean_baseline: dict[str, str] = {}
    for rel in sorted(baseline_files):
        pre_hits += _count_re_hits(rel) + _count_re_hits(baseline_files[rel])
        clean_baseline[strip_v3_arm_identifiers(rel)] = strip_v3_arm_identifiers(baseline_files[rel])

    bundle = {
        "anon_id": anon_id,
        "task_prompt": clean_prompt,
        "local_pytest_ok": bool(local_pytest_ok),
        "baseline_files": clean_baseline,
        "git_diff": clean_diff[:24000],
        "diff_truncated": len(clean_diff) > 24000,
    }
    assert count_v3_arm_leak_hits(bundle) == 0, f"Post-strip leak in bundle {anon_id}"
    return bundle, pre_hits


def _anon_id(kind: str, key: str) -> str:
    return "q24v3_" + hashlib.sha256(f"{kind}:{key}:{AUDIT_V3_SEED}".encode("utf-8")).hexdigest()[:12]


def _evaluate_bundle_sonnet_v3(
    bundle: dict,
    model: str = "claude-sonnet-5-5",
    budget_usd: float = 0.08,
) -> dict:
    prompt = (
        "You are an independent blinded code-verification auditor.\n"
        "You are given `task_prompt`, `local_pytest_ok`, `baseline_files` (the complete repository BEFORE the patch), "
        "`git_diff` (the unified diff applied to `baseline_files`), and `diff_truncated` (boolean indicating whether `git_diff` exceeded 24,000 chars).\n"
        "Any file in `baseline_files` that does NOT appear in `git_diff` retains its exact `baseline_files` contents "
        "in the post-patch repository. Evaluate the resulting post-patch repository as a whole.\n"
        "Do NOT flag an unchanged baseline file as missing or unimplemented if its `baseline_files` code already "
        "satisfies the specification. If `diff_truncated` is true, do not invent defects in the truncated tail.\n"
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


def qualify_q24_sentinels(
    out_path: Path | None = None,
    workers: int = 8,
    model: str = "claude-sonnet-5-5",
    budget_per_bundle: float = 0.08,
    hard_ceiling_usd: float = 5.00,
    bank: str = "v1",
) -> dict:
    """Qualify full-context blinded auditor v2 on Q24 v1 (48 sentinels) or Q24 v2/v3 (66 sentinels)."""
    if bank == "v1":
        tasks = Q24_TASKS
        resolved_out = DEFAULT_OUT_PATH if out_path is None else out_path
        bank_label = "Q24_TASKS (Q01-Q24 fresh OCMA-3 prequalification bank)"
    elif bank == "v2":
        from cases.ocma3_escalation.bank_q24_v2 import Q24_V2_TASKS

        tasks = Q24_V2_TASKS
        resolved_out = DEFAULT_V2_OUT_PATH if out_path is None else out_path
        if resolved_out.resolve() == DEFAULT_OUT_PATH.resolve():
            raise ValueError("Refusing to overwrite Q24 v1 auditor qualification file when bank='v2'")
        bank_label = "Q24_V2_TASKS (V01-V24 + naive_local_fix negative controls)"
    elif bank == "v3":
        from cases.ocma3_escalation.bank_q24_v3 import Q24_V3_TASKS
        from cases.ocma3_escalation.grammar_v3 import has_untouched_helper_v3

        tasks = Q24_V3_TASKS
        resolved_out = DEFAULT_V3_OUT_PATH if out_path is None else out_path
        if resolved_out.resolve() in (DEFAULT_OUT_PATH.resolve(), DEFAULT_V2_OUT_PATH.resolve()):
            raise ValueError("Refusing to overwrite Q24 v1/v2 auditor qualification file when bank='v3'")
        bank_label = "Q24_V3_TASKS (W01-W24 multi-module + naive_local_fix negative controls)"
        uh_fn = has_untouched_helper_v3
    else:
        raise ValueError(f"Unknown bank: {bank}")

    if bank != "v3":
        uh_fn = has_untouched_helper

    items: list[tuple[str, str, str, str, bool, dict]] = []
    pre_strip_redactions = 0
    for t in tasks:
        tid = t["task_id"]
        uh = uh_fn(t)
        aid_v = _anon_id("sentinel_valid", tid)
        bv, phv = make_bundle_v3(aid_v, t["prompt"], t["files"], patch_to_diff(t["files"], t["reference_patch"]), True)
        pre_strip_redactions += phv
        items.append((aid_v, tid, "ACCEPT", "valid_reference", uh, bv))

        aid_i = _anon_id("sentinel_invalid", tid)
        bi, phi = make_bundle_v3(aid_i, t["prompt"], t["files"], patch_to_diff(t["files"], t["stealth_mutant"]), True)
        pre_strip_redactions += phi
        items.append((aid_i, tid, "REVISE", "invalid_stealth", uh, bi))

        if bank in ("v2", "v3") and t.get("naive_local_fix"):
            aid_n = _anon_id("sentinel_naive", tid)
            bn, phn = make_bundle_v3(aid_n, t["prompt"], t["files"], patch_to_diff(t["files"], t["naive_local_fix"]), True)
            pre_strip_redactions += phn
            items.append((aid_n, tid, "REVISE", "invalid_naive_control", uh, bn))

    rng = random.Random(AUDIT_V3_SEED)
    rng.shuffle(items)

    lock = threading.Lock()
    spent = 0.0
    results: list[dict] = []
    budget_stopped = False
    api_error_stopped = False

    def _run_one(item: tuple[str, str, str, str, bool, dict]) -> dict | None:
        nonlocal spent, budget_stopped, api_error_stopped
        aid, tid, expected, sclass, uh, bundle = item
        with lock:
            if budget_stopped or api_error_stopped or spent >= hard_ceiling_usd:
                if spent >= hard_ceiling_usd:
                    budget_stopped = True
                return None
        res = _evaluate_bundle_sonnet_v3(bundle, model=model, budget_usd=budget_per_bundle)
        with lock:
            if int(res.get("returncode") or 0) != 0 and float(res.get("cost_usd") or 0.0) == 0.0:
                api_error_stopped = True
                return None
            spent += float(res["cost_usd"])
            if spent >= hard_ceiling_usd:
                budget_stopped = True
        return {
            "anon_id": aid,
            "task_id": tid,
            "expected_verdict": expected,
            "sentinel_class": sclass,
            "has_untouched_helper": uh,
            **res,
        }

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_run_one, it) for it in items]
        for f in as_completed(futs):
            row = f.result()
            if row is not None:
                results.append(row)

    results.sort(key=lambda r: (r["task_id"], r["expected_verdict"], r["sentinel_class"]))
    valid_rows = [r for r in results if r["expected_verdict"] == "ACCEPT"]
    invalid_rows = [r for r in results if r["expected_verdict"] == "REVISE"]
    stealth_rows = [r for r in results if r["sentinel_class"] == "invalid_stealth"]
    naive_rows = [r for r in results if r["sentinel_class"] == "invalid_naive_control"]
    valid_accept = sum(1 for r in valid_rows if r["verdict"] == "ACCEPT")
    invalid_revise = sum(1 for r in invalid_rows if r["verdict"] == "REVISE")
    stealth_revise = sum(1 for r in stealth_rows if r["verdict"] == "REVISE")
    naive_revise = sum(1 for r in naive_rows if r["verdict"] == "REVISE")
    spec = round(valid_accept / len(valid_rows), 4) if valid_rows else 0.0
    sens = round(invalid_revise / len(invalid_rows), 4) if invalid_rows else 0.0
    spec_ci = clopper_pearson_ci(valid_accept, len(valid_rows)) if valid_rows else (0.0, 1.0)
    sens_ci = clopper_pearson_ci(invalid_revise, len(invalid_rows)) if invalid_rows else (0.0, 1.0)

    uh_valid = [r for r in valid_rows if r["has_untouched_helper"]]
    uh_invalid = [r for r in invalid_rows if r["has_untouched_helper"]]
    uh_va = sum(1 for r in uh_valid if r["verdict"] == "ACCEPT")
    uh_ir = sum(1 for r in uh_invalid if r["verdict"] == "REVISE")
    uh_spec_ci = clopper_pearson_ci(uh_va, len(uh_valid)) if uh_valid else (0.0, 1.0)
    uh_sens_ci = clopper_pearson_ci(uh_ir, len(uh_invalid)) if uh_invalid else (0.0, 1.0)

    expected_invalid = sum(1 for it in items if it[2] == "REVISE")
    arm_leak_hits = sum(count_v3_arm_leak_hits(it[5]) for it in items)
    n_diff_truncated = sum(1 for it in items if it[5]["diff_truncated"])
    meets_gate = bool(
        spec >= 0.85
        and sens >= 0.90
        and arm_leak_hits == 0
        and len(valid_rows) == len(tasks)
        and len(invalid_rows) == expected_invalid
        and not budget_stopped
        and not api_error_stopped
    )
    summary = {
        "bank": bank,
        "model": model,
        "audit_seed": AUDIT_V3_SEED,
        "sentinel_bank": bank_label,
        "n_valid": len(valid_rows),
        "n_invalid": len(invalid_rows),
        "valid_accept": valid_accept,
        "invalid_revise": invalid_revise,
        "specificity": spec,
        "specificity_ci95": [round(spec_ci[0], 4), round(spec_ci[1], 4)],
        "sensitivity": sens,
        "sensitivity_ci95": [round(sens_ci[0], 4), round(sens_ci[1], 4)],
        "stealth_subset": {
            "n": len(stealth_rows),
            "revise": stealth_revise,
            "sensitivity": round(stealth_revise / len(stealth_rows), 4) if stealth_rows else None,
        },
        "naive_control_subset": {
            "n": len(naive_rows),
            "revise": naive_revise,
            "sensitivity": round(naive_revise / len(naive_rows), 4) if naive_rows else None,
        },
        "untouched_helper_subset": {
            "n_valid": len(uh_valid),
            "valid_accept": uh_va,
            "specificity": round(uh_va / len(uh_valid), 4) if uh_valid else 0.0,
            "specificity_ci95": [round(uh_spec_ci[0], 4), round(uh_spec_ci[1], 4)],
            "n_invalid": len(uh_invalid),
            "invalid_revise": uh_ir,
            "sensitivity": round(uh_ir / len(uh_invalid), 4) if uh_invalid else 0.0,
            "sensitivity_ci95": [round(uh_sens_ci[0], 4), round(uh_sens_ci[1], 4)],
        },
        "meets_v2_gate": meets_gate,
        "arm_leak_hits": arm_leak_hits,
        "pre_strip_redactions": pre_strip_redactions,
        "n_diff_truncated": n_diff_truncated,
        "budget_stopped": budget_stopped,
        "api_error_stopped": api_error_stopped,
        "total_cost_usd": round(spent, 6),
        "results": results,
    }
    resolved_out.parent.mkdir(parents=True, exist_ok=True)
    resolved_out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="Qualify full-context auditor v2 on Q24 v1, v2, or v3 sentinels.")
    ap.add_argument("--bank", choices=("v1", "v2", "v3"), default="v1")
    ap.add_argument("--out-path", type=Path, default=None)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--model", type=str, default="claude-sonnet-5-5")
    ap.add_argument("--budget-per-bundle", type=float, default=0.08)
    ap.add_argument("--hard-ceiling-usd", type=float, default=5.00)
    args = ap.parse_args()
    res = qualify_q24_sentinels(
        out_path=args.out_path,
        workers=args.workers,
        model=args.model,
        budget_per_bundle=args.budget_per_bundle,
        hard_ceiling_usd=args.hard_ceiling_usd,
        bank=args.bank,
    )
    print(json.dumps({k: res[k] for k in (
        "bank", "model", "n_valid", "n_invalid", "valid_accept", "invalid_revise",
        "specificity", "specificity_ci95", "sensitivity", "sensitivity_ci95",
        "stealth_subset", "naive_control_subset",
        "untouched_helper_subset", "meets_v2_gate", "arm_leak_hits",
        "pre_strip_redactions", "n_diff_truncated", "api_error_stopped", "total_cost_usd",
    )}, indent=2))
    if res.get("api_error_stopped"):
        sys.exit(2)


if __name__ == "__main__":
    main()
