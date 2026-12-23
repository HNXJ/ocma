"""Analyzer of the OCMA-2 v2 re-run (see PREREGISTRATION.md).

It accepts only the complete grid of one sealed run: every task, arm and repetition once, from one seal and one
environment. Anything else is refused, because the statistics pair the arms task by task.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from cases.ocma2_routing_v2 import load_sealed, stats_audit
from cases.ocma2_routing_v2.build_v2_seal import BANK_REL, DESIGN, MANIFEST_REL, REPO_ROOT, sha256, verify

STAMP_KEYS = ("sealed_sha", "manifest_sha256", "environment", "model_requested", "smoke")

_summarize_group = load_sealed("analyze_b6")._summarize_group


def check_receipts(receipts: list[dict], task_ids: list[str], manifest_sha256: str, sealed_env: dict) -> None:
    """Raise unless the receipts are one complete run under this seal."""
    counts = Counter((r["task_id"], r["arm"], r["seed"]) for r in receipts)
    grid = {(t, arm, s) for t in task_ids for arm in DESIGN["arms"] for s in DESIGN["seeds"]}
    missing, foreign = len(grid - set(counts)), len(set(counts) - grid)
    repeated = sum(1 for n in counts.values() if n > 1)
    if missing or foreign or repeated:
        raise ValueError(f"incomplete or foreign receipts: {missing} missing, {foreign} foreign, {repeated} repeated")
    first = {k: receipts[0].get(k) for k in STAMP_KEYS}
    if any({k: r.get(k) for k in STAMP_KEYS} != first for r in receipts):
        raise ValueError("receipts of more than one seal, environment or kind of run")
    wanted = {"manifest_sha256": manifest_sha256, "environment": sealed_env, "model_requested": DESIGN["model"],
              "smoke": False}
    if not first["sealed_sha"] or any(first[k] != v for k, v in wanted.items()):
        raise ValueError(f"receipts are not from a run under this seal: {first}")
    if any(not m.startswith(DESIGN["model"]) for r in receipts for m in r["models_served"]):
        raise ValueError("another model answered at least one call")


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
    manifest_sha256: str,
    sealed_env: dict,
    n_boot: int = DESIGN["n_boot"],
    n_perm: int = DESIGN["n_perm"],
) -> dict:
    check_receipts(receipts, task_ids, manifest_sha256, sealed_env)
    stats = stats_audit.analyze_option_b_confirmatory(
        cluster_rows(receipts, DESIGN["arms"]),
        pass_noninf_margin=DESIGN["delta_p"],
        s1_safety_margin=DESIGN["delta_s1"],
        n_boot=n_boot,
        n_perm=n_perm,
        seed=DESIGN["analysis_seed"],
    )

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
        **{k: receipts[0][k] for k in STAMP_KEYS},
        "total_receipts": len(receipts),
        "n_boot": n_boot,
        "n_perm": n_perm,
        "analysis_seed": DESIGN["analysis_seed"],
        "statistics": stats,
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
    lines = (args.out_dir / "receipts.jsonl").read_text(encoding="utf-8").splitlines()
    res = analyze(
        [json.loads(ln) for ln in lines if ln.strip()],
        [t["task_id"] for t in json.loads((REPO_ROOT / BANK_REL).read_text(encoding="utf-8"))["tasks"]],
        sha256(manifest_path),
        json.loads(manifest_path.read_text(encoding="utf-8"))["environment"],
    )
    with (args.out_dir / "analysis.json").open("x", encoding="utf-8") as fh:  # one analysis per run
        fh.write(json.dumps(res, indent=2) + "\n")
    print(json.dumps({"label": res["label"], "primary": res["statistics"]["primary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
