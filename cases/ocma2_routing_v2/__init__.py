"""OCMA-2 routing harness v2: repairs beside the sealed package. Unsealed and never run (see README.md)."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

SEALED_DIR = Path(__file__).resolve().parents[1] / "ocma2_routing"


def load_sealed(name: str) -> ModuleType:
    """Execute a sealed module's source as a private copy whose names v2 may rebind.

    The ``cases.ocma2_routing`` module itself is left untouched.
    """
    spec = importlib.util.spec_from_file_location(f"{__name__}._sealed_{name}", SEALED_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def charge_timeout(res: dict, budget_usd: float) -> dict:
    """A timed-out call has unknown cost: charge the ceiling reserved for it and mark it."""
    if res.get("timed_out"):
        res["cost_usd"] = round(max(0.01, budget_usd), 4)
        res["cost_unknown"] = True
    return res
