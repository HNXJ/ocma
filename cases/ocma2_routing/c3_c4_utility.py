"""Checks C3 & C4: Baseline comparison across 50 tasks and retrospective decision utility on OCMA-1."""
from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path

from cases.ocma2_routing.complexity import classify_prospective_regime, extract_prospective_features
from cases.ocma2_routing.sentinels_b1 import (
    HELDOUT_CALIBRATION_TASKS,
    OCMA1_CONFIRMATORY_PATH,
    materialize_task_repo,
)
from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing.sentinels_c2_confirm import CONFIRM_CALIBRATION_TASKS

REPO_ROOT = Path(__file__).resolve().parents[2]
REGIME_ORD = {"simple": 0, "coupled": 1, "deep": 2}
REGIMES = ("simple", "coupled", "deep")


def _baselines_from_features(feats: dict, prompt: str, majority_label: str) -> dict[str, str]:
    n_py = int(feats["repo_py_files"])
    n_edges = int(feats["import_edges"])
    plen = len(prompt)
    return {
        "prospective_complexity": classify_prospective_regime(feats)["predicted_regime"],
        "majority_class": majority_label,
        "heuristic_multi_file": "coupled" if n_py > 1 else "simple",
        "heuristic_prompt_len": "simple" if plen < 240 else ("coupled" if plen < 340 else "deep"),
        "heuristic_ast_edges": "simple" if n_edges == 0 else ("coupled" if n_edges == 1 else "deep"),
    }


def _classification_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    n = len(y_true)
    acc = sum(1 for yt, yp in zip(y_true, y_pred) if yt == yp) / n if n else 0.0
    mae = sum(abs(REGIME_ORD[yt] - REGIME_ORD[yp]) for yt, yp in zip(y_true, y_pred)) / n if n else 0.0
    f1s = []
    for cls in REGIMES:
        tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == cls and yp == cls)
        fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt != cls and yp == cls)
        fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == cls and yp != cls)
        f1 = (2.0 * tp) / (2.0 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0
        f1s.append(f1)
    return {
        "n": n,
        "accuracy": round(acc, 4),
        "macro_f1": round(sum(f1s) / len(f1s), 4),
        "ordinal_mae": round(mae, 4),
    }


def evaluate_c3_baselines(task_groups: dict[str, list[dict]]) -> tuple[dict, dict[str, dict[str, str]]]:
    """Run strictly pre-execution C3 baseline comparison across OCMA-1, B1, C2, and pooled 50 tasks."""
    pooled = [t for grp in task_groups.values() for t in grp]
    all_labels = [t["regime"] for t in pooled]
    modal = Counter(all_labels).most_common(1)[0][0]
    preds_by_group: dict[str, dict[str, list[str]]] = {g: {} for g in task_groups}
    ocma1_task_preds: dict[str, dict[str, str]] = {}

    with tempfile.TemporaryDirectory(prefix="ocma2_c3_") as tmp:
        root = Path(tmp)
        for gname, tlist in task_groups.items():
            for t in tlist:
                rdir = root / f"{gname}_{t['task_id']}"
                materialize_task_repo(t, rdir)
                feats = extract_prospective_features(t["prompt"], rdir)
                row_preds = _baselines_from_features(feats, t["prompt"], modal)
                if gname == "ocma1_18":
                    ocma1_task_preds[t["task_id"]] = row_preds
                for mname, plab in row_preds.items():
                    preds_by_group[gname].setdefault(mname, []).append(plab)

    out = {}
    for gname, tlist in task_groups.items():
        yt = [t["regime"] for t in tlist]
        out[gname] = {m: _classification_metrics(yt, preds_by_group[gname][m]) for m in preds_by_group[gname]}
    pooled_yt = [t["regime"] for grp in task_groups.values() for t in grp]
    out[f"pooled_{len(pooled_yt)}"] = {}
    for m in preds_by_group["ocma1_18"]:
        pooled_yp = [p for g in task_groups for p in preds_by_group[g][m]]
        out[f"pooled_{len(pooled_yt)}"][m] = _classification_metrics(pooled_yt, pooled_yp)
    return out, ocma1_task_preds


def evaluate_c4_decision_utility(
    ocma1_receipts_path: Path,
    ocma1_task_preds: dict[str, dict[str, str]],
    ocma1_tasks: list[dict],
) -> dict:
    """Measure counterfactual routing E_agg and DER utility on OCMA-1 confirmatory receipts."""
    rows = [json.loads(ln) for ln in ocma1_receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    by_ta: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        by_ta.setdefault((r["task_id"], r["arm"]), []).append(r)

    def _agg(chosen_arm_by_task: dict[str, str]) -> dict:
        passes = 0
        trials = 0
        cost = 0.0
        esc = 0
        tot = 0
        s1_esc = 0
        s1_tot = 0
        for t in ocma1_tasks:
            tid = t["task_id"]
            arm = chosen_arm_by_task[tid]
            for r in by_ta[(tid, arm)]:
                trials += 1
                if r["l1_l2_pass"] and not r["budget_exhausted"]:
                    passes += 1
                cost += float(r["cost_usd"])
                esc += sum(r["planted_defects_escaped_by_sev"].values())
                tot += sum(r["planted_defects_total_by_sev"].values())
                s1_esc += r["planted_defects_escaped_by_sev"].get("S1_critical", 0)
                s1_tot += r["planted_defects_total_by_sev"].get("S1_critical", 0)
        return {
            "passes": passes,
            "trials": trials,
            "pass_rate": round(passes / trials, 4) if trials else 0.0,
            "cost_usd": round(cost, 4),
            "E_agg": round(passes / cost, 4) if cost > 0 else 0.0,
            "DER_planted": round(esc / tot, 4) if tot > 0 else 0.0,
            "DER_S1": round(s1_esc / s1_tot, 4) if s1_tot > 0 else 0.0,
        }

    fixed = {a: _agg({t["task_id"]: a for t in ocma1_tasks}) for a in ("A2", "D0", "D1", "D2")}
    d2_e = fixed["D2"]["E_agg"]
    d2_der = fixed["D2"]["DER_planted"]
    d2_pass = fixed["D2"]["pass_rate"]
    d2_s1 = fixed["D2"]["DER_S1"]
    a2_der = fixed["A2"]["DER_planted"]
    a2_pass = fixed["A2"]["pass_rate"]
    a2_s1 = fixed["A2"]["DER_S1"]

    true_regime_by_t = {t["task_id"]: t["regime"] for t in ocma1_tasks}
    policies = {}
    for pol_name, reg_map in (
        ("policy_A2_D1_D2", {"simple": "A2", "coupled": "D1", "deep": "D2"}),
        ("policy_A2_D2_D2", {"simple": "A2", "coupled": "D2", "deep": "D2"}),
    ):
        pol_res = {}
        for mname in ("prospective_complexity", "heuristic_multi_file", "heuristic_prompt_len", "heuristic_ast_edges", "majority_class"):
            chosen = {tid: reg_map[ocma1_task_preds[tid][mname]] for tid in ocma1_task_preds}
            st = _agg(chosen)
            st["e_ratio_vs_D2"] = round(st["E_agg"] / d2_e, 4)
            st["pass_diff_vs_D2"] = round(st["pass_rate"] - d2_pass, 4)
            st["pass_diff_vs_A2"] = round(st["pass_rate"] - a2_pass, 4)
            st["s1_diff_vs_D2"] = round(st["DER_S1"] - d2_s1, 4)
            st["s1_diff_vs_A2"] = round(st["DER_S1"] - a2_s1, 4)
            st["der_diff_vs_D2"] = round(st["DER_planted"] - d2_der, 4)
            st["der_diff_vs_A2"] = round(st["DER_planted"] - a2_der, 4)
            pol_res[mname] = st
        # Hindsight labeled regime routing reference
        oracle_st = _agg({tid: reg_map[true_regime_by_t[tid]] for tid in true_regime_by_t})
        oracle_st["e_ratio_vs_D2"] = round(oracle_st["E_agg"] / d2_e, 4)
        oracle_st["pass_diff_vs_D2"] = round(oracle_st["pass_rate"] - d2_pass, 4)
        oracle_st["pass_diff_vs_A2"] = round(oracle_st["pass_rate"] - a2_pass, 4)
        oracle_st["s1_diff_vs_D2"] = round(oracle_st["DER_S1"] - d2_s1, 4)
        oracle_st["s1_diff_vs_A2"] = round(oracle_st["DER_S1"] - a2_s1, 4)
        oracle_st["der_diff_vs_D2"] = round(oracle_st["DER_planted"] - d2_der, 4)
        oracle_st["der_diff_vs_A2"] = round(oracle_st["DER_planted"] - a2_der, 4)
        pol_res["labeled_regime_oracle"] = oracle_st
        policies[pol_name] = pol_res

    def _icer(hi: dict, lo: dict) -> float | None:
        dp = hi["passes"] - lo["passes"]
        return round((hi["cost_usd"] - lo["cost_usd"]) / dp, 4) if dp > 0 else None

    p1 = policies["policy_A2_D1_D2"]
    icer_summary = {
        "prospective_complexity_vs_heuristic_ast_edges": _icer(p1["prospective_complexity"], p1["heuristic_ast_edges"]),
        "prospective_complexity_vs_A2": _icer(p1["prospective_complexity"], fixed["A2"]),
        "heuristic_ast_edges_vs_A2": _icer(p1["heuristic_ast_edges"], fixed["A2"]),
        "note": "A2 retains highest aggregate passes/USD; routing policies trade higher pass rate and lower defect escape against incremental USD cost.",
    }
    return {"fixed_arms": fixed, "routing_policies": policies, "icer_summary": icer_summary}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(REPO_ROOT / "evidence" / "ocma2_routing" / "c3_c4_complexity_utility.json"))
    args = ap.parse_args(argv)

    ocma1_tasks = json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]
    groups = {
        "ocma1_18": ocma1_tasks,
        "heldout_b1_8": HELDOUT_CALIBRATION_TASKS,
        "fresh_c2_24": FRESH_CALIBRATION_TASKS,
        "confirm_u24": CONFIRM_CALIBRATION_TASKS,
    }
    c3, ocma1_preds = evaluate_c3_baselines(groups)
    ocma1_rec = REPO_ROOT / "evidence" / "ocma1_eval" / "confirmatory" / "receipts.jsonl"
    c4 = evaluate_c4_decision_utility(ocma1_rec, ocma1_preds, ocma1_tasks)
    out = {"c3_baselines": c3, "c4_decision_utility": c4}
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
