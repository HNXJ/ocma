#!/usr/bin/env python3
"""Recover firewall-compliant task cost, token, wall-time, and human-intervention telemetry on a local host."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEPLOY_CUTOFF_ISO = "2026-12-08T16:46:00Z"
ACTIVE_GAP_CAP_S = 300.0

AUTO_STRING_PREFIXES = (
    "<task-notification>",
    "<local-command-stdout>",
    "<system-reminder>",
    "[Earlier usage-limit notes no longer apply.",
)
AUTO_ARRAY_TEXT_PREFIXES = (
    "<system-reminder>",
    "<task-notification>",
    "<local-command-",
)


def parse_iso_utc(ts: str | None) -> float | None:
    """Parse an ISO-8601 timestamp string into epoch seconds; one without a zone is read as UTC."""
    if not ts or not isinstance(ts, str):
        return None
    try:
        when = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return (when if when.tzinfo else when.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        return None


def active_wall_seconds(timestamps: list[float], cap_s: float = ACTIVE_GAP_CAP_S) -> float:
    """Sum inter-event intervals <= cap_s over sorted epoch timestamps."""
    if len(timestamps) < 2:
        return 0.0
    ordered = sorted(timestamps)
    return sum(min(b - a, cap_s) for a, b in zip(ordered, ordered[1:]) if b > a and (b - a) <= cap_s)


def normalize_repo(
    cwd: str | None,
    fallback: str | None = None,
    repo_map: list[tuple[str, str]] | None = None,
) -> str:
    """Deterministically map a workspace path or directory slug to a repository label."""
    raw = (cwd or fallback or "").strip()
    if not raw:
        return "other_or_scratch"
    low = raw.lower()
    if repo_map:
        for needle, label in repo_map:
            if needle.lower() in low:
                return label
    # Generic fallback: extract final path/slug segment without hardcoding private repos.
    cleaned = raw.replace("\\", "/").rstrip("/")
    tail = cleaned.split("/")[-1] if "/" in cleaned else cleaned
    if tail.startswith("-"):
        parts = [p for p in tail.split("-") if p]
        if parts:
            tail = parts[-1]
    return tail.lower() or "other_or_scratch"


def normalize_agy_title(
    title: str | None,
    repo_map: list[tuple[str, str]] | None = None,
) -> str:
    """Map an Antigravity root annotation title to a repository bucket."""
    t = (title or "").lower()
    if repo_map:
        for needle, label in repo_map:
            if needle.lower() in t:
                return label
    return "other_or_scratch"


def classify_claude_user_row(rec: dict[str, Any]) -> str:
    """Classify a Claude Code `type == 'user'` record without retaining any text."""
    if rec.get("isSidechain"):
        return "automated_sidechain"
    if rec.get("isMeta"):
        return "automated_meta"
    if rec.get("isCompactSummary"):
        return "automated_compact_summary"
    if "toolUseResult" in rec or "sourceToolAssistantUUID" in rec:
        return "automated_tool_result"

    msg = rec.get("message")
    if not isinstance(msg, dict):
        return "automated_empty"
    content = msg.get("content")

    if isinstance(content, str):
        stripped = content.lstrip()
        if not stripped:
            return "automated_empty"
        if stripped.startswith(AUTO_STRING_PREFIXES):
            return "automated_system_tag"
        if stripped.startswith("<command-name>/"):
            return "slash_command"
        if stripped.startswith("[Request interrupted by user"):
            return "user_interrupt"
        return "human_intervention"

    if isinstance(content, list):
        has_human = False
        has_slash = False
        has_interrupt = False
        for blk in content:
            if not isinstance(blk, dict):
                continue
            btype = blk.get("type")
            if btype == "tool_result":
                continue
            if btype == "image":
                has_human = True
            elif btype == "text":
                txt = (blk.get("text") or "").lstrip()
                if not txt or txt.startswith(AUTO_ARRAY_TEXT_PREFIXES):
                    continue
                if txt.startswith("<command-name>/"):
                    has_slash = True
                elif txt.startswith("[Request interrupted by user"):
                    has_interrupt = True
                else:
                    has_human = True
        if has_human:
            return "human_intervention"
        if has_interrupt:
            return "user_interrupt"
        if has_slash:
            return "slash_command"
        return "automated_tool_result"

    return "automated_empty"


def _empty_token_bucket() -> dict[str, int]:
    return {
        "unique_messages": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_input_tokens": 0,
        "cache_creation_ephemeral_5m": 0,
        "cache_creation_ephemeral_1h": 0,
    }


def _add_tokens(dst: dict[str, int], u: dict[str, Any]) -> None:
    dst["unique_messages"] += 1
    dst["input_tokens"] += int(u.get("input_tokens") or 0)
    dst["output_tokens"] += int(u.get("output_tokens") or 0)
    dst["cache_read_input_tokens"] += int(u.get("cache_read_input_tokens") or 0)
    cc = u.get("cache_creation") or {}
    if isinstance(cc, dict) and (cc.get("ephemeral_5m_input_tokens") or cc.get("ephemeral_1h_input_tokens")):
        dst["cache_creation_ephemeral_5m"] += int(cc.get("ephemeral_5m_input_tokens") or 0)
        dst["cache_creation_ephemeral_1h"] += int(cc.get("ephemeral_1h_input_tokens") or 0)
    else:
        dst["cache_creation_ephemeral_1h"] += int(u.get("cache_creation_input_tokens") or 0)


def _scan_claude_jsonl(path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any] | None, dict[str, int], list[float], list[float], str | None, int]:
    """Scan one Claude `.jsonl` transcript returning deduplicated assistant usage and intervention counts."""
    dedup_msgs: dict[str, dict[str, Any]] = {}
    last_cost_state: dict[str, Any] | None = None
    user_counts: dict[str, int] = defaultdict(int)
    all_ts: list[float] = []
    human_ts: list[float] = []
    first_cwd: str | None = None
    malformed = 0

    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                rec = None
            if not isinstance(rec, dict):
                malformed += 1
                continue

            if not first_cwd and isinstance(rec.get("cwd"), str) and rec.get("cwd"):
                first_cwd = rec["cwd"]

            ts_epoch = parse_iso_utc(rec.get("timestamp"))
            if ts_epoch is not None:
                all_ts.append(ts_epoch)

            rtype = rec.get("type")
            if rtype == "cost-state":
                last_cost_state = rec
            elif rtype == "assistant":
                if rec.get("isApiErrorMessage"):
                    continue
                msg = rec.get("message")
                if not isinstance(msg, dict):
                    continue
                model = msg.get("model")
                mid = msg.get("id")
                usage = msg.get("usage")
                if not mid or not model or model == "<synthetic>" or not isinstance(usage, dict):
                    continue
                # Keep LAST record per message.id to avoid 2.63x streaming inflation
                dedup_msgs[mid] = {
                    "model": model,
                    "usage": usage,
                    "ts_epoch": ts_epoch,
                }
            elif rtype == "user":
                cls = classify_claude_user_row(rec)
                user_counts[cls] += 1
                if cls == "human_intervention" and ts_epoch is not None:
                    human_ts.append(ts_epoch)

    return dedup_msgs, last_cost_state, dict(user_counts), all_ts, human_ts, first_cwd, malformed


def collect_claude_telemetry(
    projects_root: Path,
    cutoff_epoch: float,
    repo_map: list[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Aggregate firewall-compliant Claude Code telemetry across all project directories.

    A message is counted once, in the first file that holds it: a resumed or forked session copies earlier messages,
    with their ids, into its own transcript. Messages without a timestamp count as pre-deploy.
    """
    by_repo: dict[str, dict[str, Any]] = {}
    counted: set[str] = set()

    def _tally(r: dict[str, Any], msgs: dict[str, dict[str, Any]]) -> None:
        for mid, info in msgs.items():
            if mid in counted:
                continue
            counted.add(mid)
            te = info["ts_epoch"]
            period = "post" if te is not None and te >= cutoff_epoch else "pre"
            for bucket in (r["dedup_tokens"], r["models"][info["model"]], r[f"dedup_tokens_{period}_deploy"]):
                _add_tokens(bucket, info["usage"])

    def _repo_rec(repo: str) -> dict[str, Any]:
        if repo not in by_repo:
            by_repo[repo] = {
                "top_sessions": 0,
                "sessions_with_cost_state": 0,
                "subagent_files": 0,
                "cost_state_usd": 0.0,
                "cost_state_total_duration_s": 0.0,
                "cost_state_api_duration_s": 0.0,
                "cost_state_tool_duration_s": 0.0,
                "active_wall_s": 0.0,
                "human_interventions": 0,
                "human_interventions_pre_deploy": 0,
                "human_interventions_post_deploy": 0,
                "slash_commands": 0,
                "user_interrupts": 0,
                "dedup_tokens": _empty_token_bucket(),
                "dedup_tokens_pre_deploy": _empty_token_bucket(),
                "dedup_tokens_post_deploy": _empty_token_bucket(),
                "models": defaultdict(_empty_token_bucket),
            }
        return by_repo[repo]

    if not projects_root.exists():
        return {"total_files": 0, "malformed_lines": 0, "by_repo": {}}

    total_files = malformed_lines = 0
    seen_files: set[Path] = set()
    for proj_dir in sorted(projects_root.iterdir()):
        if not proj_dir.is_dir():
            continue
        for top_file in sorted(proj_dir.glob("*.jsonl")):
            total_files += 1
            seen_files.add(top_file)
            dedup_msgs, cost_state, ucounts, ts_list, h_ts, first_cwd, bad = _scan_claude_jsonl(top_file)
            malformed_lines += bad
            repo = normalize_repo(first_cwd, proj_dir.name, repo_map=repo_map)
            r = _repo_rec(repo)
            r["top_sessions"] += 1
            r["human_interventions"] += ucounts.get("human_intervention", 0)
            r["slash_commands"] += ucounts.get("slash_command", 0)
            r["user_interrupts"] += ucounts.get("user_interrupt", 0)
            for t in h_ts:
                if t >= cutoff_epoch:
                    r["human_interventions_post_deploy"] += 1
                else:
                    r["human_interventions_pre_deploy"] += 1

            session_ts = list(ts_list)
            _tally(r, dedup_msgs)

            if cost_state is not None:
                r["sessions_with_cost_state"] += 1
                r["cost_state_usd"] += float(cost_state.get("totalCostUSD") or 0.0)
                r["cost_state_total_duration_s"] += float(cost_state.get("totalDuration") or 0.0) / 1000.0
                r["cost_state_api_duration_s"] += float(cost_state.get("totalAPIDuration") or 0.0) / 1000.0
                r["cost_state_tool_duration_s"] += float(cost_state.get("totalToolDuration") or 0.0) / 1000.0

            sub_dir = proj_dir / top_file.stem / "subagents"
            if sub_dir.is_dir():
                for sub_file in sorted(sub_dir.glob("*.jsonl")):
                    total_files += 1
                    seen_files.add(sub_file)
                    r["subagent_files"] += 1
                    s_msgs, _, _, s_ts, _, _, bad = _scan_claude_jsonl(sub_file)
                    malformed_lines += bad
                    session_ts.extend(s_ts)
                    _tally(r, s_msgs)

            r["active_wall_s"] += active_wall_seconds(session_ts)

        # Capture any orphan subagent .jsonl files whose parent top-level .jsonl is absent
        for any_file in sorted(proj_dir.rglob("*.jsonl")):
            if any_file in seen_files:
                continue
            total_files += 1
            seen_files.add(any_file)
            s_msgs, _, _, s_ts, _, s_cwd, bad = _scan_claude_jsonl(any_file)
            malformed_lines += bad
            repo = normalize_repo(s_cwd, proj_dir.name, repo_map=repo_map)
            r = _repo_rec(repo)
            r["subagent_files"] += 1
            r["active_wall_s"] += active_wall_seconds(s_ts)
            _tally(r, s_msgs)

    for rec in by_repo.values():
        rec["cost_state_usd"] = round(rec["cost_state_usd"], 6)
        rec["cost_state_total_duration_s"] = round(rec["cost_state_total_duration_s"], 2)
        rec["cost_state_api_duration_s"] = round(rec["cost_state_api_duration_s"], 2)
        rec["cost_state_tool_duration_s"] = round(rec["cost_state_tool_duration_s"], 2)
        rec["active_wall_s"] = round(rec["active_wall_s"], 2)
        rec["models"] = dict(rec["models"])

    return {"total_files": total_files, "malformed_lines": malformed_lines, "by_repo": by_repo}


def _parse_pbtxt_title(path: Path) -> str | None:
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r'title[:]\s*"([^"]*)"', raw)
    return m.group(1) if m else None


def collect_antigravity_telemetry(
    agy_root: Path,
    cutoff_epoch: float,
    repo_map: list[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Aggregate firewall-compliant Antigravity telemetry across root and subagent conversations."""
    brain_dir = agy_root / "brain"
    ann_dir = agy_root / "annotations"
    if not brain_dir.exists():
        return {"total_conversations": 0, "by_repo": {}}

    convs: dict[str, dict[str, Any]] = {}
    for d in sorted(brain_dir.iterdir()):
        tpath = d / ".system_generated" / "logs" / "transcript.jsonl"
        if not d.is_dir() or not tpath.exists():
            continue
        cid = d.name
        parent_root: str | None = None
        is_root = False
        user_ts: list[float] = []
        all_ts: list[float] = []
        planner_rows: list[dict[str, Any]] = []
        checkpoint_rows: list[dict[str, Any]] = []

        with tpath.open("r", encoding="utf-8", errors="replace") as fh:
            for idx, line in enumerate(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue
                rtype = rec.get("type")
                ts_epoch = parse_iso_utc(rec.get("created_at"))
                if ts_epoch is not None:
                    all_ts.append(ts_epoch)
                if idx == 0:
                    if rtype == "USER_INPUT":
                        is_root = True
                    elif rtype == "SYSTEM_MESSAGE":
                        if isinstance(rec.get("sender"), str):
                            parent_root = rec["sender"]
                        elif isinstance(rec.get("content"), str):
                            m_send = re.search(r"sender=([0-9a-f-]{36})", rec["content"])
                            if m_send:
                                parent_root = m_send.group(1)
                if rtype == "USER_INPUT" and ts_epoch is not None:
                    user_ts.append(ts_epoch)
                elif rtype == "PLANNER_RESPONSE":
                    planner_rows.append(
                        {
                            "model": rec.get("model") or "unknown",
                            "input_tokens": int(rec.get("input_tokens") or 0),
                            "cache_read_tokens": int(rec.get("cache_read_tokens") or 0),
                            "output_tokens": int(rec.get("output_tokens") or 0),
                            "ts_epoch": ts_epoch,
                        }
                    )
                elif rtype == "CHECKPOINT":
                    checkpoint_rows.append(
                        {
                            "input_tokens": int(rec.get("input_tokens") or 0),
                            "cache_read_tokens": int(rec.get("cache_read_tokens") or 0),
                            "output_tokens": int(rec.get("output_tokens") or 0),
                            "ts_epoch": ts_epoch,
                        }
                    )

        convs[cid] = {
            "is_root": is_root,
            "parent_root": parent_root,
            "user_ts": user_ts,
            "all_ts": all_ts,
            "planner_rows": planner_rows,
            "checkpoint_rows": checkpoint_rows,
        }

    # Resolve root titles
    root_repo: dict[str, str] = {}
    for cid, info in convs.items():
        if info["is_root"]:
            title = _parse_pbtxt_title(ann_dir / f"{cid}.pbtxt")
            root_repo[cid] = normalize_agy_title(title, repo_map=repo_map)

    by_repo: dict[str, dict[str, Any]] = {}

    def _agy_rec(repo: str) -> dict[str, Any]:
        if repo not in by_repo:
            by_repo[repo] = {
                "root_conversations": 0,
                "subagent_conversations": 0,
                "human_interventions": 0,
                "human_interventions_pre_deploy": 0,
                "human_interventions_post_deploy": 0,
                "usd_cost": "NOT_RECORDED",
                "active_wall_s": 0.0,
                "planner_turns": 0,
                "input_tokens": 0,
                "cache_read_tokens": 0,
                "output_tokens": 0,
                "checkpoint_calls": 0,
                "checkpoint_input_tokens": 0,
                "checkpoint_output_tokens": 0,
                "models": defaultdict(lambda: {"turns": 0, "input_tokens": 0, "cache_read_tokens": 0, "output_tokens": 0}),
            }
        return by_repo[repo]

    for cid, info in convs.items():
        root_id = cid if info["is_root"] else info["parent_root"]
        repo = root_repo.get(root_id or "", "other_or_scratch")
        r = _agy_rec(repo)
        if info["is_root"]:
            r["root_conversations"] += 1
        else:
            r["subagent_conversations"] += 1

        r["human_interventions"] += len(info["user_ts"])
        for t in info["user_ts"]:
            if t >= cutoff_epoch:
                r["human_interventions_post_deploy"] += 1
            else:
                r["human_interventions_pre_deploy"] += 1

        r["active_wall_s"] += active_wall_seconds(info["all_ts"])

        for pr in info["planner_rows"]:
            r["planner_turns"] += 1
            r["input_tokens"] += pr["input_tokens"]
            r["cache_read_tokens"] += pr["cache_read_tokens"]
            r["output_tokens"] += pr["output_tokens"]
            m = r["models"][pr["model"]]
            m["turns"] += 1
            m["input_tokens"] += pr["input_tokens"]
            m["cache_read_tokens"] += pr["cache_read_tokens"]
            m["output_tokens"] += pr["output_tokens"]

        for cp in info["checkpoint_rows"]:
            r["checkpoint_calls"] += 1
            r["checkpoint_input_tokens"] += cp["input_tokens"]
            r["checkpoint_output_tokens"] += cp["output_tokens"]

    for rec in by_repo.values():
        rec["active_wall_s"] = round(rec["active_wall_s"], 2)
        rec["models"] = dict(rec["models"])

    return {"total_conversations": len(convs), "by_repo": by_repo}


def recover_all(
    claude_projects: Path | None = None,
    agy_root: Path | None = None,
    cutoff_iso: str = DEPLOY_CUTOFF_ISO,
    host_label: str = "local-host",
    repo_map: list[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Run full firewall-compliant telemetry recovery."""
    cutoff_epoch = parse_iso_utc(cutoff_iso)
    assert cutoff_epoch is not None
    c_root = claude_projects if claude_projects is not None else (Path.home() / ".claude" / "projects")
    a_root = agy_root if agy_root is not None else (Path.home() / ".gemini" / "antigravity")
    claude = collect_claude_telemetry(c_root, cutoff_epoch, repo_map=repo_map)
    antigravity = collect_antigravity_telemetry(a_root, cutoff_epoch, repo_map=repo_map)
    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "host_label": host_label,
        "deploy_cutoff_utc": cutoff_iso,
        "firewall_policy": "numeric_and_structural_only_zero_text_emitted",
        "claude_code": claude,
        "antigravity": antigravity,
    }


def render_markdown(data: dict[str, Any]) -> str:
    """Render concise Markdown summary of recovered host telemetry."""
    host = data.get("host_label", "local-host")
    lines = [
        f"# Host Telemetry Recovery (`{host}`, Firewall-Compliant)",
        "",
        f"- **Generated UTC:** `{data['generated_utc']}`",
        f"- **Consolidation Deploy Cutoff (observational, non-causal):** `{data['deploy_cutoff_utc']}`",
        f"- **Privacy Firewall:** `{data['firewall_policy']}` (zero prompt, assistant, or empirical text emitted)",
        f"- **Unreadable transcript lines (Claude Code):** {data['claude_code']['malformed_lines']}",
        "",
        "## 1. Claude Code (`cost-state` USD + Deduplicated `message.id` Tokens + Filtered Human Interventions)",
        "",
        "| Repo | Top Sess | Sub Files | `cost-state` USD | API Dur (s) | Active Wall (s) | Dedup Msgs | Input + CacheWrite + CacheRead | Output | Human Int. (Pre / Post) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    c_repos = data["claude_code"]["by_repo"]
    for repo in sorted(c_repos):
        r = c_repos[repo]
        dt = r["dedup_tokens"]
        in_tot = dt["input_tokens"] + dt["cache_creation_ephemeral_5m"] + dt["cache_creation_ephemeral_1h"] + dt["cache_read_input_tokens"]
        lines.append(
            f"| `{repo}` | {r['top_sessions']} | {r['subagent_files']} | ${r['cost_state_usd']:.2f} | "
            f"{r['cost_state_api_duration_s']:.1f} | {r['active_wall_s']:.1f} | {dt['unique_messages']:,} | "
            f"{in_tot:,} | {dt['output_tokens']:,} | {r['human_interventions']} ({r['human_interventions_pre_deploy']} / {r['human_interventions_post_deploy']}) |"
        )

    lines.extend(
        [
            "",
            "## 2. Antigravity (`PLANNER_RESPONSE` + `CHECKPOINT` Tokens + `USER_INPUT` Interventions; USD `NOT_RECORDED`)",
            "",
            "| Repo | Roots | Subagents | USD Cost | Active Wall (s) | Planner Turns | Fresh Input | Cache Read | Output | Checkpoint In/Out | Human Int. (Pre / Post) |",
            "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    a_repos = data["antigravity"]["by_repo"]
    for repo in sorted(a_repos):
        r = a_repos[repo]
        lines.append(
            f"| `{repo}` | {r['root_conversations']} | {r['subagent_conversations']} | `NOT_RECORDED` | "
            f"{r['active_wall_s']:.1f} | {r['planner_turns']:,} | {r['input_tokens']:,} | {r['cache_read_tokens']:,} | "
            f"{r['output_tokens']:,} | {r['checkpoint_input_tokens']:,} / {r['checkpoint_output_tokens']:,} | "
            f"{r['human_interventions']} ({r['human_interventions_pre_deploy']} / {r['human_interventions_post_deploy']}) |"
        )

    lines.append("")
    return "\n".join(lines)


def _load_repo_map(path: Path | None) -> list[tuple[str, str]] | None:
    if path is None:
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        return [(str(k), str(v)) for k, v in raw.items()]
    if isinstance(raw, list):
        return [(str(item[0]), str(item[1])) for item in raw]
    raise ValueError("repo-map JSON must be an object or list of [needle, label] pairs")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--md-out", type=Path, required=True)
    parser.add_argument("--claude-projects", type=Path, default=None)
    parser.add_argument("--agy-root", type=Path, default=None)
    parser.add_argument("--cutoff-iso", default=DEPLOY_CUTOFF_ISO)
    parser.add_argument("--host-label", default="local-host")
    parser.add_argument("--repo-map", type=Path, default=None)
    args = parser.parse_args()

    repo_map = _load_repo_map(args.repo_map)
    data = recover_all(
        claude_projects=args.claude_projects,
        agy_root=args.agy_root,
        cutoff_iso=args.cutoff_iso,
        host_label=args.host_label,
        repo_map=repo_map,
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.md_out.write_text(render_markdown(data), encoding="utf-8")
    print(f"TELEMETRY_OK: claude_files={data['claude_code']['total_files']} agy_convs={data['antigravity']['total_conversations']}")


if __name__ == "__main__":
    main()
