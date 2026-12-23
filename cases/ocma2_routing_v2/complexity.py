"""Prospective complexity features, v2: relative imports count as import edges.

``extract_prospective_features`` is the sealed function with its import scan replaced; the classifiers are sealed.
"""
from __future__ import annotations

import ast
from pathlib import Path

from cases.ocma2_routing.complexity import (
    CLAUSE_SPLIT_RE,
    DOC_SYNC_RE,
    FILE_PATH_RE,
    INVARIANT_RE,
    _module_to_relpath,
    classify_ast_edge_regime,
    classify_prospective_regime,
)

__all__ = ["classify_ast_edge_regime", "classify_prospective_regime", "extract_prospective_features"]


def _imports(node: ast.AST, rel: str, py_files: set[str]):
    """Yield (target file or None, symbol references) for each import made by ``node`` in file ``rel``."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield _module_to_relpath(alias.name, py_files), 1
    elif isinstance(node, ast.ImportFrom) and not node.level:
        if node.module:
            yield _module_to_relpath(node.module, py_files), len(node.names)
    elif isinstance(node, ast.ImportFrom):
        package = list(Path(rel).parts[:-1])
        if node.level - 1 > len(package):
            return
        base = package[: len(package) - (node.level - 1)] + (node.module.split(".") if node.module else [])
        for alias in node.names:
            # "from . import a" names the module a.py; otherwise the name lives in the base module.
            target = _module_to_relpath(".".join([*base, alias.name]), py_files)
            if target is None and base:
                target = _module_to_relpath(".".join(base), py_files)
            elif target is None and "__init__.py" in py_files:
                target = "__init__.py"
            yield target, 1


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
            for tgt, refs in _imports(node, rel, py_set):
                if tgt and tgt != rel:
                    if tgt not in adj[rel]:
                        edge_count += 1
                    adj[rel].add(tgt)
                    adj[tgt].add(rel)
                    cross_refs += refs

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
