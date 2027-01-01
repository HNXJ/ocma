"""Adaptive execution horizon scheduler with authority, gate, and cycle guards."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from graphlib import CycleError, TopologicalSorter
from typing import Sequence

TERMINAL_STATES = (
    "CONTINUE",
    "COMPLETE",
    "ALL_REMAINING_OWNER_BLOCKED",
    "WAITING",
    "RESOURCES_EXHAUSTED",
    "NO_POSITIVE_VALUE_ACTION",
)
STATUSES = ("pending", "done")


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
    """Map id to task, dependencies first. Raise ValueError on a task or graph that no state could describe truly:
    reporting such a task as blocked, unaffordable or done would tell the agent to stop, or to skip a gate."""
    by_id: dict[str, HorizonTask] = {}
    for task in tasks:
        if task.task_id in by_id:
            raise ValueError(f"Duplicate task_id: {task.task_id!r}")
        by_id[task.task_id] = task
    for task in tasks:
        name = f"Task {task.task_id!r}"
        if unknown := [dep for dep in task.dependencies if dep not in by_id]:
            raise ValueError(f"{name} depends on unknown task(s) {unknown}")
        if task.status not in STATUSES:
            raise ValueError(f"{name} has status {task.status!r}, not one of {STATUSES}")
        if task.status == "done" and task.requires_gate and not task.gate_passed:
            raise ValueError(f"{name} is done without its mandatory gate")
        if not 0 <= task.estimated_cost < math.inf:
            raise ValueError(f"{name} has invalid estimated_cost {task.estimated_cost!r}")
        if math.isnan(task.priority):
            raise ValueError(f"{name} has no comparable priority")
    try:
        order = TopologicalSorter({tid: task.dependencies for tid, task in by_id.items()}).static_order()
        return {tid: by_id[tid] for tid in order}
    except CycleError as exc:
        raise ValueError(f"Dependency cycle detected at {exc.args[1][0]!r}") from None


def _is_affordable(estimated_cost: float, budget_remaining: float | None) -> bool:
    """No budget means no limit; a spent budget pays for nothing, not even a free task."""
    return budget_remaining is None or (budget_remaining > 0 and estimated_cost <= budget_remaining)


def _check_budget(budget_remaining: float | None) -> None:
    if budget_remaining is not None and math.isnan(budget_remaining):
        raise ValueError("budget_remaining is NaN")


def reachable_horizon(
    tasks: Sequence[HorizonTask],
    *,
    budget_remaining: float | None = None,
) -> tuple[HorizonTask, ...]:
    """Return all pending tasks reachable under current authority, dependencies, and budget.

    Each task's cost is held against the whole remaining budget on its own, not cumulatively.
    """
    _check_budget(budget_remaining)
    by_id = _index_tasks(tasks)
    reachable: dict[str, bool] = {}
    for tid, task in by_id.items():
        reachable[tid] = task.status == "done" or (
            task.authorized
            and not task.owner_blocked
            and _is_affordable(task.estimated_cost, budget_remaining)
            and all(reachable[dep] for dep in task.dependencies)
        )
    return tuple(task for task in tasks if task.status == "pending" and reachable[task.task_id])


def next_ready_task(
    tasks: Sequence[HorizonTask],
    *,
    budget_remaining: float | None = None,
) -> tuple[str, HorizonTask | None]:
    """Select the next immediately executable task and return (state, task_or_none)."""
    _check_budget(budget_remaining)
    by_id = _index_tasks(tasks)
    if all(task.status == "done" for task in tasks):
        return ("COMPLETE", None)

    ready = [
        task
        for task in tasks
        if task.status == "pending"
        and task.authorized
        and not task.owner_blocked
        and all(by_id[dep].status == "done" for dep in task.dependencies)
    ]
    affordable = [task for task in ready if _is_affordable(task.estimated_cost, budget_remaining)]
    if affordable:
        return ("CONTINUE", min(affordable, key=lambda t: (-t.priority, t.task_id)))
    return ("RESOURCES_EXHAUSTED" if ready else "ALL_REMAINING_OWNER_BLOCKED", None)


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
    _index_tasks(updated)
    return updated


def complete_task(
    tasks: Sequence[HorizonTask],
    task_id: str,
) -> tuple[HorizonTask, ...]:
    """Mark a task done after enforcing authority, dependency, and mandatory-gate checks."""
    by_id = _index_tasks(tasks)
    if task_id not in by_id:
        raise KeyError(f"Unknown task_id: {task_id!r}")

    task = by_id[task_id]
    if not task.authorized:
        raise PermissionError(f"Task {task_id!r} is not authorized.")
    if task.owner_blocked:
        raise PermissionError(f"Task {task_id!r} is owner-blocked.")
    if task.requires_gate and not task.gate_passed:
        raise RuntimeError(f"Mandatory gate not passed for {task_id!r}.")
    unmet = [dep for dep in task.dependencies if by_id[dep].status != "done"]
    if unmet:
        raise RuntimeError(f"Task {task_id!r} has unmet dependencies: {unmet}")

    return tuple(
        replace(item, status="done") if item.task_id == task_id else item
        for item in tasks
    )
