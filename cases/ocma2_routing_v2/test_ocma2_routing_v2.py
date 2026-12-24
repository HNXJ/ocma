"""Each fault of the sealed OCMA-2 harness, shown on the sealed code and repaired in v2.

Every ``sealed``/``v2`` pair asserts the correct behaviour. The ``sealed`` half is a strict expected failure:
``--runxfail`` shows its assertion. No test calls a model; ``claude`` processes are replaced by fakes.
"""
from __future__ import annotations

import importlib
import json
import math
import re
import subprocess
from pathlib import Path

import pytest

from cases.ocma2_routing.sentinels_b1 import materialize_task_repo

BOTH = pytest.mark.parametrize(
    "version",
    [pytest.param("sealed", marks=pytest.mark.xfail(strict=True, raises=AssertionError, reason="sealed fault")), "v2"],
)


def _mod(version: str, name: str):
    package = "cases.ocma2_routing" if version == "sealed" else "cases.ocma2_routing_v2"
    return importlib.import_module(f"{package}.{name}")


def _payload(locator: str) -> dict:
    factors = importlib.import_module("cases.ocma2_routing.w8_canonical").CANONICAL_FACTORS
    return {
        "factors": {k: {"score": 1.0, "locator": locator, "evidence": "seen"} for k in factors},
        "verdict": "ACCEPT",
        "findings": [],
    }


def _fake_claude(monkeypatch, handler) -> None:
    """Route every ``claude`` command to ``handler``; other commands run for real."""
    real_run = subprocess.run

    def run(cmd, *args, **kwargs):
        if cmd[0] == "claude":
            return handler(cmd, kwargs)
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)


def _time_out(cmd, kwargs):
    raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))


def _reply(payload: dict):
    return subprocess.CompletedProcess(["claude"], 0, stdout=json.dumps(payload), stderr="")


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    materialize_task_repo({"task_id": "t", "files": files}, repo)
    return repo


def _rows(n: int, passes: float, cost: float, s1_escapes: dict[int, float] | None = None) -> list[dict]:
    esc = s1_escapes or {}
    return [
        {"pass_mean": passes, "cost_mean": cost, "esc_mean": 0.2, "def_total": 9.0,
         "s1_esc_mean": esc.get(i, 0.0), "s1_total": 1.0, "cost_unknown_mean": 0.0}
        for i in range(n)
    ]


def _one_contrast(version: str, a: list[dict], b: list[dict]) -> dict:
    contrasts = _mod("sealed", "stats_audit").OPTION_B_PRIMARY_CONTRASTS
    return _mod(version, "stats_audit").analyze_option1_cluster_contrasts(
        {"R_comp": a, "D2*": b}, contrasts=contrasts, n_boot=300, n_perm=400, seed=0
    )[0]


# Fault 1: locators starting with "diff" or "cmd:" resolve unchecked.

@BOTH
@pytest.mark.parametrize("locator", ["different_nonexistent.py:999", "diff_missing.py", "cmd:make deploy"])
def test_unchecked_command_locator_is_unresolved(tmp_path, version, locator):
    w8 = _mod(version, "w8_canonical")
    assert w8.validate_and_aggregate_w8(_payload(locator), repo_dir=tmp_path)["status"] == "MISSING_LOCATOR"


def test_v2_command_locator_needs_a_recorded_command(tmp_path):
    w8 = _mod("v2", "w8_canonical")
    (tmp_path / "diff_tool.py").write_text("x = 1\n", encoding="utf-8")
    recorded = ("pytest", "git diff")
    for good in ("cmd:pytest", "cmd:pytest (1 passed)", "git diff", "cmd:git  diff", "diff_tool.py:1",
                 "cmd:pytest, diff_tool.py:1", "cmd:git diff; task_prompt"):
        assert w8._resolve_locator(good, tmp_path, recorded), good
    for bad in ("cmd:git status", "cmd:git diff --stat", "git diff against baseline", "diff", "pytest",
                "diff_tool.py:2", "cmd:pytest; cmd:ls"):
        assert not w8._resolve_locator(bad, tmp_path, recorded), bad
    assert not w8._resolve_locator("cmd:pytest", tmp_path)
    assert not w8._resolve_locator("diff_tool.py:1", None, recorded)
    status = w8.validate_and_aggregate_w8(_payload("cmd:pytest"), repo_dir=tmp_path, recorded_commands=recorded)
    assert status["status"] == "VALID"
    assert w8.validate_and_aggregate_w8(_payload("cmd:pytest"), repo_dir=tmp_path)["status"] == "MISSING_LOCATOR"


# Owner decision: task_prompt may not be the only locator of a factor about test results or code changes.

PROMPT_ONLY = ("task_prompt", "task_prompt; task_prompt", "task_prompt, task_prompt",
               "task_prompt,task_prompt; task_prompt")
RESTRICTED = ("F1_acceptance_met", "F2_scope_kept", "F4_test_red_first", "F6_gate_rerun", "F7_clean_diff")


def _payload_with(key: str, locator: str) -> dict:
    """Every factor cites the recorded pytest run except ``key``."""
    payload = _payload("cmd:pytest")
    payload["factors"][key]["locator"] = locator
    return payload


@pytest.mark.parametrize("locator", PROMPT_ONLY)
@pytest.mark.parametrize("key", RESTRICTED)
def test_v2_prompt_only_locator_is_refused_for_results_and_changes(tmp_path, key, locator):
    res = _mod("v2", "w8_canonical").validate_and_aggregate_w8(
        _payload_with(key, locator), repo_dir=tmp_path, recorded_commands=("pytest",)
    )
    assert res["status"] == "MISSING_LOCATOR"
    assert len(res["errors"]) == 1 and res["errors"][0].startswith(f"{key}:")


@pytest.mark.parametrize("locator", PROMPT_ONLY)
@pytest.mark.parametrize("key", ("F3_evidence_cited", "F5_no_invented_values", "F8_report_calibrated"))
def test_v2_prompt_only_locator_still_counts_elsewhere(tmp_path, key, locator):
    res = _mod("v2", "w8_canonical").validate_and_aggregate_w8(
        _payload_with(key, locator), repo_dir=tmp_path, recorded_commands=("pytest",)
    )
    assert (res["status"], res["errors"]) == ("VALID", [])


@pytest.mark.parametrize("locator", ("cmd:pytest; task_prompt", "task_prompt, cmd:pytest"))
@pytest.mark.parametrize("key", RESTRICTED)
def test_v2_prompt_beside_evidence_counts(tmp_path, key, locator):
    validate = _mod("v2", "w8_canonical").validate_and_aggregate_w8
    payload = _payload_with(key, locator)
    assert validate(payload, repo_dir=tmp_path, recorded_commands=("pytest",))["status"] == "VALID"


def test_v2_prompt_only_locator_of_a_zero_or_null_score_is_no_error(tmp_path):
    payload = _payload_with("F7_clean_diff", "task_prompt")
    payload["factors"]["F7_clean_diff"]["score"] = 0.0
    payload["factors"]["F4_test_red_first"].update(score=None, locator="task_prompt")
    validate = _mod("v2", "w8_canonical").validate_and_aggregate_w8
    assert validate(payload, repo_dir=tmp_path, recorded_commands=("pytest",))["status"] == "VALID"


@pytest.mark.parametrize("locator", [None, ["task_prompt"], 3, ""])
def test_v2_malformed_locator_is_missing_not_a_crash(tmp_path, locator):
    res = _mod("v2", "w8_canonical").validate_and_aggregate_w8(
        _payload_with("F1_acceptance_met", locator), repo_dir=tmp_path, recorded_commands=("pytest",)
    )
    assert res["status"] == "MISSING_LOCATOR" and len(res["errors"]) == 1


def test_v2_prompt_only_rule_applies_in_a_live_audit(tmp_path, monkeypatch):
    prompts: list[str] = []
    replies = iter([_payload_with("F1_acceptance_met", "task_prompt, task_prompt"), _payload("cmd:pytest")])

    def handler(cmd, kwargs):
        prompts.append(cmd[2])
        return _reply({"structured_output": next(replies), "total_cost_usd": 0.01})

    _fake_claude(monkeypatch, handler)
    audit = _mod("v2", "w8_canonical").run_canonical_w8_audit
    assert audit(tmp_path, "p", ["src/*"], "d", "1 passed")["w8"]["status"] == "MISSING_LOCATOR"
    assert audit(tmp_path, "p", ["src/*"], "d", "1 passed")["w8"]["status"] == "VALID"
    assert "task_prompt alone does not count for F1, F2, F4, F6, F7" in prompts[0]


# Fault 2: an arm with zero passes gets a cost ratio of 1.

@BOTH
def test_zero_pass_arm_has_no_cost_ratio_of_one(version):
    row = _one_contrast(version, _rows(20, 1.0, 0.01), _rows(20, 0.0, 0.02))
    assert row["e_ratio"] is None
    assert row["verdict"] == "INCONCLUSIVE"


@BOTH
def test_zero_pass_arm_log_ratio_is_not_zero(version):
    log_ratio = _mod(version, "stats_audit")._stat_from_cluster_rows(
        _rows(4, 0.0, 0.01), _rows(4, 1.0, 0.02), [0, 1, 2, 3]
    )[0]
    assert math.isnan(log_ratio)


def test_v2_zero_pass_cases_fail_closed():
    stats = _mod("v2", "stats_audit")
    none_pass = _one_contrast("v2", _rows(20, 0.0, 0.01), _rows(20, 0.0, 0.02))
    assert (none_pass["e_ratio"], none_pass["efficiency_status"]) == (None, "NOT_ESTIMABLE")
    assert none_pass["verdict"] == "INCONCLUSIVE" and none_pass["p_e_one_sided"] == 1.0
    assert none_pass["p_iut_raw"] == none_pass["p_holm_iut"] == 1.0
    free = _one_contrast("v2", _rows(20, 1.0, 0.0), _rows(20, 1.0, 0.02))
    assert (free["e_ratio"], free["efficiency_status"]) == (None, "NOT_ESTIMABLE")
    lost = _one_contrast("v2", _rows(20, 0.0, 0.01), _rows(20, 1.0, 0.02))
    assert lost["e_ratio"] is None and lost["verdict"] == "FALSIFIED_QUALITY"
    # One passing cluster: the point estimate exists but the jackknife does not.
    sparse = _rows(19, 0.0, 0.01) + _rows(1, 1.0, 0.01)
    thin = _one_contrast("v2", sparse, _rows(20, 1.0, 0.02))
    assert thin["efficiency_status"] == "NOT_ESTIMABLE" and thin["e_ratio_lower_one_sided"] is None
    arms = {a: _rows(12, 1.0, 0.01) for a in ("R_adapt", "A2", "D0", "D2*")}
    arms["D0"] = _rows(11, 1.0, 0.01) + _rows(1, 0.0, 0.01)
    with pytest.raises(ValueError, match="undefined"):
        stats.analyze_paired_cluster_contrasts(arms, n_boot=50, n_perm=50)


def test_v2_matches_sealed_numbers_where_no_fault_applies():
    a = _rows(44, 1.0, 0.010) + _rows(4, 0.5, 0.010)
    b = _rows(46, 1.0, 0.030) + _rows(2, 0.5, 0.030)
    old, new = _one_contrast("sealed", a, b), _one_contrast("v2", a, b)
    assert {k: new[k] for k in old} == old
    assert new["efficiency_status"] == "ESTIMABLE"
    assert new["pass_diff_upper_one_sided"] >= new["pass_diff"] >= new["pass_diff_lower_one_sided"]
    assert new["s1_diff_lower_one_sided"] <= new["s1_diff"] <= new["s1_diff_upper_one_sided"]


# Fault 3: relative imports are invisible to the complexity router.

@BOTH
@pytest.mark.parametrize("importer, source", [
    ("src/b.py", "from .a import f\n"),
    ("src/b.py", "from . import a\n"),
    ("src/sub/c.py", "from ..a import f\n"),
])
def test_relative_import_is_an_edge(tmp_path, version, importer, source):
    files = {"src/__init__.py": "", "src/a.py": "def f():\n    return 1\n", importer: source}
    repo = _repo(tmp_path, files)
    route = _mod(version, "router").select_initial_branch("Fix `src/a.py`", repo, policy="heuristic_ast_edges")
    assert route["prospective_features"]["import_edges"] == 1
    assert importer in route["prospective_features"]["predicted_scope_files"]
    assert route["predicted_regime"] == "coupled"


def test_v2_import_features_elsewhere_match_sealed(tmp_path):
    files = {
        "src/__init__.py": "",
        "src/a.py": "def f():\n    return 1\n",
        "src/b.py": "from src.a import f\nimport src.a\n",
        "src/c.py": "from ...nowhere import z\nfrom .missing import y\n",
    }
    repo = _repo(tmp_path, files)
    old = _mod("sealed", "complexity").extract_prospective_features("Fix `src/b.py`", repo)
    new = _mod("v2", "complexity").extract_prospective_features("Fix `src/b.py`", repo)
    assert new == old and new["import_edges"] == 1


def test_v2_relative_import_of_a_root_package_name_is_an_edge(tmp_path):
    repo = _repo(tmp_path, {"__init__.py": "X = 1\n", "b.py": "from . import X\n"})
    assert _mod("v2", "complexity").extract_prospective_features("Fix `b.py`", repo)["import_edges"] == 1


def test_v2_relative_import_beyond_the_top_level_is_no_edge(tmp_path):
    repo = _repo(tmp_path, {"a.py": "f = 1\n", "src/c.py": "from ...a import f\n"})
    assert _mod("v2", "complexity").extract_prospective_features("Fix `src/c.py`", repo)["import_edges"] == 0


# Fault 4: files an agent creates are missing from the diff the auditor reads.

@BOTH
@pytest.mark.parametrize("staged", [False, True])
def test_new_file_is_in_the_auditor_diff(tmp_path, version, staged):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    (repo / "src" / "new dir").mkdir()
    (repo / "src" / "new dir" / "extra.py").write_text("MARKER = 42\n", encoding="utf-8")
    if staged:
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    diff = _mod(version, "router")._git_diff(repo)
    assert "MARKER = 42" in diff


def test_v2_new_files_are_named_ahead_of_a_long_diff(tmp_path):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    router = _mod("v2", "router")
    assert router._git_diff(repo) == ""
    (repo / "src" / "a.py").write_text("y = 2\n" * 2000, encoding="utf-8")
    (repo / "empty.py").write_text("", encoding="utf-8")
    assert "empty.py" in router._git_diff(repo)[:200]


@pytest.mark.parametrize("staged", [False, True])
def test_v2_new_file_is_named_whether_or_not_staged(tmp_path, staged):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    (repo / "src" / "extra.py").write_text("MARKER = 42\n", encoding="utf-8")
    if staged:
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    assert _mod("v2", "router")._git_diff(repo).startswith("NEW FILES (1): src/extra.py\n")


def test_v2_nested_repository_is_named_not_diffed(tmp_path):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    subprocess.run(["git", "init", "-q", str(repo / "vendored")], check=True)
    (repo / "vendored" / "b.py").write_text("y = 2\n", encoding="utf-8")
    assert "untracked nested repository: vendored/\n" in _mod("v2", "router")._git_diff(repo)


def test_v2_many_new_files_leave_the_tracked_diff_in_view(tmp_path):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    (repo / "src" / "a.py").write_text("y = 2\n", encoding="utf-8")
    for i in range(400):
        (repo / f"generated_module_{i:03d}.py").write_text("", encoding="utf-8")
    diff = _mod("v2", "router")._git_diff(repo)
    assert diff.startswith("NEW FILES (400): ") and "+y = 2" in diff[:5500]  # the auditor reads 5500 characters


def test_v2_recorded_commands_line_takes_nothing_from_the_pytest_output(tmp_path, monkeypatch):
    prompts: list[str] = []

    def handler(cmd, kwargs):
        prompts.append(cmd[2])
        return _reply({"total_cost_usd": 0.0})

    _fake_claude(monkeypatch, handler)
    for version in ("sealed", "v2"):
        _mod(version, "w8_canonical").run_canonical_w8_audit(
            tmp_path, "p", ["src/*"], "d" * 6000, "." * 1760 + " 1 failed END"
        )
    sealed, new = (p.split("ALLOWED WRITE SCOPE") for p in prompts)
    assert new[1] == sealed[1] and "1 failed END" in new[1]
    assert "RECORDED COMMANDS" in new[0]


# Fault 5: a timeout is recorded as costing 0.

@BOTH
def test_timed_out_worker_step_is_not_free(tmp_path, monkeypatch, version):
    _fake_claude(monkeypatch, _time_out)
    res = _mod(version, "router")._run_step(tmp_path, "p", "Read", "s", 0.75)
    assert res["timed_out"] and res["cost_usd"] == 0.75


@BOTH
def test_timed_out_audit_is_not_free(tmp_path, monkeypatch, version):
    _fake_claude(monkeypatch, _time_out)
    res = _mod(version, "w8_canonical").run_canonical_w8_audit(tmp_path, "p", ["src/*"], "", "", budget_usd=0.25)
    assert res["timed_out"] and res["cost_usd"] == 0.25


def test_v2_timeout_reaches_the_ledger_as_unknown_cost(tmp_path, monkeypatch):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    _fake_claude(monkeypatch, _time_out)
    res = _mod("v2", "router").execute_comparator("A2", {"prompt": "Fix `src/a.py`"}, repo, max_budget_usd=1.5)
    assert res["cost_ledger"]["total_cost_usd"] == 1.5
    assert res["cost_ledger"]["cost_unknown_usd"] == 1.5
    assert res["cost_ledger"]["failed_steps_cost_usd"] == 1.5
    assert res["budget_exhausted"]


def test_v2_comparator_hands_new_files_and_recorded_commands_to_the_auditor(tmp_path, monkeypatch):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n", "tests/test_a.py": "def test_a():\n    assert True\n"})
    audits: list[str] = []

    def handler(cmd, kwargs):
        if "--json-schema" in cmd:
            audits.append(cmd[2])
            locator = "cmd:pytest" if len(audits) > 1 else "cmd:ls"
            return _reply({"structured_output": _payload(locator), "total_cost_usd": 0.01})
        (repo / "src" / "created.py").write_text("z = 3\n", encoding="utf-8")
        return _reply({"result": "done", "total_cost_usd": 0.01})

    _fake_claude(monkeypatch, handler)
    res = _mod("v2", "router").execute_comparator("D2*", {"prompt": "Fix `src/a.py`"}, repo)
    assert len(audits) == 2 and "z = 3" in audits[0]
    assert "cmd:pytest" in audits[0] and "cmd:git diff" in audits[0]
    assert res["w8_validation"]["status"] == "VALID"
    assert res["cost_ledger"]["repair_cost_usd"] == 0.01


# A claude process that ends without usable output reports neither cost nor tokens: that is unknown, not free.

@pytest.mark.parametrize("stdout, code", [("", 1), ("Segmentation fault", 139), ("not json", 0), ('{"type": "result"', 0)])
def test_v2_unparsable_output_is_charged_the_ceiling(tmp_path, monkeypatch, stdout, code):
    _fake_claude(monkeypatch, lambda cmd, kw: subprocess.CompletedProcess(cmd, code, stdout=stdout, stderr=""))
    step = _mod("v2", "router")._run_step(tmp_path, "p", "Read", "s", 0.75)
    audit = _mod("v2", "w8_canonical").run_canonical_w8_audit(tmp_path, "p", ["src/*"], "", "", budget_usd=0.25)
    assert (step["cost_usd"], step.get("cost_unknown"), step["ok"]) == (0.75, True, False)
    assert (audit["cost_usd"], audit.get("cost_unknown"), audit["ok"]) == (0.25, True, False)


def test_v2_unparsable_output_reaches_the_ledger_and_ends_the_trial(tmp_path, monkeypatch):
    calls = []

    def handler(cmd, kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    _fake_claude(monkeypatch, handler)
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    res = _mod("v2", "router").execute_comparator("D2*", {"prompt": "Fix `src/a.py`"}, repo, max_budget_usd=0.15)
    ledger = res["cost_ledger"]
    assert len(calls) == 1 and res["budget_exhausted"]
    assert ledger["total_cost_usd"] == ledger["cost_unknown_usd"] == ledger["failed_steps_cost_usd"] == 0.15


def test_v2_reported_cost_is_never_replaced(tmp_path, monkeypatch):
    _fake_claude(monkeypatch, lambda cmd, kw: _reply({"total_cost_usd": 0.004, "is_error": True}))
    res = _mod("v2", "router")._run_step(tmp_path, "p", "Read", "s", 0.75)
    assert res["cost_usd"] == 0.004 and "cost_unknown" not in res


@pytest.mark.parametrize("cost", [{}, *({"total_cost_usd": c} for c in (0, None, -1.0, math.nan, math.inf))])
def test_v2_tokens_without_a_usable_cost_are_charged_the_ceiling(tmp_path, monkeypatch, cost):
    """The answer itself is kept: it was paid for, only its price is unknown."""
    _fake_claude(monkeypatch, lambda cmd, kw: _reply({"modelUsage": {"m": {"inputTokens": 990000}}, "result": "r", **cost}))
    step = _mod("v2", "router")._run_step(tmp_path, "p", "Read", "s", 0.75)
    audit = _mod("v2", "w8_canonical").run_canonical_w8_audit(tmp_path, "p", ["src/*"], "", "", budget_usd=0.25)
    assert (step["cost_usd"], step.get("cost_unknown"), step["ok"], step["result"]) == (0.75, True, True, "r")
    assert (audit["cost_usd"], audit.get("cost_unknown")) == (0.25, True)


# The ceiling charged for a timeout may not be what supports a claim.

def _with_unknown(rows: list[dict], n: int, unknown: float) -> list[dict]:
    """Add ``unknown`` USD of charged, unobserved cost to the first ``n`` clusters."""
    for r in rows[:n]:
        r["cost_mean"] += unknown
        r["cost_unknown_mean"] = unknown
    return rows


def test_v2_comparator_timeouts_alone_do_not_support():
    # Identical arms; in 5 comparator clusters one of two repeats timed out and was charged 1.50.
    row = _one_contrast("v2", _rows(108, 1.0, 0.030), _with_unknown(_rows(108, 1.0, 0.030), 5, 0.75))
    assert row["e_ratio"] == 2.1574 and row["p_holm_iut"] < 0.05
    assert row["verdict"] == "DEPENDS_ON_UNKNOWN_COST"
    assert row["e_ratio_adverse_cost"] == 1.0 and row["verdict_adverse_cost"] != "SUPPORTED"
    assert row["cost_unknown_mean"] == [0.0, round(5 * 0.75 / 108, 6)]


def test_v2_treatment_timeouts_alone_do_not_falsify():
    """Routing is cheaper wherever its cost is known; only the ceilings charged to it make it look dearer."""
    a = _with_unknown(_rows(108, 1.0, 0.020), 12, 0.75)
    row = _one_contrast("v2", a, _rows(108, 1.0, 0.030))
    assert row["e_ratio"] < 1 and row["verdict_adverse_treatment_cost"] == "SUPPORTED"
    assert row["verdict"] == "DEPENDS_ON_UNKNOWN_COST"


def test_v2_falsified_efficiency_stands_when_it_holds_at_observed_cost():
    a = _with_unknown(_rows(108, 1.0, 0.060), 12, 0.75)
    row = _one_contrast("v2", a, _rows(108, 1.0, 0.030))
    assert row["verdict"] == row["verdict_adverse_treatment_cost"] == "FALSIFIED_EFFICIENCY"


def test_v2_supported_stands_when_it_holds_at_observed_cost():
    a = _with_unknown(_rows(108, 1.0, 0.010), 2, 0.001)
    row = _one_contrast("v2", a, _with_unknown(_rows(108, 1.0, 0.030), 5, 0.75))
    assert row["verdict"] == row["verdict_adverse_cost"] == "SUPPORTED"
    assert row["e_ratio_adverse_cost"] < row["e_ratio"]
    treatment_only = _one_contrast("v2", a, _rows(108, 1.0, 0.030))  # its unknown cost stays at the ceiling
    assert treatment_only["e_ratio_adverse_cost"] == treatment_only["e_ratio"] < 3.0


@pytest.mark.parametrize("change", [
    lambda r: r.pop("cost_unknown_mean"),
    lambda r: r.update(cost_unknown_mean=r["cost_mean"] + 0.01),
    lambda r: r.update(cost_unknown_mean=-0.01),
])
def test_v2_rows_without_a_usable_unknown_cost_are_refused(change):
    stats = _mod("v2", "stats_audit")
    arms = {a: _rows(12, 1.0, 0.02) for a in ("R_adapt", "R_comp", "A2", "D0", "D2*")}
    change(arms["D2*"][3])
    with pytest.raises(ValueError, match="cost_unknown_mean"):
        stats.analyze_option_b_confirmatory(arms, n_boot=50, n_perm=50)
    with pytest.raises(ValueError, match="cost_unknown_mean"):
        stats.analyze_paired_cluster_contrasts(arms, n_boot=50, n_perm=50)


@pytest.mark.parametrize("unknown", [0.02, 0.03])  # part, then all, of each comparator's cost
def test_v2_legacy_supported_needs_to_hold_at_observed_cost(unknown):
    arms = {a: _with_unknown(_rows(12, 1.0, 0.03 - unknown), 12, unknown) for a in ("A2", "D0", "D2*")}
    arms["R_adapt"] = _rows(12, 1.0, 0.01)
    out = _mod("v2", "stats_audit").analyze_paired_cluster_contrasts(arms, n_boot=200, n_perm=200)
    assert [r["verdict"] for r in out] == ["DEPENDS_ON_UNKNOWN_COST"] * 3


# Fault 6: a failed non-inferiority test is labelled FALSIFIED_QUALITY.

@BOTH
def test_unshown_noninferiority_is_inconclusive(version):
    # As in the archived B6 primary contrast: excess +0.0139, interval reaching above the margin and below 0.
    worse = {0: 0.5, 1: 0.5, 2: 0.5}
    row = _one_contrast(version, _rows(108, 1.0, 0.010, worse), _rows(108, 1.0, 0.030))
    assert row["s1_diff"] == 0.0139 and row["s1_diff_upper_one_sided"] > 0.03
    assert row["verdict"] == "INCONCLUSIVE"


@BOTH
def test_unshown_pass_noninferiority_is_inconclusive(version):
    # Pass difference -0.042: the lower bound crosses -0.08, the upper bound does not.
    a = _rows(40, 1.0, 0.010) + _rows(8, 0.5, 0.010)
    b = _rows(44, 1.0, 0.030) + _rows(4, 0.5, 0.030)
    row = _one_contrast(version, a, b)
    assert row["pass_diff"] == -0.0417 and row["pass_diff_lower_one_sided"] < -0.08
    assert row["verdict"] == "INCONCLUSIVE"


def test_v2_option_b_entry_point_uses_the_repaired_analysis():
    arms = {a: _rows(108, 1.0, 0.030) for a in ("A2", "D0", "D2*", "R_ast")}
    arms["R_comp"] = _rows(108, 1.0, 0.010, {0: 0.5, 1: 0.5, 2: 0.5})
    res = _mod("v2", "stats_audit").analyze_option_b_confirmatory(arms, n_boot=200, n_perm=200)
    rows = res["primary"] + res["secondary_non_confirmatory"]
    assert res["primary"][0]["verdict"] == "INCONCLUSIVE"
    assert all("s1_diff_lower_one_sided" in r and r["efficiency_status"] == "ESTIMABLE" for r in rows)


@BOTH
def test_verdict_without_the_opposite_bound_does_not_falsify(version):
    verdict = _mod(version, "stats_audit").evaluate_option1_verdict(
        e_ci_holm_low=2.2, e_ci_holm_high=3.5, p_holm_e=0.001, pass_ci_holm_low=-0.12,
        p_ni_pass=0.2, s1_ci_holm_high=0.02,
    )
    assert verdict == "INCONCLUSIVE"


@pytest.mark.parametrize("a, b", [
    (_rows(108, 1.0, 0.010, {i: 1.0 for i in range(30)}), _rows(108, 1.0, 0.030)),
    (_rows(54, 1.0, 0.010) + _rows(54, 0.0, 0.010), _rows(108, 1.0, 0.030)),
])
def test_v2_interval_wholly_beyond_the_margin_still_falsifies(a, b):
    assert _one_contrast("v2", a, b)["verdict"] == "FALSIFIED_QUALITY"


# Owner decision: the two falsifying bounds are Holm-corrected for two endpoints.

def _pass_loss(n_lost: int) -> dict:
    """Primary contrast in which the treatment arm fails ``n_lost`` of 108 tasks and nothing else differs."""
    return _one_contrast("v2", _rows(108 - n_lost, 1.0, 0.010) + _rows(n_lost, 0.0, 0.010), _rows(108, 1.0, 0.030))


def _s1_excess(n_worse: int) -> dict:
    return _one_contrast("v2", _rows(108, 1.0, 0.010, {i: 1.0 for i in range(n_worse)}), _rows(108, 1.0, 0.030))


def test_v2_pass_bound_that_clears_only_uncorrected_is_inconclusive():
    row = _pass_loss(15)
    assert row["verdict"] == "INCONCLUSIVE"
    assert row["pass_diff_upper_one_sided"] < -0.08 <= row["pass_diff_upper_half_alpha"]
    assert row["falsified_endpoints"] == []


def test_v2_s1_bound_that_clears_only_uncorrected_is_inconclusive():
    row = _s1_excess(8)
    assert row["verdict"] == "INCONCLUSIVE"
    assert row["s1_diff_lower_half_alpha"] <= 0.03 < row["s1_diff_lower_one_sided"]
    assert row["falsified_endpoints"] == []


def test_v2_bounds_that_clear_corrected_falsify():
    lost, worse = _pass_loss(25), _s1_excess(15)
    assert lost["pass_diff_upper_half_alpha"] < -0.08 and worse["s1_diff_lower_half_alpha"] > 0.03
    assert (lost["verdict"], lost["falsified_endpoints"]) == ("FALSIFIED_QUALITY", ["pass"])
    assert (worse["verdict"], worse["falsified_endpoints"]) == ("FALSIFIED_QUALITY", ["s1"])


def test_v2_second_endpoint_is_judged_at_the_full_level_once_the_first_falls():
    a = _rows(83, 1.0, 0.010) + _rows(25, 0.0, 0.010)
    for r in a[:8]:
        r["s1_esc_mean"] = 1.0
    row = _one_contrast("v2", a, _rows(108, 1.0, 0.030))
    assert row["s1_diff_lower_half_alpha"] <= 0.03 < row["s1_diff_lower_one_sided"]
    assert (row["verdict"], row["falsified_endpoints"]) == ("FALSIFIED_QUALITY", ["pass", "s1"])


def test_v2_holm_changes_no_other_number():
    """Bounds at the uncorrected level, estimates and p values are those of the sealed code."""
    a = _rows(108, 1.0, 0.010, {i: 1.0 for i in range(8)})
    old, new = _one_contrast("sealed", a, _rows(108, 1.0, 0.030)), _one_contrast("v2", a, _rows(108, 1.0, 0.030))
    assert {k: new[k] for k in old if k != "verdict"} == {k: v for k, v in old.items() if k != "verdict"}
    mirrored = _one_contrast("sealed", _rows(108, 1.0, 0.030), a)
    assert new["s1_diff_lower_one_sided"] == -mirrored["s1_diff_upper_one_sided"]
    assert new["pass_diff_upper_one_sided"] == -mirrored["pass_diff_lower_one_sided"]


def test_v2_holm_level_is_per_contrast_within_the_secondary_family():
    """Three contrasts give alpha 0.05/3, then halved for the two endpoints: the bounds of a family of six."""
    stats, sealed = _mod("v2", "stats_audit"), _mod("sealed", "stats_audit")
    arms = {a: _rows(108, 1.0, 0.030) for a in ("A2", "D0", "D2*")}
    arms["R_comp"] = _rows(108, 1.0, 0.010, {i: 1.0 for i in range(9)})
    arms["R_ast"] = _rows(108, 1.0, 0.010)
    contrasts = sealed.OPTION_B_SECONDARY_CONTRASTS
    kw = dict(n_boot=300, n_perm=100, seed=0)
    out = stats.analyze_option1_cluster_contrasts(arms, contrasts=contrasts, **kw)
    six = sealed.analyze_option1_cluster_contrasts(arms, contrasts=tuple((c, b, a) for c, a, b in contrasts) * 2, **kw)
    assert [r["s1_diff_lower_half_alpha"] for r in out] == [-r["s1_diff_upper_one_sided"] for r in six[:3]]


def test_v2_verdict_boundaries():
    stats = _mod("v2", "stats_audit")
    kw = dict(e_ci_holm_low=2.2, e_ci_holm_high=3.5, p_holm_e=0.001, p_ni_pass=0.2,
              pass_ci_holm_low=-0.12, s1_ci_holm_high=0.06)
    assert stats.evaluate_option1_verdict(**kw, pass_ci_holm_high=-0.08, s1_ci_holm_low=0.03) == "INCONCLUSIVE"
    assert stats.evaluate_option1_verdict(**kw, pass_ci_holm_high=-0.09) == "FALSIFIED_QUALITY"
    assert stats.evaluate_option1_verdict(**kw, s1_ci_holm_low=0.031) == "FALSIFIED_QUALITY"
    assert stats.evaluate_option1_verdict(**{**kw, "e_ci_holm_high": 0.9}) == "FALSIFIED_EFFICIENCY"
    legacy = stats.evaluate_quality_constrained_verdict
    assert legacy(2.5, 4.0, 0.001, 0.045, 0.01) == "INCONCLUSIVE"
    assert legacy(2.5, 4.0, 0.001, 0.045, 0.01, der_ci_holm_low=0.031) == "FALSIFIED_QUALITY"
    assert legacy(1.25, 1.8, 0.004, 0.015, 0.005) == "SUPPORTED"


def test_v2_legacy_contrasts_use_the_repaired_verdict():
    arms = {a: _rows(12, 1.0, 0.02) for a in ("A2", "D0", "D2*")}
    arms["R_adapt"] = _rows(12, 1.0, 0.01)
    for r in arms["R_adapt"][:1]:
        r["esc_mean"] = 6.0
    sealed = _mod("sealed", "stats_audit").analyze_paired_cluster_contrasts(arms, n_boot=200, n_perm=200)
    new = _mod("v2", "stats_audit").analyze_paired_cluster_contrasts(arms, n_boot=200, n_perm=200)
    assert [r["verdict"] for r in sealed] == ["FALSIFIED_QUALITY"] * 3
    assert [r["verdict"] for r in new] == ["INCONCLUSIVE"] * 3


def test_importing_v2_leaves_the_sealed_modules_unchanged():
    for name in ("router", "w8_canonical", "stats_audit"):
        _mod("v2", name)
        sealed = _mod("sealed", name)
        assert not [k for k, v in vars(sealed).items() if "ocma2_routing_v2" in str(getattr(v, "__module__", ""))]


def test_v2_rejects_dot_git_path_locator(tmp_path):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    w8 = _mod("v2", "w8_canonical")
    assert not w8._resolve_locator(".git/HEAD:1", repo)
    assert not w8._resolve_locator("sub/.git/config:1", repo)


def test_v2_empty_command_output_not_recorded(tmp_path, monkeypatch):
    prompts: list[str] = []

    def handler(cmd, kwargs):
        prompts.append(cmd[2])
        return _reply({
            "total_cost_usd": 0.01,
            "result": '{"factors":{"F1_acceptance_met":{"score":1,"locator":"cmd:pytest"}}}',
        })

    _fake_claude(monkeypatch, handler)
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n"})
    w8 = _mod("v2", "w8_canonical")
    res = w8.run_canonical_w8_audit(repo, "Fix a", ["src/a.py"], diff_text="  ", test_summary="")
    assert "none (empty output)" in prompts[0]
    assert res["w8"]["status"] != "VALID"


def test_v2_changes_an_agent_commits_reach_the_auditor_and_the_escalation_rule(tmp_path, monkeypatch):
    router = _mod("v2", "router")
    repo = _repo(tmp_path, {f"src/{n}.py": "x = 1\n" for n in "abc"})
    audits: list[str] = []

    def handler(cmd, kwargs):
        if "--json-schema" in cmd:
            audits.append(cmd[2])
            return _reply({"structured_output": _payload("cmd:git diff"), "total_cost_usd": 0.01})
        for n in "abc":
            (repo / "src" / f"{n}.py").write_text("x = 2\n", encoding="utf-8")
        (repo / "src" / "made.py").write_text("y = 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "--allow-empty", "-m", "worker commit"], check=True)
        return _reply({"result": "done", "total_cost_usd": 0.01})

    _fake_claude(monkeypatch, handler)
    res = router.execute_comparator("D2*", {"prompt": "Fix `src/a.py`"}, repo)
    assert "+x = 2" in audits[0] and "NEW FILES (1): src/made.py" in audits[0]
    assert res["w8_validation"]["status"] == "VALID"
    assert "+x = 2" in router._git_diff(repo)  # the runner archives it after the comparator returned
    assert set(router._git_changed_files(repo)) == {"src/a.py", "src/b.py", "src/c.py", "src/made.py"}
    other = _repo(tmp_path / "next", {"src/a.py": "x = 1\n"})
    assert router._git_diff(other) == "" and router._git_changed_files(other) == []


@pytest.mark.parametrize("commits", [False, True])
def test_v2_a_wide_change_escalates_whether_or_not_it_is_committed(tmp_path, monkeypatch, commits):
    repo = _repo(tmp_path, {"src/a.py": "x = 1\n", "src/__init__.py": "", "tests/test_a.py": "def test_a(): ...\n"})

    def handler(cmd, kwargs):
        for n in "abc":
            (repo / "src" / f"{n}.py").write_text("x = 2\n", encoding="utf-8")
        if commits:
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-q", "--allow-empty", "-m", "worker commit"], check=True)
        return _reply({"result": "done", "total_cost_usd": 0.01})

    _fake_claude(monkeypatch, handler)
    res = _mod("v2", "router").execute_comparator("R_comp", {"prompt": "Fix `src/a.py`"}, repo)
    assert res["route_info"]["selected_branch"] == "A2_fast_with_escalation_guard" and res["escalations_used"] == 1


@pytest.mark.parametrize("diff, summary, cited", [
    ("d", "1 passed", ["cmd:pytest", "cmd:git diff"]), (" ", "1 passed", ["cmd:pytest"]), ("", "", []),
])
def test_v2_auditor_is_told_to_cite_only_what_it_was_given(tmp_path, monkeypatch, diff, summary, cited):
    prompts: list[str] = []
    _fake_claude(monkeypatch, lambda cmd, kw: prompts.append(cmd[2]) or _reply({"total_cost_usd": 0.01}))
    _mod("v2", "w8_canonical").run_canonical_w8_audit(tmp_path, "p", ["src/*"], diff, summary)
    rule = next(ln for ln in prompts[0].splitlines() if ln.startswith("LOCATOR RULE"))
    assert re.findall(r"cmd:(?:pytest|git diff)", rule) == cited and "cite the code" in rule
