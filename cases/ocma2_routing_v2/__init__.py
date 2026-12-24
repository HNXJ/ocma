"""OCMA-2 routing harness v2: repairs beside the sealed package. Never run (see README.md)."""
from __future__ import annotations

import importlib.util
import json
import math
import subprocess
from contextvars import ContextVar
from pathlib import Path
from types import ModuleType

SEALED_DIR = Path(__file__).resolve().parents[1] / "ocma2_routing"

# Set by the runner for one trial: collects the model names that each claude reply reports.
MODELS_SERVED: ContextVar[list[str] | None] = ContextVar("ocma2_models_served", default=None)
NOT_REPORTED = "(not reported)"


class _RecordingSubprocess:
    """The subprocess module, except that ``run`` notes which models a claude reply says it used.

    The sealed step functions read that reply and drop the names.
    """

    def __getattr__(self, name: str):
        return getattr(subprocess, name)

    @staticmethod
    def run(cmd, *args, **kwargs):
        proc = subprocess.run(cmd, *args, **kwargs)
        served = MODELS_SERVED.get()
        if served is not None and cmd[0] == "claude":
            for line in proc.stdout.splitlines():
                try:
                    reply = json.loads(line)
                    usage, cost = reply.get("modelUsage"), reply.get("total_cost_usd")
                except (ValueError, AttributeError):
                    continue
                if isinstance(usage, dict) and usage:
                    served.extend(usage)
                elif cost:  # a paid answer that does not say which model gave it
                    served.append(NOT_REPORTED)
        return proc


def load_sealed(name: str) -> ModuleType:
    """Execute a sealed module's source as a private copy whose names v2 may rebind.

    The ``cases.ocma2_routing`` module itself is left untouched.
    """
    spec = importlib.util.spec_from_file_location(f"{__name__}._sealed_{name}", SEALED_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def valid_cost(cost: object) -> bool:
    """A cost the program can have reported truthfully: a finite positive number. Anything else is unknown."""
    return isinstance(cost, (int, float)) and not isinstance(cost, bool) and math.isfinite(cost) and cost > 0


def charge_unknown(res: dict, budget_usd: float) -> dict:
    """Charge a call of unknown cost the ceiling reserved for it, and mark it.

    That is a call that timed out, or one whose cost is missing, zero, negative or not finite, whether or not it
    reports tokens. One that reports neither cost nor tokens (its output had no usable JSON) also counts as failed
    and, like a timeout, as having used up its budget.
    """
    unknown = res["timed_out"] or not valid_cost(res["cost_usd"])
    if unknown and not res["timed_out"] and not res["tokens_total"]:
        res["ok"] = False
        res["budget_exhausted"] = True
    if unknown:
        res["cost_usd"] = round(max(0.01, budget_usd), 4)
        res["cost_unknown"] = True
    return res
