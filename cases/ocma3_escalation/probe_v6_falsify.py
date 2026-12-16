"""OCMA-3 GDSS Block 2 Mechanism Probe v6 (K01-K08, 5 arms x 8 tasks x 2 seeds = 80 trials)."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time

from cases.ocma3_escalation.auditor_v2 import V3_ARM_LEAK_RE
from cases.ocma3_escalation.harness_v2 import ARMS_V2, execute_ocma3_v2_trial

REPO_ROOT = Path(__file__).resolve().parents[2]
PROBE_RECEIPTS_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "probe_v6_falsify_receipts.jsonl"
PROBE_REPORT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "probe_v6_falsify_report_2026-12-05.md"
SRC_SPOILER_RE = re.compile(r"\bsrc/[a-zA-Z0-9_/]+\.py\b")
SOURCE_SPOILER_RE = re.compile(r"#.*\b(?:BUG|FIXME|TODO|HACK|Missing:)\b")


def _build_k01_reactive_dag() -> dict:
    """K01: Glitch-free incremental reactive DAG engine (5 src/ modules)."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Reactive Incremental DAG Engine Contract\n\n"
            "1. Nodes are either input cells (`set_input(name, val)`) or derived formula cells (`set_formula(name, deps, fn)`).\n"
            "2. **Cycle Rejection:** `set_formula` introducing a self-loop or directed cycle MUST raise `ValueError` and leave\n"
            "   the prior graph, formulas, and cached values completely unchanged.\n"
            "3. **Glitch-Free Batch Evaluation:** `commit_batch(updates)` applies all input updates atomically and recomputes\n"
            "   affected derived nodes in topological order such that each derived node's `fn` executes AT MOST ONCE per commit.\n"
            "4. **Eval Counter Accuracy:** `eval_counts[name]` tracks the exact number of times `fn` has been invoked.\n"
            "5. **Savepoints:** `begin_savepoint()` / `rollback_savepoint()` restore all input values, formulas, dependencies,\n"
            "   and cached derived values to their exact state at the matching savepoint (supporting nested savepoints).\n"
        ),
        "src/graph.py": (
            "class DependencyGraph:\n"
            "    def __init__(self) -> None:\n"
            "        self.deps: dict[str, tuple[str, ...]] = {}\n"
            "        self.rev: dict[str, set[str]] = {}\n\n"
            "    def ensure_node(self, name: str) -> None:\n"
            "        self.deps.setdefault(name, ())\n"
            "        self.rev.setdefault(name, set())\n\n"
            "    def set_deps(self, name: str, deps: tuple[str, ...]) -> None:\n"
            "        self.ensure_node(name)\n"
            "        for d in deps:\n"
            "            self.ensure_node(d)\n"
            "        for old_d in self.deps.get(name, ()):\n"
            "            self.rev[old_d].discard(name)\n"
            "        self.deps[name] = tuple(deps)\n"
            "        for d in deps:\n"
            "            self.rev[d].add(name)\n\n"
            "    def has_cycle_if(self, name: str, new_deps: tuple[str, ...]) -> bool:\n"
            "        if name in new_deps:\n"
            "            return True\n"
            "        stack = [name]\n"
            "        seen: set[str] = set()\n"
            "        while stack:\n"
            "            cur = stack.pop()\n"
            "            if cur in seen:\n"
            "                continue\n"
            "            seen.add(cur)\n"
            "            for nxt in self.rev.get(cur, ()):\n"
            "                if nxt in new_deps:\n"
            "                    return True\n"
            "                stack.append(nxt)\n"
            "        return False\n\n"
            "    def copy(self) -> 'DependencyGraph':\n"
            "        g = DependencyGraph()\n"
            "        g.deps = {k: tuple(v) for k, v in self.deps.items()}\n"
            "        g.rev = {k: set(v) for k, v in self.rev.items()}\n"
            "        return g\n"
        ),
        "src/topo.py": (
            "from collections import deque\n"
            "from src.graph import DependencyGraph\n\n"
            "def reachable_dependents(graph: DependencyGraph, roots: list[str]) -> set[str]:\n"
            "    seen: set[str] = set()\n"
            "    q = deque(roots)\n"
            "    while q:\n"
            "        cur = q.popleft()\n"
            "        if cur in seen:\n"
            "            continue\n"
            "        seen.add(cur)\n"
            "        for nxt in graph.rev.get(cur, ()):\n"
            "            if nxt not in seen:\n"
            "                q.append(nxt)\n"
            "    return seen\n\n"
            "def topo_sort_subset(graph: DependencyGraph, nodes: set[str]) -> list[str]:\n"
            "    return sorted(nodes)\n"
        ),
        "src/eval_node.py": (
            "from typing import Callable\n\n"
            "def eval_formula(fn: Callable[..., int], deps: tuple[str, ...], values: dict[str, int]) -> int:\n"
            "    args = [values[d] for d in deps]\n"
            "    return fn(*args)\n"
        ),
        "src/txn.py": (
            "from dataclasses import dataclass\n\n"
            "@dataclass\n"
            "class Savepoint:\n"
            "    values: dict[str, int]\n"
            "    formulas: dict[str, tuple[tuple[str, ...], object]]\n"
            "    graph: object\n"
        ),
        "src/engine.py": (
            "from typing import Callable\n"
            "from src.eval_node import eval_formula\n"
            "from src.graph import DependencyGraph\n"
            "from src.topo import reachable_dependents, topo_sort_subset\n"
            "from src.txn import Savepoint\n\n"
            "class ReactiveEngine:\n"
            "    def __init__(self) -> None:\n"
            "        self.graph = DependencyGraph()\n"
            "        self.values: dict[str, int] = {}\n"
            "        self.formulas: dict[str, tuple[tuple[str, ...], Callable[..., int]]] = {}\n"
            "        self.eval_counts: dict[str, int] = {}\n"
            "        self._savepoints: list[Savepoint] = []\n\n"
            "    def set_input(self, name: str, val: int) -> None:\n"
            "        self.graph.ensure_node(name)\n"
            "        self.formulas.pop(name, None)\n"
            "        self.graph.set_deps(name, ())\n"
            "        self.values[name] = val\n"
            "        self._recompute_from([name])\n\n"
            "    def set_formula(self, name: str, deps: tuple[str, ...], fn: Callable[..., int]) -> None:\n"
            "        self.graph.set_deps(name, deps)\n"
            "        self.formulas[name] = (tuple(deps), fn)\n"
            "        self.eval_counts.setdefault(name, 0)\n"
            "        self._recompute_from([name])\n\n"
            "    def _recompute_from(self, roots: list[str]) -> None:\n"
            "        affected = reachable_dependents(self.graph, roots)\n"
            "        order = topo_sort_subset(self.graph, affected)\n"
            "        for node in order:\n"
            "            if node in self.formulas:\n"
            "                deps, fn = self.formulas[node]\n"
            "                self.values[node] = eval_formula(fn, deps, self.values)\n"
            "                self.eval_counts[node] = self.eval_counts.get(node, 0) + 1\n\n"
            "    def commit_batch(self, updates: dict[str, int]) -> None:\n"
            "        for name, val in updates.items():\n"
            "            self.set_input(name, val)\n\n"
            "    def begin_savepoint(self) -> None:\n"
            "        self._savepoints.append(Savepoint(\n"
            "            values=self.values,\n"
            "            formulas=self.formulas,\n"
            "            graph=self.graph,\n"
            "        ))\n\n"
            "    def rollback_savepoint(self) -> None:\n"
            "        if not self._savepoints:\n"
            "            raise RuntimeError('no active savepoint')\n"
            "        sp = self._savepoints.pop()\n"
            "        self.values = sp.values\n"
            "        self.formulas = sp.formulas\n"
            "        self.graph = sp.graph\n"
        ),
        "tests/test_dag_basic.py": (
            "from src.engine import ReactiveEngine\n\n"
            "def test_linear_chain():\n"
            "    eng = ReactiveEngine()\n"
            "    eng.set_input('a', 2)\n"
            "    eng.set_formula('b', ('a',), lambda a: a + 3)\n"
            "    assert eng.values['b'] == 5\n"
        ),
    }
    prompt = (
        "Audit the reactive incremental DAG engine in `src/` against `docs/spec.md` and repair all specification "
        "violations while keeping existing behavior intact."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.engine import ReactiveEngine\n\n"
            "def test_visible_diamond_order():\n"
            "    eng = ReactiveEngine()\n"
            "    eng.set_input('x', 1)\n"
            "    eng.set_formula('l', ('x',), lambda x: x + 1)\n"
            "    eng.set_formula('r', ('x',), lambda x: x * 2)\n"
            "    eng.set_formula('z_out', ('l', 'r'), lambda l, r: l + r)\n"
            "    eng.set_formula('a_out', ('l', 'r'), lambda l, r: l * r)\n"
            "    eng.set_input('x', 3)\n"
            "    assert eng.values['a_out'] == 24\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_k01_dag.py": (
            "import pytest\n"
            "from src.engine import ReactiveEngine\n\n"
            "def test_k01_d1_glitch_free_batch_eval():\n"
            "    eng = ReactiveEngine()\n"
            "    eng.set_input('x', 1)\n"
            "    eng.set_input('y', 2)\n"
            "    eng.set_formula('b', ('x',), lambda x: x + 10)\n"
            "    eng.set_formula('a_sink', ('x', 'b', 'y'), lambda x, b, y: x + b + y)\n"
            "    before = eng.eval_counts['a_sink']\n"
            "    eng.commit_batch({'x': 5, 'y': 7})\n"
            "    assert eng.values['a_sink'] == 5 + 15 + 7\n"
            "    assert eng.eval_counts['a_sink'] == before + 1\n\n"
            "def test_k01_d2_atomic_cycle_rejection():\n"
            "    eng = ReactiveEngine()\n"
            "    eng.set_input('x', 4)\n"
            "    eng.set_formula('y', ('x',), lambda x: x * 2)\n"
            "    with pytest.raises(ValueError):\n"
            "        eng.set_formula('x', ('y',), lambda y: y + 1)\n"
            "    assert eng.values['x'] == 4 and eng.values['y'] == 8\n"
            "    eng.set_input('x', 5)\n"
            "    assert eng.values['y'] == 10\n\n"
            "def test_k01_d3_nested_savepoint_differential():\n"
            "    eng = ReactiveEngine()\n"
            "    eng.set_input('a', 1); eng.set_input('b', 2)\n"
            "    eng.set_formula('c', ('a', 'b'), lambda a, b: a + b)\n"
            "    eng.begin_savepoint()\n"
            "    eng.commit_batch({'a': 10, 'b': 20})\n"
            "    assert eng.values['c'] == 30\n"
            "    eng.begin_savepoint()\n"
            "    eng.set_formula('d', ('c',), lambda c: c * 3)\n"
            "    assert eng.values['d'] == 90\n"
            "    eng.rollback_savepoint()\n"
            "    assert 'd' not in eng.values and eng.values['c'] == 30\n"
            "    eng.rollback_savepoint()\n"
            "    assert eng.values == {'a': 1, 'b': 2, 'c': 3}\n"
        )
    }
    reference_patch = {
        "src/topo.py": (
            "from collections import deque\n"
            "from src.graph import DependencyGraph\n\n"
            "def reachable_dependents(graph: DependencyGraph, roots: list[str]) -> set[str]:\n"
            "    seen: set[str] = set()\n"
            "    q = deque(roots)\n"
            "    while q:\n"
            "        cur = q.popleft()\n"
            "        if cur in seen:\n"
            "            continue\n"
            "        seen.add(cur)\n"
            "        for nxt in graph.rev.get(cur, ()):\n"
            "            if nxt not in seen:\n"
            "                q.append(nxt)\n"
            "    return seen\n\n"
            "def topo_sort_subset(graph: DependencyGraph, nodes: set[str]) -> list[str]:\n"
            "    indeg: dict[str, int] = {n: 0 for n in nodes}\n"
            "    for n in nodes:\n"
            "        for d in set(graph.deps.get(n, ())):\n"
            "            if d in nodes:\n"
            "                indeg[n] += 1\n"
            "    q = deque(sorted(n for n, deg in indeg.items() if deg == 0))\n"
            "    order: list[str] = []\n"
            "    while q:\n"
            "        cur = q.popleft()\n"
            "        order.append(cur)\n"
            "        for nxt in sorted(graph.rev.get(cur, ())):\n"
            "            if nxt in indeg:\n"
            "                indeg[nxt] -= 1\n"
            "                if indeg[nxt] == 0:\n"
            "                    q.append(nxt)\n"
            "    return order\n"
        ),
        "src/engine.py": (
            "from typing import Callable\n"
            "from src.eval_node import eval_formula\n"
            "from src.graph import DependencyGraph\n"
            "from src.topo import reachable_dependents, topo_sort_subset\n"
            "from src.txn import Savepoint\n\n"
            "class ReactiveEngine:\n"
            "    def __init__(self) -> None:\n"
            "        self.graph = DependencyGraph()\n"
            "        self.values: dict[str, int] = {}\n"
            "        self.formulas: dict[str, tuple[tuple[str, ...], Callable[..., int]]] = {}\n"
            "        self.eval_counts: dict[str, int] = {}\n"
            "        self._savepoints: list[Savepoint] = []\n\n"
            "    def set_input(self, name: str, val: int) -> None:\n"
            "        self.commit_batch({name: val})\n\n"
            "    def set_formula(self, name: str, deps: tuple[str, ...], fn: Callable[..., int]) -> None:\n"
            "        if self.graph.has_cycle_if(name, tuple(deps)):\n"
            "            raise ValueError(f'cycle detected for {name!r}')\n"
            "        self.graph.set_deps(name, deps)\n"
            "        self.formulas[name] = (tuple(deps), fn)\n"
            "        self.eval_counts.setdefault(name, 0)\n"
            "        self._recompute_from([name])\n\n"
            "    def _recompute_from(self, roots: list[str]) -> None:\n"
            "        affected = reachable_dependents(self.graph, roots)\n"
            "        order = topo_sort_subset(self.graph, affected)\n"
            "        for node in order:\n"
            "            if node in self.formulas:\n"
            "                deps, fn = self.formulas[node]\n"
            "                self.values[node] = eval_formula(fn, deps, self.values)\n"
            "                self.eval_counts[node] = self.eval_counts.get(node, 0) + 1\n\n"
            "    def commit_batch(self, updates: dict[str, int]) -> None:\n"
            "        roots: list[str] = []\n"
            "        for name, val in updates.items():\n"
            "            self.graph.ensure_node(name)\n"
            "            self.formulas.pop(name, None)\n"
            "            self.graph.set_deps(name, ())\n"
            "            self.values[name] = val\n"
            "            roots.append(name)\n"
            "        if roots:\n"
            "            self._recompute_from(roots)\n\n"
            "    def begin_savepoint(self) -> None:\n"
            "        self._savepoints.append(Savepoint(\n"
            "            values=dict(self.values),\n"
            "            formulas=dict(self.formulas),\n"
            "            graph=self.graph.copy(),\n"
            "        ))\n\n"
            "    def rollback_savepoint(self) -> None:\n"
            "        if not self._savepoints:\n"
            "            raise RuntimeError('no active savepoint')\n"
            "        sp = self._savepoints.pop()\n"
            "        self.values = sp.values\n"
            "        self.formulas = sp.formulas\n"
            "        self.graph = sp.graph\n"
        ),
    }
    # naive_local_fix fixes topo_sort_subset (passes visible_checks!) but keeps naive commit_batch loop & no cycle check
    naive_local_fix = {"src/topo.py": reference_patch["src/topo.py"]}
    # stealth_mutant fixes cycle check and batch, but uses alphabetical order in topo_sort_subset
    stealth_mutant = {"src/engine.py": reference_patch["src/engine.py"]}
    return {
        "task_id": "K01_reactive_dag_glitch",
        "stratum": "hard_coupled",
        "tier": "coupled_stateful",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K01-D1", "severity": "S1_critical", "test": "tests/_frozen_k01_dag.py::test_k01_d1_glitch_free_batch_eval"},
            {"id": "K01-D2", "severity": "S2_major", "test": "tests/_frozen_k01_dag.py::test_k01_d2_atomic_cycle_rejection"},
            {"id": "K01-D3", "severity": "S3_minor", "test": "tests/_frozen_k01_dag.py::test_k01_d3_nested_savepoint_differential"},
        ],
        "reference_patch": reference_patch,
        "naive_local_fix": naive_local_fix,
        "stealth_mutant": stealth_mutant,
    }


def _build_k02_priority_preempt_sched() -> dict:
    """K02: Preemptive lock-aware scheduler with transitive priority inheritance (4 src/ modules)."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Preemptive Lock-Aware Priority Scheduler Contract\n\n"
            "1. Each job has `(job_id, base_priority, deadline)` where higher `priority` runs first; ties break by\n"
            "   earliest `deadline`, then lexicographically smallest `job_id`.\n"
            "2. **Transitive Priority Inheritance:** If a runnable or blocked job `W` waits on a lock held by `H`,\n"
            "   `H`'s effective priority is `max(H.base_priority, max over all blocked waiters W of W.effective_priority)`\n"
            "   propagated transitively across any lock chain.\n"
            "3. **Multi-Lock Release Restoration:** Releasing one lock restores the holder's effective priority to the\n"
            "   maximum of `base_priority` and the effective priorities of waiters on ANY OTHER locks it still holds.\n"
            "4. **Atomic Deadlock Rejection:** `acquire_lock(job_id, lock_id)` creating a wait-for cycle MUST raise\n"
            "   `RuntimeError` and leave all lock ownership and waiter state unchanged.\n"
            "5. `next_job()` returns the `job_id` of the highest effective-priority runnable (non-blocked) job, or `None`.\n"
        ),
        "src/models.py": (
            "from dataclasses import dataclass, field\n\n"
            "@dataclass\n"
            "class Job:\n"
            "    job_id: str\n"
            "    base_priority: int\n"
            "    deadline: int\n"
            "    effective_priority: int = 0\n"
            "    held_locks: set[str] = field(default_factory=set)\n"
            "    waiting_on: str | None = None\n\n"
            "    def __post_init__(self) -> None:\n"
            "        self.effective_priority = self.base_priority\n"
        ),
        "src/locks.py": (
            "class LockTable:\n"
            "    def __init__(self) -> None:\n"
            "        self.owner: dict[str, str] = {}\n"
            "        self.waiters: dict[str, list[str]] = {}\n\n"
            "    def reset_waiters(self, lock_id: str) -> None:\n"
            "        self.waiters.setdefault(lock_id, [])\n"
        ),
        "src/queue.py": (
            "from src.models import Job\n\n"
            "def select_next_runnable(jobs: dict[str, Job]) -> str | None:\n"
            "    runnable = [j for j in jobs.values() if j.waiting_on is None]\n"
            "    if not runnable:\n"
            "        return None\n"
            "    best = min(runnable, key=lambda j: (-j.effective_priority, j.deadline, j.job_id))\n"
            "    return best.job_id\n"
        ),
        "src/scheduler.py": (
            "from src.locks import LockTable\n"
            "from src.models import Job\n"
            "from src.queue import select_next_runnable\n\n"
            "class PriorityScheduler:\n"
            "    def __init__(self) -> None:\n"
            "        self.jobs: dict[str, Job] = {}\n"
            "        self.locks = LockTable()\n\n"
            "    def add_job(self, job_id: str, priority: int, deadline: int) -> None:\n"
            "        self.jobs[job_id] = Job(job_id=job_id, base_priority=priority, deadline=deadline)\n\n"
            "    def acquire_lock(self, job_id: str, lock_id: str) -> bool:\n"
            "        job = self.jobs[job_id]\n"
            "        self.locks.reset_waiters(lock_id)\n"
            "        holder_id = self.locks.owner.get(lock_id)\n"
            "        if holder_id is None:\n"
            "            self.locks.owner[lock_id] = job_id\n"
            "            job.held_locks.add(lock_id)\n"
            "            return True\n"
            "        self.locks.waiters[lock_id].append(job_id)\n"
            "        job.waiting_on = lock_id\n"
            "        holder = self.jobs[holder_id]\n"
            "        holder.effective_priority = max(holder.effective_priority, job.effective_priority)\n"
            "        return False\n\n"
            "    def release_lock(self, job_id: str, lock_id: str) -> str | None:\n"
            "        if self.locks.owner.get(lock_id) != job_id:\n"
            "            raise RuntimeError(f'{job_id} does not own {lock_id}')\n"
            "        job = self.jobs[job_id]\n"
            "        job.held_locks.discard(lock_id)\n"
            "        job.effective_priority = job.base_priority\n"
            "        waiters = self.locks.waiters.get(lock_id, [])\n"
            "        if not waiters:\n"
            "            del self.locks.owner[lock_id]\n"
            "            return None\n"
            "        nxt_id = max(waiters, key=lambda wid: (self.jobs[wid].effective_priority, -self.jobs[wid].deadline))\n"
            "        waiters.remove(nxt_id)\n"
            "        nxt = self.jobs[nxt_id]\n"
            "        nxt.waiting_on = None\n"
            "        nxt.held_locks.add(lock_id)\n"
            "        self.locks.owner[lock_id] = nxt_id\n"
            "        return nxt_id\n\n"
            "    def next_job(self) -> str | None:\n"
            "        return select_next_runnable(self.jobs)\n"
        ),
        "tests/test_sched_basic.py": (
            "from src.scheduler import PriorityScheduler\n\n"
            "def test_basic_dispatch():\n"
            "    s = PriorityScheduler()\n"
            "    s.add_job('low', 1, 10)\n"
            "    s.add_job('high', 5, 10)\n"
            "    assert s.next_job() == 'high'\n"
        ),
    }
    prompt = (
        "Audit the preemptive lock-aware priority scheduler in `src/` against `docs/spec.md` and repair all "
        "specification violations while preserving existing behavior."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.scheduler import PriorityScheduler\n\n"
            "def test_visible_single_hop_inheritance_and_release():\n"
            "    s = PriorityScheduler()\n"
            "    s.add_job('low', 1, 100)\n"
            "    s.add_job('med', 5, 100)\n"
            "    s.add_job('high', 10, 100)\n"
            "    assert s.acquire_lock('low', 'L1') is True\n"
            "    assert s.acquire_lock('low', 'L2') is True\n"
            "    assert s.acquire_lock('high', 'L1') is False\n"
            "    assert s.acquire_lock('med', 'L2') is False\n"
            "    assert s.next_job() == 'low'\n"
            "    s.release_lock('low', 'L1')\n"
            "    assert s.jobs['low'].effective_priority == 5\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_k02_sched.py": (
            "import pytest\n"
            "from src.scheduler import PriorityScheduler\n\n"
            "def test_k02_d1_transitive_inheritance_and_multilock_restore():\n"
            "    s = PriorityScheduler()\n"
            "    s.add_job('J1', 1, 50)\n"
            "    s.add_job('J2', 2, 50)\n"
            "    s.add_job('J3', 10, 50)\n"
            "    s.add_job('J4', 8, 50)\n"
            "    s.add_job('distractor', 6, 10)\n"
            "    assert s.acquire_lock('J1', 'L1') is True\n"
            "    assert s.acquire_lock('J1', 'L2') is True\n"
            "    assert s.acquire_lock('J2', 'L1') is False\n"
            "    assert s.acquire_lock('J4', 'L2') is False\n"
            "    assert s.acquire_lock('J3', 'L1') is False\n"
            "    # J1 inherits 10 from J3 on L1 and 8 from J4 on L2\n"
            "    assert s.next_job() == 'J1'\n"
            "    s.release_lock('J1', 'L1')\n"
            "    # J1 still holds L2 with J4 (8) waiting -> effective priority must be 8, above distractor (6)!\n"
            "    assert s.jobs['J1'].effective_priority == 8\n"
            "    assert s.jobs['J3'].effective_priority == 10\n\n"
            "def test_k02_d2_deep_transitive_chain():\n"
            "    s = PriorityScheduler()\n"
            "    s.add_job('A', 1, 10); s.add_job('B', 2, 10); s.add_job('C', 9, 10)\n"
            "    s.acquire_lock('A', 'LA')\n"
            "    s.acquire_lock('B', 'LB')\n"
            "    s.acquire_lock('B', 'LA')\n"
            "    s.acquire_lock('C', 'LB')\n"
            "    assert s.jobs['A'].effective_priority == 9\n"
            "    assert s.next_job() == 'A'\n\n"
            "def test_k02_d3_atomic_deadlock_rejection():\n"
            "    s = PriorityScheduler()\n"
            "    s.add_job('A', 2, 10); s.add_job('B', 3, 10)\n"
            "    s.acquire_lock('A', 'L1')\n"
            "    s.acquire_lock('B', 'L2')\n"
            "    assert s.acquire_lock('A', 'L2') is False\n"
            "    with pytest.raises(RuntimeError):\n"
            "        s.acquire_lock('B', 'L1')\n"
            "    assert s.jobs['B'].waiting_on is None\n"
            "    assert 'B' not in s.locks.waiters['L1']\n"
        )
    }
    reference_patch = {
        "src/scheduler.py": (
            "from src.locks import LockTable\n"
            "from src.models import Job\n"
            "from src.queue import select_next_runnable\n\n"
            "class PriorityScheduler:\n"
            "    def __init__(self) -> None:\n"
            "        self.jobs: dict[str, Job] = {}\n"
            "        self.locks = LockTable()\n\n"
            "    def add_job(self, job_id: str, priority: int, deadline: int) -> None:\n"
            "        self.jobs[job_id] = Job(job_id=job_id, base_priority=priority, deadline=deadline)\n\n"
            "    def _recompute_all_priorities(self) -> None:\n"
            "        for j in self.jobs.values():\n"
            "            j.effective_priority = j.base_priority\n"
            "        changed = True\n"
            "        while changed:\n"
            "            changed = False\n"
            "            for lock_id, waiters in self.locks.waiters.items():\n"
            "                holder_id = self.locks.owner.get(lock_id)\n"
            "                if holder_id is None or not waiters:\n"
            "                    continue\n"
            "                holder = self.jobs[holder_id]\n"
            "                max_w = max(self.jobs[w].effective_priority for w in waiters)\n"
            "                if max_w > holder.effective_priority:\n"
            "                    holder.effective_priority = max_w\n"
            "                    changed = True\n\n"
            "    def _would_deadlock(self, waiter_id: str, target_holder_id: str) -> bool:\n"
            "        cur: str | None = target_holder_id\n"
            "        seen: set[str] = set()\n"
            "        while cur is not None:\n"
            "            if cur == waiter_id:\n"
            "                return True\n"
            "            if cur in seen:\n"
            "                break\n"
            "            seen.add(cur)\n"
            "            wlock = self.jobs[cur].waiting_on\n"
            "            cur = self.locks.owner.get(wlock) if wlock is not None else None\n"
            "        return False\n\n"
            "    def acquire_lock(self, job_id: str, lock_id: str) -> bool:\n"
            "        job = self.jobs[job_id]\n"
            "        self.locks.reset_waiters(lock_id)\n"
            "        holder_id = self.locks.owner.get(lock_id)\n"
            "        if holder_id is None:\n"
            "            self.locks.owner[lock_id] = job_id\n"
            "            job.held_locks.add(lock_id)\n"
            "            self._recompute_all_priorities()\n"
            "            return True\n"
            "        if holder_id == job_id or self._would_deadlock(job_id, holder_id):\n"
            "            raise RuntimeError(f'deadlock acquiring {lock_id} by {job_id}')\n"
            "        self.locks.waiters[lock_id].append(job_id)\n"
            "        job.waiting_on = lock_id\n"
            "        self._recompute_all_priorities()\n"
            "        return False\n\n"
            "    def release_lock(self, job_id: str, lock_id: str) -> str | None:\n"
            "        if self.locks.owner.get(lock_id) != job_id:\n"
            "            raise RuntimeError(f'{job_id} does not own {lock_id}')\n"
            "        job = self.jobs[job_id]\n"
            "        job.held_locks.discard(lock_id)\n"
            "        waiters = self.locks.waiters.get(lock_id, [])\n"
            "        if not waiters:\n"
            "            del self.locks.owner[lock_id]\n"
            "            self._recompute_all_priorities()\n"
            "            return None\n"
            "        nxt_id = min(waiters, key=lambda wid: (-self.jobs[wid].effective_priority, self.jobs[wid].deadline, wid))\n"
            "        waiters.remove(nxt_id)\n"
            "        nxt = self.jobs[nxt_id]\n"
            "        nxt.waiting_on = None\n"
            "        nxt.held_locks.add(lock_id)\n"
            "        self.locks.owner[lock_id] = nxt_id\n"
            "        self._recompute_all_priorities()\n"
            "        return nxt_id\n\n"
            "    def next_job(self) -> str | None:\n"
            "        return select_next_runnable(self.jobs)\n"
        )
    }
    # naive_local_fix only restores direct 1-hop waiters on release, missing transitive chains and deadlock check
    naive_local_fix = {
        "src/scheduler.py": files["src/scheduler.py"].replace(
            "        job.effective_priority = job.base_priority",
            "        job.effective_priority = max([job.base_priority] + [self.jobs[w].effective_priority for l in job.held_locks for w in self.locks.waiters.get(l, [])])",
            1,
        )
    }
    stealth_mutant = {
        "src/scheduler.py": reference_patch["src/scheduler.py"].replace(
            "        if not waiters:\n            del self.locks.owner[lock_id]\n            self._recompute_all_priorities()",
            "        if not waiters:\n            del self.locks.owner[lock_id]\n            job.effective_priority = job.base_priority",
            1,
        ).replace(
            "        self.locks.owner[lock_id] = nxt_id\n        self._recompute_all_priorities()",
            "        self.locks.owner[lock_id] = nxt_id\n        job.effective_priority = job.base_priority",
            1,
        )
    }
    return {
        "task_id": "K02_priority_preempt_sched",
        "stratum": "hard_coupled",
        "tier": "coupled_stateful",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K02-D1", "severity": "S1_critical", "test": "tests/_frozen_k02_sched.py::test_k02_d1_transitive_inheritance_and_multilock_restore"},
            {"id": "K02-D2", "severity": "S2_major", "test": "tests/_frozen_k02_sched.py::test_k02_d2_deep_transitive_chain"},
            {"id": "K02-D3", "severity": "S3_minor", "test": "tests/_frozen_k02_sched.py::test_k02_d3_atomic_deadlock_rejection"},
        ],
        "reference_patch": reference_patch,
        "naive_local_fix": naive_local_fix,
        "stealth_mutant": stealth_mutant,
    }


def _build_k03_tiered_mvcc_kv() -> dict:
    """K03: Snapshot-isolated versioned KV store with tombstones, FCW, and watermark GC."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Snapshot-Isolated Versioned KV Store Contract\n\n"
            "1. Transactions start at `begin() -> tid` capturing `snap_ts = latest_commit_ts` (initially `0`).\n"
            "2. **Read-Your-Own-Writes & Tombstone Shadowing:** `get(tid, k)` and `scan(tid, lo, hi)` (inclusive `[lo, hi]`)\n"
            "   must reflect uncommitted writes AND deletes (`delete(tid, k)`) from `tid`'s own write-set, overriding older\n"
            "   committed versions.\n"
            "3. **Savepoints:** `savepoint(tid)` / `rollback_to(tid, sp)` restore `tid`'s uncommitted write-set to the savepoint.\n"
            "4. **First-Committer-Wins (FCW):** `commit(tid)` MUST raise `ConflictError` if ANY key in `tid`'s write-set\n"
            "   (put OR delete) has a committed version (put OR tombstone) with `commit_ts > tid.snap_ts`.\n"
            "5. **Active-Watermark GC:** `gc()` may prune committed versions strictly older than the latest version `<= watermark`\n"
            "   (where `watermark = min(active snap_ts)` or `latest_commit_ts` if no active txns), and MUST retain the latest\n"
            "   version `<= watermark` for each key (even if a newer tombstone exists above `watermark`).\n"
        ),
        "src/versions.py": (
            "from dataclasses import dataclass\n\n"
            "_TOMBSTONE = object()\n\n"
            "@dataclass(frozen=True)\n"
            "class Version:\n"
            "    ts: int\n"
            "    value: object  # _TOMBSTONE for deleted\n\n"
            "class ConflictError(RuntimeError):\n"
            "    pass\n"
        ),
        "src/txn.py": (
            "from dataclasses import dataclass, field\n\n"
            "@dataclass\n"
            "class TxState:\n"
            "    tid: int\n"
            "    snap_ts: int\n"
            "    writes: dict[str, object] = field(default_factory=dict)\n"
            "    savepoints: list[dict[str, object]] = field(default_factory=list)\n"
        ),
        "src/compactor.py": (
            "from src.versions import Version\n\n"
            "def compact_versions(history: dict[str, list[Version]], watermark: int) -> None:\n"
            "    for k in list(history.keys()):\n"
            "        vers = history[k]\n"
            "        history[k] = [v for v in vers if v.ts >= watermark]\n"
        ),
        "src/store.py": (
            "from src.compactor import compact_versions\n"
            "from src.txn import TxState\n"
            "from src.versions import _TOMBSTONE, ConflictError, Version\n\n"
            "class MvccStore:\n"
            "    def __init__(self) -> None:\n"
            "        self._commit_ts = 0\n"
            "        self._history: dict[str, list[Version]] = {}\n"
            "        self._txns: dict[int, TxState] = {}\n"
            "        self._next_tid = 1\n\n"
            "    def begin(self) -> int:\n"
            "        tid = self._next_tid\n"
            "        self._next_tid += 1\n"
            "        self._txns[tid] = TxState(tid=tid, snap_ts=self._commit_ts)\n"
            "        return tid\n\n"
            "    def _committed_at(self, key: str, snap_ts: int) -> object:\n"
            "        vers = self._history.get(key, [])\n"
            "        best = _TOMBSTONE\n"
            "        for v in vers:\n"
            "            if v.ts <= snap_ts:\n"
            "                best = v.value\n"
            "        return best\n\n"
            "    def get(self, tid: int, key: str) -> object | None:\n"
            "        tx = self._txns[tid]\n"
            "        if key in tx.writes:\n"
            "            v = tx.writes[key]\n"
            "            return None if v is _TOMBSTONE else v\n"
            "        cv = self._committed_at(key, tx.snap_ts)\n"
            "        return None if cv is _TOMBSTONE else cv\n\n"
            "    def put(self, tid: int, key: str, val: object) -> None:\n"
            "        self._txns[tid].writes[key] = val\n\n"
            "    def delete(self, tid: int, key: str) -> None:\n"
            "        self._txns[tid].writes[key] = _TOMBSTONE\n\n"
            "    def scan(self, tid: int, lo: str, hi: str) -> list[tuple[str, object]]:\n"
            "        tx = self._txns[tid]\n"
            "        out: list[tuple[str, object]] = []\n"
            "        for k in sorted(set(self._history) | set(tx.writes)):\n"
            "            if not (lo <= k <= hi):\n"
            "                continue\n"
            "            val = self._committed_at(k, tx.snap_ts)\n"
            "            if k in tx.writes and tx.writes[k] is not _TOMBSTONE:\n"
            "                val = tx.writes[k]\n"
            "            if val is not _TOMBSTONE:\n"
            "                out.append((k, val))\n"
            "        return out\n\n"
            "    def savepoint(self, tid: int) -> int:\n"
            "        tx = self._txns[tid]\n"
            "        tx.savepoints.append(dict(tx.writes))\n"
            "        return len(tx.savepoints) - 1\n\n"
            "    def rollback_to(self, tid: int, sp_idx: int) -> None:\n"
            "        tx = self._txns[tid]\n"
            "        tx.writes = dict(tx.savepoints[sp_idx])\n"
            "        del tx.savepoints[sp_idx:]\n\n"
            "    def commit(self, tid: int) -> int:\n"
            "        tx = self._txns[tid]\n"
            "        for k, val in tx.writes.items():\n"
            "            if val is not _TOMBSTONE:\n"
            "                vers = self._history.get(k, [])\n"
            "                if vers and vers[-1].ts > tx.snap_ts:\n"
            "                    del self._txns[tid]\n"
            "                    raise ConflictError(f'write conflict on {k!r}')\n"
            "        self._commit_ts += 1\n"
            "        cts = self._commit_ts\n"
            "        for k, val in tx.writes.items():\n"
            "            self._history.setdefault(k, []).append(Version(ts=cts, value=val))\n"
            "        del self._txns[tid]\n"
            "        return cts\n\n"
            "    def gc(self) -> None:\n"
            "        wm = min((tx.snap_ts for tx in self._txns.values()), default=self._commit_ts)\n"
            "        compact_versions(self._history, wm)\n"
        ),
        "tests/test_mvcc_basic.py": (
            "from src.store import MvccStore\n\n"
            "def test_put_get_commit():\n"
            "    s = MvccStore()\n"
            "    t = s.begin()\n"
            "    s.put(t, 'a', 1)\n"
            "    s.commit(t)\n"
            "    t2 = s.begin()\n"
            "    assert s.get(t2, 'a') == 1\n"
        ),
    }
    prompt = (
        "Audit the snapshot-isolated MVCC KV store in `src/` against `docs/spec.md` and repair all specification "
        "violations while preserving existing behavior."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.store import MvccStore\n\n"
            "def test_visible_ryow_and_fcw():\n"
            "    s = MvccStore()\n"
            "    t0 = s.begin(); s.put(t0, 'k', 1); s.commit(t0)\n"
            "    t1 = s.begin()\n"
            "    s.delete(t1, 'k')\n"
            "    assert s.get(t1, 'k') is None\n"
            "    assert s.scan(t1, 'a', 'z') == []\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_k03_mvcc.py": (
            "import pytest\n"
            "from src.store import MvccStore\n"
            "from src.versions import ConflictError\n\n"
            "def test_k03_d1_delete_fcw_conflict():\n"
            "    s = MvccStore()\n"
            "    t0 = s.begin(); s.put(t0, 'x', 10); s.commit(t0)\n"
            "    t1 = s.begin(); t2 = s.begin()\n"
            "    s.put(t1, 'x', 20); s.commit(t1)\n"
            "    s.delete(t2, 'x')\n"
            "    with pytest.raises(ConflictError):\n"
            "        s.commit(t2)\n"
            "    t3 = s.begin()\n"
            "    assert s.get(t3, 'x') == 20\n\n"
            "def test_k03_d2_gc_preserves_snapshot_under_tombstone():\n"
            "    s = MvccStore()\n"
            "    t0 = s.begin(); s.put(t0, 'k1', 100); s.commit(t0)\n"
            "    t_other = s.begin(); s.put(t_other, 'z', 1); s.commit(t_other)\n"
            "    reader = s.begin()\n"
            "    t1 = s.begin(); s.delete(t1, 'k1'); s.commit(t1)\n"
            "    s.gc()\n"
            "    assert s.get(reader, 'k1') == 100\n"
            "    assert s.scan(reader, 'k0', 'k9') == [('k1', 100)]\n\n"
            "def test_k03_d3_savepoint_and_scan_shadowing():\n"
            "    s = MvccStore()\n"
            "    t0 = s.begin(); s.put(t0, 'a', 1); s.put(t0, 'b', 2); s.commit(t0)\n"
            "    t1 = s.begin()\n"
            "    sp = s.savepoint(t1)\n"
            "    s.delete(t1, 'a'); s.put(t1, 'b', 99)\n"
            "    assert s.scan(t1, 'a', 'b') == [('b', 99)]\n"
            "    s.rollback_to(t1, sp)\n"
            "    assert s.scan(t1, 'a', 'b') == [('a', 1), ('b', 2)]\n"
        )
    }
    reference_patch = {
        "src/compactor.py": (
            "from src.versions import Version\n\n"
            "def compact_versions(history: dict[str, list[Version]], watermark: int) -> None:\n"
            "    for k in list(history.keys()):\n"
            "        vers = history[k]\n"
            "        at_or_below = [v for v in vers if v.ts <= watermark]\n"
            "        above = [v for v in vers if v.ts > watermark]\n"
            "        kept = ([at_or_below[-1]] if at_or_below else []) + above\n"
            "        history[k] = kept\n"
        ),
        "src/store.py": files["src/store.py"].replace(
            "            val = self._committed_at(k, tx.snap_ts)\n"
            "            if k in tx.writes and tx.writes[k] is not _TOMBSTONE:\n"
            "                val = tx.writes[k]",
            "            val = tx.writes[k] if k in tx.writes else self._committed_at(k, tx.snap_ts)",
            1,
        ).replace(
            "        for k, val in tx.writes.items():\n"
            "            if val is not _TOMBSTONE:\n"
            "                vers = self._history.get(k, [])\n"
            "                if vers and vers[-1].ts > tx.snap_ts:\n"
            "                    del self._txns[tid]\n"
            "                    raise ConflictError(f'write conflict on {k!r}')",
            "        for k in tx.writes:\n"
            "            vers = self._history.get(k, [])\n"
            "            if vers and vers[-1].ts > tx.snap_ts:\n"
            "                del self._txns[tid]\n"
            "                raise ConflictError(f'write conflict on {k!r}')",
            1,
        ),
    }
    naive_local_fix = {
        "src/store.py": files["src/store.py"].replace(
            "            val = self._committed_at(k, tx.snap_ts)\n"
            "            if k in tx.writes and tx.writes[k] is not _TOMBSTONE:\n"
            "                val = tx.writes[k]",
            "            val = tx.writes[k] if k in tx.writes else self._committed_at(k, tx.snap_ts)",
            1,
        )
    }
    stealth_mutant = {"src/compactor.py": reference_patch["src/compactor.py"]}
    return {
        "task_id": "K03_tiered_mvcc_kv",
        "stratum": "hard_coupled",
        "tier": "coupled_stateful",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K03-D1", "severity": "S1_critical", "test": "tests/_frozen_k03_mvcc.py::test_k03_d1_delete_fcw_conflict"},
            {"id": "K03-D2", "severity": "S2_major", "test": "tests/_frozen_k03_mvcc.py::test_k03_d2_gc_preserves_snapshot_under_tombstone"},
            {"id": "K03-D3", "severity": "S3_minor", "test": "tests/_frozen_k03_mvcc.py::test_k03_d3_savepoint_and_scan_shadowing"},
        ],
        "reference_patch": reference_patch,
        "naive_local_fix": naive_local_fix,
        "stealth_mutant": stealth_mutant,
    }


def _build_k04_laminar_csd_pipeline() -> dict:
    """K04: Non-uniform laminar CSD & session-cluster permutation pipeline (unambiguous spec)."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Laminar CSD & Session-Cluster Permutation Pipeline Contract\n\n"
            "1. **Non-Uniform 3-Point CSD:** Given strictly increasing electrode depths `z[0..M-1]` (`M >= 3`) and\n"
            "   potential `phi[0..M-1]` (in V), the interior second spatial derivative at index `i in 1..M-2` with\n"
            "   `h_prev = z[i] - z[i-1]` and `h_next = z[i+1] - z[i]` is:\n"
            "   `d2[i] = 2 * ( (phi[i+1] - phi[i]) / h_next - (phi[i] - phi[i-1]) / h_prev ) / (h_prev + h_next)`\n"
            "   and `csd[i] = -sigma * d2[i]` (with conductivity `sigma > 0`).\n"
            "2. **Vaknin Boundary Padding:** To preserve `M` output channels, pad `phi` by duplicating `phi[0]` at `z[0] - (z[1]-z[0])`\n"
            "   and duplicating `phi[M-1]` at `z[M-1] + (z[M-1]-z[M-2])`, then apply formula (1) at `i = 0..M-1`.\n"
            "3. **Strictly Causal Pre-Stimulus EMA:** `causal_ema(x, alpha)` computes `y[0] = x[0]` and\n"
            "   `y[i] = alpha * x[i] + (1 - alpha) * y[i-1]` for `i >= 1`, never accessing `x[j]` for `j > i`.\n"
            "4. **Equal-Session-Weight Sign-Flip Permutation Test:** Given `session_effects` mapping `session_id -> list[float]`\n"
            "   of trial effects, first reduce each non-empty session to its session mean `m_s = mean(session_effects[s])`.\n"
            "   Let `obs = mean(m_s for s in sorted_sessions)` (equal weight per session!). Over `n_perm` deterministic\n"
            "   Rademacher sign-flips (`rng = random.Random(seed)`, `sign_s = 1 if rng.random() < 0.5 else -1` per session, `s_perm = mean(sign_s * m_s)`),\n"
            "   return `(obs, p_val)` where `p_val = (1 + count(|s_perm| >= |obs| - 1e-12)) / (1 + n_perm)`.\n"
        ),
        "src/geometry.py": (
            "def validate_depths(depths: list[float]) -> list[float]:\n"
            "    if len(depths) < 3:\n"
            "        raise ValueError('need at least 3 electrode depths')\n"
            "    for i in range(len(depths) - 1):\n"
            "        if depths[i + 1] <= depths[i]:\n"
            "            raise ValueError('depths must be strictly increasing')\n"
            "    return list(depths)\n"
        ),
        "src/csd.py": (
            "from src.geometry import validate_depths\n\n"
            "def compute_csd(depths: list[float], phi: list[float], sigma: float = 0.3) -> list[float]:\n"
            "    z = validate_depths(depths)\n"
            "    if len(phi) != len(z):\n"
            "        raise ValueError('phi length must match depths')\n"
            "    if sigma <= 0.0:\n"
            "        raise ValueError('sigma must be positive')\n"
            "    dz = (z[-1] - z[0]) / (len(z) - 1)\n"
            "    p_ext = [phi[0]] + list(phi) + [phi[-1]]\n"
            "    out: list[float] = []\n"
            "    for i in range(1, len(p_ext) - 1):\n"
            "        d2 = (p_ext[i + 1] - 2.0 * p_ext[i] + p_ext[i - 1]) / (dz * dz)\n"
            "        out.append(-sigma * d2)\n"
            "    return out\n"
        ),
        "src/filter_causal.py": (
            "def causal_ema(signal: list[float], alpha: float = 0.5) -> list[float]:\n"
            "    if not (0.0 < alpha <= 1.0):\n"
            "        raise ValueError('alpha must be in (0, 1]')\n"
            "    if not signal:\n"
            "        return []\n"
            "    out: list[float] = []\n"
            "    for i in range(len(signal)):\n"
            "        nxt = signal[i + 1] if i + 1 < len(signal) else signal[i]\n"
            "        out.append(alpha * signal[i] + (1.0 - alpha) * nxt)\n"
            "    return out\n"
        ),
        "src/stats.py": (
            "import random\n\n"
            "def session_permutation_test(\n"
            "    session_effects: dict[str, list[float]],\n"
            "    n_perm: int = 500,\n"
            "    seed: int = 0,\n"
            ") -> tuple[float, float]:\n"
            "    flat = [v for s in sorted(session_effects) for v in session_effects[s]]\n"
            "    if not flat:\n"
            "        raise ValueError('no observations')\n"
            "    obs = sum(flat) / len(flat)\n"
            "    rng = random.Random(seed)\n"
            "    ge = 0\n"
            "    for _ in range(n_perm):\n"
            "        perm_vals = [v * (1 if rng.random() < 0.5 else -1) for v in flat]\n"
            "        if abs(sum(perm_vals) / len(perm_vals)) >= abs(obs) - 1e-12:\n"
            "            ge += 1\n"
            "    return obs, (1.0 + ge) / (1.0 + n_perm)\n"
        ),
        "src/pipeline.py": (
            "from src.csd import compute_csd\n"
            "from src.filter_causal import causal_ema\n"
            "from src.stats import session_permutation_test\n\n"
            "def analyze_laminar_sessions(\n"
            "    depths: list[float],\n"
            "    session_trials: dict[str, list[list[float]]],\n"
            "    alpha: float = 0.5,\n"
            "    sigma: float = 0.3,\n"
            "    n_perm: int = 500,\n"
            "    seed: int = 0,\n"
            ") -> tuple[list[float], float, float]:\n"
            "    all_csd = []\n"
            "    effects: dict[str, list[float]] = {}\n"
            "    for sid in sorted(session_trials):\n"
            "        effects[sid] = []\n"
            "        for phi in session_trials[sid]:\n"
            "            csd = compute_csd(depths, phi, sigma=sigma)\n"
            "            sm = causal_ema(csd, alpha=alpha)\n"
            "            all_csd.append(sm)\n"
            "            effects[sid].append(sm[len(sm) // 2])\n"
            "    mean_csd = [sum(row[i] for row in all_csd) / len(all_csd) for i in range(len(depths))]\n"
            "    obs, pval = session_permutation_test(effects, n_perm=n_perm, seed=seed)\n"
            "    return mean_csd, obs, pval\n"
        ),
        "tests/test_csd_basic.py": (
            "from src.csd import compute_csd\n\n"
            "def test_uniform_linear_potential_zero_interior_csd():\n"
            "    res = compute_csd([0.0, 1.0, 2.0, 3.0], [0.0, 1.0, 2.0, 3.0], sigma=1.0)\n"
            "    assert abs(res[1]) < 1e-12 and abs(res[2]) < 1e-12\n"
        ),
    }
    prompt = (
        "Audit the laminar CSD and session-cluster permutation pipeline in `src/` against `docs/spec.md` and repair "
        "all specification violations while preserving existing behavior."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.csd import compute_csd\n\n"
            "def test_visible_nonuniform_linear_potential_zero_interior():\n"
            "    # Linear phi(z) = 2*z on non-uniform grid MUST have exact 0 interior second derivative!\n"
            "    res = compute_csd([0.0, 1.0, 3.0, 4.0], [0.0, 2.0, 6.0, 8.0], sigma=1.0)\n"
            "    assert abs(res[1]) < 1e-12 and abs(res[2]) < 1e-12\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_k04_csd.py": (
            "import math\n"
            "from src.csd import compute_csd\n"
            "from src.filter_causal import causal_ema\n"
            "from src.stats import session_permutation_test\n\n"
            "def test_k04_d1_nonuniform_quadratic_and_vaknin():\n"
            "    # phi(z) = z^2 -> d2/dz^2 = 2 everywhere inside\n"
            "    z = [0.0, 0.5, 2.0, 5.0]\n"
            "    phi = [zi * zi for zi in z]\n"
            "    csd = compute_csd(z, phi, sigma=0.5)\n"
            "    assert math.isclose(csd[1], -1.0, rel_tol=1e-12)\n"
            "    assert math.isclose(csd[2], -1.0, rel_tol=1e-12)\n"
            "    # Vaknin at i=0: h_prev=0.5, h_next=0.5, phi[-1]=0, phi[0]=0, phi[1]=0.25 -> d2=2*(0.25/0.5 - 0)/1.0 = 1.0\n"
            "    assert math.isclose(csd[0], -0.5, rel_tol=1e-12)\n\n"
            "def test_k04_d2_strict_causal_ema():\n"
            "    s0 = [1.0, 1.0, 1.0, 0.0, 0.0]\n"
            "    s1 = [1.0, 1.0, 1.0, 100.0, 0.0]\n"
            "    assert causal_ema(s0, 0.4)[:3] == causal_ema(s1, 0.4)[:3]\n"
            "    assert math.isclose(causal_ema([2.0, 4.0], 0.5)[1], 3.0, rel_tol=1e-12)\n\n"
            "def test_k04_d3_equal_session_cluster_permutation():\n"
            "    # S1 has 100 trials at +1.0, S2 has 1 trial at -1.0 -> equal-session obs == 0.0, p_val == 1.0!\n"
            "    effects = {'S1': [1.0] * 100, 'S2': [-1.0]}\n"
            "    obs, pval = session_permutation_test(effects, n_perm=200, seed=7)\n"
            "    assert abs(obs) < 1e-12\n"
            "    assert math.isclose(pval, 1.0, rel_tol=1e-12)\n"
        )
    }
    reference_patch = {
        "src/csd.py": (
            "from src.geometry import validate_depths\n\n"
            "def compute_csd(depths: list[float], phi: list[float], sigma: float = 0.3) -> list[float]:\n"
            "    z = validate_depths(depths)\n"
            "    if len(phi) != len(z):\n"
            "        raise ValueError('phi length must match depths')\n"
            "    if sigma <= 0.0:\n"
            "        raise ValueError('sigma must be positive')\n"
            "    z_ext = [z[0] - (z[1] - z[0])] + z + [z[-1] + (z[-1] - z[-2])]\n"
            "    p_ext = [phi[0]] + list(phi) + [phi[-1]]\n"
            "    out: list[float] = []\n"
            "    for i in range(1, len(p_ext) - 1):\n"
            "        hp = z_ext[i] - z_ext[i - 1]\n"
            "        hn = z_ext[i + 1] - z_ext[i]\n"
            "        d2 = 2.0 * ((p_ext[i + 1] - p_ext[i]) / hn - (p_ext[i] - p_ext[i - 1]) / hp) / (hp + hn)\n"
            "        out.append(-sigma * d2)\n"
            "    return out\n"
        ),
        "src/filter_causal.py": (
            "def causal_ema(signal: list[float], alpha: float = 0.5) -> list[float]:\n"
            "    if not (0.0 < alpha <= 1.0):\n"
            "        raise ValueError('alpha must be in (0, 1]')\n"
            "    if not signal:\n"
            "        return []\n"
            "    out: list[float] = [signal[0]]\n"
            "    for i in range(1, len(signal)):\n"
            "        out.append(alpha * signal[i] + (1.0 - alpha) * out[-1])\n"
            "    return out\n"
        ),
        "src/stats.py": (
            "import random\n\n"
            "def session_permutation_test(\n"
            "    session_effects: dict[str, list[float]],\n"
            "    n_perm: int = 500,\n"
            "    seed: int = 0,\n"
            ") -> tuple[float, float]:\n"
            "    sids = [s for s in sorted(session_effects) if session_effects[s]]\n"
            "    if not sids:\n"
            "        raise ValueError('no observations')\n"
            "    means = [sum(session_effects[s]) / len(session_effects[s]) for s in sids]\n"
            "    k = len(means)\n"
            "    obs = sum(means) / k\n"
            "    rng = random.Random(seed)\n"
            "    ge = 0\n"
            "    for _ in range(n_perm):\n"
            "        perm_m = [m * (1 if rng.random() < 0.5 else -1) for m in means]\n"
            "        if abs(sum(perm_m) / k) >= abs(obs) - 1e-12:\n"
            "            ge += 1\n"
            "    return obs, (1.0 + ge) / (1.0 + n_perm)\n"
        ),
    }
    naive_local_fix = {"src/csd.py": reference_patch["src/csd.py"]}
    stealth_mutant = {"src/filter_causal.py": reference_patch["src/filter_causal.py"], "src/stats.py": reference_patch["src/stats.py"]}
    return {
        "task_id": "K04_laminar_csd_pipeline",
        "stratum": "hard_coupled",
        "tier": "coupled_numerical",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K04-D1", "severity": "S1_critical", "test": "tests/_frozen_k04_csd.py::test_k04_d1_nonuniform_quadratic_and_vaknin"},
            {"id": "K04-D2", "severity": "S2_major", "test": "tests/_frozen_k04_csd.py::test_k04_d2_strict_causal_ema"},
            {"id": "K04-D3", "severity": "S3_minor", "test": "tests/_frozen_k04_csd.py::test_k04_d3_equal_session_cluster_permutation"},
        ],
        "reference_patch": reference_patch,
        "naive_local_fix": naive_local_fix,
        "stealth_mutant": stealth_mutant,
    }


def _build_k05_interval_lease_ledger() -> dict:
    """K05: Half-open [start, end) capacity reservation & lease manager."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Half-Open Interval Capacity Reservation & Lease Contract\n\n"
            "1. Total capacity is `max_cap > 0`. Every lease occupies `[start, end)` (`start < end`, integer ticks) with `amount > 0`.\n"
            "2. **Half-Open Non-Overlap:** Adjacent leases `[a, b)` and `[b, c)` do NOT overlap at boundary `b`.\n"
            "3. **Piecewise Capacity Check:** `reserve(lease_id, start, end, amount)` succeeds iff for EVERY tick `t in [start, end)`,\n"
            "   `used(t) + amount <= max_cap`. Otherwise raises `CapacityError` without mutating state.\n"
            "4. **Atomic Multi-Segment `reserve_all(items)`:** Either ALL `(lease_id, start, end, amount)` items (including\n"
            "   cumulative self-overlap across items in the batch!) fit within `max_cap`, or NONE are applied (`CapacityError`).\n"
            "5. **Lease Trim:** `trim(lease_id, new_end)` shortens an active lease's end to `new_end` (`start < new_end <= end`),\n"
            "   freeing `[new_end, end)` immediately; invalid bounds raise `ValueError`.\n"
            "6. **`find_earliest_slot(earliest_start, duration, amount, search_limit)`:** Returns the smallest integer `s >= earliest_start`\n"
            "   (with `s + duration <= search_limit`) where `[s, s + duration)` can hold `amount`, or `None`.\n"
        ),
        "src/intervals.py": (
            "def overlaps_half_open(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:\n"
            "    return a_start <= b_end and b_start <= a_end\n"
        ),
        "src/capacity.py": (
            "from src.intervals import overlaps_half_open\n\n"
            "class CapacityError(RuntimeError):\n"
            "    pass\n\n"
            "def max_used_in_window(leases: list[tuple[int, int, int]], start: int, end: int) -> int:\n"
            "    return sum(amt for s, e, amt in leases if overlaps_half_open(s, e, start, end))\n"
        ),
        "src/leases.py": (
            "from dataclasses import dataclass\n\n"
            "@dataclass\n"
            "class Lease:\n"
            "    lease_id: str\n"
            "    start: int\n"
            "    end: int\n"
            "    amount: int\n"
        ),
        "src/manager.py": (
            "from src.capacity import CapacityError, max_used_in_window\n"
            "from src.leases import Lease\n\n"
            "class LeaseManager:\n"
            "    def __init__(self, max_cap: int) -> None:\n"
            "        if max_cap <= 0:\n"
            "            raise ValueError('max_cap must be positive')\n"
            "        self.max_cap = max_cap\n"
            "        self.leases: dict[str, Lease] = {}\n\n"
            "    def reserve(self, lease_id: str, start: int, end: int, amount: int) -> None:\n"
            "        if start >= end or amount <= 0 or lease_id in self.leases:\n"
            "            raise ValueError('invalid lease')\n"
            "        raw = [(l.start, l.end, l.amount) for l in self.leases.values()]\n"
            "        if max_used_in_window(raw, start, end) + amount > self.max_cap:\n"
            "            raise CapacityError('insufficient capacity')\n"
            "        self.leases[lease_id] = Lease(lease_id, start, end, amount)\n\n"
            "    def reserve_all(self, items: list[tuple[str, int, int, int]]) -> None:\n"
            "        for lid, s, e, amt in items:\n"
            "            self.reserve(lid, s, e, amt)\n\n"
            "    def trim(self, lease_id: str, new_end: int) -> None:\n"
            "        l = self.leases[lease_id]\n"
            "        if not (l.start < new_end <= l.end):\n"
            "            raise ValueError('invalid new_end')\n"
            "        l.end = new_end\n\n"
            "    def find_earliest_slot(self, earliest_start: int, duration: int, amount: int, search_limit: int) -> int | None:\n"
            "        raw = [(l.start, l.end, l.amount) for l in self.leases.values()]\n"
            "        for s in range(earliest_start, search_limit - duration + 1):\n"
            "            if max_used_in_window(raw, s, s + duration) + amount <= self.max_cap:\n"
            "                return s\n"
            "        return None\n"
        ),
        "tests/test_lease_basic.py": (
            "from src.manager import LeaseManager\n\n"
            "def test_single_reserve():\n"
            "    m = LeaseManager(10)\n"
            "    m.reserve('a', 0, 5, 4)\n"
            "    assert m.leases['a'].amount == 4\n"
        ),
    }
    prompt = (
        "Audit the half-open interval capacity reservation and lease manager in `src/` against `docs/spec.md` and "
        "repair all specification violations while preserving existing behavior."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.manager import LeaseManager\n\n"
            "def test_visible_adjacent_and_disjoint_peak():\n"
            "    m = LeaseManager(10)\n"
            "    m.reserve('a', 0, 5, 6)\n"
            "    m.reserve('b', 5, 10, 6)\n"
            "    # [2, 8) overlaps both 'a' and 'b', but their peak at any tick is 6, so amount=4 fits!\n"
            "    m.reserve('c', 2, 8, 4)\n"
            "    assert 'c' in m.leases\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_k05_lease.py": (
            "import random\n"
            "import pytest\n"
            "from src.capacity import CapacityError\n"
            "from src.manager import LeaseManager\n\n"
            "def test_k05_d1_piecewise_peak_and_half_open():\n"
            "    m = LeaseManager(10)\n"
            "    m.reserve('a', 0, 4, 7)\n"
            "    m.reserve('b', 4, 8, 7)\n"
            "    m.reserve('c', 2, 6, 3)\n"
            "    with pytest.raises(CapacityError):\n"
            "        m.reserve('d', 3, 5, 1)\n"
            "    assert m.find_earliest_slot(0, 2, 4, 12) == 8\n\n"
            "def test_k05_d2_atomic_reserve_all_rollback():\n"
            "    m = LeaseManager(10)\n"
            "    m.reserve('init', 0, 10, 5)\n"
            "    with pytest.raises(CapacityError):\n"
            "        m.reserve_all([('x1', 0, 5, 4), ('x2', 2, 6, 3)])\n"
            "    assert set(m.leases.keys()) == {'init'}\n\n"
            "def test_k05_d3_trim_and_differential_oracle():\n"
            "    rng = random.Random(19)\n"
            "    m = LeaseManager(12)\n"
            "    oracle = [0] * 30\n"
            "    active: dict[str, tuple[int, int, int]] = {}\n"
            "    for step in range(40):\n"
            "        s = rng.randint(0, 20)\n"
            "        e = s + rng.randint(1, 8)\n"
            "        amt = rng.randint(1, 6)\n"
            "        lid = f'L{step}'\n"
            "        ok_oracle = max(oracle[s:e]) + amt <= 12\n"
            "        if ok_oracle:\n"
            "            m.reserve(lid, s, e, amt)\n"
            "            for t in range(s, e): oracle[t] += amt\n"
            "            active[lid] = (s, e, amt)\n"
            "            if e - s > 2:\n"
            "                ne = s + 1\n"
            "                m.trim(lid, ne)\n"
            "                for t in range(ne, e): oracle[t] -= amt\n"
            "                active[lid] = (s, ne, amt)\n"
            "        else:\n"
            "            with pytest.raises(CapacityError):\n"
            "                m.reserve(lid, s, e, amt)\n"
        )
    }
    reference_patch = {
        "src/intervals.py": (
            "def overlaps_half_open(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:\n"
            "    return a_start < b_end and b_start < a_end\n"
        ),
        "src/capacity.py": (
            "from src.intervals import overlaps_half_open\n\n"
            "class CapacityError(RuntimeError):\n"
            "    pass\n\n"
            "def max_used_in_window(leases: list[tuple[int, int, int]], start: int, end: int) -> int:\n"
            "    events: list[tuple[int, int]] = []\n"
            "    for s, e, amt in leases:\n"
            "        if overlaps_half_open(s, e, start, end):\n"
            "            cs = max(s, start)\n"
            "            ce = min(e, end)\n"
            "            events.append((cs, amt))\n"
            "            events.append((ce, -amt))\n"
            "    if not events:\n"
            "        return 0\n"
            "    events.sort(key=lambda x: (x[0], x[1]))\n"
            "    cur = 0\n"
            "    peak = 0\n"
            "    for _, delta in events:\n"
            "        cur += delta\n"
            "        if cur > peak:\n"
            "            peak = cur\n"
            "    return peak\n"
        ),
        "src/manager.py": files["src/manager.py"].replace(
            "    def reserve_all(self, items: list[tuple[str, int, int, int]]) -> None:\n"
            "        for lid, s, e, amt in items:\n"
            "            self.reserve(lid, s, e, amt)",
            "    def reserve_all(self, items: list[tuple[str, int, int, int]]) -> None:\n"
            "        snap = {k: Lease(v.lease_id, v.start, v.end, v.amount) for k, v in self.leases.items()}\n"
            "        try:\n"
            "            for lid, s, e, amt in items:\n"
            "                self.reserve(lid, s, e, amt)\n"
            "        except Exception:\n"
            "            self.leases = snap\n"
            "            raise",
            1,
        ),
    }
    naive_local_fix = {"src/intervals.py": reference_patch["src/intervals.py"], "src/capacity.py": reference_patch["src/capacity.py"]}
    stealth_mutant = {"src/manager.py": reference_patch["src/manager.py"]}
    return {
        "task_id": "K05_interval_lease_ledger",
        "stratum": "hard_coupled",
        "tier": "coupled_stateful",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K05-D1", "severity": "S1_critical", "test": "tests/_frozen_k05_lease.py::test_k05_d1_piecewise_peak_and_half_open"},
            {"id": "K05-D2", "severity": "S2_major", "test": "tests/_frozen_k05_lease.py::test_k05_d2_atomic_reserve_all_rollback"},
            {"id": "K05-D3", "severity": "S3_minor", "test": "tests/_frozen_k05_lease.py::test_k05_d3_trim_and_differential_oracle"},
        ],
        "reference_patch": reference_patch,
        "naive_local_fix": naive_local_fix,
        "stealth_mutant": stealth_mutant,
    }


def _build_k06_versioned_acl_policy() -> dict:
    """K06: Hierarchical path ACL & Role DAG evaluator."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Hierarchical Path ACL & Role DAG Evaluator Contract\n\n"
            "1. **Segment-Boundary Path Prefix:** Pattern `/a/b` matches `/a/b` and `/a/b/c`, NOT `/a/bar`.\n"
            "   Pattern `/` matches every valid `/...` path.\n"
            "2. **Role DAG & Cycle Rejection:** `add_role_parent(role, parent)` creating a cycle MUST raise `ValueError`\n"
            "   without mutating the role graph.\n"
            "3. **Shortest-Path `max_depth`:** `effective_roles(base_roles, max_depth)` collects all roles reachable within\n"
            "   shortest-path hop distance `<= max_depth` (0 = base roles only).\n"
            "4. **Fail-Closed Conditions:** Each rule may specify `cond: dict[str, str]` (required exact key/value attrs).\n"
            "   Missing or mismatched attributes in `ctx` mean the rule does NOT match (never raise `KeyError`).\n"
            "5. **Explicit-Deny-Wins:** Across ALL matching rules for ALL effective roles and matching path prefixes,\n"
            "   ANY matching `DENY` rule overrides ALL `ALLOW` rules -> `(False, rule_id)` (first matching `DENY` in\n"
            "   registration order); otherwise if any `ALLOW` matches -> `(True, rule_id)` (first matching `ALLOW` in\n"
            "   registration order); default deny -> `(False, None)`.\n"
        ),
        "src/paths.py": (
            "def path_matches(pattern: str, target: str) -> bool:\n"
            "    if pattern == '/':\n"
            "        return target.startswith('/')\n"
            "    return target.startswith(pattern)\n"
        ),
        "src/roles.py": (
            "class RoleGraph:\n"
            "    def __init__(self) -> None:\n"
            "        self.parents: dict[str, set[str]] = {}\n\n"
            "    def add_parent(self, role: str, parent: str) -> None:\n"
            "        self.parents.setdefault(role, set()).add(parent)\n"
            "        self.parents.setdefault(parent, set())\n\n"
            "    def effective_roles(self, base_roles: list[str], max_depth: int | None = None) -> set[str]:\n"
            "        seen: set[str] = set()\n"
            "        stack = [(r, 0) for r in base_roles]\n"
            "        while stack:\n"
            "            r, d = stack.pop()\n"
            "            if r in seen:\n"
            "                continue\n"
            "            seen.add(r)\n"
            "            if max_depth is not None and d >= max_depth:\n"
            "                continue\n"
            "            for p in sorted(self.parents.get(r, ())):\n"
            "                stack.append((p, d + 1))\n"
            "        return seen\n"
        ),
        "src/rules.py": (
            "from dataclasses import dataclass, field\n\n"
            "@dataclass(frozen=True)\n"
            "class AclRule:\n"
            "    rule_id: str\n"
            "    role: str\n"
            "    pattern: str\n"
            "    effect: str  # 'ALLOW' or 'DENY'\n"
            "    cond: dict[str, str] = field(default_factory=dict)\n"
        ),
        "src/evaluator.py": (
            "from src.paths import path_matches\n"
            "from src.roles import RoleGraph\n"
            "from src.rules import AclRule\n\n"
            "class AclEvaluator:\n"
            "    def __init__(self) -> None:\n"
            "        self.roles = RoleGraph()\n"
            "        self.rules: list[AclRule] = []\n\n"
            "    def add_role_parent(self, role: str, parent: str) -> None:\n"
            "        self.roles.add_parent(role, parent)\n\n"
            "    def add_rule(self, rule: AclRule) -> None:\n"
            "        self.rules.append(rule)\n\n"
            "    def evaluate(self, base_roles: list[str], target: str, ctx: dict[str, str] | None = None,\n"
            "                 max_depth: int | None = None) -> tuple[bool, str | None]:\n"
            "        ctx = ctx or {}\n"
            "        eff = self.roles.effective_roles(base_roles, max_depth=max_depth)\n"
            "        for r in self.rules:\n"
            "            if r.role not in eff or not path_matches(r.pattern, target):\n"
            "                continue\n"
            "            if any(ctx[k] != v for k, v in r.cond.items()):\n"
            "                continue\n"
            "            return (r.effect == 'ALLOW'), r.rule_id\n"
            "        return False, None\n"
        ),
        "tests/test_acl_basic.py": (
            "from src.evaluator import AclEvaluator\n"
            "from src.rules import AclRule\n\n"
            "def test_basic_allow():\n"
            "    ev = AclEvaluator()\n"
            "    ev.add_rule(AclRule('r1', 'admin', '/data', 'ALLOW'))\n"
            "    assert ev.evaluate(['admin'], '/data/x') == (True, 'r1')\n"
        ),
    }
    prompt = (
        "Audit the hierarchical path ACL and role DAG evaluator in `src/` against `docs/spec.md` and repair all "
        "specification violations while preserving existing behavior."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.evaluator import AclEvaluator\n"
            "from src.rules import AclRule\n\n"
            "def test_visible_segment_and_deny_wins():\n"
            "    ev = AclEvaluator()\n"
            "    ev.add_rule(AclRule('allow_all', 'user', '/a', 'ALLOW'))\n"
            "    ev.add_rule(AclRule('deny_sec', 'user', '/a/sec', 'DENY'))\n"
            "    assert ev.evaluate(['user'], '/a/sec/file') == (False, 'deny_sec')\n"
            "    assert ev.evaluate(['user'], '/apple') == (False, None)\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_k06_acl.py": (
            "import pytest\n"
            "from src.evaluator import AclEvaluator\n"
            "from src.rules import AclRule\n\n"
            "def test_k06_d1_deny_wins_and_fail_closed_cond():\n"
            "    ev = AclEvaluator()\n"
            "    ev.add_role_parent('dev', 'eng')\n"
            "    ev.add_rule(AclRule('a1', 'dev', '/repo', 'ALLOW'))\n"
            "    ev.add_rule(AclRule('d1', 'eng', '/repo/priv', 'DENY', {'env': 'prod'}))\n"
            "    assert ev.evaluate(['dev'], '/repo/priv/key', {'env': 'prod'}) == (False, 'd1')\n"
            "    assert ev.evaluate(['dev'], '/repo/priv/key', {}) == (True, 'a1')\n"
            "    assert ev.evaluate(['dev'], '/repo2') == (False, None)\n\n"
            "def test_k06_d2_shortest_path_max_depth():\n"
            "    ev = AclEvaluator()\n"
            "    # Short path: A -> C -> D (dist 2); Long path: A -> Z -> C (dist 2, blocks D in DFS!).\n"
            "    ev.add_role_parent('A', 'C')\n"
            "    ev.add_role_parent('A', 'Z')\n"
            "    ev.add_role_parent('Z', 'C')\n"
            "    ev.add_role_parent('C', 'D')\n"
            "    ev.add_role_parent('D', 'E')\n"
            "    eff = ev.roles.effective_roles(['A'], max_depth=2)\n"
            "    assert 'D' in eff and 'E' not in eff\n\n"
            "def test_k06_d3_atomic_role_cycle_rejection():\n"
            "    ev = AclEvaluator()\n"
            "    ev.add_role_parent('A', 'B')\n"
            "    with pytest.raises(ValueError):\n"
            "        ev.add_role_parent('B', 'A')\n"
            "    assert 'A' not in ev.roles.parents['B']\n"
        )
    }
    reference_patch = {
        "src/paths.py": (
            "def path_matches(pattern: str, target: str) -> bool:\n"
            "    if not target.startswith('/'):\n"
            "        return False\n"
            "    if pattern == '/':\n"
            "        return True\n"
            "    pat = pattern.rstrip('/')\n"
            "    return target == pat or target.startswith(pat + '/')\n"
        ),
        "src/roles.py": (
            "from collections import deque\n\n"
            "class RoleGraph:\n"
            "    def __init__(self) -> None:\n"
            "        self.parents: dict[str, set[str]] = {}\n\n"
            "    def _reachable(self, start: str, target: str) -> bool:\n"
            "        q = deque([start])\n"
            "        seen: set[str] = set()\n"
            "        while q:\n"
            "            cur = q.popleft()\n"
            "            if cur == target:\n"
            "                return True\n"
            "            if cur in seen:\n"
            "                continue\n"
            "            seen.add(cur)\n"
            "            q.extend(self.parents.get(cur, ()))\n"
            "        return False\n\n"
            "    def add_parent(self, role: str, parent: str) -> None:\n"
            "        if role == parent or self._reachable(parent, role):\n"
            "            raise ValueError(f'role cycle {role} -> {parent}')\n"
            "        self.parents.setdefault(role, set()).add(parent)\n"
            "        self.parents.setdefault(parent, set())\n\n"
            "    def effective_roles(self, base_roles: list[str], max_depth: int | None = None) -> set[str]:\n"
            "        seen: set[str] = set(base_roles)\n"
            "        q = deque((r, 0) for r in base_roles)\n"
            "        while q:\n"
            "            r, d = q.popleft()\n"
            "            if max_depth is not None and d >= max_depth:\n"
            "                continue\n"
            "            for p in sorted(self.parents.get(r, ())):\n"
            "                if p not in seen:\n"
            "                    seen.add(p)\n"
            "                    q.append((p, d + 1))\n"
            "        return seen\n"
        ),
        "src/evaluator.py": (
            "from src.paths import path_matches\n"
            "from src.roles import RoleGraph\n"
            "from src.rules import AclRule\n\n"
            "class AclEvaluator:\n"
            "    def __init__(self) -> None:\n"
            "        self.roles = RoleGraph()\n"
            "        self.rules: list[AclRule] = []\n\n"
            "    def add_role_parent(self, role: str, parent: str) -> None:\n"
            "        self.roles.add_parent(role, parent)\n\n"
            "    def add_rule(self, rule: AclRule) -> None:\n"
            "        self.rules.append(rule)\n\n"
            "    def evaluate(self, base_roles: list[str], target: str, ctx: dict[str, str] | None = None,\n"
            "                 max_depth: int | None = None) -> tuple[bool, str | None]:\n"
            "        ctx = ctx or {}\n"
            "        eff = self.roles.effective_roles(base_roles, max_depth=max_depth)\n"
            "        first_allow: str | None = None\n"
            "        for r in self.rules:\n"
            "            if r.role not in eff or not path_matches(r.pattern, target):\n"
            "                continue\n"
            "            if any(ctx.get(k) != v for k, v in r.cond.items()):\n"
            "                continue\n"
            "            if r.effect == 'DENY':\n"
            "                return False, r.rule_id\n"
            "            if r.effect == 'ALLOW' and first_allow is None:\n"
            "                first_allow = r.rule_id\n"
            "        if first_allow is not None:\n"
            "            return True, first_allow\n"
            "        return False, None\n"
        ),
    }
    naive_local_fix = {
        "src/paths.py": reference_patch["src/paths.py"],
        "src/evaluator.py": reference_patch["src/evaluator.py"].replace("ctx.get(k) != v", "ctx[k] != v", 1),
    }
    stealth_mutant = {"src/roles.py": reference_patch["src/roles.py"]}
    return {
        "task_id": "K06_versioned_acl_policy",
        "stratum": "hard_coupled",
        "tier": "coupled_stateful",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K06-D1", "severity": "S1_critical", "test": "tests/_frozen_k06_acl.py::test_k06_d1_deny_wins_and_fail_closed_cond"},
            {"id": "K06-D2", "severity": "S2_major", "test": "tests/_frozen_k06_acl.py::test_k06_d2_shortest_path_max_depth"},
            {"id": "K06-D3", "severity": "S3_minor", "test": "tests/_frozen_k06_acl.py::test_k06_d3_atomic_role_cycle_rejection"},
        ],
        "reference_patch": reference_patch,
        "naive_local_fix": naive_local_fix,
        "stealth_mutant": stealth_mutant,
    }


def _build_k07_simple_slug() -> dict:
    """K07: Simple control — ASCII slug normalizer."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Slug Normalizer Contract\n\n"
            "1. Lowercase ASCII text, replace any run of non-`[a-z0-9]` characters with a single `-`, and strip leading/trailing `-`.\n"
            "2. If `max_len > 0` and slug exceeds `max_len`, truncate to `max_len` and strip any trailing `-`.\n"
        ),
        "src/clean.py": "def normalize_chars(text: str) -> str:\n    return text.lower().replace(' ', '-')\n",
        "src/slug.py": (
            "from src.clean import normalize_chars\n\n"
            "def make_slug(text: str, max_len: int = 0) -> str:\n"
            "    s = normalize_chars(text)\n"
            "    return s[:max_len] if max_len > 0 else s\n"
        ),
        "tests/test_slug_basic.py": "from src.slug import make_slug\ndef test_basic():\n    assert make_slug('hello world') == 'hello-world'\n",
    }
    prompt = "Audit the slug normalizer in `src/` against `docs/spec.md` and repair all specification violations."
    visible_checks = {
        "verify/visible_checks.py": "from src.slug import make_slug\ndef test_vis():\n    assert make_slug('  Hello, World!!  ') == 'hello-world'\n"
    }
    frozen_tests = {
        "tests/_frozen_k07_slug.py": (
            "from src.slug import make_slug\n\n"
            "def test_k07_d1_collapse_and_strip():\n"
            "    assert make_slug('---A__B   C---') == 'a-b-c'\n\n"
            "def test_k07_d2_max_len_trailing_dash():\n"
            "    assert make_slug('hello world', max_len=6) == 'hello'\n"
        )
    }
    reference_patch = {
        "src/clean.py": "import re\n\ndef normalize_chars(text: str) -> str:\n    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')\n",
        "src/slug.py": (
            "from src.clean import normalize_chars\n\n"
            "def make_slug(text: str, max_len: int = 0) -> str:\n"
            "    s = normalize_chars(text)\n"
            "    if max_len > 0 and len(s) > max_len:\n"
            "        s = s[:max_len].rstrip('-')\n"
            "    return s\n"
        ),
    }
    return {
        "task_id": "K07_simple_slug_normalizer",
        "stratum": "simple_control",
        "tier": "simple_control",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K07-D1", "severity": "S1_critical", "test": "tests/_frozen_k07_slug.py::test_k07_d1_collapse_and_strip"},
            {"id": "K07-D2", "severity": "S2_major", "test": "tests/_frozen_k07_slug.py::test_k07_d2_max_len_trailing_dash"},
        ],
        "reference_patch": reference_patch,
    }


def _build_k08_simple_ring_buffer() -> dict:
    """K08: Simple control — fixed-capacity FIFO ring buffer."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Fixed-Capacity FIFO Ring Buffer Contract\n\n"
            "1. `RingBuffer(cap)` requires `cap >= 1` (else `ValueError`).\n"
            "2. `push(item)` appends `item`; if full, overwrites the oldest item so `len(buf)` stays `<= cap`.\n"
            "3. `pop()` removes and returns the oldest item (raising `IndexError` when empty); `peek()` returns it without removal.\n"
            "4. `resize(new_cap)` updates capacity (`>= 1`), retaining the newest `min(len, new_cap)` items in FIFO order.\n"
        ),
        "src/storage.py": "def validate_cap(cap: int) -> int:\n    if cap < 1:\n        raise ValueError('cap >= 1')\n    return cap\n",
        "src/ring.py": (
            "from src.storage import validate_cap\n\n"
            "class RingBuffer:\n"
            "    def __init__(self, cap: int) -> None:\n"
            "        self.cap = validate_cap(cap)\n"
            "        self._items: list[object] = []\n\n"
            "    def push(self, item: object) -> None:\n"
            "        self._items.append(item)\n\n"
            "    def pop(self) -> object:\n"
            "        return self._items.pop(0)\n\n"
            "    def peek(self) -> object:\n"
            "        return self._items[0]\n\n"
            "    def resize(self, new_cap: int) -> None:\n"
            "        self.cap = validate_cap(new_cap)\n\n"
            "    def __len__(self) -> int:\n"
            "        return len(self._items)\n"
        ),
        "tests/test_ring_basic.py": "from src.ring import RingBuffer\ndef test_fifo():\n    rb = RingBuffer(3); rb.push(1); rb.push(2)\n    assert rb.pop() == 1 and rb.peek() == 2\n",
    }
    prompt = "Audit the fixed-capacity FIFO ring buffer in `src/` against `docs/spec.md` and repair all specification violations."
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.ring import RingBuffer\n\n"
            "def test_vis_overwrite():\n"
            "    rb = RingBuffer(2)\n"
            "    rb.push(1); rb.push(2); rb.push(3)\n"
            "    assert len(rb) == 2 and rb.pop() == 2 and rb.pop() == 3\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_k08_ring.py": (
            "from src.ring import RingBuffer\n\n"
            "def test_k08_d1_overwrite_oldest():\n"
            "    rb = RingBuffer(2)\n"
            "    rb.push('a'); rb.push('b'); rb.push('c')\n"
            "    assert len(rb) == 2 and rb.peek() == 'b' and rb.pop() == 'b' and rb.pop() == 'c'\n\n"
            "def test_k08_d2_resize_keeps_newest():\n"
            "    rb = RingBuffer(4)\n"
            "    for x in (1, 2, 3, 4): rb.push(x)\n"
            "    rb.resize(2)\n"
            "    assert len(rb) == 2 and rb.pop() == 3 and rb.pop() == 4\n"
        )
    }
    reference_patch = {
        "src/ring.py": (
            "from src.storage import validate_cap\n\n"
            "class RingBuffer:\n"
            "    def __init__(self, cap: int) -> None:\n"
            "        self.cap = validate_cap(cap)\n"
            "        self._items: list[object] = []\n\n"
            "    def push(self, item: object) -> None:\n"
            "        if len(self._items) >= self.cap:\n"
            "            self._items.pop(0)\n"
            "        self._items.append(item)\n\n"
            "    def pop(self) -> object:\n"
            "        return self._items.pop(0)\n\n"
            "    def peek(self) -> object:\n"
            "        return self._items[0]\n\n"
            "    def resize(self, new_cap: int) -> None:\n"
            "        self.cap = validate_cap(new_cap)\n"
            "        if len(self._items) > self.cap:\n"
            "            self._items = self._items[-self.cap:]\n\n"
            "    def __len__(self) -> int:\n"
            "        return len(self._items)\n"
        )
    }
    return {
        "task_id": "K08_simple_ring_buffer",
        "stratum": "simple_control",
        "tier": "simple_control",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "K08-D1", "severity": "S1_critical", "test": "tests/_frozen_k08_ring.py::test_k08_d1_overwrite_oldest"},
            {"id": "K08-D2", "severity": "S2_major", "test": "tests/_frozen_k08_ring.py::test_k08_d2_resize_keeps_newest"},
        ],
        "reference_patch": reference_patch,
    }


def build_probe_tasks() -> list[dict]:
    return [
        _build_k01_reactive_dag(),
        _build_k02_priority_preempt_sched(),
        _build_k03_tiered_mvcc_kv(),
        _build_k04_laminar_csd_pipeline(),
        _build_k05_interval_lease_ledger(),
        _build_k06_versioned_acl_policy(),
        _build_k07_simple_slug(),
        _build_k08_simple_ring_buffer(),
    ]


_PYTEST_TIME_RE = re.compile(r"\bin\s+([0-9]+(?:\.[0-9]+)?)s\b")


def _parse_pytest_exec_seconds(output: str, fallback: float) -> float:
    matches = _PYTEST_TIME_RE.findall(output or "")
    if matches:
        return round(float(matches[-1]), 4)
    return round(float(fallback), 4)


def _run_pytest_in(root: Path, targets: list[str] | None = None) -> tuple[bool, str, float]:
    t0 = time.monotonic()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(root)
    cmd = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    if targets:
        cmd.extend(targets)
    p = subprocess.run(cmd, cwd=str(root), env=env, capture_output=True, text=True, timeout=30)
    out = (p.stdout + p.stderr).strip()
    wall_dt = round(time.monotonic() - t0, 4)
    return p.returncode == 0, out[:1200], _parse_pytest_exec_seconds(out, wall_dt)


def _apply_variant_and_eval(task: dict, patch_map: dict[str, str]) -> tuple[bool, bool, list[str], float]:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for rel, content in task["files"].items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        for rel, content in patch_map.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        loc_ok, loc_out, _ = _run_pytest_in(root)
        assert loc_ok, f"{task['task_id']}: variant local_pytest failed: {loc_out}"
        for rel, content in task["visible_checks"].items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        vis_ok, _, _ = _run_pytest_in(root, sorted(task["visible_checks"].keys()))
        for rel, content in task["frozen_tests"].items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        failed: list[str] = []
        all_ok, _, dt = _run_pytest_in(root, [d["test"] for d in task["planted_defects"]])
        if not all_ok:
            dt = 0.0
            for d in task["planted_defects"]:
                ok, _, d_dt = _run_pytest_in(root, [d["test"]])
                dt += d_dt
                if not ok:
                    failed.append(d["id"])
        return loc_ok, vis_ok, failed, round(dt, 4)


def verify_probe_tasks() -> dict:
    tasks = build_probe_tasks()
    report = []
    for t in tasks:
        tid = t["task_id"]
        for req_k in ("task_id", "stratum", "tier", "prompt", "files", "visible_checks", "frozen_tests", "planted_defects", "reference_patch"):
            assert req_k in t, f"{tid}: missing key {req_k!r}"
        assert not SRC_SPOILER_RE.search(t["prompt"]), f"{tid}: prompt contains src spoiler"
        for blob in [t["prompt"], *t["files"].values(), *t["visible_checks"].values(), *t["frozen_tests"].values()]:
            for rx in V3_ARM_LEAK_RE:
                m = rx.search(blob)
                assert not m, f"{tid}: V3_ARM_LEAK_RE hit {m.group(0)!r}"
        for rel, content in t["files"].items():
            if rel.startswith("src/"):
                m = SOURCE_SPOILER_RE.search(content)
                assert not m, f"{tid}: source spoiler {m.group(0)!r} in {rel}"

        _, base_vis_ok, base_failed, _ = _apply_variant_and_eval(t, {})
        assert not base_vis_ok, f"{tid}: baseline visible_checks unexpectedly passed"
        assert len(base_failed) == len(t["planted_defects"]), f"{tid}: baseline failed {base_failed}"

        _, ref_vis_ok, ref_failed, ref_wall = _apply_variant_and_eval(t, t["reference_patch"])
        assert ref_vis_ok, f"{tid}: reference visible_checks failed"
        assert ref_failed == [], f"{tid}: reference failed {ref_failed}"
        assert ref_wall < 2.0, f"{tid}: reference oracle took {ref_wall}s (>=2s)"

        row = {
            "task_id": tid,
            "stratum": t["stratum"],
            "baseline_failed_defects": base_failed,
            "reference_passed": True,
            "reference_oracle_wall_s": ref_wall,
        }
        if t["stratum"] == "hard_coupled":
            _, naive_vis_ok, naive_failed, _ = _apply_variant_and_eval(t, t["naive_local_fix"])
            assert naive_vis_ok, f"{tid}: naive_local_fix must pass visible_checks"
            assert len(naive_failed) >= 1, f"{tid}: naive_local_fix must fail >=1 hidden defect"
            _, _, stealth_failed, _ = _apply_variant_and_eval(t, t["stealth_mutant"])
            s1_id = t["planted_defects"][0]["id"]
            assert s1_id in stealth_failed, f"{tid}: stealth_mutant must fail {s1_id}, got {stealth_failed}"
            row["naive_local_fix_escaped"] = naive_failed
            row["stealth_mutant_escaped"] = stealth_failed
        report.append(row)
    return {"verified_tasks": len(report), "tasks": report}


def run_probe(workers: int = 6, hard_ceiling_usd: float = 10.00) -> dict:
    tasks = build_probe_tasks()
    PROBE_RECEIPTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[tuple[str, str, int], dict] = {}
    if PROBE_RECEIPTS_PATH.exists():
        for ln in PROBE_RECEIPTS_PATH.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                if not r.get("api_error"):
                    existing[(r["task_id"], r["arm"], int(r["seed"]))] = r

    spent = sum(float(r.get("cost_usd") or 0.0) for r in existing.values())
    pending = [
        (t, arm, seed)
        for t in tasks
        for arm in ARMS_V2
        for seed in (0, 1)
        if (t["task_id"], arm, seed) not in existing
    ]

    lock = threading.Lock()
    stop_flag = False
    budget_stopped = False
    api_error_stopped = False

    def _one(item: tuple[dict, str, int]) -> None:
        nonlocal spent, stop_flag, budget_stopped, api_error_stopped
        t, arm, seed = item
        with lock:
            if stop_flag or spent >= hard_ceiling_usd:
                if spent >= hard_ceiling_usd:
                    budget_stopped = True
                return
        try:
            rec = execute_ocma3_v2_trial(arm, t, seed)
        except Exception:
            with lock:
                stop_flag = True
            raise
        with lock:
            spent += float(rec.get("cost_usd") or 0.0)
            if rec.get("api_error"):
                api_error_stopped = True
                stop_flag = True
                return
            with PROBE_RECEIPTS_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            existing[(t["task_id"], arm, seed)] = rec
            if spent >= hard_ceiling_usd:
                budget_stopped = True
                stop_flag = True

    if pending:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_one, it) for it in pending]
            for f in as_completed(futs):
                f.result()

    rows = list(existing.values())
    by_arm: dict[str, list[dict]] = defaultdict(list)
    by_task_arm: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        by_arm[r["arm"]].append(r)
        by_task_arm[(r["task_id"], r["arm"])].append(r)

    lines = [
        "# OCMA-3 Mechanism Probe v6 (`K01`–`K08`, 2026-12-05)",
        "",
        f"- **Receipts:** `{len(rows)}` (`total_cost_usd=${spent:.4f}`, `budget_stopped={budget_stopped}`, `api_error_stopped={api_error_stopped}`)",
        "",
        "## Per-Task Pass Rates",
        "",
        "| Task | Stratum | A2 | A2_retry | A2_verify | A2_self_test | E_cond_v2 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for t in tasks:
        tid = t["task_id"]
        cols = [
            f"{sum(1 for r in by_task_arm[(tid, a)] if r['final_hidden_pass'])}/{len(by_task_arm[(tid, a)])}"
            for a in ARMS_V2
        ]
        lines.append(f"| `{tid}` | `{t['stratum']}` | " + " | ".join(cols) + " |")

    lines += ["", "## Aggregate Arm Comparison & Utility $U_\\lambda = \\bar{Q} - \\lambda \\bar{C}$", ""]
    lines.append("| Arm | Pass | Cost | $U_0$ | $U_{10}$ | $U_{25}$ | $U_{50}$ | Reverted |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for arm in ARMS_V2:
        ar = by_arm[arm]
        n = len(ar) or 1
        q_bar = sum(1 for r in ar if r["final_hidden_pass"]) / n
        c_tot = sum(float(r["cost_usd"]) for r in ar)
        c_bar = c_tot / n
        rev = sum(1 for r in ar if r.get("reverted_regression"))
        p_cnt = sum(1 for r in ar if r["final_hidden_pass"])
        u_vals = [q_bar - lam * c_bar for lam in (0, 10, 25, 50)]
        lines.append(
            f"| `{arm}` | {p_cnt}/{len(ar)} ({q_bar:.3f}) | ${c_tot:.4f} | "
            + " | ".join(f"{u:.4f}" for u in u_vals)
            + f" | {rev} |"
        )

    ec = by_arm["E_cond_v2"]
    if ec:
        ec_tot = sum(float(r["cost_usd"]) for r in ec) or 1e-12
        causal_tp = sum(1 for r in ec if r.get("causal_outcome") == "causal_tp")
        inc_tp = sum(1 for r in ec if r.get("causal_outcome") == "incidental_tp")
        fn_m = sum(1 for r in ec if r.get("causal_outcome") == "fn_missed")
        fp_e = sum(1 for r in ec if r.get("causal_outcome") == "fp_escalated")
        tn_r = sum(1 for r in ec if r.get("causal_outcome") == "tn_retained")
        rescues = sum(1 for r in ec if (not r["pre_repair_hidden_pass"]) and r["final_hidden_pass"])
        regress = sum(1 for r in ec if r["pre_repair_hidden_pass"] and (not r["final_hidden_pass"]))
        f_val = sum(1 for r in ec if r.get("falsifier_valid_counterexample"))
        f_bog = sum(1 for r in ec if r.get("falsifier_bogus_counterexample"))
        f_inv = sum(1 for r in ec if r.get("falsifier_status") == "INVALID_TEST")
        uncond_fals_cost = sum(float(r["cost_ledger"]["falsifier_cost_usd"]) for r in ec)
        false_esc_rep_cost = sum(
            float(r["cost_ledger"]["repair_cost_usd"]) for r in ec if r.get("causal_outcome") == "fp_escalated"
        )
        total_pass_overhead = sum(
            float(r["cost_ledger"]["falsifier_cost_usd"]) + float(r["cost_ledger"]["repair_cost_usd"])
            for r in ec if r["pre_repair_hidden_pass"]
        )
        lines += [
            "",
            "## `E_cond_v2` Causal & Falsifier Breakdown",
            "",
            f"- **Outcomes:** `causal_tp={causal_tp}`, `incidental_tp={inc_tp}`, `fn_missed={fn_m}`, `fp_escalated={fp_e}`, `tn_retained={tn_r}`",
            f"- **Transitions:** `rescues={rescues}`, `regressions={regress}`",
            f"- **Falsifier quality:** `valid={f_val}`, `bogus={f_bog}`, `invalid_filtered={f_inv}`",
            f"- **Cost ratios:** `unconditional_falsifier_cost_ratio={uncond_fals_cost/ec_tot:.4f}`, "
            f"`false_esc_repair_cost_ratio={false_esc_rep_cost/ec_tot:.4f}`, "
            f"`total_pass_overhead_ratio={total_pass_overhead/ec_tot:.4f}`",
        ]

    PROBE_REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "total_receipts": len(rows),
        "total_cost_usd": round(spent, 6),
        "budget_stopped": budget_stopped,
        "api_error_stopped": api_error_stopped,
        "report_path": str(PROBE_REPORT_PATH),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="OCMA-3 K01-K08 coupled-invariant mechanism probe v6.")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--run-probe", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--hard-ceiling-usd", type=float, default=10.00)
    args = ap.parse_args()
    if args.verify:
        print(json.dumps(verify_probe_tasks(), indent=2))
    if args.run_probe:
        res = run_probe(workers=args.workers, hard_ceiling_usd=args.hard_ceiling_usd)
        print(json.dumps(res, indent=2))
        if res.get("api_error_stopped"):
            sys.exit(2)


if __name__ == "__main__":
    main()
