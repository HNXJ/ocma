"""Seal, runner, analyzer and power simulation of the v2 re-run. No model calls; trials are fakes."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import threading
import time
from pathlib import Path

import pytest

from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing_v2 import analyze_v2, build_v2_seal, router, run_v2, simulate_power
from cases.ocma2_routing_v2.build_v2_seal import BANK_REL, DESIGN, EXTERNAL_FILES, MANIFEST_REL, REPO_ROOT

ENV = {"claude_cli": "0.0.0", "python": "3", "pytest": "9"}
STAMP = {"sealed_sha": "abc", "manifest_sha256": "m", "environment": ENV, "model_requested": DESIGN["model"], "smoke": False}
ARMS = DESIGN["arms"]


# Seal. Every fault is planted in a copy.

@pytest.fixture
def sealed_copy(tmp_path, monkeypatch) -> Path:
    monkeypatch.setattr(build_v2_seal, "environment", lambda: ENV)
    root = tmp_path / "copy"
    for folder in build_v2_seal.SEALED_FOLDERS:
        shutil.copytree(REPO_ROOT / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
    for rel in EXTERNAL_FILES:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO_ROOT / rel, root / rel)
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    build_v2_seal.build_manifest(root)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "seal"], check=True)
    return root


def _head(root: Path) -> str:
    return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def test_seal_lists_every_tracked_file_and_the_external_ones(sealed_copy):
    files = json.loads((sealed_copy / MANIFEST_REL).read_text(encoding="utf-8"))["files"]
    assert set(files) == build_v2_seal.tracked_files(sealed_copy) | set(EXTERNAL_FILES)
    assert MANIFEST_REL not in files
    res = build_v2_seal.verify(sealed_copy)
    assert res["verified"] and res["checked_count"] == len(files)


@pytest.mark.parametrize("rel", [
    "cases/ocma2_routing/analyze_b6.py", "cases/ocma2_routing_v2/router.py", BANK_REL,
    "cases/ocma1_eval/fixtures.py", "formations/ocma-adaptive-routing/B5_SEAL_MANIFEST.json",
])
def test_seal_fails_on_a_changed_or_missing_file(sealed_copy, rel):
    path = sealed_copy / rel
    path.write_bytes(path.read_bytes() + b"\n")
    res = build_v2_seal.verify(sealed_copy)
    assert (res["verified"], res["changed"], res["missing"], res["extra"]) == (False, [rel], [], [])
    path.unlink()
    res = build_v2_seal.verify(sealed_copy)
    assert (res["verified"], res["changed"], res["missing"], res["extra"]) == (False, [], [rel], [])


@pytest.mark.parametrize("rel", [
    "cases/ocma2_routing/extra.py", "cases/ocma2_routing_v2/json.py", "cases/ocma2_routing/c5_bank/notes.txt",
])
def test_seal_fails_on_an_extra_file(sealed_copy, rel):
    (sealed_copy / rel).write_text("", encoding="utf-8")
    res = build_v2_seal.verify(sealed_copy)
    assert (res["verified"], res["extra"]) == (False, [rel])


@pytest.mark.parametrize("rel", ["cases/ocma2_routing_v2/run_v2.py", "cases/ocma1_eval/runner.py"])
def test_seal_fails_when_a_file_is_dropped_from_the_manifest(sealed_copy, rel):
    path = sealed_copy / MANIFEST_REL
    manifest = json.loads(path.read_text(encoding="utf-8"))
    del manifest["files"][rel]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert build_v2_seal.verify(sealed_copy)["extra"] == [rel]


def test_seal_is_not_built_over_untracked_files(sealed_copy):
    (sealed_copy / "cases/ocma2_routing_v2/draft.py").write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError, match="draft.py"):
        build_v2_seal.build_manifest(sealed_copy)


def test_runner_refuses_an_unsealed_package(sealed_copy, monkeypatch):
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)
    seal = _head(sealed_copy)
    assert run_v2.run_stamp(seal, False, sealed_copy)["sealed_sha"] == seal
    with pytest.raises(RuntimeError, match="not the one in commit"):
        run_v2.run_stamp("0" * 40, False, sealed_copy)
    monkeypatch.setattr(run_v2, "environment", lambda: {**ENV, "claude_cli": "0.0.1"})
    with pytest.raises(RuntimeError, match="differs from the sealed"):
        run_v2.run_stamp(seal, False, sealed_copy)
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)
    path = sealed_copy / MANIFEST_REL
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8"))), encoding="utf-8")
    with pytest.raises(RuntimeError, match="not the one in commit"):
        run_v2.run_stamp(seal, False, sealed_copy)
    (sealed_copy / "cases/ocma2_routing_v2/router.py").write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError, match="does not verify"):
        run_v2.run_stamp(seal, False, sealed_copy)


# Runner.

def _tasks(n: int) -> list[dict]:
    defects = [{"id": "D1", "severity": "S1_critical"}, {"id": "D2", "severity": "S2_major"}]
    return [{"task_id": f"X{i:03d}", "stratum": "bugfix", "regime": "deep", "planted_defects": defects} for i in range(n)]


def _receipt(task: dict, arm: str, seed: int, cost: float = 0.01, unknown: float = 0.0, passed: bool = True) -> dict:
    esc = 0 if passed else 1
    ledger = {**router._base._zero_cost_ledger(), "exec_cost_usd": cost, "total_cost_usd": cost}
    if unknown:
        ledger["cost_unknown_usd"] = unknown
    return {
        "task_id": task["task_id"], "stratum": task["stratum"], "regime": task["regime"], "arm": arm, "seed": seed,
        "l1_l2_pass": passed, "escaped_defect_ids": ["D1"][:esc],
        "escaped_by_sev": {"S1_critical": esc, "S2_major": 0, "S3_minor": 0},
        "total_by_sev": {"S1_critical": 1, "S2_major": 1, "S3_minor": 0},
        "cost_ledger": ledger, "cost_usd": cost, "route_info": None, "w8_validation": None, "repair_triggers": None,
    }


@pytest.fixture
def fake_trials(monkeypatch):
    """Replace the trial with ``handler(task, arm, seed)`` and pin the environment."""
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)

    def install(handler) -> None:
        monkeypatch.setattr(run_v2._base, "run_single_trial",
                            lambda task, arm, seed, max_budget_usd: handler(task, arm, seed))

    return install


def _lines(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()]


def test_runner_completes_the_grid_and_resumes(tmp_path, fake_trials):
    calls = []
    fake_trials(lambda t, a, s: calls.append((t["task_id"], a, s)) or _receipt(t, a, s))
    res = run_v2.run_campaign(tmp_path, _tasks(2), [0], STAMP, cap_usd=5.0, workers=3)
    assert (res["completed_count"], res["total_expected"], res["halted"]) == (10, 10, None)
    res = run_v2.run_campaign(tmp_path, _tasks(2), [0, 1], STAMP, cap_usd=5.0, workers=3)
    assert res["completed_count"] == 20 and len(calls) == len(set(calls)) == 20
    receipts = _lines(tmp_path / "receipts.jsonl")
    assert len(receipts) == 20 and all({k: r[k] for k in STAMP} == STAMP for r in receipts)
    with pytest.raises(RuntimeError, match="another seal"):
        run_v2.run_campaign(tmp_path, _tasks(2), [0], {**STAMP, "sealed_sha": "other"}, cap_usd=5.0)


def test_runner_never_reserves_beyond_the_cap(tmp_path, fake_trials):
    """Every trial may cost its whole ceiling: charged plus in flight stays within the cap, unlike the sealed runner."""
    lock, flight, peak, charged = threading.Lock(), [0], [0.0], [0.0]

    def handler(t, a, s):
        with lock:
            flight[0] += 1
            peak[0] = max(peak[0], charged[0] + flight[0] * 0.15)
        time.sleep(0.01)
        with lock:
            flight[0] -= 1
            charged[0] += 0.15
        return _receipt(t, a, s, cost=0.15)

    fake_trials(handler)
    res = run_v2.run_campaign(tmp_path, _tasks(4), [0], STAMP, cap_usd=1.0, workers=10)
    assert res["halted"] == "campaign cap" and res["completed_count"] == 6  # 7 * 0.15 > 1.0
    assert peak[0] <= 1.0 and res["charged_usd"] == 0.9


def test_runner_waits_for_reservations_to_come_back(tmp_path, fake_trials):
    """Cheap trials finish the grid although ten reservations at once would exceed the cap."""
    fake_trials(lambda t, a, s: _receipt(t, a, s, cost=0.001))
    res = run_v2.run_campaign(tmp_path, _tasks(4), [0], STAMP, cap_usd=0.4, workers=10)
    assert (res["halted"], res["completed_count"]) == (None, 20)


def test_runner_writes_a_failed_receipt_for_an_exception(tmp_path, fake_trials):
    def handler(t, a, s):
        if a == "D0":
            raise OSError(f"{Path.home()}/x is gone")
        return _receipt(t, a, s)

    fake_trials(handler)
    res = run_v2.run_campaign(tmp_path, _tasks(1), [0], STAMP, cap_usd=5.0, workers=1)
    failed = [r for r in _lines(tmp_path / "receipts.jsonl") if r["arm"] == "D0"]
    assert res["completed_count"] == 5 and len(failed) == 1
    assert failed[0]["l1_l2_pass"] is False and failed[0]["escaped_defect_ids"] == ["D1", "D2"]
    assert failed[0]["cost_usd"] == failed[0]["cost_ledger"]["cost_unknown_usd"] == 0.15
    assert failed[0]["error"] == "OSError: ~/x is gone"


def test_runner_stops_after_three_unknown_costs_in_a_row(tmp_path, fake_trials):
    fake_trials(lambda t, a, s: _receipt(t, a, s, cost=0.15, unknown=0.15))
    res = run_v2.run_campaign(tmp_path, _tasks(4), [0], STAMP, cap_usd=9.0, workers=1)
    assert res["completed_count"] == 3 and "3 trials in a row" in res["halted"]


def test_runner_stops_when_the_environment_changes(tmp_path, fake_trials, monkeypatch):
    def handler(t, a, s):
        monkeypatch.setattr(run_v2, "environment", lambda: {**ENV, "claude_cli": "9"})
        return _receipt(t, a, s)

    fake_trials(handler)
    res = run_v2.run_campaign(tmp_path, _tasks(4), [0], STAMP, cap_usd=9.0, workers=1)
    assert (res["completed_count"], res["halted"]) == (1, "environment changed")


def test_runner_charges_an_interrupted_trial_and_runs_it_again(tmp_path, fake_trials):
    (tmp_path / "started.jsonl").write_text('{"task_id": "X000", "arm": "A2", "seed": 0}\n', encoding="utf-8")
    fake_trials(lambda t, a, s: _receipt(t, a, s))
    dry = run_v2.run_campaign(tmp_path, _tasks(1), [0], STAMP, cap_usd=9.0, dry_run=True)
    assert (dry["interrupted_trials"], dry["charged_usd"], dry["pending"]) == (1, 0.15, 5)
    res = run_v2.run_campaign(tmp_path, _tasks(1), [0], STAMP, cap_usd=9.0, workers=1)
    assert (res["completed_count"], res["charged_usd"]) == (5, 0.2)


@pytest.mark.parametrize("served, halted", [(f"{DESIGN['model']}-20261001", None), ("claude-other-1", "model served")])
def test_smoke_task_runs_end_to_end_and_the_served_model_is_checked(tmp_path, monkeypatch, served, halted):
    """The real trial code on a calibration task, with a fake claude that creates a file and names its model."""
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)
    real_run = subprocess.run

    def run(cmd, *args, **kwargs):
        if cmd[0] != "claude":
            return real_run(cmd, *args, **kwargs)
        (Path(kwargs["cwd"]) / "src" / "made.py").write_text("NEW = 1\n", encoding="utf-8")
        out = {"result": "done", "total_cost_usd": 0.001, "modelUsage": {served: {"inputTokens": 5}}}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setitem(DESIGN, "arms", ["A2", "R_comp"])
    task = next(t for t in FRESH_CALIBRATION_TASKS if t["task_id"] == run_v2.SMOKE_TASK_IDS[0])
    res = run_v2.run_campaign(tmp_path, [task], [0], STAMP, cap_usd=2.0, workers=1)
    receipts = _lines(tmp_path / "receipts.jsonl")
    assert all(r["models_served"] == [served] and "NEW = 1" in r["git_diff"] for r in receipts)
    assert (res["halted"] is None and len(receipts) == 2) if halted is None else (halted in res["halted"] and len(receipts) == 1)


def test_smoke_tasks_are_not_in_the_bank_and_reach_every_branch(tmp_path):
    bank = json.loads((REPO_ROOT / BANK_REL).read_text(encoding="utf-8"))["tasks"]
    by_id = {t["task_id"]: t for t in FRESH_CALIBRATION_TASKS}
    assert not {t["prompt"] for t in bank} & {by_id[i]["prompt"] for i in run_v2.SMOKE_TASK_IDS}
    branches = []
    for tid in run_v2.SMOKE_TASK_IDS:
        run_v2._base.materialize_task_repo(by_id[tid], tmp_path / tid)
        branches.append(router.select_initial_branch(by_id[tid]["prompt"], tmp_path / tid)["selected_branch"])
    assert branches == ["A2_fast_with_escalation_guard", "xPREE_star", "D2_star"]


def test_design_matches_the_harness_and_the_bank():
    bank = json.loads((REPO_ROOT / BANK_REL).read_text(encoding="utf-8"))
    assert DESIGN["model"] == router._base.MODEL_SUBSTRATE and tuple(ARMS) == router.COMPARATORS
    assert DESIGN["k_tasks"] == len(bank["tasks"]) == bank["k_tasks"] and len(DESIGN["seeds"]) == bank["repetitions"]
    stats = analyze_v2.stats_audit
    assert (DESIGN["delta_p"], DESIGN["delta_s1"], DESIGN["min_e_ratio"]) == (
        stats.DEFAULT_PASS_NONINF_MARGIN, stats.DEFAULT_S1_SAFETY_MARGIN, stats._base.MIN_E_RATIO)


# Analyzer, on synthetic receipts.

def _grid(n: int = 20, **by_arm: dict) -> list[dict]:
    return [
        {**_receipt(t, arm, s, **by_arm.get(arm, {})), **STAMP, "models_served": [DESIGN["model"]]}
        for t in _tasks(n) for arm in ARMS for s in DESIGN["seeds"]
    ]


def _analyze(receipts: list[dict], n: int = 20) -> dict:
    return analyze_v2.analyze(receipts, [t["task_id"] for t in _tasks(n)], "m", ENV, n_boot=200, n_perm=200)


def test_analyzer_pairs_by_task_and_reports_the_design():
    receipts = _grid(**{"D2*": {"cost": 0.03}})
    for r in receipts:
        if r["arm"] == "R_comp" and r["task_id"] == "X003" and r["seed"] == 1:
            r.update(l1_l2_pass=False)
    res = _analyze(receipts[::-1])  # the order in which trials finish does not matter
    primary = res["statistics"]["primary"][0]
    assert primary["pair"] == DESIGN["primary_contrast"] and primary["k_clusters"] == 20
    assert primary["pass_diff"] == -0.025 and math.isclose(primary["e_ratio"], 3 * 0.975)
    assert "not confirmatory" in res["label"]
    assert res["arm_summary"]["R_comp"]["strict_passes"] == 39
    assert res == _analyze(receipts)


def test_analyzer_passes_unknown_cost_on():
    receipts = _grid(60)
    for r in receipts:
        if r["arm"] == "D2*" and r["task_id"] < "X030" and r["seed"] == 0:
            r.update(_receipt(_tasks(60)[int(r["task_id"][1:])], "D2*", 0, cost=0.15, unknown=0.14))
    res = _analyze(receipts, 60)
    primary = res["statistics"]["primary"][0]
    assert primary["cost_unknown_mean"] == [0.0, 0.035] and primary["e_ratio_adverse_cost"] == 1.0
    assert primary["verdict"] == "DEPENDS_ON_UNKNOWN_COST"
    assert res["arm_summary"]["D2*"]["trials_with_unknown_cost"] == 30


@pytest.mark.parametrize("fault, message", [
    (lambda rs: rs.pop(), "1 missing"),
    (lambda rs: rs.append(dict(rs[0])), "1 repeated"),
    (lambda rs: rs.append({**rs[0], "task_id": "Y"}), "1 foreign"),
    (lambda rs: rs[5].update(sealed_sha="other"), "more than one seal"),
    (lambda rs: [r.update(manifest_sha256="other") for r in rs], "not from a run under this seal"),
    (lambda rs: [r.update(environment={}) for r in rs], "not from a run under this seal"),
    (lambda rs: [r.update(smoke=True) for r in rs], "not from a run under this seal"),
    (lambda rs: rs[5].update(models_served=["claude-other-1"]), "another model"),
])
def test_analyzer_refuses_anything_but_one_complete_run(fault, message):
    receipts = _grid()
    fault(receipts)
    with pytest.raises(ValueError, match=message):
        _analyze(receipts)


# Power simulation.

def test_simulated_runs_keep_costs_and_equalize_quality_only_when_asked():
    import random

    cells = simulate_power.load_cells()
    assert len(cells) == 108 and all(len(c[a]) == 2 for c in cells.values() for a in simulate_power.ARMS)
    gap = {}
    for scenario in simulate_power.SCENARIOS:
        diffs = []
        for rep in range(60):
            rows = analyze_v2.cluster_rows(simulate_power.draw(cells, scenario, random.Random(rep)), ["R_comp", "D2*"])
            assert len(rows["R_comp"]) == scenario[1]
            diffs.append(sum(a["s1_esc_mean"] - b["s1_esc_mean"] for a, b in zip(rows["R_comp"], rows["D2*"])) / scenario[1])
        gap[scenario] = sum(diffs) / len(diffs)
    for scenario, mean in gap.items():
        expected = 0.0 if scenario[2] == "no_quality_difference" else 0.0139
        assert abs(mean - expected) < 0.007, (scenario, mean)
