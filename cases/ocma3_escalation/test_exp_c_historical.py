"""Unit tests for OCMA-3 Experiment C corpus anti-leakage, disjointness, and summary."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from cases.ocma3_escalation.exp_c_historical import (
    CORPUS_SPECS,
    _export_commit_workspace,
    _sanitize_text,
    summarize_receipts,
)


def test_dev_and_held_out_splits_are_disjoint() -> None:
    dev = [s for s in CORPUS_SPECS if s["split"] == "dev"]
    held = [s for s in CORPUS_SPECS if s["split"] == "held_out"]
    assert len(dev) == 5 and len(held) == 6
    assert {s["repo"] for s in dev}.isdisjoint({s["repo"] for s in held})
    assert {s["defect_family"] for s in dev}.isdisjoint({s["defect_family"] for s in held})


def test_sanitize_text_removes_host_paths() -> None:
    sample = "Error at /home/user/workspace/foo.py and /mnt/d/repos/project_a/bar.py"
    cleaned = _sanitize_text(sample)
    assert "/home/" not in cleaned and "/mnt/" not in cleaned


def test_export_commit_workspace_strips_git_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "src_repo"
    src.mkdir()
    for cmd in (
        ["git", "-C", str(src), "init", "-q"],
        ["git", "-C", str(src), "config", "user.name", "Test User"],
        ["git", "-C", str(src), "config", "user.email", "test@example.org"],
    ):
        subprocess.run(cmd, check=True)
    (src / "README.md").write_text("v1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(src), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(src), "commit", "-q", "-m", "first"], check=True)
    target_sha = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    (src / "README.md").write_text("v2\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(src), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(src), "commit", "-q", "-m", "second"], check=True)

    monkeypatch.setenv("OCMA_EXP_C_REPO_OCMA", str(src))
    dest = tmp_path / "export"
    _export_commit_workspace("ocma", target_sha, dest)
    assert (dest / "README.md").is_file()
    assert (dest / "README.md").read_text(encoding="utf-8") == "v1\n"
    log = subprocess.run(
        ["git", "-C", str(dest), "log", "--oneline"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip().splitlines()
    assert len(log) == 1
    assert log[0].endswith("baseline")


def test_summarize_receipts_computes_pareto_vector() -> None:
    preflight = [{"task_id": "C01", "eligible": True}]
    receipts = [
        {
            "task_id": "C01",
            "repo": "jarness",
            "split": "dev",
            "defect_family": "vcs_hygiene_path",
            "arm": "A2",
            "seed": 0,
            "pre_repair_hidden_pass": True,
            "final_hidden_pass": True,
            "escalated": False,
            "falsifier_valid_counterexample": False,
            "reverted_regression": False,
            "cost_usd": 0.02,
            "tokens_total": 1000,
            "wall_s": 5.0,
        },
        {
            "task_id": "C01",
            "repo": "jarness",
            "split": "dev",
            "defect_family": "vcs_hygiene_path",
            "arm": "A2",
            "seed": 1,
            "pre_repair_hidden_pass": False,
            "final_hidden_pass": False,
            "escalated": False,
            "falsifier_valid_counterexample": False,
            "reverted_regression": False,
            "cost_usd": 0.03,
            "tokens_total": 1500,
            "wall_s": 6.0,
        },
    ]
    out = summarize_receipts(receipts, preflight)
    r = out["by_split"]["dev"]["A2"]["pareto_R"]
    assert r["V_verified_passes"] == 1
    assert r["D_residual_failures"] == 1
    assert r["K_cost_usd"] == 0.05
    assert r["K_tokens_total"] == 2500
    assert r["T_wall_s"] == 11.0


def test_e_cond_v2_extracts_falsifier_and_escalates(monkeypatch) -> None:
    import cases.ocma3_escalation.exp_c_historical as exp_c

    calls: list[str] = []
    falsifier_inputs: list[str] = []

    def fake_export(repo: str, sha: str, dest: Path) -> None:
        dest.mkdir(parents=True, exist_ok=True)

    def fake_apply(workdir: Path, diff_text: str) -> None:
        return None

    def fake_capture(workdir: Path) -> str:
        return f"diff --git a/x.py b/x.py\n# call {len(calls)}\n"

    def fake_run_step(workdir: Path, prompt: str, tools: str, sys_p: str, budget: float, timeout_s: int = 240) -> dict:
        calls.append(tools)
        if "Adversarial Falsifier" in prompt:
            falsify_file = workdir.parent / "ext" / "test_falsify.py"
            falsify_file.write_text("def test_ce():\n    assert False\n", encoding="utf-8")
            return {"ok": True, "cost_usd": 0.01, "tokens_total": 100, "wall_s": 1.0, "result": "wrote file"}
        return {"ok": True, "cost_usd": 0.02, "tokens_total": 200, "wall_s": 2.0, "result": "patched"}

    def fake_eval_local(spec: dict, diff: str) -> tuple[bool, str]:
        return True, "1 passed"

    def fake_eval_hidden(spec: dict, diff: str) -> tuple[bool, str]:
        return ("call 3" in diff), "ok"

    def fake_run_falsifier(spec: dict, diff: str, code: str, timeout_s: int = 60) -> tuple[str, str]:
        falsifier_inputs.append(code)
        return "VALIDATED_COUNTEREXAMPLE", "AssertionError in test_ce"

    def fake_run_pytest(workdir: Path, py_bin: str, rels: list[str], k_filter=None, timeout_s: int = 180) -> tuple[bool, str]:
        return True, "1 passed"

    monkeypatch.setattr(exp_c, "_export_commit_workspace", fake_export)
    monkeypatch.setattr(exp_c, "_apply_diff", fake_apply)
    monkeypatch.setattr(exp_c, "_capture_git_diff", fake_capture)
    monkeypatch.setattr(exp_c, "_run_step", fake_run_step)
    monkeypatch.setattr(exp_c, "_evaluate_local_diff", fake_eval_local)
    monkeypatch.setattr(exp_c, "_evaluate_hidden_diff", fake_eval_hidden)
    monkeypatch.setattr(exp_c, "_run_falsifier_on_repo", fake_run_falsifier)
    monkeypatch.setattr(exp_c, "_run_pytest_paths", fake_run_pytest)

    rec = exp_c.run_exp_c_trial(CORPUS_SPECS[0], "E_cond_v2", seed=0)
    assert rec["falsifier_code_nonempty"] is True
    assert rec["falsifier_status"] == "VALIDATED_COUNTEREXAMPLE"
    assert rec["falsifier_valid_counterexample"] is True
    assert rec["escalated"] is True
    assert falsifier_inputs and "def test_ce" in falsifier_inputs[0]
    assert len(calls) == 3

    # Also verify fallback to res_f["result"] when falsify_path is not written
    def fake_run_step_fallback(workdir: Path, prompt: str, tools: str, sys_p: str, budget: float, timeout_s: int = 240) -> dict:
        if "Adversarial Falsifier" in prompt:
            return {"ok": True, "cost_usd": 0.01, "tokens_total": 100, "wall_s": 1.0, "result": "```python\ndef test_fb():\n    assert False\n```"}
        return {"ok": True, "cost_usd": 0.02, "tokens_total": 200, "wall_s": 2.0, "result": "patched"}

    falsifier_inputs.clear()
    monkeypatch.setattr(exp_c, "_run_step", fake_run_step_fallback)
    rec2 = exp_c.run_exp_c_trial(CORPUS_SPECS[0], "E_cond_v2", seed=1)
    assert rec2["falsifier_code_nonempty"] is True
    assert falsifier_inputs and "def test_fb" in falsifier_inputs[0]
