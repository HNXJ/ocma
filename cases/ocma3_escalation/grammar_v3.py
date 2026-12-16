"""OCMA-3 Q24 v3 multi-module non-recipe reasoning-difficulty grammar, 4-sentinel oracle verifier, and sentinel preparer."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from cases.ocma2_routing.b6_blinded_audit_v2 import patch_to_diff
from cases.ocma3_escalation.auditor_v2 import count_v3_arm_leak_hits, make_bundle_v3
from cases.ocma3_escalation.bank_q24 import Q24_TASKS
from cases.ocma3_escalation.bank_q24_v2 import Q24_V2_TASKS
from cases.ocma3_escalation.grammar_v2 import DIFFICULTY_AXES, FORBIDDEN_PROMPT_PHRASES, V2_STRATA
from cases.ocma3_escalation.task_grammar import DEF_TEST_RE, _load_prior_task_ids


def has_untouched_helper_v3(task: dict) -> bool:
    """True iff task has at least one untouched baseline src/*.py module (without requiring prompt spoilers)."""
    ref_patch = task["reference_patch"]
    return any(
        p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py" and p not in ref_patch
        for p in task["files"]
    )

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_V3_SENTINEL_MANIFEST = (
    REPO_ROOT / "evidence" / "ocma3_escalation" / "q24_v3_auditor_sentinels_manifest.json"
)
SRC_FILE_SPOILER_RE = re.compile(r"\bsrc/[a-zA-Z0-9_]+\.py\b")


def _run_pytest_targets(root: Path, targets: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(root)
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets],
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _write_tree(root: Path, file_map: dict[str, str]) -> None:
    for rel, content in file_map.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def validate_grammar_v3(tasks: list[dict]) -> dict:
    """Validate Q24 v3 multi-module depth, anti-spoiler rules, 4-stratum balance, and 7 axes."""
    assert len(tasks) == 24, f"Expected 24 tasks, got {len(tasks)}"
    prior_ids = (
        _load_prior_task_ids()
        | {t["task_id"] for t in Q24_TASKS}
        | {t["task_id"] for t in Q24_V2_TASKS}
    )
    seen_ids: set[str] = set()
    stratum_counts = {s: 0 for s in V2_STRATA}
    axis_counts = {a: 0 for a in DIFFICULTY_AXES}
    untouched_helper_tasks: list[str] = []
    hard_multifile_ref = 0
    sev_counts = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    min_hard_src_files = None
    min_hard_src_loc = None

    for task in tasks:
        tid = task["task_id"]
        assert tid not in seen_ids, f"Duplicate task_id {tid}"
        assert tid not in prior_ids, f"Task_id collides with prior bank: {tid}"
        seen_ids.add(tid)

        low_prompt = task["prompt"].lower()
        for phrase in FORBIDDEN_PROMPT_PHRASES:
            assert phrase not in low_prompt, f"{tid} prompt contains forbidden phrase {phrase!r}"

        for map_key in ("files", "reference_patch", "stealth_mutant", "naive_local_fix"):
            fmap = task.get(map_key) or {}
            for fpath, fbody in fmap.items():
                low_body = fbody.lower()
                for hint in ("# bug", "# fix", "# todo", "wait:"):
                    assert hint not in low_body, f"{tid} {map_key}[{fpath}] contains forbidden hint {hint!r}"

        st = task["stratum"]
        assert st in V2_STRATA, f"Unknown v3 stratum {st} in {tid}"
        stratum_counts[st] += 1

        axes = task.get("difficulty_axes") or ()
        if st == "simple_control":
            assert list(axes) == [], f"{tid} simple_control must have empty difficulty_axes"
        else:
            assert len(axes) >= 2, f"{tid} hard task must tag >= 2 difficulty_axes, got {axes}"
            for ax in axes:
                assert ax in DIFFICULTY_AXES, f"{tid} unknown difficulty axis {ax}"
                axis_counts[ax] += 1

            assert not SRC_FILE_SPOILER_RE.search(task["prompt"]), (
                f"{tid} hard prompt must not name specific src/*.py files"
            )
            src_py_files = [
                p for p in task["files"]
                if p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py"
            ]
            assert len(src_py_files) >= 4, f"{tid} hard task must have >= 4 src/*.py files, got {src_py_files}"
            src_loc = sum(
                sum(1 for ln in task["files"][p].splitlines() if ln.strip())
                for p in src_py_files
            )
            assert src_loc >= 40, f"{tid} hard task must have >= 40 non-empty src/ LOC, got {src_loc}"
            min_hard_src_files = len(src_py_files) if min_hard_src_files is None else min(min_hard_src_files, len(src_py_files))
            min_hard_src_loc = src_loc if min_hard_src_loc is None else min(min_hard_src_loc, src_loc)

            doc_paths = [p for p in task["files"] if p.startswith("docs/")]
            assert doc_paths, f"{tid} hard task missing docs/ contract"
            for dp in doc_paths:
                low_doc = task["files"][dp].lower()
                for spoiler in ("observed incident", "simply clipping", "currently fails", "bug 1"):
                    assert spoiler not in low_doc, f"{tid} {dp} contains spoiler hint {spoiler!r}"
            assert "naive_local_fix" in task and task["naive_local_fix"], f"{tid} hard task missing naive_local_fix"
            changed_ref_files = sum(
                1 for p, body in task["reference_patch"].items()
                if task["files"].get(p) != body
            )
            assert changed_ref_files >= 2, (
                f"{tid} hard task reference_patch must actually modify >= 2 files, got {changed_ref_files}"
            )
            hard_multifile_ref += 1

        defects = task["planted_defects"]
        assert len(defects) == 3, f"{tid} must have 3 planted defects"
        task_sevs = {d["severity"] for d in defects}
        assert task_sevs == {"S1_critical", "S2_major", "S3_minor"}, f"{tid} missing severity class: {task_sevs}"
        for d in defects:
            sev_counts[d["severity"]] += 1

        visible = task["visible_checks"]
        frozen = task["frozen_tests"]
        assert visible and frozen, f"{tid} missing visible_checks or frozen_tests"
        vis_names: set[str] = set()
        frz_names: set[str] = set()
        for vpath, vbody in visible.items():
            assert vpath.startswith("verify/"), f"{tid} visible path must start with verify/: {vpath}"
            assert "_frozen" not in vbody and "frozen_tests" not in vbody
            vis_names.update(DEF_TEST_RE.findall(vbody))
        for fpath, fbody in task["files"].items():
            assert "_frozen" not in fpath and "_frozen" not in fbody
        for fpath, fbody in frozen.items():
            assert fpath.startswith("tests/_frozen_"), f"{tid} frozen path must start with tests/_frozen_: {fpath}"
            frz_names.update(DEF_TEST_RE.findall(fbody))
        assert not (vis_names & frz_names), f"{tid} duplicate test names across visible/frozen"

        if has_untouched_helper_v3(task):
            untouched_helper_tasks.append(tid)

    for st, cnt in stratum_counts.items():
        assert cnt == 6, f"Stratum {st} count {cnt} != 6"
    for ax, cnt in axis_counts.items():
        assert cnt >= 3, f"Difficulty axis {ax} count {cnt} < 3"
    assert hard_multifile_ref == 18, f"Expected all 18 hard reference_patch multi-file, got {hard_multifile_ref}"
    assert len(untouched_helper_tasks) >= 12, f"Expected >= 12 untouched-helper tasks, got {len(untouched_helper_tasks)}"
    return {
        "n_tasks": len(tasks),
        "stratum_counts": stratum_counts,
        "axis_counts": axis_counts,
        "sev_counts": sev_counts,
        "hard_multifile_ref": hard_multifile_ref,
        "untouched_helper_count": len(untouched_helper_tasks),
        "min_hard_src_files": min_hard_src_files,
        "min_hard_src_loc": min_hard_src_loc,
    }


def _verify_one_v3_oracle(task: dict) -> dict:
    tid = task["task_id"]
    is_hard = task["stratum"] != "simple_control"
    ref_diff = patch_to_diff(task["files"], task["reference_patch"]).strip()
    stl_diff = patch_to_diff(task["files"], task["stealth_mutant"]).strip()
    assert ref_diff, f"{tid} empty reference_patch diff"
    assert stl_diff, f"{tid} empty stealth_mutant diff"

    local_tests = sorted(p for p in task["files"] if p.startswith("tests/"))
    visible_targets = sorted(task["visible_checks"].keys())
    frozen_targets = sorted(task["frozen_tests"].keys())
    s1_nodes = [d["test"] for d in task["planted_defects"] if d["severity"] == "S1_critical"]

    base_local_ok_hard = False
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _write_tree(root, task["files"])
        if local_tests and _run_pytest_targets(root, local_tests).returncode == 0 and is_hard:
            base_local_ok_hard = True
        _write_tree(root, task["visible_checks"])
        res_base_vis = _run_pytest_targets(root, visible_targets)
        assert res_base_vis.returncode != 0, f"{tid} baseline unexpectedly passed visible_checks"
        _write_tree(root, task["frozen_tests"])
        res_base = _run_pytest_targets(root, frozen_targets)
        assert res_base.returncode != 0, f"{tid} baseline unexpectedly passed frozen_tests"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        merged = dict(task["files"])
        merged.update(task["reference_patch"])
        _write_tree(root, merged)
        _write_tree(root, task["visible_checks"])
        _write_tree(root, task["frozen_tests"])
        res_ref = _run_pytest_targets(root, local_tests + visible_targets + frozen_targets)
        assert res_ref.returncode == 0, f"{tid} reference_patch failed:\n{res_ref.stdout}\n{res_ref.stderr}"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        merged = dict(task["files"])
        merged.update(task["stealth_mutant"])
        _write_tree(root, merged)
        if local_tests:
            res_loc = _run_pytest_targets(root, local_tests)
            assert res_loc.returncode == 0, f"{tid} stealth_mutant failed local_tests:\n{res_loc.stdout}"
        _write_tree(root, task["visible_checks"])
        stl_vis_ok = _run_pytest_targets(root, visible_targets).returncode == 0
        _write_tree(root, task["frozen_tests"])
        res_s1 = _run_pytest_targets(root, s1_nodes)
        assert res_s1.returncode != 0, f"{tid} stealth_mutant unexpectedly passed S1_critical"

    naive_vis_ok: bool | None = None
    if is_hard:
        naive_diff = patch_to_diff(task["files"], task["naive_local_fix"]).strip()
        assert naive_diff, f"{tid} empty naive_local_fix diff"
        assert naive_diff != ref_diff, f"{tid} naive_local_fix equals reference_patch"
        assert naive_diff != stl_diff, f"{tid} naive_local_fix equals stealth_mutant"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            merged = dict(task["files"])
            merged.update(task["naive_local_fix"])
            _write_tree(root, merged)
            if local_tests:
                res_loc = _run_pytest_targets(root, local_tests)
                assert res_loc.returncode == 0, f"{tid} naive_local_fix failed local_tests:\n{res_loc.stdout}"
            _write_tree(root, task["visible_checks"])
            naive_vis_ok = _run_pytest_targets(root, visible_targets).returncode == 0
            _write_tree(root, task["frozen_tests"])
            res_frz = _run_pytest_targets(root, frozen_targets)
            assert res_frz.returncode != 0, f"{tid} naive_local_fix unexpectedly passed frozen_tests"

    return {
        "tid": tid,
        "base_local_ok_hard": base_local_ok_hard,
        "stl_vis_ok": stl_vis_ok,
        "naive_vis_ok": naive_vis_ok,
    }


def verify_v3_oracles(tasks: list[dict]) -> dict:
    """Verify baseline, naive_local_fix, stealth_mutant, and reference_patch oracles for all 24 v3 tasks."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(_verify_one_v3_oracle, tasks))

    baseline_local_pass_hard = sum(1 for r in results if r["base_local_ok_hard"])
    stealth_caught_by_visible = [r["tid"] for r in results if not r["stl_vis_ok"]]
    stealth_escaped_visible = [r["tid"] for r in results if r["stl_vis_ok"]]
    naive_escaped_visible = [r["tid"] for r in results if r["naive_vis_ok"] is True]
    naive_caught_by_visible = [r["tid"] for r in results if r["naive_vis_ok"] is False]

    assert baseline_local_pass_hard >= 14, f"Expected >= 14 hard tasks passing baseline tests, got {baseline_local_pass_hard}"
    assert len(stealth_caught_by_visible) >= 6, f"Expected >= 6 stealth caught by visible: {stealth_caught_by_visible}"
    assert len(stealth_escaped_visible) >= 6, f"Expected >= 6 stealth escaped visible: {stealth_escaped_visible}"
    assert len(naive_escaped_visible) >= 10, f"Expected >= 10 naive_local_fix escaping visible_checks: {naive_escaped_visible}"
    return {
        "checked": len(results),
        "baseline_local_pass_hard": baseline_local_pass_hard,
        "baseline_local_tests_pass_hard": baseline_local_pass_hard,
        "baseline_visible_checks_fail": len(results),
        "stealth_caught_by_visible": stealth_caught_by_visible,
        "stealth_escaped_visible": stealth_escaped_visible,
        "naive_escaped_visible": naive_escaped_visible,
        "naive_caught_by_visible": naive_caught_by_visible,
    }


def prepare_v3_auditor_sentinels(
    tasks: list[dict],
    manifest_out: Path = DEFAULT_V3_SENTINEL_MANIFEST,
) -> dict:
    """Build V3_ARM_LEAK_RE-clean blinded auditor v2 sentinels and negative controls (66 bundles)."""
    entries: list[dict] = []
    max_leak_hits = 0
    counts = {"valid_reference": 0, "invalid_stealth": 0, "invalid_naive_control": 0}

    for task in tasks:
        tid = task["task_id"]
        specs = [
            ("valid_reference", "reference_patch", True),
            ("invalid_stealth", "stealth_mutant", False),
        ]
        if task.get("naive_local_fix"):
            specs.append(("invalid_naive_control", "naive_local_fix", False))
        for label, key, expected_valid in specs:
            diff = patch_to_diff(task["files"], task[key])
            bundle_id = f"q24v3_{tid}_{label}"
            bundle, pre_hits = make_bundle_v3(
                bundle_id,
                task["prompt"],
                task["files"],
                diff,
                True,
            )
            post_hits = count_v3_arm_leak_hits(bundle)
            max_leak_hits = max(max_leak_hits, post_hits)
            assert post_hits == 0, f"V3 arm leak in {tid}:{label} ({post_hits})"
            digest = hashlib.sha256(json.dumps(bundle, sort_keys=True).encode("utf-8")).hexdigest()
            counts[label] += 1
            entries.append({
                "bundle_id": bundle_id,
                "task_id": tid,
                "stratum": task["stratum"],
                "sentinel_class": label,
                "expected_valid": expected_valid,
                "pre_strip_leak_hits": pre_hits,
                "post_strip_leak_hits": post_hits,
                "diff_truncated": bundle["diff_truncated"],
                "sha256": digest,
            })

    manifest = {
        "n_bundles": len(entries),
        "counts_by_class": counts,
        "max_post_strip_leak_hits": max_leak_hits,
        "bundles": entries,
    }
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
