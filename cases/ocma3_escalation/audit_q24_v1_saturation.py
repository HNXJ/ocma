"""Quantitative audit of why A2 (1x Haiku) saturated Q24 v1 at 48/48 (1.0000)."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re
from statistics import mean, median

from cases.ocma3_escalation.bank_q24 import Q24_TASKS

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RECEIPTS = REPO_ROOT / "evidence" / "ocma3_escalation" / "p3_pilot_receipts.jsonl"
DEFAULT_JSON_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "q24_v1_saturation_audit_2026-12-04.json"
DEFAULT_MD_OUT = REPO_ROOT / "evidence" / "ocma3_escalation" / "q24_v1_saturation_audit_2026-12-04.md"

FORMULA_CUES = (
    "if ",
    "raise ",
    "clamp",
    "reject ",
    "must ",
    "formula",
    "max(",
    "min(",
    "abs(",
    "0.0",
    "<=",
    ">=",
    "==",
    "!=",
)


def _src_symbols(files: dict[str, str]) -> set[str]:
    syms: set[str] = set()
    for p, content in files.items():
        if p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py":
            try:
                tree = ast.parse(content)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    syms.add(node.name)
    return syms


def _diff_stats(diff_text: str) -> dict[str, int]:
    src_files: set[str] = set()
    src_changed = 0
    test_changed = 0
    total_changed = 0
    cur_file = ""
    for ln in diff_text.splitlines():
        if ln.startswith("+++ b/"):
            cur_file = ln[6:].strip()
            if cur_file.startswith("src/"):
                src_files.add(cur_file)
        elif (ln.startswith("+") and not ln.startswith("+++")) or (ln.startswith("-") and not ln.startswith("---")):
            total_changed += 1
            if cur_file.startswith("src/"):
                src_changed += 1
            elif cur_file.startswith("tests/"):
                test_changed += 1
    return {
        "n_src_files": len(src_files),
        "src_changed": src_changed,
        "test_changed": test_changed,
        "total_changed": total_changed,
    }


def _called_symbols(code: str) -> set[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.add(node.func.attr)
        elif isinstance(node, ast.Name):
            names.add(node.id)
    return names


def run_saturation_audit(
    receipts_path: Path = DEFAULT_RECEIPTS,
    json_out: Path = DEFAULT_JSON_OUT,
    md_out: Path = DEFAULT_MD_OUT,
) -> dict:
    receipts = [json.loads(ln) for ln in receipts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    a2_rows = [r for r in receipts if r.get("arm") == "A2"]

    n_tasks = len(Q24_TASKS)
    prompt_names_src_file = 0
    prompt_names_symbol = 0
    prompt_prescribes_rule = 0
    baseline_src_lines: list[int] = []
    baseline_doc_files = 0
    ref_multifile_src = 0
    ref_touches_tests = 0
    naive_traps_defined = 0
    vis_overlaps_frozen_target_or_exc = 0

    for t in Q24_TASKS:
        prompt = t["prompt"]
        src_paths = [p for p in t["files"] if p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py"]
        if any(p in prompt or Path(p).name in prompt for p in src_paths):
            prompt_names_src_file += 1
        syms = _src_symbols(t["files"])
        if any(re.search(rf"\b{re.escape(s)}\b", prompt) for s in syms):
            prompt_names_symbol += 1
        if sum(1 for cue in FORMULA_CUES if cue in prompt.lower()) >= 2:
            prompt_prescribes_rule += 1
        baseline_src_lines.append(sum(len(t["files"][p].splitlines()) for p in src_paths))
        if any(p.startswith("docs/") for p in t["files"]):
            baseline_doc_files += 1
        ref_src_paths = [p for p in t["reference_patch"] if p.startswith("src/")]
        if len(ref_src_paths) >= 2:
            ref_multifile_src += 1
        if any(p.startswith("tests/") for p in t["reference_patch"]):
            ref_touches_tests += 1
        if t.get("naive_local_fix"):
            naive_traps_defined += 1

        vis_code = "\n".join(t["visible_checks"].values())
        frz_code = "\n".join(t["frozen_tests"].values())
        vis_syms = _called_symbols(vis_code) & syms
        frz_syms = _called_symbols(frz_code) & syms
        vis_exc = set(re.findall(r"pytest\.raises\(([A-Za-z0-9_]+)", vis_code))
        frz_exc = set(re.findall(r"pytest\.raises\(([A-Za-z0-9_]+)", frz_code))
        if (vis_syms & frz_syms) or (vis_exc & frz_exc):
            vis_overlaps_frozen_target_or_exc += 1

    a2_stats = [_diff_stats(r.get("final_patch_diff") or "") for r in a2_rows]
    one_src_edits = sum(1 for s in a2_stats if s["n_src_files"] <= 1)
    multi_src_edits = sum(1 for s in a2_stats if s["n_src_files"] >= 2)
    src_lines = [s["src_changed"] for s in a2_stats]
    test_lines = [s["test_changed"] for s in a2_stats]
    tot_lines = [s["total_changed"] for s in a2_stats]

    structural_proxies = {
        "prompts_without_exact_src_file": n_tasks - prompt_names_src_file,
        "prompts_without_exact_symbol": n_tasks - prompt_names_symbol,
        "prompts_without_explicit_rule": n_tasks - prompt_prescribes_rule,
        "tasks_with_docs_artifacts": baseline_doc_files,
        "reference_patch_multifile_src": ref_multifile_src,
        "naive_local_fix_traps_defined": naive_traps_defined,
    }

    report = {
        "n_tasks": n_tasks,
        "n_a2_receipts": len(a2_rows),
        "a2_pass_count": sum(1 for r in a2_rows if r["final_hidden_pass"]),
        "prompt_specificity": {
            "names_exact_src_file": prompt_names_src_file,
            "names_exact_symbol": prompt_names_symbol,
            "prescribes_explicit_rule": prompt_prescribes_rule,
        },
        "baseline_footprint": {
            "mean_src_lines_per_task": round(mean(baseline_src_lines), 2),
            "median_src_lines_per_task": round(median(baseline_src_lines), 2),
            "tasks_with_docs_artifacts": baseline_doc_files,
            "reference_patch_multifile_src_count": ref_multifile_src,
            "reference_patch_touches_tests_count": ref_touches_tests,
        },
        "a2_diff_footprint": {
            "one_src_file_edits": one_src_edits,
            "multi_src_file_edits": multi_src_edits,
            "mean_src_changed_lines": round(mean(src_lines), 2) if src_lines else 0.0,
            "mean_test_changed_lines": round(mean(test_lines), 2) if test_lines else 0.0,
            "mean_changed_lines": round(mean(tot_lines), 2) if tot_lines else 0.0,
            "median_changed_lines": round(median(tot_lines), 2) if tot_lines else 0.0,
            "max_changed_lines": max(tot_lines) if tot_lines else 0,
        },
        "visible_frozen_overlap_tasks": vis_overlaps_frozen_target_or_exc,
        "structural_difficulty_proxies_v1": structural_proxies,
    }

    md_lines = [
        "# OCMA-3 Q24 v1 Saturation Audit (2026-12-04)",
        "",
        f"- **Observed `A2` pass rate:** `{report['a2_pass_count']}/{report['n_a2_receipts']}` (`1.0000`) across `{n_tasks}` `Q24 v1` tasks.",
        "",
        "## 1. Why `A2` Solved Every `Q24 v1` Task",
        "",
        "| Metric | Observed Value | Interpretation |",
        "|---|---:|---|",
        f"| Prompts naming exact `src/*.py` file | `{prompt_names_src_file}/{n_tasks}` | Eliminates fault localization search |",
        f"| Prompts naming exact target symbol | `{prompt_names_symbol}/{n_tasks}` | Eliminates causal diagnosis across call sites |",
        f"| Prompts prescribing explicit rule/condition | `{prompt_prescribes_rule}/{n_tasks}` | Converts specification reasoning into transcription |",
        f"| Tasks with `docs/` spec/contract artifacts | `{baseline_doc_files}/{n_tasks}` | Only `1/24` task (`Q21`) includes a `docs/` artifact |",
        f"| Mean baseline `src/*.py` lines/task | `{report['baseline_footprint']['mean_src_lines_per_task']}` | Tiny local context fits in one skim |",
        f"| `reference_patch` editing `>= 2` `src/` modules | `{ref_multifile_src}/{n_tasks}` | `18/24` edit `>= 2` `src/` modules (`{ref_touches_tests}/{n_tasks}` touch `tests/`) |",
        f"| `A2` editing `<= 1` `src/` file vs `>= 2` `src/` files | `{one_src_edits}/{len(a2_rows)}` vs `{multi_src_edits}/{len(a2_rows)}` | `A2` edits `>= 2` `src/` files in `{multi_src_edits}/{len(a2_rows)}` trials without difficulty |",
        f"| `A2` mean `src/` vs `tests/` changed lines | `{report['a2_diff_footprint']['mean_src_changed_lines']}` vs `{report['a2_diff_footprint']['mean_test_changed_lines']}` | Total mean/median/max `{report['a2_diff_footprint']['mean_changed_lines']}`/`{report['a2_diff_footprint']['median_changed_lines']}`/`{report['a2_diff_footprint']['max_changed_lines']}` |",
        f"| Visible checks sharing symbol/exception with frozen | `{vis_overlaps_frozen_target_or_exc}/{n_tasks}` | Contract boundary is locally obvious |",
        "",
        "## 2. Structural Difficulty Proxies in `Q24 v1`",
        "",
        "| Structural Proxy | Q24 v1 Tasks |",
        "|---|---:|",
    ]
    for ax, cnt in structural_proxies.items():
        md_lines.append(f"| `{ax}` | {cnt}/{n_tasks} |")

    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Q24 v1 A2 saturation.")
    ap.add_argument("--receipts", type=Path, default=DEFAULT_RECEIPTS)
    ap.add_argument("--json-out", type=Path, default=DEFAULT_JSON_OUT)
    ap.add_argument("--md-out", type=Path, default=DEFAULT_MD_OUT)
    args = ap.parse_args()
    rep = run_saturation_audit(args.receipts, args.json_out, args.md_out)
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
