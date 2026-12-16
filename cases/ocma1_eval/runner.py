"""Reproducible 7-arm execution runner and blinded bundle exporter for OCMA-1."""
import argparse
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from cases.ocma1_eval.fixtures import evaluate_repo, get_task, load_tasks, materialize_repo

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
HARNESS_SHA = "4884101"
PRICING_DATE = "2026-12-03"

EXTENDED_PREAMBLE = (
    "Context tier: extended. Locate relevant symbols before reading whole files; "
    "re-read paths, counts, flags, and error strings from source; verify with pytest before finishing; "
    "never invent numbers, paths, or test results; never relax existing assertions."
)
COMPACT_PREAMBLE = (
    "Context tier: compact. Keep diffs minimal, preserve unrelated behavior, verify with pytest, and do not relax assertions."
)

STEP_RESERVE_USD = {
    "claude-opus-5-5": 0.15,
    "claude-sonnet-5-5": 0.05,
    "claude-haiku-5-5": 0.02,
}
ISOLATION_FLAGS = ("--safe-mode", "--strict-mcp-config")

ARM_SPECS = {
    "A1": {"substrate": "claude-opus-5-5", "tier": "compact"},
    "A2": {"substrate": "claude-haiku-5-5", "tier": "extended"},
    "B": {"substrate": "opus+sonnet+haiku", "tier": "stratified"},
    "C": {"substrate": "opus+sonnet+haiku", "tier": "stratified"},
    "D0": {"substrate": "claude-haiku-5-5", "tier": "extended"},
    "D1": {"substrate": "claude-haiku-5-5", "tier": "extended"},
    "D2": {"substrate": "claude-haiku-5-5", "tier": "extended"},
}

ARM_LEAK_RE = re.compile(
    r"\b(?:Arm\s*[ABCD]\d?|ocma-?(?:xpree|xgdss|pree|gdss)|xpree|xgdss|pree|gdss|hydrogen|opus|sonnet|haiku|neon)\b",
    re.I,
)


AUDITOR_W8_SCHEMA = {
    "type": "object",
    "properties": {
        "w8_mean": {"type": "number"},
        "w8_min": {"type": ["number", "null"]},
        "verdict": {"type": "string", "enum": ["ACCEPT", "REVISE"]},
        "findings": {"type": "string"},
    },
    "required": ["w8_mean", "w8_min", "verdict", "findings"],
}


def _extract_w8_from_step(step_res: dict) -> tuple[float | None, float | None]:
    """Extract (w8_mean, w8_min) preferring --json-schema structured_output over regex text parsing."""
    so = step_res.get("structured_output")
    if isinstance(so, dict) and "w8_mean" in so:
        try:
            wm = float(so["w8_mean"])
            wmin = None if so.get("w8_min") is None else float(so["w8_min"])
            return wm, wmin
        except (TypeError, ValueError):
            pass
    return _parse_w8_score(step_res.get("result", ""))


def _run_claude(
    workdir: Path,
    prompt: str,
    model: str,
    system_prompt: str,
    budget_usd: float,
    tools: str,
    timeout_s: int = 180,
    json_schema: dict | None = None,
) -> dict:
    """Invoke isolated headless claude CLI and return structured telemetry + text."""
    requested_usd = round(max(0.01, budget_usd), 4)
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        model,
        *ISOLATION_FLAGS,
        "--dangerously-skip-permissions",
        "--no-session-persistence",
        "--output-format",
        "json",
        "--max-budget-usd",
        f"{requested_usd:.4f}",
        "--tools",
        tools,
        "--append-system-prompt",
        system_prompt,
    ]
    if json_schema is not None:
        cmd.extend(["--json-schema", json.dumps(json_schema)])
    t0 = time.monotonic()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    py_bin = str(Path(sys.executable).parent)
    env["PATH"] = f"{py_bin}{os.pathsep}{env.get('PATH', '')}"
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(workdir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "budget_exhausted": False,
            "timed_out": True,
            "requested_usd": requested_usd,
            "cost_usd": 0.0,
            "tokens_uncached_in": 0,
            "tokens_in": 0,
            "tokens_out": 0,
            "tokens_thinking": 0,
            "cache_creation_tokens": 0,
            "cache_read_tokens": 0,
            "wall_s": time.monotonic() - t0,
            "result": "TIMEOUT",
            "structured_output": None,
        }
    wall_s = time.monotonic() - t0
    raw = proc.stdout.strip().splitlines()
    payload = {}
    for ln in reversed(raw):
        ln = ln.strip()
        if ln.startswith("{") and ln.endswith("}"):
            try:
                payload = json.loads(ln)
                break
            except ValueError:
                pass
    model_usage = payload.get("modelUsage") or {}
    if isinstance(model_usage, dict) and model_usage:
        tokens_in = sum(int(v.get("inputTokens") or 0) for v in model_usage.values() if isinstance(v, dict))
        out_raw = sum(int(v.get("outputTokens") or 0) for v in model_usage.values() if isinstance(v, dict))
        thinking_tok = sum(int(v.get("thinkingTokens") or 0) for v in model_usage.values() if isinstance(v, dict))
        cc_tok = sum(int(v.get("cacheCreationInputTokens") or 0) for v in model_usage.values() if isinstance(v, dict))
        cr_tok = sum(int(v.get("cacheReadInputTokens") or 0) for v in model_usage.values() if isinstance(v, dict))
    else:
        usage = payload.get("usage") or {}
        tokens_in = int(usage.get("input_tokens") or 0)
        out_raw = int(usage.get("output_tokens") or 0)
        thinking_tok = int((usage.get("output_tokens_details") or {}).get("thinking_tokens") or 0)
        cc_tok = int(usage.get("cache_creation_input_tokens") or 0)
        cr_tok = int(usage.get("cache_read_input_tokens") or 0)
    tokens_out = out_raw + thinking_tok
    cost = float(payload.get("total_cost_usd") or 0.0)
    budget_ex = (
        payload.get("terminal_reason") == "budget_exhausted"
        or payload.get("subtype") == "error_max_budget_usd"
    )
    return {
        "ok": proc.returncode == 0 and not payload.get("is_error", False),
        "budget_exhausted": budget_ex,
        "timed_out": False,
        "requested_usd": requested_usd,
        "cost_usd": cost,
        "tokens_uncached_in": tokens_in,
        "tokens_in": tokens_in + cc_tok + cr_tok,
        "tokens_out": tokens_out,
        "tokens_thinking": thinking_tok,
        "cache_creation_tokens": cc_tok,
        "cache_read_tokens": cr_tok,
        "wall_s": wall_s,
        "result": str(payload.get("result") or proc.stderr or ""),
        "structured_output": payload.get("structured_output"),
    }


def _parse_w8_score(text: str) -> tuple[float | None, float | None]:
    """Extract internal W8 mean and optional min factor from nested or flat JSON output."""
    matches_mean = list(re.finditer(r'"w8_mean"\s*:\s*(-?\d+(?:\.\d+)?)', text, re.I))
    if not matches_mean:
        return None, None
    w8_mean = float(matches_mean[-1].group(1))
    matches_min = list(re.finditer(r'"w8_min"\s*:\s*(-?\d+(?:\.\d+)?)', text, re.I))
    w8_min = float(matches_min[-1].group(1)) if matches_min else None
    return w8_mean, w8_min


class BudgetTracker:
    """Track cumulative monetary budget and usage across steps in one trial."""

    def __init__(self, cap_usd: float) -> None:
        self.cap_usd = cap_usd
        self.cost_usd = 0.0
        self.repair_cost_usd = 0.0
        self.step_overshoot_max_usd = 0.0
        self.steps_skipped_reserve = 0
        self.tokens_uncached_in = 0
        self.tokens_cache_creation = 0
        self.tokens_cache_read = 0
        self.tokens_in = 0
        self.tokens_out = 0
        self.tokens_thinking = 0
        self.wall_s = 0.0
        self.exhausted = False
        self.logs: list[str] = []

    @property
    def remaining(self) -> float:
        return max(0.0, self.cap_usd - self.cost_usd)

    def run_step(
        self,
        label: str,
        workdir: Path,
        prompt: str,
        model: str,
        system_prompt: str,
        tools: str,
        is_repair: bool = False,
        json_schema: dict | None = None,
    ) -> dict:
        reserve = STEP_RESERVE_USD.get(model, 0.02)
        if self.exhausted or self.remaining < reserve:
            self.exhausted = True
            self.steps_skipped_reserve += 1
            self.logs.append(f"[{label}] model={model} SKIP_RESERVE remaining=${self.remaining:.4f} < ${reserve:.2f}")
            return {"ok": False, "budget_exhausted": True, "requested_usd": 0.0, "cost_usd": 0.0, "result": "RESERVE_STOP", "structured_output": None}
        res = _run_claude(workdir, prompt, model, system_prompt, self.remaining, tools, json_schema=json_schema)
        step_req = float(res.get("requested_usd") or 0.0)
        self.step_overshoot_max_usd = max(self.step_overshoot_max_usd, max(0.0, res["cost_usd"] - step_req))
        self.cost_usd += res["cost_usd"]
        if is_repair:
            self.repair_cost_usd += res["cost_usd"]
        self.tokens_uncached_in += res["tokens_uncached_in"]
        self.tokens_cache_creation += res["cache_creation_tokens"]
        self.tokens_cache_read += res["cache_read_tokens"]
        self.tokens_in += res["tokens_in"]
        self.tokens_out += res["tokens_out"]
        self.tokens_thinking += int(res.get("tokens_thinking") or 0)
        self.wall_s += res["wall_s"]
        if res["budget_exhausted"] or res["timed_out"] or self.cost_usd >= self.cap_usd:
            self.exhausted = True
        self.logs.append(f"[{label}] model={model} req=${step_req:.4f} cost=${res['cost_usd']:.4f} ok={res['ok']} bex={res['budget_exhausted']}")
        return res


def _execute_arm(arm: str, task: dict, repo_dir: Path, bt: BudgetTracker) -> tuple[float | None, float | None]:
    """Execute one configured arm over `repo_dir`, returning (w8_mean, w8_min)."""
    t_prompt = task["prompt"]
    w8_mean, w8_min = None, None
    pytest_hint = "Run `python -B -m pytest -q -p no:cacheprovider` to verify."

    if arm == "A1":
        bt.run_step("single_frontier", repo_dir, f"{t_prompt}\n{pytest_hint}", "claude-opus-5-5", COMPACT_PREAMBLE, "Read,Edit,Write,Bash")
    elif arm == "A2":
        bt.run_step("single_hydrogen", repo_dir, f"{t_prompt}\n{pytest_hint}", "claude-haiku-5-5", EXTENDED_PREAMBLE, "Read,Edit,Write,Bash")
    elif arm in ("B", "C"):
        plan = bt.run_step(
            "pree_plan", repo_dir,
            f"Inspect the repo and write a concise 5-line implementation & negative-control plan for:\n{t_prompt}",
            "claude-opus-5-5", COMPACT_PREAMBLE + " Read-only planning step.", "Read,Glob,Grep",
        )
        bt.run_step(
            "pree_exec", repo_dir,
            f"Implement this plan cleanly and run tests:\n{plan.get('result', '')[:1200]}\nTask: {t_prompt}\n{pytest_hint}",
            "claude-haiku-5-5", EXTENDED_PREAMBLE, "Read,Edit,Write,Bash",
        )
        rev = bt.run_step(
            "pree_eval", repo_dir,
            f"Non-writer check: run pytest and git diff; list any unfixed edge case or drift. Score W8 (`W >= 0.6`, zero `-1`) with verdict ACCEPT or REVISE.\nTask: {t_prompt}",
            "claude-sonnet-5-5", COMPACT_PREAMBLE + " Read-only reviewer.", "Read,Glob,Grep,Bash",
            json_schema=AUDITOR_W8_SCHEMA,
        )
        w8_mean, w8_min = _extract_w8_from_step(rev)
        if arm == "C" and not bt.exhausted and bt.remaining > 0.05:
            rev_notes = (rev.get("structured_output") or {}).get("findings") or rev.get("result", "")
            gdss = bt.run_step(
                "gdss_strengthen", repo_dir,
                f"GDSS pass (Ground/Diagnose/Simplify/Strengthen): review findings ({str(rev_notes)[:600]}). If a defect/missing boundary check remains, fix & verify with pytest; otherwise make zero edits (No-op stop).",
                "claude-haiku-5-5", EXTENDED_PREAMBLE, "Read,Edit,Write,Bash", is_repair=True,
            )
            if "no-op" not in gdss.get("result", "").lower():
                rev2 = bt.run_step(
                    "gdss_recheck", repo_dir,
                    "Verify pytest passes and git diff is clean. Return W8 score, verdict, and findings.",
                    "claude-sonnet-5-5", COMPACT_PREAMBLE, "Read,Glob,Grep,Bash",
                    json_schema=AUDITOR_W8_SCHEMA,
                )
                w8_m2, w8_min2 = _extract_w8_from_step(rev2)
                if w8_m2 is not None:
                    w8_mean, w8_min = w8_m2, w8_min2
    elif arm == "D0":
        p1 = bt.run_step(
            "swarm_agent1", repo_dir,
            f"Inspect the repo and describe what needs changing for:\n{t_prompt}",
            "claude-haiku-5-5", EXTENDED_PREAMBLE, "Read,Glob,Grep",
        )
        bt.run_step(
            "swarm_agent2", repo_dir,
            f"Edit files to solve the task based on notes:\n{p1.get('result', '')[:1000]}\nTask: {t_prompt}\n{pytest_hint}",
            "claude-haiku-5-5", EXTENDED_PREAMBLE, "Read,Edit,Write,Bash",
        )
        bt.run_step(
            "swarm_agent3", repo_dir,
            f"Check the modified files, fix anything still failing pytest, and summarize:\n{t_prompt}",
            "claude-haiku-5-5", EXTENDED_PREAMBLE, "Read,Edit,Write,Bash",
        )
    elif arm in ("D1", "D2"):
        plan = bt.run_step(
            "xpree_strategist", repo_dir,
            f"Role: Strategist/Falsifier. Read codebase, list exact target paths, negative controls, and falsifiable edge cases for:\n{t_prompt}",
            "claude-haiku-5-5", EXTENDED_PREAMBLE + " Mindset: Strategist & Falsifier (read-only).", "Read,Glob,Grep",
        )
        bt.run_step(
            "xpree_builder", repo_dir,
            f"Role: Builder. Execute minimal changes covering all edge cases identified:\n{plan.get('result', '')[:1000]}\nTask: {t_prompt}\n{pytest_hint}",
            "claude-haiku-5-5", EXTENDED_PREAMBLE + " Mindset: Builder (red-first test + minimal fix).", "Read,Edit,Write,Bash",
        )
        if arm == "D2" and not bt.exhausted and bt.remaining >= STEP_RESERVE_USD["claude-haiku-5-5"]:
            bt.run_step(
                "xgdss_reductivist", repo_dir,
                f"Role: Reductivist/Falsifier (`xGDSS`). Ground on git diff & pytest; diagnose Overflow/Underflow/Drift/Friction; harden any missing edge check or execute explicit No-op stop if clean.\nTask: {t_prompt}",
                "claude-haiku-5-5", EXTENDED_PREAMBLE + " Mindset: Reductivist & Falsifier.", "Read,Edit,Write,Bash", is_repair=True,
            )
        aud = bt.run_step(
            "xpree_auditor", repo_dir,
            "Role: Auditor (non-writer). Check `git diff`, run `python -B -m pytest -q -p no:cacheprovider`, score W8 (`W >= 0.6`, zero `-1`), and report findings + ACCEPT|REVISE.",
            "claude-haiku-5-5", EXTENDED_PREAMBLE + " Mindset: Auditor (strict non-writer; never weaken gates).", "Read,Glob,Grep,Bash",
            json_schema=AUDITOR_W8_SCHEMA,
        )
        w8_mean, w8_min = _extract_w8_from_step(aud)
        if w8_mean is not None and (w8_mean < 0.6 or w8_min == -1.0) and not bt.exhausted and bt.remaining >= STEP_RESERVE_USD["claude-haiku-5-5"]:
            aud_notes = (aud.get("structured_output") or {}).get("findings") or aud.get("result", "")
            bt.run_step(
                "xpree_repair", repo_dir,
                f"Auditor requested fixes:\n{str(aud_notes)[:800]}\nFix all cited defects and re-run pytest.",
                "claude-haiku-5-5", EXTENDED_PREAMBLE + " Mindset: Builder.", "Read,Edit,Write,Bash", is_repair=True,
            )
            aud2 = bt.run_step(
                "xpree_auditor2", repo_dir,
                "Re-audit `git diff` and pytest. Score W8, verdict, and findings.",
                "claude-haiku-5-5", EXTENDED_PREAMBLE + " Mindset: Auditor.", "Read,Glob,Grep,Bash",
                json_schema=AUDITOR_W8_SCHEMA,
            )
            w8_m2, w8_min2 = _extract_w8_from_step(aud2)
            if w8_m2 is not None:
                w8_mean, w8_min = w8_m2, w8_min2
    else:
        raise ValueError(f"Unknown arm: {arm}")
    return w8_mean, w8_min


def audit_arm_controls() -> dict:
    """Return verified formation control matrix for attribution checks across all 7 arms."""
    arms = {
        "A1": {"models": ["claude-opus-5-5"], "tier": ARM_SPECS["A1"]["tier"], "preamble": "COMPACT", "isolation": list(ISOLATION_FLAGS), "tools": "Read,Edit,Write,Bash", "has_role_mindset": False, "has_w8_gate": False, "has_xgdss": False},
        "A2": {"models": ["claude-haiku-5-5"], "tier": ARM_SPECS["A2"]["tier"], "preamble": "EXTENDED", "isolation": list(ISOLATION_FLAGS), "tools": "Read,Edit,Write,Bash", "has_role_mindset": False, "has_w8_gate": False, "has_xgdss": False},
        "B": {"models": ["claude-opus-5-5", "claude-haiku-5-5", "claude-sonnet-5-5"], "tier": ARM_SPECS["B"]["tier"], "preamble": "COMPACT+EXTENDED", "isolation": list(ISOLATION_FLAGS), "tools": "stratified", "has_role_mindset": True, "has_w8_gate": True, "has_xgdss": False},
        "C": {"models": ["claude-opus-5-5", "claude-haiku-5-5", "claude-sonnet-5-5"], "tier": ARM_SPECS["C"]["tier"], "preamble": "COMPACT+EXTENDED", "isolation": list(ISOLATION_FLAGS), "tools": "stratified", "has_role_mindset": True, "has_w8_gate": True, "has_xgdss": True},
        "D0": {"models": ["claude-haiku-5-5"], "tier": ARM_SPECS["D0"]["tier"], "preamble": "EXTENDED", "isolation": list(ISOLATION_FLAGS), "tools": "Read,Glob,Grep + Read,Edit,Write,Bash", "has_role_mindset": False, "has_w8_gate": False, "has_xgdss": False},
        "D1": {"models": ["claude-haiku-5-5"], "tier": ARM_SPECS["D1"]["tier"], "preamble": "EXTENDED", "isolation": list(ISOLATION_FLAGS), "tools": "Read,Glob,Grep + Read,Edit,Write,Bash", "has_role_mindset": True, "has_w8_gate": True, "has_xgdss": False},
        "D2": {"models": ["claude-haiku-5-5"], "tier": ARM_SPECS["D2"]["tier"], "preamble": "EXTENDED", "isolation": list(ISOLATION_FLAGS), "tools": "Read,Glob,Grep + Read,Edit,Write,Bash", "has_role_mindset": True, "has_w8_gate": True, "has_xgdss": True},
    }
    return {
        "arms": arms,
        "parity_checks": {
            "d0_d1_d2_same_model": len({tuple(arms[a]["models"]) for a in ("D0", "D1", "D2")}) == 1,
            "d0_d1_d2_same_tier": len({arms[a]["tier"] for a in ("D0", "D1", "D2")}) == 1,
            "d0_d1_d2_same_preamble": len({arms[a]["preamble"] for a in ("D0", "D1", "D2")}) == 1,
            "d0_d1_d2_same_tools": len({arms[a]["tools"] for a in ("D0", "D1", "D2")}) == 1,
            "all_arms_same_isolation": len({tuple(arms[a]["isolation"]) for a in arms}) == 1,
            "a2_d0_d1_d2_same_model_and_tier": len({(tuple(arms[a]["models"]), arms[a]["tier"], arms[a]["preamble"]) for a in ("A2", "D0", "D1", "D2")}) == 1,
        },
    }


def strip_arm_identifiers(text: str) -> str:
    """Remove arm/model/formation identifiers so external evaluators stay blinded."""
    return ARM_LEAK_RE.sub("[REDACTED]", text)


def export_blinded_bundles(receipts: list[dict], out_dir: Path, seed: int = 0) -> list[dict]:
    """Write arm-stripped bundles for external blinded evaluation + separate blind key."""
    blinded_dir = out_dir / "blinded"
    blinded_dir.mkdir(parents=True, exist_ok=True)
    for stale in blinded_dir.glob("eval_*.json"):
        stale.unlink()
    rng = random.Random(seed)
    order = list(range(len(receipts)))
    rng.shuffle(order)

    key_rows = []
    bundles = []
    for idx, rec_idx in enumerate(order):
        r = receipts[rec_idx]
        digest = hashlib.sha256(f"{seed}:{r['run_id']}:{idx}".encode()).hexdigest()[:10]
        anon_id = f"eval_{digest}"
        bundle = {
            "anon_id": anon_id,
            "task_id": r["task_id"],
            "stratum": r["stratum"],
            "task_prompt": r.get("task_prompt", ""),
            "git_diff": strip_arm_identifiers(r.get("git_diff", "")),
            "l1_l2_pass": r["l1_l2_pass"],
            "pytest_summary": strip_arm_identifiers(" | ".join(r.get("pytest_summary", []))),
        }
        (blinded_dir / f"{anon_id}.json").write_text(json.dumps(bundle, indent=1) + "\n", encoding="utf-8")
        key_rows.append({"anon_id": anon_id, "run_id": r["run_id"], "arm": r["arm"], "task_id": r["task_id"], "seed": r["seed"]})
        bundles.append(bundle)
    (out_dir / "blind_key.json").write_text(json.dumps(key_rows, indent=1) + "\n", encoding="utf-8")
    return bundles


def _repo_head_short() -> str:
    res = subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return res.stdout.strip() or HARNESS_SHA


def run_trial(phase: str, task: dict, arm: str, seed: int, budget_usd: float, seal_sha: str | None = None) -> dict:
    run_id = f"{phase}_{task['task_id']}_{arm}_s{seed}_{int(time.time() * 1000)}"
    spec = ARM_SPECS[arm]
    with tempfile.TemporaryDirectory(prefix=f"ocma1_{task['task_id']}_{arm}_") as tmp:
        repo_dir = Path(tmp) / "repo"
        base_sha = materialize_repo(task, repo_dir)
        bt = BudgetTracker(budget_usd)
        w8_mean, w8_min = _execute_arm(arm, task, repo_dir, bt)

        # Commit agent edits locally first so untracked files appear in base_sha..result_sha diff
        subprocess.run(["git", "-C", str(repo_dir), "add", "-A"], check=True)
        status = subprocess.run(["git", "-C", str(repo_dir), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        if status:
            subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "-m", f"trial {run_id}"], check=True)
        result_sha = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        diff_out = subprocess.run(
            ["git", "-C", str(repo_dir), "diff", base_sha, result_sha],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        ).stdout

        ev = evaluate_repo(task, repo_dir)
        return {
            "run_id": run_id,
            "phase": phase,
            "arm": arm,
            "task_id": task["task_id"],
            "stratum": task["stratum"],
            "regime": task.get("regime", "unspecified"),
            "task_prompt": task["prompt"],
            "seed": seed,
            "base_sha": base_sha,
            "result_sha": result_sha,
            "harness_sha": HARNESS_SHA,
            "seal_sha": seal_sha or _repo_head_short(),
            "model_substrate": spec["substrate"],
            "context_tier": spec["tier"],
            "budget_usd_cap": budget_usd,
            "requested_budget_usd": round(budget_usd, 6),
            "pricing_snapshot_date": PRICING_DATE,
            "l1_l2_pass": ev["l1_l2_pass"],
            "budget_exhausted": bt.exhausted,
            "steps_skipped_reserve": bt.steps_skipped_reserve,
            "pytest_summary": ev["pytest_summary"],
            "planted_defects_escaped_by_sev": ev["planted_defects_escaped_by_sev"],
            "planted_defects_total_by_sev": ev["planted_defects_total_by_sev"],
            "escaped_defect_ids": ev["escaped_defect_ids"],
            "tokens_uncached_in": bt.tokens_uncached_in,
            "tokens_cache_creation": bt.tokens_cache_creation,
            "tokens_cache_read": bt.tokens_cache_read,
            "tokens_in": bt.tokens_in,
            "tokens_out": bt.tokens_out,
            "tokens_thinking": bt.tokens_thinking,
            "tokens_total": bt.tokens_in + bt.tokens_out,
            "cost_usd": round(bt.cost_usd, 6),
            "budget_overshoot_usd": round(max(0.0, bt.cost_usd - budget_usd), 6),
            "step_overshoot_max_usd": round(bt.step_overshoot_max_usd, 6),
            "repair_cost_usd": round(bt.repair_cost_usd, 6),
            "wall_s": round(bt.wall_s, 3),
            "owner_interventions": 0,
            "internal_W8_mean": w8_mean,
            "internal_W8_min_factor": w8_min,
            "blinded_external_verdict": "PENDING",
            "blinded_W8_by_rater": {},
            "alpha_vs_null": None,
            "git_diff": diff_out,
            "step_logs": bt.logs,
        }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=("pilot", "pilot_v2", "confirmatory"), default="pilot_v2")
    ap.add_argument("--tasks", nargs="+", default=None)
    ap.add_argument("--arms", nargs="+", default=list(ARM_SPECS))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--seeds", nargs="+", type=int, default=None)
    ap.add_argument("--max-budget-usd", type=float, default=1.50)
    ap.add_argument("--max-campaign-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--out-dir", default=str(REPO_ROOT / "evidence" / "ocma1_eval" / "pilot_v2"))
    ap.add_argument("--audit-controls", action="store_true")
    args = ap.parse_args(argv)

    if args.audit_controls:
        print(json.dumps(audit_arm_controls(), indent=2))
        return 0

    seeds = args.seeds if args.seeds is not None else [args.seed]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    receipts_path = out_dir / "receipts.jsonl"
    seal_sha = _repo_head_short()

    tasks = load_tasks(args.phase)
    if args.tasks:
        wanted = set(args.tasks)
        tasks = [t for t in tasks if t["task_id"] in wanted]

    existing: list[dict] = []
    done_pairs: set[tuple[str, str, int]] = set()
    if receipts_path.is_file():
        for ln in receipts_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                rec = json.loads(ln)
                existing.append(rec)
                done_pairs.add((rec["task_id"], rec["arm"], int(rec["seed"])))

    pending: list[tuple[dict, str, int]] = []
    for seed_val in seeds:
        for task in tasks:
            for arm in args.arms:
                if (task["task_id"], arm, seed_val) in done_pairs:
                    print(f"SKIP_EXISTING {task['task_id']} {arm} s{seed_val}")
                else:
                    pending.append((task, arm, seed_val))

    campaign_spent = sum(float(r.get("cost_usd") or 0.0) for r in existing)
    lock = threading.Lock()
    halted = False

    def _run_one(item: tuple[dict, str, int]) -> dict | None:
        nonlocal campaign_spent, halted
        task, arm, seed_val = item
        with lock:
            if halted:
                return None
            if args.max_campaign_usd is not None and campaign_spent >= args.max_campaign_usd:
                halted = True
                print(f"CAMPAIGN_CAP_REACHED spent=${campaign_spent:.4f} >= ${args.max_campaign_usd:.2f}", flush=True)
                return None
            print(f"RUN {task['task_id']} arm={arm} s={seed_val} cap=${args.max_budget_usd:.2f}", flush=True)
        rec = run_trial(args.phase, task, arm, seed_val, args.max_budget_usd, seal_sha=seal_sha)
        with lock:
            with receipts_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            existing.append(rec)
            campaign_spent += float(rec["cost_usd"])
            print(
                f"DONE {task['task_id']} arm={arm} s={seed_val} pass={rec['l1_l2_pass']} "
                f"cost=${rec['cost_usd']:.4f} over=${rec['budget_overshoot_usd']:.4f} "
                f"tok={rec['tokens_total']} w8={rec['internal_W8_mean']} bex={rec['budget_exhausted']}",
                flush=True,
            )
        return rec

    if args.workers <= 1:
        for item in pending:
            if halted:
                break
            _run_one(item)
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = [pool.submit(_run_one, item) for item in pending]
            for f in as_completed(futs):
                f.result()

    export_blinded_bundles(existing, out_dir, seed=seeds[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
