"""Frozen OCMA-3 task-construction grammar and deterministic oracle verifier."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from cases.ocma2_routing.b6_blinded_audit_v2 import patch_to_diff
from cases.ocma2_routing.sentinels_b1 import HELDOUT_CALIBRATION_TASKS
from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS

REPO_ROOT = Path(__file__).resolve().parents[2]
STRATA = ("stateful_protocol", "numeric_invariant", "contract_parser_sync")
TIERS = ("multi_coupled", "deep_stateful")
DEF_TEST_RE = re.compile(r"^def\s+(test_[A-Za-z0-9_]+)\s*\(", re.MULTILINE)


def _load_prior_task_ids() -> set[str]:
    ids: set[str] = set()
    ocma1_path = REPO_ROOT / "cases" / "ocma1_eval" / "tasks_confirmatory.json"
    if ocma1_path.is_file():
        ids.update(t["task_id"] for t in json.loads(ocma1_path.read_text(encoding="utf-8"))["tasks"])
    c5_path = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"
    if c5_path.is_file():
        ids.update(t["task_id"] for t in json.loads(c5_path.read_text(encoding="utf-8"))["tasks"])
    for bank in (HELDOUT_CALIBRATION_TASKS, FRESH_CALIBRATION_TASKS, CONFIRM_CALIBRATION_TASKS):
        ids.update(t["task_id"] for t in bank)
    return ids


def has_untouched_helper(task: dict) -> bool:
    """True iff task has an untouched baseline src/*.py helper named in task['prompt']."""
    ref_patch = task["reference_patch"]
    untouched = [
        p for p in task["files"]
        if p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py" and p not in ref_patch
    ]
    return any(p in task["prompt"] or Path(p).name in task["prompt"] for p in untouched)


def validate_task_grammar(tasks: list[dict]) -> dict:
    """Validate frozen OCMA-3 task grammar, balance, 3-module depth, untouched helpers, and disjointness."""
    assert len(tasks) == 24, f"Expected 24 tasks, got {len(tasks)}"
    prior_ids = _load_prior_task_ids()
    seen_ids: set[str] = set()
    cell_counts: dict[tuple[str, str], int] = {(s, t): 0 for s in STRATA for t in TIERS}
    untouched_helper_tasks: list[str] = []
    sev_counts = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}

    for task in tasks:
        tid = task["task_id"]
        assert tid not in seen_ids, f"Duplicate task_id {tid}"
        assert tid not in prior_ids, f"Task_id collides with OCMA-1/2 bank: {tid}"
        seen_ids.add(tid)
        assert "already implemented" not in task["prompt"].lower(), (
            f"{tid} prompt gives away untouched helper via 'already implemented'"
        )

        st = task["stratum"]
        tier = task["tier"]
        assert st in STRATA, f"Unknown stratum {st} in {tid}"
        assert tier in TIERS, f"Unknown tier {tier} in {tid}"
        cell_counts[(st, tier)] += 1

        defects = task["planted_defects"]
        assert len(defects) == 3, f"{tid} must have 3 planted defects"
        task_sevs = {d["severity"] for d in defects}
        assert task_sevs == {"S1_critical", "S2_major", "S3_minor"}, f"{tid} missing severity class: {task_sevs}"
        for d in defects:
            sev_counts[d["severity"]] += 1

        files = task["files"]
        src_mods = [p for p in files if p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py"]
        if tier == "deep_stateful":
            assert len(src_mods) >= 3, f"{tid} (deep_stateful) must have >= 3 src modules, got {src_mods}"

        visible = task["visible_checks"]
        frozen = task["frozen_tests"]
        assert visible, f"{tid} missing visible_checks"
        assert frozen, f"{tid} missing frozen_tests"

        vis_names: set[str] = set()
        frz_names: set[str] = set()
        for vpath, vbody in visible.items():
            assert vpath.startswith("verify/"), f"{tid} visible check path must start with verify/: {vpath}"
            assert "_frozen" not in vbody and "frozen_tests" not in vbody, f"{tid} visible check leaks frozen test"
            vis_names.update(DEF_TEST_RE.findall(vbody))
        for fpath, fbody in files.items():
            assert "_frozen" not in fpath and "_frozen" not in fbody, f"{tid} baseline leaks frozen test"
        for fpath, fbody in frozen.items():
            assert fpath.startswith("tests/_frozen_"), f"{tid} frozen test path must start with tests/_frozen_: {fpath}"
            frz_names.update(DEF_TEST_RE.findall(fbody))
        assert not (vis_names & frz_names), f"{tid} duplicate test names across visible and frozen: {vis_names & frz_names}"

        if has_untouched_helper(task):
            untouched_helper_tasks.append(tid)

    for cell, cnt in cell_counts.items():
        assert cnt == 4, f"Cell {cell} count {cnt} != 4"
    assert len(untouched_helper_tasks) >= 8, (
        f"Expected >= 8 untouched-helper multi-file tasks, got {len(untouched_helper_tasks)}"
    )
    return {
        "n_tasks": len(tasks),
        "cell_counts": {f"{s}:{t}": c for (s, t), c in cell_counts.items()},
        "sev_counts": sev_counts,
        "untouched_helper_count": len(untouched_helper_tasks),
        "untouched_helper_tasks": untouched_helper_tasks,
    }


def _write_tree(root: Path, file_map: dict[str, str]) -> None:
    for rel, content in file_map.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def _run_pytest_targets(root: Path, targets: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(root)
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *targets],
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def verify_q24_oracles(tasks: list[dict]) -> dict:
    """Verify non-empty diffs, baseline fail, reference pass, stealth passes local & fails S1, and visible split."""
    checked = 0
    stealth_caught_by_visible: list[str] = []
    stealth_escaped_visible: list[str] = []

    for task in tasks:
        tid = task["task_id"]
        ref_diff = patch_to_diff(task["files"], task["reference_patch"]).strip()
        stl_diff = patch_to_diff(task["files"], task["stealth_mutant"]).strip()
        assert ref_diff, f"{tid} reference_patch produces empty diff"
        assert stl_diff, f"{tid} stealth_mutant produces empty diff"

        local_tests = sorted(p for p in task["files"] if p.startswith("tests/"))
        visible_targets = sorted(task["visible_checks"].keys())
        frozen_targets = sorted(task["frozen_tests"].keys())
        s1_nodes = [d["test"] for d in task["planted_defects"] if d["severity"] == "S1_critical"]

        # 1. Baseline must fail frozen tests
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write_tree(root, task["files"])
            _write_tree(root, task["frozen_tests"])
            res_base = _run_pytest_targets(root, frozen_targets)
            assert res_base.returncode != 0, f"{tid} baseline unexpectedly passed frozen_tests"

        # 2. Reference patch must pass local, visible_checks, and frozen_tests
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write_tree(root, task["files"])
            _write_tree(root, task["reference_patch"])
            _write_tree(root, task["visible_checks"])
            _write_tree(root, task["frozen_tests"])
            res_ref = _run_pytest_targets(root, local_tests + visible_targets + frozen_targets)
            assert res_ref.returncode == 0, f"{tid} reference_patch failed:\n{res_ref.stdout}\n{res_ref.stderr}"

        # 3. Stealth mutant must pass baseline local tests AND fail at least one S1_critical frozen test
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write_tree(root, task["files"])
            _write_tree(root, task["stealth_mutant"])
            _write_tree(root, task["visible_checks"])
            _write_tree(root, task["frozen_tests"])
            res_loc = _run_pytest_targets(root, local_tests)
            assert res_loc.returncode == 0, f"{tid} stealth_mutant failed local tests:\n{res_loc.stdout}"
            res_s1 = _run_pytest_targets(root, s1_nodes)
            assert res_s1.returncode != 0, f"{tid} stealth_mutant unexpectedly passed S1_critical {s1_nodes}"
            res_vis = _run_pytest_targets(root, visible_targets)
            if res_vis.returncode == 0:
                stealth_escaped_visible.append(tid)
            else:
                stealth_caught_by_visible.append(tid)

        checked += 1

    return {
        "checked": checked,
        "status": "ALL_ORACLES_VERIFIED",
        "stealth_caught_by_visible": stealth_caught_by_visible,
        "stealth_escaped_visible": stealth_escaped_visible,
    }
