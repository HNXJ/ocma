"""Executable validator and status-propagation engine for OCMA ontology graphs.

Usage: python tools/ontology_graph.py <graph.json> [--repo-root DIR]
Prints a JSON report. Exit codes: 0 the graph is structurally valid and declares nothing it does not show, 1 it is not
(one line on stderr), 2 unreadable or usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import posixpath
import re
import sys
from collections import defaultdict
from functools import cache
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any, Callable, Iterable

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
        lines = raw.count(b"\n") + (raw != b"" and not raw.endswith(b"\n"))
        facts = self[path] = (lines, hashlib.sha256(raw).hexdigest())
        return facts


def _resolve_repo_locator(locator: str, repo_root: Path, files: _FileFacts) -> None:
    if not isinstance(locator, str) or not locator.startswith("repo:") or "\0" in locator:
        raise OntologyGraphError(f"Locator must use 'repo:<relpath>[:<line>]' form, got {locator!r}")
    body = locator[len("repo:") :]
    if ":" in body:
        rel_path, line_str = body.rsplit(":", 1)
        if not re.fullmatch(r"(?=0*[1-9])[0-9]{1,18}", line_str):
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
        if not 0.0 <= bound < math.inf:
            raise OntologyGraphError(f"{context}[{metric!r}] must be finite >= 0.0, got {bound!r}")


def _validate_str_list(val: Any, context: str) -> None:
    if not isinstance(val, list) or any(not isinstance(item, str) or not item for item in val):
        raise OntologyGraphError(f"{context} must be a list of non-empty strings")


def _validate_paths(val: Any, context: str, refuse: str = "\\") -> None:
    """Paths are relative to the repository root; one in any other form, or with a character in `refuse`, may never match."""
    _validate_str_list(val, context)
    for path in val:
        outside = path.startswith(("/", "repo:")) or posixpath.normpath(path).split("/")[0] == ".."
        if not path.strip() or outside or any(c in path for c in refuse):
            raise OntologyGraphError(f"{context}: {path!r} is not a literal path inside the repository")


_NO_GLOB = "\\*?"  # a watched path is compared literally, while a changed file may well have such a name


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


def _dependency_order(prop_ids: Iterable[str], relations: list[dict[str, Any]]) -> list[str]:
    """Return the proposition ids, upstreams first; raise on a DependsOn cycle."""
    adj: dict[str, list[str]] = {pid: [] for pid in prop_ids}
    for rel in relations:
        if rel["type"] == "DependsOn":
            src, dst = rel["source"], rel["target"]
            if src == dst:
                raise OntologyGraphError(f"Circular DependsOn self-loop detected: {src!r} -> {dst!r}")
            adj[src].append(dst)

    try:
        return list(TopologicalSorter(adj).static_order())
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
        _validate_paths(entry.get("changed_paths"), f"version_changes[{ver!r}].changed_paths")

    ends: set[str] = set()  # versions whose chain is known to end
    for curr in version_changes:
        chain: set[str] = set()
        while curr in version_changes and curr not in ends:
            if curr in chain:
                raise OntologyGraphError(f"Circular version_changes base_version chain at {curr!r}")
            chain.add(curr)
            curr = version_changes[curr]["base_version"]
        ends |= chain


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
        if not isinstance(rel_path, str) or not rel_path or "\0" in rel_path:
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
            _validate_paths(dep["watched_paths"], f"{context}[{idx}].watched_paths", _NO_GLOB)


def validate_graph(graph: dict[str, Any], repo_root: Path, files: _FileFacts | None = None) -> None:
    """Validate entities, typed relations, required attributes, acyclicity, and repo locators."""
    files = _FileFacts() if files is None else files
    if not isinstance(graph, dict):
        raise OntologyGraphError(f"a graph must be an object, got {type(graph).__name__}")
    for key in ("propositions", "evidence", "artifacts", "relations"):
        if key not in graph:
            raise OntologyGraphError(f"Missing top-level key: {key!r}")
        if not isinstance(graph[key], list) or not all(isinstance(x, dict) for x in graph[key]):
            raise OntologyGraphError(f"{key} must be a list of objects")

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
            _validate_paths(prop["watched_paths"], f"proposition {prop['id']!r}.watched_paths", _NO_GLOB)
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
        for k in ("type", "source", "target", "version", "outcome", "expected_status"):
            if k in rel and not isinstance(rel[k], str):
                raise OntologyGraphError(f"relations[{idx}] {k} must be a string, got {rel[k]!r}")
        if not isinstance(rel.get("stage", 1), int):
            raise OntologyGraphError(f"relations[{idx}] stage must be an integer, got {rel['stage']!r}")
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

    _dependency_order(prop_ids, graph["relations"])
    if "version_changes" in graph:
        _validate_version_changes(graph["version_changes"])
    if "current_versions" in graph:
        _validate_unit_map(graph["current_versions"], "current_versions")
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


def _with_parents(path: str) -> list[str]:
    """The path and every folder that holds it, the repository root ('.') first."""
    parts = [p for p in posixpath.normpath(path).split("/") if p != "."]
    return [".", *("/".join(parts[:i]) for i in range(1, len(parts) + 1))]


class _Line:
    """The versions behind one version, read once and indexed by path, since many propositions ask the same line.

    Each distinct current version costs its own line in time and memory.
    """

    def __init__(self, version: str, changes: dict[str, dict[str, Any]]) -> None:
        self.steps = {version: 0}  # version -> number of changes since it
        self._changed: dict[str, int] = {}  # path -> steps back to the nearest change of that very path
        self._inside: dict[str, int] = {}  # path -> the same for a change of it or of anything inside it
        while version in changes:
            entry = changes[version]
            version = entry["base_version"]
            if version in self.steps:
                break
            step = self.steps[version] = len(self.steps)
            for path in entry["changed_paths"]:
                *_, own = holders = _with_parents(path)
                self._changed.setdefault(own, step)
                for holder in holders:
                    self._inside.setdefault(holder, step)

    def nearest_change(self, watched: list[str] | None) -> float:
        """Steps back to the nearest change that touches a watched path; with none watched, every change does."""
        if not watched:
            return 1
        nearest = math.inf
        for path in watched:
            *_, own = holders = _with_parents(path)
            nearest = min(nearest, self._inside.get(own, math.inf), *(self._changed.get(h, math.inf) for h in holders))
        return nearest

    def same_code(self, version: str, watched: list[str] | None) -> bool:
        return self.steps.get(version, math.inf) < self.nearest_change(watched)


def _evidence_by_target(relations: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Group the evidence edges by the proposition they bear on, so that a status reads only its own."""
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rel in relations:
        if rel["type"] != "DependsOn":
            grouped[rel["target"]].append(rel)
    return grouped


def _evidence_in_force(
    prop: dict[str, Any], version: str, edges: list[dict[str, Any]], line: Callable[[str], _Line]
) -> tuple[str, list[dict[str, Any]]]:
    """Return the nearest version with evidence, and all evidence on the same watched code as `version`.

    A change that touches no watched path leaves the code the evidence is about, so support and contradiction carry over
    it alike, however many such changes lie between.
    """
    if all(r["version"] == version for r in edges):
        return version, edges
    steps, limit = line(version).steps, line(version).nearest_change(prop.get("watched_paths"))
    in_force = [r for r in edges if steps.get(r["version"], math.inf) < limit]
    return min((r["version"] for r in in_force), key=steps.__getitem__, default=version), in_force


def _base_status(
    prop: dict[str, Any],
    in_force: list[dict[str, Any]],
    has_older: bool,
    external: Callable[[str], _Line],
) -> str:
    """Status from the evidence in force alone; `has_older` says that there is evidence on other code."""
    qualifies_edges = [r for r in in_force if r["type"] == "Qualifies"]
    if any(r["type"] == "Contradicts" for r in in_force) or any(q.get("outcome") == "FAIL" for q in qualifies_edges):
        return "INVALIDATED_BY_CONTRADICTION"
    if qualifies_edges and any(r["type"] == "Supports" for r in in_force):
        req_domain = set(prop.get("required_domain") or [])
        req_tol = prop.get("required_tolerance") or {}
        req_units = prop.get("required_units") or {}
        any_satisfies = False
        any_breaks = False
        for q in qualifies_edges:
            measured = q.get("measured_tolerance") or {}
            units = q.get("measured_units") or {}
            tags = set(q.get("domain_tags") or [])
            any_satisfies |= (
                req_domain <= tags
                and all(k in measured and measured[k] <= bound for k, bound in req_tol.items())
                and all(units.get(k) == u for k, u in req_units.items())
            )
            # Excess counts unless the measurement says it is of something else: another unit, or a domain wholly
            # outside the required one. A unit or domain left unstated does not excuse it.
            outside = bool(tags and req_domain) and req_domain.isdisjoint(tags)
            any_breaks |= not outside and any(
                k in measured and measured[k] > bound and units.get(k, req_units.get(k)) == req_units.get(k, units.get(k))
                for k, bound in req_tol.items()
            )

        if any_satisfies and any_breaks:
            return "INVALIDATED_BY_CONTRADICTION"
        if any_satisfies:
            pins = prop.get("indirect_dependencies") or []
            if not all(external(pin["repo"]).same_code(pin["version"], pin.get("watched_paths")) for pin in pins):
                return "STALE_DEPENDENCY"
            return "VERIFIED"
        return "SCOPE_MISMATCH"

    return "STALE_VERSION" if has_older else "UNQUALIFIED"


def _evaluate_own_evidence(
    graph: dict[str, Any],
    current_versions: dict[str, str],
    version_changes: dict[str, dict[str, Any]],
) -> dict[str, tuple[str, str]]:
    """Map each proposition to (effective version, status from its own evidence); refuse one with no version to judge."""
    ext_cur = graph.get("current_external_versions", {})
    ext_vc = graph.get("external_version_changes", {})
    line = cache(lambda version: _Line(version, version_changes))
    external = cache(lambda repo: _Line(ext_cur[repo], ext_vc.get(repo) or {}))
    by_target = _evidence_by_target(graph["relations"])
    own: dict[str, tuple[str, str]] = {}
    for prop in graph["propositions"]:
        pid = prop["id"]
        if not isinstance(current_versions.get(pid), str):
            raise OntologyGraphError(f"no current version for {pid!r}")
        for dep in prop.get("indirect_dependencies") or []:
            if dep["repo"] not in ext_cur:
                raise OntologyGraphError(f"no current version for external repo {dep['repo']!r}, which {pid!r} depends on")
        effective, in_force = _evidence_in_force(prop, current_versions[pid], by_target[pid], line)
        has_older = len(in_force) < len(by_target[pid])
        own[pid] = (effective, _base_status(prop, in_force, has_older, external))
    return own


def _propagate(graph: dict[str, Any], own: dict[str, tuple[str, str]]) -> dict[str, str]:
    """Degrade each verified proposition that has an upstream whose status is not the one its edge expects."""
    statuses = {pid: status for pid, (_, status) in own.items()}
    deps: dict[str, list[tuple[str, str]]] = {pid: [] for pid in statuses}
    for r in graph["relations"]:
        if r["type"] == "DependsOn":
            deps[r["source"]].append((r["target"], r.get("expected_status", "VERIFIED")))
    # Upstreams first: a status is final once theirs are, whatever each edge expects and however the lists are ordered.
    for pid in _dependency_order(statuses, graph["relations"]):
        if statuses[pid] == "VERIFIED" and any(statuses[up] != expected for up, expected in deps[pid]):
            statuses[pid] = "STALE_DEPENDENCY"
    return statuses


def evaluate_statuses(
    graph: dict[str, Any],
    current_versions: dict[str, str],
    version_changes: dict[str, dict[str, Any]] | None = None,
) -> dict[str, str]:
    """Compute epistemic status for every proposition, propagating DependsOn staleness."""
    vc = version_changes if version_changes is not None else graph.get("version_changes", {})
    return _propagate(graph, _evaluate_own_evidence(graph, current_versions, vc))


def _false_verified(graph: dict[str, Any], evaluated: dict[str, str]) -> list[str]:
    return [
        f"Proposition {p['id']!r} declares VERIFIED but evaluates to {evaluated[p['id']]!r}"
        for p in graph["propositions"]
        if p.get("declared_status") == "VERIFIED" and evaluated[p["id"]] != "VERIFIED"
    ]


def _reject_false_verified(graph: dict[str, Any], evaluated: dict[str, str]) -> None:
    if found := _false_verified(graph, evaluated):
        raise OntologyGraphError("; ".join(found))


def _negatives(graph: dict[str, Any], kind: str) -> set[tuple[str, str, str]]:
    return {
        (r["source"], r["target"], r["version"])
        for r in graph["relations"]
        if r["type"] == kind and (kind == "Contradicts" or r.get("outcome") == "FAIL")
    }


def validate_transition(
    prev_graph: dict[str, Any],
    next_graph: dict[str, Any],
    current_versions: dict[str, str],
) -> dict[str, str]:
    """Verify negative-baseline preservation and reject false VERIFIED declarations."""
    for kind, name in (("Contradicts", "Contradicts"), ("Qualifies", "failed Qualifies")):
        missing = _negatives(prev_graph, kind) - _negatives(next_graph, kind)
        if missing:
            raise OntologyGraphError(f"Transition deleted recorded {name} edge(s): {sorted(missing)}")

    evaluated = evaluate_statuses(next_graph, current_versions)
    _reject_false_verified(next_graph, evaluated)
    return evaluated


def replay_trajectory(graph: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:
    """Replay historical trajectory stages and verify monotonic Contradicts preservation."""
    trajectory = graph.get("trajectory")
    if not isinstance(trajectory, list) or not trajectory:
        raise OntologyGraphError("Graph does not define a non-empty 'trajectory' list")

    results: list[dict[str, Any]] = []
    prev_graph: dict[str, Any] | None = None
    files = _FileFacts()
    ids = {p["id"] for p in graph["propositions"]}
    for idx, stage in enumerate(trajectory):
        if not isinstance(stage, dict) or not {"stage", "max_relation_stage", "versions", "expected_statuses"} <= stage.keys():
            raise OntologyGraphError(f"trajectory[{idx}] needs stage, max_relation_stage, versions and expected_statuses")
        max_stage, versions, expected = stage["max_relation_stage"], stage["versions"], stage["expected_statuses"]
        if not isinstance(max_stage, int) or not isinstance(versions, dict):
            raise OntologyGraphError(f"trajectory[{idx}] max_relation_stage must be an integer and versions an object")
        if not isinstance(expected, dict) or expected.keys() != ids:
            raise OntologyGraphError(f"trajectory[{idx}].expected_statuses must name every proposition once")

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
            _reject_false_verified(stage_graph, evaluated)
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
    """Validate graph and return structured status report distinguishing structure from truth.

    `ok` is false when a proposition declares VERIFIED and is not; `false_verified` lists each one.
    """
    validate_graph(graph, repo_root)
    versions = (
        current_versions
        if current_versions is not None
        else graph.get("current_versions", {p["id"]: p.get("version") for p in graph["propositions"]})
    )
    own = _evaluate_own_evidence(graph, versions, graph.get("version_changes", {}))
    statuses = _propagate(graph, own)
    false_verified = _false_verified(graph, statuses)
    diagnostics = {
        pid: {"requested_version": versions[pid], "effective_version": eff_v, "base_status": base, "status": statuses[pid]}
        for pid, (eff_v, base) in own.items()
    }
    report: dict[str, Any] = {
        "ok": not false_verified,
        "structural_valid": True,
        "semantic_truth_certified": False,
        "epistemic_scope_note": EPISTEMIC_SCOPE_NOTE,
        "statuses": statuses,
        "diagnostics": diagnostics,
    }
    if false_verified:
        report["false_verified"] = false_verified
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
    try:
        data = json.loads(args.graph.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: unreadable {args.graph}: {exc}", file=sys.stderr)
        sys.exit(2)
    try:
        report = evaluate_report(data, args.repo_root)
    except OntologyGraphError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
    print(json.dumps(report, indent=2))
    if not report["ok"]:
        print(f"ERROR: {'; '.join(report['false_verified'])}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
