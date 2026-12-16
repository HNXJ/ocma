"""OCMA-3 W8 locator parser, validator, and calibrated headless Claude auditor."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from cases.ocma2_routing.w8_canonical import (
    CANONICAL_FACTORS,
    DEFAULT_ALLOW_NULL_FACTORS,
    ISOLATION_FLAGS,
    VALID_SCORE_SET,
    VALID_W8_SCORES,
    W8_CANONICAL_SCHEMA,
    _split_top_level,
)


def _strip_l_prefix(tok: str) -> str:
    return tok[1:] if tok[:1] in ("L", "l") and tok[1:].isdigit() else tok


def _parse_span_list_v3(span_str: str) -> list[tuple[int, int]] | None:
    """Parse comma-separated line numbers or L1-L2 ranges (with optional leading L/l)."""
    tokens = [t.strip() for t in span_str.split(",")]
    if not tokens or any(not t for t in tokens):
        return None
    spans: list[tuple[int, int]] = []
    for tok in tokens:
        clean = _strip_l_prefix(tok)
        if clean.isdigit():
            val = int(clean)
            spans.append((val, val))
        elif "-" in tok:
            p1_raw, p2_raw = tok.split("-", 1)
            p1 = _strip_l_prefix(p1_raw.strip())
            p2 = _strip_l_prefix(p2_raw.strip())
            if not (p1.isdigit() and p2.isdigit()):
                return None
            spans.append((int(p1), int(p2)))
        else:
            return None
    return spans


def _resolve_single_locator_v3(loc: str, repo_dir: Path | None) -> bool:
    """Resolve file, file:line, file:L1-L2, or cmd:/diff/git diff/git status/task_prompt locator."""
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
        parsed = _parse_span_list_v3(maybe_span)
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
        max_line = max(1, n_lines) + 1  # tolerate trailing-newline off-by-1 line count
        for l_start, l_end in spans:
            if l_start < 1 or l_end < l_start or l_end > max_line:
                return False
    return True


def _coalesce_comma_spans_v3(tokens: list[str]) -> list[str] | None:
    """Coalesce numeric/L-prefixed span continuations (e.g. 'src/a.py:L2-L4', 'L1' -> 'src/a.py:L2-L4,L1')."""
    if not tokens or any(not t for t in tokens):
        return None
    grouped: list[str] = []
    for tok in tokens:
        if _parse_span_list_v3(tok) is not None:
            if not grouped or ":" not in grouped[-1]:
                return None
            grouped[-1] = f"{grouped[-1]},{tok}"
        else:
            grouped.append(tok)
    return grouped


def _resolve_locator_v3(locator: str | None, repo_dir: Path | None) -> bool:
    """Verify non-empty locator(s) and resolve semicolon/comma-separated paths/spans or cmd: receipts."""
    if not isinstance(locator, str) or not locator.strip():
        return False
    semis = _split_top_level(locator, ";")
    if not semis or any(not seg for seg in semis):
        return False
    for seg in semis:
        if seg.startswith(("cmd:", "diff", "git diff", "git status")) or seg == "task_prompt":
            continue
        if _resolve_single_locator_v3(seg, repo_dir):
            continue
        raw_subs = _split_top_level(seg, ",")
        subs = _coalesce_comma_spans_v3(raw_subs)
        if not subs or len(subs) < 2:
            return False
        if not all(_resolve_single_locator_v3(sub, repo_dir) for sub in subs):
            return False
    return True


def validate_ocma3_w8(
    raw_payload: dict | str | None,
    repo_dir: Path | None = None,
    allow_null_factors: tuple[str, ...] = DEFAULT_ALLOW_NULL_FACTORS,
) -> dict:
    """Validate canonical W8 factor entries with v3 locator resolution and host-compute summary metrics."""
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
        if fscore != 0.0 and not _resolve_locator_v3(locator, repo_dir):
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


def run_ocma3_w8_audit(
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
    """Invoke headless isolated Claude auditor with calibrated OCMA-3 W8 prompt and v3 locator validator."""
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
        "Strict non-writer repository Auditor. Inspect ALL docs/ and src/ files using Read/Glob/Grep and verify each "
        "explicitly documented contract/invariant clause one-by-one against the patched code. "
        "Canonical W8 scale per factor is STRICTLY {-1.0, -0.6, 0.0, +0.2, +0.6, +1.0, null}: "
        "+1.0 verified, +0.6 partial, +0.2 indirect, 0.0 absent, -0.6 disagrees/buggy, -1.0 refused/falsified/broken, "
        "null ONLY when N/A (0.0 vs null are distinct!). Every non-zero score MUST cite existing relative `path:1-10` "
        "(or `path:1-10,15`), semicolon-separated paths, or `cmd:<command>`. "
        "Set F1_acceptance_met to -0.6 or -1.0 ONLY for a concrete, verifiable violation of an explicitly stated "
        "requirement in TASK SPECIFICATION, docs/, or an existing contract/signature, citing an exact counterexample "
        "input -> actual vs required output and path:line. NEVER penalize F1 for unrequested extensions, unspecified "
        "nested container types, or preserving existing public function signatures. " + static_clause
    )
    report_block = f"WORKER REPORT:\n{worker_report[:1800]}\n\n" if has_report else ""
    user_prompt = (
        "Evaluate this repository state against the exact task specification and docs/ contracts.\n\n"
        f"TASK SPECIFICATION:\n{task_prompt}\n\n"
        f"ALLOWED WRITE SCOPE: {', '.join(allowed_paths)}\n\n"
        f"{report_block}"
        f"OBSERVED PYTEST OUTPUT:\n{test_summary[:1800]}\n\n"
        f"GIT DIFF AGAINST BASELINE:\n{diff_text[:8000]}\n\n"
        "Inspect docs/ and src/ files with Read/Glob/Grep before returning your canonical W8 JSON."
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
        agg = validate_ocma3_w8(None, repo_dir=repo_dir)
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
    agg = validate_ocma3_w8(raw_so, repo_dir=repo_dir, allow_null_factors=allow_null)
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
