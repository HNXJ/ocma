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


@pytest.mark.parametrize("decide", [next_ready_task, reachable_horizon])
@pytest.mark.parametrize("fields, match", [
    ({"estimated_cost": float("nan")}, "estimated_cost"),
    ({"estimated_cost": float("inf")}, "estimated_cost"),
    ({"estimated_cost": -1.0}, "estimated_cost"),
    ({"priority": float("nan")}, "priority"),
    ({"dependencies": ("tpyo",)}, "unknown task.*tpyo"),
    ({"status": "Done"}, "status 'Done'"),
    ({"status": "failed"}, "status 'failed'"),
    ({"status": "done", "requires_gate": True, "gate_passed": False}, "without its mandatory gate"),
])
def test_a_task_that_cannot_be_judged_is_refused_with_or_without_a_budget(decide, fields, match) -> None:
    tasks = [HorizonTask(task_id="ok", title="Ready"), HorizonTask(task_id="bad", title="Malformed", **fields)]
    for budget in (None, 5.0):
        with pytest.raises(ValueError, match=match):
            decide(tasks, budget_remaining=budget)


def test_a_budget_may_be_unlimited_but_not_unknown() -> None:
    task = HorizonTask(task_id="t", title="Valid cost", estimated_cost=1.0)
    assert next_ready_task([task], budget_remaining=float("inf")) == ("CONTINUE", task)
    blocked = HorizonTask(task_id="t", title="Blocked", owner_blocked=True)
    for decide in (next_ready_task, reachable_horizon):
        for tasks in ([task], [blocked], []):
            with pytest.raises(ValueError, match="budget_remaining"):
                decide(tasks, budget_remaining=float("nan"))


def test_admission_cannot_bring_in_a_task_that_skipped_its_gate() -> None:
    skipped = HorizonTask(task_id="t2", title="Claimed done", status="done")
    with pytest.raises(ValueError, match="without its mandatory gate"):
        admit_task([HorizonTask(task_id="t1", title="Base")], skipped)


def test_long_dependency_chain_is_scheduled() -> None:
    tasks = [HorizonTask(f"t{i}", "", dependencies=(f"t{i + 1}",) if i < 2999 else ()) for i in range(3000)]
    state, task = next_ready_task(tasks)  # deeper than the interpreter's recursion limit
    assert (state, task.task_id) == ("CONTINUE", "t2999")
    assert reachable_horizon(tasks) == tuple(tasks)
