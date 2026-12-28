"""Validation and public-boundary tests for the dmlx-moe-delta research package."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _load_json(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def _build_firewall_regex() -> re.Pattern[str]:
    # Build tokens dynamically so this test file does not contain literal leak strings.
    private_repos = "|".join(
        [
            "jar" + "ness",
            "jy" + "nx",
            "ocma-" + "private",
            "omis" + "sion",
            "hny" + "xj",
        ]
    )
    hosts = "|".join(["vm" + "ac", "vl" + "ix", "vwin" + "-pc"])
    local_paths = r"/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|/mnt/[a-z]/"
    tokens = r"\b(?:ghp_|gho_|github_pat_)[A-Za-z0-9_]+"
    g_series = r"ocma[-_ ]?g[0-9]+"
    return re.compile(rf"({private_repos}|{hosts}|{local_paths}|{tokens}|{g_series})", re.IGNORECASE)


def _scan_firewall(text: str, label: str = "<mem>") -> list[str]:
    pattern = _build_firewall_regex()
    hits: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        m = pattern.search(line)
        if m:
            hits.append(f"{label}:{lineno}: {m.group(0)!r}")
    return hits


def _validate_trajectory_pair(record: dict) -> list[str]:
    errors: list[str] = []
    required_top = {
        "schema_version",
        "pair_id",
        "pair_type",
        "split",
        "context",
        "chosen",
        "rejected",
        "contrast_dimension",
        "eval_leakage_checked",
        "provenance",
    }
    missing = required_top - set(record.keys())
    if missing:
        errors.append(f"missing top-level keys: {sorted(missing)}")
        return errors

    if record["schema_version"] != "contrastive-trajectory/v0.1":
        errors.append("bad schema_version")
    if record["pair_type"] not in {"tool_error_recovery", "verification_abstention_reasoning"}:
        errors.append("bad pair_type")
    if record["split"] not in {"train", "dev_audit"}:
        errors.append("bad split")
    if record["eval_leakage_checked"] is not True:
        errors.append("eval_leakage_checked must be True")

    chosen = record["chosen"]
    rejected = record["rejected"]
    if chosen.get("oracle_verdict") != "PASS":
        errors.append("chosen oracle_verdict must be PASS")
    if rejected.get("oracle_verdict") != "FAIL":
        errors.append("rejected oracle_verdict must be FAIL")

    receipts = chosen.get("receipts", [])
    if not receipts:
        errors.append("chosen must include at least one receipt")
    for r in receipts:
        if r.get("evidence_class") not in {"L1", "L2"}:
            errors.append("receipt evidence_class must be L1 or L2")
        if not re.fullmatch(r"[0-9a-f]{64}", r.get("receipt_sha256", "")):
            errors.append("receipt_sha256 must be 64 lowercase hex chars")

    c_tok = chosen.get("token_count", 0)
    r_tok = rejected.get("token_count", 0)
    if c_tok <= 0 or r_tok <= 0:
        errors.append("token_count must be positive")
    else:
        ratio = c_tok / r_tok
        if not (0.5 <= ratio <= 2.0):
            errors.append(f"token length ratio {ratio:.2f} outside [0.5, 2.0]")

    return errors


def test_json_manifests_and_schemas_parse_with_expected_contracts() -> None:
    eval_suite = _load_json("eval_suite_v1.json")
    assert eval_suite["schema_version"] == "eval-suite/v1"
    assert eval_suite["decoding"]["temperature"] == 0.0
    assert eval_suite["statistics"]["bootstrap_resamples"] == 10000
    assert eval_suite["promotion_gate"]["max_false_abstention_rate_increase"] == 0.015
    pillars = {b["pillar"] for b in eval_suite["benchmarks"]}
    assert pillars == {
        "A_general_reasoning",
        "B_coding",
        "C_tool_workflow",
        "D_verification_abstention",
    }

    sweep = _load_json("sweep_plan_v1.json")
    assert sweep["format_version"] == "delta-mlx/v0.1"
    assert sweep["grids"]["sparse_mask_densities"] == [0.001, 0.005, 0.01, 0.05]
    assert sweep["grids"]["low_rank_svd_ranks"] == [4, 8, 16, 32]
    assert 0.0 in sweep["grids"]["alpha_values"]
    assert len(sweep["stages"]) == 6

    traj_schema = _load_json("trajectory.schema.json")
    assert traj_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert traj_schema["properties"]["schema_version"]["const"] == "contrastive-trajectory/v0.1"

    dmlx_schema = _load_json("dmlx_format_v0.1.schema.json")
    assert dmlx_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert dmlx_schema["properties"]["format_version"]["const"] == "delta-mlx/v0.1"


def test_sample_trajectories_valid_and_negative_defects_caught() -> None:
    sample_path = ROOT / "examples" / "contrastive_trajectories_sample.jsonl"
    lines = [ln for ln in sample_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 2
    records = [json.loads(ln) for ln in lines]
    assert {r["pair_type"] for r in records} == {
        "tool_error_recovery",
        "verification_abstention_reasoning",
    }
    for rec in records:
        assert _validate_trajectory_pair(rec) == [], f"unexpected errors for {rec['pair_id']}"

    # Planted negative defects must be rejected.
    bad_verdict = copy.deepcopy(records[0])
    bad_verdict["chosen"]["oracle_verdict"] = "FAIL"
    assert _validate_trajectory_pair(bad_verdict)

    missing_receipt = copy.deepcopy(records[0])
    missing_receipt["chosen"]["receipts"] = []
    assert _validate_trajectory_pair(missing_receipt)

    bad_ratio = copy.deepcopy(records[0])
    bad_ratio["chosen"]["token_count"] = 500
    assert _validate_trajectory_pair(bad_ratio)

    leakage_unchecked = copy.deepcopy(records[1])
    leakage_unchecked["eval_leakage_checked"] = False
    assert _validate_trajectory_pair(leakage_unchecked)


def test_frozen_module_regexes_match_protected_and_skip_experts() -> None:
    sweep = _load_json("sweep_plan_v1.json")
    frozen = [re.compile(p) for p in sweep["frozen_module_patterns"]]

    protected_names = [
        "model.layers.0.mlp.router.weight",
        "model.layers.5.mlp.gate.weight",
        "model.layers.5.mlp.shared_expert_gate.weight",
        "model.layers.2.engram.table.weight",
        "model.embed_tokens.weight",
        "lm_head.weight",
        "model.layers.0.input_layernorm.weight",
        "model.layers.3.self_attn.q_norm.weight",
        "model.layers.3.self_attn.k_norm.weight",
        "model.layers.0.pre_feedforward_layernorm.weight",
        "model.layers.0.post_attention_layernorm.weight",
        "model.norm.weight",
        "rms_norm.weight",
    ]
    for name in protected_names:
        assert any(rx.search(name) for rx in frozen), f"expected frozen match for {name}"

    expert_names = [
        "model.layers.0.mlp.experts.0.gate_proj.weight",
        "model.layers.0.mlp.experts.12.up_proj.weight",
        "model.layers.7.mlp.experts.3.down_proj.weight",
        "model.layers.0.mlp.switch_mlp.up_proj.weight",
    ]
    for name in expert_names:
        assert not any(rx.search(name) for rx in frozen), f"expert must not be frozen: {name}"


def test_public_boundary_firewall_clean_and_non_vacuous() -> None:
    planted = [
        "ocma-" + "private",
        "jar" + "ness",
        "jy" + "nx",
        "vm" + "ac",
        "vl" + "ix",
        "OCMA-" + "G1",
        "/Users/" + "alice/secret",
    ]
    for token in planted:
        assert _scan_firewall(f"ref {token}\n", "<mem>"), f"firewall missed {token!r}"

    findings: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.name == Path(__file__).name:
            continue
        if path.suffix in {".md", ".json", ".jsonl", ".py", ".txt"}:
            findings.extend(_scan_firewall(path.read_text(encoding="utf-8"), path.name))
    assert findings == [], f"public boundary hits: {findings}"
