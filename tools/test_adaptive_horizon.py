"""Tests for adaptive execution horizon scheduling and safety guards."""

from __future__ import annotations

import pytest

from tools.adaptive_horizon import (
    HorizonTask,
    admit_task,
    complete_task,
    next_ready_task,
    reachable_horizon,
)


def test_dependency_ordering_and_cycle_rejection() -> None:
    t1 = HorizonTask(task_id="t1", title="First", priority=1, gate_passed=True)
    t2 = HorizonTask(
        task_id="t2", title="Second", dependencies=("t1",), priority=10, gate_passed=True
    )
    horizon = reachable_horizon([t2, t1])
    assert [t.task_id for t in horizon] == ["t2", "t1"]

    state, ready = next_ready_task([t2, t1])
    assert state == "CONTINUE"
    assert ready is not None and ready.task_id == "t1"

    updated = complete_task([t2, t1], "t1")
    state2, ready2 = next_ready_task(updated)
    assert state2 == "CONTINUE"
    assert ready2 is not None and ready2.task_id == "t2"

    c1 = HorizonTask(task_id="c1", title="Cycle 1", dependencies=("c2",))
    c2 = HorizonTask(task_id="c2", title="Cycle 2", dependencies=("c1",))
    with pytest.raises(ValueError, match="cycle"):
        reachable_horizon([c1, c2])


def test_blocked_branch_bypass_selects_independent_ready_work() -> None:
    blocked = HorizonTask(
        task_id="b1", title="Needs owner", owner_blocked=True, priority=100
    )
    downstream = HorizonTask(
        task_id="b2", title="Blocked child", dependencies=("b1",), priority=90
    )
    ready_other = HorizonTask(
        task_id="r1", title="Independent ready", priority=5, gate_passed=True
    )

    horizon = reachable_horizon([blocked, downstream, ready_other])
    assert [t.task_id for t in horizon] == ["r1"]

    state, ready = next_ready_task([blocked, downstream, ready_other])
    assert state == "CONTINUE"
    assert ready is not None and ready.task_id == "r1"


def test_authorized_vs_unauthorized_task_admission() -> None:
    base = [HorizonTask(task_id="t1", title="Base", gate_passed=True)]
    allowed = HorizonTask(
        task_id="t2", title="In-scope subtask", dependencies=("t1",), authorized=True
    )
    admitted = admit_task(base, allowed)
    assert [t.task_id for t in admitted] == ["t1", "t2"]

    forbidden = HorizonTask(
        task_id="t3", title="Push main unasked", authorized=False
    )
    with pytest.raises(PermissionError, match="authority"):
        admit_task(admitted, forbidden)


def test_mandatory_gate_refusal_before_completion() -> None:
    t1 = HorizonTask(task_id="t1", title="Unverified", requires_gate=True, gate_passed=False)
    with pytest.raises(RuntimeError, match="Mandatory gate"):
        complete_task([t1], "t1")


def test_terminal_conditions_complete_owner_blocked_and_resources_exhausted() -> None:
    done = HorizonTask(task_id="t1", title="Done", status="done", gate_passed=True)
    state, task = next_ready_task([done])
    assert (state, task) == ("COMPLETE", None)

    owner_blocked = HorizonTask(task_id="t2", title="Owner decision", owner_blocked=True)
    state, task = next_ready_task([done, owner_blocked])
    assert (state, task) == ("ALL_REMAINING_OWNER_BLOCKED", None)

    expensive = HorizonTask(
        task_id="t3", title="Expensive run", estimated_cost=10.0, gate_passed=True
    )
    state, task = next_ready_task([done, expensive], budget_remaining=2.0)
    assert (state, task) == ("RESOURCES_EXHAUSTED", None)


def test_nonfinite_cost_or_budget_fails_closed() -> None:
    nan_task = HorizonTask(task_id="t1", title="NaN cost", estimated_cost=float("nan"))
    assert reachable_horizon([nan_task], budget_remaining=5.0) == ()
    assert next_ready_task([nan_task], budget_remaining=5.0) == ("RESOURCES_EXHAUSTED", None)

    ok_task = HorizonTask(task_id="t2", title="Valid cost", estimated_cost=1.0)
    assert reachable_horizon([ok_task], budget_remaining=float("nan")) == ()
    assert next_ready_task([ok_task], budget_remaining=float("nan")) == ("RESOURCES_EXHAUSTED", None)


def test_long_dependency_chain_is_scheduled() -> None:
    tasks = [HorizonTask(f"t{i}", "", dependencies=(f"t{i + 1}",) if i < 2999 else ()) for i in range(3000)]
    state, task = next_ready_task(tasks)  # deeper than the interpreter's recursion limit
    assert (state, task.task_id) == ("CONTINUE", "t2999")
    assert reachable_horizon(tasks) == tuple(tasks)
