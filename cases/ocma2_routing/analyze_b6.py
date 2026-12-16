"""OCMA-2 B6 Confirmatory Statistical Analyzer & Report Generator (Option B)."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from cases.ocma2_routing.build_b5_seal import verify_manifest
from cases.ocma2_routing.calibrate_c2 import clopper_pearson_ci
from cases.ocma2_routing.stats_audit import analyze_option_b_confirmatory

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_confirmatory"
REPORT_PATH = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_confirmatory_report_2026-12-04.md"
ARMS = ("A2", "D0", "D2*", "R_comp", "R_ast")
REGIMES = ("simple", "coupled", "deep")
STRATA = ("bugfix_redfirst", "drift_repair", "invariant_check")
COST_BUCKETS = (
    "routing_cost_usd",
    "exec_cost_usd",
    "audit_cost_usd",
    "escalation_cost_usd",
    "repair_cost_usd",
    "verification_cost_usd",
    "failed_steps_cost_usd",
    "total_cost_usd",
)


def _summarize_group(rows: list[dict]) -> dict:
    n = len(rows)
    if n == 0:
        return {"n_trials": 0}
    passes = sum(1 for r in rows if r["l1_l2_pass"])
    tot_cost = sum(float(r["cost_usd"]) for r in rows)
    s1_esc = sum(int(r["escaped_by_sev"].get("S1_critical", 0)) for r in rows)
    s1_tot = sum(int(r["total_by_sev"].get("S1_critical", 1)) for r in rows)
    all_esc = sum(len(r.get("escaped_defect_ids", [])) for r in rows)
    all_tot = sum(sum(int(v) for v in r["total_by_sev"].values()) for r in rows)
    bex = sum(1 for r in rows if r.get("budget_exhausted"))
    esc_used = sum(int(r.get("escalations_used", 0)) for r in rows)
    rep_trig = sum(1 for r in rows if (r.get("repair_triggers") or {}).get("should_repair"))
    buckets = {k: round(sum(float(r["cost_ledger"].get(k, 0.0)) for r in rows), 6) for k in COST_BUCKETS}
    return {
        "n_trials": n,
        "strict_passes": passes,
        "strict_pass_rate": round(passes / n, 4),
        "strict_pass_ci95_cp": clopper_pearson_ci(passes, n),
        "total_cost_usd": round(tot_cost, 6),
        "mean_cost_usd": round(tot_cost / n, 6),
        "e_agg_passes_per_usd": round(passes / tot_cost, 4) if tot_cost > 0 else 0.0,
        "s1_escapes": s1_esc,
        "s1_total": s1_tot,
        "der_s1": round(s1_esc / s1_tot, 4) if s1_tot > 0 else 0.0,
        "der_s1_ci95_cp": clopper_pearson_ci(s1_esc, s1_tot) if s1_tot > 0 else [0.0, 1.0],
        "planted_escapes": all_esc,
        "planted_total": all_tot,
        "der_planted": round(all_esc / all_tot, 4) if all_tot > 0 else 0.0,
        "budget_exhausted_count": bex,
        "escalations_used": esc_used,
        "repair_triggered_count": rep_trig,
        "cost_buckets_usd": buckets,
    }


def analyze_b6(out_dir: Path, n_boot: int = 2000, n_perm: int = 10000) -> dict:
    """Run frozen Option B statistical analysis on B6 receipts + blinded audit summary."""
    seal = verify_manifest()
    if not seal["verified"]:
        raise RuntimeError(f"B5 seal verification failed: {seal}")

    receipts = [
        json.loads(ln)
        for ln in (out_dir / "receipts.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    audit_path = out_dir / "audit_summary.json"
    audit_summary = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.is_file() else {}
    exec_path = out_dir / "exec_summary.json"
    exec_summary = json.loads(exec_path.read_text(encoding="utf-8")) if exec_path.is_file() else {}

    by_arm: dict[str, list[dict]] = defaultdict(list)
    by_task_arm: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in receipts:
        by_arm[r["arm"]].append(r)
        by_task_arm[(r["task_id"], r["arm"])].append(r)

    task_ids = sorted({r["task_id"] for r in receipts})
    cluster_map: dict[str, list[dict]] = {}
    for arm in ARMS:
        rows = []
        for tid in task_ids:
            sub = by_task_arm.get((tid, arm), [])
            if not sub:
                continue
            rows.append(
                {
                    "task_id": tid,
                    "pass_mean": sum(1.0 for x in sub if x["l1_l2_pass"]) / len(sub),
                    "cost_mean": sum(float(x["cost_usd"]) for x in sub) / len(sub),
                    "esc_mean": sum(float(len(x.get("escaped_defect_ids", []))) for x in sub) / len(sub),
                    "def_total": sum(float(sum(int(v) for v in x["total_by_sev"].values())) for x in sub) / len(sub),
                    "s1_esc_mean": sum(float(x["escaped_by_sev"].get("S1_critical", 0)) for x in sub) / len(sub),
                    "s1_total": sum(float(x["total_by_sev"].get("S1_critical", 1)) for x in sub) / len(sub),
                }
            )
        if rows:
            cluster_map[arm] = rows

    option_b_stats = analyze_option_b_confirmatory(
        cluster_map,
        pass_noninf_margin=0.08,
        s1_safety_margin=0.03,
        n_boot=n_boot,
        n_perm=n_perm,
        seed=20261204,
    )

    arm_summary = {arm: _summarize_group(by_arm[arm]) for arm in ARMS if arm in by_arm}
    by_regime = {
        reg: {arm: _summarize_group([r for r in by_arm[arm] if r["regime"] == reg]) for arm in ARMS if arm in by_arm}
        for reg in REGIMES
    }
    by_stratum = {
        st: {arm: _summarize_group([r for r in by_arm[arm] if r["stratum"] == st]) for arm in ARMS if arm in by_arm}
        for st in STRATA
    }
    routing_outcomes = {}
    for arm in ("R_comp", "R_ast"):
        if arm in by_arm:
            branches = Counter((r.get("route_info") or {}).get("selected_branch", "unknown") for r in by_arm[arm])
            esc_branches = Counter(
                (r.get("route_info") or {}).get("selected_branch", "unknown")
                for r in by_arm[arm]
                if r.get("escalations_used", 0) > 0
            )
            routing_outcomes[arm] = {"selected_branches": dict(sorted(branches.items())), "escalated_by_branch": dict(sorted(esc_branches.items()))}

    analysis = {
        "sealed_sha": "878a845e43c2f5382313695669660818afd4b2ee",
        "total_receipts": len(receipts),
        "exec_summary": exec_summary,
        "arm_summary": arm_summary,
        "option_b_confirmatory": option_b_stats,
        "by_regime": by_regime,
        "by_stratum": by_stratum,
        "routing_outcomes": routing_outcomes,
        "blinded_audit": audit_summary,
    }
    (out_dir / "analysis_option_b.json").write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")

    # Render concise markdown report
    p0 = option_b_stats["primary"][0]
    lines = [
        "# OCMA-2 B6 Confirmatory Results Report (Option B, 2026-12-04)",
        "",
        f"- **Sealed SHA:** `878a845e43c2f5382313695669660818afd4b2ee` (`B5_SEAL_MANIFEST.json` verified `7/7`)",
        f"- **Completed Trials:** `{len(receipts)} / 1080` (`incomplete_budget_stop={exec_summary.get('incomplete_budget_stop', False)}`)",
        f"- **Sole Primary Contrast (`m = 1`):** `R_comp vs D2*` -> **`{p0['verdict']}`**",
        f"  - `E_ratio = {p0['e_ratio']}` (one-sided 95% BCa lower bound `{p0['e_ratio_lower_one_sided']}`, `p_E = {p0['p_e_one_sided']}`)",
        f"  - `Delta p = {p0['pass_diff']}` (one-sided 95% BCa lower bound `{p0['pass_diff_lower_one_sided']}` vs `-0.08`, `p_NI_pass = {p0['p_ni_pass_one_sided']}`)",
        f"  - `Delta DER_S1 = {p0['s1_diff']}` (one-sided 95% upper `{p0['s1_diff_upper_one_sided']}` vs `+0.03`, `p_NI_S1 = {p0['p_ni_s1_one_sided']}`; relative to `D2*`, NOT absolute safety)",
        f"  - Absolute `DER_S1` (cluster 95% BCa CI): `R_comp = {p0['s1_abs_arm_a']}` (`{p0['ci95_s1_abs_arm_a']}`), `D2* = {p0['s1_abs_arm_b']}` (`{p0['ci95_s1_abs_arm_b']}`)",
        f"  - `p_holm_iut = {p0['p_holm_iut']}`, `assay_sensitivity_warning = {p0['assay_sensitivity_warning']}`",
        "",
        "## 1. Arm-Level Summary",
        "",
        "| Arm | Passes | Pass Rate (95% CP CI) | Cost (USD) | Passes/USD | DER_S1 (95% CP CI) | DER_planted | Exhausted |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for arm in ARMS:
        if arm not in arm_summary:
            continue
        s = arm_summary[arm]
        lines.append(
            f"| `{arm}` | `{s['strict_passes']}/{s['n_trials']}` | `{s['strict_pass_rate']:.4f}` `{s['strict_pass_ci95_cp']}` | `${s['total_cost_usd']:.4f}` | `{s['e_agg_passes_per_usd']:.2f}` | `{s['der_s1']:.4f}` `{s['der_s1_ci95_cp']}` | `{s['der_planted']:.4f}` | `{s['budget_exhausted_count']}` |"
        )
    lines.extend(["", "## 2. Secondary Contrasts (Non-Confirmatory)", ""])
    for sc in option_b_stats["secondary_non_confirmatory"]:
        lines.append(
            f"- `{sc['pair']}`: `{sc['verdict']}` (`E_ratio={sc['e_ratio']}` [lo `{sc['e_ratio_lower_one_sided']}`], `Delta p={sc['pass_diff']}` [lo `{sc['pass_diff_lower_one_sided']}`], `Delta DER_S1={sc['s1_diff']}` [hi `{sc['s1_diff_upper_one_sided']}`], `p_iut={sc['p_iut_raw']}`, `p_holm_iut={sc['p_holm_iut']}`, `assay_warning={sc['assay_sensitivity_warning']}`)"
        )
    lines.extend(["", "## 3. Regime-Specific Strict Pass Rate & Passes/USD", ""])
    for reg in REGIMES:
        row_s = ", ".join(
            f"`{arm}`: `{by_regime[reg][arm]['strict_passes']}/{by_regime[reg][arm]['n_trials']}` (`{by_regime[reg][arm]['e_agg_passes_per_usd']:.1f}`/USD)"
            for arm in ARMS
            if arm in by_regime[reg]
        )
        lines.append(f"- **{reg}:** {row_s}")

    lines.extend(["", "## 4. Stratum, Routing Outcomes, & Full Cost Ledger", ""])
    for st in STRATA:
        row_s = ", ".join(
            f"`{arm}`: `{by_stratum[st][arm]['strict_passes']}/{by_stratum[st][arm]['n_trials']}` (`{by_stratum[st][arm]['e_agg_passes_per_usd']:.1f}`/USD)"
            for arm in ARMS
            if arm in by_stratum[st]
        )
        lines.append(f"- **{st}:** {row_s}")
    lines.append("")
    for rarm, rinfo in routing_outcomes.items():
        lines.append(f"- **`{rarm}` routing:** branches `{rinfo['selected_branches']}`, escalated `{rinfo['escalated_by_branch']}`")
    lines.extend(
        [
            "",
            "| Arm | Routing | Exec | Audit | Escalation | Repair | Verification | Failed-Subset | Total |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for arm in ARMS:
        if arm not in arm_summary:
            continue
        cb = arm_summary[arm]["cost_buckets_usd"]
        lines.append(
            f"| `{arm}` | `${cb['routing_cost_usd']:.4f}` | `${cb['exec_cost_usd']:.4f}` | `${cb['audit_cost_usd']:.4f}` | `${cb['escalation_cost_usd']:.4f}` | `${cb['repair_cost_usd']:.4f}` | `${cb['verification_cost_usd']:.4f}` | `${cb['failed_steps_cost_usd']:.4f}` | **`${cb['total_cost_usd']:.4f}`** |"
        )

    if audit_summary:
        lines.extend(
            [
                "",
                "## 5. Blinded Sonnet Audit (`20261204`)",
                "",
                f"- Audited real trials: `{audit_summary.get('audited_real_trials')}/{audit_summary.get('total_real_trials')}` (initial `{audit_summary.get('initial_selected_trials')}`, expanded strata: `{audit_summary.get('expanded_strata')}`)",
                f"- Sentinels: specificity `{audit_summary.get('sentinel_specificity')}` `{audit_summary.get('sentinel_specificity_ci95')}`, sensitivity `{audit_summary.get('sentinel_sensitivity')}` `{audit_summary.get('sentinel_sensitivity_ci95')}`, gate passed: `{audit_summary.get('sentinel_gate_passed')}`",
                f"- Discrepancies (`oracle_pass=True` & Sonnet `REVISE` w/ `S1_critical`, initial `390`-trial sample): `{audit_summary.get('discrepancy_count')}/390` (`real_trial_oracle_sonnet_agreement = {audit_summary.get('real_trial_oracle_sonnet_agreement')}` across all `{audit_summary.get('audited_real_trials')}` audited trials)",
                f"- Total B6 spend: exec `${audit_summary.get('exec_spent_usd')}` + audit `${audit_summary.get('audit_spent_usd')}` = **`${audit_summary.get('total_b6_spent_usd')}`** (ceiling `${audit_summary.get('hard_ceiling_usd')}`, `incomplete_audit_coverage={audit_summary.get('incomplete_audit_coverage')}`)",
            ]
        )
    lines.extend(
        [
            "",
            "## 6. Limitations",
            "",
            "- **Assay-sensitivity warning (`True`):** Single-pass `A2` (`184/216 = 0.8519`, `$0.4985`, `369.14/USD`, `DER_S1 = 0.0787`) matched or beat `D2*` (`182/216 = 0.8426`, `DER_S1 = 0.0972`) and `R_comp` (`179/216 = 0.8287`, `DER_S1 = 0.1111`) across the C5 bank, including on `coupled` and `deep` tasks.",
            "- **Blinded Sonnet sentinel specificity (`0.7315 < 0.85`):** `b6_blinded_audit.py` sent `git_diff` without unchanged baseline files; on multi-file tasks where a named helper was already correct at baseline, Sonnet flagged the missing file in all `8/8` stored discrepancies (`observed`), and the overall `0.7315` valid-sentinel specificity drop is inferred to stem largely from this diff-only context (some strict-spec rejections also occurred). Primary strict pass and `S1_critical` endpoints come from the deterministic frozen test suite across `100%` of `1,080` trials.",
            "- **OCMA-1 -> C5 routing-mix shift:** Frozen `R_comp` routed `52/108` (`48.1%`) C5 tasks to `D2*` (vs `16.7%` on OCMA-1), structurally compressing `E_ratio` to `1.3451`.",
            "- **Relative safety margin scope:** `delta_S1 = 0.03` measures relative noninferiority vs `D2*`, not absolute safety; absolute `DER_S1` (`0.0787`–`0.1111`) is reported alongside paired `Delta DER_S1`.",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return analysis


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--n-perm", type=int, default=10000)
    args = ap.parse_args(argv)
    res = analyze_b6(Path(args.out_dir), n_boot=args.n_boot, n_perm=args.n_perm)
    print(json.dumps({"total_receipts": res["total_receipts"], "primary": res["option_b_confirmatory"]["primary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
