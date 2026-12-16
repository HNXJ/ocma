"""Block B2: Leak-free prospective complexity features computed strictly pre-execution."""
from __future__ import annotations

import ast
import re
import tempfile
from pathlib import Path

from cases.ocma2_routing.sentinels_b1 import HELDOUT_CALIBRATION_TASKS, materialize_task_repo

FILE_PATH_RE = re.compile(r"\b(?:src|tests|docs)/[A-Za-z0-9_./-]+\.(?:py|md|json|toml|txt)|README\.md\b")
DOC_SYNC_RE = re.compile(r"\b(?:readme|docs?/|changelog|schema|sync|synchronize|cli|status_codes|exit code|manual)\b", re.I)
INVARIANT_RE = re.compile(
    r"\b(?:invariant|stabil|overflow|underflow|welford|cancellation|bootstrap|cluster|holm|cumsum|cummax|"
    r"tolerance|ulp|symmetr|seed|rng|canonical|nan|inf|half-open|non-increasing|strictly increasing)\b",
    re.I,
)
CLAUSE_SPLIT_RE = re.compile(r"(?:,|;|\band\b|\bthen\b)", re.I)

PROSPECTIVE_INPUT_ALLOWLIST = ("task_prompt", "repo_dir")


def _module_to_relpath(mod: str, py_files: set[str]) -> str | None:
    cand = mod.replace(".", "/") + ".py"
    if cand in py_files:
        return cand
    pkg_cand = mod.replace(".", "/") + "/__init__.py"
    return pkg_cand if pkg_cand in py_files else None


def extract_prospective_features(task_prompt: str, repo_dir: Path) -> dict:
    """Extract strictly pre-execution features from task_prompt and baseline repo_dir only."""
    repo_root = Path(repo_dir).resolve()
    py_rels: list[str] = []
    doc_rels: list[str] = []
    test_rels: list[str] = []
    loc_total = 0

    for fp in sorted(repo_root.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(repo_root).as_posix()
        if rel.startswith(".git/") or "__pycache__/" in rel:
            continue
        if rel.endswith(".py"):
            if rel.startswith("tests/") or Path(rel).name.startswith("test_"):
                test_rels.append(rel)
            else:
                py_rels.append(rel)
                loc_total += len(fp.read_text(encoding="utf-8", errors="replace").splitlines())
        elif rel.endswith((".md", ".json", ".toml", ".yaml", ".yml")):
            doc_rels.append(rel)

    py_set = set(py_rels)
    adj: dict[str, set[str]] = {r: set() for r in py_set}
    edge_count = 0
    cross_refs = 0

    for rel in py_rels:
        src = (repo_root / rel).read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                tgt = _module_to_relpath(node.module, py_set)
                if tgt and tgt != rel:
                    if tgt not in adj[rel]:
                        edge_count += 1
                    adj[rel].add(tgt)
                    adj[tgt].add(rel)
                    cross_refs += len(node.names)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    tgt = _module_to_relpath(alias.name, py_set)
                    if tgt and tgt != rel:
                        if tgt not in adj[rel]:
                            edge_count += 1
                        adj[rel].add(tgt)
                        adj[tgt].add(rel)
                        cross_refs += 1

    mentioned = sorted(set(FILE_PATH_RE.findall(task_prompt)))
    mentioned_src = [m for m in mentioned if m in py_set]
    mentioned_docs = [m for m in mentioned if m in set(doc_rels)]

    seed_scope = set(mentioned_src) if mentioned_src else {r for r in py_rels if not r.endswith("__init__.py")}
    predicted_scope = set(seed_scope)
    for m in list(seed_scope):
        predicted_scope |= adj.get(m, set())
    predicted_scope |= set(mentioned_docs)

    inv_hits = sorted(set(m.lower() for m in INVARIANT_RE.findall(task_prompt)))
    doc_hits = sorted(set(m.lower() for m in DOC_SYNC_RE.findall(task_prompt)))
    clauses = [c.strip() for c in CLAUSE_SPLIT_RE.split(task_prompt) if len(c.strip()) >= 8]

    return {
        "repo_py_files": len([r for r in py_rels if not r.endswith("__init__.py")]),
        "repo_doc_config_files": len(doc_rels),
        "baseline_test_files": len(test_rels),
        "baseline_src_loc": loc_total,
        "import_edges": edge_count,
        "cross_module_symbol_refs": cross_refs,
        "prompt_mentioned_files": mentioned,
        "predicted_scope_files": sorted(predicted_scope),
        "predicted_scope_count": len(predicted_scope),
        "spec_requirement_clauses": len(clauses),
        "has_doc_or_schema_sync": bool(doc_hits) or bool(mentioned_docs),
        "has_numeric_or_stat_invariant": bool(inv_hits),
        "invariant_keywords": inv_hits,
    }


def classify_prospective_regime(features: dict) -> dict:
    """Deterministic frozen routing classifier over prospective pre-execution features only."""
    n_pred = int(features["predicted_scope_count"])
    n_edges = int(features["import_edges"])
    n_py = int(features["repo_py_files"])
    has_sync = bool(features["has_doc_or_schema_sync"])
    has_inv = bool(features["has_numeric_or_stat_invariant"])
    n_clauses = int(features["spec_requirement_clauses"])
    loc = int(features["baseline_src_loc"])

    rules: list[str] = []
    score = 0
    if n_edges >= 1:
        score += 3
        rules.append("static_import_coupling>=1")
    if n_py >= 2:
        score += 2
        rules.append("multi_src_module>=2")
    if n_pred >= 3:
        score += 2
        rules.append("multi_file_predicted_scope>=3")
    if has_inv and (n_edges >= 1 or n_py >= 2 or n_clauses >= 6):
        score += 2
        rules.append("non_trivial_numeric_or_stat_invariant")
    if has_sync and (n_py >= 2 or n_clauses >= 5):
        score += 1
        rules.append("multi_target_doc_or_schema_sync")
    if n_clauses >= 6 or loc >= 25:
        score += 2
        rules.append("high_clause_or_loc_density")

    if score >= 7:
        regime = "deep"
    elif score >= 3:
        regime = "coupled"
    else:
        regime = "simple"

    return {
        "predicted_regime": regime,
        "complexity_score": score,
        "triggered_rules": rules,
    }


def classify_ast_edge_regime(features: dict) -> dict:
    """Frozen AST-edge heuristic routing policy over strictly pre-execution import_edges."""
    n_edges = int(features["import_edges"])
    if n_edges == 0:
        regime = "simple"
        rules = ["import_edges==0"]
    elif n_edges == 1:
        regime = "coupled"
        rules = ["import_edges==1"]
    else:
        regime = "deep"
        rules = ["import_edges>=2"]
    return {
        "predicted_regime": regime,
        "complexity_score": n_edges,
        "triggered_rules": rules,
        "policy": "heuristic_ast_edges",
    }


def audit_prospective_alignment(tasks: list[dict] | None = None) -> dict:
    """Compute baseline-only prospective predictions against labeled task regimes without fitting on outcomes."""
    target_tasks = tasks if tasks is not None else HELDOUT_CALIBRATION_TASKS
    rows = []
    exact = 0
    with tempfile.TemporaryDirectory(prefix="ocma2_b2_audit_") as tmp:
        root = Path(tmp)
        for t in target_tasks:
            rdir = root / t["task_id"]
            materialize_task_repo(t, rdir)
            feats = extract_prospective_features(t["prompt"], rdir)
            cls = classify_prospective_regime(feats)
            matched = cls["predicted_regime"] == t.get("regime")
            if matched:
                exact += 1
            rows.append(
                {
                    "task_id": t["task_id"],
                    "labeled_regime": t.get("regime"),
                    "predicted_regime": cls["predicted_regime"],
                    "complexity_score": cls["complexity_score"],
                    "predicted_scope_count": feats["predicted_scope_count"],
                    "exact_match": matched,
                }
            )
    return {
        "n_tasks": len(rows),
        "exact_match_count": exact,
        "exact_match_rate": round(exact / len(rows), 4) if rows else 0.0,
        "rows": rows,
    }


def main(argv=None) -> int:
    import argparse, json
    from cases.ocma2_routing.sentinels_b1 import OCMA1_CONFIRMATORY_PATH

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "evidence" / "ocma2_routing" / "b2_prospective_audit.json"))
    args = ap.parse_args(argv)
    ocma1_tasks = json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]
    res = {
        "heldout_b1": audit_prospective_alignment(HELDOUT_CALIBRATION_TASKS),
        "ocma1_baseline_only": audit_prospective_alignment(ocma1_tasks),
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
