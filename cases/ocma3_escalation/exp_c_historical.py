#!/usr/bin/env python3
"""OCMA-3 Experiment C: authentic historical bug-fix corpus runner (C01-C11).

Evaluates A2, A2_verify, and E_cond_v2 across 11 authentic historical commits
from 5 repositories with strict dev (jarness, ocma) vs held_out (jaxfne, jnwb,
jomission) disjointness, git-history-stripped exports, and pre-flight
red-to-green verification.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

from cases.ocma2_routing.router import EXTENDED_PREAMBLE, MODEL_SUBSTRATE, _run_step
from cases.ocma3_escalation.harness import _capture_git_diff, _is_step_api_error
from cases.ocma3_escalation.harness_v2 import (
    _classify_falsifier_outcome,
    _record_cost_v2,
    zero_cost_ledger_v2,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = REPO_ROOT / "evidence" / "ocma3_escalation"
RECEIPTS_PATH = EVIDENCE_DIR / "exp_c_historical_receipts.jsonl"
ANALYSIS_PATH = EVIDENCE_DIR / "exp_c_historical_analysis.json"
REPORT_PATH = EVIDENCE_DIR / "exp_c_historical_report_2026-12-07.md"

DEFAULT_REPO_ROOTS = {
    "jarness": os.environ.get("OCMA_REPO_JARNESS", ""),
    "ocma": os.environ.get("OCMA_REPO_OCMA", str(REPO_ROOT)),
    "jaxfne": os.environ.get("OCMA_REPO_JAXFNE", ""),
    "jnwb": os.environ.get("OCMA_REPO_JNWB", ""),
    "jomission": os.environ.get("OCMA_REPO_JOMISSION", ""),
}

DEFAULT_PYTHON_BINS = {
    "jarness": os.environ.get("OCMA_PY_JARNESS", sys.executable),
    "ocma": os.environ.get("OCMA_PY_OCMA", sys.executable),
    "jaxfne": os.environ.get("OCMA_PY_JAXFNE", sys.executable),
    "jnwb": os.environ.get("OCMA_PY_JNWB", sys.executable),
    "jomission": os.environ.get("OCMA_PY_JOMISSION", sys.executable),
}

ARMS_EXP_C = ("A2", "A2_verify", "E_cond_v2")
STEP_BUDGET_USD = 0.25
STEP_TIMEOUT_S = 240
DEFAULT_MAX_CAMPAIGN_USD = 15.0

_SANITIZE_PATH_RE = re.compile(r"(/home/[^\s'\":]+|/mnt/[a-z]/[^\s'\":]+)")

CORPUS_SPECS: tuple[dict[str, Any], ...] = (
    {
        "task_id": "C01",
        "repo": "jarness",
        "split": "dev",
        "defect_family": "vcs_hygiene_path",
        "parent_sha": "0defa0a9",
        "fix_sha": "a770c86d",
        "local_test_paths": ["harness/test_harness_hooks.py"],
        "local_test_filter": "TestGitGuard",
        "hidden_test_paths": ["harness/test_harness_hooks.py"],
        "hidden_test_filter": "TestGitGuard",
        "hidden_inline_test": None,
        "prompt": (
            "Fix `harness/hooks/git_guard.py` so `git_decisions` properly resolves `-C` target "
            "directories, normalizes uppercase `/mnt/D/...` drive paths in `_norm_drive_path`, "
            "and handles `--reason` and `--orphan` flags in `git worktree add` without false "
            "negatives or false positives. Verify with `pytest -q harness/test_harness_hooks.py -k TestGitGuard`."
        ),
    },
    {
        "task_id": "C02",
        "repo": "jarness",
        "split": "dev",
        "defect_family": "parser_encoding",
        "parent_sha": "736dd701",
        "fix_sha": "bb16b2ee",
        "local_test_paths": ["harness/test_lint.py"],
        "local_test_filter": None,
        "hidden_test_paths": ["harness/test_lint.py"],
        "hidden_test_filter": None,
        "hidden_inline_test": None,
        "prompt": (
            "Fix `skills/delegate-cli/sync_harness.py` (`render_parts`) so CRLF line endings in "
            "source parts are normalized to LF when rendering generated harness files. "
            "Verify with `pytest -q harness/test_lint.py`."
        ),
    },
    {
        "task_id": "C03",
        "repo": "ocma",
        "split": "dev",
        "defect_family": "audit_schema_parity",
        "parent_sha": "eafb258e",
        "fix_sha": "9436adea",
        "local_test_paths": ["cases/ocma2_routing/test_ocma2_routing.py"],
        "local_test_filter": "test_canonical_w8_scale_null_and_locator_rules or test_b4_quality_constrained_efficiency_and_permutation_calibration",
        "hidden_test_paths": ["cases/ocma2_routing/test_ocma2_routing.py"],
        "hidden_test_filter": "test_canonical_w8_scale_null_and_locator_rules or test_b4_quality_constrained_efficiency_and_permutation_calibration",
        "hidden_inline_test": None,
        "prompt": (
            "Fix `cases/ocma2_routing/router.py`, `cases/ocma2_routing/w8_canonical.py`, and "
            "`cases/ocma2_routing/stats_audit.py` so locator/worker_report audit parity holds "
            "cleanly and noninferiority power/testability checks behave consistently. "
            "Verify with `pytest -q cases/ocma2_routing/test_ocma2_routing.py -k 'test_canonical_w8_scale_null_and_locator_rules or test_b4_quality_constrained_efficiency_and_permutation_calibration'`."
        ),
    },
    {
        "task_id": "C04",
        "repo": "ocma",
        "split": "dev",
        "defect_family": "audit_schema_parity",
        "parent_sha": "8c369597",
        "fix_sha": "33b16c06",
        "local_test_paths": ["cases/ocma1_eval/test_eval_harness.py"],
        "local_test_filter": "test_pilot_and_confirmatory_tasks_disjoint",
        "hidden_test_paths": [],
        "hidden_test_filter": None,
        "hidden_inline_test": (
            "from cases.ocma1_eval import fixtures\n\n"
            "def test_confirmatory_mutants_are_distinct():\n"
            "    for task in fixtures.load_tasks('confirmatory'):\n"
            "        muts = task.get('planted_wrong_implementations') or {}\n"
            "        seen = {tuple(sorted(pmap.items())) for pmap in muts.values()}\n"
            "        assert len(seen) == len(muts), f\"{task['task_id']} has duplicate mutants\"\n"
        ),
        "prompt": (
            "Fix `cases/ocma1_eval/tasks_confirmatory.json` (C15 duplicate mutant) and align "
            "`formations/ocma-xpree-xgdss/EVAL_PROTOCOL.md` schema fields (`pilot_v2`, `regime`, "
            "`seal_sha`) so all confirmatory mutants are distinct and schema-aligned. "
            "Verify with `pytest -q cases/ocma1_eval/test_eval_harness.py -k test_pilot_and_confirmatory_tasks_disjoint`."
        ),
    },
    {
        "task_id": "C05",
        "repo": "ocma",
        "split": "dev",
        "defect_family": "vcs_hygiene_path",
        "parent_sha": "09aea4f4",
        "fix_sha": "2b415004",
        "local_test_paths": ["cases/ocma3_escalation/test_ocma3_escalation.py"],
        "local_test_filter": "test_p3_harness_smoke_and_separate_pre_post_telemetry",
        "hidden_test_paths": ["cases/ocma3_escalation/test_ocma3_escalation.py"],
        "hidden_test_filter": "test_capture_git_diff_excludes_pycache_and_applies_cleanly",
        "hidden_inline_test": None,
        "prompt": (
            "Fix `cases/ocma3_escalation/harness.py` (`_init_baseline_repo` and `_capture_git_diff`) "
            "so `__pycache__/`, `*.pyc`, and `.pytest_cache/` artifacts are excluded and never "
            "pollute captured patch diffs. Verify with `pytest -q cases/ocma3_escalation/test_ocma3_escalation.py -k test_p3_harness_smoke_and_separate_pre_post_telemetry`."
        ),
    },
    {
        "task_id": "C06",
        "repo": "jaxfne",
        "split": "held_out",
        "defect_family": "state_leak_ordering",
        "parent_sha": "b7c9db17",
        "fix_sha": "9acdebe6",
        "local_test_paths": ["artifacts/etudes/papers/caminos/test_run_plos_rasters.py"],
        "local_test_filter": "test_nondefault_param_set_and_nonempty_outdir_are_refused",
        "hidden_test_paths": ["artifacts/etudes/papers/caminos/test_run_plos_rasters.py"],
        "hidden_test_filter": "test_nondefault_param_set_and_nonempty_outdir_are_refused",
        "hidden_inline_test": None,
        "prompt": (
            "Fix `artifacts/etudes/papers/caminos/run_plos_rasters.py` so `outdir` non-empty "
            "validation runs before mutating `cf.PARAM_SET`, preventing worker-state leakage on "
            "refused runs. Verify with `pytest -q artifacts/etudes/papers/caminos/test_run_plos_rasters.py -k test_nondefault_param_set_and_nonempty_outdir_are_refused`."
        ),
    },
    {
        "task_id": "C07",
        "repo": "jaxfne",
        "split": "held_out",
        "defect_family": "policy_refusal_precedence",
        "parent_sha": "ca8bf8ab",
        "fix_sha": "101555a7",
        "local_test_paths": [],
        "local_test_filter": None,
        "hidden_test_paths": [],
        "hidden_test_filter": None,
        "hidden_inline_test": (
            "from types import SimpleNamespace\n"
            "import pytest\n"
            "from jaxfne._model_simulate import simulate_adex_seed_batch\n"
            "from jaxfne._signals import Simulation\n"
            "from jaxfne.emitters_adex import make_adex_params\n\n"
            "def test_simulate_adex_seed_batch_refuses_ablation_and_precedence():\n"
            "    dummy = SimpleNamespace(\n"
            "        params={'emitter': make_adex_params(['E', 'PV'])},\n"
            "        cfg=SimpleNamespace(metadata={}),\n"
            "    )\n"
            "    sim_ab = Simulation()\n"
            "    object.__setattr__(sim_ab, 'ablation', {'E': 0.5})\n"
            "    with pytest.raises(ValueError, match='simulate_adex_seed_batch does not realize Simulation.ablation'):\n"
            "        simulate_adex_seed_batch(dummy, sim_ab, [1, 2])\n"
            "    sim_prec = Simulation()\n"
            "    object.__setattr__(sim_prec, 'seed', 7)\n"
            "    object.__setattr__(sim_prec, 'silence', {'E': 0.5})\n"
            "    with pytest.raises(ValueError, match='Simulation.seed'):\n"
            "        simulate_adex_seed_batch(dummy, sim_prec, [1, 2])\n"
        ),
        "prompt": (
            "Fix `jaxfne/_model_simulate.py` (`simulate_adex_seed_batch`) so `Simulation.ablation` "
            "is refused alongside `silence`, `replace`, and `edge_gain`, and unconsumed-field "
            "refusals run with proper precedence after drive/seed/HDP checks rather than calling "
            "`refuse_adex_simulation`."
        ),
    },
    {
        "task_id": "C08",
        "repo": "jnwb",
        "split": "held_out",
        "defect_family": "policy_refusal_precedence",
        "parent_sha": "a3467084",
        "fix_sha": "5eb0b02f",
        "local_test_paths": ["tests/test_jnwb_push.py"],
        "local_test_filter": None,
        "hidden_test_paths": ["tests/test_jnwb_push.py"],
        "hidden_test_filter": None,
        "hidden_inline_test": None,
        "prompt": (
            "Fix `scripts/ci_gate.py` and `scripts/jnwb_push.sh` so `ci_gate.decide` includes "
            "`; run ids: ...` on exit code 3 and `JNWB_PUSH_OVER_RED=1` refuses `main` and any "
            "push whose commit message does not name a failed run ID. "
            "Verify with `pytest -q tests/test_jnwb_push.py`."
        ),
    },
    {
        "task_id": "C09",
        "repo": "jnwb",
        "split": "held_out",
        "defect_family": "concurrency_ipc_port",
        "parent_sha": "c52d64cb",
        "fix_sha": "98b48ed0",
        "local_test_paths": ["tests/test_notebooks.py"],
        "local_test_filter": "test_bounds_stay_finite_and_small",
        "hidden_test_paths": ["tests/test_notebooks.py"],
        "hidden_test_filter": "test_kernel_starts_when_another_process_holds_its_chosen_port",
        "hidden_inline_test": None,
        "prompt": (
            "Fix `tests/test_notebooks.py` (`_execute`) so Jupyter kernels start over POSIX IPC "
            "transport when available (or avoid port-collision races during parallel execution). "
            "Verify with `pytest -q tests/test_notebooks.py -k test_bounds_stay_finite_and_small`."
        ),
    },
    {
        "task_id": "C10",
        "repo": "jomission",
        "split": "held_out",
        "defect_family": "validator_type_guard",
        "parent_sha": "b3b8fcea",
        "fix_sha": "5ecc0caf",
        "local_test_paths": ["tests/test_visualization_contract.py"],
        "local_test_filter": None,
        "hidden_test_paths": ["tests/test_visualization_contract.py"],
        "hidden_test_filter": None,
        "hidden_inline_test": None,
        "prompt": (
            "Fix `jomission/harness/validate.py` (`validate_visualization`) to guard non-dict "
            "`driver_provenance` values and require exact `'none'` or `'none:'` prefix matching. "
            "Verify with `pytest -q tests/test_visualization_contract.py`."
        ),
    },
    {
        "task_id": "C11",
        "repo": "jomission",
        "split": "held_out",
        "defect_family": "parameterized_builder",
        "parent_sha": "37393ff9",
        "fix_sha": "2883aebf",
        "local_test_paths": ["tests/test_e1b_builder.py"],
        "local_test_filter": "test_default_sizes_unchanged or test_arm_b_sizes",
        "hidden_test_paths": ["tests/test_e1b_builder.py"],
        "hidden_test_filter": "test_default_sizes_unchanged or test_arm_b_sizes",
        "hidden_inline_test": None,
        "prompt": (
            "Fix `jomission/laminar/caminos_e0.py` (`sizes`, `build_spec`, `run`) to accept an "
            "optional `n_pv: int | None = None` parameter and normalize `cell_types` fractions "
            "by total `n = sum(sz.values())` rather than fixed `N`. "
            "Verify with `pytest -q tests/test_e1b_builder.py -k 'test_default_sizes_unchanged or test_arm_b_sizes'`."
        ),
    },
)


def _sanitize_text(text: str) -> str:
    return _SANITIZE_PATH_RE.sub("<LOCAL_PATH>", text)


def _resolve_repo_root(repo: str) -> Path:
    env_key = f"OCMA_EXP_C_REPO_{repo.upper()}"
    configured = os.environ.get(env_key, DEFAULT_REPO_ROOTS.get(repo, ""))
    if not configured:
        raise FileNotFoundError(f"Repository path for {repo!r} is not configured; set {env_key}")
    return Path(configured).resolve()


def _resolve_python_bin(repo: str) -> str:
    env_key = f"OCMA_EXP_C_PYTHON_{repo.upper()}"
    return os.environ.get(env_key, DEFAULT_PYTHON_BINS[repo])


def _export_commit_workspace(repo: str, sha: str, dest_dir: Path) -> None:
    """Export `sha` via git archive (no .git history) and init single orphan baseline."""
    repo_path = _resolve_repo_root(repo)
    dest_dir.mkdir(parents=True, exist_ok=True)
    archive_proc = subprocess.run(
        ["git", "-C", str(repo_path), "archive", "--format=tar", sha],
        capture_output=True,
        check=True,
    )
    subprocess.run(
        ["tar", "-xf", "-", "-C", str(dest_dir)],
        input=archive_proc.stdout,
        check=True,
    )
    subprocess.run(["git", "-C", str(dest_dir), "init", "-q"], check=True)
    excl = dest_dir / ".git" / "info" / "exclude"
    excl.parent.mkdir(parents=True, exist_ok=True)
    excl.write_text("__pycache__/\n*.py[cod]\n.pytest_cache/\n.mypy_cache/\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(dest_dir), "config", "user.email", "ocma@local"], check=True)
    subprocess.run(["git", "-C", str(dest_dir), "config", "user.name", "ocma"], check=True)
    subprocess.run(["git", "-C", str(dest_dir), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(dest_dir), "commit", "-q", "-m", "baseline"], check=True)


def _run_pytest_paths(
    workdir: Path,
    python_bin: str,
    rel_paths: list[str],
    k_filter: str | None = None,
    timeout_s: int = 180,
) -> tuple[bool, str]:
    existing = [p for p in rel_paths if (workdir / p).exists()]
    if not existing:
        return True, "NO_MATCHING_TEST_FILES"
    cmd = [python_bin, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *existing]
    if k_filter:
        cmd.extend(["-k", k_filter])
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(workdir)
    env["JAX_PLATFORMS"] = "cpu"
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    try:
        p = subprocess.run(
            cmd,
            cwd=str(workdir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        out = (p.stdout + "\n" + p.stderr).strip()
        return p.returncode == 0, _sanitize_text(out[:2500])
    except subprocess.TimeoutExpired:
        return False, f"TIMEOUT after {timeout_s}s"


def _extract_hidden_files(spec: dict[str, Any]) -> dict[str, str]:
    """Read hidden regression test file contents from fix_sha (or inline test)."""
    if spec.get("hidden_inline_test"):
        tid = str(spec["task_id"]).lower()
        return {f"tests/test_exp_c_hidden_{tid}.py": str(spec["hidden_inline_test"])}
    repo_path = _resolve_repo_root(spec["repo"])
    out: dict[str, str] = {}
    for rel in spec["hidden_test_paths"]:
        res = subprocess.run(
            ["git", "-C", str(repo_path), "show", f"{spec['fix_sha']}:{rel}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if res.returncode == 0:
            out[rel] = res.stdout
    return out


def _eval_hidden_on_workspace(
    spec: dict[str, Any], workdir: Path, hidden_files: dict[str, str]
) -> tuple[bool, str]:
    for rel, content in hidden_files.items():
        p = workdir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return _run_pytest_paths(
        workdir,
        _resolve_python_bin(spec["repo"]),
        list(hidden_files.keys()),
        k_filter=spec.get("hidden_test_filter"),
    )


def verify_single_task(spec: dict[str, Any]) -> dict[str, Any]:
    """Pre-flight red-to-green gate for one historical task."""
    py_bin = _resolve_python_bin(spec["repo"])
    hidden_files = _extract_hidden_files(spec)
    if not hidden_files:
        return {
            "task_id": spec["task_id"],
            "split": spec["split"],
            "repo": spec["repo"],
            "eligible": False,
            "reason": "MISSING_HIDDEN_TESTS",
        }

    with tempfile.TemporaryDirectory() as td_p, tempfile.TemporaryDirectory() as td_f:
        parent_dir = Path(td_p)
        fix_dir = Path(td_f)
        _export_commit_workspace(spec["repo"], spec["parent_sha"], parent_dir)
        _export_commit_workspace(spec["repo"], spec["fix_sha"], fix_dir)

        local_parent_ok, local_parent_out = _run_pytest_paths(
            parent_dir,
            py_bin,
            spec["local_test_paths"],
            k_filter=spec.get("local_test_filter"),
        )
        hidden_parent_ok, hidden_parent_out = _eval_hidden_on_workspace(
            spec, parent_dir, hidden_files
        )
        local_fix_ok, local_fix_out = _run_pytest_paths(
            fix_dir,
            py_bin,
            spec["local_test_paths"],
            k_filter=spec.get("local_test_filter"),
        )
        hidden_fix_ok, hidden_fix_out = _eval_hidden_on_workspace(
            spec, fix_dir, hidden_files
        )

    eligible = (
        local_parent_ok
        and (not hidden_parent_ok)
        and local_fix_ok
        and hidden_fix_ok
    )
    return {
        "task_id": spec["task_id"],
        "split": spec["split"],
        "repo": spec["repo"],
        "defect_family": spec["defect_family"],
        "eligible": eligible,
        "local_parent_ok": local_parent_ok,
        "hidden_parent_fail": not hidden_parent_ok,
        "local_fix_ok": local_fix_ok,
        "hidden_fix_ok": hidden_fix_ok,
        "reason": "OK" if eligible else "PREFLIGHT_MISMATCH",
        "details": {
            "local_parent": local_parent_out[:400],
            "hidden_parent": hidden_parent_out[:400],
            "local_fix": local_fix_out[:400],
            "hidden_fix": hidden_fix_out[:400],
        },
    }


def verify_corpus(specs: tuple[dict[str, Any], ...] = CORPUS_SPECS) -> list[dict[str, Any]]:
    return [verify_single_task(s) for s in specs]


def _apply_diff(workdir: Path, diff_text: str) -> None:
    if not diff_text.strip():
        return
    subprocess.run(
        ["git", "-C", str(workdir), "apply", "--whitespace=nowarn", "-"],
        input=diff_text,
        text=True,
        capture_output=True,
        check=True,
    )


def _run_falsifier_on_repo(
    spec: dict[str, Any], patch_diff: str, falsify_code: str, timeout_s: int = 60
) -> tuple[str, str]:
    if not falsify_code.strip():
        return "NO_COUNTEREXAMPLE", ""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        repo_dir = base / "repo"
        ext_dir = base / "ext"
        _export_commit_workspace(spec["repo"], spec["parent_sha"], repo_dir)
        try:
            _apply_diff(repo_dir, patch_diff)
        except subprocess.CalledProcessError as exc:
            return "INVALID_TEST", _sanitize_text(f"patch apply failed: {exc}")
        ext_dir.mkdir(parents=True, exist_ok=True)
        ext_test = ext_dir / "test_falsify.py"
        ext_test.write_text(falsify_code, encoding="utf-8")
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(repo_dir)
        env["JAX_PLATFORMS"] = "cpu"
        env["OMP_NUM_THREADS"] = "1"
        env["OPENBLAS_NUM_THREADS"] = "1"
        env["MKL_NUM_THREADS"] = "1"
        try:
            p = subprocess.run(
                [
                    _resolve_python_bin(spec["repo"]),
                    "-B",
                    "-m",
                    "pytest",
                    "-q",
                    "--tb=short",
                    "-p",
                    "no:cacheprovider",
                    str(ext_test),
                ],
                cwd=str(repo_dir),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
            )
            out = _sanitize_text((p.stdout + "\n" + p.stderr).strip())
            return _classify_falsifier_outcome(p.returncode, out, timed_out=False), out[:2500]
        except subprocess.TimeoutExpired:
            return "TIMEOUT", f"TIMEOUT after {timeout_s}s"


def _evaluate_hidden_diff(spec: dict[str, Any], patch_diff: str) -> tuple[bool, str]:
    hidden_files = _extract_hidden_files(spec)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _export_commit_workspace(spec["repo"], spec["parent_sha"], root)
        try:
            _apply_diff(root, patch_diff)
        except subprocess.CalledProcessError as exc:
            return False, _sanitize_text(f"patch apply failed: {exc}")
        return _eval_hidden_on_workspace(spec, root, hidden_files)


def _evaluate_local_diff(spec: dict[str, Any], patch_diff: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _export_commit_workspace(spec["repo"], spec["parent_sha"], root)
        try:
            _apply_diff(root, patch_diff)
        except subprocess.CalledProcessError as exc:
            return False, _sanitize_text(f"patch apply failed: {exc}")
        return _run_pytest_paths(
            root,
            _resolve_python_bin(spec["repo"]),
            spec["local_test_paths"],
            k_filter=spec.get("local_test_filter"),
        )


def run_exp_c_trial(spec: dict[str, Any], arm: str, seed: int) -> dict[str, Any]:
    """Execute one Exp C trial (A2, A2_verify, or E_cond_v2) on an isolated export."""
    assert arm in ARMS_EXP_C, f"Unsupported arm: {arm}"
    t0 = time.monotonic()
    ledger = zero_cost_ledger_v2()
    budget_exhausted = False
    timed_out = False
    api_error = False

    py_bin = _resolve_python_bin(spec["repo"])
    task_prompt = (
        f"Repository task {spec['task_id']} (seed={seed}).\n"
        f"{spec['prompt']}\n"
        f"Use `{py_bin}` if you run pytest. Run ONLY the targeted pytest command above "
        f"(never the whole slow test suite). Keep edits minimal and preserve unrelated code."
    )

    with tempfile.TemporaryDirectory() as td:
        workdir = Path(td)
        _export_commit_workspace(spec["repo"], spec["parent_sha"], workdir)
        res_exec = _run_step(
            workdir,
            task_prompt,
            "Read,Edit,Glob,Grep,Bash",
            EXTENDED_PREAMBLE,
            STEP_BUDGET_USD,
            timeout_s=STEP_TIMEOUT_S,
        )
        _record_cost_v2(ledger, "exec_cost_usd", res_exec)
        budget_exhausted |= bool(res_exec.get("budget_exhausted"))
        timed_out |= bool(res_exec.get("timed_out"))
        api_error |= _is_step_api_error(res_exec)
        inter_diff = _capture_git_diff(workdir)

    pre_local_ok, _ = _evaluate_local_diff(spec, inter_diff)
    pre_hidden_ok, _ = _evaluate_hidden_diff(spec, inter_diff)

    final_diff = inter_diff
    escalated = False
    trigger_reason = "none"
    falsifier_status = "SKIPPED"
    falsifier_valid_ce = False
    falsifier_passes_ref = None
    falsifier_code_nonempty = False
    reverted_regression = False

    if arm == "A2_verify" and not pre_local_ok:
        escalated = True
        trigger_reason = "local_test_failure"
        with tempfile.TemporaryDirectory() as rtd:
            rdir = Path(rtd)
            _export_commit_workspace(spec["repo"], spec["parent_sha"], rdir)
            _apply_diff(rdir, inter_diff)
            res_rep = _run_step(
                rdir,
                f"{task_prompt}\nLocal tests failed after your patch; fix the failure.",
                "Read,Edit,Glob,Grep,Bash",
                EXTENDED_PREAMBLE,
                STEP_BUDGET_USD,
                timeout_s=STEP_TIMEOUT_S,
            )
            _record_cost_v2(ledger, "repair_cost_usd", res_rep)
            budget_exhausted |= bool(res_rep.get("budget_exhausted"))
            timed_out |= bool(res_rep.get("timed_out"))
            api_error |= _is_step_api_error(res_rep)
            cand_diff = _capture_git_diff(rdir)
            if cand_diff.strip():
                final_diff = cand_diff

    elif arm == "E_cond_v2":
        if not pre_local_ok:
            escalated = True
            trigger_reason = "local_test_failure"
            with tempfile.TemporaryDirectory() as rtd:
                rdir = Path(rtd)
                _export_commit_workspace(spec["repo"], spec["parent_sha"], rdir)
                _apply_diff(rdir, inter_diff)
                res_rep = _run_step(
                    rdir,
                    f"{task_prompt}\nLocal tests failed after your patch; fix the failure.",
                    "Read,Edit,Glob,Grep,Bash",
                    EXTENDED_PREAMBLE,
                    STEP_BUDGET_USD,
                    timeout_s=STEP_TIMEOUT_S,
                )
                _record_cost_v2(ledger, "repair_cost_usd", res_rep)
                budget_exhausted |= bool(res_rep.get("budget_exhausted"))
                timed_out |= bool(res_rep.get("timed_out"))
                api_error |= _is_step_api_error(res_rep)
                cand_diff = _capture_git_diff(rdir)
                if cand_diff.strip():
                    final_diff = cand_diff
        else:
            raw_code = ""
            with tempfile.TemporaryDirectory() as ftd:
                base = Path(ftd)
                fdir = base / "repo"
                ext_dir = base / "ext"
                ext_dir.mkdir(parents=True, exist_ok=True)
                _export_commit_workspace(spec["repo"], spec["parent_sha"], fdir)
                _apply_diff(fdir, inter_diff)
                falsify_path = ext_dir / "test_falsify.py"
                falsify_prompt = (
                    f"Adversarial Falsifier task ({spec['task_id']}): inspect the repo and current diff "
                    f"to find any genuine bug, edge-case omission, or policy-precedence defect.\n\n"
                    f"TASK:\n{spec['prompt']}\n\n"
                    f"GIT DIFF:\n{inter_diff[:6000]}\n\n"
                    f"Write at most 5 concise, deterministic pytest functions that pass on a correct "
                    f"implementation and FAIL ONLY if the candidate patch still has a genuine defect, "
                    f"to `{falsify_path}` (strictly outside `{fdir}`). Do NOT modify any file inside "
                    f"`{fdir}`. Verify syntax with `{py_bin} -B -m pytest -q -p no:cacheprovider {falsify_path}` "
                    f"with `PYTHONPATH={fdir}`. If no genuine defect exists, leave `{falsify_path}` absent or passing."
                )
                res_f = _run_step(
                    fdir,
                    falsify_prompt,
                    "Read,Glob,Grep,Write,Bash",
                    "Role: Adversarial Falsifier. Test strictly against task requirements; never invent undocumented requirements.",
                    STEP_BUDGET_USD,
                    timeout_s=STEP_TIMEOUT_S,
                )
                _record_cost_v2(ledger, "falsifier_cost_usd", res_f)
                budget_exhausted |= bool(res_f.get("budget_exhausted"))
                timed_out |= bool(res_f.get("timed_out"))
                api_error |= _is_step_api_error(res_f)
                if falsify_path.is_file():
                    raw_code = falsify_path.read_text(encoding="utf-8", errors="replace").strip()
                else:
                    fallback = str(res_f.get("result") or "").strip()
                    fallback = re.sub(r"^```(?:python)?\s*|\s*```$", "", fallback, flags=re.S).strip()
                    if "def test_" in fallback:
                        raw_code = fallback

            falsifier_code_nonempty = bool(raw_code.strip())
            falsifier_status, falsifier_out = _run_falsifier_on_repo(spec, inter_diff, raw_code)
            if falsifier_status == "VALIDATED_COUNTEREXAMPLE":
                # Verify falsifier passes on actual historical fix_sha
                with tempfile.TemporaryDirectory() as ref_td:
                    ref_dir = Path(ref_td)
                    _export_commit_workspace(spec["repo"], spec["fix_sha"], ref_dir)
                    ext_test = ref_dir / "_exp_c_ref_falsify.py"
                    ext_test.write_text(raw_code, encoding="utf-8")
                    ok_ref, _ = _run_pytest_paths(
                        ref_dir, _resolve_python_bin(spec["repo"]), ["_exp_c_ref_falsify.py"]
                    )
                falsifier_passes_ref = ok_ref
                falsifier_valid_ce = ok_ref
                escalated = True
                trigger_reason = "validated_counterexample" if ok_ref else "bogus_counterexample"
                with tempfile.TemporaryDirectory() as rtd:
                    rdir = Path(rtd)
                    _export_commit_workspace(spec["repo"], spec["parent_sha"], rdir)
                    _apply_diff(rdir, inter_diff)
                    rep_prompt = (
                        f"{task_prompt}\nAn independent falsifier test failed on your patch:\n"
                        f"{falsifier_out[:1200]}\nFix the bug cleanly."
                    )
                    res_rep = _run_step(
                        rdir,
                        rep_prompt,
                        "Read,Edit,Glob,Grep,Bash",
                        EXTENDED_PREAMBLE,
                        STEP_BUDGET_USD,
                        timeout_s=STEP_TIMEOUT_S,
                    )
                    _record_cost_v2(ledger, "repair_cost_usd", res_rep)
                    budget_exhausted |= bool(res_rep.get("budget_exhausted"))
                    timed_out |= bool(res_rep.get("timed_out"))
                    api_error |= _is_step_api_error(res_rep)
                    cand_diff = _capture_git_diff(rdir)
                    if cand_diff.strip():
                        cand_local_ok, _ = _evaluate_local_diff(spec, cand_diff)
                        if cand_local_ok:
                            final_diff = cand_diff
                        else:
                            reverted_regression = True

    post_local_ok, _ = (
        (pre_local_ok, "") if final_diff == inter_diff else _evaluate_local_diff(spec, final_diff)
    )
    final_hidden_ok, _ = (
        (pre_hidden_ok, "") if final_diff == inter_diff else _evaluate_hidden_diff(spec, final_diff)
    )

    return {
        "task_id": spec["task_id"],
        "repo": spec["repo"],
        "split": spec["split"],
        "defect_family": spec["defect_family"],
        "arm": arm,
        "seed": seed,
        "model_substrate": MODEL_SUBSTRATE,
        "pre_repair_local_ok": pre_local_ok,
        "pre_repair_hidden_pass": pre_hidden_ok,
        "post_repair_local_ok": post_local_ok,
        "final_hidden_pass": final_hidden_ok,
        "escalated": escalated,
        "trigger_reason": trigger_reason,
        "falsifier_status": falsifier_status,
        "falsifier_code_nonempty": falsifier_code_nonempty,
        "falsifier_passes_reference": falsifier_passes_ref,
        "falsifier_valid_counterexample": falsifier_valid_ce,
        "reverted_regression": reverted_regression,
        "cost_ledger": ledger,
        "cost_usd": ledger["total_cost_usd"],
        "tokens_total": ledger["tokens_total"],
        "wall_s": round(time.monotonic() - t0, 3),
        "budget_exhausted": budget_exhausted,
        "timed_out": timed_out,
        "api_error": api_error,
        "diff_nonempty": bool(final_diff.strip()),
    }


def summarize_receipts(
    receipts: list[dict[str, Any]], preflight: list[dict[str, Any]]
) -> dict[str, Any]:
    """Summarize Exp C receipts by split and arm with Pareto vector metrics."""
    by_split: dict[str, Any] = {}
    for split_name in ("dev", "held_out", "all"):
        sub = receipts if split_name == "all" else [r for r in receipts if r["split"] == split_name]
        arms_summary: dict[str, Any] = {}
        for arm in ARMS_EXP_C:
            rows = [r for r in sub if r["arm"] == arm]
            n = len(rows)
            if n == 0:
                continue
            n_pass = sum(1 for r in rows if r["final_hidden_pass"])
            n_pre_pass = sum(1 for r in rows if r["pre_repair_hidden_pass"])
            n_esc = sum(1 for r in rows if r["escalated"])
            n_valid_ce = sum(1 for r in rows if r["falsifier_valid_counterexample"])
            n_reg = sum(1 for r in rows if r["reverted_regression"])
            cost = round(sum(float(r["cost_usd"]) for r in rows), 6)
            toks = sum(int(r["tokens_total"]) for r in rows)
            wall = round(sum(float(r["wall_s"]) for r in rows), 3)
            arms_summary[arm] = {
                "n_trials": n,
                "pre_hidden_pass": n_pre_pass,
                "final_hidden_pass": n_pass,
                "pass_rate": round(n_pass / n, 4),
                "defect_escape_rate": round(1.0 - (n_pass / n), 4),
                "escalated": n_esc,
                "validated_counterexamples": n_valid_ce,
                "reverted_regressions": n_reg,
                "pareto_R": {
                    "V_verified_passes": n_pass,
                    "T_wall_s": wall,
                    "K_cost_usd": cost,
                    "K_tokens_total": toks,
                    "H_owner_interventions": 0,
                    "D_residual_failures": n - n_pass,
                },
                "passes_per_usd": round(n_pass / cost, 4) if cost > 0 else None,
            }
        by_split[split_name] = arms_summary
    return {
        "preflight": preflight,
        "eligible_tasks": [p["task_id"] for p in preflight if p["eligible"]],
        "excluded_tasks": [p["task_id"] for p in preflight if not p["eligible"]],
        "total_trials": len(receipts),
        "total_cost_usd": round(sum(float(r["cost_usd"]) for r in receipts), 6),
        "by_split": by_split,
    }


def write_report(analysis: dict[str, Any], out_path: Path = REPORT_PATH) -> None:
    lines = [
        "# OCMA-3 Experiment C — Authentic Historical Corpus Report (2026-12-07)",
        "",
        f"- **Total trials:** `{analysis['total_trials']}` | **Total spend:** `${analysis['total_cost_usd']:.4f}`",
        f"- **Eligible tasks (`{len(analysis['eligible_tasks'])}`):** `{', '.join(analysis['eligible_tasks'])}`",
        f"- **Excluded pre-flight (`{len(analysis['excluded_tasks'])}`):** `{', '.join(analysis['excluded_tasks']) or 'none'}`",
        "",
        "## 1. Pre-Flight Red-to-Green Corpus Verification",
        "",
        "| ID | Repo | Split | Family | Eligible | Local(parent) | Hidden(parent) FAIL | Local(fix) | Hidden(fix) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for p in analysis["preflight"]:
        lines.append(
            f"| `{p['task_id']}` | `{p['repo']}` | `{p['split']}` | `{p['defect_family']}` | "
            f"`{p['eligible']}` | `{p.get('local_parent_ok')}` | `{p.get('hidden_parent_fail')}` | "
            f"`{p.get('local_fix_ok')}` | `{p.get('hidden_fix_ok')}` |"
        )
    lines.extend(["", "## 2. Results by Split & Arm (Pareto Vector R = (V, T, K, H, D))", ""])
    for split_name in ("dev", "held_out", "all"):
        arms = analysis["by_split"].get(split_name, {})
        if not arms:
            continue
        lines.extend(
            [
                f"### Split: `{split_name}`",
                "",
                "| Arm | Trials | Pre Pass | Final Pass (`V`) | Escape Rate | Escalated | Valid CE | Cost USD (`K`) | Tokens | Wall s (`T`) | Residual (`D`) |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for arm in ARMS_EXP_C:
            if arm not in arms:
                continue
            a = arms[arm]
            r = a["pareto_R"]
            lines.append(
                f"| `{arm}` | {a['n_trials']} | {a['pre_hidden_pass']} | {r['V_verified_passes']} | "
                f"{a['defect_escape_rate']:.4f} | {a['escalated']} | {a['validated_counterexamples']} | "
                f"${r['K_cost_usd']:.4f} | {r['K_tokens_total']} | {r['T_wall_s']:.1f} | {r['D_residual_failures']} |"
            )
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OCMA-3 Experiment C historical runner")
    parser.add_argument("--verify-corpus", action="store_true")
    parser.add_argument("--split", choices=("dev", "held_out", "all"), default="all")
    parser.add_argument("--seeds", nargs="+", type=int, default=[0, 1])
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--max-campaign-usd", type=float, default=DEFAULT_MAX_CAMPAIGN_USD)
    parser.add_argument("--append", action="store_true")
    args = parser.parse_args(argv)

    preflight = verify_corpus()
    if args.verify_corpus:
        print(json.dumps(preflight, indent=2))
        return 0

    eligible_ids = {p["task_id"] for p in preflight if p["eligible"]}
    specs = [
        s
        for s in CORPUS_SPECS
        if s["task_id"] in eligible_ids and (args.split == "all" or s["split"] == args.split)
    ]
    jobs = [(s, arm, seed) for s in specs for arm in ARMS_EXP_C for seed in args.seeds]

    receipts: list[dict[str, Any]] = []
    if args.append and RECEIPTS_PATH.is_file():
        for line in RECEIPTS_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip():
                receipts.append(json.loads(line))

    spend_lock = threading.Lock()
    running_spend = sum(float(r["cost_usd"]) for r in receipts)
    stop_flag = False

    def _run_guarded(job: tuple[dict[str, Any], str, int]) -> dict[str, Any] | None:
        nonlocal running_spend, stop_flag
        with spend_lock:
            if stop_flag or running_spend >= args.max_campaign_usd:
                stop_flag = True
                return None
        spec, arm, seed = job
        rec = run_exp_c_trial(spec, arm, seed)
        with spend_lock:
            running_spend += float(rec["cost_usd"])
        return rec

    with ThreadPoolExecutor(max_workers=args.max_workers) as pool:
        futures = [pool.submit(_run_guarded, j) for j in jobs]
        for fut in as_completed(futures):
            rec = fut.result()
            if rec is not None:
                receipts.append(rec)

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    receipts.sort(key=lambda r: (r["task_id"], r["arm"], r["seed"]))
    RECEIPTS_PATH.write_text(
        "\n".join(json.dumps(r) for r in receipts) + ("\n" if receipts else ""),
        encoding="utf-8",
    )
    analysis = summarize_receipts(receipts, preflight)
    ANALYSIS_PATH.write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    write_report(analysis, REPORT_PATH)
    print(f"OK: {len(receipts)} receipts, total_cost=${analysis['total_cost_usd']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
