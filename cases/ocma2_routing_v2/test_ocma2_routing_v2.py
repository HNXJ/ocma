"""P-9 part (b): each fault of the sealed OCMA-2 harness, shown on the sealed code and repaired in v2.

Every ``sealed``/``v2`` pair asserts the correct behaviour. The ``sealed`` half is a strict expected failure:
``--runxfail`` shows its assertion. No test calls a model; ``claude`` processes are replaced by fakes.
"""
from __future__ import annotations

import importlib
import json
import math
import subprocess
from pathlib import Path

import pytest

from cases.ocma2_routing.sentinels_b1 import materialize_task_repo

BOTH = pytest.mark.parametrize(
    "version",
    [pytest.param("sealed", marks=pytest.mark.xfail(strict=True, raises=AssertionError, reason="P-9 fault")), "v2"],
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
         "s1_esc_mean": esc.get(i, 0.0), "s1_total": 1.0}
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
