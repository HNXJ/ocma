#!/usr/bin/env python3
"""Unit tests for firewall-compliant host telemetry recovery."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recover_host_telemetry as rht


def test_claude_dedup_keeps_last_message_and_splits_ttl(tmp_path: Path) -> None:
    proj = tmp_path / "claude" / "workspace-project_alpha"
    proj.mkdir(parents=True)
    session = proj / "sess1.jsonl"
    rows = [
        {"type": "user", "timestamp": "2026-12-08T15:00:00Z", "cwd": "/workspace/project_alpha", "message": {"content": "Fix bug"}},
        # Streaming chunk 1 (should be overwritten by chunk 2 with same message.id)
        {
            "type": "assistant",
            "timestamp": "2026-12-08T15:00:10Z",
            "message": {
                "id": "msg_1",
                "model": "claude-sonnet-5-5",
                "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100, "cache_creation": {"ephemeral_1h_input_tokens": 50, "ephemeral_5m_input_tokens": 0}},
            },
        },
        # Streaming chunk 2 (last wins)
        {
            "type": "assistant",
            "timestamp": "2026-12-08T15:00:12Z",
            "message": {
                "id": "msg_1",
                "model": "claude-sonnet-5-5",
                "usage": {"input_tokens": 10, "output_tokens": 25, "cache_read_input_tokens": 100, "cache_creation": {"ephemeral_1h_input_tokens": 50, "ephemeral_5m_input_tokens": 0}},
            },
        },
        # Synthetic model should be ignored
        {
            "type": "assistant",
            "timestamp": "2026-12-08T15:00:15Z",
            "message": {"id": "msg_syn", "model": "<synthetic>", "usage": {"input_tokens": 999, "output_tokens": 999}},
        },
        {"type": "cost-state", "totalCostUSD": 0.42, "totalDuration": 12000, "totalAPIDuration": 9000, "totalToolDuration": 3000},
    ]
    session.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    repo_map = [("project_alpha", "project_alpha")]
    res = rht.collect_claude_telemetry(tmp_path / "claude", rht.parse_iso_utc(rht.DEPLOY_CUTOFF_ISO), repo_map=repo_map)
    rec = res["by_repo"]["project_alpha"]
    assert rec["dedup_tokens"]["unique_messages"] == 1
    assert rec["dedup_tokens"]["output_tokens"] == 25
    assert rec["dedup_tokens"]["cache_creation_ephemeral_1h"] == 50
    assert rec["cost_state_usd"] == 0.42
    assert rec["human_interventions"] == 1
    assert rec["human_interventions_pre_deploy"] == 1


def test_claude_user_classifier_exclusions_and_mixed_arrays() -> None:
    assert rht.classify_claude_user_row({"isSidechain": True, "message": {"content": "sub"}}) == "automated_sidechain"
    assert rht.classify_claude_user_row({"isMeta": True, "message": {"content": "meta"}}) == "automated_meta"
    assert rht.classify_claude_user_row({"isCompactSummary": True, "message": {"content": "continued"}}) == "automated_compact_summary"
    assert rht.classify_claude_user_row({"toolUseResult": {}, "message": {"content": [{"type": "tool_result"}]}}) == "automated_tool_result"
    assert rht.classify_claude_user_row({"message": {"content": "<task-notification>done</task-notification>"}}) == "automated_system_tag"
    assert rht.classify_claude_user_row({"message": {"content": "<command-name>/compact</command-name>"}}) == "slash_command"
    # Mixed array with system-reminder + genuine human text MUST count as human_intervention
    mixed = {"message": {"content": [{"type": "text", "text": "<system-reminder>note</system-reminder>"}, {"type": "text", "text": "push dev now"}]}}
    assert rht.classify_claude_user_row(mixed) == "human_intervention"


def test_zero_text_firewall_emits_no_content(tmp_path: Path) -> None:
    proj = tmp_path / "claude" / "workspace-private_repo"
    proj.mkdir(parents=True)
    secret = "CONFIDENTIAL_EMPIRICAL_VALUE_987654"
    rows = [
        {"type": "user", "timestamp": "2026-12-08T18:00:00Z", "cwd": "/workspace/private_repo", "message": {"content": secret}},
        {
            "type": "assistant",
            "timestamp": "2026-12-08T18:00:10Z",
            "message": {"id": "m1", "model": "claude-opus-5-5", "content": [{"type": "text", "text": secret}], "usage": {"input_tokens": 5, "output_tokens": 7}},
        },
        {"type": "cost-state", "totalCostUSD": 1.23, "totalDuration": 5000, "totalAPIDuration": 4000, "totalToolDuration": 1000},
    ]
    (proj / "priv1.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    out = rht.recover_all(
        claude_projects=tmp_path / "claude",
        agy_root=tmp_path / "agy",
        repo_map=[("private_repo", "private_repo")],
    )
    serialized = json.dumps(out) + rht.render_markdown(out)
    assert secret not in serialized
    assert out["claude_code"]["by_repo"]["private_repo"]["cost_state_usd"] == 1.23
    assert out["claude_code"]["by_repo"]["private_repo"]["human_interventions_post_deploy"] == 1


def test_message_repeated_in_another_file_counts_once_and_bad_lines_are_counted(tmp_path: Path) -> None:
    """A resumed or forked session copies earlier messages, with their ids, into its own transcript."""
    proj = tmp_path / "workspace-alpha"
    proj.mkdir()
    row = {"type": "assistant", "timestamp": "2026-12-08T15:00:10Z",
           "message": {"id": "msg_1", "model": "m", "usage": {"input_tokens": 100, "output_tokens": 1}}}
    (proj / "a.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    (proj / "b.jsonl").write_text(json.dumps(row) + "\n{broken\n[1]\n", encoding="utf-8")
    res = rht.collect_claude_telemetry(tmp_path, 0.0)
    (rec,) = res["by_repo"].values()
    assert (rec["dedup_tokens"]["unique_messages"], rec["dedup_tokens"]["input_tokens"]) == (1, 100)
    assert rec["models"]["m"]["unique_messages"] == 1
    assert res["malformed_lines"] == 2


def test_timestamp_without_a_zone_is_utc(monkeypatch) -> None:
    monkeypatch.setenv("TZ", "America/Chicago")  # on a UTC host a local reading would pass unnoticed
    time.tzset()
    try:
        assert rht.parse_iso_utc("2026-12-08T16:46:00") == rht.parse_iso_utc("2026-12-08T16:46:00Z")
    finally:
        monkeypatch.undo()
        time.tzset()
