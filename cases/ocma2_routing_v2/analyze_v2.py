"""Analyzer of the OCMA-2 v2 run (see PREREGISTRATION.md).

It accepts receipts of one sealed run only, and analyses the complete task blocks at the head of the sealed random
order. It gives a verdict if the run finished or stopped by its cap rule with enough blocks, and none otherwise.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from cases.ocma2_routing_v2 import load_sealed, stats_audit
from cases.ocma2_routing_v2.bank_check import load_bank
from cases.ocma2_routing_v2.build_v2_seal import MANIFEST_REL, REPO_ROOT, sha256, verify
from cases.ocma2_routing_v2.design import DESIGN, block_order, block_trials, check_design, next_block_fits, primary_arms
from cases.ocma2_routing_v2.run_v2 import model_fault, read_receipts
from cases.ocma2_routing_v2.spending import CAP_STOP

STAMP_KEYS = ("sealed_sha", "manifest_sha256", "environment", "model_requested", "ledger_id", "stage")
NO_VERDICT = "NO_CONFIRMATORY_VERDICT"

_summarize_group = load_sealed("analyze_b6")._summarize_group


def check_receipts(receipts: list[dict], task_ids: list[str], manifest_sha256: str, sealed_env: dict) -> None:
    """Raise unless the receipts come from one run under this seal, each trial at most once."""
    counts = Counter((r["task_id"], r["arm"], r["seed"]) for r in receipts)
    grid = {(t, arm, s) for t in task_ids for arm in DESIGN["arms"] for s in DESIGN["seeds"]}
    foreign, repeated = len(set(counts) - grid), sum(1 for n in counts.values() if n > 1)
    if not receipts or foreign or repeated:
        raise ValueError(f"no receipts, or not of this grid: {foreign} foreign, {repeated} repeated")
    first = {k: receipts[0].get(k) for k in STAMP_KEYS}
    if any({k: r.get(k) for k in STAMP_KEYS} != first for r in receipts):
        raise ValueError("receipts of more than one seal, environment, ledger or stage")
    wanted = {"manifest_sha256": manifest_sha256, "environment": sealed_env, "model_requested": DESIGN["model"],
              "stage": "run"}
    if not first["sealed_sha"] or any(first[k] != v for k, v in wanted.items()):
        raise ValueError(f"receipts are not from a run under this seal: {first}")
    if faults := [f for r in receipts if (f := model_fault(r))]:
        raise ValueError(f"another model, or an unnamed one, answered at least one call: {faults[0]}")


def complete_blocks(receipts: list[dict], task_ids: list[str], tasks_sha256: str) -> tuple[list[str], int]:
    """The complete task blocks before the first incomplete one, and how many receipts lie outside them."""
    have = {(r["task_id"], r["arm"], r["seed"]) for r in receipts}
    kept: list[str] = []
    for t in block_order(task_ids, tasks_sha256):
        if not all((t, arm, s) in have for arm, s in block_trials(t, tasks_sha256)):
            break
        kept.append(t)
    return kept, len(receipts) - len(kept) * len(DESIGN["arms"]) * len(DESIGN["seeds"])


def reasons_for_no_verdict(n_blocks: int, n_tasks: int, outside: int, summary: dict) -> list[str]:
    """Why this ending of the run supports no verdict. A complete grid always may; it was not stopped."""
    out = []
    if n_blocks < n_tasks:
        if outside:
            out.append(f"{outside} trials belong to blocks that were started and not finished")
        if summary.get("halted") != CAP_STOP or next_block_fits(summary["free_usd"]):
            out.append(f"the run did not end by its cap rule: {summary.get('halted')}")
        if summary.get("completed_count") != n_blocks * len(DESIGN["arms"]) * len(DESIGN["seeds"]) + outside:
            out.append("the run summary does not describe these receipts")
    if n_blocks < DESIGN["min_blocks"]:
        out.append(f"{n_blocks} complete blocks, a verdict needs {DESIGN['min_blocks']}")
    return out


def cluster_rows(receipts: list[dict], arms: list[str]) -> dict[str, list[dict]]:
    """One row per task and arm, the mean of its repetitions; every arm lists the tasks in the same order."""
    cells: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in receipts:
        cells[r["task_id"], r["arm"]].append(r)
    task_ids = sorted({r["task_id"] for r in receipts})

    def row(sub: list[dict]) -> dict:
        def mean(value) -> float:
            return sum(float(value(r)) for r in sub) / len(sub)

        return {
            "pass_mean": mean(lambda r: r["l1_l2_pass"]),
            "cost_mean": mean(lambda r: r["cost_usd"]),
            "cost_unknown_mean": mean(lambda r: r["cost_ledger"].get("cost_unknown_usd", 0.0)),
            "esc_mean": mean(lambda r: len(r["escaped_defect_ids"])),
            "def_total": mean(lambda r: sum(r["total_by_sev"].values())),
            "s1_esc_mean": mean(lambda r: r["escaped_by_sev"]["S1_critical"]),
            "s1_total": mean(lambda r: r["total_by_sev"]["S1_critical"]),
        }

    return {arm: [{"task_id": t, **row(cells[t, arm])} for t in task_ids] for arm in arms}


def _arm_summary(rows: list[dict]) -> dict:
    return {
        **_summarize_group(rows),
        "cost_unknown_usd": round(sum(r["cost_ledger"].get("cost_unknown_usd", 0.0) for r in rows), 6),
        "trials_with_unknown_cost": sum(1 for r in rows if r["cost_ledger"].get("cost_unknown_usd")),
        "trials_that_raised": sum(1 for r in rows if r.get("error")),
        "w8_status": dict(Counter(r["w8_validation"]["status"] for r in rows if r.get("w8_validation"))),
        "branches": dict(Counter(r["route_info"]["selected_branch"] for r in rows if r.get("route_info"))),
    }


def analyze(
    receipts: list[dict],
    task_ids: list[str],
    tasks_sha256: str,
    summary: dict,
    manifest_sha256: str,
    sealed_env: dict,
    n_boot: int = DESIGN["n_boot"],
    n_perm: int = DESIGN["n_perm"],
) -> dict:
    check_design()
    fixed = (stats_audit._base.MIN_E_RATIO, 0.05)  # constants of the sealed statistics
    if (DESIGN["min_e_ratio"], DESIGN["alpha_one_sided"]) != fixed:
        raise ValueError(f"the statistics compute with (min_e_ratio, alpha) = {fixed}, not with those of the design")
    check_receipts(receipts, task_ids, manifest_sha256, sealed_env)
    kept, outside = complete_blocks(receipts, task_ids, tasks_sha256)
    no_verdict = reasons_for_no_verdict(len(kept), len(task_ids), outside, summary)
    received, stamp = len(receipts), {k: receipts[0][k] for k in STAMP_KEYS}
    analyzed = set(kept)
    receipts = [r for r in receipts if r["task_id"] in analyzed]
    primary = None
    if len(kept) > 1:
        primary = stats_audit.analyze_option1_cluster_contrasts(
            cluster_rows(receipts, DESIGN["arms"]),
            contrasts=(("primary", *primary_arms()),),
            pass_noninf_margin=DESIGN["delta_p"],
            s1_safety_margin=DESIGN["delta_s1"],
            n_boot=n_boot,
            n_perm=n_perm,
            seed=DESIGN["analysis_seed"],
        )[0]
        if no_verdict:
            primary.update({k: NO_VERDICT for k in primary if k.startswith("verdict")}, falsified_endpoints=[])

    def by(field: str) -> dict:
        return {
            value: {
                arm: _arm_summary([r for r in receipts if r["arm"] == arm and r[field] == value])
                for arm in DESIGN["arms"]
            }
            for value in sorted({r[field] for r in receipts})
        }

    return {
        "label": DESIGN["label"],
        "verdict": NO_VERDICT if no_verdict else primary["verdict"],
        "reasons_for_no_verdict": no_verdict,
        "blocks_analyzed": len(kept),
        "blocks_planned": len(task_ids),
        "receipts_outside_analyzed_blocks": outside,
        **stamp,
        "total_receipts": received,
        "n_boot": n_boot,
        "n_perm": n_perm,
        "analysis_seed": DESIGN["analysis_seed"],
        "primary": primary,
        "arm_summary": {arm: _arm_summary([r for r in receipts if r["arm"] == arm]) for arm in DESIGN["arms"]},
        "by_regime": by("regime"),
        "by_stratum": by("stratum"),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True, type=Path, help="folder of the finished run")
    args = ap.parse_args(argv)
    seal = verify()
    if not seal["verified"]:
        raise SystemExit(f"seal does not verify: {seal}")
    manifest_path = REPO_ROOT / MANIFEST_REL
    bank = load_bank()
    res = analyze(
        read_receipts(args.out_dir),
        [t["task_id"] for t in bank["tasks"]],
        bank["tasks_sha256"],
        json.loads((args.out_dir / "exec_summary.json").read_text(encoding="utf-8")),
        sha256(manifest_path),
        json.loads(manifest_path.read_text(encoding="utf-8"))["environment"],
    )
    with (args.out_dir / "analysis.json").open("x", encoding="utf-8") as fh:  # one analysis per run
        fh.write(json.dumps(res, indent=2) + "\n")
    print(json.dumps({k: res[k] for k in ("label", "verdict", "reasons_for_no_verdict", "blocks_analyzed", "primary")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
