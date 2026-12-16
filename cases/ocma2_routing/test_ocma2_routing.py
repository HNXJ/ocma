"""Comprehensive deterministic unit, contract, anti-leakage, and statistical tests for OCMA-2 (B1-B4)."""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path

import pytest

from cases.ocma2_routing import complexity, router, stats_audit, w8_canonical
from cases.ocma2_routing.calibrate_w8 import verify_heldout_oracles
from cases.ocma2_routing.sentinels_b1 import HELDOUT_CALIBRATION_TASKS, materialize_task_repo

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_valid_factors(score_override: dict[str, tuple[float | None, str | None, str]] | None = None) -> dict:
    base = {
        k: {"score": 1.0, "locator": "cmd:pytest", "evidence": "verified on repo"}
        for k in w8_canonical.CANONICAL_FACTORS
    }
    if score_override:
        for k, (sc, loc, ev) in score_override.items():
            base[k] = {"score": sc, "locator": loc, "evidence": ev}
    return {"factors": base, "verdict": "ACCEPT", "findings": []}


def test_canonical_w8_scale_null_and_locator_rules(tmp_path: Path):
    f = tmp_path / "src.py"
    f.write_text("x = 1\ny = 2\n", encoding="utf-8")

    # 1. Valid payload with real file:line locator and allowed null factor
    ok_payload = _make_valid_factors(
        {
            "F1_acceptance_met": (1.0, "src.py:1", "accept"),
            "F4_test_red_first": (None, None, "no red-first test log in diff"),
        }
    )
    res_ok = w8_canonical.validate_and_aggregate_w8(ok_payload, repo_dir=tmp_path)
    assert res_ok["status"] == "VALID"
    assert res_ok["null_factors"] == ["F4_test_red_first"]
    assert res_ok["w8_mean"] == 1.0
    assert res_ok["score_100"] == 100

    # 2. Out-of-scale (0-10 or invalid step like 0.8) MUST be rejected strictly
    bad_scale = _make_valid_factors({"F1_acceptance_met": (8.5, "src.py:1", "drift")})
    res_scale = w8_canonical.validate_and_aggregate_w8(bad_scale, repo_dir=tmp_path)
    assert res_scale["status"] == "OUT_OF_SCALE"

    bad_noncanon = _make_valid_factors({"F1_acceptance_met": (0.8, "src.py:1", "non-canonical 0.8")})
    assert w8_canonical.validate_and_aggregate_w8(bad_noncanon, repo_dir=tmp_path)["status"] == "OUT_OF_SCALE"

    # 3. 0.0 (searched and absent) vs null vs disallowed null on mandatory F1
    zero_ok = _make_valid_factors({"F3_evidence_cited": (0.0, None, "searched; no locator cited")})
    res_zero = w8_canonical.validate_and_aggregate_w8(zero_ok, repo_dir=tmp_path)
    assert res_zero["status"] == "VALID"
    assert res_zero["null_factors"] == []
    assert res_zero["w8_mean"] == pytest.approx(7.0 / 8.0, abs=1e-4)

    bad_null = _make_valid_factors({"F1_acceptance_met": (None, None, "cannot waive F1")})
    assert w8_canonical.validate_and_aggregate_w8(bad_null, repo_dir=tmp_path)["status"] == "DISALLOWED_NULL"

    # 4. Non-zero score with unresolvable path fails MISSING_LOCATOR; valid ranges resolve
    bad_loc = _make_valid_factors({"F1_acceptance_met": (1.0, "src.py:999", "line out of range")})
    assert w8_canonical.validate_and_aggregate_w8(bad_loc, repo_dir=tmp_path)["status"] == "MISSING_LOCATOR"
    ok_range = _make_valid_factors({"F1_acceptance_met": (1.0, "src.py:1-2", "valid span")})
    assert w8_canonical.validate_and_aggregate_w8(ok_range, repo_dir=tmp_path)["status"] == "VALID"
    bad_range = _make_valid_factors({"F1_acceptance_met": (1.0, "src.py:1-999", "span exceeds EOF")})
    assert w8_canonical.validate_and_aggregate_w8(bad_range, repo_dir=tmp_path)["status"] == "MISSING_LOCATOR"
    cmd_paren = _make_valid_factors({"F2_scope_kept": (1.0, "cmd:git diff (src.py, missing.py)", "scoped")})
    assert w8_canonical.validate_and_aggregate_w8(cmd_paren, repo_dir=tmp_path)["status"] == "VALID"
    git_diff_loc = _make_valid_factors({"F2_scope_kept": (1.0, "git diff against baseline", "clean")})
    assert w8_canonical.validate_and_aggregate_w8(git_diff_loc, repo_dir=tmp_path)["status"] == "VALID"
    semi_bad = _make_valid_factors({"F2_scope_kept": (1.0, "src.py:1; missing.py:1", "one bad")})
    assert w8_canonical.validate_and_aggregate_w8(semi_bad, repo_dir=tmp_path)["status"] == "MISSING_LOCATOR"


def test_four_repair_triggers_tested_separately():
    # Trigger 1: invalid output alone
    invalid_w8 = {"status": "OUT_OF_SCALE", "w8_mean": 0.9, "veto_factors": []}
    t1 = w8_canonical.evaluate_repair_triggers(invalid_w8, gate_pass=True)
    assert t1["should_repair"] is True
    assert t1["trigger_invalid_output"] is True
    assert t1["trigger_low_aggregate"] is False
    assert t1["trigger_critical_factor_veto"] is False
    assert t1["trigger_mandatory_gate_fail"] is False

    # Trigger 2: low aggregate alone (0.4 < 0.6, valid status, no -1.0 veto)
    low_w8 = {"status": "VALID", "w8_mean": 0.4, "veto_factors": []}
    t2 = w8_canonical.evaluate_repair_triggers(low_w8, gate_pass=True)
    assert t2["should_repair"] is True
    assert t2["trigger_low_aggregate"] is True
    assert t2["trigger_invalid_output"] is False
    assert t2["trigger_critical_factor_veto"] is False

    # Trigger 3: single critical factor at -1.0 EVEN WHEN mean >= 0.6!
    veto_w8 = {"status": "VALID", "w8_mean": 0.75, "veto_factors": ["F1_acceptance_met"]}
    t3 = w8_canonical.evaluate_repair_triggers(veto_w8, gate_pass=True)
    assert t3["should_repair"] is True
    assert t3["trigger_critical_factor_veto"] is True
    assert t3["trigger_low_aggregate"] is False

    # Trigger 4: mandatory gate fail EVEN WHEN W8 = 1.0!
    ok_w8 = {"status": "VALID", "w8_mean": 1.0, "veto_factors": []}
    t4 = w8_canonical.evaluate_repair_triggers(ok_w8, gate_pass=False)
    assert t4["should_repair"] is True
    assert t4["trigger_mandatory_gate_fail"] is True

    # Clean pass when all 4 are clear
    t_ok = w8_canonical.evaluate_repair_triggers(ok_w8, gate_pass=True)
    assert t_ok["should_repair"] is False


def test_b1_heldout_oracles_and_disjoint_from_ocma1():
    ocma1_tasks = json.loads(
        (REPO_ROOT / "cases" / "ocma1_eval" / "tasks_confirmatory.json").read_text(encoding="utf-8")
    )["tasks"]
    ocma1_ids = {t["task_id"] for t in ocma1_tasks}
    held_ids = {t["task_id"] for t in HELDOUT_CALIBRATION_TASKS}
    assert len(held_ids) == 8
    assert not (ocma1_ids & held_ids)
    oracle = verify_heldout_oracles()
    assert oracle["checked"] == 8


def test_b2_prospective_complexity_zero_leakage(tmp_path: Path):
    # Static check: no post-run outcome symbols referenced in complexity.py
    comp_src = (REPO_ROOT / "cases" / "ocma2_routing" / "complexity.py").read_text(encoding="utf-8")
    for banned in ("reference_patch", "stealth_mutant", "l1_l2_pass", "budget_exhausted"):
        assert banned not in comp_src

    # Verify identical prospective classification regardless of reference/mutant patches unapplied
    t_simple = copy.deepcopy(HELDOUT_CALIBRATION_TASKS[0])  # H01_bugfix_divzero
    d1 = tmp_path / "h01"
    materialize_task_repo(t_simple, d1)
    f_simple = complexity.extract_prospective_features(t_simple["prompt"], d1)
    c_simple = complexity.classify_prospective_regime(f_simple)
    assert f_simple["predicted_scope_count"] == 1

    # Coupled multi-file task H02 predicts >= 2 files prospectively via static AST import edges
    t_coupled = HELDOUT_CALIBRATION_TASKS[1]  # H02_bugfix_monotonic_bin
    d2 = tmp_path / "h02"
    materialize_task_repo(t_coupled, d2)
    f_coupled = complexity.extract_prospective_features(t_coupled["prompt"], d2)
    c_coupled = complexity.classify_prospective_regime(f_coupled)
    assert f_coupled["import_edges"] >= 1
    assert f_coupled["predicted_scope_count"] >= 2
    assert c_coupled["predicted_regime"] in ("coupled", "deep")
    assert c_coupled["complexity_score"] > c_simple["complexity_score"]


def test_b3_router_controls_and_bounded_escalation():
    ctrl = router.audit_controls()
    assert all(ctrl["parity_checks"].values()), ctrl
    # Single bounded escalation enforcement
    assert router.should_escalate_simple(True, ["src/a.py"], 0) == (False, "clean_single_pass")
    assert router.should_escalate_simple(False, ["src/a.py"], 0) == (True, "local_pytest_failed")
    assert router.should_escalate_simple(True, ["src/a.py", "src/b.py", "src/c.py"], 0)[0] is True
    assert router.should_escalate_simple(False, ["src/a.py"], 1) == (False, "escalation_cap_reached")


def test_b4_quality_constrained_efficiency_and_permutation_calibration():
    # Cheap arm with higher DER (> +0.03 upper Holm bound) MUST be FALSIFIED_QUALITY even when e_ratio > 2.0
    verdict = stats_audit.evaluate_quality_constrained_verdict(
        e_ci_holm_low=2.5,
        e_ci_holm_high=4.0,
        p_holm_e=0.001,
        der_ci_holm_high=0.045,
        s1_ci_holm_high=0.01,
    )
    assert verdict == "FALSIFIED_QUALITY"

    # Superiority holds only when BOTH efficiency lower bound > 1.10 AND DER bounds within margin
    ok = stats_audit.evaluate_quality_constrained_verdict(
        e_ci_holm_low=1.25,
        e_ci_holm_high=1.80,
        p_holm_e=0.004,
        der_ci_holm_high=0.015,
        s1_ci_holm_high=0.005,
    )
    assert ok == "SUPPORTED"

    # Sharp-null Type-I error and 95% BCa coverage validation
    cal = stats_audit.validate_inference_calibration(n_sim=150, k_clusters=18, seed=0)
    assert 0.0 <= cal["empirical_perm_type1_error"] <= 0.10
    assert cal["empirical_bca_95_coverage"] >= 0.88

    # End-to-end analyze_paired_cluster_contrasts on 12 clusters (exact permutation)
    def _row(p, c, esc=1.0, s1=0.0):
        return {"pass_mean": p, "cost_mean": c, "esc_mean": esc, "def_total": 9.0, "s1_esc_mean": s1, "s1_total": 3.0}

    cmap = {
        "R_adapt": [_row(1.0, 0.008, 0.2, 0.0) for _ in range(12)],
        "A2": [_row(0.85, 0.006, 0.8, 0.2) for _ in range(12)],
        "D0": [_row(0.90, 0.015, 0.6, 0.1) for _ in range(12)],
        "D2*": [_row(1.0, 0.030, 0.2, 0.0) for _ in range(12)],
    }
    res = stats_audit.analyze_paired_cluster_contrasts(cmap, n_boot=400, n_perm=500, seed=0)
    by_pair = {r["pair"]: r for r in res}
    assert by_pair["R_adapt vs D2*"]["verdict"] == "SUPPORTED"
    assert by_pair["R_adapt vs D2*"]["perm_method"] == "exact_sign_flip"

    # Direct one-sided shifted permutation noninferiority test (reject H0 >= 0.03 on known noninferior, fail on inferior)
    ni_good = stats_audit.paired_cluster_noninferiority_test([0.0] * 10, margin=0.03)
    assert ni_good["p_one_sided"] < 0.01
    ni_bad = stats_audit.paired_cluster_noninferiority_test([0.06] * 10, margin=0.03)
    assert ni_bad["p_one_sided"] > 0.5


def test_c2_fresh_oracles_clopper_pearson_and_c6_rho():
    from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci, verify_fresh_c2_oracles
    from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS

    ocma1_ids = {
        t["task_id"]
        for t in json.loads((REPO_ROOT / "cases" / "ocma1_eval" / "tasks_confirmatory.json").read_text(encoding="utf-8"))["tasks"]
    }
    b1_ids = {t["task_id"] for t in HELDOUT_CALIBRATION_TASKS}
    c2_ids = {t["task_id"] for t in FRESH_CALIBRATION_TASKS}
    assert len(c2_ids) == 24
    assert not (c2_ids & ocma1_ids)
    assert not (c2_ids & b1_ids)
    assert verify_fresh_c2_oracles()["checked"] == 24

    ci = clopper_pearson_ci(24, 24)
    assert ci[0] == pytest.approx(0.8575, abs=1e-3) and ci[1] == 1.0

    rho = stats_audit.estimate_empirical_intratask_rho(
        REPO_ROOT / "evidence" / "ocma1_eval" / "confirmatory" / "receipts.jsonl"
    )
    assert 0.10 <= rho["A2"]["rho_hat"] <= 0.25
    assert 0.25 <= rho["D2"]["rho_hat"] <= 0.45


def test_c3_c4_utility_smoke():
    from cases.ocma2_routing.c3_c4_utility import evaluate_c3_baselines
    from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS

    c3, _ = evaluate_c3_baselines({"ocma1_18": FRESH_CALIBRATION_TASKS[:6]})
    assert c3["ocma1_18"]["prospective_complexity"]["n"] == 6


def test_b4_formation_spec_and_ocma1_untouched():
    spec = (REPO_ROOT / "formations" / "ocma-adaptive-routing" / "README.md").read_text(encoding="utf-8")
    for tok in ("G-5", "D2*", "R_adapt", "A2", "D0", "W = mean(non-null)", "B5 Owner Seal"):
        assert tok in spec
    proto = (REPO_ROOT / "formations" / "ocma-adaptive-routing" / "EVAL_PROTOCOL.md").read_text(encoding="utf-8")
    for tok in ("AWAITING_B5_OWNER_SEAL", "trigger_critical_factor_veto", "routing_cost_usd", "Holm-Bonferroni", "SD = 0.224"):
        assert tok in proto
    idx = (REPO_ROOT / "formations" / "README.md").read_text(encoding="utf-8")
    assert "ocma-adaptive-routing/README.md" in idx


def test_c2_locator_parser_multi_and_adversarial(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "README.md").write_text("line1\nline2\n", encoding="utf-8")
    (tmp_path / "src" / "env_cfg.py").write_text("a\nb\nc\n", encoding="utf-8")
    (tmp_path / "tests" / "test_env_cfg.py").write_text("1\n2\n3\n4\n5\n", encoding="utf-8")
    (tmp_path / "src" / "perm.py").write_text("\n".join(f"L{i}" for i in range(1, 16)) + "\n", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text("1\n2\n3\n4\n5\n", encoding="utf-8")
    (tmp_path / "src" / "b.py").write_text("1\n2\n3\n4\n5\n", encoding="utf-8")
    (tmp_path / "src" / "paths.py").write_text("1\n2\n3\n4\n5\n", encoding="utf-8")
    (tmp_path / "src" / "loader.py").write_text("1\n2\n3\n4\n5\n", encoding="utf-8")

    valid_locs = (
        "src/env_cfg.py:2-2, README.md:1-1, tests/test_env_cfg.py:3-4",
        "src/perm.py:5-6,10,13",
        "src/perm.py:1,3-5",
        "src/a.py:1-2; src/b.py:3,5",
        "src/paths.py:3-4,src/loader.py:2,5",
        "cmd:pytest (1 passed, 0 failed)",
        "cmd:git diff; cmd:git status",
        "git status",
    )
    for loc in valid_locs:
        assert w8_canonical._resolve_locator(loc, tmp_path) is True, f"Expected valid locator: {loc!r}"

    invalid_locs = (
        "src/a.py:1, src/missing.py:1",
        "src/a.py:1,999",
        "src/a.py:5-2",
        "src/a.py:0",
        "../escape.py:1",
        "src/a.py:1, ../escape.py:1",
        "cmd:git diff (empty); gitStatus clean",
        "src/a.py:1,",
        "src/a.py:abc",
        "",
    )
    for loc in invalid_locs:
        assert w8_canonical._resolve_locator(loc, tmp_path) is False, f"Expected invalid locator: {loc!r}"


def test_c2_confirm_oracles_disjoint_and_valid():
    from cases.ocma2_routing.calibrate_c2 import verify_confirm_c2_oracles
    from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS, build_confirm_c2_sentinels

    assert len(CONFIRM_CALIBRATION_TASKS) == 24
    assert len(build_confirm_c2_sentinels()) == 48
    assert verify_confirm_c2_oracles()["checked"] == 24


def test_c3_dual_routing_policies_and_parity(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / "src" / "b.py").write_text("from src.a import f\ndef g():\n    return f()\n", encoding="utf-8")
    r_comp = router.select_initial_branch("Fix `src/a.py`", tmp_path, policy="prospective_complexity")
    r_ast = router.select_initial_branch("Fix `src/a.py`", tmp_path, policy="heuristic_ast_edges")
    assert r_comp["routing_policy"] == "prospective_complexity"
    assert r_ast["routing_policy"] == "heuristic_ast_edges"
    assert r_ast["predicted_regime"] == "coupled"  # 1 AST edge
    ctrl = router.audit_controls()
    assert set(ctrl["comparators"].keys()) == {"A2", "D0", "D2*", "R_comp", "R_ast"}
    assert all(ctrl["parity_checks"].values())


def test_c6_option1_verdict_calibration_and_joint_power():
    # Quality or S1 violation must fail strictly even when efficiency > 2.0
    assert (
        stats_audit.evaluate_option1_verdict(
            e_ci_holm_low=2.2,
            e_ci_holm_high=3.5,
            p_holm_e=0.001,
            pass_ci_holm_low=-0.12,
            p_ni_pass=0.20,
            s1_ci_holm_high=0.02,
            pass_noninf_margin=0.08,
            s1_safety_margin=0.05,
        )
        == "FALSIFIED_QUALITY"
    )
    assert (
        stats_audit.evaluate_option1_verdict(
            e_ci_holm_low=2.2,
            e_ci_holm_high=3.5,
            p_holm_e=0.001,
            pass_ci_holm_low=-0.03,
            p_ni_pass=0.01,
            s1_ci_holm_high=0.07,
            pass_noninf_margin=0.08,
            s1_safety_margin=0.05,
        )
        == "FALSIFIED_QUALITY"
    )
    assert (
        stats_audit.evaluate_option1_verdict(
            e_ci_holm_low=1.4,
            e_ci_holm_high=2.5,
            p_holm_e=0.004,
            pass_ci_holm_low=-0.04,
            p_ni_pass=0.008,
            s1_ci_holm_high=0.02,
            p_ni_s1=0.004,
            p_holm_iut=0.012,
            pass_noninf_margin=0.08,
            s1_safety_margin=0.03,
        )
        == "SUPPORTED"
    )
    cal = stats_audit.validate_option1_calibration(n_sim=150, k_clusters=36, pass_noninf_margin=0.08, seed=0)
    assert 0.0 <= cal["empirical_ni_boundary_type1_error"] <= 0.10
    assert cal["empirical_one_sided_bca_95_coverage"] >= 0.88

    # End-to-end analyze_option1_cluster_contrasts with IUT + assay-sensitivity warning
    def _row(p, c, esc=0.2, s1=0.0):
        return {"pass_mean": p, "cost_mean": c, "esc_mean": esc, "def_total": 9.0, "s1_esc_mean": s1, "s1_total": 3.0}

    cmap = {
        "R_comp": [_row(0.85, 0.010, 0.2, 0.0) for _ in range(64)],
        "R_ast": [_row(0.80, 0.008, 0.2, 0.0) for _ in range(64)],
        "D2*": [_row(0.85, 0.030, 0.2, 0.0) for _ in range(64)],
        "A2": [_row(0.90, 0.005, 0.2, 0.0) for _ in range(64)],  # A2 beats D2* -> triggers assay_sensitivity_warning
    }
    o1_res = stats_audit.analyze_option1_cluster_contrasts(cmap, n_boot=300, n_perm=400, seed=0)
    assert len(o1_res) == 2
    assert all("p_holm_iut" in r and r["assay_sensitivity_warning"] is True for r in o1_res)
    assert o1_res[0]["verdict"] == "SUPPORTED"

    opt1 = stats_audit.simulate_option1_joint_power(
        REPO_ROOT / "evidence" / "ocma1_eval" / "confirmatory" / "receipts.jsonl",
        n_sim=60,
        seed=0,
    )
    rc = opt1["paired_pilot_ocma1"]["R_comp_vs_D2"]
    assert "decopied_independent_sds" in rc and "paired_diff_icc_logE_pass_s1" in rc
    assert "feasibility_summary" in opt1
    assert "assurance_equal_quality" in opt1["grid"][0]


def test_w8_trigger_negative_acceptance():
    w8_u01 = {
        "status": "VALID",
        "w8_mean": 0.6,
        "veto_factors": [],
        "factors": {"F1_acceptance_met": {"score": -0.6, "locator": "src/a.py:1", "evidence": "missing nan"}},
    }
    trig = w8_canonical.evaluate_repair_triggers(w8_u01, gate_pass=True)
    assert trig["should_repair"] is True
    assert trig["trigger_negative_acceptance"] is True


def test_router_propagates_budget_exhausted_across_steps(tmp_path, monkeypatch):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    task = {"prompt": "Fix `src/a.py`", "files": {"src/a.py": "x = 1\n"}}

    monkeypatch.setattr(router, "_local_pytest", lambda _r: (True, "1 passed", 0.01))
    monkeypatch.setattr(router, "_git_diff", lambda _r: "")

    call_idx = {"n": 0}

    def _fake_step_d0(*_args, **_kwargs):
        call_idx["n"] += 1
        return {
            "ok": call_idx["n"] != 2,
            "timed_out": False,
            "budget_exhausted": call_idx["n"] == 2,
            "cost_usd": 0.01,
            "tokens_total": 10,
            "wall_s": 0.1,
            "result": "step",
        }

    monkeypatch.setattr(router, "_run_step", _fake_step_d0)
    res_d0 = router.execute_comparator("D0", task, tmp_path, max_budget_usd=1.0)
    assert res_d0["budget_exhausted"] is True

    call_idx["n"] = 0
    monkeypatch.setattr(
        router,
        "run_canonical_w8_audit",
        lambda **_kw: {
            "ok": True,
            "timed_out": False,
            "cost_usd": 0.01,
            "tokens_total": 10,
            "wall_s": 0.1,
            "w8": {"status": "VALID", "w8_mean": 0.9, "veto_factors": [], "factors": {"F1_acceptance_met": {"score": 1.0}}},
        },
    )
    res_d2s = router.execute_comparator("D2*", task, tmp_path, max_budget_usd=1.0)
    assert res_d2s["budget_exhausted"] is True

    # Audit step budget exhaustion must also propagate even when worker steps succeeded
    monkeypatch.setattr(
        router,
        "_run_step",
        lambda *_a, **_kw: {
            "ok": True,
            "timed_out": False,
            "budget_exhausted": False,
            "cost_usd": 0.01,
            "tokens_total": 10,
            "wall_s": 0.1,
            "result": "ok",
        },
    )
    monkeypatch.setattr(
        router,
        "run_canonical_w8_audit",
        lambda **_kw: {
            "ok": False,
            "timed_out": False,
            "budget_exhausted": True,
            "cost_usd": 0.01,
            "tokens_total": 10,
            "wall_s": 0.1,
            "w8": {"status": "INVALID_SCHEMA", "w8_mean": None, "veto_factors": [], "factors": {}},
        },
    )
    res_aud_ex = router.execute_comparator("D2*", task, tmp_path, max_budget_usd=1.0)
    assert res_aud_ex["budget_exhausted"] is True

    # Reserve-skipped repair (triggers['should_repair'] with _rem() < 0.05) must mark budget_exhausted
    monkeypatch.setattr(
        router,
        "run_canonical_w8_audit",
        lambda **_kw: {
            "ok": True,
            "timed_out": False,
            "budget_exhausted": False,
            "cost_usd": 0.01,
            "tokens_total": 10,
            "wall_s": 0.1,
            "w8": {"status": "VALID", "w8_mean": 0.4, "veto_factors": [], "factors": {"F1_acceptance_met": {"score": -0.6}}},
        },
    )
    res_rep_skip = router.execute_comparator("D2*", task, tmp_path, max_budget_usd=0.07)
    assert res_rep_skip["budget_exhausted"] is True


def test_c5_bank_balance_disjoint_and_seal_hashes():
    import hashlib
    from collections import Counter
    from cases.ocma2_routing.build_b5_seal import verify_manifest
    from cases.ocma2_routing.sentinels_b1 import HELDOUT_CALIBRATION_TASKS, OCMA1_CONFIRMATORY_PATH
    from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
    from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS

    bank_path = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    tasks = bank["tasks"]
    assert len(tasks) == 108
    ids = [t["task_id"] for t in tasks]
    assert len(set(ids)) == 108

    ocma1_tasks = json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]
    prior_ids = {
        t["task_id"]
        for t in (*ocma1_tasks, *HELDOUT_CALIBRATION_TASKS, *FRESH_CALIBRATION_TASKS, *CONFIRM_CALIBRATION_TASKS)
    }
    assert not (set(ids) & prior_ids)

    cells = Counter((t["stratum"], t["regime"]) for t in tasks)
    assert len(cells) == 9 and all(v == 12 for v in cells.values())
    sevs = Counter(d["severity"] for t in tasks for d in t["planted_defects"])
    assert sevs == {"S1_critical": 108, "S2_major": 108, "S3_minor": 108}

    recomputed = hashlib.sha256(json.dumps(tasks, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    assert bank["tasks_sha256"] == recomputed

    seal = verify_manifest()
    assert seal["verified"] is True and seal["checked_count"] == 7 and seal["mismatches"] == []

    pa = json.loads((REPO_ROOT / "evidence" / "ocma2_routing" / "c6_option1_joint_power_audit.json").read_text(encoding="utf-8"))
    sg = pa["option_b_safeguards"]
    assert len(sg["mc_uncertainty"]) == 5
    assert len(sg["pilot_sensitivity_n1500"]) == 36
    assert len(sg["audit_expansion_contingency"]) == 6
    assert "relative" in sg["safety_scope_note"].lower()
    assert sg["skewed_s1_boundary_calibration"]["guarded_conjunction_type1_error"] <= 0.055

    # Verify Option B m=1 confirmatory entrypoint, absolute S1 CIs, and skewed S1 guard
    def _row(p, c, s1=0.0):
        return {"pass_mean": p, "cost_mean": c, "esc_mean": s1, "def_total": 9.0, "s1_esc_mean": s1, "s1_total": 3.0}

    cmap_b = {
        "R_comp": [_row(0.85, 0.010, 0.0) for _ in range(64)],
        "D2*": [_row(0.85, 0.030, 0.0) for _ in range(64)],
        "R_ast": [_row(0.80, 0.008, 0.0) for _ in range(64)],
        "D0": [_row(0.75, 0.015, 0.0) for _ in range(64)],
        "A2": [_row(0.70, 0.005, 0.5) for _ in range(64)],
    }
    ob = stats_audit.analyze_option_b_confirmatory(cmap_b, n_boot=200, n_perm=300, seed=0)
    assert ob["design"]["m_family"] == 1 and ob["design"]["alpha_ci"] == 0.05
    assert len(ob["primary"]) == 1 and ob["primary"][0]["verdict"] == "SUPPORTED"
    assert "s1_abs_arm_a" in ob["primary"][0] and len(ob["primary"][0]["ci95_s1_abs_arm_a"]) == 2
    assert "s1_abs_arm_b" in ob["primary"][0] and len(ob["primary"][0]["ci95_s1_abs_arm_b"]) == 2
    assert len(ob["secondary_non_confirmatory"]) == 3

    sk = stats_audit.validate_option_b_skewed_s1_calibration(n_sim=120, k_clusters=108, seed=0)
    assert sk["guarded_conjunction_type1_error"] <= 0.08


def test_b6_helpers_leak_stripping_and_analysis_outputs():
    from cases.ocma2_routing.b6_blinded_audit import _make_bundle
    from cases.ocma1_eval.runner import ARM_LEAK_RE

    b = _make_bundle(
        "b6_test1",
        "Fix src/x.py for R_comp and D2* with ocma-xpree-xgdss",
        "+def f():\n+    return 1\n",
        True,
    )
    assert not ARM_LEAK_RE.search(b["task_prompt"])
    assert not ARM_LEAK_RE.search(b["git_diff"])

    an_path = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_confirmatory" / "analysis_option_b.json"
    if an_path.is_file():
        an = json.loads(an_path.read_text(encoding="utf-8"))
        assert an["total_receipts"] == 1080
        assert len(an["arm_summary"]) == 5
        assert an["option_b_confirmatory"]["design"]["m_family"] == 1
        assert an["blinded_audit"]["total_b6_spent_usd"] <= 50.0


def test_gdss_b6_diagnostics_receipts_and_invariants():
    diag_path = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_gdss_diagnostics" / "diagnostics.json"
    assert diag_path.is_file()
    diag = json.loads(diag_path.read_text(encoding="utf-8"))
    assert diag["total_receipts"] == 1080
    for arm, m in diag["marginal_overall"].items():
        assert m["n"] == 216, arm
    for arm, p in diag["paired_vs_A2"].items():
        assert p["both_pass"] + p["arm_only_rescue"] + p["a2_only_defect_intro"] + p["both_fail"] == 216, arm
    rs = diag["repair_stratification"]
    assert sum(rs[a]["repair_cost_gt0_count"] for a in ("D2*", "R_comp", "R_ast")) == 82
    assert sum(rs[a]["should_repair_count"] for a in ("D2*", "R_comp", "R_ast")) == 21
    auc = diag["w8_predictive_validity"]["overall"]["roc_auc_w8_predicts_pass"]
    assert 0.0 <= auc <= 1.0
    zr = diag["zero_rcomp_escalation_diagnosis"]
    assert zr["R_comp"]["escalations_used_total"] == 0
    assert len(zr["R_comp"]["escalated_failures"]) == 0
    assert len(zr["R_comp"]["bypassed_failures"]) == 3
    assert len(zr["R_ast"]["escalated_failures"]) == 4
    assert len(zr["R_ast"]["bypassed_failures"]) == 4
    ac = diag["audit_context_failure_breakdown"]
    assert sum(ac["valid_sentinel_rejection_counts"].values()) == 29
    assert sum(ac["initial_discrepancy_counts"].values()) == 8


def test_b6_blinded_audit_v2_bundle_and_u24_receipt():
    from cases.ocma2_routing.b6_blinded_audit_v2 import (
        V2_ARM_LEAK_RE,
        count_v2_arm_leak_hits,
        make_bundle_v2,
        patch_to_diff,
    )
    from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS

    raw_prompt = "Fix src/x.py for R_comp, D2*, A2_retry_k, and E_cond"
    raw_helper = "# R_ast helper\ndef h():\n    return 2\n"
    assert V2_ARM_LEAK_RE.search(raw_prompt)
    assert V2_ARM_LEAK_RE.search(raw_helper)

    b = make_bundle_v2(
        "b6v2_test1",
        raw_prompt,
        {"src/x.py": "def f():\n    return 1\n", "src/helper.py": raw_helper},
        "+def f():\n+    return 2\n",
        True,
    )
    assert "baseline_files" in b and "src/helper.py" in b["baseline_files"]
    assert b["diff_truncated"] is False
    assert "R_comp" not in b["task_prompt"]
    assert "D2*" not in b["task_prompt"]
    assert "A2_retry_k" not in b["task_prompt"]
    assert "E_cond" not in b["task_prompt"]
    assert "R_ast" not in b["baseline_files"]["src/helper.py"]
    assert count_v2_arm_leak_hits(b) == 0

    # Verify make_bundle_v2 strips V2_ARM_LEAK_RE across all 48 U01-U24 sentinels
    for t in CONFIRM_CALIBRATION_TASKS:
        for key in ("reference_patch", "stealth_mutant"):
            stripped_b = make_bundle_v2(
                f"chk_{t['task_id']}_{key}",
                t["prompt"],
                t["files"],
                patch_to_diff(t["files"], t[key]),
                True,
            )
            assert count_v2_arm_leak_hits(stripped_b) == 0, f"Post-strip leak in {t['task_id']}:{key}"

    u24_path = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_gdss_diagnostics" / "repaired_auditor_u24_qualification.json"
    if u24_path.is_file():
        u24 = json.loads(u24_path.read_text(encoding="utf-8"))
        assert u24["n_valid"] == 24
        assert u24["n_invalid"] == 24
        assert u24["arm_leak_hits"] == 0
        assert isinstance(u24["meets_v2_gate"], bool)


def test_ocma3_proposal_docs_and_index():
    readme = (REPO_ROOT / "formations" / "ocma-evidence-escalation" / "README.md").read_text(encoding="utf-8")
    proto = (REPO_ROOT / "formations" / "ocma-evidence-escalation" / "EVAL_PROTOCOL.md").read_text(encoding="utf-8")
    idx = (REPO_ROOT / "formations" / "README.md").read_text(encoding="utf-8")
    assert "PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE" in readme
    assert "evidence-conditioned escalation" in readme.lower()
    assert "A2_retry_k" in readme
    assert "PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE" in proto
    assert "A2_retry_k" in proto
    assert "assay-sensitivity" in proto.lower()
    assert "ocma-evidence-escalation/README.md" in idx
