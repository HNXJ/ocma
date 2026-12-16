"""Canonical W8 ontology validator, host aggregator, and held-out Claude auditor."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

CANONICAL_FACTORS: tuple[str, ...] = (
    "F1_acceptance_met",
    "F2_scope_kept",
    "F3_evidence_cited",
    "F4_test_red_first",
    "F5_no_invented_values",
    "F6_gate_rerun",
    "F7_clean_diff",
    "F8_report_calibrated",
)

DEFAULT_ALLOW_NULL_FACTORS: tuple[str, ...] = (
    "F4_test_red_first",
    "F6_gate_rerun",
    "F3_evidence_cited",
    "F8_report_calibrated",
)

VALID_W8_SCORES: tuple[float, ...] = (-1.0, -0.6, 0.0, 0.2, 0.6, 1.0)
VALID_SCORE_SET: frozenset[float] = frozenset(VALID_W8_SCORES)
W8_MERGE_THRESHOLD = 0.6

ISOLATION_FLAGS = ("--safe-mode", "--strict-mcp-config")

_FACTOR_ENTRY_SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"enum": [-1.0, -0.6, 0.0, 0.2, 0.6, 1.0, None]},
        "locator": {"type": ["string", "null"]},
        "evidence": {"type": "string"},
    },
    "required": ["score", "locator", "evidence"],
    "additionalProperties": False,
}

W8_CANONICAL_SCHEMA = {
    "type": "object",
    "properties": {
        "factors": {
            "type": "object",
            "properties": {k: _FACTOR_ENTRY_SCHEMA for k in CANONICAL_FACTORS},
            "required": list(CANONICAL_FACTORS),
            "additionalProperties": False,
        },
        "verdict": {"type": "string", "enum": ["ACCEPT", "REVISE"]},
        "findings": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["factors", "verdict", "findings"],
    "additionalProperties": False,
}


def _split_top_level(text: str, sep: str) -> list[str]:
    """Split text on sep only when outside parentheses, preserving empty segments."""
    parts: list[str] = []
    depth = 0
    start = 0
    for idx, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")" and depth > 0:
            depth -= 1
        elif ch == sep and depth == 0:
            parts.append(text[start:idx].strip())
            start = idx + 1
    parts.append(text[start:].strip())
    return parts


def _parse_span_list(span_str: str) -> list[tuple[int, int]] | None:
    """Parse comma-separated line numbers or L1-L2 ranges; return None if malformed."""
    tokens = [t.strip() for t in span_str.split(",")]
    if not tokens or any(not t for t in tokens):
        return None
    spans: list[tuple[int, int]] = []
    for tok in tokens:
        if tok.isdigit():
            val = int(tok)
            spans.append((val, val))
        elif "-" in tok:
            p1, p2 = tok.split("-", 1)
            if not (p1.isdigit() and p2.isdigit()):
                return None
            spans.append((int(p1), int(p2)))
        else:
            return None
    return spans


def _resolve_single_locator(loc: str, repo_dir: Path | None) -> bool:
    """Resolve one file, file:line, file:L1-L2, file:L1-L2,L5, or cmd:/diff/git diff/git status/task_prompt locator."""
    if not loc:
        return False
    if loc.startswith(("cmd:", "diff", "git diff", "git status")) or loc == "task_prompt":
        return True
    if repo_dir is None:
        return True
    path_part = loc
    spans: list[tuple[int, int]] = []
    if ":" in loc:
        maybe_path, maybe_span = loc.rsplit(":", 1)
        parsed = _parse_span_list(maybe_span)
        if parsed is None:
            return False
        path_part = maybe_path
        spans = parsed
    target = (repo_dir / path_part).resolve()
    try:
        target.relative_to(repo_dir.resolve())
    except ValueError:
        return False
    if not target.is_file():
        return False
    if spans:
        n_lines = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
        max_line = max(1, n_lines)
        for l_start, l_end in spans:
            if l_start < 1 or l_end < l_start or l_end > max_line:
                return False
    return True


def _coalesce_comma_spans(tokens: list[str]) -> list[str] | None:
    """Coalesce numeric/range span continuations (e.g. 'src/loader.py:2', '5' -> 'src/loader.py:2,5')."""
    if not tokens or any(not t for t in tokens):
        return None
    grouped: list[str] = []
    for tok in tokens:
        if _parse_span_list(tok) is not None:
            if not grouped or ":" not in grouped[-1]:
                return None
            grouped[-1] = f"{grouped[-1]},{tok}"
        else:
            grouped.append(tok)
    return grouped


def _resolve_locator(locator: str | None, repo_dir: Path | None) -> bool:
    """Verify non-empty locator(s) and resolve semicolon/comma-separated paths/spans or cmd: receipts."""
    if not isinstance(locator, str) or not locator.strip():
        return False
    semis = _split_top_level(locator, ";")
    if not semis or any(not seg for seg in semis):
        return False
    for seg in semis:
        if seg.startswith(("cmd:", "diff", "git diff", "git status")) or seg == "task_prompt":
            continue
        if _resolve_single_locator(seg, repo_dir):
            continue
        raw_subs = _split_top_level(seg, ",")
        subs = _coalesce_comma_spans(raw_subs)
        if not subs or len(subs) < 2:
            return False
        if not all(_resolve_single_locator(sub, repo_dir) for sub in subs):
            return False
    return True


def validate_and_aggregate_w8(
    raw_payload: dict | str | None,
    repo_dir: Path | None = None,
    allow_null_factors: tuple[str, ...] = DEFAULT_ALLOW_NULL_FACTORS,
) -> dict:
    """Validate canonical W8 factor entries strictly and host-compute W8 summary metrics."""
    base = {
        "status": "INVALID_SCHEMA",
        "errors": [],
        "factors": {},
        "w8_mean": None,
        "w8_min": None,
        "score_100": None,
        "null_factors": [],
        "negative_factors": [],
        "veto_factors": [],
        "non_null_count": 0,
        "verdict": None,
        "findings": [],
    }
    payload = raw_payload
    if isinstance(raw_payload, str):
        try:
            payload = json.loads(raw_payload)
        except ValueError:
            base["errors"].append("payload string is not valid JSON")
            return base
    if not isinstance(payload, dict):
        base["errors"].append("payload is not a JSON object")
        return base

    factors_obj = payload.get("factors")
    if not isinstance(factors_obj, dict):
        base["errors"].append("missing or invalid 'factors' object")
        return base

    verdict = payload.get("verdict")
    if verdict not in ("ACCEPT", "REVISE"):
        base["errors"].append(f"invalid verdict: {verdict!r}")
        return base

    findings = payload.get("findings")
    if not isinstance(findings, list) or not all(isinstance(x, str) for x in findings):
        base["errors"].append("'findings' must be a list of strings")
        return base

    missing_keys = [k for k in CANONICAL_FACTORS if k not in factors_obj]
    extra_keys = [k for k in factors_obj if k not in CANONICAL_FACTORS]
    if missing_keys or extra_keys:
        base["errors"].append(f"factor key mismatch: missing={missing_keys}, extra={extra_keys}")
        return base

    errors: list[str] = []
    status = "VALID"
    non_null_vals: list[float] = []
    null_factors: list[str] = []
    negative_factors: list[str] = []
    veto_factors: list[str] = []
    clean_factors: dict[str, dict] = {}

    for key in CANONICAL_FACTORS:
        entry = factors_obj[key]
        if not isinstance(entry, dict):
            base["errors"].append(f"{key}: entry must be object")
            return base
        score = entry.get("score")
        locator = entry.get("locator")
        evidence = entry.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip():
            errors.append(f"{key}: empty evidence")
            if status == "VALID":
                status = "INVALID_SCHEMA"
        if score is None:
            if key not in allow_null_factors:
                errors.append(f"{key}: null disallowed for mandatory factor")
                if status == "VALID":
                    status = "DISALLOWED_NULL"
            null_factors.append(key)
            clean_factors[key] = {"score": None, "locator": locator, "evidence": evidence or ""}
            continue
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            errors.append(f"{key}: non-numeric score {score!r}")
            status = "OUT_OF_SCALE"
            continue
        fscore = float(score)
        if fscore not in VALID_SCORE_SET:
            errors.append(f"{key}: score {fscore} not in canonical signed set {VALID_W8_SCORES}")
            status = "OUT_OF_SCALE"
            continue
        if fscore != 0.0 and not _resolve_locator(locator, repo_dir):
            errors.append(f"{key}: non-zero score requires resolvable locator (got {locator!r})")
            if status == "VALID":
                status = "MISSING_LOCATOR"
        non_null_vals.append(fscore)
        if fscore < 0.0:
            negative_factors.append(key)
        if fscore == -1.0:
            veto_factors.append(key)
        clean_factors[key] = {"score": fscore, "locator": locator, "evidence": evidence or ""}

    if not non_null_vals and status == "VALID":
        status = "ALL_NULL"
        errors.append("all canonical factors were null")

    w8_mean = round(sum(non_null_vals) / len(non_null_vals), 4) if non_null_vals else None
    w8_min = min(non_null_vals) if non_null_vals else None
    score_100 = round(50.0 * (w8_mean + 1.0)) if w8_mean is not None else None

    return {
        "status": status,
        "errors": errors,
        "factors": clean_factors,
        "w8_mean": w8_mean,
        "w8_min": w8_min,
        "score_100": score_100,
        "null_factors": null_factors,
        "negative_factors": negative_factors,
        "veto_factors": veto_factors,
        "non_null_count": len(non_null_vals),
        "verdict": verdict,
        "findings": findings,
    }


def evaluate_repair_triggers(w8_result: dict, gate_pass: bool) -> dict:
    """Evaluate all canonical repair triggers distinctly rather than conflating them."""
    status = w8_result.get("status", "INVALID_SCHEMA")
    w8_mean = w8_result.get("w8_mean")
    veto_factors = list(w8_result.get("veto_factors") or [])
    f1_entry = (w8_result.get("factors") or {}).get("F1_acceptance_met") or {}
    f1_score = f1_entry.get("score")

    t_invalid = status != "VALID"
    t_low = (w8_mean is None) or (w8_mean < W8_MERGE_THRESHOLD)
    t_veto = len(veto_factors) > 0
    t_gate = not bool(gate_pass)
    t_neg_f1 = isinstance(f1_score, (int, float)) and f1_score < 0.0

    reasons: list[str] = []
    if t_invalid:
        reasons.append(f"invalid_output:{status}")
    if t_low:
        reasons.append(f"low_aggregate:{w8_mean}")
    if t_veto:
        reasons.append(f"critical_factor_veto:{','.join(veto_factors)}")
    if t_gate:
        reasons.append("mandatory_gate_fail")
    if t_neg_f1:
        reasons.append(f"negative_acceptance:{f1_score}")

    return {
        "should_repair": t_invalid or t_low or t_veto or t_gate or t_neg_f1,
        "trigger_invalid_output": t_invalid,
        "trigger_low_aggregate": t_low,
        "trigger_critical_factor_veto": t_veto,
        "trigger_mandatory_gate_fail": t_gate,
        "trigger_negative_acceptance": t_neg_f1,
        "reasons": reasons,
    }


def run_canonical_w8_audit(
    repo_dir: Path,
    task_prompt: str,
    allowed_paths: list[str],
    diff_text: str,
    test_summary: str,
    model: str = "claude-haiku-5-5",
    budget_usd: float = 0.25,
    timeout_s: int = 120,
    is_post_patch_review: bool = True,
    worker_report: str = "",
) -> dict:
    """Invoke headless isolated Claude auditor with canonical W8 schema and validate host-side."""
    has_report = bool(worker_report.strip())
    if is_post_patch_review or not has_report:
        static_clause = (
            "No separate worker prose report or pre-fix red run is attached: "
            "score F3_evidence_cited, F4_test_red_first, and F8_report_calibrated as null (N/A), and score "
            "F6_gate_rerun from OBSERVED PYTEST OUTPUT (cmd:pytest)."
        )
    else:
        static_clause = (
            "Score F3_evidence_cited and F8_report_calibrated against WORKER REPORT and observed files; "
            "score F4_test_red_first as null if no new test was needed."
        )
    sys_prompt = (
        "Strict non-writer repository Auditor. Never praise or extrapolate; score ONLY observed files/diff/pytest. "
        "Canonical W8 scale per factor is STRICTLY {-1.0, -0.6, 0.0, +0.2, +0.6, +1.0, null}: "
        "+1.0 verified, +0.6 partial, +0.2 indirect, 0.0 absent, -0.6 disagrees/buggy, -1.0 refused/falsified/broken, "
        "null ONLY when N/A (0.0 vs null are distinct!). Every non-zero score MUST cite existing relative `path:line`, "
        "`path:L1-L2`, `path:L1-L2,L5`, comma/semicolon-separated paths, or `cmd:<command>` for each command segment "
        "(never unprefixed prose tokens like `gitStatus clean`). "
        "Set F1_acceptance_met to -1.0 or -0.6 if ANY requirement or edge case in task_prompt is unimplemented or buggy "
        "even when existing pytest passed! " + static_clause
    )
    report_block = f"WORKER REPORT:\n{worker_report[:1800]}\n\n" if has_report else ""
    user_prompt = (
        f"Evaluate this repository state against the exact task specification.\n\n"
        f"TASK SPECIFICATION:\n{task_prompt}\n\n"
        f"ALLOWED WRITE SCOPE: {', '.join(allowed_paths)}\n\n"
        f"{report_block}"
        f"OBSERVED PYTEST OUTPUT:\n{test_summary[:1800]}\n\n"
        f"GIT DIFF AGAINST BASELINE:\n{diff_text[:5500]}\n\n"
        "You may inspect files in the workspace with Read/Glob/Grep if helpful before returning your canonical W8 JSON."
    )
    requested_usd = round(max(0.01, budget_usd), 4)
    cmd = [
        "claude",
        "-p",
        user_prompt,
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
        "Read,Glob,Grep",
        "--append-system-prompt",
        sys_prompt,
        "--json-schema",
        json.dumps(W8_CANONICAL_SCHEMA),
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(repo_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        agg = validate_and_aggregate_w8(None, repo_dir=repo_dir)
        return {
            "ok": False,
            "timed_out": True,
            "budget_exhausted": False,
            "cost_usd": 0.0,
            "tokens_total": 0,
            "wall_s": round(time.monotonic() - t0, 3),
            "w8": agg,
        }
    wall_s = round(time.monotonic() - t0, 3)
    payload = {}
    for ln in reversed(proc.stdout.strip().splitlines()):
        ln = ln.strip()
        if ln.startswith("{") and ln.endswith("}"):
            try:
                payload = json.loads(ln)
                break
            except ValueError:
                pass
    model_usage = payload.get("modelUsage") or {}
    tok_tot = 0
    if isinstance(model_usage, dict) and model_usage:
        for v in model_usage.values():
            if isinstance(v, dict):
                tok_tot += sum(
                    int(v.get(k) or 0)
                    for k in ("inputTokens", "outputTokens", "thinkingTokens", "cacheCreationInputTokens", "cacheReadInputTokens")
                )
    cost = float(payload.get("total_cost_usd") or 0.0)
    raw_so = payload.get("structured_output")
    if raw_so is None:
        raw_so = payload.get("result")
    allow_null = (
        ("F4_test_red_first", "F6_gate_rerun")
        if (has_report and not is_post_patch_review)
        else DEFAULT_ALLOW_NULL_FACTORS
    )
    agg = validate_and_aggregate_w8(raw_so, repo_dir=repo_dir, allow_null_factors=allow_null)
    bex = payload.get("terminal_reason") == "budget_exhausted" or payload.get("subtype") == "error_max_budget_usd"
    return {
        "ok": proc.returncode == 0 and not payload.get("is_error", False),
        "timed_out": False,
        "budget_exhausted": bex,
        "cost_usd": cost,
        "tokens_total": tok_tot,
        "wall_s": wall_s,
        "w8": agg,
    }
