"""OCMA-3 v2 deconfounded 5-arm execution harness with executable falsification (E_cond_v2) and A2_self_test."""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from cases.ocma2_routing.router import EXTENDED_PREAMBLE, MODEL_SUBSTRATE, _run_step
from cases.ocma3_escalation.harness import (
    RETRY_K_FROZEN,
    _apply_patch_and_inject_visible,
    _apply_patch_only,
    _capture_git_diff,
    _init_baseline_repo,
    _inject_files,
    _is_step_api_error,
    _local_pytest,
    _remove_visible_checks,
    _reset_and_apply_patch,
    _run_pass1_attempt,
    _run_visible_checks,
    evaluate_hidden_acceptance,
)

ARMS_V2 = ("A2", "A2_retry", "A2_verify", "A2_self_test", "E_cond_v2")

_SYNTAX_OR_IMPORT_RE = re.compile(
    r"\b(?:SyntaxError|IndentationError|ImportError|ModuleNotFoundError)\b|fixture '[^']+' not found"
)
_FILE_FRAME_RE = re.compile(r'^(?:File "([^"]+)", line \d+|([^\s:]+\.py):\d+: in )', re.MULTILINE)
_EXC_LINE_RE = re.compile(r"^E\s+(TypeError|AttributeError|NameError):", re.MULTILINE)
_SUMMARY_SPLIT_RE = re.compile(r"^=+ short test summary info =+", re.MULTILINE)
_FAILURE_BLOCK_SPLIT_RE = re.compile(r"^_+ .+? _+$", re.MULTILINE)


def zero_cost_ledger_v2() -> dict:
    return {
        "exec_cost_usd": 0.0,
        "falsifier_cost_usd": 0.0,
        "self_test_cost_usd": 0.0,
        "repair_cost_usd": 0.0,
        "total_cost_usd": 0.0,
        "tokens_total": 0,
        "wall_s": 0.0,
    }


def _record_cost_v2(ledger: dict, bucket: str, res: dict) -> None:
    ledger[bucket] += float(res.get("cost_usd") or 0.0)
    ledger["tokens_total"] += int(res.get("tokens_total") or 0)
    ledger["wall_s"] += float(res.get("wall_s") or 0.0)
    ledger["total_cost_usd"] = round(
        ledger["exec_cost_usd"]
        + ledger["falsifier_cost_usd"]
        + ledger["self_test_cost_usd"]
        + ledger["repair_cost_usd"],
        8,
    )


def _classify_falsifier_outcome(returncode: int, output: str, timed_out: bool) -> str:
    """Classify harness-owned pytest execution of a falsifier script per failure block."""
    if timed_out:
        return "TIMEOUT"
    if returncode == 0:
        return "NO_COUNTEREXAMPLE"
    if returncode in (2, 3, 4, 5):
        return "INVALID_TEST"
    if _SYNTAX_OR_IMPORT_RE.search(output):
        return "INVALID_TEST"
    body = _SUMMARY_SPLIT_RE.split(output, maxsplit=1)[0]
    parts = _FAILURE_BLOCK_SPLIT_RE.split(body)
    blocks = parts[1:] if len(parts) > 1 else [body]
    for blk in blocks:
        frames = [m[0] or m[1] for m in _FILE_FRAME_RE.findall(blk)]
        last_frame = frames[-1] if frames else ""
        if "test_falsify.py" in last_frame and _EXC_LINE_RE.search(blk):
            return "INVALID_TEST"
    return "VALIDATED_COUNTEREXAMPLE"


def run_falsifier_probe(task: dict, patch_diff: str, falsify_code: str, timeout_s: int = 15) -> tuple[str, str]:
    """Execute falsify_code in a clean baseline + patch_diff workspace outside the repo."""
    if not falsify_code.strip():
        return "NO_COUNTEREXAMPLE", ""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        repo_dir = base / "repo"
        ext_dir = base / "ext"
        repo_dir.mkdir(parents=True, exist_ok=True)
        ext_dir.mkdir(parents=True, exist_ok=True)
        try:
            _apply_patch_only(repo_dir, task, patch_diff)
        except subprocess.CalledProcessError as e:
            return "INVALID_TEST", f"patch apply failed: {e}"
        ext_test = ext_dir / "test_falsify.py"
        ext_test.write_text(falsify_code, encoding="utf-8")
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(repo_dir)
        try:
            p = subprocess.run(
                [sys.executable, "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", str(ext_test)],
                cwd=str(repo_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            full_out = (p.stdout + "\n" + p.stderr).strip()
            return _classify_falsifier_outcome(p.returncode, full_out, timed_out=False), full_out[:2500]
        except subprocess.TimeoutExpired:
            return "TIMEOUT", f"TIMEOUT after {timeout_s}s"


def _reference_patch_to_diff(task: dict) -> str:
    """Materialize task['reference_patch'] as a unified git diff."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _init_baseline_repo(root, task["files"])
        for rel, content in task["reference_patch"].items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        return _capture_git_diff(root)


def _compute_causal_localization(
    task: dict,
    inter_diff: str,
    falsifier_code: str,
    falsifier_output: str,
    pre_esc_ids: list[str],
    fin_esc_ids: list[str],
    falsifier_valid: bool | None,
) -> dict:
    """Compute file-level and single-defect causal localization metrics against reference_patch."""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        cand_dir = base / "cand"
        ref_dir = base / "ref"
        cand_dir.mkdir(parents=True, exist_ok=True)
        ref_dir.mkdir(parents=True, exist_ok=True)
        _apply_patch_only(cand_dir, task, inter_diff)
        _init_baseline_repo(ref_dir, task["files"])
        for rel, content in task["reference_patch"].items():
            p = ref_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")

        all_src = sorted(
            {
                rel
                for d in (cand_dir, ref_dir)
                for p in (d / "src").rglob("*.py")
                for rel in [p.relative_to(d).as_posix()]
            }
        )
        defective_files = []
        for rel in all_src:
            c_txt = (cand_dir / rel).read_text(encoding="utf-8", errors="replace") if (cand_dir / rel).is_file() else None
            r_txt = (ref_dir / rel).read_text(encoding="utf-8", errors="replace") if (ref_dir / rel).is_file() else None
            if c_txt != r_txt:
                defective_files.append(rel)

    blob = f"{falsifier_code}\n{falsifier_output}"
    if not falsifier_code.strip():
        targets_defective: bool | None = None
    elif not defective_files:
        targets_defective = False
    else:
        targets_defective = any(
            re.search(rf"\b{re.escape(Path(f).stem)}\b", blob) is not None
            for f in defective_files
        )

    return {
        "defective_files": defective_files,
        "falsifier_targets_defective_module": targets_defective,
        "valid_counterexample_single_escaped_defect": bool(falsifier_valid) and len(pre_esc_ids) == 1,
        "eliminated_defect_ids": sorted(set(pre_esc_ids) - set(fin_esc_ids)),
        "newly_introduced_defect_ids": sorted(set(fin_esc_ids) - set(pre_esc_ids)),
    }


def _run_e_cond_v2_path_b(
    task: dict,
    inter_diff: str,
    pre_local_ok: bool,
    pre_vis_ok: bool,
    ledger: dict,
) -> dict:
    """Execute Path B (Adversarial Falsifier + guarded Repairer + offline reference validation)."""
    final_diff = inter_diff
    post_local_ok = pre_local_ok
    post_vis_ok = pre_vis_ok
    post_falsifier_ok: bool | None = None
    escalated = False
    trigger_reason = "none"
    repair_rounds = 0
    reverted_regression = False
    falsifier_code = ""
    falsifier_passes_reference: bool | None = None
    falsifier_valid_counterexample = False
    falsifier_bogus_counterexample = False
    budget_exhausted = False
    timed_out = False
    api_error = False

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        f_repo = base / "repo"
        ext_dir = base / "ext"
        f_repo.mkdir(parents=True, exist_ok=True)
        ext_dir.mkdir(parents=True, exist_ok=True)
        _apply_patch_only(f_repo, task, inter_diff)
        falsify_path = ext_dir / "test_falsify.py"
        falsify_prompt = (
            f"Adversarial Falsifier task: inspect `docs/spec.md`, `src/` public APIs, and the current diff "
            f"against baseline to find any genuine specification violation (including omission bugs).\n\n"
            f"TASK:\n{task['prompt']}\n\n"
            f"GIT DIFF:\n{inter_diff[:6000]}\n\n"
            f"Write at most 5 concise, deterministic, specification-grounded pytest functions "
            f"(metamorphic, boundary, or small-N differential checks citing the exact `docs/spec.md` clause "
            f"in each docstring) to `{falsify_path}` (strictly outside the repository). "
            f"Do NOT modify any file inside `src/` or `tests/`. Run pytest on `{falsify_path}` with "
            f"`PYTHONPATH={f_repo}` to verify your test syntax. If no genuine spec violation exists, "
            f"leave `{falsify_path}` absent or passing."
        )
        f_step = _run_step(
            f_repo,
            falsify_prompt,
            "Read,Glob,Grep,Write,Bash",
            "Role: Adversarial Falsifier. Test strictly against docs/spec.md; never invent undocumented requirements.",
            budget_usd=0.04,
            timeout_s=90,
        )
        _record_cost_v2(ledger, "falsifier_cost_usd", f_step)
        budget_exhausted = budget_exhausted or bool(f_step.get("budget_exhausted"))
        timed_out = timed_out or bool(f_step.get("timed_out"))
        api_error = api_error or _is_step_api_error(f_step)
        if falsify_path.is_file():
            falsifier_code = falsify_path.read_text(encoding="utf-8", errors="replace")

    falsifier_status, falsifier_output = run_falsifier_probe(task, inter_diff, falsifier_code, timeout_s=15)

    if falsifier_status == "VALIDATED_COUNTEREXAMPLE":
        escalated = True
        trigger_reason = "falsifier_counterexample"
        repair_rounds = 1
        with tempfile.TemporaryDirectory() as td:
            r_repo = Path(td)
            _apply_patch_only(r_repo, task, inter_diff)
            rep_prompt = (
                f"{task['prompt']}\n\n"
                f"An independent specification-grounded falsification test failed on the current patch.\n"
                f"Falsification test:\n```python\n{falsifier_code[:8000]}\n```\n\n"
                f"Harness pytest output:\n{falsifier_output[:1500]}\n\n"
                f"Consult `docs/spec.md` and fix the root cause in `src/` cleanly without touching `tests/`. "
                f"Re-run `python -B -m pytest -q -p no:cacheprovider` before finishing."
            )
            rep = _run_step(
                r_repo,
                rep_prompt,
                "Read,Edit,Write,Glob,Grep,Bash",
                f"Role: Repairer. {EXTENDED_PREAMBLE}",
                budget_usd=0.08,
                timeout_s=150,
            )
            _record_cost_v2(ledger, "repair_cost_usd", rep)
            budget_exhausted = budget_exhausted or bool(rep.get("budget_exhausted"))
            timed_out = timed_out or bool(rep.get("timed_out"))
            api_error = api_error or _is_step_api_error(rep)
            cand_diff = _capture_git_diff(r_repo)
            post_local_ok, _, _ = _local_pytest(r_repo)

        with tempfile.TemporaryDirectory() as vtd:
            v_repo = Path(vtd)
            try:
                _apply_patch_and_inject_visible(v_repo, task, cand_diff)
                post_vis_ok, _ = _run_visible_checks(v_repo, task["visible_checks"])
            except subprocess.CalledProcessError:
                post_vis_ok = False

        post_f_status, _ = run_falsifier_probe(task, cand_diff, falsifier_code, timeout_s=15)
        post_falsifier_ok = post_f_status == "NO_COUNTEREXAMPLE"

        if post_local_ok and post_vis_ok and post_falsifier_ok:
            final_diff = cand_diff
        else:
            reverted_regression = True
            final_diff = inter_diff
            post_local_ok = pre_local_ok
            post_vis_ok = pre_vis_ok
            post_falsifier_ok = False

    if falsifier_status == "VALIDATED_COUNTEREXAMPLE":
        ref_diff = _reference_patch_to_diff(task)
        ref_status, _ = run_falsifier_probe(task, ref_diff, falsifier_code, timeout_s=15)
        falsifier_passes_reference = ref_status == "NO_COUNTEREXAMPLE"
        falsifier_valid_counterexample = bool(falsifier_passes_reference)
        falsifier_bogus_counterexample = not bool(falsifier_passes_reference)

    return {
        "final_diff": final_diff,
        "post_local_ok": post_local_ok,
        "post_vis_ok": post_vis_ok,
        "post_falsifier_ok": post_falsifier_ok,
        "escalated": escalated,
        "trigger_reason": trigger_reason,
        "repair_rounds": repair_rounds,
        "reverted_regression": reverted_regression,
        "falsifier_code": falsifier_code,
        "falsifier_status": falsifier_status,
        "falsifier_output": falsifier_output,
        "falsifier_passes_reference": falsifier_passes_reference,
        "falsifier_valid_counterexample": falsifier_valid_counterexample,
        "falsifier_bogus_counterexample": falsifier_bogus_counterexample,
        "budget_exhausted": budget_exhausted,
        "timed_out": timed_out,
        "api_error": api_error,
    }


def execute_ocma3_v2_trial(arm: str, task: dict, seed: int) -> dict:
    """Execute one OCMA-3 v2 trial across (A2, A2_retry, A2_verify, A2_self_test, E_cond_v2)."""
    if arm not in ARMS_V2:
        raise ValueError(f"Unknown OCMA-3 v2 arm: {arm}")
    t0 = time.monotonic()
    ledger = zero_cost_ledger_v2()
    total_by_sev = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    for d in task["planted_defects"]:
        total_by_sev[d["severity"]] += 1

    # Pass 1 (identical across all 5 arms, blind to verify/visible_checks.py)
    p1 = _run_pass1_attempt(task)
    _record_cost_v2(ledger, "exec_cost_usd", p1["step"])

    if arm == "A2_retry":
        attempts = [p1]
        for _ in range(RETRY_K_FROZEN - 1):
            pk = _run_pass1_attempt(task)
            _record_cost_v2(ledger, "exec_cost_usd", pk["step"])
            attempts.append(pk)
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
        budget_exhausted = any(bool(a["step"].get("budget_exhausted")) for a in attempts)
        timed_out = any(bool(a["step"].get("timed_out")) for a in attempts)
        api_error = any(_is_step_api_error(a["step"]) for a in attempts)
    else:
        inter_diff = p1["patch_diff"]
        pre_local_ok = p1["local_ok"]
        pre_local_out = p1["local_out"]
        pre_vis_ok = p1["visible_ok"]
        pre_vis_out = p1["visible_out"]
        budget_exhausted = bool(p1["step"].get("budget_exhausted"))
        timed_out = bool(p1["step"].get("timed_out"))
        api_error = _is_step_api_error(p1["step"])

    final_diff = inter_diff
    post_local_ok = pre_local_ok
    post_vis_ok = pre_vis_ok
    escalated = False
    trigger_reason = "none"
    repair_rounds = 0
    reverted_regression = False

    falsifier_code = ""
    falsifier_status = "NOT_RUN"
    falsifier_output = ""
    falsifier_passes_reference: bool | None = None
    falsifier_valid_counterexample = False
    falsifier_bogus_counterexample = False
    post_falsifier_ok: bool | None = None

    if arm == "A2_verify" and not api_error:
        if not (pre_local_ok and pre_vis_ok):
            escalated = True
            trigger_reason = "deterministic_check_fail"
            repair_rounds = 1
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                _apply_patch_and_inject_visible(root, task, inter_diff)
                rep_prompt = (
                    f"{task['prompt']}\n\n"
                    f"Verification failed:\nlocal_pytest:\n{pre_local_out}\n"
                    f"visible_checks:\n{pre_vis_out}\n"
                    "Fix the root cause cleanly without modifying `verify/visible_checks.py`. "
                    "Re-run `python -B -m pytest -q -p no:cacheprovider` before finishing."
                )
                rep = _run_step(
                    root,
                    rep_prompt,
                    "Read,Edit,Write,Glob,Grep,Bash",
                    f"Role: Repairer. {EXTENDED_PREAMBLE}",
                    budget_usd=0.08,
                    timeout_s=150,
                )
                _record_cost_v2(ledger, "repair_cost_usd", rep)
                budget_exhausted = budget_exhausted or bool(rep.get("budget_exhausted"))
                timed_out = timed_out or bool(rep.get("timed_out"))
                api_error = api_error or _is_step_api_error(rep)
                _remove_visible_checks(root, task["visible_checks"])
                post_local_ok, _, _ = _local_pytest(root)
                _inject_files(root, task["visible_checks"])
                post_vis_ok, _ = _run_visible_checks(root, task["visible_checks"])
                _remove_visible_checks(root, task["visible_checks"])
                if (pre_local_ok and not post_local_ok) or (pre_vis_ok and not post_vis_ok):
                    reverted_regression = True
                    _reset_and_apply_patch(root, inter_diff)
                    post_local_ok, _, _ = _local_pytest(root)
                    _inject_files(root, task["visible_checks"])
                    post_vis_ok, _ = _run_visible_checks(root, task["visible_checks"])
                    _remove_visible_checks(root, task["visible_checks"])
                    final_diff = inter_diff
                else:
                    final_diff = _capture_git_diff(root)

    elif arm == "A2_self_test" and not api_error:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            root = base / "repo"
            ext_dir = base / "ext"
            root.mkdir(parents=True, exist_ok=True)
            ext_dir.mkdir(parents=True, exist_ok=True)
            if pre_local_ok and pre_vis_ok:
                _apply_patch_only(root, task, inter_diff)
                vis_note = ""
            else:
                _apply_patch_and_inject_visible(root, task, inter_diff)
                vis_note = (
                    f"\nObserved verification failure:\nlocal_pytest:\n{pre_local_out}\n"
                    f"visible_checks:\n{pre_vis_out}\n"
                )
            ext_test = ext_dir / "test_self_check.py"
            self_prompt = (
                f"{task['prompt']}\n{vis_note}\n"
                f"Before finalizing, write and run a standalone temporary pytest script at `{ext_test}` "
                f"(strictly outside `src/` and `tests/`, running with `PYTHONPATH={root}`) checking all invariants "
                "in `docs/spec.md`, including multi-step, boundary, and metamorphic properties. "
                "If you find any real spec violations, fix them cleanly in `src/` and re-run "
                "`python -B -m pytest -q -p no:cacheprovider` before finishing."
            )
            st = _run_step(
                root,
                self_prompt,
                "Read,Edit,Write,Glob,Grep,Bash",
                f"Role: Builder. {EXTENDED_PREAMBLE}",
                budget_usd=0.06,
                timeout_s=120,
            )
            _record_cost_v2(ledger, "self_test_cost_usd", st)
            budget_exhausted = budget_exhausted or bool(st.get("budget_exhausted"))
            timed_out = timed_out or bool(st.get("timed_out"))
            api_error = api_error or _is_step_api_error(st)
            _remove_visible_checks(root, task["visible_checks"])
            cand_diff = _capture_git_diff(root)
            post_local_ok, _, _ = _local_pytest(root)
            _inject_files(root, task["visible_checks"])
            post_vis_ok, _ = _run_visible_checks(root, task["visible_checks"])
            _remove_visible_checks(root, task["visible_checks"])
            if (pre_local_ok and not post_local_ok) or (pre_vis_ok and not post_vis_ok):
                reverted_regression = True
                final_diff = inter_diff
                post_local_ok = pre_local_ok
                post_vis_ok = pre_vis_ok
            else:
                final_diff = cand_diff

    elif arm == "E_cond_v2" and not api_error:
        if not (pre_local_ok and pre_vis_ok):
            escalated = True
            trigger_reason = "deterministic_check_fail"
            repair_rounds = 1
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                _apply_patch_and_inject_visible(root, task, inter_diff)
                rep_prompt = (
                    f"{task['prompt']}\n\n"
                    f"Deterministic verification failed:\nlocal_pytest:\n{pre_local_out}\n"
                    f"visible_checks:\n{pre_vis_out}\n"
                    "Fix the root cause cleanly without modifying `verify/visible_checks.py`. "
                    "Re-run `python -B -m pytest -q -p no:cacheprovider` before finishing."
                )
                rep = _run_step(
                    root,
                    rep_prompt,
                    "Read,Edit,Write,Glob,Grep,Bash",
                    f"Role: Repairer. {EXTENDED_PREAMBLE}",
                    budget_usd=0.08,
                    timeout_s=150,
                )
                _record_cost_v2(ledger, "repair_cost_usd", rep)
                budget_exhausted = budget_exhausted or bool(rep.get("budget_exhausted"))
                timed_out = timed_out or bool(rep.get("timed_out"))
                api_error = api_error or _is_step_api_error(rep)
                _remove_visible_checks(root, task["visible_checks"])
                post_local_ok, _, _ = _local_pytest(root)
                _inject_files(root, task["visible_checks"])
                post_vis_ok, _ = _run_visible_checks(root, task["visible_checks"])
                _remove_visible_checks(root, task["visible_checks"])
                if (pre_local_ok and not post_local_ok) or (pre_vis_ok and not post_vis_ok):
                    reverted_regression = True
                    final_diff = inter_diff
                    post_local_ok = pre_local_ok
                    post_vis_ok = pre_vis_ok
                else:
                    final_diff = _capture_git_diff(root)
        else:
            pb = _run_e_cond_v2_path_b(task, inter_diff, pre_local_ok, pre_vis_ok, ledger)
            final_diff = pb["final_diff"]
            post_local_ok = pb["post_local_ok"]
            post_vis_ok = pb["post_vis_ok"]
            post_falsifier_ok = pb["post_falsifier_ok"]
            escalated = pb["escalated"]
            trigger_reason = pb["trigger_reason"]
            repair_rounds = pb["repair_rounds"]
            reverted_regression = pb["reverted_regression"]
            falsifier_code = pb["falsifier_code"]
            falsifier_status = pb["falsifier_status"]
            falsifier_output = pb["falsifier_output"]
            falsifier_passes_reference = pb["falsifier_passes_reference"]
            falsifier_valid_counterexample = pb["falsifier_valid_counterexample"]
            falsifier_bogus_counterexample = pb["falsifier_bogus_counterexample"]
            budget_exhausted = budget_exhausted or pb["budget_exhausted"]
            timed_out = timed_out or pb["timed_out"]
            api_error = api_error or pb["api_error"]

    pre_hidden_pass, pre_esc_sev, pre_esc_ids = evaluate_hidden_acceptance(task, inter_diff)
    if final_diff == inter_diff:
        fin_hidden_pass, fin_esc_sev, fin_esc_ids = pre_hidden_pass, dict(pre_esc_sev), list(pre_esc_ids)
    else:
        fin_hidden_pass, fin_esc_sev, fin_esc_ids = evaluate_hidden_acceptance(task, final_diff)

    if arm == "E_cond_v2":
        if not pre_hidden_pass:
            if trigger_reason == "deterministic_check_fail" or falsifier_valid_counterexample:
                causal_outcome = "causal_tp"
            elif escalated:
                causal_outcome = "incidental_tp"
            else:
                causal_outcome = "fn_missed"
        else:
            causal_outcome = "fp_escalated" if escalated else "tn_retained"
    else:
        causal_outcome = "n/a"

    return {
        "task_id": task["task_id"],
        "stratum": task["stratum"],
        "tier": task["tier"],
        "arm": arm,
        "seed": seed,
        "model_substrate": MODEL_SUBSTRATE,
        "escalated": escalated,
        "trigger_reason": trigger_reason,
        "reverted_regression": reverted_regression,
        "repair_rounds": repair_rounds,
        "pre_repair_local_ok": pre_local_ok,
        "pre_repair_visible_verify_ok": pre_vis_ok,
        "post_repair_local_ok": post_local_ok,
        "post_repair_visible_verify_ok": post_vis_ok,
        "post_falsifier_ok": post_falsifier_ok,
        "pre_repair_hidden_pass": pre_hidden_pass,
        "final_hidden_pass": fin_hidden_pass,
        "pre_repair_escaped_by_sev": pre_esc_sev,
        "final_escaped_by_sev": fin_esc_sev,
        "pre_repair_escaped_ids": pre_esc_ids,
        "final_escaped_ids": fin_esc_ids,
        "total_by_sev": total_by_sev,
        "falsifier_status": falsifier_status,
        "falsifier_passes_reference": falsifier_passes_reference,
        "falsifier_valid_counterexample": falsifier_valid_counterexample,
        "falsifier_bogus_counterexample": falsifier_bogus_counterexample,
        "causal_outcome": causal_outcome,
        "falsifier_code": falsifier_code[:4000],
        "intermediate_patch_diff": inter_diff,
        "final_patch_diff": final_diff,
        "cost_ledger": ledger,
        "cost_usd": ledger["total_cost_usd"],
        "budget_exhausted": budget_exhausted,
        "timed_out": timed_out,
        "api_error": api_error,
        "wall_s": round(time.monotonic() - t0, 3),
    }


def evaluate_e_cond_v2_on_frozen_patch(
    task: dict,
    inter_diff: str,
    seed: int,
    instance_id: str,
    experiment: str,
    patch_source: str,
    expected_hidden_pass: bool,
) -> dict:
    """Evaluate E_cond_v2 Path B on a frozen patch passing local + visible checks."""
    t0 = time.monotonic()
    ledger = zero_cost_ledger_v2()
    total_by_sev = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    for d in task["planted_defects"]:
        total_by_sev[d["severity"]] += 1

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _apply_patch_only(root, task, inter_diff)
        pre_local_ok, _, _ = _local_pytest(root)
    with tempfile.TemporaryDirectory() as vtd:
        v_repo = Path(vtd)
        _apply_patch_and_inject_visible(v_repo, task, inter_diff)
        pre_vis_ok, _ = _run_visible_checks(v_repo, task["visible_checks"])

    pre_hidden_pass, pre_esc_sev, pre_esc_ids = evaluate_hidden_acceptance(task, inter_diff)
    if not (pre_local_ok and pre_vis_ok and pre_hidden_pass == expected_hidden_pass):
        raise AssertionError(
            f"{instance_id}: frozen patch mismatch "
            f"(pre_local_ok={pre_local_ok}, pre_vis_ok={pre_vis_ok}, "
            f"pre_hidden_pass={pre_hidden_pass}, expected={expected_hidden_pass})"
        )

    pb = _run_e_cond_v2_path_b(task, inter_diff, pre_local_ok, pre_vis_ok, ledger)
    final_diff = pb["final_diff"]
    if final_diff == inter_diff:
        fin_hidden_pass, fin_esc_sev, fin_esc_ids = pre_hidden_pass, dict(pre_esc_sev), list(pre_esc_ids)
    else:
        fin_hidden_pass, fin_esc_sev, fin_esc_ids = evaluate_hidden_acceptance(task, final_diff)

    if not pre_hidden_pass:
        if pb["falsifier_valid_counterexample"]:
            causal_outcome = "causal_tp"
        elif pb["escalated"]:
            causal_outcome = "incidental_tp"
        else:
            causal_outcome = "fn_missed"
    else:
        causal_outcome = "fp_escalated" if pb["escalated"] else "tn_retained"

    loc = _compute_causal_localization(
        task,
        inter_diff,
        pb["falsifier_code"],
        pb["falsifier_output"],
        pre_esc_ids,
        fin_esc_ids,
        pb["falsifier_valid_counterexample"],
    )

    return {
        "instance_id": instance_id,
        "experiment": experiment,
        "patch_source": patch_source,
        "task_id": task["task_id"],
        "stratum": task["stratum"],
        "tier": task["tier"],
        "arm": "E_cond_v2",
        "seed": seed,
        "model_substrate": MODEL_SUBSTRATE,
        "escalated": pb["escalated"],
        "trigger_reason": pb["trigger_reason"],
        "reverted_regression": pb["reverted_regression"],
        "repair_rounds": pb["repair_rounds"],
        "pre_repair_local_ok": pre_local_ok,
        "pre_repair_visible_verify_ok": pre_vis_ok,
        "post_repair_local_ok": pb["post_local_ok"],
        "post_repair_visible_verify_ok": pb["post_vis_ok"],
        "post_falsifier_ok": pb["post_falsifier_ok"],
        "pre_repair_hidden_pass": pre_hidden_pass,
        "final_hidden_pass": fin_hidden_pass,
        "pre_repair_escaped_by_sev": pre_esc_sev,
        "final_escaped_by_sev": fin_esc_sev,
        "pre_repair_escaped_ids": pre_esc_ids,
        "final_escaped_ids": fin_esc_ids,
        "total_by_sev": total_by_sev,
        "falsifier_status": pb["falsifier_status"],
        "falsifier_passes_reference": pb["falsifier_passes_reference"],
        "falsifier_valid_counterexample": pb["falsifier_valid_counterexample"],
        "falsifier_bogus_counterexample": pb["falsifier_bogus_counterexample"],
        "causal_outcome": causal_outcome,
        **loc,
        "falsifier_code": pb["falsifier_code"][:4000],
        "intermediate_patch_diff": inter_diff,
        "final_patch_diff": final_diff,
        "cost_ledger": ledger,
        "cost_usd": ledger["total_cost_usd"],
        "budget_exhausted": pb["budget_exhausted"],
        "timed_out": pb["timed_out"],
        "api_error": pb["api_error"],
        "wall_s": round(time.monotonic() - t0, 3),
    }
