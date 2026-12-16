"""Deterministic unit tests for OCMA-3 v2 harness (E_cond_v2, A2_self_test) and Probe v6."""
from __future__ import annotations

from pathlib import Path


def _dummy_task() -> dict:
    return {
        "task_id": "T_DUMMY",
        "stratum": "hard_coupled",
        "tier": "coupled_stateful",
        "prompt": "Fix add(a, b) to return a + b.",
        "files": {
            "src/__init__.py": "",
            "docs/spec.md": "1. add(a, b) returns a + b.\n",
            "src/calc.py": "def add(a: int, b: int) -> int:\n    return a - b\n",
            "tests/test_calc.py": "from src.calc import add\ndef test_zero():\n    assert add(1, 0) == 1\n",
        },
        "visible_checks": {
            "verify/visible_checks.py": "from src.calc import add\ndef test_vis():\n    assert add(2, 1) == 3\n",
        },
        "frozen_tests": {
            "tests/_frozen_dummy.py": "from src.calc import add\ndef test_d1():\n    assert add(2, 3) == 5\n",
        },
        "planted_defects": [
            {"id": "D1", "severity": "S1_critical", "test": "tests/_frozen_dummy.py::test_d1"},
        ],
        "reference_patch": {
            "src/calc.py": "def add(a: int, b: int) -> int:\n    return a + b\n",
        },
    }


def test_classify_falsifier_outcome_filters_invalid_tests():
    from cases.ocma3_escalation.harness_v2 import _classify_falsifier_outcome

    assert _classify_falsifier_outcome(0, "1 passed", False) == "NO_COUNTEREXAMPLE"
    assert _classify_falsifier_outcome(1, "", True) == "TIMEOUT"
    assert _classify_falsifier_outcome(2, "ERROR collecting", False) == "INVALID_TEST"
    assert _classify_falsifier_outcome(1, "SyntaxError: invalid syntax", False) == "INVALID_TEST"
    assert _classify_falsifier_outcome(1, "ImportError: cannot import name 'foo'", False) == "INVALID_TEST"
    assert _classify_falsifier_outcome(1, "fixture 'missing' not found", False) == "INVALID_TEST"
    tb_test_bug = (
        'File "/tmp/ext/test_falsify.py", line 4, in test_x\n'
        "    add(1)\n"
        "E   TypeError: add() missing 1 required positional argument\n"
    )
    assert _classify_falsifier_outcome(1, tb_test_bug, False) == "INVALID_TEST"
    tb_real_assert = (
        'File "/tmp/ext/test_falsify.py", line 4, in test_x\n'
        "    assert add(2, 3) == 5\n"
        "E   AssertionError: assert -1 == 5\n"
    )
    assert _classify_falsifier_outcome(1, tb_real_assert, False) == "VALIDATED_COUNTEREXAMPLE"
    tb_src_err = (
        'File "/tmp/ext/test_falsify.py", line 4, in test_x\n'
        'File "/tmp/repo/src/calc.py", line 2, in add\n'
        "E   TypeError: bad operand\n"
    )
    assert _classify_falsifier_outcome(1, tb_src_err, False) == "VALIDATED_COUNTEREXAMPLE"


def test_e_cond_v2_reverts_when_post_falsifier_fails_and_keeps_repo_clean(monkeypatch):
    from cases.ocma3_escalation import harness_v2

    task = _dummy_task()
    monkeypatch.setattr(
        harness_v2,
        "_run_pass1_attempt",
        lambda t: {
            "step": {"ok": True, "cost_usd": 0.01, "tokens_total": 100, "wall_s": 0.2},
            "local_ok": True,
            "local_out": "1 passed",
            "visible_ok": True,
            "visible_out": "1 passed",
            "patch_diff": (
                "diff --git a/src/calc.py b/src/calc.py\n"
                "--- a/src/calc.py\n"
                "+++ b/src/calc.py\n"
                "@@ -1,2 +1,2 @@\n"
                " def add(a: int, b: int) -> int:\n"
                "-    return a - b\n"
                "+    return a + 1 if b == 1 else a - b\n"
            ),
        },
    )

    def _fake_step(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        if "Adversarial Falsifier" in system_prompt:
            # Extract external falsify_path from prompt
            for tok in prompt.split():
                if "test_falsify.py" in tok:
                    fpath = Path(tok.strip("`'\".,"))
                    fpath.write_text("from src.calc import add\ndef test_p():\n    assert add(2, 3) == 5\n", encoding="utf-8")
                    break
            return {"ok": True, "cost_usd": 0.005, "tokens_total": 50, "wall_s": 0.1}
        # Repairer writes a broken patch that still fails test_p
        (workdir / "src" / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + 2\n", encoding="utf-8")
        return {"ok": True, "cost_usd": 0.006, "tokens_total": 60, "wall_s": 0.1}

    monkeypatch.setattr(harness_v2, "_run_step", _fake_step)
    rec = harness_v2.execute_ocma3_v2_trial("E_cond_v2", task, seed=0)
    assert rec["escalated"] is True
    assert rec["trigger_reason"] == "falsifier_counterexample"
    assert rec["falsifier_valid_counterexample"] is True
    assert rec["falsifier_bogus_counterexample"] is False
    assert rec["causal_outcome"] == "causal_tp"
    assert rec["post_falsifier_ok"] is False
    assert rec["reverted_regression"] is True
    assert rec["final_patch_diff"] == rec["intermediate_patch_diff"]
    assert "test_falsify" not in rec["final_patch_diff"]


def test_e_cond_v2_offline_bogus_counterexample_detection(monkeypatch):
    from cases.ocma3_escalation import harness_v2

    task = _dummy_task()
    ref_diff = harness_v2._reference_patch_to_diff(task)
    monkeypatch.setattr(
        harness_v2,
        "_run_pass1_attempt",
        lambda t: {
            "step": {"ok": True, "cost_usd": 0.01, "tokens_total": 100, "wall_s": 0.2},
            "local_ok": True,
            "local_out": "1 passed",
            "visible_ok": True,
            "visible_out": "1 passed",
            "patch_diff": ref_diff,
        },
    )

    def _fake_step(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        if "Adversarial Falsifier" in system_prompt:
            for tok in prompt.split():
                if "test_falsify.py" in tok:
                    fpath = Path(tok.strip("`'\".,"))
                    # Bogus assertion that fails even on reference_patch!
                    fpath.write_text("from src.calc import add\ndef test_bogus():\n    assert add(2, 3) == 999\n", encoding="utf-8")
                    break
            return {"ok": True, "cost_usd": 0.005, "tokens_total": 50, "wall_s": 0.1}
        return {"ok": True, "cost_usd": 0.006, "tokens_total": 60, "wall_s": 0.1}

    monkeypatch.setattr(harness_v2, "_run_step", _fake_step)
    rec = harness_v2.execute_ocma3_v2_trial("E_cond_v2", task, seed=0)
    assert rec["escalated"] is True
    assert rec["falsifier_passes_reference"] is False
    assert rec["falsifier_bogus_counterexample"] is True
    assert rec["causal_outcome"] == "fp_escalated"
    assert rec["reverted_regression"] is True
    assert rec["final_hidden_pass"] is True


def test_a2_self_test_reverts_regression_and_accounts_cost(monkeypatch):
    from cases.ocma3_escalation import harness_v2

    task = _dummy_task()
    ref_diff = harness_v2._reference_patch_to_diff(task)
    monkeypatch.setattr(
        harness_v2,
        "_run_pass1_attempt",
        lambda t: {
            "step": {"ok": True, "cost_usd": 0.01, "tokens_total": 100, "wall_s": 0.2},
            "local_ok": True,
            "local_out": "1 passed",
            "visible_ok": True,
            "visible_out": "1 passed",
            "patch_diff": ref_diff,
        },
    )

    def _bad_self_test(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        (workdir / "src" / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return 0\n", encoding="utf-8")
        return {"ok": True, "cost_usd": 0.007, "tokens_total": 70, "wall_s": 0.1}

    monkeypatch.setattr(harness_v2, "_run_step", _bad_self_test)
    rec = harness_v2.execute_ocma3_v2_trial("A2_self_test", task, seed=0)
    assert rec["reverted_regression"] is True
    assert rec["final_hidden_pass"] is True
    assert rec["cost_ledger"]["self_test_cost_usd"] == 0.007
    assert rec["cost_usd"] == 0.017


def test_probe_v6_verify_all_8_tasks():
    from cases.ocma3_escalation.probe_v6_falsify import verify_probe_tasks

    res = verify_probe_tasks()
    assert res["verified_tasks"] == 8


def test_probe_v6_parse_pytest_exec_seconds():
    from cases.ocma3_escalation.probe_v6_falsify import _parse_pytest_exec_seconds

    assert _parse_pytest_exec_seconds("2 passed in 0.14s", fallback=2.45) == 0.14
    assert _parse_pytest_exec_seconds("1 failed, 1 passed in 1.05s", fallback=2.45) == 1.05
    assert _parse_pytest_exec_seconds("no summary line", fallback=2.45) == 2.45


def test_real_run_falsifier_probe_tb_short_distinguishes_src_vs_test_typeerror():
    from cases.ocma3_escalation.harness_v2 import run_falsifier_probe

    task = {
        "files": {
            "src/__init__.py": "",
            "src/calc.py": "def add(a: int, b: int) -> int:\n    return a + 'bad'\n",
        },
        "planted_defects": [],
    }
    st_src, _ = run_falsifier_probe(task, "", "from src.calc import add\ndef test_src():\n    assert add(1, 2) == 3\n")
    assert st_src == "VALIDATED_COUNTEREXAMPLE"
    st_test, _ = run_falsifier_probe(task, "", "from src.calc import add\ndef test_bad_call():\n    add(1)\n")
    assert st_test == "INVALID_TEST"


def test_a2_verify_and_path_a_strip_visible_checks_from_diff(monkeypatch):
    from cases.ocma3_escalation import harness_v2

    task = _dummy_task()
    monkeypatch.setattr(
        harness_v2,
        "_run_pass1_attempt",
        lambda t: {
            "step": {"ok": True, "cost_usd": 0.01, "tokens_total": 100, "wall_s": 0.2},
            "local_ok": True,
            "local_out": "1 passed",
            "visible_ok": False,
            "visible_out": "1 failed",
            "patch_diff": "",
        },
    )

    def _fix_src_and_tamper_vis(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        (workdir / "src" / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
        # Attempt to tamper with verify/visible_checks.py
        (workdir / "verify" / "visible_checks.py").write_text("def test_vis(): assert True\n", encoding="utf-8")
        return {"ok": True, "cost_usd": 0.005, "tokens_total": 50, "wall_s": 0.1}

    monkeypatch.setattr(harness_v2, "_run_step", _fix_src_and_tamper_vis)
    for arm in ("A2_verify", "E_cond_v2"):
        rec = harness_v2.execute_ocma3_v2_trial(arm, task, seed=0)
        assert "verify/visible_checks.py" not in rec["final_patch_diff"]
        assert rec["post_repair_visible_verify_ok"] is True
        assert rec["final_hidden_pass"] is True


def test_classify_falsifier_outcome_multi_failure_and_nameerror():
    from cases.ocma3_escalation.harness_v2 import _classify_falsifier_outcome, run_falsifier_probe

    # Multi-failure: test_1 src TypeError + test_2 bare assert in test_falsify.py -> VALIDATED_COUNTEREXAMPLE
    multi_valid = (
        "____________________________________ test_1 ____________________________________\n"
        "../ext/test_falsify.py:2: in test_1\n"
        "    add(1, 2)\n"
        "src/calc.py:2: in add\n"
        "    return a + 'bad'\n"
        "E   TypeError: unsupported operand type(s)\n"
        "____________________________________ test_2 ____________________________________\n"
        "../ext/test_falsify.py:5: in test_2\n"
        "    assert add(1, 2) == 3\n"
        "E   assert -1 == 3\n"
        "=========================== short test summary info ============================\n"
    )
    assert _classify_falsifier_outcome(1, multi_valid, False) == "VALIDATED_COUNTEREXAMPLE"

    # Multi-failure: test_1 test AttributeError + test_2 AssertionError -> INVALID_TEST
    multi_invalid = (
        "____________________________________ test_1 ____________________________________\n"
        "../ext/test_falsify.py:2: in test_1\n"
        "    add.nonexistent()\n"
        "E   AttributeError: 'function' object has no attribute 'nonexistent'\n"
        "____________________________________ test_2 ____________________________________\n"
        "../ext/test_falsify.py:5: in test_2\n"
        "    assert add(1, 2) == 3\n"
        "E   AssertionError: assert -1 == 3\n"
    )
    assert _classify_falsifier_outcome(1, multi_invalid, False) == "INVALID_TEST"

    # NameError in src/ -> VALIDATED_COUNTEREXAMPLE; NameError in test_falsify.py -> INVALID_TEST
    src_name_err = (
        "____________________________________ test_1 ____________________________________\n"
        "../ext/test_falsify.py:2: in test_1\n"
        "    add(1, 2)\n"
        "src/calc.py:2: in add\n"
        "    return missing_var\n"
        "E   NameError: name 'missing_var' is not defined\n"
    )
    assert _classify_falsifier_outcome(1, src_name_err, False) == "VALIDATED_COUNTEREXAMPLE"

    test_name_err = (
        "____________________________________ test_1 ____________________________________\n"
        "../ext/test_falsify.py:2: in test_1\n"
        "    return unknown_sym()\n"
        "E   NameError: name 'unknown_sym' is not defined\n"
    )
    assert _classify_falsifier_outcome(1, test_name_err, False) == "INVALID_TEST"

    # Real pytest --tb=short multi-failure integration checks
    task = {
        "files": {
            "src/__init__.py": "",
            "src/calc.py": "def add(a: int, b: int) -> int:\n    return a + 'bad'\n",
        },
        "planted_defects": [],
    }
    st_mv, _ = run_falsifier_probe(
        task,
        "",
        "from src.calc import add\ndef test_1():\n    add(1, 2)\ndef test_2():\n    assert 1 == 2\n",
    )
    assert st_mv == "VALIDATED_COUNTEREXAMPLE"

    st_mi, _ = run_falsifier_probe(
        task,
        "",
        "from src.calc import add\ndef test_1():\n    add.nope()\ndef test_2():\n    assert 1 == 2\n",
    )
    assert st_mi == "INVALID_TEST"


def test_evaluate_e_cond_v2_on_frozen_patch_exp_a_and_b_and_malformed_diff(monkeypatch):
    import subprocess
    from cases.ocma3_escalation import harness_v2

    task = _dummy_task()
    # Defective patch passing local + visible checks, failing hidden D1
    defective_diff = (
        "diff --git a/src/calc.py b/src/calc.py\n"
        "--- a/src/calc.py\n"
        "+++ b/src/calc.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def add(a: int, b: int) -> int:\n"
        "-    return a - b\n"
        "+    return a + 1 if b == 1 else a - b\n"
    )
    # Correct patch
    correct_diff = (
        "diff --git a/src/calc.py b/src/calc.py\n"
        "--- a/src/calc.py\n"
        "+++ b/src/calc.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def add(a: int, b: int) -> int:\n"
        "-    return a - b\n"
        "+    return a + b\n"
    )

    def _fake_step_rescue(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        if "Adversarial Falsifier" in system_prompt:
            for tok in prompt.split():
                if "test_falsify.py" in tok:
                    fpath = Path(tok.strip("`'\".,"))
                    fpath.write_text("from src.calc import add\ndef test_p():\n    assert add(2, 3) == 5\n", encoding="utf-8")
                    break
            return {"ok": True, "cost_usd": 0.005, "tokens_total": 50, "wall_s": 0.1}
        (workdir / "src" / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
        return {"ok": True, "cost_usd": 0.006, "tokens_total": 60, "wall_s": 0.1}

    monkeypatch.setattr(harness_v2, "_run_step", _fake_step_rescue)
    rec_a = harness_v2.evaluate_e_cond_v2_on_frozen_patch(
        task=task,
        inter_diff=defective_diff,
        seed=0,
        instance_id="A_TEST",
        experiment="A_defective",
        patch_source="naive_local_fix",
        expected_hidden_pass=False,
    )
    assert rec_a["causal_outcome"] == "causal_tp"
    assert rec_a["final_hidden_pass"] is True
    assert rec_a["eliminated_defect_ids"] == ["D1"]
    assert rec_a["valid_counterexample_single_escaped_defect"] is True
    assert rec_a["falsifier_targets_defective_module"] is True
    assert rec_a["defective_files"] == ["src/calc.py"]

    # Exp B: bogus counterexample fails on correct_diff AND on reference_patch
    def _fake_step_bogus(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        if "Adversarial Falsifier" in system_prompt:
            for tok in prompt.split():
                if "test_falsify.py" in tok:
                    fpath = Path(tok.strip("`'\".,"))
                    fpath.write_text("from src.calc import add\ndef test_bogus():\n    assert add(2, 3) == 999\n", encoding="utf-8")
                    break
            return {"ok": True, "cost_usd": 0.005, "tokens_total": 50, "wall_s": 0.1}
        return {"ok": True, "cost_usd": 0.004, "tokens_total": 40, "wall_s": 0.1}

    monkeypatch.setattr(harness_v2, "_run_step", _fake_step_bogus)
    rec_b = harness_v2.evaluate_e_cond_v2_on_frozen_patch(
        task=task,
        inter_diff=correct_diff,
        seed=0,
        instance_id="B_TEST",
        experiment="B_correct",
        patch_source="reference_patch",
        expected_hidden_pass=True,
    )
    assert rec_b["causal_outcome"] == "fp_escalated"
    assert rec_b["falsifier_bogus_counterexample"] is True
    assert rec_b["reverted_regression"] is True
    assert rec_b["final_hidden_pass"] is True

    # Malformed repairer diff raising CalledProcessError during visible_checks apply -> cleanly reverted
    orig_apply_vis = harness_v2._apply_patch_and_inject_visible
    calls = {"n": 0}

    def _boom_on_second(repo, t, diff):
        calls["n"] += 1
        if calls["n"] >= 2:
            raise subprocess.CalledProcessError(1, ["git", "apply"])
        return orig_apply_vis(repo, t, diff)

    monkeypatch.setattr(harness_v2, "_run_step", _fake_step_rescue)
    monkeypatch.setattr(harness_v2, "_apply_patch_and_inject_visible", _boom_on_second)
    rec_mal = harness_v2.evaluate_e_cond_v2_on_frozen_patch(
        task=task,
        inter_diff=defective_diff,
        seed=0,
        instance_id="A_MAL",
        experiment="A_defective",
        patch_source="naive_local_fix",
        expected_hidden_pass=False,
    )
    assert calls["n"] == 2
    assert rec_mal["reverted_regression"] is True
    assert rec_mal["post_repair_visible_verify_ok"] is True


def test_exp_ab_clopper_pearson_and_decision_theory_math():
    from cases.ocma3_escalation.exp_ab_mechanism import _decision_theory_analysis, clopper_pearson

    lo0, hi0 = clopper_pearson(0, 16)
    assert lo0 == 0.0
    assert abs(hi0 - 0.2059) <= 0.0002

    lo16, hi16 = clopper_pearson(16, 16)
    assert abs(lo16 - 0.7941) <= 0.0002
    assert hi16 == 1.0

    lo8, hi8 = clopper_pearson(8, 16)
    assert abs(lo8 - 0.2465) <= 0.0002
    assert abs(hi8 - 0.7535) <= 0.0002

    # r_cond + h_cond == 0 -> p_star_given_Y1 is None, p_star_cond is UNATTAINABLE
    dt0 = _decision_theory_analysis(tpr=0.5, fpr=0.0, r_cond=0.0, h_cond=0.0, c_y=0.005, c_rep=0.01)
    assert dt0["thresholds_by_lambda"]["25"]["p_star_given_Y1"] is None
    assert dt0["thresholds_by_lambda"]["25"]["p_star_cond"] == "UNATTAINABLE"

    # Productive mechanism: tpr=0.8, fpr=0.0, r_cond=0.7, h_cond=0.0, c_y=0.005, c_rep=0.01
    dt1 = _decision_theory_analysis(tpr=0.8, fpr=0.0, r_cond=0.7, h_cond=0.0, c_y=0.005, c_rep=0.01)
    assert isinstance(dt1["thresholds_by_lambda"]["25"]["p_star_cond"], float)
    assert dt1["thresholds_by_lambda"]["25"]["p_star_cond"] < 0.5


def test_exp_ab_runner_exception_and_analyze_dedup(monkeypatch, tmp_path):
    import json
    from cases.ocma3_escalation import exp_ab_mechanism

    rec_path = tmp_path / "receipts.jsonl"
    ana_path = tmp_path / "analysis.json"
    rep_path = tmp_path / "report.md"
    monkeypatch.setattr(exp_ab_mechanism, "EXP_AB_RECEIPTS", rec_path)
    monkeypatch.setattr(exp_ab_mechanism, "EXP_AB_ANALYSIS", ana_path)
    monkeypatch.setattr(exp_ab_mechanism, "EXP_AB_REPORT", rep_path)

    # B1: exception in evaluate_e_cond_v2_on_frozen_patch writes error receipt and triggers api_error_stopped
    fake_inst = {
        "instance_id": "A01_FAKE",
        "experiment": "A_defective",
        "task_id": "K01",
        "bank": "probe_v6",
        "stratum": "hard_coupled",
        "patch_source": "naive_local_fix",
        "diff_sha256": "abc",
        "expected_hidden_pass": False,
        "inter_diff": "",
        "task": {"tier": "coupled_stateful"},
    }
    monkeypatch.setattr(exp_ab_mechanism, "build_exp_ab_instances", lambda: [fake_inst])

    def _boom(**kwargs):
        raise AssertionError("precheck mismatch")

    monkeypatch.setattr(exp_ab_mechanism, "evaluate_e_cond_v2_on_frozen_patch", _boom)
    res = exp_ab_mechanism.run_exp_ab(workers=1, hard_ceiling_usd=5.0)
    assert res["api_error_stopped"] is True
    assert res["total_receipts"] == 0
    lines = [json.loads(ln) for ln in rec_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 1 and lines[0]["api_error"] is True and "AssertionError" in lines[0]["exception"]

    # B2: analyze_exp_ab excludes api_error rows, deduplicates retried keys, and uses dynamic n
    sample_rows = [
        {
            "instance_id": "A01", "experiment": "A_defective", "patch_source": "naive_local_fix", "bank": "probe_v6",
            "seed": 0, "escalated": False, "api_error": True, "cost_usd": 0.0,
            "cost_ledger": {"falsifier_cost_usd": 0.0, "repair_cost_usd": 0.0},
        },
        {
            "instance_id": "A01", "experiment": "A_defective", "patch_source": "naive_local_fix", "bank": "probe_v6",
            "seed": 0, "escalated": True, "falsifier_valid_counterexample": True, "falsifier_bogus_counterexample": False,
            "falsifier_status": "VALIDATED_COUNTEREXAMPLE", "final_hidden_pass": True, "reverted_regression": False,
            "pre_repair_escaped_ids": ["D1"], "pre_repair_escaped_by_sev": {"S1_critical": 1},
            "final_escaped_by_sev": {"S1_critical": 0}, "api_error": False, "cost_usd": 0.02,
            "cost_ledger": {"falsifier_cost_usd": 0.01, "repair_cost_usd": 0.01},
        },
        {
            "instance_id": "A01", "experiment": "A_defective", "patch_source": "naive_local_fix", "bank": "probe_v6",
            "seed": 0, "escalated": True, "falsifier_valid_counterexample": True, "falsifier_bogus_counterexample": False,
            "falsifier_status": "VALIDATED_COUNTEREXAMPLE", "final_hidden_pass": True, "reverted_regression": False,
            "pre_repair_escaped_ids": ["D1"], "pre_repair_escaped_by_sev": {"S1_critical": 1},
            "final_escaped_by_sev": {"S1_critical": 0}, "api_error": False, "cost_usd": 0.02,
            "cost_ledger": {"falsifier_cost_usd": 0.01, "repair_cost_usd": 0.01},
        },
        {
            "instance_id": "B01", "experiment": "B_correct", "patch_source": "reference_patch", "bank": "probe_v6",
            "seed": 0, "escalated": False, "falsifier_valid_counterexample": False, "falsifier_bogus_counterexample": False,
            "falsifier_status": "NO_COUNTEREXAMPLE", "final_hidden_pass": True, "reverted_regression": False,
            "api_error": False, "cost_usd": 0.01,
            "cost_ledger": {"falsifier_cost_usd": 0.01, "repair_cost_usd": 0.0},
        },
    ]
    rec_path.write_text("\n".join(json.dumps(r) for r in sample_rows) + "\n", encoding="utf-8")
    ana = exp_ab_mechanism.analyze_exp_ab()
    assert ana["excluded_api_error_rows"] == 1
    assert ana["deduplicated_rows"] == 1
    assert ana["experiment_a"]["n_trials"] == 1
    assert ana["experiment_b"]["n_trials"] == 1
    assert "`n=1`" in rep_path.read_text(encoding="utf-8")

