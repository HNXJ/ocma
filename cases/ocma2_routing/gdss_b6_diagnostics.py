"""Read-only GDSS diagnostic campaign over OCMA-2 B6 confirmatory receipts and blinded audit."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import difflib
import json
import math
from pathlib import Path
import re
from statistics import mean, median

REPO_ROOT = Path(__file__).resolve().parents[2]
BANK_PATH = REPO_ROOT / "cases" / "ocma2_routing" / "tasks_c5_confirmatory.json"
DEFAULT_B6_DIR = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_confirmatory"
DEFAULT_OUT_DIR = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_gdss_diagnostics"
DEFAULT_MD_PATH = REPO_ROOT / "evidence" / "ocma2_routing" / "b6_gdss_diagnostics_2026-12-04.md"

ARMS_ORDER = ("A2", "D0", "R_ast", "R_comp", "D2*")
REPAIR_TRIGGER_KEYS = (
    "trigger_invalid_output",
    "trigger_low_aggregate",
    "trigger_critical_factor_veto",
    "trigger_mandatory_gate_fail",
    "trigger_negative_acceptance",
)
COST_LEDGER_KEYS = (
    "routing_cost_usd",
    "exec_cost_usd",
    "audit_cost_usd",
    "escalation_cost_usd",
    "repair_cost_usd",
    "verification_cost_usd",
    "failed_steps_cost_usd",
    "total_cost_usd",
)


def _exact_mcnemar_p(b: int, c: int) -> float:
    """Two-sided exact binomial McNemar p-value for discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5**n)
    return min(1.0, 2.0 * tail)


def _mann_whitney_auc(scores: list[float], labels: list[bool]) -> float | None:
    """Exact rank-based ROC-AUC with average-rank ties; returns None if one class is empty."""
    n_pos = sum(1 for y in labels if y)
    n_neg = len(labels) - n_pos
    if n_pos == 0 or n_neg == 0:
        return None
    indexed = sorted(enumerate(scores), key=lambda kv: kv[1])
    ranks = [0.0] * len(scores)
    i = 0
    while i < len(indexed):
        j = i + 1
        while j < len(indexed) and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[indexed[k][0]] = avg_rank
        i = j
    rank_sum_pos = sum(r for r, y in zip(ranks, labels) if y)
    u_pos = rank_sum_pos - n_pos * (n_pos + 1) / 2.0
    return u_pos / (n_pos * n_neg)


def _avg_ranks(xs: list[float]) -> list[float]:
    indexed = sorted(enumerate(xs), key=lambda kv: kv[1])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(indexed):
        j = i + 1
        while j < len(indexed) and indexed[j][1] == indexed[i][1]:
            j += 1
        avg = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[indexed[k][0]] = avg
        i = j
    return ranks


def _spearman_rho(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    rx = _avg_ranks(xs)
    ry = _avg_ranks(ys)
    mx = mean(rx)
    my = mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    deny = math.sqrt(sum((b - my) ** 2 for b in ry))
    if denx == 0.0 or deny == 0.0:
        return None
    return num / (denx * deny)


def _diff_changed_scope_files(git_diff: str) -> list[str]:
    """Count changed non-test, non-dot files matching router.py:176 scope guard."""
    changed: set[str] = set()
    for line in git_diff.splitlines():
        if line.startswith("+++ b/"):
            p = line[6:].strip()
            if p and not p.startswith(("tests/", ".")):
                changed.add(p)
        elif line.startswith("--- a/") and "/dev/null" not in line:
            p = line[6:].strip()
            if p and not p.startswith(("tests/", ".")):
                changed.add(p)
    return sorted(changed)


def _diff_touched_files(git_diff: str) -> set[str]:
    touched: set[str] = set()
    for line in git_diff.splitlines():
        if line.startswith("+++ b/") or line.startswith("--- a/"):
            p = line[6:].strip()
            if p and p != "/dev/null":
                touched.add(p)
    return touched


def _patch_to_diff(task: dict, patch_map: dict[str, str]) -> str:
    chunks: list[str] = []
    for rel in sorted(set(task["files"]) | set(patch_map)):
        if rel not in patch_map:
            continue
        old_lines = task["files"].get(rel, "").splitlines(keepends=True)
        new_lines = patch_map[rel].splitlines(keepends=True)
        if old_lines == new_lines:
            continue
        chunks.append("".join(difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{rel}", tofile=f"b/{rel}")))
    return "\n".join(chunks)


def _summarize_arm_group(rows: list[dict], a2_rows: list[dict] | None = None) -> dict:
    n = len(rows)
    passes = sum(1 for r in rows if r["l1_l2_pass"])
    s1_esc = sum(int(r["escaped_by_sev"].get("S1_critical", 0)) for r in rows)
    s1_tot = sum(int(r["total_by_sev"].get("S1_critical", 0)) for r in rows)
    planted_esc = sum(sum(int(v) for v in r["escaped_by_sev"].values()) for r in rows)
    planted_tot = sum(sum(int(v) for v in r["total_by_sev"].values()) for r in rows)
    cost = sum(float(r.get("cost_usd") or 0.0) for r in rows)
    ledger_sums = {
        k: round(sum(float((r.get("cost_ledger") or {}).get(k) or 0.0) for r in rows), 6)
        for k in COST_LEDGER_KEYS
    }
    out = {
        "n": n,
        "passes": passes,
        "pass_rate": round(passes / n, 4) if n else 0.0,
        "s1_escapes": s1_esc,
        "s1_total": s1_tot,
        "der_s1": round(s1_esc / s1_tot, 4) if s1_tot else 0.0,
        "planted_escapes": planted_esc,
        "planted_total": planted_tot,
        "der_planted": round(planted_esc / planted_tot, 4) if planted_tot else 0.0,
        "total_cost_usd": round(cost, 6),
        "passes_per_usd": round(passes / cost, 2) if cost > 0 else 0.0,
        "cost_ledger": ledger_sums,
    }
    if a2_rows is not None and len(a2_rows) == n and n > 0:
        a2_passes = sum(1 for r in a2_rows if r["l1_l2_pass"])
        a2_s1_esc = sum(int(r["escaped_by_sev"].get("S1_critical", 0)) for r in a2_rows)
        a2_s1_tot = sum(int(r["total_by_sev"].get("S1_critical", 0)) for r in a2_rows)
        a2_cost = sum(float(r.get("cost_usd") or 0.0) for r in a2_rows)
        dp = passes - a2_passes
        dc = cost - a2_cost
        raw_der_s1 = (s1_esc / s1_tot) if s1_tot else 0.0
        a2_der_s1 = (a2_s1_esc / a2_s1_tot) if a2_s1_tot else 0.0
        out["delta_vs_A2"] = {
            "delta_passes": dp,
            "delta_pass_rate": round((passes - a2_passes) / n, 4),
            "delta_der_s1": round(raw_der_s1 - a2_der_s1, 4) + 0.0,
            "delta_cost_usd": round(dc, 6),
            "marginal_passes_per_incremental_usd": round(dp / dc, 2) if dc > 0 else None,
        }
    return out


def _binary_confusion(preds: list[bool], actuals: list[bool]) -> dict:
    tp = sum(1 for p, a in zip(preds, actuals) if p and a)
    fp = sum(1 for p, a in zip(preds, actuals) if p and not a)
    fn = sum(1 for p, a in zip(preds, actuals) if not p and a)
    tn = sum(1 for p, a in zip(preds, actuals) if not p and not a)
    sens = tp / (tp + fn) if (tp + fn) else None
    spec = tn / (tn + fp) if (tn + fp) else None
    ppv = tp / (tp + fp) if (tp + fp) else None
    npv = tn / (tn + fn) if (tn + fn) else None
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "sensitivity": round(sens, 4) if sens is not None else None,
        "specificity": round(spec, 4) if spec is not None else None,
        "ppv": round(ppv, 4) if ppv is not None else None,
        "npv": round(npv, 4) if npv is not None else None,
    }


def _classify_audit_rejection(task: dict, git_diff: str, audit_row: dict) -> dict:
    """Classify a blinded Sonnet rejection into missing_unchanged_file_in_diff vs strict_spec_or_other."""
    baseline_src = sorted(
        p for p in task["files"] if p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py"
    )
    touched = _diff_touched_files(git_diff)
    untouched_src = [p for p in baseline_src if p not in touched]
    defects = audit_row.get("external_defects") or []
    rationale = str(audit_row.get("rationale") or "")
    text_blob = rationale + "\n" + "\n".join(
        f"{d.get('locator', '')} {d.get('desc', '')}" for d in defects
    )
    text_low = text_blob.lower()

    cited_untouched: list[str] = []
    for p in untouched_src:
        base = Path(p).name.lower()
        if p.lower() in text_low or base in text_low:
            cited_untouched.append(p)

    missing_diff_phrase = bool(
        re.search(
            r"(diff\s+(does\s+not|doesn't|did\s+not|didn't)\s+touch|"
            r"not\s+(touched|modified|changed|shown)\s+in\s+the\s+diff|"
            r"no\s+change\s+to|absent\s+from\s+the\s+diff|"
            r"missing\s+from\s+the\s+diff|not\s+in\s+the\s+diff)",
            text_low,
        )
    )
    is_missing_ctx = bool(cited_untouched) or (bool(untouched_src) and missing_diff_phrase)
    return {
        "category": "missing_unchanged_file_in_diff" if is_missing_ctx else "strict_spec_or_other",
        "untouched_baseline_src": untouched_src,
        "cited_untouched": cited_untouched,
        "missing_diff_phrase": missing_diff_phrase,
    }


def run_diagnostics(
    b6_dir: Path = DEFAULT_B6_DIR,
    bank_path: Path = BANK_PATH,
    out_dir: Path = DEFAULT_OUT_DIR,
    md_path: Path = DEFAULT_MD_PATH,
) -> dict:
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    tasks_by_id = {t["task_id"]: t for t in bank["tasks"]}

    receipts = [
        json.loads(ln)
        for ln in (b6_dir / "receipts.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    audit_rows = [
        json.loads(ln)
        for ln in (b6_dir / "audit_results.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    audit_by_id = {r["anon_id"]: r for r in audit_rows}
    blinded_key = json.loads((b6_dir / "blinded_key.json").read_text(encoding="utf-8"))
    audit_summary = json.loads((b6_dir / "audit_summary.json").read_text(encoding="utf-8"))

    by_arm: dict[str, list[dict]] = defaultdict(list)
    by_arm_pair: dict[str, dict[tuple[str, int], dict]] = defaultdict(dict)
    for r in receipts:
        by_arm[r["arm"]].append(r)
        by_arm_pair[r["arm"]][(r["task_id"], int(r["seed"]))] = r

    # 1. Marginal utility overall, by regime, by stratum
    marginal_overall = {
        arm: _summarize_arm_group(by_arm[arm], None if arm == "A2" else by_arm["A2"])
        for arm in ARMS_ORDER
    }
    regimes = sorted({r["regime"] for r in receipts})
    strata = sorted({r["stratum"] for r in receipts})

    marginal_by_regime: dict[str, dict[str, dict]] = {}
    for reg in regimes:
        a2_reg = [r for r in by_arm["A2"] if r["regime"] == reg]
        marginal_by_regime[reg] = {
            arm: _summarize_arm_group(
                [r for r in by_arm[arm] if r["regime"] == reg],
                None if arm == "A2" else a2_reg,
            )
            for arm in ARMS_ORDER
        }

    marginal_by_stratum: dict[str, dict[str, dict]] = {}
    for st in strata:
        a2_st = [r for r in by_arm["A2"] if r["stratum"] == st]
        marginal_by_stratum[st] = {
            arm: _summarize_arm_group(
                [r for r in by_arm[arm] if r["stratum"] == st],
                None if arm == "A2" else a2_st,
            )
            for arm in ARMS_ORDER
        }

    # 2. Paired concordance vs A2, hidden-defect escape rates, and repair stratification
    paired_vs_a2: dict[str, dict] = {}
    pair_keys = sorted(by_arm_pair["A2"].keys())
    for arm in ("D0", "R_ast", "R_comp", "D2*"):
        both_pass = 0
        both_fail = 0
        rescues: list[str] = []
        defect_intros: list[str] = []
        for k in pair_keys:
            pa = bool(by_arm_pair["A2"][k]["l1_l2_pass"])
            pb = bool(by_arm_pair[arm][k]["l1_l2_pass"])
            label = f"{k[0]}#s{k[1]}"
            if pa and pb:
                both_pass += 1
            elif (not pa) and pb:
                rescues.append(label)
            elif pa and (not pb):
                defect_intros.append(label)
            else:
                both_fail += 1
        paired_vs_a2[arm] = {
            "n_pairs": len(pair_keys),
            "both_pass": both_pass,
            "arm_only_rescue": len(rescues),
            "a2_only_defect_intro": len(defect_intros),
            "both_fail": both_fail,
            "mcnemar_two_sided_p": round(_exact_mcnemar_p(len(rescues), len(defect_intros)), 6),
            "rescue_trials": rescues,
            "defect_intro_trials": defect_intros,
        }

    hidden_escape_by_arm: dict[str, dict] = {}
    for arm in ARMS_ORDER:
        local_ok = [r for r in by_arm[arm] if r.get("local_pytest_ok")]
        hidden_fail = [r for r in local_ok if not r["l1_l2_pass"]]
        hidden_escape_by_arm[arm] = {
            "total": len(by_arm[arm]),
            "local_pytest_ok_count": len(local_ok),
            "hidden_defect_escape_count": len(hidden_fail),
            "hidden_defect_escape_rate_given_local_ok": round(len(hidden_fail) / len(local_ok), 4) if local_ok else 0.0,
        }

    repair_stratification: dict[str, dict] = {}
    for arm in ("D2*", "R_comp", "R_ast"):
        w8_trials = [r for r in by_arm[arm] if r.get("w8_validation") is not None]
        trig = [r for r in w8_trials if (r.get("repair_triggers") or {}).get("should_repair")]
        no_trig = [r for r in w8_trials if not (r.get("repair_triggers") or {}).get("should_repair")]
        paid_rep = [r for r in w8_trials if float((r.get("cost_ledger") or {}).get("repair_cost_usd") or 0.0) > 0.0]
        no_paid_rep = [r for r in w8_trials if float((r.get("cost_ledger") or {}).get("repair_cost_usd") or 0.0) <= 0.0]
        repair_spend = sum(float((r.get("cost_ledger") or {}).get("repair_cost_usd") or 0.0) for r in w8_trials)
        repair_stratification[arm] = {
            "w8_audited_trials": len(w8_trials),
            "should_repair_count": len(trig),
            "should_repair_pass_count": sum(1 for r in trig if r["l1_l2_pass"]),
            "should_repair_pass_rate": round(sum(1 for r in trig if r["l1_l2_pass"]) / len(trig), 4) if trig else None,
            "no_trigger_count": len(no_trig),
            "no_trigger_pass_count": sum(1 for r in no_trig if r["l1_l2_pass"]),
            "no_trigger_pass_rate": round(sum(1 for r in no_trig if r["l1_l2_pass"]) / len(no_trig), 4) if no_trig else None,
            "repair_cost_gt0_count": len(paid_rep),
            "repair_cost_gt0_pass_count": sum(1 for r in paid_rep if r["l1_l2_pass"]),
            "repair_cost_gt0_pass_rate": round(sum(1 for r in paid_rep if r["l1_l2_pass"]) / len(paid_rep), 4) if paid_rep else None,
            "no_repair_cost_count": len(no_paid_rep),
            "no_repair_cost_pass_rate": round(sum(1 for r in no_paid_rep if r["l1_l2_pass"]) / len(no_paid_rep), 4) if no_paid_rep else None,
            "total_repair_spend_usd": round(repair_spend, 6),
        }

    # 3. W8 predictive validity vs deterministic acceptance
    def _w8_eval(rows: list[dict]) -> dict:
        valid_rows = [
            r for r in rows
            if r.get("w8_validation") is not None and r["w8_validation"].get("w8_mean") is not None
        ]
        scores = [float(r["w8_validation"]["w8_mean"]) for r in valid_rows]
        pass_labels = [bool(r["l1_l2_pass"]) for r in valid_rows]
        s1_labels = [int(r["escaped_by_sev"].get("S1_critical", 0)) > 0 for r in valid_rows]
        pass_scores = [s for s, y in zip(scores, pass_labels) if y]
        fail_scores = [s for s, y in zip(scores, pass_labels) if not y]
        auc_pass = _mann_whitney_auc(scores, pass_labels)
        auc_s1 = _mann_whitney_auc([-s for s in scores], s1_labels)
        ge06 = [s >= 0.6 for s in scores]
        should_rep = [bool((r.get("repair_triggers") or {}).get("should_repair")) for r in valid_rows]
        trig_counts = {
            k: sum(1 for r in valid_rows if (r.get("repair_triggers") or {}).get(k))
            for k in REPAIR_TRIGGER_KEYS
        }
        return {
            "n": len(valid_rows),
            "pass_count": len(pass_scores),
            "fail_count": len(fail_scores),
            "s1_escape_trial_count": sum(1 for y in s1_labels if y),
            "mean_w8_pass": round(mean(pass_scores), 4) if pass_scores else None,
            "median_w8_pass": round(median(pass_scores), 4) if pass_scores else None,
            "mean_w8_fail": round(mean(fail_scores), 4) if fail_scores else None,
            "median_w8_fail": round(median(fail_scores), 4) if fail_scores else None,
            "roc_auc_w8_predicts_pass": round(auc_pass, 4) if auc_pass is not None else None,
            "roc_auc_neg_w8_predicts_s1_escape": round(auc_s1, 4) if auc_s1 is not None else None,
            "threshold_ge_0_6_vs_pass": _binary_confusion(ge06, pass_labels),
            "should_repair_vs_fail": _binary_confusion(should_rep, [not y for y in pass_labels]),
            "should_repair_vs_s1_escape": _binary_confusion(should_rep, s1_labels),
            "trigger_counts": trig_counts,
        }

    all_w8 = [r for r in receipts if r.get("w8_validation") is not None]
    w8_validity = {
        "overall": _w8_eval(all_w8),
        "by_arm": {arm: _w8_eval(by_arm[arm]) for arm in ("D2*", "R_comp", "R_ast")},
    }

    # 4. Zero R_comp escalations diagnosis
    guarded_diag: dict[str, dict] = {}
    for arm in ("R_comp", "R_ast"):
        guarded = [
            r for r in by_arm[arm]
            if (r.get("route_info") or {}).get("selected_branch") == "A2_fast_with_escalation_guard"
        ]
        local_ok_cnt = sum(1 for r in guarded if r.get("local_pytest_ok"))
        gt2_scope_cnt = sum(1 for r in guarded if len(_diff_changed_scope_files(r.get("git_diff", ""))) > 2)
        esc_used_cnt = sum(int(r.get("escalations_used") or 0) for r in guarded)
        pass_cnt = sum(1 for r in guarded if r["l1_l2_pass"])
        escalated_failures = [
            {
                "task_id": r["task_id"],
                "seed": r["seed"],
                "local_pytest_ok": r["local_pytest_ok"],
                "changed_scope_count": len(_diff_changed_scope_files(r.get("git_diff", ""))),
                "escalations_used": int(r.get("escalations_used") or 0),
                "escaped_by_sev": r["escaped_by_sev"],
            }
            for r in guarded
            if (not r["l1_l2_pass"]) and int(r.get("escalations_used") or 0) > 0
        ]
        bypassed_failures = [
            {
                "task_id": r["task_id"],
                "seed": r["seed"],
                "local_pytest_ok": r["local_pytest_ok"],
                "changed_scope_count": len(_diff_changed_scope_files(r.get("git_diff", ""))),
                "escalations_used": int(r.get("escalations_used") or 0),
                "escaped_by_sev": r["escaped_by_sev"],
            }
            for r in guarded
            if (not r["l1_l2_pass"]) and int(r.get("escalations_used") or 0) == 0
        ]
        guarded_diag[arm] = {
            "guarded_trial_count": len(guarded),
            "local_pytest_ok_count": local_ok_cnt,
            "local_pytest_fail_count": len(guarded) - local_ok_cnt,
            "changed_scope_gt_2_count": gt2_scope_cnt,
            "escalations_used_total": esc_used_cnt,
            "l1_l2_pass_count": pass_cnt,
            "l1_l2_fail_count": len(escalated_failures) + len(bypassed_failures),
            "escaped_s1_total": sum(int(r["escaped_by_sev"].get("S1_critical", 0)) for r in guarded),
            "escalated_failures": escalated_failures,
            "bypassed_failures": bypassed_failures,
        }

    # 5. Task-level conditions for positive organizational benefit
    feat_names = (
        "import_edges",
        "repo_py_files",
        "predicted_scope_count",
        "baseline_src_loc",
        "spec_requirement_clauses",
    )
    task_feats: dict[str, dict] = {}
    for t in bank["tasks"]:
        tid = t["task_id"]
        task_feats[tid] = by_arm_pair["R_comp"][(tid, 0)]["route_info"]["prospective_features"]

    task_deltas_d2: list[float] = []
    task_deltas_d0: list[float] = []
    task_deltas_rast: list[float] = []
    feat_vectors: dict[str, list[float]] = {fn: [] for fn in feat_names}
    d2_benefit_tasks: list[dict] = []
    d2_harm_tasks: list[dict] = []

    for t in bank["tasks"]:
        tid = t["task_id"]
        a2_m = mean(1.0 if by_arm_pair["A2"][(tid, s)]["l1_l2_pass"] else 0.0 for s in (0, 1))
        d2_m = mean(1.0 if by_arm_pair["D2*"][(tid, s)]["l1_l2_pass"] else 0.0 for s in (0, 1))
        d0_m = mean(1.0 if by_arm_pair["D0"][(tid, s)]["l1_l2_pass"] else 0.0 for s in (0, 1))
        ra_m = mean(1.0 if by_arm_pair["R_ast"][(tid, s)]["l1_l2_pass"] else 0.0 for s in (0, 1))
        dd2 = d2_m - a2_m
        task_deltas_d2.append(dd2)
        task_deltas_d0.append(d0_m - a2_m)
        task_deltas_rast.append(ra_m - a2_m)
        for fn in feat_names:
            feat_vectors[fn].append(float(task_feats[tid][fn]))
        if dd2 > 0:
            d2_benefit_tasks.append({"task_id": tid, "regime": t["regime"], "stratum": t["stratum"], "delta": dd2})
        elif dd2 < 0:
            d2_harm_tasks.append({"task_id": tid, "regime": t["regime"], "stratum": t["stratum"], "delta": dd2})

    spearman_correlations = {
        fn: {
            "rho_D2star_minus_A2": round(_spearman_rho(feat_vectors[fn], task_deltas_d2) or 0.0, 4),
            "rho_D0_minus_A2": round(_spearman_rho(feat_vectors[fn], task_deltas_d0) or 0.0, 4),
            "rho_Rast_minus_A2": round(_spearman_rho(feat_vectors[fn], task_deltas_rast) or 0.0, 4),
        }
        for fn in feat_names
    }

    # 6. Audit-context failure breakdown (29/108 valid sentinels + 8 initial + all real discrepancies)
    valid_sentinel_rejects: list[dict] = []
    valid_sentinel_total = 0
    for aid, meta in blinded_key.items():
        if meta.get("kind") != "sentinel_valid":
            continue
        valid_sentinel_total += 1
        ar = audit_by_id.get(aid)
        if not ar or ar.get("verdict") != "REVISE":
            continue
        t = tasks_by_id[meta["task_id"]]
        diff_txt = _patch_to_diff(t, t["reference_patch"])
        cls = _classify_audit_rejection(t, diff_txt, ar)
        valid_sentinel_rejects.append({"anon_id": aid, "task_id": meta["task_id"], **cls})

    valid_sent_counts = Counter(x["category"] for x in valid_sentinel_rejects)

    initial_disc_ids = {d["anon_id"] for d in audit_summary.get("discrepancies", [])}
    initial_disc_details: list[dict] = []
    for d in audit_summary.get("discrepancies", []):
        tid = d["task_id"]
        t = tasks_by_id[tid]
        rec = by_arm_pair[d["arm"]][(tid, int(d["seed"]))]
        ar = audit_by_id[d["anon_id"]]
        cls = _classify_audit_rejection(t, rec.get("git_diff", ""), ar)
        initial_disc_details.append({"anon_id": d["anon_id"], "task_id": tid, "arm": d["arm"], "seed": d["seed"], **cls})
    init_disc_counts = Counter(x["category"] for x in initial_disc_details)

    all_real_revise_on_pass: list[dict] = []
    for aid, meta in blinded_key.items():
        if meta.get("kind") != "trial" or not meta.get("l1_l2_pass"):
            continue
        ar = audit_by_id.get(aid)
        if not ar or ar.get("verdict") != "REVISE":
            continue
        t = tasks_by_id[meta["task_id"]]
        rec = by_arm_pair[meta["arm"]][(meta["task_id"], int(meta["seed"]))]
        cls = _classify_audit_rejection(t, rec.get("git_diff", ""), ar)
        all_real_revise_on_pass.append(
            {
                "anon_id": aid,
                "task_id": meta["task_id"],
                "arm": meta["arm"],
                "seed": meta["seed"],
                "in_initial_8": aid in initial_disc_ids,
                **cls,
            }
        )
    all_real_revise_counts = Counter(x["category"] for x in all_real_revise_on_pass)

    # Optional U24 v2 qualification if already run
    u24_qual_path = out_dir / "repaired_auditor_u24_qualification.json"
    u24_qual = json.loads(u24_qual_path.read_text(encoding="utf-8")) if u24_qual_path.is_file() else None

    diag = {
        "total_receipts": len(receipts),
        "marginal_overall": marginal_overall,
        "marginal_by_regime": marginal_by_regime,
        "marginal_by_stratum": marginal_by_stratum,
        "paired_vs_A2": paired_vs_a2,
        "hidden_defect_escape_by_arm": hidden_escape_by_arm,
        "repair_stratification": repair_stratification,
        "w8_predictive_validity": w8_validity,
        "zero_rcomp_escalation_diagnosis": guarded_diag,
        "task_level_benefit_conditions": {
            "spearman_correlations": spearman_correlations,
            "d2star_benefit_tasks": d2_benefit_tasks,
            "d2star_harm_tasks": d2_harm_tasks,
        },
        "audit_context_failure_breakdown": {
            "valid_sentinels_total": valid_sentinel_total,
            "valid_sentinels_rejected": len(valid_sentinel_rejects),
            "valid_sentinel_rejection_counts": dict(valid_sent_counts),
            "valid_sentinel_rejects": valid_sentinel_rejects,
            "initial_discrepancies_total": len(initial_disc_details),
            "initial_discrepancy_counts": dict(init_disc_counts),
            "initial_discrepancies": initial_disc_details,
            "all_audited_oracle_pass_sonnet_revise_total": len(all_real_revise_on_pass),
            "all_audited_oracle_pass_sonnet_revise_counts": dict(all_real_revise_counts),
        },
        "repaired_auditor_u24_qualification": u24_qual,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "diagnostics.json").write_text(json.dumps(diag, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown(diag), encoding="utf-8")
    return diag


def _render_markdown(d: dict) -> str:
    ov = d["marginal_overall"]
    lines = [
        "# OCMA-2 B6 GDSS Diagnostic Campaign (2026-12-04)",
        "",
        f"- **Scope:** Read-only diagnostic over all `{d['total_receipts']}` B6 confirmatory trials (`216` pairs/arm) + `974` blinded Sonnet audit records. Original B5 frozen files and `b6_confirmatory/` receipts remain 100% untouched.",
        "- **Preserved OCMA-2 Verdict:** `R_comp vs D2*` = `FALSIFIED_QUALITY`; original B6 blinded Sonnet specificity = `0.7315 < 0.85`; `A2` assay-sensitivity warning active.",
        "",
        "## 1. Marginal Organizational Utility (`A2 -> D0 -> R_ast -> R_comp -> D2*`)",
        "",
        "| Arm | Pass/216 | Pass Rate | DER_S1 | Cost (USD) | Passes/USD | ΔPass vs A2 | ΔCost vs A2 | ΔPass/ΔCost |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm in ARMS_ORDER:
        m = ov[arm]
        dv = m.get("delta_vs_A2") or {}
        dp = dv.get("delta_passes", 0)
        dc = dv.get("delta_cost_usd", 0.0)
        mpd = dv.get("marginal_passes_per_incremental_usd")
        mpd_s = f"{mpd:.2f}" if mpd is not None else "—"
        lines.append(
            f"| {arm} | {m['passes']}/216 | {m['pass_rate']:.4f} | {m['der_s1']:.4f} | "
            f"${m['total_cost_usd']:.4f} | {m['passes_per_usd']:.2f} | {dp:+d} | ${dc:+.4f} | {mpd_s} |"
        )

    lines += ["", "### Cost Ledger Breakdown (USD)", "", "| Arm | Exec | Audit | Repair | Routing | Esc | Total |", "|---|---:|---:|---:|---:|---:|---:|"]
    for arm in ARMS_ORDER:
        cl = ov[arm]["cost_ledger"]
        lines.append(
            f"| {arm} | ${cl['exec_cost_usd']:.4f} | ${cl['audit_cost_usd']:.4f} | ${cl['repair_cost_usd']:.4f} | "
            f"${cl['routing_cost_usd']:.4f} | ${cl['escalation_cost_usd']:.4f} | ${cl['total_cost_usd']:.4f} |"
        )

    lines += ["", "### By Regime (`simple`, `coupled`, `deep`)", "", "| Regime | Arm | Pass/N | Pass Rate | DER_S1 | Cost (USD) | ΔPass vs A2 |", "|---|---|---:|---:|---:|---:|---:|"]
    for reg, arm_map in d["marginal_by_regime"].items():
        for arm in ARMS_ORDER:
            m = arm_map[arm]
            dp = (m.get("delta_vs_A2") or {}).get("delta_passes", 0)
            lines.append(f"| {reg} | {arm} | {m['passes']}/{m['n']} | {m['pass_rate']:.4f} | {m['der_s1']:.4f} | ${m['total_cost_usd']:.4f} | {dp:+d} |")

    lines += ["", "## 2. Paired `(task_id, seed)` Concordance vs `A2` & Repair Transitions", "", "| Arm vs A2 | Both Pass | Arm Rescues (`A2=0,Arm=1`) | Defect Intro (`A2=1,Arm=0`) | Both Fail | Trial-level McNemar p (unclustered, n=216) |", "|---|---:|---:|---:|---:|---:|"]
    for arm, p in d["paired_vs_A2"].items():
        lines.append(f"| {arm} | {p['both_pass']} | {p['arm_only_rescue']} | {p['a2_only_defect_intro']} | {p['both_fail']} | {p['mcnemar_two_sided_p']:.4f} |")

    lines += ["", "### Hidden-Defect Escape (`local_pytest_ok == True` yet `l1_l2_pass == False`)", "", "| Arm | Local Pytest OK | Hidden Fail | Escape Rate |", "|---|---:|---:|---:|"]
    for arm in ARMS_ORDER:
        h = d["hidden_defect_escape_by_arm"][arm]
        lines.append(f"| {arm} | {h['local_pytest_ok_count']}/{h['total']} | {h['hidden_defect_escape_count']} | {h['hidden_defect_escape_rate_given_local_ok']:.4f} |")

    lines += [
        "",
        "### Bounded Repair Stratification (`repair_cost_usd > 0` Executed vs Final Post-Repair `aud2` Residual `should_repair`)",
        "",
        "Note: `router.py` overwrites initial `aud1` `w8_validation`/`repair_triggers` with post-repair `aud2` whenever bounded repair executes (`82` total repaired trials across `D2*`, `R_comp`, `R_ast`).",
        "",
        "| Arm | W8 Trials | Repaired (`cost>0`) | Repaired Pass Rate | No-Repair Pass Rate | Post-Repair Residual Trigger (`aud2`) | Residual Pass Rate | Repair Spend |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, rs in d["repair_stratification"].items():
        rpr = f"{rs['repair_cost_gt0_pass_rate']:.4f}" if rs["repair_cost_gt0_pass_rate"] is not None else "—"
        nrpr = f"{rs['no_repair_cost_pass_rate']:.4f}" if rs["no_repair_cost_pass_rate"] is not None else "—"
        tpr = f"{rs['should_repair_pass_rate']:.4f}" if rs["should_repair_pass_rate"] is not None else "—"
        lines.append(
            f"| {arm} | {rs['w8_audited_trials']} | {rs['repair_cost_gt0_count']} ({rs['repair_cost_gt0_pass_count']} pass) | "
            f"{rpr} | {nrpr} | {rs['should_repair_count']} | {tpr} | ${rs['total_repair_spend_usd']:.4f} |"
        )

    w8o = d["w8_predictive_validity"]["overall"]
    c06 = w8o["threshold_ge_0_6_vs_pass"]
    csr = w8o["should_repair_vs_s1_escape"]
    rs_tot = sum(rs["should_repair_count"] for rs in d["repair_stratification"].values())
    lines += [
        "",
        "## 3. Final Post-Repair (`aud2`) `W8` Predictive Validity vs Deterministic Acceptance",
        "",
        f"- **Overall audited (`n={w8o['n']}`, final post-repair `aud2` receipt values):** `ROC-AUC(w8_mean -> l1_l2_pass) = {w8o['roc_auc_w8_predicts_pass']}`, `ROC-AUC(-w8_mean -> S1_escape) = {w8o['roc_auc_neg_w8_predicts_s1_escape']}`.",
        f"- **`w8_mean` distribution (`aud2`):** pass mean=`{w8o['mean_w8_pass']}` (median `{w8o['median_w8_pass']}`), fail mean=`{w8o['mean_w8_fail']}` (median `{w8o['median_w8_fail']}`).",
        f"- **Final `w8_mean >= 0.6` vs `l1_l2_pass`:** TP={c06['tp']}, FP={c06['fp']}, FN={c06['fn']}, TN={c06['tn']} (sens={c06['sensitivity']}, spec={c06['specificity']}).",
        f"- **Final post-repair residual `should_repair` (`n={rs_tot}` across arms, `{w8o['should_repair_vs_s1_escape']['tp']+w8o['should_repair_vs_s1_escape']['fp']}` flagged) vs `S1_critical` escape:** TP={csr['tp']}, FP={csr['fp']}, FN={csr['fn']}, TN={csr['tn']} (sens={csr['sensitivity']}, spec={csr['specificity']}).",
        f"- **Final post-repair (`aud2`) trigger counts:** `{w8o['trigger_counts']}`.",
        "",
        "## 4. Zero `R_comp` Escalations Diagnosis",
        "",
    ]
    for arm, gd in d["zero_rcomp_escalation_diagnosis"].items():
        lines.append(
            f"- **`{arm}` (`A2_fast_with_escalation_guard`):** `{gd['guarded_trial_count']}` trials, "
            f"`local_pytest_ok={gd['local_pytest_ok_count']}/{gd['guarded_trial_count']}`, "
            f"`changed_scope > 2 = {gd['changed_scope_gt_2_count']}`, `escalations_used={gd['escalations_used_total']}`, "
            f"`l1_l2_pass={gd['l1_l2_pass_count']}/{gd['guarded_trial_count']}`, `escaped_S1={gd['escaped_s1_total']}`, "
            f"`escalated_failures={len(gd['escalated_failures'])}`, `bypassed_failures={len(gd['bypassed_failures'])}`."
        )

    lines += ["", "## 5. Task-Level Benefit Conditions (Spearman rho vs Prospective Features)", "", "| Feature | rho(D2* - A2) | rho(D0 - A2) | rho(R_ast - A2) |", "|---|---:|---:|---:|"]
    for fn, corrs in d["task_level_benefit_conditions"]["spearman_correlations"].items():
        lines.append(f"| {fn} | {corrs['rho_D2star_minus_A2']:+.4f} | {corrs['rho_D0_minus_A2']:+.4f} | {corrs['rho_Rast_minus_A2']:+.4f} |")

    ac = d["audit_context_failure_breakdown"]
    lines += [
        "",
        "## 6. Blinded Audit Context-Failure Breakdown",
        "",
        f"- **Valid sentinels rejected:** `{ac['valid_sentinels_rejected']}/{ac['valid_sentinels_total']}` -> `{ac['valid_sentinel_rejection_counts']}`.",
        f"- **Initial real-trial discrepancies (`8/390`):** `{ac['initial_discrepancy_counts']}`.",
        f"- **All audited `l1_l2_pass==True` with Sonnet `REVISE` (`{ac['all_audited_oracle_pass_sonnet_revise_total']}`):** `{ac['all_audited_oracle_pass_sonnet_revise_counts']}`.",
    ]

    u24 = d.get("repaired_auditor_u24_qualification")
    if u24:
        lines += [
            "",
            "## 7. Repaired Blinded Auditor v2 (`U01`–`U24` Disjoint Qualification)",
            "",
            f"- **Model:** `{u24['model']}` (`n_valid={u24['n_valid']}`, `n_invalid={u24['n_invalid']}`, `arm_leak_hits={u24['arm_leak_hits']}`, `cost=${u24['total_cost_usd']:.4f}`).",
            f"- **Specificity:** `{u24['specificity']:.4f}` (95% CI `{u24['specificity_ci95']}`); **Sensitivity:** `{u24['sensitivity']:.4f}` (95% CI `{u24['sensitivity_ci95']}`); **`meets_v2_gate={u24['meets_v2_gate']}`**.",
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Run read-only GDSS diagnostics on OCMA-2 B6 receipts.")
    ap.add_argument("--b6-dir", type=Path, default=DEFAULT_B6_DIR)
    ap.add_argument("--bank", type=Path, default=BANK_PATH)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--md-path", type=Path, default=DEFAULT_MD_PATH)
    args = ap.parse_args()
    diag = run_diagnostics(args.b6_dir, args.bank, args.out_dir, args.md_path)
    print(json.dumps({
        "total_receipts": diag["total_receipts"],
        "w8_roc_auc_pass": diag["w8_predictive_validity"]["overall"]["roc_auc_w8_predicts_pass"],
        "valid_sentinel_rejection_counts": diag["audit_context_failure_breakdown"]["valid_sentinel_rejection_counts"],
        "initial_discrepancy_counts": diag["audit_context_failure_breakdown"]["initial_discrepancy_counts"],
    }, indent=2))


if __name__ == "__main__":
    main()
