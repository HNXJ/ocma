"""Block B3: Deterministic adaptive router (R_adapt) and repaired comparator D2* with full cost accounting."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from cases.ocma2_routing.complexity import (
    classify_ast_edge_regime,
    classify_prospective_regime,
    extract_prospective_features,
)
from cases.ocma2_routing.w8_canonical import (
    ISOLATION_FLAGS,
    evaluate_repair_triggers,
    run_canonical_w8_audit,
)

MODEL_SUBSTRATE = "claude-haiku-5-5"
EXTENDED_PREAMBLE = (
    "Work discipline (`extended` tier): (1) locate symbols via Read/Glob/Grep before editing; "
    "(2) make the minimal change matching repository conventions and preserve unrelated behavior; "
    "(3) verify via pytest and git diff; (4) never weaken assertions or invent paths, numbers, or outputs."
)
MAX_ESCALATIONS = 1

COMPARATORS = ("A2", "D0", "D2*", "R_comp", "R_ast")
ROUTING_POLICY_BY_ARM = {
    "R_comp": "prospective_complexity",
    "R_ast": "heuristic_ast_edges",
    "R_adapt": "prospective_complexity",
}


def _run_step(
    workdir: Path,
    prompt: str,
    tools: str,
    system_prompt: str,
    budget_usd: float,
    timeout_s: int = 150,
) -> dict:
    req = round(max(0.01, budget_usd), 4)
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        MODEL_SUBSTRATE,
        *ISOLATION_FLAGS,
        "--dangerously-skip-permissions",
        "--no-session-persistence",
        "--output-format",
        "json",
        "--max-budget-usd",
        f"{req:.4f}",
        "--tools",
        tools,
        "--append-system-prompt",
        system_prompt,
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(workdir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "timed_out": True,
            "budget_exhausted": False,
            "cost_usd": 0.0,
            "tokens_total": 0,
            "wall_s": round(time.monotonic() - t0, 3),
            "result": "TIMEOUT",
        }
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
    mu = payload.get("modelUsage") or {}
    tok = 0
    if isinstance(mu, dict) and mu:
        for v in mu.values():
            if isinstance(v, dict):
                tok += sum(
                    int(v.get(k) or 0)
                    for k in ("inputTokens", "outputTokens", "thinkingTokens", "cacheCreationInputTokens", "cacheReadInputTokens")
                )
    cost = float(payload.get("total_cost_usd") or 0.0)
    bex = payload.get("terminal_reason") == "budget_exhausted" or payload.get("subtype") == "error_max_budget_usd"
    return {
        "ok": proc.returncode == 0 and not payload.get("is_error", False),
        "timed_out": False,
        "budget_exhausted": bex,
        "cost_usd": cost,
        "tokens_total": tok,
        "wall_s": wall_s,
        "result": str(payload.get("result") or ""),
    }


def _git_changed_files(repo_dir: Path) -> list[str]:
    p = subprocess.run(["git", "-C", str(repo_dir), "status", "--porcelain"], capture_output=True, text=True, check=True)
    files = []
    for ln in p.stdout.splitlines():
        if len(ln) >= 4:
            files.append(ln[3:].strip())
    return files


def _git_diff(repo_dir: Path) -> str:
    return subprocess.run(["git", "-C", str(repo_dir), "diff"], capture_output=True, text=True, check=True).stdout


def _local_pytest(repo_dir: Path) -> tuple[bool, str, float]:
    t0 = time.monotonic()
    p = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=str(repo_dir),
        capture_output=True,
        text=True,
    )
    return p.returncode == 0, (p.stdout + p.stderr).strip(), round(time.monotonic() - t0, 4)


def select_initial_branch(task_prompt: str, repo_dir: Path, policy: str = "prospective_complexity") -> dict:
    """Compute leak-free prospective routing decision before any agent call."""
    t0 = time.monotonic()
    feats = extract_prospective_features(task_prompt, repo_dir)
    if policy == "prospective_complexity":
        cls = classify_prospective_regime(feats)
    elif policy == "heuristic_ast_edges":
        cls = classify_ast_edge_regime(feats)
    else:
        raise ValueError(f"Unknown routing policy: {policy}")
    route_wall = round(time.monotonic() - t0, 6)
    branch_map = {"simple": "A2_fast_with_escalation_guard", "coupled": "xPREE_star", "deep": "D2_star"}
    return {
        "routing_policy": policy,
        "predicted_regime": cls["predicted_regime"],
        "selected_branch": branch_map[cls["predicted_regime"]],
        "complexity_score": cls["complexity_score"],
        "triggered_rules": cls["triggered_rules"],
        "prospective_features": feats,
        "routing_cost_usd": 0.0,
        "routing_wall_s": route_wall,
    }


def should_escalate_simple(local_pytest_ok: bool, changed_files: list[str], escalations_used: int) -> tuple[bool, str]:
    """Deterministic single bounded escalation rule for R_adapt simple branch."""
    if escalations_used >= MAX_ESCALATIONS:
        return False, "escalation_cap_reached"
    src_changed = [f for f in changed_files if not f.startswith("tests/") and not f.startswith(".")]
    if not local_pytest_ok:
        return True, "local_pytest_failed"
    if len(src_changed) > 2:
        return True, f"unexpected_multi_file_scope:{len(src_changed)}"
    return False, "clean_single_pass"


def _zero_cost_ledger() -> dict:
    return {
        "routing_cost_usd": 0.0,
        "exec_cost_usd": 0.0,
        "audit_cost_usd": 0.0,
        "escalation_cost_usd": 0.0,
        "repair_cost_usd": 0.0,
        "verification_cost_usd": 0.0,
        "failed_steps_cost_usd": 0.0,
        "total_cost_usd": 0.0,
        "tokens_total": 0,
        "wall_s": 0.0,
    }


def _record_step(ledger: dict, bucket: str, res: dict) -> None:
    c = float(res.get("cost_usd") or 0.0)
    ledger[bucket] += c
    if not res.get("ok", False):
        ledger["failed_steps_cost_usd"] += c
    ledger["tokens_total"] += int(res.get("tokens_total") or 0)
    ledger["wall_s"] += float(res.get("wall_s") or 0.0)
    ledger["total_cost_usd"] = round(
        ledger["routing_cost_usd"]
        + ledger["exec_cost_usd"]
        + ledger["audit_cost_usd"]
        + ledger["escalation_cost_usd"]
        + ledger["repair_cost_usd"]
        + ledger["verification_cost_usd"],
        8,
    )


def execute_comparator(arm: str, task: dict, repo_dir: Path, max_budget_usd: float = 1.50) -> dict:
    """Execute one OCMA-2 comparator (A2, D0, D2*, R_comp, R_ast, or alias R_adapt) with full cost attribution."""
    if arm not in COMPARATORS and arm not in ROUTING_POLICY_BY_ARM:
        raise ValueError(f"Unknown OCMA-2 comparator: {arm}")
    t_prompt = task["prompt"]
    allowed = sorted(set(task.get("files", {}).keys()) | {"src/*", "tests/*"})
    pytest_hint = "Run `python -B -m pytest -q -p no:cacheprovider` to verify."
    ledger = _zero_cost_ledger()
    route_info = None
    w8_res = None
    triggers = None
    escalations_used = 0
    exhausted = False

    def _rem() -> float:
        return max(0.0, max_budget_usd - ledger["total_cost_usd"])

    def _mark_ex(res: dict) -> None:
        nonlocal exhausted
        exhausted = exhausted or bool(res.get("budget_exhausted", False)) or bool(res.get("timed_out", False))

    def _run_w8_and_bounded_repair(role_bucket: str, worker_report: str = "") -> None:
        nonlocal w8_res, triggers, exhausted
        ok_py, summary_py, py_s = _local_pytest(repo_dir)
        ledger["wall_s"] += py_s
        if _rem() < 0.02:
            exhausted = True
            return
        aud = run_canonical_w8_audit(
            repo_dir=repo_dir,
            task_prompt=t_prompt,
            allowed_paths=allowed,
            diff_text=_git_diff(repo_dir),
            test_summary=summary_py,
            model=MODEL_SUBSTRATE,
            budget_usd=_rem(),
            is_post_patch_review=True,
            worker_report="",
        )
        _record_step(ledger, role_bucket, aud)
        _mark_ex(aud)
        w8_res = aud["w8"]
        triggers = evaluate_repair_triggers(w8_res, gate_pass=ok_py)
        if triggers["should_repair"] and not aud.get("timed_out"):
            if _rem() >= 0.05:
                rep = _run_step(
                    repo_dir,
                    f"Audit triggers fired ({triggers['reasons']}):\n{w8_res.get('findings')}\nTask: {t_prompt}\nFix defects and verify: {pytest_hint}",
                    "Read,Edit,Write,Bash",
                    EXTENDED_PREAMBLE + " Mindset: Builder.",
                    _rem(),
                )
                _record_step(ledger, "repair_cost_usd", rep)
                _mark_ex(rep)
                if _rem() >= 0.02:
                    ok2, sum2, py2_s = _local_pytest(repo_dir)
                    ledger["wall_s"] += py2_s
                    aud2 = run_canonical_w8_audit(
                        repo_dir=repo_dir,
                        task_prompt=t_prompt,
                        allowed_paths=allowed,
                        diff_text=_git_diff(repo_dir),
                        test_summary=sum2,
                        model=MODEL_SUBSTRATE,
                        budget_usd=_rem(),
                        is_post_patch_review=True,
                        worker_report="",
                    )
                    _record_step(ledger, "verification_cost_usd", aud2)
                    _mark_ex(aud2)
                    w8_res = aud2["w8"]
                    triggers = evaluate_repair_triggers(w8_res, gate_pass=ok2)
                else:
                    exhausted = True
            else:
                exhausted = True

    if arm == "A2":
        r = _run_step(repo_dir, f"{t_prompt}\n{pytest_hint}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE, _rem())
        _record_step(ledger, "exec_cost_usd", r)
        _mark_ex(r)
    elif arm == "D0":
        p1 = _run_step(repo_dir, f"Inspect repo and outline fix for:\n{t_prompt}", "Read,Glob,Grep", EXTENDED_PREAMBLE, _rem())
        _record_step(ledger, "exec_cost_usd", p1)
        _mark_ex(p1)
        if _rem() >= 0.02:
            b1 = _run_step(repo_dir, f"Plan:\n{p1['result'][:900]}\nTask: {t_prompt}\n{pytest_hint}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE, _rem())
            _record_step(ledger, "exec_cost_usd", b1)
            _mark_ex(b1)
        else:
            exhausted = True
        if _rem() >= 0.02:
            c1 = _run_step(repo_dir, f"Review edits and fix remaining pytest issues:\n{t_prompt}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE, _rem())
            _record_step(ledger, "exec_cost_usd", c1)
            _mark_ex(c1)
        else:
            exhausted = True
    elif arm == "D2*":
        s1 = _run_step(repo_dir, f"Role: Strategist/Falsifier. List target paths and edge cases:\n{t_prompt}", "Read,Glob,Grep", EXTENDED_PREAMBLE + " Mindset: Strategist & Falsifier.", _rem())
        _record_step(ledger, "exec_cost_usd", s1)
        _mark_ex(s1)
        last_report = ""
        if _rem() >= 0.02:
            b1 = _run_step(repo_dir, f"Role: Builder. Notes:\n{s1['result'][:900]}\nTask: {t_prompt}\n{pytest_hint}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE + " Mindset: Builder.", _rem())
            _record_step(ledger, "exec_cost_usd", b1)
            _mark_ex(b1)
            last_report = b1.get("result", "")
        else:
            exhausted = True
        if _rem() >= 0.03:
            xg = _run_step(repo_dir, f"Role: Reductivist (xGDSS). Check diff & pytest, harden missing edge case or explicit No-op stop.\nTask: {t_prompt}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE + " Mindset: Reductivist.", _rem())
            _record_step(ledger, "exec_cost_usd", xg)
            _mark_ex(xg)
            last_report = xg.get("result", "") or last_report
        else:
            exhausted = True
        _run_w8_and_bounded_repair("audit_cost_usd", worker_report=last_report)
    elif arm in ROUTING_POLICY_BY_ARM:
        route_info = select_initial_branch(t_prompt, repo_dir, policy=ROUTING_POLICY_BY_ARM[arm])
        ledger["routing_cost_usd"] = route_info["routing_cost_usd"]
        ledger["wall_s"] += route_info["routing_wall_s"]
        branch = route_info["selected_branch"]
        if branch == "A2_fast_with_escalation_guard":
            r = _run_step(repo_dir, f"Role: Builder. {t_prompt}\n{pytest_hint}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE, _rem())
            _record_step(ledger, "exec_cost_usd", r)
            _mark_ex(r)
            ok_py, _, py_s = _local_pytest(repo_dir)
            ledger["wall_s"] += py_s
            esc, _ = should_escalate_simple(ok_py, _git_changed_files(repo_dir), escalations_used)
            if esc:
                if _rem() >= 0.04:
                    escalations_used = 1
                    _run_w8_and_bounded_repair("escalation_cost_usd", worker_report=r.get("result", ""))
                else:
                    exhausted = True
        elif branch == "xPREE_star":
            s1 = _run_step(repo_dir, f"Role: Strategist. List target paths & edge cases:\n{t_prompt}", "Read,Glob,Grep", EXTENDED_PREAMBLE + " Mindset: Strategist.", _rem())
            _record_step(ledger, "exec_cost_usd", s1)
            _mark_ex(s1)
            last_report = ""
            if _rem() >= 0.02:
                b1 = _run_step(repo_dir, f"Role: Builder. Notes:\n{s1['result'][:900]}\nTask: {t_prompt}\n{pytest_hint}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE + " Mindset: Builder.", _rem())
                _record_step(ledger, "exec_cost_usd", b1)
                _mark_ex(b1)
                last_report = b1.get("result", "")
            else:
                exhausted = True
            _run_w8_and_bounded_repair("audit_cost_usd", worker_report=last_report)
        else:
            s1 = _run_step(repo_dir, f"Role: Strategist/Falsifier. List target paths & edge cases:\n{t_prompt}", "Read,Glob,Grep", EXTENDED_PREAMBLE + " Mindset: Strategist & Falsifier.", _rem())
            _record_step(ledger, "exec_cost_usd", s1)
            _mark_ex(s1)
            last_report = ""
            if _rem() >= 0.02:
                b1 = _run_step(repo_dir, f"Role: Builder. Notes:\n{s1['result'][:900]}\nTask: {t_prompt}\n{pytest_hint}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE + " Mindset: Builder.", _rem())
                _record_step(ledger, "exec_cost_usd", b1)
                _mark_ex(b1)
                last_report = b1.get("result", "")
            else:
                exhausted = True
            if _rem() >= 0.03:
                xg = _run_step(repo_dir, f"Role: Reductivist (xGDSS). Check diff & pytest, harden missing edge case or explicit No-op stop.\nTask: {t_prompt}", "Read,Edit,Write,Bash", EXTENDED_PREAMBLE + " Mindset: Reductivist.", _rem())
                _record_step(ledger, "exec_cost_usd", xg)
                _mark_ex(xg)
                last_report = xg.get("result", "") or last_report
            else:
                exhausted = True
            _run_w8_and_bounded_repair("audit_cost_usd", worker_report=last_report)

    return {
        "arm": arm,
        "substrate": MODEL_SUBSTRATE,
        "route_info": route_info,
        "escalations_used": escalations_used,
        "max_escalations": MAX_ESCALATIONS,
        "budget_exhausted": exhausted,
        "cost_ledger": ledger,
        "w8_validation": w8_res,
        "repair_triggers": triggers,
    }


def audit_controls() -> dict:
    """Emit parity and isolation audit matrix for OCMA-2 Option 1 comparators."""
    specs = {
        "A2": {"model": MODEL_SUBSTRATE, "tier": "extended", "isolation": list(ISOLATION_FLAGS), "canonical_w8_gate": False, "prospective_router": False, "routing_policy": None, "reductivist_xgdss": False},
        "D0": {"model": MODEL_SUBSTRATE, "tier": "extended", "isolation": list(ISOLATION_FLAGS), "canonical_w8_gate": False, "prospective_router": False, "routing_policy": None, "reductivist_xgdss": False},
        "D2*": {"model": MODEL_SUBSTRATE, "tier": "extended", "isolation": list(ISOLATION_FLAGS), "canonical_w8_gate": True, "prospective_router": False, "routing_policy": None, "reductivist_xgdss": True},
        "R_comp": {"model": MODEL_SUBSTRATE, "tier": "extended", "isolation": list(ISOLATION_FLAGS), "canonical_w8_gate": True, "prospective_router": True, "routing_policy": "prospective_complexity", "reductivist_xgdss": "conditional_deep"},
        "R_ast": {"model": MODEL_SUBSTRATE, "tier": "extended", "isolation": list(ISOLATION_FLAGS), "canonical_w8_gate": True, "prospective_router": True, "routing_policy": "heuristic_ast_edges", "reductivist_xgdss": "conditional_deep"},
    }
    return {
        "comparators": specs,
        "parity_checks": {
            "all_same_model_substrate": len({v["model"] for v in specs.values()}) == 1,
            "all_extended_tier": all(v["tier"] == "extended" for v in specs.values()),
            "all_same_isolation": all(v["isolation"] == list(ISOLATION_FLAGS) for v in specs.values()),
            "d2_star_isolates_w8_fix": specs["D2*"]["canonical_w8_gate"] and not specs["D2*"]["prospective_router"],
            "dual_routing_policies_present": specs["R_comp"]["prospective_router"] and specs["R_ast"]["prospective_router"],
            "r_adapt_bounded_escalation_1": MAX_ESCALATIONS == 1,
        },
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit-controls", action="store_true")
    args = ap.parse_args(argv)
    if args.audit_controls:
        print(json.dumps(audit_controls(), indent=2))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
