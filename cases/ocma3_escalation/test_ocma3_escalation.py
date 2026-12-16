"""Unit tests for OCMA-3 Block P1 protocol, frozen Q24 task grammar, oracles, and auditor v2."""
from __future__ import annotations

from pathlib import Path

import pytest

from cases.ocma2_routing.b6_blinded_audit_v2 import patch_to_diff
from cases.ocma3_escalation.auditor_v2 import (
    count_v3_arm_leak_hits,
    make_bundle_v3,
    strip_v3_arm_identifiers,
)
from cases.ocma3_escalation.bank_q24 import Q24_TASKS
from cases.ocma3_escalation.harness import (
    evaluate_hidden_acceptance,
    evaluate_pre_repair_triggers,
    execute_ocma3_trial,
)
from cases.ocma3_escalation.task_grammar import validate_task_grammar, verify_q24_oracles

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_p1_protocol_docs_and_anti_selection_bias():
    readme = (REPO_ROOT / "formations" / "ocma-evidence-escalation" / "README.md").read_text(encoding="utf-8")
    proto = (REPO_ROOT / "formations" / "ocma-evidence-escalation" / "EVAL_PROTOCOL.md").read_text(encoding="utf-8")
    for tok in (
        "PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE",
        "evidence-conditioned escalation",
        "A2_retry_k",
        "A2_verify",
        "E_cond",
        "pre_repair_w8",
        "post_repair_w8",
        "intermediate_patch_diff",
        "F1..F8",
        "strictly disjoint",
        "claude-haiku-5-5",
    ):
        assert tok in readme, f"Missing {tok} in README.md"
    for tok in (
        "PROPOSED_PRE_QUALIFICATION / DO_NOT_EXECUTE",
        "A2_verify",
        "A2_retry_k",
        "assay-sensitivity",
        "selectively remove tasks",
        "pre_repair_w8",
        "V3_ARM_LEAK_RE",
        "0.70",
        "0.80",
        "0.20",
        "0.03",
        "strictly disjoint",
    ):
        assert tok in proto, f"Missing {tok} in EVAL_PROTOCOL.md"


def test_p2_q24_task_grammar_and_oracles():
    summary = validate_task_grammar(Q24_TASKS)
    assert summary["n_tasks"] == 24
    assert summary["untouched_helper_count"] >= 8
    assert summary["sev_counts"] == {"S1_critical": 24, "S2_major": 24, "S3_minor": 24}

    res = verify_q24_oracles(Q24_TASKS)
    assert res["checked"] == 24
    assert len(res["stealth_caught_by_visible"]) >= 6, res["stealth_caught_by_visible"]
    assert len(res["stealth_escaped_visible"]) >= 6, res["stealth_escaped_visible"]


def test_p2_auditor_v2_v3_leak_stripping_and_q24_bundles():
    raw_prompt = "Fix src/x.py for A2_verify, A2_retry_2, A2_retry_k, E_cond, R_comp, D2*, and ocma-3"
    raw_helper = "# R_ast helper in ocma3_escalation\ndef h():\n    a2 = 1\n    d0 = a2 + 1\n    return d0\n"

    b, pre_hits = make_bundle_v3(
        "q24_chk",
        raw_prompt,
        {"src/x.py": "def f():\n    return 1\n", "src/helper.py": raw_helper},
        "+def f():\n+    return 2\n",
        True,
    )
    assert pre_hits >= 9
    assert b["diff_truncated"] is False
    for tok in ("A2_verify", "A2_retry_2", "A2_retry_k", "E_cond", "R_comp", "D2*", "ocma-3"):
        assert tok not in b["task_prompt"]
    assert "R_ast" not in b["baseline_files"]["src/helper.py"]
    assert "ocma3_escalation" not in b["baseline_files"]["src/helper.py"]
    # Lowercase variables a2/d0 must NOT be corrupted
    assert "a2 = 1" in b["baseline_files"]["src/helper.py"]
    assert "d0 = a2 + 1" in b["baseline_files"]["src/helper.py"]
    assert strip_v3_arm_identifiers("a2 + d0") == "a2 + d0"
    assert count_v3_arm_leak_hits(b) == 0

    # Forbidden verify/ and tests/_frozen_ paths must be rejected
    with pytest.raises(ValueError):
        make_bundle_v3("q24_bad1", "p", {"verify/visible_checks.py": "x"}, "", True)
    with pytest.raises(ValueError):
        make_bundle_v3("q24_bad2", "p", {"src/a.py": "x"}, "--- a/tests/_frozen_q01.py\n+++ b/tests/_frozen_q01.py\n", True)

    for t in Q24_TASKS:
        for key in ("reference_patch", "stealth_mutant"):
            sb, _ = make_bundle_v3(
                f"q24_{t['task_id']}_{key}",
                t["prompt"],
                t["files"],
                patch_to_diff(t["files"], t[key]),
                True,
            )
            assert count_v3_arm_leak_hits(sb) == 0, f"Leak in {t['task_id']}:{key}"


def test_p3_harness_smoke_and_separate_pre_post_telemetry(monkeypatch):
    from cases.ocma3_escalation import harness

    task = Q24_TASKS[0]
    ok_base, _, _ = evaluate_hidden_acceptance(task, "")
    assert ok_base is False
    ok_ref, _, _ = evaluate_hidden_acceptance(task, patch_to_diff(task["files"], task["reference_patch"]))
    assert ok_ref is True

    fake_step = {"ok": True, "cost_usd": 0.002, "tokens_total": 100, "wall_s": 0.1, "result": "ok", "budget_exhausted": False}
    monkeypatch.setattr(harness, "_run_step", lambda *a, **kw: dict(fake_step))
    def _fake_w8(
        repo_dir,
        task_prompt,
        allowed_paths,
        diff_text,
        test_summary,
        model="claude-haiku-5-5",
        budget_usd=0.25,
        timeout_s=120,
        is_post_patch_review=True,
        worker_report="",
    ):
        return {
            "cost_usd": 0.003,
            "tokens_total": 50,
            "wall_s": 0.1,
            "w8": {
                "status": "VALID",
                "w8_mean": 0.4,
                "w8_min": -0.6,
                "factors": {"F1_acceptance_met": {"score": 0.2}},
                "findings": ["gap"],
            },
        }

    monkeypatch.setattr(harness, "run_canonical_w8_audit", _fake_w8)

    rec = execute_ocma3_trial("E_cond", task, seed=0)
    assert rec["escalated"] is True
    assert rec["repair_rounds"] == 1
    assert rec["pre_repair_w8"] is not None
    assert rec["post_repair_w8"] is not None
    assert rec["pre_repair_triggers"]["should_escalate"] is True
    assert abs(rec["cost_usd"] - 0.012) < 1e-9
    trig = evaluate_pre_repair_triggers(True, True, {"status": "VALID", "w8_min": 1.0, "factors": {"F1_acceptance_met": {"score": 1.0}}})
    assert trig["should_escalate"] is False


def test_p3_p4_receipts_and_analysis_outputs():
    import json
    from cases.ocma2_routing.w8_canonical import CANONICAL_FACTORS

    rec_path = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_receipts.jsonl"
    an_path = REPO_ROOT / "evidence" / "ocma3_escalation" / "p4_prequalification_analysis.json"
    aud_path = REPO_ROOT / "evidence" / "ocma3_escalation" / "p2_auditor_q24_qualification.json"
    assert rec_path.is_file() and an_path.is_file() and aud_path.is_file()

    rows = [json.loads(ln) for ln in rec_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) == 192
    an = json.loads(an_path.read_text(encoding="utf-8"))
    assert an["total_receipts"] == 192
    for arm in ("A2", "A2_retry", "A2_verify", "E_cond"):
        assert an["arm_summary"][arm]["n"] == 48
    for fn in CANONICAL_FACTORS:
        assert fn in an["w8_per_factor"]["pre_repair_w8"]
        assert fn in an["w8_per_factor"]["post_repair_w8"]
    assert set(an["escalation_trigger_gates"]["gates_passed"].keys()) == {
        "sensitivity_ge_0_70",
        "specificity_ge_0_80",
        "false_esc_cost_le_0_20",
        "defect_intro_le_0_03",
    }
    aud = json.loads(aud_path.read_text(encoding="utf-8"))
    assert aud["meets_v2_gate"] is True and aud["arm_leak_hits"] == 0


def test_p3_audits_clean_of_verify_and_include_local_out(monkeypatch):
    from cases.ocma3_escalation import harness

    task = Q24_TASKS[0]
    fake_step = {"ok": True, "cost_usd": 0.002, "tokens_total": 100, "wall_s": 0.1, "result": "ok", "budget_exhausted": False, "timed_out": False}
    monkeypatch.setattr(harness, "_run_step", lambda *a, **kw: dict(fake_step))
    audit_obs: list[tuple[bool, str]] = []

    def _obs_w8(
        repo_dir,
        task_prompt,
        allowed_paths,
        diff_text,
        test_summary,
        model="claude-haiku-5-5",
        budget_usd=0.25,
        timeout_s=120,
        is_post_patch_review=True,
        worker_report="",
    ):
        audit_obs.append(((Path(repo_dir) / "verify").exists(), test_summary))
        return {
            "ok": True,
            "timed_out": False,
            "budget_exhausted": False,
            "cost_usd": 0.003,
            "tokens_total": 50,
            "wall_s": 0.1,
            "w8": {
                "status": "VALID",
                "w8_mean": 0.4,
                "w8_min": -0.6,
                "factors": {"F1_acceptance_met": {"score": 0.2}},
                "findings": ["gap"],
            },
        }

    monkeypatch.setattr(harness, "run_canonical_w8_audit", _obs_w8)
    execute_ocma3_trial("E_cond", task, seed=0)
    assert len(audit_obs) == 2
    for verify_exists, summary in audit_obs:
        assert verify_exists is False
        assert "local_pytest_output:" in summary
        assert "visible_checks_output:" in summary


def test_p3_w8_invalid_triggers_escalation():
    for bad_status in ("MISSING_LOCATOR", "INVALID_SCHEMA"):
        trig = evaluate_pre_repair_triggers(True, True, {"status": bad_status, "w8_min": None, "factors": {}})
        assert trig["trigger_w8_invalid"] is True
        assert trig["should_escalate"] is True


def test_p3_visible_checks_reinjected_after_repair(monkeypatch):
    from cases.ocma3_escalation import harness

    task = Q24_TASKS[0]

    def _tamper_step(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        if "Role: Builder." in system_prompt and ("Verification failed:" in prompt or "Critic diagnosis:" in prompt):
            vc = Path(workdir) / "verify" / "visible_checks.py"
            vc.parent.mkdir(parents=True, exist_ok=True)
            vc.write_text("def test_fake():\n    assert True\n", encoding="utf-8")
        return {"ok": True, "cost_usd": 0.002, "tokens_total": 50, "wall_s": 0.1, "result": "ok", "budget_exhausted": False, "timed_out": False}

    monkeypatch.setattr(harness, "_run_step", _tamper_step)
    monkeypatch.setattr(
        harness,
        "run_canonical_w8_audit",
        lambda *a, **kw: {
            "ok": True,
            "timed_out": False,
            "budget_exhausted": False,
            "cost_usd": 0.002,
            "tokens_total": 20,
            "wall_s": 0.1,
            "w8": {"status": "VALID", "w8_mean": 0.2, "w8_min": -0.6, "factors": {"F1_acceptance_met": {"score": 0.2}}, "findings": []},
        },
    )

    rec_a2v = execute_ocma3_trial("A2_verify", task, seed=0)
    rec_ec = execute_ocma3_trial("E_cond", task, seed=0)
    assert rec_a2v["post_repair_visible_verify_ok"] is False
    assert rec_ec["post_repair_visible_verify_ok"] is False


def test_p3_budget_and_timeout_propagated_from_audit_and_critic(monkeypatch):
    from cases.ocma3_escalation import harness

    task = Q24_TASKS[0]

    def _step(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        is_critic = "Role: Critic." in system_prompt
        return {"ok": True, "cost_usd": 0.002, "tokens_total": 50, "wall_s": 0.1, "result": "ok", "budget_exhausted": is_critic, "timed_out": False}

    monkeypatch.setattr(harness, "_run_step", _step)
    calls = {"n": 0}

    def _w8(*a, **kw):
        calls["n"] += 1
        return {
            "ok": False if calls["n"] == 1 else True,
            "timed_out": calls["n"] == 1,
            "budget_exhausted": False,
            "cost_usd": 0.002,
            "tokens_total": 20,
            "wall_s": 0.1,
            "w8": {"status": "MISSING_LOCATOR", "w8_mean": None, "w8_min": None, "factors": {}, "findings": []},
        }

    monkeypatch.setattr(harness, "run_canonical_w8_audit", _w8)
    rec = execute_ocma3_trial("E_cond", task, seed=0)
    assert rec["timed_out"] is True
    assert rec["budget_exhausted"] is True


def test_p4_m2_iut_sizing_f1_zero_and_deterministic_ci(tmp_path):
    import json
    from cases.ocma3_escalation.analyze_p4 import _prospective_power_sim_m2, _summarize_arm, run_p4_analysis

    rows = [
        {"task_id": f"T{i:02d}", "final_hidden_pass": (i % 3 != 0), "final_escaped_by_sev": {}, "total_by_sev": {"S1_critical": 1}, "cost_usd": 0.004 + 0.001 * (i % 2), "seed": 0, "final_escaped_ids": []}
        for i in range(12)
    ]
    assert _summarize_arm(rows)["pass_rate_ci95_cluster"] == _summarize_arm(list(reversed(rows)))["pass_rate_ci95_cluster"]

    sim = _prospective_power_sim_m2(
        k_tasks=96,
        s_seeds=2,
        p_base=0.65,
        c_a2v=0.004,
        c_a2r=0.007,
        c_cond=0.009,
        cv_a2v=0.25,
        cv_a2r=0.25,
        cv_cond=0.25,
        lam0=10.0,
        n_sim=3000,
    )
    assert 0.01 <= sim["boundary_null_fwer_alpha05"] <= 0.065
    assert sim["joint_power_delta_p_plus_0_15"] > 0.50

    rec_path = tmp_path / "r.jsonl"
    aud_path = tmp_path / "a.json"
    json_out = tmp_path / "out.json"
    md_out = tmp_path / "out.md"
    aud_path.write_text(json.dumps({"specificity": 0.9, "specificity_ci95": [0.7, 1.0], "sensitivity": 0.95, "sensitivity_ci95": [0.8, 1.0], "untouched_helper_subset": {"specificity": 0.9}, "meets_v2_gate": True, "arm_leak_hits": 0}), encoding="utf-8")

    synth = []
    for arm in ("A2", "A2_retry", "A2_verify", "E_cond"):
        for i in range(4):
            f1 = 0.0 if (arm == "E_cond" and i == 0) else 1.0
            synth.append({
                "task_id": f"Q{i+1:02d}",
                "stratum": "stateful",
                "tier": "S1",
                "arm": arm,
                "seed": 0,
                "escalated": (arm == "E_cond" and i == 0),
                "pre_repair_local_ok": True,
                "pre_repair_visible_verify_ok": True,
                "pre_repair_hidden_pass": True,
                "final_hidden_pass": True,
                "pre_repair_escaped_by_sev": {"S1_critical": 0, "S2_major": 0, "S3_minor": 0},
                "final_escaped_by_sev": {"S1_critical": 0, "S2_major": 0, "S3_minor": 0},
                "final_escaped_ids": [],
                "total_by_sev": {"S1_critical": 1, "S2_major": 1, "S3_minor": 1},
                "pre_repair_w8": {"status": "VALID", "w8_mean": 0.5, "w8_min": f1, "factors": {"F1_acceptance_met": {"score": f1}}},
                "post_repair_w8": None,
                "cost_ledger": {"exec_cost_usd": 0.003, "pre_audit_cost_usd": 0.002, "critique_cost_usd": 0.0, "repair_cost_usd": 0.0, "post_audit_cost_usd": 0.0},
                "cost_usd": 0.005,
            })
    rec_path.write_text("\n".join(json.dumps(r) for r in synth) + "\n", encoding="utf-8")
    res = run_p4_analysis(rec_path, aud_path, json_out, md_out)
    tg = res["escalation_trigger_gates"]
    assert tg["trigger_sensitivity"] is None
    assert tg["trigger_sensitivity_unestimable"] is True
    assert tg["gates_passed"]["sensitivity_ge_0_70"] is False
    assert res["exploratory_calibration_counterfactuals"]["visible_verify_plus_f1_lt_0_6"]["specificity"] == 0.75


def test_p3_pilot_runner_aborts_on_zero_token_api_error(monkeypatch, tmp_path):
    from cases.ocma3_escalation import run_p3_pilot as runner

    def _zero_trial(arm, task, seed):
        return {
            "task_id": task["task_id"],
            "arm": arm,
            "seed": seed,
            "cost_ledger": {"tokens_total": 0},
            "cost_usd": 0.0,
        }

    monkeypatch.setattr(runner, "execute_ocma3_trial", _zero_trial)
    out = tmp_path / "receipts.jsonl"
    res = runner.run_p3_pilot(out_path=out, workers=2, seeds=(0,))
    assert res["api_error_stopped"] is True
    assert res["total_receipts"] == 0
    assert not out.exists() or out.read_text(encoding="utf-8") == ""


def test_h1_api_error_vs_timeout_and_mid_trial_429(monkeypatch, tmp_path):
    from cases.ocma3_escalation import harness, run_p3_pilot as runner

    task = Q24_TASKS[0]
    monkeypatch.setattr(
        harness,
        "_run_step",
        lambda *a, **kw: {"ok": False, "timed_out": True, "budget_exhausted": False, "cost_usd": 0.0, "tokens_total": 0, "wall_s": 0.1, "result": "TIMEOUT"},
    )
    rec_to = execute_ocma3_trial("A2", task, seed=0)
    assert rec_to["timed_out"] is True
    assert rec_to["api_error"] is False

    monkeypatch.setattr(runner, "execute_ocma3_trial", lambda arm, t, s: {**rec_to, "task_id": t["task_id"], "arm": arm, "seed": s})
    out_to = tmp_path / "to.jsonl"
    res_to = runner.run_p3_pilot(out_path=out_to, workers=1, seeds=(0,))
    assert res_to["api_error_stopped"] is False
    assert res_to["total_receipts"] == 96

    # Mid-trial 429 on aud1 after Pass-1 succeeds
    monkeypatch.setattr(
        harness,
        "_run_step",
        lambda *a, **kw: {"ok": True, "timed_out": False, "budget_exhausted": False, "cost_usd": 0.002, "tokens_total": 500, "wall_s": 0.1, "result": "ok"},
    )
    monkeypatch.setattr(
        harness,
        "run_canonical_w8_audit",
        lambda *a, **kw: {
            "ok": False,
            "timed_out": False,
            "budget_exhausted": False,
            "cost_usd": 0.0,
            "tokens_total": 0,
            "wall_s": 0.1,
            "w8": {"status": "INVALID_SCHEMA", "w8_mean": None, "w8_min": None, "factors": {}, "findings": []},
        },
    )
    rec_429 = execute_ocma3_trial("E_cond", task, seed=0)
    assert rec_429["api_error"] is True

    monkeypatch.setattr(runner, "execute_ocma3_trial", lambda arm, t, s: dict(rec_429))
    out_429 = tmp_path / "err429.jsonl"
    res_429 = runner.run_p3_pilot(out_path=out_429, workers=1, seeds=(0,))
    assert res_429["api_error_stopped"] is True
    assert res_429["total_receipts"] == 0


def test_h2_f1_score_none_factor_and_empirical_md_table():
    from cases.ocma3_escalation.analyze_p4 import _f1_score, _render_md

    assert _f1_score({"pre_repair_w8": {"factors": {"F1_acceptance_met": None}}}) is None
    dummy_arm = {
        "n": 48,
        "passes": 30,
        "pass_rate": 0.625,
        "pass_rate_ci95_cluster": [0.5, 0.75],
        "der_s1": 0.05,
        "total_cost_usd": 0.2,
        "mean_cost_usd": 0.004,
        "passes_per_usd": 150.0,
        "net_utility_by_lambda": {"10": 0.585},
        "failing_trials": [],
    }
    dummy_a = {
        "seal_readiness_verdict": "READY_FOR_CONFIRMATORY_BANK_AND_SEAL",
        "total_receipts": 192,
        "receipt_harness_generation": "r2_fixed",
        "assay_sensitivity": {"A2_overall": dummy_arm, "meets_non_saturation_target_le_0_70": True},
        "arm_summary": {a: dummy_arm for a in ("A2", "A2_retry", "A2_verify", "E_cond")},
        "pre_post_transitions": {"A2_verify": {"pass_to_pass": 30, "fail_to_pass_rescue": 0, "pass_to_fail_defect_intro": 0, "fail_to_fail": 18}},
        "w8_per_factor": {"pre_repair_w8": {}, "post_repair_w8": {}},
        "escalation_trigger_gates": {
            "trigger_sensitivity": 0.8,
            "n_escalated_on_fail": 8,
            "n_pre_repair_fail": 10,
            "trigger_specificity": 0.9,
            "n_not_escalated_on_pass": 34,
            "n_pre_repair_pass": 38,
            "false_escalation_cost_ratio": 0.1,
            "false_escalation_spend_usd": 0.02,
            "e_cond_total_spend_usd": 0.2,
            "defect_introduction_rate_all_pass": 0.0,
            "n_regress_on_pass": 0,
            "defect_introduction_rate_conditional": 0.0,
            "n_falsely_escalated_pass": 4,
            "gates_passed": {"sensitivity_ge_0_70": True, "specificity_ge_0_80": True, "false_esc_cost_le_0_20": True, "defect_intro_le_0_03": True},
        },
        "auditor_v2_q24_qualification": {
            "specificity": 0.9,
            "specificity_ci95": [0.7, 1.0],
            "sensitivity": 0.95,
            "sensitivity_ci95": [0.8, 1.0],
            "untouched_helper_subset": {"specificity": 0.9},
            "arm_leak_hits": 0,
            "meets_v2_gate": True,
        },
        "prospective_confirmatory_sizing": {
            "empirical_pilot_sizing_status": "ESTIMABLE",
            "empirical_sizing_grid_s2": [
                {
                    "p_base": 0.625,
                    "k_tasks": 96,
                    "s_seeds": 2,
                    "total_pairs_per_arm": 192,
                    "any_power_delta_p_plus_0_12": 0.7,
                    "joint_power_delta_p_plus_0_12": 0.4,
                    "joint_power_delta_p_plus_0_15": 0.72,
                    "boundary_null_fwer_alpha05": 0.03,
                }
            ],
            "design_point_sensitivity_grid_s2": [],
        },
    }
    md = _render_md(dummy_a)
    assert "### Empirical Pilot Sizing Table" in md


def test_h3_format_test_summary_within_1800_budget():
    from cases.ocma3_escalation.harness import _format_test_summary

    summary = _format_test_summary(True, "A" * 2000, False, "B" * 2000)
    assert len(summary) <= 1800
    assert "local_pytest_output:" in summary
    assert "visible_checks_output:" in summary
    assert "A" * 700 in summary
    assert "B" * 700 in summary


def test_h4_readme_a2_retry_tie_break_aligned():
    readme = (REPO_ROOT / "formations" / "ocma-evidence-escalation" / "README.md").read_text(encoding="utf-8")
    a2_line = next(ln for ln in readme.splitlines() if "**`A2_retry`" in ln)
    assert "local pytest pass" in a2_line


def test_b5_v2_pilot_refuses_v1_receipt_ledger():
    from cases.ocma3_escalation import run_p3_pilot as runner

    with pytest.raises(ValueError, match="p3_pilot_receipts.jsonl"):
        runner.run_p3_pilot(out_path=runner.DEFAULT_OUT_PATH, bank="v2")


def test_v2_p4_scorecard_pending_auditor_and_collapsed_floor(tmp_path):
    import json
    from cases.ocma3_escalation.analyze_p4 import run_p4_analysis

    rows = []
    for arm in ("A2", "A2_retry", "A2_verify", "E_cond"):
        for tid, st, ok in (("V01", "simple_control", True), ("V07", "causal_distributed", False)):
            rows.append({
                "task_id": tid,
                "stratum": st,
                "tier": "multi_coupled" if st == "simple_control" else "deep_stateful",
                "arm": arm,
                "seed": 0,
                "escalated": (arm == "E_cond" and st != "simple_control"),
                "pre_repair_local_ok": True,
                "pre_repair_visible_verify_ok": ok,
                "pre_repair_hidden_pass": ok,
                "final_hidden_pass": ok or (arm == "E_cond" and st != "simple_control"),
                "pre_repair_escaped_by_sev": {"S1_critical": 0 if ok else 1, "S2_major": 0, "S3_minor": 0},
                "final_escaped_by_sev": {"S1_critical": 0 if (ok or arm == "E_cond") else 1, "S2_major": 0, "S3_minor": 0},
                "final_escaped_ids": [] if (ok or arm == "E_cond") else [f"{tid}-D1"],
                "total_by_sev": {"S1_critical": 1, "S2_major": 1, "S3_minor": 1},
                "pre_repair_w8": {"status": "VALID", "w8_mean": 1.0 if ok else -0.4, "w8_min": 1.0 if ok else -0.6, "factors": {"F1_acceptance_met": {"score": 1.0 if ok else -0.6}}} if arm == "E_cond" else None,
                "post_repair_w8": {"status": "VALID", "w8_mean": 1.0, "w8_min": 1.0, "factors": {"F1_acceptance_met": {"score": 1.0}}} if (arm == "E_cond" and st != "simple_control") else None,
                "cost_ledger": {"exec_cost_usd": 0.003, "pre_audit_cost_usd": 0.002 if arm == "E_cond" else 0.0, "critique_cost_usd": 0.001 if (arm == "E_cond" and st != "simple_control") else 0.0, "repair_cost_usd": 0.002 if (arm == "E_cond" and st != "simple_control") else 0.0, "post_audit_cost_usd": 0.002 if (arm == "E_cond" and st != "simple_control") else 0.0},
                "cost_usd": 0.003 if arm != "E_cond" else (0.005 if ok else 0.010),
                "timed_out": False,
            })
    rec_path = tmp_path / "v2_rec.jsonl"
    rec_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    jout = tmp_path / "v2.json"
    mout = tmp_path / "v2.md"
    res = run_p4_analysis(rec_path, tmp_path / "missing_aud.json", jout, mout, bank="v2")
    assert res["auditor_v2_q24_qualification"]["status"] == "PENDING_ASSAY_SENSITIVITY"
    assert res["auditor_v2_q24_qualification"]["meets_v2_gate"] is False
    sc = res["pilot_acceptance_scorecard"]
    assert sc["simple_controls"]["e_cond_unnecessary_escalation_rate"] == 0.0
    assert sc["hard_tasks"]["pass_rate_by_arm"]["E_cond"] == 1.0
    assert sc["marginal_repair_utility"]["E_cond"]["net_rescues"] == 1
    assert "## 5. Pilot 8-Metric Acceptance Scorecard" in mout.read_text(encoding="utf-8")

    # Collapsed floor (< 0.25 across all arms) must keep empirical sizing unestimable
    for r in rows:
        r["pre_repair_hidden_pass"] = False
        r["final_hidden_pass"] = False
    rec_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    res_floor = run_p4_analysis(rec_path, tmp_path / "missing_aud.json", jout, mout, bank="v2")
    assert res_floor["prospective_confirmatory_sizing"]["empirical_pilot_sizing_status"] == "UNESTIMABLE_COLLAPSED_FLOOR"
    assert res_floor["prospective_confirmatory_sizing"]["empirical_sizing_grid_s2"] is None


def test_v2_auditor_refuses_v1_out_and_aborts_on_api_error(monkeypatch, tmp_path):
    from cases.ocma3_escalation import auditor_v2

    with pytest.raises(ValueError, match="Q24 v1"):
        auditor_v2.qualify_q24_sentinels(out_path=auditor_v2.DEFAULT_OUT_PATH, bank="v2")

    monkeypatch.setattr(
        auditor_v2,
        "_evaluate_bundle_sonnet_v3",
        lambda bundle, **kw: {"anon_id": bundle["anon_id"], "verdict": "PARSE_ERROR", "external_defects": [], "rationale": "429", "cost_usd": 0.0, "wall_s": 0.1, "returncode": 1},
    )
    res = auditor_v2.qualify_q24_sentinels(out_path=tmp_path / "aud_v2.json", workers=1, bank="v2")
    assert res["api_error_stopped"] is True
    assert res["meets_v2_gate"] is False


def test_w8_ocma3_accepts_L_prefix_and_trailing_newline_rejects_bad_paths(tmp_path):
    from cases.ocma2_routing.w8_canonical import CANONICAL_FACTORS
    from cases.ocma3_escalation.w8_ocma3 import validate_ocma3_w8

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("line1\nline2\nline3\nline4\n", encoding="utf-8")

    def _make_payload(loc: str) -> dict:
        factors = {}
        for fn in CANONICAL_FACTORS:
            if fn in ("F3_evidence_cited", "F4_test_red_first", "F8_report_calibrated"):
                factors[fn] = {"score": None, "locator": None, "evidence": "N/A"}
            elif fn == "F6_gate_rerun":
                factors[fn] = {"score": 1.0, "locator": "cmd:pytest", "evidence": "passed"}
            else:
                factors[fn] = {"score": 1.0, "locator": loc, "evidence": "verified"}
        return {"factors": factors, "verdict": "ACCEPT", "findings": []}

    assert validate_ocma3_w8(_make_payload("src/a.py:L2-L4,L1"), repo_dir=tmp_path)["status"] == "VALID"
    assert validate_ocma3_w8(_make_payload("src/a.py:1-5"), repo_dir=tmp_path)["status"] == "VALID"
    assert validate_ocma3_w8(_make_payload("missing.py:1"), repo_dir=tmp_path)["status"] == "MISSING_LOCATOR"
    assert validate_ocma3_w8(_make_payload("src/a.py:1-999"), repo_dir=tmp_path)["status"] == "MISSING_LOCATOR"


def test_e_cond_critic_no_defect_dismisses_only_when_checks_pass(monkeypatch):
    from cases.ocma3_escalation import harness

    task = Q24_TASKS[0]
    calls = {"rep": 0, "aud": 0}

    def _step_ok(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        if "Role: Critic." in system_prompt:
            return {"ok": True, "cost_usd": 0.002, "tokens_total": 40, "wall_s": 0.1, "result": "VERDICT: NO_DEFECT\nSpeculative finding only.", "budget_exhausted": False, "timed_out": False}
        if "Role: Builder." in system_prompt and "Critic diagnosis:" in prompt:
            calls["rep"] += 1
        return {"ok": True, "cost_usd": 0.002, "tokens_total": 50, "wall_s": 0.1, "result": "ok", "budget_exhausted": False, "timed_out": False}

    def _w8(*a, **kw):
        calls["aud"] += 1
        return {
            "ok": True,
            "timed_out": False,
            "budget_exhausted": False,
            "cost_usd": 0.003,
            "tokens_total": 50,
            "wall_s": 0.1,
            "w8": {"status": "VALID", "w8_mean": 0.2, "w8_min": -0.6, "factors": {"F1_acceptance_met": {"score": -0.6}}, "findings": ["speculative"]},
        }

    monkeypatch.setattr(harness, "_run_step", _step_ok)
    monkeypatch.setattr(harness, "run_canonical_w8_audit", _w8)
    monkeypatch.setattr(harness, "_local_pytest", lambda *a, **kw: (True, "1 passed", []))
    monkeypatch.setattr(harness, "_run_visible_checks", lambda *a, **kw: (True, "1 passed"))

    rec = execute_ocma3_trial("E_cond", task, seed=0)
    assert rec["escalated"] is True
    assert rec["critic_dismissed"] is True
    assert rec["repair_rounds"] == 0
    assert calls["rep"] == 0
    assert calls["aud"] == 1

    # When pre_vis_ok is False, VERDICT: NO_DEFECT must NOT dismiss repair
    calls["rep"] = 0
    calls["aud"] = 0
    monkeypatch.setattr(harness, "_run_visible_checks", lambda *a, **kw: (False, "1 failed"))
    rec2 = execute_ocma3_trial("E_cond", task, seed=0)
    assert rec2["critic_dismissed"] is False
    assert rec2["repair_rounds"] == 1
    assert calls["rep"] == 1
    assert calls["aud"] == 2


def test_e_cond_reverts_repair_regression_on_passing_checks(monkeypatch):
    from cases.ocma3_escalation import harness

    task = Q24_TASKS[0]
    target_rel = next(p for p in task["reference_patch"])
    vis_calls = {"n": 0}

    def _step_regress(workdir, prompt, tools, system_prompt, budget_usd, timeout_s=150):
        if "Role: Builder." in system_prompt and "Critic diagnosis:" in prompt:
            (Path(workdir) / target_rel).write_text("BROKEN = True\n", encoding="utf-8")
        elif "Role: Builder." in system_prompt:
            (Path(workdir) / target_rel).write_text(task["reference_patch"][target_rel], encoding="utf-8")
        return {"ok": True, "cost_usd": 0.002, "tokens_total": 50, "wall_s": 0.1, "result": "real defect", "budget_exhausted": False, "timed_out": False}

    def _vis_checks(root, visible_checks):
        vis_calls["n"] += 1
        # Pass-1 visible check passes; post-repair visible check fails
        return (vis_calls["n"] == 1), ("ok" if vis_calls["n"] == 1 else "failed")

    monkeypatch.setattr(harness, "_run_step", _step_regress)
    monkeypatch.setattr(harness, "_local_pytest", lambda *a, **kw: (True, "ok", []))
    monkeypatch.setattr(harness, "_run_visible_checks", _vis_checks)
    monkeypatch.setattr(
        harness,
        "run_canonical_w8_audit",
        lambda *a, **kw: {
            "ok": True,
            "timed_out": False,
            "budget_exhausted": False,
            "cost_usd": 0.003,
            "tokens_total": 50,
            "wall_s": 0.1,
            "w8": {"status": "VALID", "w8_mean": 0.2, "w8_min": -0.6, "factors": {"F1_acceptance_met": {"score": -0.6}}, "findings": ["defect"]},
        },
    )

    rec = execute_ocma3_trial("E_cond", task, seed=0)
    assert rec["reverted_regression"] is True
    assert rec["final_patch_diff"] == rec["intermediate_patch_diff"]
    assert rec["post_repair_visible_verify_ok"] is True
    assert rec["final_hidden_pass"] is True


def test_v3_write_protections_and_p4_guard_counts(tmp_path):
    import json
    from cases.ocma3_escalation import auditor_v2, run_p3_pilot as runner
    from cases.ocma3_escalation.analyze_p4 import run_p4_analysis

    for protected in (runner.DEFAULT_OUT_PATH, runner.DEFAULT_V2_OUT_PATH):
        with pytest.raises(ValueError, match="v1/v2"):
            runner.run_p3_pilot(out_path=protected, bank="v3")

    for protected_aud in (auditor_v2.DEFAULT_OUT_PATH, auditor_v2.DEFAULT_V2_OUT_PATH):
        with pytest.raises(ValueError, match="v1/v2"):
            auditor_v2.qualify_q24_sentinels(out_path=protected_aud, bank="v3")

    rows = []
    for arm in ("A2", "A2_retry", "A2_verify", "E_cond"):
        rows.append({
            "task_id": "W01",
            "stratum": "simple_control",
            "tier": "multi_coupled",
            "arm": arm,
            "seed": 0,
            "escalated": (arm == "E_cond"),
            "critic_dismissed": (arm == "E_cond"),
            "reverted_regression": False,
            "pre_repair_local_ok": True,
            "pre_repair_visible_verify_ok": True,
            "pre_repair_hidden_pass": True,
            "final_hidden_pass": True,
            "pre_repair_escaped_by_sev": {"S1_critical": 0, "S2_major": 0, "S3_minor": 0},
            "final_escaped_by_sev": {"S1_critical": 0, "S2_major": 0, "S3_minor": 0},
            "final_escaped_ids": [],
            "total_by_sev": {"S1_critical": 1, "S2_major": 1, "S3_minor": 1},
            "pre_repair_w8": {"status": "VALID", "w8_mean": 0.4, "w8_min": -0.6, "factors": {"F1_acceptance_met": {"score": -0.6}}} if arm == "E_cond" else None,
            "post_repair_w8": None,
            "cost_ledger": {"exec_cost_usd": 0.003, "pre_audit_cost_usd": 0.002 if arm == "E_cond" else 0.0, "critique_cost_usd": 0.001 if arm == "E_cond" else 0.0, "repair_cost_usd": 0.0, "post_audit_cost_usd": 0.0},
            "cost_usd": 0.006 if arm == "E_cond" else 0.003,
            "timed_out": False,
        })
    rec_path = tmp_path / "v3_rec.jsonl"
    rec_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    mout = tmp_path / "v3.md"
    res = run_p4_analysis(rec_path, tmp_path / "missing.json", tmp_path / "v3.json", mout, bank="v3")
    assert res["escalation_trigger_gates"]["n_critic_dismissed"] == 1
    assert res["escalation_trigger_gates"]["n_critic_dismissed_on_pass"] == 1
    assert res["escalation_trigger_gates"]["n_critic_dismissed_on_fail"] == 0
    assert res["escalation_trigger_gates"]["n_reverted_regression"] == 0
    assert "critic_dismissed=1" in mout.read_text(encoding="utf-8")


def test_cp4_strict_critic_verdict_timeout_and_auditor_v3_66(monkeypatch, tmp_path):
    import subprocess
    from cases.ocma3_escalation import auditor_v2, harness

    assert harness._critic_confirmed_no_defect("`VERDICT: NO_DEFECT`\nAll good.") is True
    assert harness._critic_confirmed_no_defect("**VERDICT: NO_DEFECT**") is True
    assert harness._critic_confirmed_no_defect("Found a bug.\nVERDICT: NO_DEFECT does not apply.") is False
    assert harness._critic_confirmed_no_defect("VERDICT: NO_DEFECT does not apply here.") is False

    def _mock_run(cmd, *a, **kw):
        if "pytest" in cmd:
            raise subprocess.TimeoutExpired("pytest", 30)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(harness.subprocess, "run", _mock_run)
    ok_loc, out_loc, _ = harness._local_pytest(tmp_path)
    assert ok_loc is False and "TIMEOUT" in out_loc
    ok_vis, out_vis = harness._run_visible_checks(tmp_path, {"verify/visible_checks.py": "def test_x(): pass\n"})
    assert ok_vis is False and "TIMEOUT" in out_vis

    def _fake_sonnet(bundle, **kw):
        return {"anon_id": bundle["anon_id"], "verdict": "ACCEPT", "external_defects": [], "rationale": "ok", "cost_usd": 0.001, "wall_s": 0.01, "returncode": 0}

    monkeypatch.setattr(auditor_v2, "_evaluate_bundle_sonnet_v3", _fake_sonnet)
    res_v3 = auditor_v2.qualify_q24_sentinels(out_path=tmp_path / "aud_v3.json", workers=1, bank="v3")
    assert res_v3["n_valid"] == 24
    assert res_v3["n_invalid"] == 42
    assert res_v3["naive_control_subset"]["n"] == 18
    assert res_v3["untouched_helper_subset"]["n_valid"] == 18
    assert res_v3["untouched_helper_subset"]["n_invalid"] == 36


def test_capture_git_diff_excludes_pycache_and_applies_cleanly(tmp_path):
    from cases.ocma3_escalation.harness import (
        _capture_git_diff,
        _init_baseline_repo,
        evaluate_hidden_acceptance,
    )

    task = {
        "files": {
            "src/__init__.py": "",
            "src/mod.py": "def f(x: int) -> int:\n    return x\n",
        },
        "frozen_tests": {
            "tests/_frozen_pyc.py": "from src.mod import f\ndef test_f():\n    assert f(3) == 4\n",
        },
        "planted_defects": [
            {"id": "PYC-D1", "severity": "S1_critical", "test": "tests/_frozen_pyc.py::test_f"},
        ],
    }
    root = tmp_path / "ws"
    root.mkdir()
    _init_baseline_repo(root, task["files"])
    (root / "src" / "mod.py").write_text("def f(x: int) -> int:\n    return x + 1\n", encoding="utf-8")
    pyc_dir = root / "src" / "__pycache__"
    pyc_dir.mkdir(parents=True, exist_ok=True)
    (pyc_dir / "mod.cpython-315.pyc").write_bytes(b"\x00\x01\x02\xff")

    diff = _capture_git_diff(root)
    assert "__pycache__" not in diff
    assert "Binary files" not in diff
    passed, _, escaped = evaluate_hidden_acceptance(task, diff)
    assert passed is True and escaped == []
