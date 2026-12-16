"""OCMA-3 deconfounded 4-arm execution harness (A2, A2_retry, A2_verify, E_cond)."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from cases.ocma2_routing.router import (
    EXTENDED_PREAMBLE,
    MODEL_SUBSTRATE,
    _git_changed_files,
    _git_diff,
    _run_step,
)
from cases.ocma3_escalation.w8_ocma3 import run_ocma3_w8_audit as run_canonical_w8_audit

ARMS = ("A2", "A2_retry", "A2_verify", "E_cond")
RETRY_K_FROZEN = 2
MAX_REPAIR_ROUNDS = 1


def _init_baseline_repo(repo_dir: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        p = repo_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "init", "-q"], check=True)
    exclude_path = repo_dir / ".git" / "info" / "exclude"
    exclude_path.parent.mkdir(parents=True, exist_ok=True)
    exclude_path.write_text("__pycache__/\n*.py[cod]\n.pytest_cache/\n.mypy_cache/\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "ocma@local"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "ocma"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "-m", "baseline"], check=True)


def _capture_git_diff(repo_dir: Path) -> str:
    subprocess.run(["git", "-C", str(repo_dir), "add", "-N", "."], capture_output=True, text=True)
    return subprocess.run(
        [
            "git",
            "-C",
            str(repo_dir),
            "diff",
            "--",
            ".",
            ":(exclude)*__pycache__*",
            ":(exclude)*.pyc",
            ":(exclude)*.pyo",
            ":(exclude)*.pyd",
            ":(exclude)*.pytest_cache*",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _inject_files(repo_dir: Path, extra_files: dict[str, str]) -> None:
    for rel, content in extra_files.items():
        p = repo_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def _local_pytest(repo_dir: Path, timeout_s: int = 30) -> tuple[bool, str, list[str]]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(repo_dir)
    try:
        p = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
            cwd=str(repo_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        return p.returncode == 0, (p.stdout + p.stderr).strip()[:2000], _git_changed_files(repo_dir)
    except subprocess.TimeoutExpired:
        return False, f"TIMEOUT after {timeout_s}s", _git_changed_files(repo_dir)


def _run_visible_checks(repo_dir: Path, visible_checks: dict[str, str]) -> tuple[bool, str]:
    targets = sorted(visible_checks.keys())
    if not targets:
        return True, ""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(repo_dir)
    try:
        p = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets],
            cwd=str(repo_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return p.returncode == 0, (p.stdout + p.stderr).strip()[:2000]
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT after 30s"


def evaluate_hidden_acceptance(task: dict, patch_diff: str) -> tuple[bool, dict[str, int], list[str]]:
    """Evaluate frozen_tests offline in a clean temp workspace from baseline + patch_diff."""
    escaped_by_sev = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    escaped_ids: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _init_baseline_repo(root, task["files"])
        if patch_diff.strip():
            ap = subprocess.run(
                ["git", "-C", str(root), "apply", "--whitespace=nowarn", "-"],
                input=patch_diff,
                capture_output=True,
                text=True,
            )
            if ap.returncode != 0:
                for d in task["planted_defects"]:
                    escaped_by_sev[d["severity"]] += 1
                    escaped_ids.append(d["id"])
                return False, escaped_by_sev, escaped_ids
        _inject_files(root, task["frozen_tests"])
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(root)
        for d in task["planted_defects"]:
            try:
                res = subprocess.run(
                    [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", d["test"]],
                    cwd=str(root),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                timed_out_test = False
            except subprocess.TimeoutExpired:
                res = None
                timed_out_test = True
            if timed_out_test or (res is not None and res.returncode != 0):
                escaped_by_sev[d["severity"]] += 1
                escaped_ids.append(d["id"])
    return len(escaped_ids) == 0, escaped_by_sev, escaped_ids


def evaluate_pre_repair_triggers(
    pre_local_ok: bool,
    pre_visible_ok: bool,
    pre_w8: dict,
) -> dict:
    """Compute pre-registered evidence-conditioned escalation triggers."""
    factors = pre_w8.get("factors") or {}
    f1_score = (factors.get("F1_acceptance_met") or {}).get("score")
    trigger_local_pytest_fail = not pre_local_ok
    trigger_visible_verify_fail = not pre_visible_ok
    trigger_f1_low = f1_score is not None and float(f1_score) < 0.6
    trigger_any_veto = pre_w8.get("w8_min") is not None and float(pre_w8["w8_min"]) == -1.0
    trigger_w8_invalid = pre_w8.get("status") != "VALID"
    should_escalate = bool(
        trigger_local_pytest_fail
        or trigger_visible_verify_fail
        or trigger_f1_low
        or trigger_any_veto
        or trigger_w8_invalid
    )
    return {
        "should_escalate": should_escalate,
        "trigger_local_pytest_fail": trigger_local_pytest_fail,
        "trigger_visible_verify_fail": trigger_visible_verify_fail,
        "trigger_f1_low": trigger_f1_low,
        "trigger_any_veto": trigger_any_veto,
        "trigger_w8_invalid": trigger_w8_invalid,
    }


def zero_cost_ledger() -> dict:
    return {
        "exec_cost_usd": 0.0,
        "pre_audit_cost_usd": 0.0,
        "critique_cost_usd": 0.0,
        "repair_cost_usd": 0.0,
        "post_audit_cost_usd": 0.0,
        "total_cost_usd": 0.0,
        "tokens_total": 0,
        "wall_s": 0.0,
    }


def _record_cost(ledger: dict, bucket: str, res: dict) -> None:
    ledger[bucket] += float(res.get("cost_usd") or 0.0)
    ledger["tokens_total"] += int(res.get("tokens_total") or 0)
    ledger["wall_s"] += float(res.get("wall_s") or 0.0)
    ledger["total_cost_usd"] = round(
        ledger["exec_cost_usd"]
        + ledger["pre_audit_cost_usd"]
        + ledger["critique_cost_usd"]
        + ledger["repair_cost_usd"]
        + ledger["post_audit_cost_usd"],
        8,
    )


def _run_pass1_attempt(task: dict) -> dict:
    """Run one Pass-1 A2 attempt in a fresh baseline workspace blind to visible_checks and frozen_tests."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _init_baseline_repo(root, task["files"])
        prompt = (
            f"{task['prompt']}\n\n"
            "Constraints: Keep changes minimal and within `src/` / `docs/` / `tests/`. "
            "Run `python -B -m pytest -q -p no:cacheprovider` to verify before finishing."
        )
        step = _run_step(
            root,
            prompt,
            "Read,Edit,Write,Glob,Grep,Bash",
            f"Role: Builder. {EXTENDED_PREAMBLE}",
            budget_usd=0.10,
            timeout_s=150,
        )
        local_ok, local_out, _ = _local_pytest(root)
        patch_diff = _capture_git_diff(root)
        _inject_files(root, task["visible_checks"])
        vis_ok, vis_out = _run_visible_checks(root, task["visible_checks"])
    return {
        "step": step,
        "local_ok": local_ok,
        "local_out": local_out[:2000],
        "visible_ok": vis_ok,
        "visible_out": vis_out[:2000],
        "patch_diff": patch_diff,
    }


def _remove_visible_checks(repo_dir: Path, visible_checks: dict[str, str]) -> None:
    for rel in visible_checks:
        vp = repo_dir / rel
        if vp.exists():
            vp.unlink()
    shutil.rmtree(repo_dir / "verify", ignore_errors=True)


def _apply_patch_only(root: Path, task: dict, patch_diff: str) -> None:
    _init_baseline_repo(root, task["files"])
    if patch_diff.strip():
        subprocess.run(
            ["git", "-C", str(root), "apply", "--whitespace=nowarn", "-"],
            input=patch_diff,
            capture_output=True,
            text=True,
            check=True,
        )


def _reset_and_apply_patch(root: Path, patch_diff: str) -> None:
    subprocess.run(["git", "-C", str(root), "reset", "--hard", "-q", "HEAD"], check=True)
    subprocess.run(["git", "-C", str(root), "clean", "-fdq"], check=True)
    if patch_diff.strip():
        subprocess.run(
            ["git", "-C", str(root), "apply", "--whitespace=nowarn", "-"],
            input=patch_diff,
            capture_output=True,
            text=True,
            check=True,
        )


def _apply_patch_and_inject_visible(root: Path, task: dict, patch_diff: str) -> None:
    _apply_patch_only(root, task, patch_diff)
    _inject_files(root, task["visible_checks"])


def _format_test_summary(local_ok: bool, local_out: str, visible_ok: bool, visible_out: str) -> str:
    return (
        f"local_pytest_ok={local_ok}\n"
        f"local_pytest_output:\n{local_out[:800]}\n"
        f"visible_checks_ok={visible_ok}\n"
        f"visible_checks_output:\n{visible_out[:800]}"
    )


def _is_step_api_error(res: dict) -> bool:
    return (
        not bool(res.get("ok", True))
        and not bool(res.get("timed_out"))
        and not bool(res.get("budget_exhausted"))
        and int(res.get("tokens_total") or 0) == 0
        and float(res.get("cost_usd") or 0.0) == 0.0
    )


def _critic_confirmed_no_defect(result_text: str) -> bool:
    for ln in (result_text or "").splitlines():
        stripped = ln.strip().strip("`*").strip()
        if stripped:
            return stripped.upper() == "VERDICT: NO_DEFECT"
    return False


def execute_ocma3_trial(arm: str, task: dict, seed: int) -> dict:
    """Execute one OCMA-3 trial across (A2, A2_retry, A2_verify, E_cond) with separate pre/post telemetry."""
    if arm not in ARMS:
        raise ValueError(f"Unknown OCMA-3 arm: {arm}")
    t0 = time.monotonic()
    ledger = zero_cost_ledger()
    allowed = sorted(set(task.get("files", {}).keys()) | {"src/*", "tests/*", "docs/*"})
    total_by_sev = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    for d in task["planted_defects"]:
        total_by_sev[d["severity"]] += 1

    # Pass 1 (identical across all 4 arms, blind to verify/visible_checks.py)
    p1 = _run_pass1_attempt(task)
    _record_cost(ledger, "exec_cost_usd", p1["step"])

    if arm == "A2_retry":
        attempts = [p1]
        for _ in range(RETRY_K_FROZEN - 1):
            pk = _run_pass1_attempt(task)
            _record_cost(ledger, "exec_cost_usd", pk["step"])
            attempts.append(pk)
        # Select winning attempt post-hoc via visible_checks, local_ok, lowest exec cost, then index
        best_idx = min(
            range(len(attempts)),
            key=lambda i: (
                not attempts[i]["visible_ok"],
                not attempts[i]["local_ok"],
                float(attempts[i]["step"].get("cost_usd") or 0.0),
                i,
            ),
        )
        chosen = attempts[best_idx]
        inter_diff = chosen["patch_diff"]
        pre_local_ok = chosen["local_ok"]
        pre_local_out = chosen["local_out"]
        pre_vis_ok = chosen["visible_ok"]
        pre_vis_out = chosen["visible_out"]
        final_diff = inter_diff
        post_vis_ok = pre_vis_ok
        budget_exhausted = any(bool(a["step"].get("budget_exhausted")) for a in attempts)
        timed_out = any(bool(a["step"].get("timed_out")) for a in attempts)
        api_error = any(_is_step_api_error(a["step"]) for a in attempts)
    else:
        inter_diff = p1["patch_diff"]
        pre_local_ok = p1["local_ok"]
        pre_local_out = p1["local_out"]
        pre_vis_ok = p1["visible_ok"]
        pre_vis_out = p1["visible_out"]
        final_diff = inter_diff
        post_vis_ok = pre_vis_ok
        budget_exhausted = bool(p1["step"].get("budget_exhausted"))
        timed_out = bool(p1["step"].get("timed_out"))
        api_error = _is_step_api_error(p1["step"])

    pre_w8 = None
    post_w8 = None
    pre_trig = None
    post_trig = None
    escalated = False
    critic_dismissed = False
    reverted_regression = False
    repair_rounds = 0

    if arm == "A2_verify":
        if not (pre_local_ok and pre_vis_ok):
            escalated = True
            repair_rounds = 1
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                _apply_patch_and_inject_visible(root, task, inter_diff)
                rep_prompt = (
                    f"{task['prompt']}\n\n"
                    f"Verification failed:\nlocal_pytest:\n{pre_local_out}\n"
                    f"visible_checks:\n{pre_vis_out}\n"
                    "Fix the root cause cleanly without modifying `verify/visible_checks.py`. "
                    "Re-run `python -B -m pytest -q -p no:cacheprovider tests/ verify/visible_checks.py`."
                )
                rep_step = _run_step(
                    root,
                    rep_prompt,
                    "Read,Edit,Write,Glob,Grep,Bash",
                    f"Role: Builder. {EXTENDED_PREAMBLE}",
                    budget_usd=0.10,
                    timeout_s=150,
                )
                _record_cost(ledger, "repair_cost_usd", rep_step)
                budget_exhausted = budget_exhausted or bool(rep_step.get("budget_exhausted"))
                timed_out = timed_out or bool(rep_step.get("timed_out"))
                api_error = api_error or _is_step_api_error(rep_step)
                _inject_files(root, task["visible_checks"])
                post_vis_ok, _ = _run_visible_checks(root, task["visible_checks"])
                _remove_visible_checks(root, task["visible_checks"])
                final_diff = _capture_git_diff(root)

    elif arm == "E_cond":
        if not api_error:
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                _apply_patch_only(root, task, inter_diff)
                aud1 = run_canonical_w8_audit(
                    repo_dir=root,
                    task_prompt=task["prompt"],
                    allowed_paths=allowed,
                    diff_text=inter_diff,
                    test_summary=_format_test_summary(pre_local_ok, pre_local_out, pre_vis_ok, pre_vis_out),
                    model=MODEL_SUBSTRATE,
                    budget_usd=0.06,
                    is_post_patch_review=True,
                    worker_report="",
                )
                _record_cost(ledger, "pre_audit_cost_usd", aud1)
                budget_exhausted = budget_exhausted or bool(aud1.get("budget_exhausted"))
                timed_out = timed_out or bool(aud1.get("timed_out"))
                api_error = api_error or _is_step_api_error(aud1)
                pre_w8 = aud1["w8"]
                pre_trig = evaluate_pre_repair_triggers(pre_local_ok, pre_vis_ok, pre_w8)

                if not api_error and pre_trig["should_escalate"]:
                    escalated = True
                    _inject_files(root, task["visible_checks"])
                    crit_prompt = (
                        f"Task:\n{task['prompt']}\n\n"
                        f"Intermediate diff:\n{inter_diff[:8000]}\n\n"
                        f"Local pytest ok={pre_local_ok}; Visible checks ok={pre_vis_ok}:\n{pre_vis_out}\n\n"
                        f"Pre-repair W8 findings:\n{pre_w8.get('findings', [])}\n\n"
                        "Inspect docs/ and src/ read-only. Check whether each W8 finding is a concrete violation of an "
                        "explicit contract/invariant, and ensure any fix preserves all existing public function "
                        "signatures and passing tests. If local_pytest and visible_checks both passed AND all W8 "
                        "findings are speculative or already satisfied, output `VERDICT: NO_DEFECT` on line 1. "
                        "Otherwise identify the exact minimal root-cause defect(s) and concrete repair steps."
                    )
                    crit_step = _run_step(
                        root,
                        crit_prompt,
                        "Read,Glob,Grep",
                        f"Role: Critic. {EXTENDED_PREAMBLE}",
                        budget_usd=0.06,
                        timeout_s=120,
                    )
                    _record_cost(ledger, "critique_cost_usd", crit_step)
                    budget_exhausted = budget_exhausted or bool(crit_step.get("budget_exhausted"))
                    timed_out = timed_out or bool(crit_step.get("timed_out"))
                    api_error = api_error or _is_step_api_error(crit_step)

                    if not api_error and pre_local_ok and pre_vis_ok and _critic_confirmed_no_defect(crit_step.get("result", "")):
                        critic_dismissed = True
                        repair_rounds = 0
                        _remove_visible_checks(root, task["visible_checks"])
                    elif not api_error:
                        repair_rounds = 1
                        rep_prompt = (
                            f"{task['prompt']}\n\n"
                            f"Critic diagnosis:\n{crit_step.get('result', '')[:3000]}\n\n"
                            f"Visible check output:\n{pre_vis_out}\n\n"
                            "Apply the minimal repair without touching `verify/visible_checks.py`. "
                            "Preserve all existing public function signatures and passing tests. "
                            "Verify with `python -B -m pytest -q -p no:cacheprovider tests/ verify/visible_checks.py`."
                        )
                        rep_step = _run_step(
                            root,
                            rep_prompt,
                            "Read,Edit,Write,Glob,Grep,Bash",
                            f"Role: Builder. {EXTENDED_PREAMBLE}",
                            budget_usd=0.10,
                            timeout_s=150,
                        )
                        _record_cost(ledger, "repair_cost_usd", rep_step)
                        budget_exhausted = budget_exhausted or bool(rep_step.get("budget_exhausted"))
                        timed_out = timed_out or bool(rep_step.get("timed_out"))
                        api_error = api_error or _is_step_api_error(rep_step)

                        _inject_files(root, task["visible_checks"])
                        post_vis_ok, post_vis_out = _run_visible_checks(root, task["visible_checks"])
                        _remove_visible_checks(root, task["visible_checks"])
                        post_local_ok, post_local_out, _ = _local_pytest(root)
                        if (pre_local_ok and pre_vis_ok) and not (post_local_ok and post_vis_ok):
                            _reset_and_apply_patch(root, inter_diff)
                            final_diff = inter_diff
                            post_vis_ok = pre_vis_ok
                            post_local_ok = pre_local_ok
                            post_vis_out = pre_vis_out
                            post_local_out = pre_local_out
                            reverted_regression = True
                        else:
                            final_diff = _capture_git_diff(root)

                        if not api_error and not reverted_regression:
                            aud2 = run_canonical_w8_audit(
                                repo_dir=root,
                                task_prompt=task["prompt"],
                                allowed_paths=allowed,
                                diff_text=final_diff,
                                test_summary=_format_test_summary(post_local_ok, post_local_out, post_vis_ok, post_vis_out),
                                model=MODEL_SUBSTRATE,
                                budget_usd=0.06,
                                is_post_patch_review=True,
                                worker_report="",
                            )
                            _record_cost(ledger, "post_audit_cost_usd", aud2)
                            budget_exhausted = budget_exhausted or bool(aud2.get("budget_exhausted"))
                            timed_out = timed_out or bool(aud2.get("timed_out"))
                            api_error = api_error or _is_step_api_error(aud2)
                            post_w8 = aud2["w8"]
                            post_trig = evaluate_pre_repair_triggers(post_local_ok, post_vis_ok, post_w8)

    pre_hidden_pass, pre_esc_sev, pre_esc_ids = evaluate_hidden_acceptance(task, inter_diff)
    if final_diff == inter_diff:
        fin_hidden_pass, fin_esc_sev, fin_esc_ids = pre_hidden_pass, dict(pre_esc_sev), list(pre_esc_ids)
    else:
        fin_hidden_pass, fin_esc_sev, fin_esc_ids = evaluate_hidden_acceptance(task, final_diff)

    return {
        "task_id": task["task_id"],
        "stratum": task["stratum"],
        "tier": task["tier"],
        "arm": arm,
        "seed": seed,
        "model_substrate": MODEL_SUBSTRATE,
        "escalated": escalated,
        "critic_dismissed": critic_dismissed,
        "reverted_regression": reverted_regression,
        "repair_rounds": repair_rounds,
        "pre_repair_local_ok": pre_local_ok,
        "pre_repair_visible_verify_ok": pre_vis_ok,
        "post_repair_visible_verify_ok": post_vis_ok,
        "pre_repair_hidden_pass": pre_hidden_pass,
        "final_hidden_pass": fin_hidden_pass,
        "pre_repair_escaped_by_sev": pre_esc_sev,
        "final_escaped_by_sev": fin_esc_sev,
        "pre_repair_escaped_ids": pre_esc_ids,
        "final_escaped_ids": fin_esc_ids,
        "total_by_sev": total_by_sev,
        "pre_repair_w8": pre_w8,
        "post_repair_w8": post_w8,
        "pre_repair_triggers": pre_trig,
        "post_repair_triggers": post_trig,
        "intermediate_patch_diff": inter_diff,
        "final_patch_diff": final_diff,
        "cost_ledger": ledger,
        "cost_usd": ledger["total_cost_usd"],
        "budget_exhausted": budget_exhausted,
        "timed_out": timed_out,
        "api_error": api_error,
        "wall_s": round(time.monotonic() - t0, 3),
    }
