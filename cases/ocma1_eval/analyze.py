"""Statistical analyzer for OCMA-1 pilot and confirmatory evaluation receipts."""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

REQUIRED_RECEIPT_FIELDS = (
    "run_id",
    "phase",
    "arm",
    "task_id",
    "stratum",
    "seed",
    "base_sha",
    "result_sha",
    "harness_sha",
    "model_substrate",
    "context_tier",
    "budget_usd_cap",
    "pricing_snapshot_date",
    "l1_l2_pass",
    "budget_exhausted",
    "planted_defects_escaped_by_sev",
    "planted_defects_total_by_sev",
    "tokens_in",
    "tokens_out",
    "tokens_total",
    "cost_usd",
    "repair_cost_usd",
    "wall_s",
    "owner_interventions",
)

CONFIRMATORY_CONTRASTS = (
    ("C1", "D2", "D0"),
    ("C2", "D2", "A2"),
    ("C3", "D2", "D1"),
    ("C4", "D2", "C"),
)

DELTA_MIN_REL_E = 0.10
DELTA_MIN_ABS_DER = 0.05


def validate_receipt(rec: dict) -> list[str]:
    missing = [k for k in REQUIRED_RECEIPT_FIELDS if k not in rec]
    if rec.get("budget_exhausted") and rec.get("l1_l2_pass") is None:
        missing.append("l1_l2_pass")
    return missing


def load_receipts(path: Path) -> list[dict]:
    rows = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            rec = json.loads(ln)
            bad = validate_receipt(rec)
            if bad:
                raise ValueError(f"Invalid receipt {rec.get('run_id', '?')}: missing {bad}")
            rows.append(rec)
    return rows


def _task_means(receipts: list[dict], arm: str) -> dict[str, tuple[float, float, int, int]]:
    """Return {task_id: (mean_pass, mean_cost, esc_sum, tot_sum)} enforcing budget_exhausted -> Y=0."""
    by_task: dict[str, list[dict]] = defaultdict(list)
    for r in receipts:
        if r["arm"] == arm:
            by_task[r["task_id"]].append(r)
    out = {}
    for tid, reps in by_task.items():
        y_bar = sum(1.0 if (x["l1_l2_pass"] and not x["budget_exhausted"]) else 0.0 for x in reps) / len(reps)
        c_bar = sum(max(1e-9, float(x["cost_usd"])) for x in reps) / len(reps)
        esc = sum(sum(x["planted_defects_escaped_by_sev"].values()) for x in reps)
        tot = sum(sum(x["planted_defects_total_by_sev"].values()) for x in reps)
        out[tid] = (y_bar, c_bar, esc, tot)
    return out


def arm_summary(receipts: list[dict], arm: str) -> dict:
    sub = [r for r in receipts if r["arm"] == arm]
    if not sub:
        return {"arm": arm, "trials": 0}
    tmeans = _task_means(receipts, arm)
    sum_y = sum(v[0] for v in tmeans.values())
    sum_c = sum(v[1] for v in tmeans.values())
    e_agg = (sum_y / sum_c) if sum_c > 0 else 0.0
    e_mean = sum(v[0] / v[1] for v in tmeans.values()) / len(tmeans)

    esc_tot = sum(sum(r["planted_defects_escaped_by_sev"].values()) for r in sub)
    all_tot = sum(sum(r["planted_defects_total_by_sev"].values()) for r in sub)
    sev_esc = {s: sum(r["planted_defects_escaped_by_sev"].get(s, 0) for r in sub) for s in ("S1_critical", "S2_major", "S3_minor")}
    sev_tot = {s: sum(r["planted_defects_total_by_sev"].get(s, 0) for r in sub) for s in ("S1_critical", "S2_major", "S3_minor")}

    miscalibrated = sum(
        1 for r in sub
        if (r.get("internal_W8_mean") is not None and float(r["internal_W8_mean"]) >= 0.6 and not r["l1_l2_pass"])
    )
    overshoots = [float(r.get("budget_overshoot_usd") or 0.0) for r in sub]
    step_overs = [float(r.get("step_overshoot_max_usd") or 0.0) for r in sub]
    blinded_revise = sum(1 for r in sub if r.get("blinded_external_verdict") == "REVISE")
    blinded_revise_on_passed = sum(
        1 for r in sub if (r["l1_l2_pass"] and not r["budget_exhausted"] and r.get("blinded_external_verdict") == "REVISE")
    )
    return {
        "arm": arm,
        "trials": len(sub),
        "tasks": len(tmeans),
        "passes": sum(1 for r in sub if r["l1_l2_pass"] and not r["budget_exhausted"]),
        "passes_l1_l2_raw": sum(1 for r in sub if r["l1_l2_pass"]),
        "budget_exhausted": sum(1 for r in sub if r["budget_exhausted"]),
        "E_agg": round(e_agg, 4),
        "E_mean": round(e_mean, 4),
        "DER_planted": round(esc_tot / all_tot, 4) if all_tot > 0 else 0.0,
        "DER_by_sev": {s: (round(sev_esc[s] / sev_tot[s], 4) if sev_tot[s] > 0 else 0.0) for s in sev_tot},
        "cost_usd_total": round(sum(float(r["cost_usd"]) for r in sub), 4),
        "budget_overshoot_total_usd": round(sum(overshoots), 4),
        "max_trial_overshoot_usd": round(max(overshoots), 4),
        "max_step_overshoot_usd": round(max(step_overs), 4),
        "tokens_total": sum(int(r["tokens_total"]) for r in sub),
        "wall_s_total": round(sum(float(r["wall_s"]) for r in sub), 2),
        "owner_interventions": sum(int(r["owner_interventions"]) for r in sub),
        "internal_w8_miscalibrated": miscalibrated,
        "blinded_revise_count": blinded_revise,
        "blinded_revise_on_passed": blinded_revise_on_passed,
    }


def _bootstrap_distribution(
    receipts: list[dict],
    arm_a: str,
    arm_b: str,
    n_boot: int = 2000,
    seed: int = 0,
) -> tuple[dict, list[float], list[float]]:
    ma = _task_means(receipts, arm_a)
    mb = _task_means(receipts, arm_b)
    common_tasks = sorted(set(ma) & set(mb))
    if not common_tasks:
        return (
            {
                "tasks": 0,
                "e_ratio": None,
                "ci95_e_ratio": None,
                "der_diff": None,
                "ci95_der_diff": None,
                "p_two_sided_e": 1.0,
                "p_two_sided_der": 1.0,
            },
            [],
            [],
        )

    rng = random.Random(seed)
    ratios = []
    der_diffs = []
    k = len(common_tasks)

    def _ratio_and_der(tlist):
        ya = sum(ma[t][0] for t in tlist)
        ca = sum(ma[t][1] for t in tlist)
        yb = sum(mb[t][0] for t in tlist)
        cb = sum(mb[t][1] for t in tlist)
        ea = ya / ca if ca > 0 else 0.0
        eb = yb / cb if cb > 0 else 0.0
        ratio = (ea / eb) if eb > 0 else (float("inf") if ea > 0 else 1.0)
        esc_a = sum(ma[t][2] for t in tlist)
        tot_a = sum(ma[t][3] for t in tlist)
        esc_b = sum(mb[t][2] for t in tlist)
        tot_b = sum(mb[t][3] for t in tlist)
        da = (esc_a / tot_a) if tot_a > 0 else 0.0
        db = (esc_b / tot_b) if tot_b > 0 else 0.0
        return ratio, da - db

    pt_ratio, pt_der_diff = _ratio_and_der(common_tasks)
    for _ in range(n_boot):
        sample = [common_tasks[rng.randrange(k)] for _ in range(k)]
        r, d = _ratio_and_der(sample)
        ratios.append(r)
        der_diffs.append(d)

    ratios.sort()
    der_diffs.sort()
    lo_idx = max(0, int(0.025 * n_boot))
    hi_idx = min(n_boot - 1, int(0.975 * n_boot))

    ge_one = sum(1 for x in ratios if x >= 1.0) / n_boot
    le_one = sum(1 for x in ratios if x <= 1.0) / n_boot
    p_two_e = min(1.0, 2.0 * min(ge_one, le_one))
    ge_zero = sum(1 for d in der_diffs if d >= 0.0) / n_boot
    le_zero = sum(1 for d in der_diffs if d <= 0.0) / n_boot
    p_two_der = min(1.0, 2.0 * min(ge_zero, le_zero))
    ci_e = (
        None
        if ratios[lo_idx] == float("inf")
        else [round(ratios[lo_idx], 4), None if ratios[hi_idx] == float("inf") else round(ratios[hi_idx], 4)]
    )
    base = {
        "tasks": k,
        "e_ratio": None if pt_ratio == float("inf") else round(pt_ratio, 4),
        "ci95_e_ratio": ci_e,
        "der_diff": round(pt_der_diff, 4),
        "ci95_der_diff": [round(der_diffs[lo_idx], 4), round(der_diffs[hi_idx], 4)],
        "p_two_sided_e": round(p_two_e, 4),
        "p_two_sided_der": round(p_two_der, 4),
    }
    return base, ratios, der_diffs


def paired_cluster_bootstrap(
    receipts: list[dict],
    arm_a: str,
    arm_b: str,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict:
    """Paired task-cluster bootstrap for (arm_a vs arm_b) on E_agg ratio & pooled DER_planted diff."""
    base, _, _ = _bootstrap_distribution(receipts, arm_a, arm_b, n_boot=n_boot, seed=seed)
    return base


def holm_bonferroni(p_values: list[float]) -> list[float]:
    """Return Holm-Bonferroni adjusted p-values in original contrast order."""
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adj = [0.0] * m
    prev_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        val = min(1.0, (m - rank) * p)
        prev_max = max(prev_max, val)
        adj[orig_idx] = round(prev_max, 4)
    return adj


def _holm_ranks(p_values: list[float]) -> list[int]:
    """Return each contrast's step-down Holm sort rank (0 = smallest p)."""
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    ranks = [0] * len(p_values)
    for rank, (orig_idx, _) in enumerate(indexed):
        ranks[orig_idx] = rank
    return ranks


def analyze_receipts(receipts: list[dict], n_boot: int = 2000, seed: int = 0) -> dict:
    phases = sorted({r["phase"] for r in receipts})
    arms = sorted({r["arm"] for r in receipts})
    summaries = {a: arm_summary(receipts, a) for a in arms}
    contrasts = []
    dists = []
    raw_ps_e = []
    raw_ps_der = []
    for cid, a, b in CONFIRMATORY_CONTRASTS:
        boot, ratios, der_diffs = _bootstrap_distribution(receipts, a, b, n_boot=n_boot, seed=seed)
        contrasts.append({"contrast_id": cid, "pair": f"{a} vs {b}", **boot})
        dists.append((ratios, der_diffs))
        raw_ps_e.append(boot["p_two_sided_e"])
        raw_ps_der.append(boot["p_two_sided_der"])

    m = len(CONFIRMATORY_CONTRASTS)
    adj_ps_e = holm_bonferroni(raw_ps_e)
    adj_ps_der = holm_bonferroni(raw_ps_der)
    ranks_e = _holm_ranks(raw_ps_e)
    ranks_der = _holm_ranks(raw_ps_der)

    for idx, c in enumerate(contrasts):
        ratios, der_diffs = dists[idx]
        c["p_holm_e"] = adj_ps_e[idx]
        c["p_holm_der"] = adj_ps_der[idx]

        if ratios and ratios[0] != float("inf"):
            alpha_e = 0.05 / (m - ranks_e[idx])
            lo_e = max(0, int((alpha_e / 2.0) * len(ratios)))
            hi_e = min(len(ratios) - 1, int((1.0 - alpha_e / 2.0) * len(ratios)))
            ci_holm_e = (
                None
                if ratios[lo_e] == float("inf")
                else [round(ratios[lo_e], 4), None if ratios[hi_e] == float("inf") else round(ratios[hi_e], 4)]
            )
        else:
            ci_holm_e = None
        c["ci95_holm_e_ratio"] = ci_holm_e

        if der_diffs:
            alpha_d = 0.05 / (m - ranks_der[idx])
            lo_d = max(0, int((alpha_d / 2.0) * len(der_diffs)))
            hi_d = min(len(der_diffs) - 1, int((1.0 - alpha_d / 2.0) * len(der_diffs)))
            ci_holm_d = [round(der_diffs[lo_d], 4), round(der_diffs[hi_d], 4)]
        else:
            ci_holm_d = None
        c["ci95_holm_der_diff"] = ci_holm_d

        if phases and all(p.startswith("pilot") for p in phases):
            c["inference_status"] = "PILOT_ONLY"
            c["der_inference_status"] = "PILOT_ONLY"
        else:
            if ci_holm_e is None:
                c["inference_status"] = "INCONCLUSIVE"
            elif c["p_holm_e"] < 0.05 and ci_holm_e[0] > (1.0 + DELTA_MIN_REL_E):
                c["inference_status"] = "SUPPORTED"
            elif ci_holm_e[1] is not None and (
                (c["p_holm_e"] < 0.05 and ci_holm_e[1] < (1.0 - DELTA_MIN_REL_E)) or ci_holm_e[1] <= 1.0
            ):
                c["inference_status"] = "FALSIFIED"
            else:
                c["inference_status"] = "INCONCLUSIVE"

            if ci_holm_d is None:
                c["der_inference_status"] = "INCONCLUSIVE"
            elif c["p_holm_der"] < 0.05 and ci_holm_d[1] < -DELTA_MIN_ABS_DER:
                c["der_inference_status"] = "SUPPORTED"
            elif (c["p_holm_der"] < 0.05 and ci_holm_d[0] > DELTA_MIN_ABS_DER) or ci_holm_d[0] >= 0.0:
                c["der_inference_status"] = "FALSIFIED"
            else:
                c["der_inference_status"] = "INCONCLUSIVE"
    def _slice_by(field: str) -> dict[str, dict]:
        vals = sorted({str(r.get(field) or "unspecified") for r in receipts})
        out = {}
        for v in vals:
            sub = [r for r in receipts if str(r.get(field) or "unspecified") == v]
            out[v] = {a: arm_summary(sub, a) for a in sorted({r["arm"] for r in sub})}
        return out

    return {
        "phases": phases,
        "arms": summaries,
        "confirmatory_contrasts": contrasts,
        "exploratory_by_stratum": _slice_by("stratum"),
        "exploratory_by_regime": _slice_by("regime"),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--receipts", required=True)
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    recs = load_receipts(Path(args.receipts))
    res = analyze_receipts(recs, n_boot=args.n_boot, seed=args.seed)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
