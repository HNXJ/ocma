"""Adaptive execution horizon scheduler with authority, gate, and cycle guards."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Mapping, Sequence

TERMINAL_STATES = (
    "CONTINUE",
    "COMPLETE",
    "ALL_REMAINING_OWNER_BLOCKED",
    "RESOURCES_EXHAUSTED",
)


@dataclass(frozen=True)
class HorizonTask:
    """Single task node in an adaptive execution horizon graph."""

    task_id: str
    title: str
    dependencies: tuple[str, ...] = ()
    authorized: bool = True
    owner_blocked: bool = False
    requires_gate: bool = True
    gate_passed: bool = False
    status: str = "pending"
    priority: int = 0
    estimated_cost: float = 0.0


def _index_tasks(tasks: Sequence[HorizonTask]) -> dict[str, HorizonTask]:
    by_id: dict[str, HorizonTask] = {}
    for task in tasks:
        if task.task_id in by_id:
            raise ValueError(f"Duplicate task_id: {task.task_id!r}")
        by_id[task.task_id] = task
    return by_id


def _validate_acyclic(by_id: Mapping[str, HorizonTask]) -> None:
    state: dict[str, int] = {}

    def visit(tid: str) -> None:
        mark = state.get(tid, 0)
        if mark == 1:
            raise ValueError(f"Dependency cycle detected at {tid!r}")
        if mark == 2:
            return
        state[tid] = 1
        for dep in by_id[tid].dependencies:
            if dep in by_id:
                visit(dep)
        state[tid] = 2

    for tid in by_id:
        if state.get(tid, 0) == 0:
            visit(tid)


def _is_affordable(estimated_cost: float, budget_remaining: float | None) -> bool:
    """Return True when cost is valid and within any finite positive budget."""
    if not math.isfinite(estimated_cost) or estimated_cost < 0:
        return False
    if budget_remaining is None:
        return True
    return math.isfinite(budget_remaining) and budget_remaining > 0 and estimated_cost <= budget_remaining


def reachable_horizon(
    tasks: Sequence[HorizonTask],
    *,
    budget_remaining: float | None = None,
) -> tuple[HorizonTask, ...]:
    """Return all pending tasks reachable under current authority, dependencies, and budget.

    Each task's cost is held against the whole remaining budget on its own, not cumulatively.
    """
    by_id = _index_tasks(tasks)
    _validate_acyclic(by_id)

    memo: dict[str, bool] = {}

    def is_reachable(tid: str) -> bool:
        if tid in memo:
            return memo[tid]
        task = by_id.get(tid)
        if task is None:
            return False
        if task.status == "done":
            memo[tid] = True
            return True
        if task.status != "pending" or not task.authorized or task.owner_blocked:
            memo[tid] = False
            return False
        if not _is_affordable(task.estimated_cost, budget_remaining):
            memo[tid] = False
            return False
        ok = all(is_reachable(dep) for dep in task.dependencies)
        memo[tid] = ok
        return ok

    return tuple(
        task for task in tasks if task.status == "pending" and is_reachable(task.task_id)
    )


def next_ready_task(
    tasks: Sequence[HorizonTask],
    *,
    budget_remaining: float | None = None,
) -> tuple[str, HorizonTask | None]:
    """Select the next immediately executable task and return (state, task_or_none)."""
    by_id = _index_tasks(tasks)
    _validate_acyclic(by_id)

    if all(task.status == "done" for task in tasks):
        return ("COMPLETE", None)

    deps_done = [
        task
        for task in tasks
        if task.status == "pending"
        and task.authorized
        and not task.owner_blocked
        and all(
            dep in by_id and by_id[dep].status == "done" for dep in task.dependencies
        )
    ]

    affordable = [
        task
        for task in deps_done
        if _is_affordable(task.estimated_cost, budget_remaining)
    ]
    if affordable:
        affordable.sort(key=lambda t: (-t.priority, t.task_id))
        return ("CONTINUE", affordable[0])

    if deps_done and budget_remaining is not None:
        return ("RESOURCES_EXHAUSTED", None)

    invalid_cost = [t for t in deps_done if not math.isfinite(t.estimated_cost) or t.estimated_cost < 0]
    if invalid_cost:
        raise ValueError(f"Invalid estimated_cost on ready task {invalid_cost[0].task_id!r}: {invalid_cost[0].estimated_cost!r}")

    return ("ALL_REMAINING_OWNER_BLOCKED", None)


def admit_task(
    tasks: Sequence[HorizonTask],
    new_task: HorizonTask,
) -> tuple[HorizonTask, ...]:
    """Admit a newly discovered task only if it is within active owner authority."""
    if not new_task.authorized:
        raise PermissionError(
            f"Task {new_task.task_id!r} exceeds active authority; defer to open_stack."
        )
    updated = tuple(tasks) + (new_task,)
    by_id = _index_tasks(updated)
    _validate_acyclic(by_id)
    return updated


def complete_task(
    tasks: Sequence[HorizonTask],
    task_id: str,
) -> tuple[HorizonTask, ...]:
    """Mark a task done after enforcing authority, dependency, and mandatory-gate checks."""
    by_id = _index_tasks(tasks)
    _validate_acyclic(by_id)
    if task_id not in by_id:
        raise KeyError(f"Unknown task_id: {task_id!r}")

    task = by_id[task_id]
    if not task.authorized:
        raise PermissionError(f"Task {task_id!r} is not authorized.")
    if task.owner_blocked:
        raise PermissionError(f"Task {task_id!r} is owner-blocked.")
    if task.requires_gate and not task.gate_passed:
        raise RuntimeError(f"Mandatory gate not passed for {task_id!r}.")
    unmet = [
        dep for dep in task.dependencies if dep not in by_id or by_id[dep].status != "done"
    ]
    if unmet:
        raise RuntimeError(f"Task {task_id!r} has unmet dependencies: {unmet}")

    return tuple(
        replace(item, status="done") if item.task_id == task_id else item
        for item in tasks
    )
