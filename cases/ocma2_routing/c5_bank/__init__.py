"""C5 confirmatory task bank (108 disjoint tasks: T001-T108) for OCMA-2 Option B."""
from __future__ import annotations

from cases.ocma2_routing.c5_bank.bugfix_36 import BUGFIX_36_TASKS
from cases.ocma2_routing.c5_bank.drift_36 import DRIFT_36_TASKS
from cases.ocma2_routing.c5_bank.invariant_36 import INVARIANT_36_TASKS


def build_all_c5_tasks() -> list[dict]:
    """Return all 108 C5 confirmatory tasks ordered T001-T108."""
    return [*BUGFIX_36_TASKS, *DRIFT_36_TASKS, *INVARIANT_36_TASKS]
