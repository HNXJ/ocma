"""Design, spending, bank check, qualification, seal, runner, analyzer and simulation of the v2 run.

No model calls: a ``claude`` command that a test does not fake raises, and the spending ledger lies in a temporary folder.
"""
from __future__ import annotations

import copy
import json
import math
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import types
from pathlib import Path

import pytest

from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing_v2 import (
    analyze_v2, bank_check, build_v2_seal, design, qualify_v2, router, run_v2, simulate_power, spending)
from cases.ocma2_routing_v2.build_v2_seal import EXTERNAL_FILES, MANIFEST_REL, PREREGISTRATION_REL, REPO_ROOT
from cases.ocma2_routing_v2.design import DESIGN
from cases.ocma2_routing_v2.spending import CAP_STOP, SpendingError, Stage

ENV = {"claude_cli": "0.0.0", "python": "3", "pytest": "9"}
ARMS = DESIGN["arms"]
CEILING = DESIGN["trial_ceiling_usd"]
BLOCK = len(ARMS) * len(DESIGN["seeds"])


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch) -> None:
    real_run = subprocess.run

    def run(cmd, *args, **kwargs):
        assert cmd[0] != "claude", "a test tried to make a paid call"
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(spending, "LEDGER_PATH", tmp_path / "state" / "spending.jsonl")


def _caps(monkeypatch, **stages: float) -> None:
    monkeypatch.setitem(DESIGN, "stage_caps_usd", {**DESIGN["stage_caps_usd"], **stages})
    monkeypatch.setitem(DESIGN, "total_cap_usd", max(DESIGN["total_cap_usd"], sum(DESIGN["stage_caps_usd"].values())))


# Design: one place, and the preregistration says the same.

def test_the_approved_design():
    assert (DESIGN["k_tasks"], ARMS, DESIGN["seeds"], DESIGN["primary_contrast"]) == (252, ["A2", "D2*"], [0, 1], "A2 vs D2*")
    assert (DESIGN["total_cap_usd"], DESIGN["stage_caps_usd"]) == (10.56, {"run": 7.36, "qualification": 3.0, "trial": 0.2})
    assert (DESIGN["model"], DESIGN["alpha_one_sided"]) == ("claude-haiku-5-5", 0.05)
    assert DESIGN["blinded_trial_audit"] is False
    assert DESIGN["strata"] == ["bugfix_redfirst", "drift_repair", "invariant_check"]
    assert list(DESIGN["regimes"]) == ["simple", "coupled", "deep"] and design.tasks_per_cell() == 28
    assert DESIGN["planted_defects"] == ["S1_critical", "S2_major", "S3_minor"]


def test_the_preregistration_is_a_marked_draft_with_the_table_of_the_design():
    text = (REPO_ROOT / PREREGISTRATION_REL).read_text(encoding="utf-8")
    assert re.search(r"^- \*\*Status:\*\* DRAFT, not sealed", text, re.M)
    assert design.table() in text
    assert set(design.MEANING) == set(DESIGN)


def _money(x: float) -> str:
    return f"{x:.2f}"


def test_the_figures_of_the_preregistration_are_those_of_the_archive_and_the_simulation():
    text = " ".join((REPO_ROOT / PREREGISTRATION_REL).read_text(encoding="utf-8").split())
    cells = simulate_power.load_cells()
    arms = {a: [r for c in cells.values() for r in c[a]] for a in ARMS}
    for arm, rs in arms.items():
        passes, cost = sum(r["l1_l2_pass"] for r in rs), sum(r["cost_usd"] for r in rs)
        escaped = sum(r["escaped_by_sev"]["S1_critical"] for r in rs)
        assert f"| `{arm}` | {passes}/216 | {escaped}/216 | {_money(cost)} |" in text
    block = sum(r["cost_usd"] for rs in arms.values() for r in rs) / len(cells)
    assert f"{_money(block * DESIGN['k_tasks'])} USD" in text and f"{block:.4f} USD" in text
    sim = json.loads((REPO_ROOT / simulate_power.OUT_REL).read_text(encoding="utf-8"))
    for row in sim["power"]:
        low, high = row["power_ci95_cp"]
        figures = (row["power_supported"], low, high, row["share_s1_bound_met"])
        assert "| {:.0%} | {:.0%} to {:.0%} | {:.0%} |".format(*figures) in text, row["truth"]
    for row in sim["error_rate"]:
        figures = (row["blocks"], row["share_supported"], *row["ci95_cp"])
        assert "| {} | {:.1%} | {:.1%} to {:.1%} |".format(*figures) in text, row["truth"]
    assert sim["repeat_correlation"] == simulate_power.repeat_correlation(cells)
    assert f"about {sim['repeat_correlation']['s1_diff']['icc']:.2f}" in text


def test_every_archived_trial_of_a_simple_task_passed():
    """In every arm of the archived run, not only in the two of this design."""
    path = REPO_ROOT / build_v2_seal.B6_RECEIPTS_REL
    simple = [r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines()) if r["regime"] == "simple"]
    assert len(simple) == 36 * 2 * 5 and all(r["l1_l2_pass"] for r in simple)


@pytest.mark.parametrize("change", [
    {"total_cap_usd": 10.5}, {"primary_contrast": "R_comp vs D2*"}, {"min_blocks": 253}, {"trial_ceiling_usd": 0.02},
    {"trial_ceiling_usd": 0.3}, {"seeds": [0, 0]}, {"k_tasks": 253}, {"strata": ["a", "a", "b"]}, {"strata": []},
    {"planted_defects": ["S2_major"]},
])
def test_a_design_that_contradicts_itself_is_refused(monkeypatch, change):
    design.check_design()
    for k, v in change.items():
        monkeypatch.setitem(DESIGN, k, v)
    with pytest.raises(ValueError, match="inconsistent design"):
        design.check_design()


def test_the_caps_and_counts_are_written_in_design_only():
    """No other module of the package repeats a figure that the owner may still change."""
    figures = re.compile(r"\b(252|10\.56|8\.15|2\.21|0\.12|0\.16|1008)\b")
    for path in Path(design.__file__).parent.glob("*.py"):
        if path.name not in ("design.py", Path(__file__).name, "test_ocma2_routing_v2.py"):
            assert not figures.findall(path.read_text(encoding="utf-8")), path.name


def test_design_matches_the_harness():
    stats = analyze_v2.stats_audit
    assert DESIGN["model"] == router._base.MODEL_SUBSTRATE and set(ARMS) <= set(router.COMPARATORS)
    assert (DESIGN["delta_p"], DESIGN["delta_s1"], DESIGN["min_e_ratio"]) == (
        stats.DEFAULT_PASS_NONINF_MARGIN, stats.DEFAULT_S1_SAFETY_MARGIN, stats._base.MIN_E_RATIO)
    earlier = json.loads((REPO_ROOT / "formations/ocma-adaptive-routing/B5_SEAL_MANIFEST.json").read_text(encoding="utf-8"))
    assert (DESIGN["delta_p"], DESIGN["delta_s1"]) == (earlier["delta_p"], earlier["delta_s1"])
    assert DESIGN["primary_contrast"] != earlier["primary_contrast"]  # chosen after the earlier run, on new tasks


def test_no_archived_trial_would_have_met_the_new_ceiling():
    """The repair step needs 0.05 USD left; the ceiling must not remove it from an arm."""
    budget = CEILING - DESIGN["overshoot_allowance_usd"]
    trials = [r for cell in simulate_power.load_cells().values() for arm in cell.values() for r in arm]
    assert len(trials) == 432 and max(r["cost_usd"] for r in trials) < budget / 2
    before_repair = max(
        sum(r["cost_ledger"][k] for k in ("exec_cost_usd", "audit_cost_usd", "escalation_cost_usd")) for r in trials)
    assert budget - before_repair > 0.05


def test_block_order_is_a_fixed_permutation_of_the_bank():
    ids = [f"X{i:03d}" for i in range(50)]
    order = design.block_order(ids, "bank")
    assert sorted(order) == ids and order != ids
    assert order == design.block_order(ids[::-1], "bank") != design.block_order(ids, "other bank")
    trials = design.block_trials("X001", "bank")
    assert sorted(trials) == sorted((a, s) for a in ARMS for s in DESIGN["seeds"])
    first = [design.block_trials(i, "bank")[0][0] for i in ids]
    assert set(first) == set(ARMS)


# Spending: one ledger, one process, caps that hold for bad and missing costs.

def _spend(stage: Stage, costs: list, ceiling: float = 0.1, workers: int = 1, size: int = 1) -> tuple[str | None, int]:
    """Spend on fake items whose reported cost is given; return why it stopped and how many ran."""
    ran = []
    blocks = [costs[i:i + size] for i in range(0, len(costs), size)]
    halted = stage.spend(blocks, ceiling, key=str, call=lambda c: {"cost": c}, cost=lambda r: (r["cost"], False),
                         record=ran.append, fault=lambda r: None, workers=workers)
    return halted, len(ran)


def test_the_ledger_path_does_not_depend_on_folder_or_environment(tmp_path):
    code = "from cases.ocma2_routing_v2 import spending; print(spending.LEDGER_PATH)"
    env = {"PYTHONPATH": str(REPO_ROOT)}
    found = {
        subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True, cwd=cwd,
                       env={**env, **extra}).stdout
        for cwd in (tmp_path, REPO_ROOT) for extra in ({}, {"HOME": str(tmp_path), "XDG_STATE_HOME": str(tmp_path)})
    }
    assert len(found) == 1 and str(tmp_path) not in found.pop()


def test_a_new_output_folder_does_not_reset_the_spending(tmp_path):
    with Stage("run", tmp_path / "a", create=True) as stage:
        _spend(stage, [0.1] * 10)
        assert stage.charged() == pytest.approx(1.0)
    with pytest.raises(SpendingError, match="already spends into"):
        Stage("run", tmp_path / "b")
    with Stage("run", tmp_path / "a") as stage:
        assert stage.charged() == pytest.approx(1.0)


def test_a_trial_run_may_be_repeated_in_a_new_folder_but_not_with_new_money(tmp_path):
    with Stage("trial", tmp_path / "a", create=True) as stage:
        _spend(stage, [0.1])
    with Stage("trial", tmp_path / "b") as stage:
        assert _spend(stage, [0.1] * 5) == (CAP_STOP, 1) and stage.charged() == pytest.approx(0.2)


def test_the_trial_cap_pays_for_two_trial_runs_at_archived_costs_and_not_for_a_third(tmp_path):
    """At the mean archived costs of the two arms, as the preregistration says."""
    trials = [{"A2": 0.0023, "D2*": 0.0113}[b[0][1]] for b in run_v2.trial_blocks()]
    for folder, expected in (("a", (None, 6)), ("b", (None, 6)), ("c", (CAP_STOP, 0))):
        with Stage("trial", tmp_path / folder, create=True) as stage:
            assert _spend(stage, trials, CEILING) == expected


def test_the_stages_share_one_ledger_with_their_own_caps(tmp_path, monkeypatch):
    with Stage("qualification", tmp_path / "q", create=True) as stage:
        assert _spend(stage, [0.1] * 100) == (CAP_STOP, 30)
        ledger_id = stage.ledger_id
    with Stage("trial", tmp_path / "t", ledger_id=ledger_id) as stage:
        assert _spend(stage, [0.1] * 100) == (CAP_STOP, 2)
        assert stage.charged("qualification") == pytest.approx(3.0)
    with Stage("run", tmp_path / "r", ledger_id=ledger_id) as stage:
        assert _spend(stage, [0.1] * 200, workers=10) == (CAP_STOP, 73)
        assert sum(map(stage.charged, DESIGN["stage_caps_usd"])) == pytest.approx(10.5)


def test_the_total_cap_holds_even_if_a_stage_went_over(tmp_path):
    with Stage("qualification", tmp_path / "q", create=True) as stage:
        assert _spend(stage, [5.0]) == ("5.0 cost 5.0000 USD, above its ceiling of 0.1", 1)
    with Stage("run", tmp_path / "r") as stage:
        assert _spend(stage, [0.1] * 200) == (CAP_STOP, 55)


def test_a_second_process_is_refused(tmp_path):
    code = (
        "import sys, pathlib\nfrom cases.ocma2_routing_v2 import spending\n"
        "spending.LEDGER_PATH = pathlib.Path(sys.argv[1])\n"
        "with spending.Stage('run', sys.argv[2]) as s: print(round(s.charged(), 6))\n"
    )
    script = tmp_path / "second.py"
    script.write_text(code, encoding="utf-8")

    def second() -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(script), str(spending.LEDGER_PATH), str(tmp_path / "a")],
                              capture_output=True, text=True, env={"PYTHONPATH": str(REPO_ROOT)})

    with Stage("run", tmp_path / "a", create=True) as stage:
        _spend(stage, [0.1])
        assert "another process is spending" in second().stderr
    assert second().stdout == "0.1\n"


def test_a_missing_or_exchanged_ledger_is_refused(tmp_path):
    with pytest.raises(SpendingError, match="no spending ledger"):
        Stage("run", tmp_path / "a")
    with Stage("qualification", tmp_path / "q", create=True) as stage:
        ledger_id = stage.ledger_id
    with pytest.raises(SpendingError, match="not run-other"):
        Stage("run", tmp_path / "a", ledger_id="run-other")
    spending.LEDGER_PATH.unlink()
    with pytest.raises(SpendingError, match="no spending ledger"):
        Stage("qualification", tmp_path / "q", ledger_id=ledger_id, create=True)
    with pytest.raises(RuntimeError, match="missing although a run may have used it"):
        Stage("qualification", tmp_path / "q", create=True)


@pytest.mark.parametrize("cost", [None, 0, 0.0, -1.0, math.nan, math.inf, -math.inf, "0.01", True])
def test_a_cost_that_cannot_be_true_is_charged_the_ceiling(tmp_path, cost):
    with Stage("run", tmp_path, create=True) as stage:
        halted, ran = _spend(stage, [cost, 0.01, cost, 0.01, cost, cost, cost, 0.01])
        assert (halted, ran) == ("3 unknown costs in a row", 7)
        assert stage.charged() == pytest.approx(5 * 0.1 + 2 * 0.01)


def test_a_call_above_its_ceiling_is_charged_in_full_and_halts(tmp_path):
    with Stage("run", tmp_path, create=True) as stage:
        halted, ran = _spend(stage, [0.05, 1.0, 0.05])
        assert "above its ceiling" in halted and ran == 2
        assert stage.charged() == pytest.approx(1.05)


def test_a_dead_process_leaves_its_reservation_charged(tmp_path):
    with Stage("run", tmp_path, create=True) as stage:
        stage.reserve("lost", 0.1)
    with Stage("run", tmp_path) as stage:
        assert (stage.charged(), stage.interrupted) == (pytest.approx(0.1), 1)


def test_calls_in_flight_never_exceed_the_cap(tmp_path, monkeypatch):
    """Every call may cost its ceiling: charged plus in flight stays within the cap at every moment."""
    _caps(monkeypatch, run=1.0)
    lock, flight, spent, peak = threading.Lock(), [0], [0.0], [0.0]

    def call(_item) -> dict:
        with lock:
            flight[0] += 1
            peak[0] = max(peak[0], spent[0] + flight[0] * 0.15)
        time.sleep(0.01)
        with lock:
            flight[0] -= 1
            spent[0] += 0.15
        return {"cost": 0.15}

    with Stage("run", tmp_path, create=True) as stage:
        halted = stage.spend([[i] for i in range(20)], 0.15, key=str, call=call, cost=lambda r: (r["cost"], False),
                             record=lambda r: None, fault=lambda r: None, workers=10)
        assert halted == CAP_STOP and stage.charged() == pytest.approx(0.9)  # 7 * 0.15 > 1.0
    assert 0.15 * 2 <= peak[0] <= 1.0


def test_cheap_calls_finish_although_all_ceilings_at_once_would_not_fit(tmp_path, monkeypatch):
    _caps(monkeypatch, run=0.4)
    with Stage("run", tmp_path, create=True) as stage:
        assert _spend(stage, [0.001] * 30, workers=10, size=3) == (None, 30)


def test_a_started_block_is_finished_and_no_other_is_started(tmp_path, monkeypatch):
    """Blocks of three at ceiling 0.1 under a cap of 1.0: a block starts only with 0.3 free, whatever it then costs."""
    _caps(monkeypatch, run=1.0)
    with Stage("run", tmp_path, create=True) as stage:
        assert _spend(stage, [0.09] * 30, workers=4, size=3) == (CAP_STOP, 9)  # after 0.81, 0.19 is too little


def test_an_error_in_the_runner_halts_instead_of_hanging(tmp_path):
    def broken(_rec) -> None:
        raise OSError("disk full")

    with Stage("run", tmp_path, create=True) as stage, pytest.raises(OSError, match="disk full"):
        stage.spend([[i] for i in range(20)], 0.1, key=str, call=lambda i: {"cost": 0.1}, cost=lambda r: (r["cost"], False),
                    record=broken, fault=lambda r: None, workers=4)


# Bank check.

@pytest.fixture(scope="module")
def earlier() -> list[tuple[str, dict]]:
    return bank_check.earlier_tasks()


def _bank_task(earlier, task_id: str) -> dict:
    return copy.deepcopy(next(t for _, t in earlier if t["task_id"] == task_id))


def _renamed(task: dict) -> dict:
    """The task with its functions, variables and files renamed throughout."""
    names = {"weighted_ratio": "blend", "clamp_int": "bound_whole", "lru": "recent", "xs": "items", "ws": "loads"}
    text = json.dumps(task)
    for name in sorted(set(re.findall(r"def ([a-z]\w+)", text)) | set(names)):
        text = re.sub(rf"\b{name}\b", names.get(name, f"{name}_renamed"), text)
    return {**json.loads(text), "task_id": "N001"}


def test_every_place_with_benchmark_tasks_is_compared(earlier):
    """A bank added to ``cases/`` later must be added to the list, or this fails."""
    known = {t["task_id"] for _, t in earlier}
    assert len(earlier) == 291
    for path in (REPO_ROOT / "cases").rglob("*"):
        rel = path.relative_to(REPO_ROOT).as_posix()
        if path.suffix not in (".py", ".json") or path.name.startswith("test_") or path.name == "tasks_v2_confirmatory.json":
            continue
        text = path.read_text(encoding="utf-8")
        ids = set(re.findall(r'"task_id": "([A-Z]+\d+\w*)"', text)) if '"prompt"' in text else set()
        assert ids <= known, (rel, sorted(ids - known)[:3])


@pytest.mark.parametrize("task_id", ["T001_bf_s_clamp_int", "T108_ic_d_pid_step", "P1_bugfix", "C01_bugfix_nan_guard",
                                     "H01_bugfix_divzero", "U01_bugfix_safe_div", "Q01_sp_mc_tx_ledger", "K08_simple_ring_buffer"])
def test_a_renamed_and_reworded_earlier_task_is_found(earlier, task_id):
    ids = {t["task_id"]: t for _, t in earlier}
    task = _bank_task(earlier, task_id if task_id in ids else next(i for i in ids if i.startswith(task_id[:4])))
    new = _renamed(task)
    rng = random.Random(0)
    new["prompt"] = " ".join(w if rng.random() < 0.7 else "also" for w in new["prompt"].split())
    found = bank_check.overlaps([new], earlier)["repeats"]
    assert task["task_id"] in {p["other"] for p in found}


def test_a_reused_prompt_id_or_test_file_is_found(earlier):
    fresh = {"task_id": "N001", "prompt": "Write a tide table reader.", "files": {}, "reference_patch": {}, "frozen_tests": {}}
    assert bank_check.overlaps([fresh], earlier)["repeats"] == []
    old = _bank_task(earlier, "T032_bf_d_lru_evict")
    for change in ({"task_id": old["task_id"]}, {"prompt": old["prompt"].upper()}, {"frozen_tests": old["frozen_tests"]}):
        found = bank_check.overlaps([{**fresh, **change}], earlier)["repeats"]
        assert old["task_id"] in {p["other"] for p in found}, change


def test_two_new_tasks_that_repeat_each_other_are_found(earlier):
    old = _bank_task(earlier, "T032_bf_d_lru_evict")
    found = bank_check.overlaps([old, _renamed(old)], [])["repeats"]
    assert [(p["task"], p["other"], p["bank"]) for p in found] == [("N001", old["task_id"], "this bank")]


def test_the_limits_separate_the_tasks_of_the_108_task_bank(earlier):
    """Known negative: independent tasks written for one bank are not called repeats."""
    tasks = [t for origin, t in earlier if origin.endswith("tasks_c5_confirmatory.json")]
    assert len(tasks) == 108 and bank_check.overlaps(tasks, [])["repeats"] == []


def test_the_old_bank_is_refused_as_the_new_one():
    bank = json.loads((REPO_ROOT / "cases/ocma2_routing/tasks_c5_confirmatory.json").read_text(encoding="utf-8"))
    problems = bank_check.check_bank(bank)["problems"]
    assert "108 tasks, the design has 252" in problems and sum("repeats" in p for p in problems) >= 108


def _shaped_task(i: int, stratum: str, regime: str) -> dict:
    n = {"simple": 1, "coupled": 2, "deep": 3}[regime]
    files = {f"src/m{j}.py": "def f(): ...\n" for j in range(n)}
    return {**{f: "x" for f in bank_check.FIELDS}, "task_id": f"N{i}", "stratum": stratum, "regime": regime, "files": files,
            "planted_defects": [{"id": s, "severity": s} for s in DESIGN["planted_defects"]]}


def _shape(tasks: list[dict]) -> str:
    return " | ".join(bank_check.shape_problems({"tasks": tasks, "tasks_sha256": design.canonical_sha256(tasks)}))


def test_shape_problems_are_named(monkeypatch):
    monkeypatch.setitem(DESIGN, "k_tasks", 9)
    tasks = [_shaped_task(i, s, r) for i, (s, r) in enumerate(
        (s, r) for s in DESIGN["strata"] for r in DESIGN["regimes"])]

    def changed(**change) -> str:
        return _shape([*tasks[:8], {**tasks[8], **change}])

    assert _shape(tasks) == ""
    assert "8 tasks" in _shape(tasks[:8]) and "not 1 task in each cell" in _shape(tasks[:8])
    for defects in ([], ["S3_minor"], ["S1_critical"] * 3, [*DESIGN["planted_defects"], "S3_minor"]):
        assert "planted defects" in changed(planted_defects=[{"id": "D", "severity": s} for s in defects] or [{"severity": "x"}])
    assert "no ['frozen_tests']" in changed(frozen_tests={})
    assert bank_check.shape_problems({"tasks": tasks, "tasks_sha256": "0"}) == ["tasks_sha256 does not match the tasks"]


def test_the_mix_of_the_tasks_is_the_registered_one():
    """Evenly spread over other names, or over fewer cells, is not enough."""
    grid = [(s, r) for s in DESIGN["strata"] for r in DESIGN["regimes"]] * design.tasks_per_cell()
    assert _shape([_shaped_task(i, s, r) for i, (s, r) in enumerate(grid)]) == ""
    for change in (lambda s, r: ("whatever", "simple"), lambda s, r: (f"new_{s}", r), lambda s, r: (s, "deep")):
        assert "in each cell" in _shape([_shaped_task(i, *change(s, r)) for i, (s, r) in enumerate(grid)])


def test_a_regime_is_a_property_of_the_task_not_a_free_label():
    assert set(bank_check.REGIME_SHAPES) == set(DESIGN["regimes"])
    for regime in DESIGN["regimes"]:
        task = _shaped_task(0, "drift_repair", regime)
        assert bank_check.regime_fits(task)
        assert not any(bank_check.regime_fits({**task, "regime": r}) for r in [*DESIGN["regimes"], "other"] if r != regime)
    simple = _shaped_task(0, "drift_repair", "simple")
    documented = {**simple, "files": {**simple["files"], "docs/api.md": "f"}}
    assert bank_check.regime_fits({**documented, "regime": "coupled"}) and not bank_check.regime_fits(documented)
    tested = {**simple, "files": {**simple["files"], "tests/test_m.py": "", "src/__init__.py": ""}}
    assert bank_check.regime_fits(tested)
    assert "not of regime" in _shape([{**simple, "regime": "deep"}])


def test_the_earlier_bank_has_the_registered_shape(monkeypatch):
    """The regimes and defects registered here describe all 108 tasks of the earlier confirmatory bank."""
    monkeypatch.setitem(DESIGN, "k_tasks", 108)
    bank = json.loads((REPO_ROOT / "cases/ocma2_routing/tasks_c5_confirmatory.json").read_text(encoding="utf-8"))
    assert bank_check.shape_problems(bank) == []


def test_the_new_bank_has_the_registered_shape_and_repeats_no_task():
    bank = bank_check.load_bank()
    assert bank_check.check_bank(bank)["problems"] == []
    assert all(t["task_id"].startswith("V2_") for t in bank["tasks"])


def test_a_task_whose_tests_do_no_work_is_found(earlier):
    good = _bank_task(earlier, "T001_bf_s_clamp_int")
    idle = {**good, "task_id": "idle", "stealth_mutant": good["reference_patch"]}
    assert bank_check.failed_oracles([good, idle], workers=2) == ["idle"]


def test_the_check_of_a_task_does_not_ask_the_router(earlier, monkeypatch):
    from cases.ocma2_routing import build_c5_bank as sealed

    asked = []

    def spy(prompt, *args, **kwargs):
        asked.append(prompt)
        return {"selected_branch": "A2"}

    monkeypatch.setattr(sealed, "select_initial_branch", spy)
    task = _bank_task(earlier, "T001_bf_s_clamp_int")
    assert sealed._qualify_one(task)["r_comp_branch"] == "A2" and len(asked) == 2  # known positive: the sealed check asks
    asked.clear()
    found = bank_check.oracle(task)
    assert found["pass"] and found["r_comp_branch"] is None and found["r_ast_branch"] is None and asked == []
    assert sealed.select_initial_branch is spy  # put back
    monkeypatch.setattr(sealed, "_qualify_one", lambda t: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        bank_check.oracle(task)
    assert sealed.select_initial_branch is spy


# Qualification: paid from the same ledger.

def _tasks(n: int) -> list[dict]:
    defects = [{"id": "D1", "severity": "S1_critical"}, {"id": "D2", "severity": "S2_major"}]
    return [{"task_id": f"X{i:03d}", "stratum": "bugfix", "regime": "deep", "planted_defects": defects, "prompt": f"p{i}",
             "files": {}, "reference_patch": {}, "frozen_tests": {}} for i in range(n)]


def _answer_batches(monkeypatch, reply) -> list[list[str]]:
    """Fake the qualification model: ``reply(ids)`` gives the JSON it prints, or raises."""
    asked = []

    def run(cmd, *args, **kwargs):
        ids = [t["task_id"] for t in json.loads(cmd[2].split("TASKS JSON:\n")[1])]
        asked.append(ids)
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(reply(ids)), stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setitem(DESIGN, "qualification_workers", 1)
    return asked


def _verdicts(ids: list[str], cost: object = 0.08, **change) -> dict:
    rows = [{"task_id": i, "oracle_satisfies_spec": True, "severity": "none", "defects": [], **change} for i in ids]
    return {"structured_output": {"results": rows}, "total_cost_usd": cost,
            "modelUsage": {DESIGN["qualification_model"]: {"inputTokens": 9}}}


def test_qualification_stops_at_its_cap_and_goes_on_from_there(tmp_path, monkeypatch):
    out = tmp_path / "q.json"
    asked = _answer_batches(monkeypatch, lambda ids: _verdicts(ids, cost=0.15))
    report = qualify_v2.qualify(_tasks(252), out)
    assert report["halted"] == CAP_STOP and report["charged_usd"] <= 3.0
    assert len(asked) == 19 and len(report["missing"]) == 252 - 228 and report["flagged"] == []
    again = qualify_v2.qualify(_tasks(252), out)  # a second call has no fresh money
    assert (len(asked), again["charged_usd"], again["halted"]) == (19, report["charged_usd"], CAP_STOP)


def test_qualification_charges_what_it_cannot_read(tmp_path, monkeypatch):
    def reply(ids):
        if "X000" in ids:
            raise subprocess.TimeoutExpired("claude", 180)
        return _verdicts(ids, cost=None if "X012" in ids else 0.05)

    asked = _answer_batches(monkeypatch, reply)
    report = qualify_v2.qualify(_tasks(36), tmp_path / "q.json")
    assert report["charged_usd"] == pytest.approx(2 * DESIGN["batch_ceiling_usd"] + 0.05)
    assert [b["cost_unknown"] for b in report["batches"]] == [True, True, False]
    assert report["missing"] == [f"X{i:03d}" for i in range(12)] and len(asked) == 3


def test_qualification_batches_are_cut_by_characters_and_keep_every_task_once():
    bank = bank_check.load_bank()["tasks"]
    cut = qualify_v2.batches(bank)
    assert [t for b in cut for t in b] == bank
    assert max(map(len, cut)) <= 12 and max(sum(map(qualify_v2.sent_chars, b)) for b in cut) <= 24000
    assert [len(b) for b in qualify_v2.batches(_tasks(30))] == [12, 12, 6]
    with pytest.raises(ValueError, match="X000 has"):
        qualify_v2.batches([{**_tasks(1)[0], "prompt": "x" * 24001}])


def test_what_counts_as_sent_is_what_the_sealed_prompt_sends(monkeypatch):
    bank, sent = bank_check.load_bank()["tasks"][:3], []
    monkeypatch.setattr(subprocess, "run", lambda cmd, *a, **k: sent.append(cmd[2]) or 1 / 0)
    qualify_v2.ask_batch(bank)
    assert [set(t) for t in json.loads(sent[0].split("TASKS JSON:\n")[1])] == [set(qualify_v2.SENT)] * 3


def test_a_paid_answer_without_all_verdicts_halts_and_keeps_those_it_gave(tmp_path, monkeypatch):
    def reply(ids):
        out = _verdicts(ids)
        del out["structured_output"]["results"][2:]
        return out

    asked = _answer_batches(monkeypatch, reply)
    report = qualify_v2.qualify(_tasks(36), tmp_path / "q.json")
    assert report["halted"] == "no usable verdict for 10 of 12 tasks" and len(asked) == 1
    assert sorted(report["per_task"]) == ["X000", "X001"]


def test_the_public_report_of_the_check_hides_the_home_folder(monkeypatch):
    monkeypatch.setattr(qualify_v2._base, "_qualify_batch",
                        lambda *a: {"results": [], "cost_usd": None, "raw_error": f"no file {Path.home()}/x"})
    assert qualify_v2.ask_batch(_tasks(1))["error"] == "no file ~/x"


@pytest.mark.parametrize("during", ["call", "before"])
def test_an_interrupt_stops_new_calls(tmp_path, during):
    calls, checks = [], []

    def before() -> None:
        checks.append(1)
        if during == "before" and len(checks) == 4:  # a check in progress must not hide the interrupt
            signal.pthread_kill(threading.main_thread().ident, signal.SIGINT)
            time.sleep(0.05)

    def call(item):
        calls.append(item)
        if during == "call" and item == 3:
            signal.pthread_kill(threading.main_thread().ident, signal.SIGINT)  # as Ctrl-C does
        time.sleep(0.05)
        return {"cost": 0.01}

    with Stage("run", tmp_path, create=True) as stage:
        with pytest.raises(KeyboardInterrupt):
            stage.spend([[i] for i in range(60)], 0.1, key=str, call=call, cost=lambda r: (r["cost"], False),
                        record=lambda r: None, fault=lambda r: None, workers=4, before=before)
    assert 3 <= len(calls) <= 16


def test_a_flagged_task_is_asked_again_only_after_it_changed(tmp_path, monkeypatch):
    out, tasks = tmp_path / "q.json", _tasks(12)
    asked = _answer_batches(monkeypatch, lambda ids: _verdicts(ids, severity="material"))
    assert len(qualify_v2.qualify(tasks, out)["flagged"]) == 12
    qualify_v2.qualify(tasks, out)
    assert len(asked) == 1
    tasks[3]["prompt"] = "clearer"
    asked2 = _answer_batches(monkeypatch, _verdicts)
    report = qualify_v2.qualify(tasks, out)
    assert asked2 == [["X003"]] and len(report["flagged"]) == 11 and report["missing"] == []


def test_verdicts_that_are_malformed_foreign_or_double_are_not_taken(tmp_path, monkeypatch):
    def reply(ids):
        out = _verdicts(ids)
        rows = out["structured_output"]["results"]
        rows[0]["severity"], rows[1]["task_id"], rows[2]["task_id"] = "fine", "Y", rows[3]["task_id"]
        return out

    _answer_batches(monkeypatch, reply)
    assert qualify_v2.qualify(_tasks(12), tmp_path / "q.json")["missing"] == ["X000", "X001", "X002", "X003"]


MAIN = DESIGN["qualification_model"]
WROTE = {"inputTokens": 9, "outputTokens": 900, "thinkingTokens": 50}


@pytest.mark.parametrize("usage", [
    {MAIN: WROTE},
    {f"{MAIN}-20261001": WROTE},
    {MAIN: {"inputTokens": 9}},  # alone: nothing else can have answered
    {MAIN: WROTE, "claude-helper": {"inputTokens": 90000, "outputTokens": 20}},
    {"claude-helper": {"outputTokens": 20}, MAIN: WROTE, "claude-other-helper": {"outputTokens": 0}},
])
def test_a_helper_model_beside_the_requested_one_is_recorded_and_accepted(tmp_path, monkeypatch, usage):
    asked = _answer_batches(monkeypatch, lambda ids: {**_verdicts(ids), "modelUsage": usage})
    report = qualify_v2.qualify(_tasks(24), tmp_path / "q.json")
    assert (report["halted"], report["missing"], len(asked)) == (None, [], 2)
    assert {m for b in report["batches"] for m, _ in b["models_served"]} == set(usage)


@pytest.mark.parametrize("usage", [
    {"claude-other": {}},
    {"claude-other": WROTE},
    {MAIN: {"outputTokens": 20}, "claude-other": WROTE},  # the other one wrote the answer
    {MAIN: WROTE, "claude-other": WROTE},
    {MAIN: WROTE, "claude-other": {**WROTE, "outputTokens": 500}, "claude-third": {**WROTE, "outputTokens": 500}},
    {MAIN: WROTE, "claude-other": {"inputTokens": 5}},  # not stated what it wrote
    {MAIN: {"inputTokens": 5}, "claude-other": {"outputTokens": 1}},
    {MAIN: WROTE, "claude-other": {"outputTokens": "20"}},
    {MAIN: WROTE, "claude-other": {"outputTokens": -1000}},
    {MAIN: WROTE, "claude-other": None},
    {},  # paid, and no model named
])
def test_qualification_halts_and_keeps_nothing_unless_the_requested_model_answered(tmp_path, monkeypatch, usage):
    out = tmp_path / "q.json"
    asked = _answer_batches(monkeypatch, lambda ids: {**_verdicts(ids), "modelUsage": usage})
    report = qualify_v2.qualify(_tasks(36), out)
    assert "model served" in report["halted"] and len(asked) == 1 and len(report["missing"]) == 36
    asked = _answer_batches(monkeypatch, _verdicts)
    assert qualify_v2.qualify(_tasks(36), out)["missing"] == [] and len(asked) == 3


def test_qualification_pays_nothing_before_the_free_checks_pass(monkeypatch, capsys):
    monkeypatch.setattr(qualify_v2, "qualify", lambda *a: pytest.fail("paid"))
    monkeypatch.setattr(qualify_v2, "load_bank", lambda: {"tasks": []})
    monkeypatch.setattr(qualify_v2, "failed_oracles", lambda tasks: [])
    monkeypatch.setattr(qualify_v2, "check_bank", lambda bank: {"problems": ["repeats"]})
    assert qualify_v2.main(["--spend"]) == 1
    monkeypatch.setattr(qualify_v2, "check_bank", lambda bank: {"problems": []})
    assert qualify_v2.main([]) == 0


# Seal. Every fault is planted in a copy, with a stand-in bank.

def _git(root: Path) -> list[str]:
    return ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com"]


@pytest.fixture
def sealable(tmp_path, monkeypatch) -> Path:
    """A copy of the package as it must be before sealing: tasks written and checked, preregistration final."""
    monkeypatch.setattr(build_v2_seal, "environment", lambda: ENV)
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)
    monkeypatch.setattr(bank_check, "check_bank", lambda bank: {"problems": []})
    monkeypatch.delenv("PYTHONPATH", raising=False)
    root = tmp_path / "copy"
    for folder in build_v2_seal.SEALED_FOLDERS:
        shutil.copytree(REPO_ROOT / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
    for rel in EXTERNAL_FILES:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO_ROOT / rel, root / rel)
    prereg = root / PREREGISTRATION_REL
    prereg.write_text(prereg.read_text(encoding="utf-8").replace("DRAFT", "FINAL"), encoding="utf-8")
    tasks = _tasks(3)
    (root / bank_check.BANK_REL).write_text(json.dumps({"tasks": tasks, "tasks_sha256": "s"}), encoding="utf-8")
    clean = {"oracle_satisfies_spec": True, "severity": "none", "defects": []}
    report = {"ledger_id": "run-1", "per_task": {
        t["task_id"]: {"task_sha256": design.canonical_sha256(t), **clean} for t in tasks}}
    (root / qualify_v2.REPORT_REL).write_text(json.dumps(report), encoding="utf-8")
    subprocess.run([*_git(root), "init", "-q"], check=True)
    subprocess.run([*_git(root), "add", "."], check=True)
    return root


@pytest.fixture
def sealed_copy(sealable) -> Path:
    build_v2_seal.build_manifest(sealable)
    subprocess.run([*_git(sealable), "add", "."], check=True)
    subprocess.run([*_git(sealable), "commit", "-q", "-m", "seal"], check=True)
    return sealable


def _head(root: Path) -> str:
    return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def test_this_package_is_not_sealed_and_says_what_is_missing():
    """Holds until the tasks are checked and the preregistration is final; the seal then replaces it."""
    assert not (REPO_ROOT / MANIFEST_REL).exists() and not build_v2_seal.verify()["verified"]
    reasons = " ".join(build_v2_seal.unready())
    assert "the preregistration is a draft" in reasons and "not been checked by the qualification model" in reasons
    with pytest.raises(RuntimeError, match="not ready to seal"):
        build_v2_seal.build_manifest()


def test_seal_needs_a_final_preregistration_and_checked_tasks(sealable, monkeypatch):
    assert build_v2_seal.unready(sealable) == []
    report, prereg = sealable / qualify_v2.REPORT_REL, sealable / PREREGISTRATION_REL
    text = report.read_text(encoding="utf-8")
    report.write_text(text.replace('"none"', '"material"', 1), encoding="utf-8")
    assert build_v2_seal.unready(sealable) == ["qualification flagged: ['X000']"]
    bank = sealable / bank_check.BANK_REL
    report.write_text(text, encoding="utf-8")
    bank.write_text(bank.read_text(encoding="utf-8").replace('"p1"', '"changed"'), encoding="utf-8")
    assert build_v2_seal.unready(sealable) == ["qualification missing: ['X001']"]
    report.unlink()
    prereg.write_text(prereg.read_text(encoding="utf-8").replace("FINAL", "DRAFT"), encoding="utf-8")
    monkeypatch.setattr(bank_check, "check_bank", lambda b: {"problems": ["repeats"]})
    assert len(build_v2_seal.unready(sealable)) == 3


def test_seal_lists_every_tracked_file_and_the_external_ones(sealed_copy):
    files = json.loads((sealed_copy / MANIFEST_REL).read_text(encoding="utf-8"))["files"]
    assert set(files) == build_v2_seal.tracked_files(sealed_copy) | set(EXTERNAL_FILES)
    assert MANIFEST_REL not in files
    res = build_v2_seal.verify(sealed_copy)
    assert res["verified"] and res["checked_count"] == len(files)


@pytest.mark.parametrize("rel", [
    "cases/ocma2_routing/analyze_b6.py", "cases/ocma2_routing_v2/router.py", bank_check.BANK_REL, qualify_v2.REPORT_REL,
    "cases/ocma1_eval/fixtures.py", "cases/ocma1_eval/analyze.py", "tools/expenditure_guard.py",
    "formations/ocma-adaptive-routing/B5_SEAL_MANIFEST.json",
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
    "cases/__init__.py", "cases/ocma1_eval/__init__.py", "cases/ocma2_routing.py", "cases/other/__init__.py",
    "json.py", "conftest.py", "json/__init__.py", "random.so", "statistics.pyc", "tools/__init__.py", "tools.py",
    "tools/expenditure_guard/__init__.py",
])
def test_seal_fails_on_an_extra_file_that_could_be_imported(sealed_copy, rel):
    (sealed_copy / rel).parent.mkdir(exist_ok=True)
    (sealed_copy / rel).write_text("", encoding="utf-8")
    res = build_v2_seal.verify(sealed_copy)
    assert (res["verified"], res["extra"]) == (False, [rel])


def test_seal_fails_on_a_link_to_a_folder(sealed_copy, tmp_path):
    (tmp_path / "elsewhere").mkdir()
    (sealed_copy / "cases/ocma2_routing_v2/linked").symlink_to(tmp_path / "elsewhere")
    assert build_v2_seal.verify(sealed_copy)["extra"] == ["cases/ocma2_routing_v2/linked"]


def test_files_that_nothing_imports_do_not_break_the_seal(sealed_copy):
    for rel in ("notes.md", "cases/README.md", "tools/other.py", "cases/another/data.json"):
        (sealed_copy / rel).parent.mkdir(exist_ok=True)
        (sealed_copy / rel).write_text("", encoding="utf-8")
    assert build_v2_seal.verify(sealed_copy)["verified"]


def test_nothing_importable_lies_beside_the_package_now():
    assert build_v2_seal.importable() <= build_v2_seal.tracked_files() | set(EXTERNAL_FILES)


@pytest.mark.parametrize("rel", ["cases/ocma2_routing_v2/run_v2.py", "cases/ocma1_eval/runner.py"])
def test_seal_fails_when_a_file_is_dropped_from_the_manifest(sealed_copy, rel):
    path = sealed_copy / MANIFEST_REL
    manifest = json.loads(path.read_text(encoding="utf-8"))
    del manifest["files"][rel]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert build_v2_seal.verify(sealed_copy)["extra"] == [rel]


@pytest.mark.parametrize("rel, message", [("cases/ocma2_routing_v2/draft.py", "draft.py"), ("json.py", "importable")])
def test_seal_is_not_built_over_untracked_or_stray_files(sealed_copy, rel, message):
    (sealed_copy / rel).write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError, match=message):
        build_v2_seal.build_manifest(sealed_copy)


def test_runner_refuses_an_unsealed_package(sealed_copy, monkeypatch):
    seal = _head(sealed_copy)
    stamp = run_v2.run_stamp(seal, "run", sealed_copy)
    assert (stamp["sealed_sha"], stamp["ledger_id"], stamp["stage"]) == (seal, "run-1", "run")
    with pytest.raises(RuntimeError, match="not the one in commit"):
        run_v2.run_stamp("0" * 40, "run", sealed_copy)
    monkeypatch.setenv("PYTHONPATH", "/elsewhere")
    with pytest.raises(RuntimeError, match="PYTHONPATH"):
        run_v2.run_stamp(seal, "run", sealed_copy)
    monkeypatch.delenv("PYTHONPATH")
    stray = types.ModuleType("stray")
    stray.__file__ = str(sealed_copy / "evidence" / "stray.py")
    monkeypatch.setitem(sys.modules, "stray", stray)
    with pytest.raises(RuntimeError, match="evidence/stray.py"):
        run_v2.run_stamp(seal, "run", sealed_copy)
    monkeypatch.delitem(sys.modules, "stray")
    monkeypatch.setattr(run_v2, "environment", lambda: {**ENV, "claude_cli": "0.0.1"})
    with pytest.raises(RuntimeError, match="differs from the sealed"):
        run_v2.run_stamp(seal, "run", sealed_copy)
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)
    path = sealed_copy / MANIFEST_REL
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8"))), encoding="utf-8")
    with pytest.raises(RuntimeError, match="not the one in commit"):
        run_v2.run_stamp(seal, "run", sealed_copy)
    (sealed_copy / "cases/ocma2_routing_v2/router.py").write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError, match="does not verify"):
        run_v2.run_stamp(seal, "run", sealed_copy)


# Runner.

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
def stamp(tmp_path) -> dict:
    """The stamp of a run whose ledger was opened by the qualification."""
    with Stage("qualification", tmp_path / "q", create=True) as stage:
        return {"sealed_sha": "abc", "manifest_sha256": "m", "environment": ENV, "model_requested": DESIGN["model"],
                "ledger_id": stage.ledger_id, "stage": "run"}


@pytest.fixture
def fake_trials(monkeypatch):
    """Replace the trial with ``handler(task, arm, seed)``, name the right model and pin the environment."""
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)

    def install(handler, model: str | None = DESIGN["model"]) -> None:
        def trial(task, arm, seed, max_budget_usd):
            run_v2.MODELS_SERVED.get().extend([(model, 5)] if model else [])
            return handler(task, arm, seed)

        monkeypatch.setattr(run_v2._base, "run_single_trial", trial)

    return install


def _run(out_dir: Path, n: int, stamp: dict, monkeypatch, workers: int = 1, **kwargs) -> dict:
    monkeypatch.setitem(DESIGN, "workers", workers)
    return run_v2.run_campaign(out_dir, run_v2.run_blocks(_tasks(n), "bank"), stamp, **kwargs)


def test_runner_completes_the_grid_and_resumes(tmp_path, fake_trials, stamp, monkeypatch):
    calls = []
    fake_trials(lambda t, a, s: calls.append((t["task_id"], a, s)) or _receipt(t, a, s))
    dry = _run(tmp_path / "r", 4, stamp, monkeypatch, dry_run=True)
    assert (dry["pending"], calls, (tmp_path / "r").exists()) == (4 * BLOCK, [], False)
    res = _run(tmp_path / "r", 2, stamp, monkeypatch, workers=3)
    assert (res["completed_count"], res["total_expected"], res["halted"]) == (2 * BLOCK, 2 * BLOCK, None)
    res = _run(tmp_path / "r", 4, stamp, monkeypatch, workers=3)
    assert res["completed_count"] == 4 * BLOCK and len(calls) == len(set(calls)) == 4 * BLOCK
    assert res["charged_usd"] == pytest.approx(4 * BLOCK * 0.01)
    receipts = run_v2.read_receipts(tmp_path / "r")
    assert len(receipts) == 4 * BLOCK and all({k: r[k] for k in stamp} == stamp for r in receipts)
    with pytest.raises(RuntimeError, match="another seal"):
        _run(tmp_path / "r", 2, {**stamp, "sealed_sha": "other"}, monkeypatch)
    with pytest.raises(SpendingError, match="already spends into"):
        _run(tmp_path / "again", 2, stamp, monkeypatch)
    (tmp_path / "r" / "analysis.json").write_text("{}", encoding="utf-8")
    with pytest.raises(RuntimeError, match="has been analyzed"):
        _run(tmp_path / "r", 6, stamp, monkeypatch)


def test_runner_follows_the_sealed_order_one_trial_of_a_task_at_a_time(tmp_path, fake_trials, stamp, monkeypatch):
    started, active, clash = [], set(), []
    lock = threading.Lock()

    def handler(t, a, s):
        with lock:
            clash.extend(active & {t["task_id"]})
            active.add(t["task_id"])
            if t["task_id"] not in started:
                started.append(t["task_id"])
        time.sleep(0.002)
        with lock:
            active.discard(t["task_id"])
        return _receipt(t, a, s)

    fake_trials(handler)
    _run(tmp_path / "r", 12, stamp, monkeypatch)
    order = design.block_order([t["task_id"] for t in _tasks(12)], "bank")
    assert started == order and clash == []
    monkeypatch.setattr(spending, "LEDGER_PATH", tmp_path / "other" / "ledger.jsonl")
    with Stage("qualification", tmp_path / "q", create=True) as stage:
        stamp = {**stamp, "ledger_id": stage.ledger_id}
    started.clear()
    _run(tmp_path / "r2", 12, stamp, monkeypatch, workers=4)
    assert clash == [] and sorted(started) == sorted(order)


def test_a_run_stopped_by_the_cap_ends_on_whole_blocks(tmp_path, fake_trials, stamp, monkeypatch):
    """The stop depends only on what earlier blocks cost, and every block that started is complete."""
    _caps(monkeypatch, run=2.0)
    rng = random.Random(3)
    fake_trials(lambda t, a, s: _receipt(t, a, s, cost=rng.uniform(0.005, 0.03)))
    res = _run(tmp_path / "r", 60, stamp, monkeypatch, workers=5)
    receipts, ids = run_v2.read_receipts(tmp_path / "r"), [t["task_id"] for t in _tasks(60)]
    kept, outside = analyze_v2.complete_blocks(receipts, ids, "bank")
    assert res["halted"] == CAP_STOP and 0 < len(kept) < 60 and outside == 0
    assert res["charged_usd"] <= 2.0 and res["free_usd"] < design.block_reserve_usd()
    spent = {t: sum(r["cost_usd"] for r in receipts if r["task_id"] == t) for t in kept}
    before_last = 2.0 - sum(spent.values()) + spent[kept[-1]]
    assert before_last + 1e-6 >= design.block_reserve_usd()
    again = _run(tmp_path / "r", 60, stamp, monkeypatch)  # resuming does not add a block
    assert (again["completed_count"], again["halted"]) == (res["completed_count"], CAP_STOP)


def test_runner_writes_a_failed_receipt_for_an_exception(tmp_path, fake_trials, stamp, monkeypatch):
    def handler(t, a, s):
        if (a, s) == ("D2*", 0):
            raise OSError(f"{Path.home()}/x is gone")
        return _receipt(t, a, s)

    fake_trials(handler)
    res = _run(tmp_path / "r", 1, stamp, monkeypatch)
    failed = [r for r in run_v2.read_receipts(tmp_path / "r") if r.get("error")]
    assert res["completed_count"] == BLOCK and len(failed) == 1
    assert failed[0]["l1_l2_pass"] is False and failed[0]["escaped_defect_ids"] == ["D1", "D2"]
    assert failed[0]["cost_usd"] == failed[0]["cost_ledger"]["cost_unknown_usd"] == CEILING
    assert failed[0]["error"] == "OSError: ~/x is gone"


@pytest.mark.parametrize("cost, unknown", [(0.1, 0.07), (0.0, 0.0), (math.nan, 0.0), (-1.0, 0.0)])
def test_a_trial_of_unknown_cost_is_charged_its_whole_ceiling(tmp_path, fake_trials, stamp, monkeypatch, cost, unknown):
    fake_trials(lambda t, a, s: _receipt(t, a, s, cost=cost, unknown=unknown))
    res = _run(tmp_path / "r", 4, stamp, monkeypatch)
    assert res["completed_count"] == 3 and res["halted"] == "3 unknown costs in a row"
    assert res["charged_usd"] == pytest.approx(3 * CEILING)
    observed = cost - unknown if cost > 0 else 0.0
    for r in run_v2.read_receipts(tmp_path / "r"):
        assert r["cost_usd"] == r["cost_ledger"]["total_cost_usd"] == CEILING
        assert r["cost_ledger"]["cost_unknown_usd"] == pytest.approx(CEILING - observed)


def test_a_trial_above_its_ceiling_halts_the_run(tmp_path, fake_trials, stamp, monkeypatch):
    fake_trials(lambda t, a, s: _receipt(t, a, s, cost=1.0))
    res = _run(tmp_path / "r", 4, stamp, monkeypatch)
    assert (res["completed_count"], res["charged_usd"]) == (1, 1.0) and "above its ceiling" in res["halted"]


def test_the_cli_gets_less_than_the_ceiling(monkeypatch, stamp):
    budgets = []
    monkeypatch.setattr(run_v2._base, "run_single_trial",
                        lambda t, a, s, max_budget_usd: budgets.append(max_budget_usd) or _receipt(t, a, s))
    run_v2.run_trial(_tasks(1)[0], "A2", 0, stamp)
    assert budgets == [pytest.approx(CEILING - DESIGN["overshoot_allowance_usd"])]


def test_runner_stops_when_the_environment_changes(tmp_path, fake_trials, stamp, monkeypatch):
    def handler(t, a, s):
        monkeypatch.setattr(run_v2, "environment", lambda: {**ENV, "claude_cli": "9"})
        return _receipt(t, a, s)

    fake_trials(handler)
    res = _run(tmp_path / "r", 4, stamp, monkeypatch)
    assert (res["completed_count"], res["halted"]) == (1, "environment changed")


@pytest.mark.parametrize("model", ["claude-other-1", None])
def test_a_run_answered_by_another_or_an_unnamed_model_is_not_resumed(tmp_path, fake_trials, stamp, monkeypatch, model):
    """The analyzer refuses such receipts, so every further trial would be paid for nothing."""
    fake_trials(lambda t, a, s: _receipt(t, a, s), model=model)
    assert "model served" in _run(tmp_path / "r", 4, stamp, monkeypatch)["halted"]
    fake_trials(lambda t, a, s: pytest.fail("paid"))
    for dry_run in (True, False):
        with pytest.raises(RuntimeError, match="this run is over: model served"):
            _run(tmp_path / "r", 4, stamp, monkeypatch, dry_run=dry_run)


def _trial_receipts(stamp: dict) -> list[dict]:
    return [{**_receipt(*block[0]), **stamp, "stage": "trial", "models_served": [DESIGN["model"]]}
            for block in run_v2.trial_blocks()]


@pytest.mark.parametrize("fault, message", [
    (lambda rs: rs.clear(), "6 of 6 trials"),
    (lambda rs: rs.pop(), "1 of 6 trials"),
    (lambda rs: rs[2].update(manifest_sha256="other"), "another seal"),
    (lambda rs: rs[2].update(stage="run"), "another seal"),
    (lambda rs: rs[2].update(models_served=["claude-other-1"]), "model served"),
    (lambda rs: rs[2]["cost_ledger"].update(cost_unknown_usd=0.01), "unknown cost"),
    (lambda rs: rs[2].update(cost_usd=CEILING + 0.01), "above its ceiling"),
])
def test_the_run_needs_a_trial_run_that_went_well(stamp, fault, message):
    receipts = _trial_receipts(stamp)
    assert run_v2.trial_problems(receipts, stamp) == []
    fault(receipts)
    assert message in " ".join(run_v2.trial_problems(receipts, stamp))


def test_the_runner_asks_for_the_trial_run_before_it_starts(tmp_path, monkeypatch, stamp, capsys):
    monkeypatch.setattr(run_v2, "run_stamp", lambda commit, stage: {**stamp, "stage": stage})
    monkeypatch.setattr(run_v2, "load_bank", lambda: {"tasks": _tasks(2), "tasks_sha256": "bank"})
    monkeypatch.setattr(run_v2, "run_campaign", lambda *a, **k: {"completed_count": 1, "total_expected": 1})
    args = ["--seal-commit", "abc", "--out-dir", str(tmp_path / "r"), "--stage"]
    assert run_v2.main([*args, "trial"]) == 0
    with pytest.raises(SystemExit):
        run_v2.main([*args, "run"])
    with pytest.raises(RuntimeError, match="the trial run does not allow the run"):
        run_v2.main([*args, "run", "--trial-dir", str(tmp_path / "t")])
    (tmp_path / "t").mkdir()
    (tmp_path / "t" / "receipts.jsonl").write_text("\n".join(map(json.dumps, _trial_receipts(stamp))), encoding="utf-8")
    assert run_v2.main([*args, "run", "--trial-dir", str(tmp_path / "t")]) == 0


def test_runner_charges_an_interrupted_trial_and_runs_it_again(tmp_path, fake_trials, stamp, monkeypatch):
    with Stage("run", tmp_path / "r") as stage:
        stage.reserve("X000/A2/0", CEILING)
    fake_trials(lambda t, a, s: _receipt(t, a, s))
    dry = _run(tmp_path / "r", 1, stamp, monkeypatch, dry_run=True)
    assert (dry["interrupted_trials"], dry["charged_usd"], dry["pending"]) == (1, CEILING, BLOCK)
    res = _run(tmp_path / "r", 1, stamp, monkeypatch)
    assert (res["completed_count"], res["charged_usd"]) == (BLOCK, pytest.approx(CEILING + BLOCK * 0.01))


def _torn(folder: Path, keep: int) -> tuple[bytes, bytes]:
    """Cut the last receipt after ``keep`` bytes (from the end if negative), as a dying process leaves it."""
    path = folder / "receipts.jsonl"
    *lines, last = path.read_bytes().splitlines(keepends=True)
    path.write_bytes(b"".join(lines) + last[:keep])
    return b"".join(lines), last


@pytest.mark.parametrize("keep", [1, 40, -2])
def test_a_truncated_last_receipt_is_an_interrupted_trial(tmp_path, fake_trials, stamp, monkeypatch, keep):
    out, path = tmp_path / "r", tmp_path / "r" / "receipts.jsonl"
    fake_trials(lambda t, a, s: _receipt(t, a, s))
    _run(out, 2, stamp, monkeypatch)
    whole, last = _torn(out, keep)
    before = path.read_bytes()
    assert len(run_v2.read_receipts(out)) == 2 * BLOCK - 1
    assert _run(out, 2, stamp, monkeypatch, dry_run=True)["pending"] == 1 and path.read_bytes() == before
    assert _run(out, 2, stamp, monkeypatch)["completed_count"] == 2 * BLOCK
    receipts = run_v2.read_receipts(out)
    assert len({(r["task_id"], r["arm"], r["seed"]) for r in receipts}) == len(receipts) == 2 * BLOCK
    assert path.read_bytes().startswith(whole) and path.read_bytes().endswith(b"}\n")
    assert (out / "receipts_truncated.txt").read_bytes() == last[:keep] + b"\n"


def test_a_whole_last_receipt_without_its_line_end_counts(tmp_path, fake_trials, stamp, monkeypatch):
    out = tmp_path / "r"
    fake_trials(lambda t, a, s: _receipt(t, a, s))
    _run(out, 1, stamp, monkeypatch)
    _torn(out, -1)
    assert len(run_v2.read_receipts(out)) == BLOCK
    assert _run(out, 2, stamp, monkeypatch)["completed_count"] == len(run_v2.read_receipts(out)) == 2 * BLOCK
    assert not (out / "receipts_truncated.txt").exists()


def test_an_unreadable_receipt_that_is_not_the_rest_of_a_dead_process_is_refused(tmp_path):
    path = tmp_path / "receipts.jsonl"
    for content in ('{"a": 1}\n{"a": \n{"a": 2}\n', '{"a": 1}\n{"a": \n'):
        path.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError):
            run_v2.read_receipts(tmp_path)
    assert run_v2.read_receipts(tmp_path / "none") == []


def test_receipts_are_read_only_while_no_other_runner_writes(tmp_path, fake_trials, stamp, monkeypatch):
    fake_trials(lambda t, a, s: _receipt(t, a, s))
    _run(tmp_path / "r", 1, stamp, monkeypatch)
    monkeypatch.setattr(run_v2, "read_receipts", lambda out_dir: pytest.fail("read without the lock"))
    with Stage("run", tmp_path / "r"), pytest.raises(SpendingError, match="another process is spending"):
        _run(tmp_path / "r", 1, stamp, monkeypatch)


def test_the_trial_run_starts_only_what_its_cap_can_pay(tmp_path, fake_trials, stamp, monkeypatch):
    stamp, blocks = {**stamp, "stage": "trial"}, run_v2.trial_blocks()
    monkeypatch.setitem(DESIGN, "workers", 10)
    assert len(blocks) == 6 and all(len(b) == 1 for b in blocks)
    fake_trials(lambda t, a, s: _receipt(t, a, s, cost=0.008))
    res = run_v2.run_campaign(tmp_path / "t", blocks, stamp)
    assert (res["completed_count"], res["halted"]) == (6, None) and res["charged_usd"] <= 0.2


@pytest.mark.parametrize("usage, cost, halted", [
    ({f"{DESIGN['model']}-20261001": {"inputTokens": 5}}, 0.001, None),
    ({"claude-other-1": {"inputTokens": 5}}, 0.001, "model served: ['claude-other-1']"),
    ({DESIGN["model"]: {"outputTokens": 900}, "claude-helper": {"outputTokens": 1}}, 0.001,
     f"model served: ['{DESIGN['model']}', 'claude-helper']"),  # no helper in the run
    ({}, 0.001, "model served: ['(not reported)']"),
])
def test_a_trial_runs_end_to_end_and_the_served_model_is_checked(tmp_path, monkeypatch, stamp, usage, cost, halted):
    """The real trial code on a calibration task, with a fake claude that creates a file and names its model."""
    monkeypatch.setattr(run_v2, "environment", lambda: ENV)
    real_run, folders = subprocess.run, set()

    def run(cmd, *args, **kwargs):
        if cmd[0] != "claude":
            return real_run(cmd, *args, **kwargs)
        folders.add(kwargs["cwd"])
        (Path(kwargs["cwd"]) / "src" / "made.py").write_text("NEW = 1\n", encoding="utf-8")
        out = {"result": "done", "total_cost_usd": cost, "modelUsage": usage}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setitem(DESIGN, "workers", 1)
    blocks = [b for b in run_v2.trial_blocks() if b[0][1] == "A2"][:2]
    res = run_v2.run_campaign(tmp_path / "t", blocks, {**stamp, "stage": "trial"})
    receipts = run_v2.read_receipts(tmp_path / "t")
    assert all("NEW = 1" in r["git_diff"] for r in receipts)
    assert (res["halted"], len(receipts)) == (halted, 1 if halted else 2)
    for folder in folders:
        assert re.fullmatch(r"w_\w+/repo", "/".join(Path(folder).parts[-2:])), folder


def test_folder_names_tell_nothing_about_the_trial(monkeypatch, stamp):
    seen = []

    def stop(task, dest):
        seen.append(dest.parent.name)
        raise RuntimeError

    monkeypatch.setattr(run_v2._base, "materialize_task_repo", stop)
    for arm in ARMS:
        run_v2.run_trial({**_tasks(1)[0], "task_id": "Xsecret"}, arm, 1, stamp)
    assert len(seen) == len(ARMS)
    for name in seen:
        assert re.fullmatch(r"w_[a-z0-9_]{8}", name)


def test_trial_tasks_are_calibration_tasks_and_go_through_every_arm(earlier):
    by_id = {t["task_id"]: t for t in FRESH_CALIBRATION_TASKS}
    assert {by_id[i]["prompt"] for i in run_v2.TRIAL_TASK_IDS} <= {t["prompt"] for _, t in earlier}  # so not in the bank
    assert [(b[0][0]["task_id"], b[0][1]) for b in run_v2.trial_blocks()] == [
        (i, arm) for i in run_v2.TRIAL_TASK_IDS for arm in ARMS]


# Analyzer, on synthetic receipts.

RUN_STAMP = {"sealed_sha": "abc", "manifest_sha256": "m", "environment": ENV, "model_requested": DESIGN["model"],
             "ledger_id": "run-1", "stage": "run"}


@pytest.fixture
def small_floor(monkeypatch):
    monkeypatch.setitem(DESIGN, "min_blocks", 10)


def _grid(n: int = 20, **by_arm: dict) -> list[dict]:
    return [
        {**_receipt(t, arm, s, **by_arm.get(arm, {})), **RUN_STAMP, "models_served": [DESIGN["model"]]}
        for t in _tasks(n) for arm in ARMS for s in DESIGN["seeds"]
    ]


def _summary(receipts: list[dict], halted: str | None = None, free: float = 1.0) -> dict:
    return {"halted": halted, "free_usd": free, "completed_count": len(receipts)}


def _analyze(receipts: list[dict], n: int = 20, summary: dict | None = None) -> dict:
    return analyze_v2.analyze(receipts, [t["task_id"] for t in _tasks(n)], "bank", summary or _summary(receipts), "m", ENV,
                              n_boot=200, n_perm=200)


def test_analyzer_pairs_by_task_and_reports_the_design(small_floor):
    receipts = _grid(**{"D2*": {"cost": 0.03}})
    for r in receipts:
        if r["arm"] == "A2" and r["task_id"] == "X003" and r["seed"] == 1:
            r.update(l1_l2_pass=False)
    res = _analyze(receipts[::-1])  # the order in which trials finish does not matter
    primary = res["primary"]
    assert primary["pair"] == DESIGN["primary_contrast"] and primary["k_clusters"] == res["blocks_analyzed"] == 20
    assert primary["pass_diff"] == -0.025 and math.isclose(primary["e_ratio"], 3 * 0.975)
    assert res["arm_summary"]["A2"]["strict_passes"] == 39
    assert res["reasons_for_no_verdict"] == [] and res["verdict"] == primary["verdict"] != analyze_v2.NO_VERDICT
    assert res == _analyze(receipts)


def test_the_contrast_and_constants_come_from_the_design(small_floor, monkeypatch):
    monkeypatch.setitem(DESIGN, "primary_contrast", "D2* vs A2")
    assert _analyze(_grid())["primary"]["pair"] == "D2* vs A2"
    monkeypatch.setitem(DESIGN, "min_e_ratio", 1.0)
    with pytest.raises(ValueError, match="not with those of the design"):
        _analyze(_grid())


@pytest.mark.parametrize("a2_fails, d2_fails, verdict, warning", [
    ((), (), "SUPPORTED", True),
    (range(0, 40), (), "FALSIFIED_QUALITY", False),
    ((), range(0, 40), "SUPPORTED", True),
    (range(0, 6), (), "INCONCLUSIVE", False),
])
def test_the_verdict_can_go_either_way_and_the_sealed_warning_only_repeats_it(a2_fails, d2_fails, verdict, warning):
    """In this contrast A2 is the arm under test, so the assay-sensitivity warning says that A2 is within the margins."""
    n = DESIGN["min_blocks"]
    receipts = _grid(n, **{"D2*": {"cost": 0.05}})
    for r in receipts:
        if int(r["task_id"][1:]) in {"A2": a2_fails, "D2*": d2_fails}[r["arm"]]:
            r.update({k: v for k, v in _receipt(_tasks(n)[0], r["arm"], 0, passed=False).items()
                      if k in ("l1_l2_pass", "escaped_defect_ids", "escaped_by_sev")})
    res = _analyze(receipts, n)
    assert (res["verdict"], res["primary"]["assay_sensitivity_warning"]) == (verdict, warning)


def test_analyzer_passes_unknown_cost_on(small_floor):
    receipts = _grid(60)
    for r in receipts:
        if r["arm"] == "D2*" and r["task_id"] < "X030" and r["seed"] == 0:
            r.update(_receipt(_tasks(60)[int(r["task_id"][1:])], "D2*", 0, cost=0.15, unknown=0.14))
    res = _analyze(receipts, 60)
    assert res["primary"]["cost_unknown_mean"] == [0.0, 0.035] and res["primary"]["e_ratio_adverse_cost"] == 1.0
    assert res["verdict"] == "DEPENDS_ON_UNKNOWN_COST"
    assert res["arm_summary"]["D2*"]["trials_with_unknown_cost"] == 30


@pytest.mark.parametrize("fault, message", [
    (lambda rs: rs.clear(), "no receipts"),
    (lambda rs: rs.append(dict(rs[0])), "1 repeated"),
    (lambda rs: rs.append({**rs[0], "task_id": "Y"}), "1 foreign"),
    (lambda rs: rs.append({**rs[0], "arm": "D0"}), "1 foreign"),
    (lambda rs: rs.append({**rs[0], "arm": "R_comp"}), "1 foreign"),
    (lambda rs: rs[5].update(sealed_sha="other"), "more than one seal"),
    (lambda rs: rs[5].update(ledger_id="other"), "more than one seal"),
    (lambda rs: [r.update(manifest_sha256="other") for r in rs], "not from a run under this seal"),
    (lambda rs: [r.update(environment={}) for r in rs], "not from a run under this seal"),
    (lambda rs: [r.update(stage="trial") for r in rs], "not from a run under this seal"),
    (lambda rs: rs[5].update(models_served=["claude-other-1"]), "another model"),
    (lambda rs: rs[5].update(models_served=[]), "another model"),
])
def test_analyzer_refuses_receipts_of_anything_but_one_run(fault, message):
    receipts = _grid()
    fault(receipts)
    with pytest.raises(ValueError, match=message):
        _analyze(receipts)


def _first_blocks(n_blocks: int, n: int = 20, **by_arm: dict) -> list[dict]:
    first = set(design.block_order([t["task_id"] for t in _tasks(n)], "bank")[:n_blocks])
    return [r for r in _grid(n, **by_arm) if r["task_id"] in first]


def test_a_run_stopped_by_the_cap_rule_is_analyzed_on_its_blocks(small_floor):
    receipts = _first_blocks(15, **{"D2*": {"cost": 0.03}})
    res = _analyze(receipts, summary=_summary(receipts, CAP_STOP, free=0.1))
    assert (res["blocks_analyzed"], res["blocks_planned"], res["reasons_for_no_verdict"]) == (15, 20, [])
    assert res["primary"]["k_clusters"] == 15 and res["verdict"] == res["primary"]["verdict"] != analyze_v2.NO_VERDICT


@pytest.mark.parametrize("n_blocks, halted, free, change, reason", [
    (15, "3 unknown costs in a row", 0.1, None, "did not end by its cap rule"),
    (15, None, 0.1, None, "did not end by its cap rule"),
    (15, CAP_STOP, 5.0, None, "did not end by its cap rule"),
    (9, CAP_STOP, 0.1, None, "a verdict needs 10"),
    (15, CAP_STOP, 0.1, "cut the last block", "started and not finished"),
    (15, CAP_STOP, 0.1, "leave a gap", "started and not finished"),
    (15, CAP_STOP, 0.1, "other summary", "does not describe these receipts"),
])
def test_any_other_incomplete_run_gets_no_verdict(small_floor, n_blocks, halted, free, change, reason):
    receipts, blocks = _first_blocks(n_blocks, **{"D2*": {"cost": 0.03}}), n_blocks
    order = design.block_order([t["task_id"] for t in _tasks(20)], "bank")
    if change == "cut the last block":
        receipts.remove(next(r for r in receipts if r["task_id"] == order[14]))
        blocks = 14
    elif change == "leave a gap":
        receipts = [r for r in receipts if r["task_id"] != order[12]]
        blocks = 12
    summary = _summary(receipts, halted, free)
    if change == "other summary":
        summary["completed_count"] += 1
    res = _analyze(receipts, summary=summary)
    assert any(reason in r for r in res["reasons_for_no_verdict"]) and res["blocks_analyzed"] == blocks
    assert res["verdict"] == res["primary"]["verdict"] == analyze_v2.NO_VERDICT


@pytest.mark.parametrize("cost, hidden", [(0.03, "SUPPORTED"), (0.001, "FALSIFIED_EFFICIENCY")])
def test_no_field_of_a_run_without_verdict_holds_one(small_floor, cost, hidden):
    receipts = _first_blocks(110, 120, **{"D2*": {"cost": cost}})
    assert _analyze(receipts, 120, _summary(receipts, CAP_STOP, free=0.1))["verdict"] == hidden
    primary = _analyze(receipts, 120, _summary(receipts, "3 unknown costs in a row", 0.1))["primary"]
    named = {k: v for k, v in primary.items() if k.startswith("verdict")}
    assert len(named) == 3 and set(named.values()) == {analyze_v2.NO_VERDICT}
    assert hidden not in json.dumps(primary) and primary["falsified_endpoints"] == []


# Simulation.

def test_the_cap_rule_looks_only_at_earlier_blocks():
    """Changing any block from the first that did not run onward cannot change how many run."""
    cells = simulate_power.load_cells()
    blocks = simulate_power.draw(cells, ("b6_rates", 1.25), random.Random(1))
    n = simulate_power.blocks_that_run(blocks)
    assert DESIGN["min_blocks"] < n < DESIGN["k_tasks"]
    for block in blocks[n:]:
        for r in block:
            r["cost_usd"] = 0.0
    assert simulate_power.blocks_that_run(blocks) == n
    for r in blocks[n - 1]:
        r["cost_usd"] = 5.0
    assert simulate_power.blocks_that_run(blocks) == n


def test_each_simulated_truth_has_the_quality_it_names_and_the_archived_costs():
    cells = simulate_power.load_cells()
    assert len(cells) == 108 and all(set(c) == set(ARMS) and len(c[a]) == 2 for c in cells.values() for a in ARMS)
    for truth, s1_gap, pass_gap in (("b6_rates", -4 / 216, 2 / 216), ("no_quality_difference", 0, 0),
                                    ("b6_rates_reversed", 4 / 216, -2 / 216)):
        runs = [simulate_power._rows(simulate_power.draw(cells, (truth, 1.0), random.Random(rep))) for rep in range(150)]
        means = {k: sum(simulate_power.estimates(r)[k] for r in runs) / len(runs) for k in simulate_power.ESTIMATES}
        assert abs(means["s1_diff"] - s1_gap) < 0.004 and abs(means["pass_diff"] - pass_gap) < 0.004
        cost = [sum(x["cost_mean"] for r in runs for x in r[arm]) for arm in ("D2*", "A2")]
        assert cost[0] / cost[1] == pytest.approx(2.4339 / 0.4985, rel=0.02)


def test_the_states_at_the_defect_margin_have_that_excess():
    cells = simulate_power.load_cells()
    a = ARMS.index("A2")
    for truth, missed in simulate_power.AT_DEFECT_MARGIN.items():
        draws = [simulate_power.draw(cells, (truth, 1.0), random.Random(rep)) for rep in range(400)]
        runs = [simulate_power.estimates(simulate_power._rows(blocks)) for blocks in draws]
        assert sum(r["s1_diff"] for r in runs) / len(runs) == pytest.approx(DESIGN["delta_s1"], abs=0.002)
        assert sum(r["pass_diff"] for r in runs) / len(runs) == pytest.approx(-DESIGN["delta_s1"], abs=0.004)
        added = [[("added" in r["escaped_defect_ids"]) for r in block] for blocks in draws for block in blocks]
        hit = [row for row in added if any(row)]
        assert hit and all(sum(row) == missed and any(row[2 * a:2 * a + 2]) for row in hit)
    assert not any("added" in r["escaped_defect_ids"] for c in cells.values() for rs in c.values() for r in rs)


def test_a_stopped_simulation_goes_on_with_the_runs_it_has(tmp_path, monkeypatch):
    class Pool:
        map = staticmethod(lambda f, xs, chunksize: map(f, xs))

    asked = []
    monkeypatch.setattr(simulate_power, "one_run", lambda scenario, rep, k: asked.append(rep) or {"rep": rep, "k": k})
    cache, state = tmp_path / "runs.jsonl", ("b6_rates", 1.0)
    first = simulate_power.all_runs(Pool, state, 3, cache=cache)
    assert simulate_power.all_runs(Pool, state, 5, cache=cache)[:3] == first and asked == [0, 1, 2, 3, 4]
    simulate_power.all_runs(Pool, state, 1, 108, cache)  # another number of blocks
    monkeypatch.setitem(DESIGN, "delta_s1", 0.04)
    simulate_power.all_runs(Pool, state, 1, cache=cache)  # another design
    assert asked[5:] == [0, 0]


def test_the_repeats_of_a_task_are_correlated():
    found = simulate_power.repeat_correlation(simulate_power.load_cells())
    assert round(found["s1_diff"]["icc"], 2) == 0.40 and found["s1_diff"]["tasks_with_a_difference"] == 8

    def cells(second) -> dict:
        def trial(x: int) -> dict:
            return {"escaped_by_sev": {"S1_critical": x}, "l1_l2_pass": not x}

        return {i: {"A2": [trial(i % 2), trial(second(i))], "D2*": [trial(0), trial(0)]} for i in range(200)}

    assert simulate_power.repeat_correlation(cells(lambda i: i % 2))["s1_diff"]["icc"] == 1.0  # known positive
    assert abs(simulate_power.repeat_correlation(cells(lambda i: i // 2 % 2))["s1_diff"]["icc"]) < 0.02  # known null


def test_the_committed_simulation_is_of_this_design():
    out = json.loads((REPO_ROOT / simulate_power.OUT_REL).read_text(encoding="utf-8"))
    assert all(DESIGN[k] == v for k, v in out["design"].items()) and DESIGN["primary_contrast"] in out["what"]
    assert [(p["truth"], p["cost_factor"]) for p in out["power"]] == [(t, 1.0) for t in simulate_power.SWAPPED]
    assert [(e["truth"], e["blocks"]) for e in out["error_rate"]] == [
        (t, k) for t in simulate_power.AT_DEFECT_MARGIN for k in (DESIGN["min_blocks"], DESIGN["k_tasks"])]
    assert all(row["n_sim"] >= 1000 for row in out["power"] + out["error_rate"])
