"""Unit tests for the OCMA-1 comparative evaluation harness."""
import json
from pathlib import Path

import pytest

from cases.ocma1_eval import analyze, blinded_eval, fixtures, runner


def test_pilot_and_confirmatory_tasks_disjoint():
    pilot = fixtures.load_tasks("pilot")
    pilot_v2 = fixtures.load_tasks("pilot_v2")
    conf = fixtures.load_tasks("confirmatory")
    assert len(pilot) == 3
    assert len(pilot_v2) == 3
    assert len(conf) == 18
    p_ids = {t["task_id"] for t in pilot}
    p2_ids = {t["task_id"] for t in pilot_v2}
    c_ids = {t["task_id"] for t in conf}
    assert p_ids.isdisjoint(c_ids)
    assert p2_ids.isdisjoint(c_ids)
    assert p_ids.isdisjoint(p2_ids)
    assert len(p_ids) == 3 and len(p2_ids) == 3 and len(c_ids) == 18
    assert all(t.get("defect_class") and t.get("negative_control_mutants_min", 0) >= 2 for t in conf)


def test_pilot_fixtures_fail_baseline_and_pass_reference(tmp_path):
    for task in fixtures.load_tasks("pilot"):
        repo_dir = tmp_path / task["task_id"]
        sha = fixtures.materialize_repo(task, repo_dir)
        assert len(sha) == 40
        assert (repo_dir / ".gitignore").is_file()
        base_ev = fixtures.evaluate_repo(task, repo_dir)
        assert base_ev["l1_l2_pass"] is False, f"{task['task_id']} must fail baseline"
        assert sum(base_ev["planted_defects_escaped_by_sev"].values()) == sum(
            base_ev["planted_defects_total_by_sev"].values()
        )
        fixtures.apply_reference_patch(task, repo_dir)
        ref_ev = fixtures.evaluate_repo(task, repo_dir)
        assert ref_ev["l1_l2_pass"] is True, f"{task['task_id']} failed on reference: {ref_ev}"
        assert sum(ref_ev["planted_defects_escaped_by_sev"].values()) == 0
        # Ensure frozen test files are cleaned up after check
        assert not any(repo_dir.rglob("_frozen_*.py"))


def test_blinded_bundle_strips_arm_and_model_identifiers(tmp_path):
    recs = [
        {
            "run_id": "r1",
            "phase": "pilot",
            "arm": "D2",
            "task_id": "P1_bugfix",
            "stratum": "bugfix_redfirst",
            "seed": 0,
            "base_sha": "a" * 40,
            "result_sha": "b" * 40,
            "harness_sha": "4884101",
            "model_substrate": "claude-haiku-5-5",
            "context_tier": "extended",
            "budget_usd_cap": 0.50,
            "pricing_snapshot_date": "2026-12-03",
            "l1_l2_pass": True,
            "budget_exhausted": False,
            "pytest_summary": ["3 passed via ocma-xpree-xgdss on haiku"],
            "planted_defects_escaped_by_sev": {"S1_critical": 0, "S2_major": 0, "S3_minor": 0},
            "planted_defects_total_by_sev": {"S1_critical": 1, "S2_major": 1, "S3_minor": 0},
            "tokens_in": 1000,
            "tokens_out": 200,
            "tokens_total": 1200,
            "cost_usd": 0.02,
            "repair_cost_usd": 0.0,
            "wall_s": 5.0,
            "owner_interventions": 0,
            "git_diff": "# Arm D2 xpree pree gdss opus haiku neon comment\n+return 0.0\n",
        }
    ]
    (tmp_path / "blinded").mkdir()
    (tmp_path / "blinded" / "eval_stale.json").write_text("{}\n", encoding="utf-8")
    bundles = runner.export_blinded_bundles(recs, tmp_path, seed=0)
    assert not (tmp_path / "blinded" / "eval_stale.json").exists()
    assert len(bundles) == 1
    assert blinded_eval.krippendorff_alpha([[1.0, 1.0], [0.0, 0.0]]) == pytest.approx(1.0)
    serialized = json.dumps(bundles[0]).lower()
    for leaked in ("arm d2", "xpree", "xgdss", "pree", "gdss", "haiku", "opus", "neon"):
        assert leaked not in serialized, f"Leaked identifier {leaked}"
    assert runner._parse_w8_score('prefix {"factors": {"F1": 1.0}, "w8_mean": 0.75, "w8_min": null}') == (0.75, None)
    assert "planted_defects_escaped_by_sev" not in bundles[0]
    assert "planted_defects_total_by_sev" not in bundles[0]
    assert (tmp_path / "blind_key.json").is_file()


def test_timeout_fallback_handles_budget_tracker(monkeypatch, tmp_path):
    import subprocess

    def _raise_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="claude", timeout=1)

    monkeypatch.setattr(runner.subprocess, "run", _raise_timeout)
    bt = runner.BudgetTracker(0.50)
    res = bt.run_step("s1", tmp_path, "p", "claude-haiku-5-5", "sys", "Read")
    assert res["timed_out"] is True
    assert bt.exhausted is True
    assert bt.tokens_uncached_in == 0 and bt.tokens_in == 0


def test_holm_bonferroni_and_cluster_bootstrap(tmp_path):
    assert analyze.holm_bonferroni([0.01, 0.04, 0.03, 0.20]) == [0.04, 0.09, 0.09, 0.20]

    def _rec(tid, arm, seed, passed, cost):
        return {
            "run_id": f"{tid}_{arm}_{seed}",
            "phase": "confirmatory",
            "arm": arm,
            "task_id": tid,
            "stratum": "bugfix_redfirst",
            "seed": seed,
            "base_sha": "a" * 40,
            "result_sha": "b" * 40,
            "harness_sha": "4884101",
            "model_substrate": "claude-haiku-5-5",
            "context_tier": "extended",
            "budget_usd_cap": 0.5,
            "pricing_snapshot_date": "2026-12-03",
            "l1_l2_pass": passed,
            "budget_exhausted": False,
            "planted_defects_escaped_by_sev": {"S1_critical": 0 if passed else 1, "S2_major": 0, "S3_minor": 0},
            "planted_defects_total_by_sev": {"S1_critical": 1, "S2_major": 0, "S3_minor": 0},
            "tokens_in": 100,
            "tokens_out": 50,
            "tokens_total": 150,
            "cost_usd": cost,
            "repair_cost_usd": 0.0,
            "wall_s": 1.0,
            "owner_interventions": 0,
            "internal_W8_mean": 0.8,
        }

    recs = []
    for i in range(6):
        tid = f"T{i}"
        for s in (0, 1):
            recs.append(_rec(tid, "D2", s, True, 0.05))
            recs.append(_rec(tid, "D0", s, False if i < 4 else True, 0.10))
            recs.append(_rec(tid, "A2", s, True, 0.10))
            recs.append(_rec(tid, "D1", s, True, 0.08))
            recs.append(_rec(tid, "C", s, True, 0.20))

    summary = analyze.analyze_receipts(recs, n_boot=200, seed=0)
    assert summary["arms"]["D2"]["E_agg"] == pytest.approx(20.0)
    assert summary["arms"]["D0"]["internal_w8_miscalibrated"] == 8  # 4 failed tasks * 2 seeds with W8 >= 0.6
    by_cid = {c["contrast_id"]: c for c in summary["confirmatory_contrasts"]}
    assert by_cid["C1"]["inference_status"] == "SUPPORTED"
    assert by_cid["C1"]["der_inference_status"] == "SUPPORTED"
    assert by_cid["C1"]["ci95_holm_e_ratio"][0] > 1.10
    assert by_cid["C1"]["p_holm_der"] < 0.05

    # Exhausted trial with raw pass must count as Y=0 within budget while preserving passes_l1_l2_raw
    ex_rec = _rec("T_bex", "D2", 0, True, 0.50)
    ex_rec["budget_exhausted"] = True
    ex_sum = analyze.arm_summary([ex_rec], "D2")
    assert ex_sum["passes"] == 0 and ex_sum["passes_l1_l2_raw"] == 1 and ex_sum["E_agg"] == 0.0

    # Non-uniform M_i tasks: pooled bootstrap der_diff matches pooled arm_summary DER difference
    t_a1 = _rec("T_u1", "D2", 0, True, 0.10)
    t_a1["planted_defects_escaped_by_sev"] = {"S1_critical": 1, "S2_major": 0, "S3_minor": 0}
    t_a1["planted_defects_total_by_sev"] = {"S1_critical": 1, "S2_major": 0, "S3_minor": 0}
    t_a2 = _rec("T_u2", "D2", 0, True, 0.10)
    t_a2["planted_defects_escaped_by_sev"] = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    t_a2["planted_defects_total_by_sev"] = {"S1_critical": 9, "S2_major": 0, "S3_minor": 0}
    t_b1 = _rec("T_u1", "A2", 0, True, 0.02)  # much cheaper -> D2 fails C2
    t_b1["planted_defects_escaped_by_sev"] = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    t_b1["planted_defects_total_by_sev"] = {"S1_critical": 1, "S2_major": 0, "S3_minor": 0}
    t_b2 = _rec("T_u2", "A2", 0, True, 0.02)
    t_b2["planted_defects_escaped_by_sev"] = {"S1_critical": 0, "S2_major": 0, "S3_minor": 0}
    t_b2["planted_defects_total_by_sev"] = {"S1_critical": 9, "S2_major": 0, "S3_minor": 0}
    nu_recs = [t_a1, t_a2, t_b1, t_b2]
    nu_boot = analyze.paired_cluster_bootstrap(nu_recs, "D2", "A2", n_boot=50, seed=0)
    assert nu_boot["der_diff"] == pytest.approx(0.1)  # 1/10 - 0/10, not unweighted mean 0.25
    nu_an = analyze.analyze_receipts(nu_recs, n_boot=50, seed=0)
    nu_c2 = next(c for c in nu_an["confirmatory_contrasts"] if c["contrast_id"] == "C2")
    assert nu_c2["inference_status"] == "FALSIFIED"

    assert analyze.validate_receipt({"run_id": "bad"})
    bad_jsonl = tmp_path / "bad.jsonl"
    bad_jsonl.write_text('{"run_id": "bad"}\n', encoding="utf-8")
    with pytest.raises(ValueError):
        analyze.load_receipts(bad_jsonl)


def test_pilot_v2_oracles_and_mutant_rejection(tmp_path):
    for task in fixtures.load_tasks("pilot_v2"):
        tid = task["task_id"]
        # 1. Baseline fails all planted defects
        base_dir = tmp_path / f"{tid}_base"
        fixtures.materialize_repo(task, base_dir)
        base_ev = fixtures.evaluate_repo(task, base_dir)
        assert base_ev["l1_l2_pass"] is False, f"{tid} baseline unexpectedly passed"
        assert len(base_ev["escaped_defect_ids"]) == len(task["planted_defects"])

        # 2. Reference patch passes with 0 escaped defects
        ref_dir = tmp_path / f"{tid}_ref"
        fixtures.materialize_repo(task, ref_dir)
        fixtures.apply_reference_patch(task, ref_dir)
        ref_ev = fixtures.evaluate_repo(task, ref_dir)
        assert ref_ev["l1_l2_pass"] is True, f"{tid} reference failed: {ref_ev}"
        assert ref_ev["escaped_defect_ids"] == []

        # 3. Every planted wrong-implementation mutant (>= 2) is rejected
        mutants = task.get("planted_wrong_implementations") or {}
        assert len(mutants) >= 2, f"{tid} needs >= 2 negative-control mutants"
        for mname, patch_map in mutants.items():
            m_dir = tmp_path / f"{tid}_{mname}"
            fixtures.materialize_repo(task, m_dir)
            fixtures.apply_patch_map(patch_map, m_dir)
            m_ev = fixtures.evaluate_repo(task, m_dir)
            assert m_ev["l1_l2_pass"] is False, f"{tid} mutant {mname} escaped oracle"
            assert m_ev["escaped_defect_ids"], f"{tid} mutant {mname} reported 0 escaped defects"


def test_arm_controls_budget_reserve_overshoot_and_model_usage(monkeypatch, tmp_path):
    audit = runner.audit_arm_controls()
    assert all(audit["parity_checks"].values()), f"Control parity violation: {audit}"

    # Reserve stop prevents launching Opus when remaining < 0.15
    bt_res = runner.BudgetTracker(0.10)
    res_skip = bt_res.run_step("s_opus", tmp_path, "p", "claude-opus-5-5", "sys", "Read")
    assert res_skip["result"] == "RESERVE_STOP"
    assert bt_res.steps_skipped_reserve == 1
    assert bt_res.exhausted is True

    # Mock multi-turn modelUsage & step overshoot telemetry
    mock_payload = {
        "total_cost_usd": 0.25,
        "is_error": False,
        "terminal_reason": "completed",
        "result": "done",
        "modelUsage": {
            "claude-haiku-5-5": {
                "inputTokens": 100,
                "outputTokens": 40,
                "thinkingTokens": 20,
                "cacheCreationInputTokens": 300,
                "cacheReadInputTokens": 600,
            }
        },
    }

    class _Proc:
        returncode = 0
        stdout = json.dumps(mock_payload)
        stderr = ""

    monkeypatch.setattr(runner.subprocess, "run", lambda *a, **kw: _Proc())
    bt = runner.BudgetTracker(0.10)
    bt.run_step("s_haiku", tmp_path, "p", "claude-haiku-5-5", "sys", "Read")
    assert bt.tokens_uncached_in == 100
    assert bt.tokens_thinking == 20
    assert bt.tokens_out == 60
    assert bt.tokens_in == 1000
    assert bt.step_overshoot_max_usd == pytest.approx(0.15)
    assert bt.exhausted is True

    # Backward compatibility with Pilot v1 receipts lacking new overshoot keys
    old_rec = {
        "run_id": "old", "phase": "pilot", "arm": "D2", "task_id": "P1", "stratum": "bugfix_redfirst",
        "seed": 0, "base_sha": "a" * 40, "result_sha": "b" * 40, "harness_sha": "4884101",
        "model_substrate": "claude-haiku-5-5", "context_tier": "extended", "budget_usd_cap": 0.5,
        "pricing_snapshot_date": "2026-12-03", "l1_l2_pass": True, "budget_exhausted": True,
        "planted_defects_escaped_by_sev": {"S1_critical": 0}, "planted_defects_total_by_sev": {"S1_critical": 1},
        "tokens_in": 10, "tokens_out": 5, "tokens_total": 15, "cost_usd": 0.53,
        "repair_cost_usd": 0.0, "wall_s": 1.0, "owner_interventions": 0,
    }
    s = analyze.arm_summary([old_rec], "D2")
    assert s["budget_overshoot_total_usd"] == 0.0 and s["max_step_overshoot_usd"] == 0.0
    old_rec["phase"] = "pilot_v2"
    p2_an = analyze.analyze_receipts([old_rec], n_boot=10, seed=0)
    assert all(c["inference_status"] == "PILOT_ONLY" and c["der_inference_status"] == "PILOT_ONLY" for c in p2_an["confirmatory_contrasts"])


def test_calibration_sentinels_and_metrics(tmp_path):
    tasks = fixtures.load_tasks("pilot_v2")
    c_bundles = blinded_eval.export_calibration_sentinels(tasks, tmp_path, seed=0)
    assert len(c_bundles) == 6
    assert all(b["l1_l2_pass"] is True for b in c_bundles)
    cal_key = json.loads((tmp_path / "calibration_key.json").read_text(encoding="utf-8"))
    assert sum(1 for k in cal_key if k["ground_truth"] == "VALID") == 3
    assert sum(1 for k in cal_key if k["ground_truth"] == "INVALID") == 3

    neon_rows, sonnet_rows = {}, {}
    for idx, k in enumerate(cal_key):
        aid = k["anon_id"]
        is_val = k["ground_truth"] == "VALID"
        neon_rows[aid] = {
            "factors": {f: (1.0 if is_val else -0.6) for f in blinded_eval.W8_FACTORS},
            "verdict": "ACCEPT" if is_val else "REVISE",
            "external_defects": [] if is_val else [{"severity": "S1_critical", "locator": "x:1", "desc": "bug"}],
        }
        sonnet_rows[aid] = {
            "factors": {f: (1.0 if is_val else (-0.6 if idx % 2 == 1 else 0.6)) for f in blinded_eval.W8_FACTORS},
            "verdict": "ACCEPT" if is_val else ("REVISE" if idx % 2 == 1 else "ACCEPT"),
            "external_defects": [] if is_val else [{"severity": "S2_major", "locator": "x:1", "desc": "bug"}],
        }
    rep = blinded_eval.compute_calibration_metrics(cal_key, neon_rows, sonnet_rows, draws=50, seed=0)
    assert rep["neon"]["specificity_valid"] == 1.0
    assert rep["neon"]["sensitivity_invalid"] == 1.0
    assert rep["consensus"]["sensitivity_invalid_either_revise"] == 1.0


def test_confirmatory_oracles_and_mutant_rejection(tmp_path):
    conf = fixtures.load_tasks("confirmatory")
    assert len(conf) == 18
    from collections import Counter
    assert Counter(t["stratum"] for t in conf) == {"bugfix_redfirst": 6, "drift_repair": 6, "invariant_check": 6}
    assert Counter(t["regime"] for t in conf) == {"simple": 6, "coupled": 6, "deep": 6}
    for s in ("bugfix_redfirst", "drift_repair", "invariant_check"):
        assert Counter(t["regime"] for t in conf if t["stratum"] == s) == {"simple": 2, "coupled": 2, "deep": 2}

    mutants_checked = 0
    for task in conf:
        tid = task["task_id"]
        assert len(task["planted_defects"]) == 3
        base_dir = tmp_path / f"{tid}_base"
        fixtures.materialize_repo(task, base_dir)
        base_ev = fixtures.evaluate_repo(task, base_dir)
        assert base_ev["l1_l2_pass"] is False, f"{tid} baseline unexpectedly passed"
        assert len(base_ev["escaped_defect_ids"]) == 3, f"{tid} baseline did not fail all 3 planted defects: {base_ev}"

        ref_dir = tmp_path / f"{tid}_ref"
        fixtures.materialize_repo(task, ref_dir)
        fixtures.apply_reference_patch(task, ref_dir)
        ref_ev = fixtures.evaluate_repo(task, ref_dir)
        assert ref_ev["l1_l2_pass"] is True, f"{tid} reference failed: {ref_ev}"
        assert ref_ev["escaped_defect_ids"] == []

        muts = task.get("planted_wrong_implementations") or {}
        assert len(muts) >= 2
        seen_mutants = {tuple(sorted(pmap.items())) for pmap in muts.values()}
        assert len(seen_mutants) == len(muts), f"{tid} has duplicate planted_wrong_implementations"
        for mname, pmap in muts.items():
            mutants_checked += 1
            mdir = tmp_path / f"{tid}_{mname}"
            fixtures.materialize_repo(task, mdir)
            fixtures.apply_patch_map(pmap, mdir)
            mev = fixtures.evaluate_repo(task, mdir)
            assert mev["l1_l2_pass"] is False, f"{tid} mutant {mname} escaped oracle"
            assert mev["escaped_defect_ids"], f"{tid} mutant {mname} had 0 escaped defect IDs"
    assert mutants_checked >= 36


def test_json_schema_w8_and_exploratory_breakdowns():
    # Prefers structured_output over result text; falls back cleanly
    assert runner._extract_w8_from_step({"structured_output": {"w8_mean": 0.9, "w8_min": 0.6}, "result": "prose"}) == (0.9, 0.6)
    assert runner._extract_w8_from_step({"structured_output": None, "result": '{"w8_mean": 0.75, "w8_min": null}'}) == (0.75, None)

    recs = [
        {
            "run_id": "r1", "phase": "confirmatory", "arm": "D2", "task_id": "C01", "stratum": "bugfix_redfirst",
            "regime": "simple", "seed": 0, "base_sha": "a" * 40, "result_sha": "b" * 40, "harness_sha": "4884101",
            "model_substrate": "claude-haiku-5-5", "context_tier": "extended", "budget_usd_cap": 1.5,
            "pricing_snapshot_date": "2026-12-03", "l1_l2_pass": True, "budget_exhausted": False,
            "planted_defects_escaped_by_sev": {"S1_critical": 0, "S2_major": 0, "S3_minor": 0},
            "planted_defects_total_by_sev": {"S1_critical": 1, "S2_major": 1, "S3_minor": 1},
            "tokens_in": 100, "tokens_out": 20, "tokens_total": 120, "cost_usd": 0.02,
            "repair_cost_usd": 0.0, "wall_s": 1.0, "owner_interventions": 0,
            "blinded_external_verdict": "REVISE",
        },
        {
            "run_id": "r2", "phase": "confirmatory", "arm": "D2", "task_id": "C02", "stratum": "drift_repair",
            "regime": "deep", "seed": 0, "base_sha": "a" * 40, "result_sha": "b" * 40, "harness_sha": "4884101",
            "model_substrate": "claude-haiku-5-5", "context_tier": "extended", "budget_usd_cap": 1.5,
            "pricing_snapshot_date": "2026-12-03", "l1_l2_pass": True, "budget_exhausted": False,
            "planted_defects_escaped_by_sev": {"S1_critical": 0, "S2_major": 0, "S3_minor": 0},
            "planted_defects_total_by_sev": {"S1_critical": 1, "S2_major": 1, "S3_minor": 1},
            "tokens_in": 100, "tokens_out": 20, "tokens_total": 120, "cost_usd": 0.03,
            "repair_cost_usd": 0.0, "wall_s": 1.0, "owner_interventions": 0,
            "blinded_external_verdict": "ACCEPT",
        },
    ]
    res = analyze.analyze_receipts(recs, n_boot=20, seed=0)
    assert res["arms"]["D2"]["blinded_revise_count"] == 1
    assert res["arms"]["D2"]["blinded_revise_on_passed"] == 1
    assert set(res["exploratory_by_stratum"]) == {"bugfix_redfirst", "drift_repair"}
    assert set(res["exploratory_by_regime"]) == {"simple", "deep"}
