"""Combined frozen OCMA-3 Q01-Q24 prequalification task bank."""
from __future__ import annotations

from cases.ocma3_escalation.q24_contract import CONTRACT_TASKS
from cases.ocma3_escalation.q24_numeric import NUMERIC_TASKS
from cases.ocma3_escalation.q24_stateful import STATEFUL_TASKS

Q24_TASKS: list[dict] = STATEFUL_TASKS + NUMERIC_TASKS + CONTRACT_TASKS
