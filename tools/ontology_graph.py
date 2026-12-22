"""Executable validator and status-propagation engine for OCMA ontology graphs."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import posixpath
import re
import sys
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

VALID_RELATIONS = {"Supports", "Contradicts", "DependsOn", "Qualifies"}
VALID_STATUSES = {
    "VERIFIED",
    "INVALIDATED_BY_CONTRADICTION",
    "SCOPE_MISMATCH",
    "STALE_VERSION",
    "STALE_DEPENDENCY",
    "UNQUALIFIED",
}
EPISTEMIC_SCOPE_NOTE = (
    "Structural claim-graph validity, locator resolution, version/scope propagation only; "
    "does not establish scientific or empirical truth."
)


class OntologyGraphError(ValueError):
    """Raised when an ontology graph or transition violates schema or epistemic constraints."""


class _FileFacts(dict):
    """path -> (line count, sha256); each file is read once, however many locators and hashes name it."""

    def __missing__(self, path: Path) -> tuple[int, str]:
        raw = path.read_bytes()
        facts = self[path] = (len(raw.decode("utf-8", "replace").splitlines()), hashlib.sha256(raw).hexdigest())
        return facts


def _resolve_repo_locator(locator: str, repo_root: Path, files: _FileFacts) -> None:
    if not isinstance(locator, str) or not locator.startswith("repo:"):
        raise OntologyGraphError(f"Locator must use 'repo:<relpath>[:<line>]' form, got {locator!r}")
    body = locator[len("repo:") :]
    if ":" in body:
        rel_path, line_str = body.rsplit(":", 1)
        if not line_str.isdigit() or int(line_str) < 1:
            raise OntologyGraphError(f"Invalid line number in locator {locator!r}")
        line_no = int(line_str)
    else:
        rel_path = body
        line_no = None
    target = (repo_root / rel_path).resolve()
    root_resolved = repo_root.resolve()
    if root_resolved not in target.parents and target != root_resolved:
        raise OntologyGraphError(f"Locator escapes repository root: {locator!r}")
    if not target.is_file():
        raise OntologyGraphError(f"Locator target file missing: {locator!r}")
    if line_no is not None:
        line_count = files[target][0]
        if line_no > line_count:
            raise OntologyGraphError(
                f"Locator line {line_no} exceeds file length {line_count}: {locator!r}"
            )


def _validate_tolerance_map(tol: Any, context: str) -> None:
    if not isinstance(tol, dict):
        raise OntologyGraphError(f"{context} must be a dict, got {type(tol).__name__}")
    for metric, bound in tol.items():
        if not isinstance(metric, str) or not metric:
            raise OntologyGraphError(f"{context} has invalid metric key {metric!r}")
        if isinstance(bound, bool) or not isinstance(bound, (int, float)):
            raise OntologyGraphError(f"{context}[{metric!r}] must be numeric, got {bound!r}")
        if not math.isfinite(bound) or bound < 0.0:
            raise OntologyGraphError(f"{context}[{metric!r}] must be finite >= 0.0, got {bound!r}")


def _validate_str_list(val: Any, context: str) -> None:
    if not isinstance(val, list) or any(not isinstance(item, str) or not item for item in val):
        raise OntologyGraphError(f"{context} must be a list of non-empty strings")


def _collect_unique_ids(items: list[dict[str, Any]], kind: str) -> set[str]:
    seen: set[str] = set()
    for idx, item in enumerate(items):
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id:
            raise OntologyGraphError(f"{kind}[{idx}] missing valid 'id'")
        if item_id in seen:
            raise OntologyGraphError(f"Duplicate {kind} id: {item_id!r}")
        seen.add(item_id)
    return seen


def _check_depends_on_acyclic(prop_ids: set[str], relations: list[dict[str, Any]]) -> None:
    adj: dict[str, list[str]] = {pid: [] for pid in prop_ids}
    for rel in relations:
        if rel["type"] == "DependsOn":
            src, dst = rel["source"], rel["target"]
            if src == dst:
                raise OntologyGraphError(f"Circular DependsOn self-loop detected: {src!r} -> {dst!r}")
            adj[src].append(dst)

    try:
        TopologicalSorter(adj).prepare()
    except CycleError as exc:  # its cycle lists each node before the one that depends on it
        raise OntologyGraphError(f"Circular DependsOn cycle detected: {' -> '.join(reversed(exc.args[1]))}") from None


def _validate_version_changes(version_changes: Any) -> None:
    if not isinstance(version_changes, dict):
        raise OntologyGraphError("version_changes must be a dict")
    for ver, entry in version_changes.items():
        if not isinstance(ver, str) or not ver or not isinstance(entry, dict):
            raise OntologyGraphError(f"version_changes[{ver!r}] must be a dict")
        base_ver = entry.get("base_version")
        if not isinstance(base_ver, str) or not base_ver:
            raise OntologyGraphError(f"version_changes[{ver!r}] missing 'base_version'")
        _validate_str_list(entry.get("changed_paths"), f"version_changes[{ver!r}].changed_paths")

    for start in version_changes:
        seen: set[str] = set()
        curr: str | None = start
        while curr in version_changes:
            if curr in seen:
                raise OntologyGraphError(f"Circular version_changes base_version chain at {curr!r}")
            seen.add(curr)
            curr = version_changes[curr]["base_version"]


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _validate_unit_map(val: Any, context: str) -> None:
    if not isinstance(val, dict) or not all(
        isinstance(k, str) and k and isinstance(v, str) and v for k, v in val.items()
    ):
        raise OntologyGraphError(f"{context} must be a dict[non-empty str, non-empty str]")


def _validate_sha256_map(val: Any, repo_root: Path, context: str, files: _FileFacts) -> None:
    if not isinstance(val, dict) or not val:
        raise OntologyGraphError(f"{context} must be a non-empty dict[str, 64-hex sha256]")
    root_resolved = repo_root.resolve()
    for rel_path, expected in val.items():
        if not isinstance(rel_path, str) or not rel_path:
            raise OntologyGraphError(f"{context} key must be a non-empty relative path")
        if not isinstance(expected, str) or not _SHA256_RE.match(expected):
            raise OntologyGraphError(f"{context}[{rel_path!r}] must be lowercase 64-hex sha256")
        target = (repo_root / rel_path).resolve()
        if root_resolved not in target.parents and target != root_resolved:
            raise OntologyGraphError(f"{context}[{rel_path!r}] escapes repository root")
        if not target.is_file():
            raise OntologyGraphError(f"{context} missing file: {rel_path}")
        actual = files[target][1]
        if actual != expected:
            raise OntologyGraphError(f"{context}[{rel_path!r}] sha256 mismatch: {actual} != {expected}")


def _validate_indirect_dependencies(val: Any, context: str) -> None:
    if not isinstance(val, list):
        raise OntologyGraphError(f"{context} must be a list")
    for idx, dep in enumerate(val):
        if not isinstance(dep, dict) or not isinstance(dep.get("repo"), str) or not dep["repo"]:
            raise OntologyGraphError(f"{context}[{idx}] missing non-empty 'repo'")
        if not isinstance(dep.get("version"), str) or not dep["version"]:
            raise OntologyGraphError(f"{context}[{idx}] missing non-empty 'version'")
        if "watched_paths" in dep:
            _validate_str_list(dep["watched_paths"], f"{context}[{idx}].watched_paths")


def _indirect_dependency_is_stale(
    dep: dict[str, Any],
    current_external_versions: dict[str, str],
    external_version_changes: dict[str, dict[str, Any]],
) -> bool:
    repo = dep["repo"]
    pinned = dep["version"]
    curr = current_external_versions.get(repo)
    if not curr or curr == pinned:
        return False
    watched = dep.get("watched_paths") or []
    if not watched:
        return True
    changes = external_version_changes.get(repo) or {}
    seen: set[str] = set()
    while curr in changes and curr not in seen:
        seen.add(curr)
        entry = changes[curr]
        if any(_paths_overlap(ch, wp) for ch in entry["changed_paths"] for wp in watched):
            return True
        curr = entry["base_version"]
        if curr == pinned:
            return False
    return curr != pinned


def validate_graph(graph: dict[str, Any], repo_root: Path, files: _FileFacts | None = None) -> None:
    """Validate entities, typed relations, required attributes, acyclicity, and repo locators."""
    files = _FileFacts() if files is None else files
    for key in ("propositions", "evidence", "artifacts", "relations"):
        if key not in graph:
            raise OntologyGraphError(f"Missing top-level key: {key!r}")

    prop_ids = _collect_unique_ids(graph["propositions"], "propositions")
    ev_ids = _collect_unique_ids(graph["evidence"], "evidence")
    art_ids = _collect_unique_ids(graph["artifacts"], "artifacts")

    for prop in graph["propositions"]:
        if "required_domain" in prop:
            _validate_str_list(prop["required_domain"], f"proposition {prop['id']!r}.required_domain")
        if "required_tolerance" in prop:
            _validate_tolerance_map(
                prop["required_tolerance"], f"proposition {prop['id']!r}.required_tolerance"
            )
        if "watched_paths" in prop:
            _validate_str_list(prop["watched_paths"], f"proposition {prop['id']!r}.watched_paths")
        if "required_units" in prop:
            _validate_unit_map(prop["required_units"], f"proposition {prop['id']!r}.required_units")
        if "indirect_dependencies" in prop:
            _validate_indirect_dependencies(
                prop["indirect_dependencies"], f"proposition {prop['id']!r}.indirect_dependencies"
            )

    for ev in graph["evidence"]:
        locs = ev.get("locators")
        if not isinstance(locs, list) or not locs:
            raise OntologyGraphError(f"Evidence {ev['id']!r} must declare non-empty 'locators'")
        for loc in locs:
            _resolve_repo_locator(loc, repo_root, files)
        if "sha256" in ev:
            _validate_sha256_map(ev["sha256"], repo_root, f"evidence {ev['id']!r}.sha256", files)

    for art in graph["artifacts"]:
        locs = art.get("locators")
        if not isinstance(locs, list) or not locs:
            raise OntologyGraphError(f"Artifact {art['id']!r} must declare non-empty 'locators'")
        for loc in locs:
            _resolve_repo_locator(loc, repo_root, files)
        if "sha256" in art:
            _validate_sha256_map(art["sha256"], repo_root, f"artifact {art['id']!r}.sha256", files)

    for idx, rel in enumerate(graph["relations"]):
        rtype = rel.get("type")
        if rtype not in VALID_RELATIONS:
            raise OntologyGraphError(f"relations[{idx}] invalid type {rtype!r}")
        if rtype in {"Supports", "Contradicts"}:
            for req in ("source", "target", "assumptions", "method", "version"):
                if not rel.get(req):
                    raise OntologyGraphError(f"relations[{idx}] ({rtype}) missing {req!r}")
            if rel["source"] not in ev_ids:
                raise OntologyGraphError(f"relations[{idx}] unknown evidence {rel['source']!r}")
            if rel["target"] not in prop_ids:
                raise OntologyGraphError(f"relations[{idx}] unknown proposition {rel['target']!r}")
        elif rtype == "Qualifies":
            for req in ("source", "target", "domain", "tolerance", "version"):
                if not rel.get(req):
                    raise OntologyGraphError(f"relations[{idx}] (Qualifies) missing {req!r}")
            if rel["source"] not in art_ids:
                raise OntologyGraphError(f"relations[{idx}] unknown artifact {rel['source']!r}")
            if rel["target"] not in prop_ids:
                raise OntologyGraphError(f"relations[{idx}] unknown proposition {rel['target']!r}")
            if "domain_tags" in rel:
                _validate_str_list(rel["domain_tags"], f"relations[{idx}].domain_tags")
            if "measured_tolerance" in rel:
                _validate_tolerance_map(
                    rel["measured_tolerance"], f"relations[{idx}].measured_tolerance"
                )
            if "measured_units" in rel:
                _validate_unit_map(rel["measured_units"], f"relations[{idx}].measured_units")
            if "outcome" in rel and rel["outcome"] not in {"PASS", "FAIL"}:
                raise OntologyGraphError(
                    f"relations[{idx}] outcome must be 'PASS' or 'FAIL', got {rel['outcome']!r}"
                )
        elif rtype == "DependsOn":
            if rel.get("source") not in prop_ids or rel.get("target") not in prop_ids:
                raise OntologyGraphError(f"relations[{idx}] (DependsOn) requires valid proposition IDs")
            if "expected_status" in rel and rel["expected_status"] not in VALID_STATUSES:
                raise OntologyGraphError(
                    f"relations[{idx}] expected_status must be in {sorted(VALID_STATUSES)}, got {rel['expected_status']!r}"
                )

    _check_depends_on_acyclic(prop_ids, graph["relations"])
    if "version_changes" in graph:
        _validate_version_changes(graph["version_changes"])
    if "current_external_versions" in graph:
        _validate_unit_map(graph["current_external_versions"], "current_external_versions")
    if "external_version_changes" in graph:
        ext_vc = graph["external_version_changes"]
        if not isinstance(ext_vc, dict):
            raise OntologyGraphError("external_version_changes must be a dict[repo, version_changes]")
        for repo, vc_map in ext_vc.items():
            if not isinstance(repo, str) or not repo:
                raise OntologyGraphError("external_version_changes keys must be non-empty repo names")
            _validate_version_changes(vc_map)


def _paths_overlap(changed: str, watched: str) -> bool:
    c, w = posixpath.normpath(changed), posixpath.normpath(watched)
    return c == w or c.startswith(w + "/") or w.startswith(c + "/")


def _relations_by_target(relations: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Group relations by the proposition they bear on, so that a status reads only its own."""
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rel in relations:
        grouped[rel["target"]].append(rel)
    return grouped


def _resolve_effective_version(
    prop: dict[str, Any],
    version: str,
    relations: list[dict[str, Any]],
    version_changes: dict[str, dict[str, Any]],
) -> str:
    pid = prop["id"]
    has_direct = any(
        r["type"] in {"Contradicts", "Supports", "Qualifies"}
        and r["target"] == pid
        and r["version"] == version
        for r in relations
    )
    if has_direct:
        return version

    watched = prop.get("watched_paths") or []
    if not watched or version not in version_changes:
        return version

    curr = version
    seen: set[str] = set()
    while curr in version_changes and curr not in seen:
        seen.add(curr)
        entry = version_changes[curr]
        if any(_paths_overlap(ch, wp) for ch in entry["changed_paths"] for wp in watched):
            return version
        curr = entry["base_version"]
        if any(r["type"] == "Contradicts" and r["target"] == pid and r["version"] == curr for r in relations):
            return curr
        if any(
            r["type"] in {"Supports", "Qualifies"} and r["target"] == pid and r["version"] == curr
            for r in relations
        ):
            return curr
    return version


def _base_status(
    prop: dict[str, Any],
    eff_version: str,
    relations: list[dict[str, Any]],
    current_external_versions: dict[str, str] | None = None,
    external_version_changes: dict[str, dict[str, Any]] | None = None,
) -> str:
    pid = prop["id"]
    contradicts_at_v = any(
        r["type"] == "Contradicts" and r["target"] == pid and r["version"] == eff_version
        for r in relations
    )
    if contradicts_at_v:
        return "INVALIDATED_BY_CONTRADICTION"

    supports_at_v = any(
        r["type"] == "Supports" and r["target"] == pid and r["version"] == eff_version
        for r in relations
    )
    qualifies_edges = [
        r for r in relations if r["type"] == "Qualifies" and r["target"] == pid and r["version"] == eff_version
    ]
    if any(q.get("outcome") == "FAIL" for q in qualifies_edges):
        return "INVALIDATED_BY_CONTRADICTION"
    if supports_at_v and qualifies_edges:
        req_domain = set(prop.get("required_domain") or [])
        req_tol = prop.get("required_tolerance") or {}
        req_units = prop.get("required_units") or {}
        any_satisfies = False
        any_explicit_fail = False
        for q in qualifies_edges:
            measured = q.get("measured_tolerance") or {}
            measured_units = q.get("measured_units") or {}
            explicit_fail = q.get("outcome") == "FAIL" or any(
                k in measured and measured[k] > bound for k, bound in req_tol.items()
            )
            satisfies = (
                q.get("outcome", "PASS") != "FAIL"
                and req_domain.issubset(set(q.get("domain_tags") or []))
                and all(k in measured and measured[k] <= bound for k, bound in req_tol.items())
                and all(measured_units.get(k) == u for k, u in req_units.items())
            )
            any_satisfies = any_satisfies or satisfies
            any_explicit_fail = any_explicit_fail or explicit_fail

        if any_satisfies and any_explicit_fail:
            return "INVALIDATED_BY_CONTRADICTION"
        if any_satisfies:
            ext_cur = current_external_versions or {}
            ext_vc = external_version_changes or {}
            if any(
                _indirect_dependency_is_stale(dep, ext_cur, ext_vc)
                for dep in (prop.get("indirect_dependencies") or [])
            ):
                return "STALE_DEPENDENCY"
            return "VERIFIED"
        return "SCOPE_MISMATCH"

    any_other_version = any(
        r["type"] in {"Supports", "Qualifies", "Contradicts"} and r["target"] == pid and r["version"] != eff_version
        for r in relations
    )
    return "STALE_VERSION" if any_other_version else "UNQUALIFIED"


def evaluate_statuses(
    graph: dict[str, Any],
    current_versions: dict[str, str],
    version_changes: dict[str, dict[str, Any]] | None = None,
) -> dict[str, str]:
    """Compute epistemic status for every proposition, propagating DependsOn staleness."""
    relations = graph["relations"]
    vc = version_changes if version_changes is not None else graph.get("version_changes", {})
    ext_cur = graph.get("current_external_versions", {})
    ext_vc = graph.get("external_version_changes", {})
    prop_ids = [p["id"] for p in graph["propositions"]]
    deps: dict[str, list[tuple[str, str]]] = {pid: [] for pid in prop_ids}
    for r in relations:
        if r["type"] == "DependsOn":
            deps[r["source"]].append((r["target"], r.get("expected_status", "VERIFIED")))

    by_target = _relations_by_target(relations)
    statuses: dict[str, str] = {}
    for prop in graph["propositions"]:
        pid = prop["id"]
        eff_v = _resolve_effective_version(prop, current_versions[pid], by_target[pid], vc)
        statuses[pid] = _base_status(prop, eff_v, by_target[pid], ext_cur, ext_vc)

    changed = True
    while changed:
        changed = False
        for pid in prop_ids:
            if statuses[pid] != "VERIFIED":
                continue
            for upstream, expected_status in deps[pid]:
                if statuses[upstream] != expected_status:
                    statuses[pid] = "STALE_DEPENDENCY"
                    changed = True
                    break
    return statuses


def validate_transition(
    prev_graph: dict[str, Any],
    next_graph: dict[str, Any],
    current_versions: dict[str, str],
) -> dict[str, str]:
    """Verify negative-baseline preservation and reject false VERIFIED declarations."""
    prev_contra = {
        (r["source"], r["target"], r["version"])
        for r in prev_graph["relations"]
        if r["type"] == "Contradicts"
    }
    next_contra = {
        (r["source"], r["target"], r["version"])
        for r in next_graph["relations"]
        if r["type"] == "Contradicts"
    }
    missing = prev_contra - next_contra
    if missing:
        raise OntologyGraphError(f"Transition deleted recorded Contradicts edge(s): {sorted(missing)}")

    evaluated = evaluate_statuses(next_graph, current_versions)
    for prop in next_graph["propositions"]:
        declared = prop.get("declared_status")
        if declared == "VERIFIED" and evaluated[prop["id"]] != "VERIFIED":
            raise OntologyGraphError(
                f"Proposition {prop['id']!r} declares VERIFIED but evaluates to {evaluated[prop['id']]!r}"
            )
    return evaluated


def replay_trajectory(graph: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:
    """Replay historical trajectory stages and verify monotonic Contradicts preservation."""
    trajectory = graph.get("trajectory")
    if not isinstance(trajectory, list) or not trajectory:
        raise OntologyGraphError("Graph does not define a non-empty 'trajectory' list")

    results: list[dict[str, Any]] = []
    prev_graph: dict[str, Any] | None = None
    files = _FileFacts()
    for stage in trajectory:
        max_stage = stage["max_relation_stage"]
        versions = stage["versions"]
        expected = stage["expected_statuses"]

        stage_graph = {k: v for k, v in graph.items() if k != "trajectory"}
        stage_graph["relations"] = [
            r for r in graph["relations"] if r.get("stage", 1) <= max_stage
        ]
        stage_graph["propositions"] = [
            {**prop, "declared_status": expected[prop["id"]]} for prop in graph["propositions"]
        ]

        validate_graph(stage_graph, repo_root, files)
        if prev_graph is None:
            evaluated = evaluate_statuses(stage_graph, versions)
            for prop in stage_graph["propositions"]:
                if prop.get("declared_status") == "VERIFIED" and evaluated[prop["id"]] != "VERIFIED":
                    raise OntologyGraphError(
                        f"Stage {stage['stage']!r}: {prop['id']!r} declares VERIFIED but evaluated to {evaluated[prop['id']]!r}"
                    )
        else:
            evaluated = validate_transition(prev_graph, stage_graph, versions)

        if evaluated != expected:
            raise OntologyGraphError(
                f"Stage {stage['stage']!r} expected {expected}, evaluated {evaluated}"
            )
        results.append({"stage": stage["stage"], "versions": versions, "statuses": evaluated})
        prev_graph = stage_graph

    return results


def evaluate_report(
    graph: dict[str, Any],
    repo_root: Path,
    current_versions: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Validate graph and return structured status report distinguishing structure from truth."""
    validate_graph(graph, repo_root)
    versions = (
        current_versions
        if current_versions is not None
        else graph.get("current_versions", {p["id"]: p.get("version", "v1") for p in graph["propositions"]})
    )
    vc = graph.get("version_changes", {})
    ext_cur = graph.get("current_external_versions", {})
    ext_vc = graph.get("external_version_changes", {})
    by_target = _relations_by_target(graph["relations"])
    statuses = evaluate_statuses(graph, versions, vc)
    diagnostics = {}
    for prop in graph["propositions"]:
        pid = prop["id"]
        eff_v = _resolve_effective_version(prop, versions[pid], by_target[pid], vc)
        diagnostics[pid] = {
            "requested_version": versions[pid],
            "effective_version": eff_v,
            "base_status": _base_status(prop, eff_v, by_target[pid], ext_cur, ext_vc),
            "status": statuses[pid],
        }
    report: dict[str, Any] = {
        "ok": True,
        "structural_valid": True,
        "semantic_truth_certified": False,
        "epistemic_scope_note": EPISTEMIC_SCOPE_NOTE,
        "statuses": statuses,
        "diagnostics": diagnostics,
    }
    if "trajectory" in graph:
        report["trajectory"] = replay_trajectory(graph, repo_root)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path, help="Path to ontology graph JSON")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root for resolving repo: locators",
    )
    args = parser.parse_args()
    data = json.loads(args.graph.read_text(encoding="utf-8"))
    try:
        report = evaluate_report(data, args.repo_root)
    except OntologyGraphError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
