"""Free checks of the new task bank: size, shape, and distance from every earlier bank. No model calls.

A task repeats another if they share an id or a prompt, or if one of two similarities (shared pieces over all pieces)
reaches its limit: three-word sequences of the prompts, or six-token sequences of the code with every name replaced.
Renaming does not lower the second. It is taken over all code, and over sources and tests alone where the two tasks
have enough of it in common. Two tasks with the same idea but other words and other code pass, so the report lists the
closest pairs for a reader.

The limits were set on the 291 earlier tasks. Prompts there stay below 0.18, except in one probe set whose prompts share
a paragraph. All seven pairs of code at or above 0.55 are one exercise in two banks (a slug function, an LRU cache, a
retry delay); no two tasks of the 108-task bank reach it.
"""
from __future__ import annotations

import argparse
import builtins
import importlib
import io
import json
import keyword
import re
import tokenize
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from cases.ocma2_routing_v2.design import DESIGN, canonical_sha256, tasks_per_cell

REPO_ROOT = Path(__file__).resolve().parents[2]
BANK_REL = "cases/ocma2_routing_v2/tasks_v2_confirmatory.json"
PROMPT_LIMIT = 0.25
CODE_LIMIT = 0.55
ENOUGH_SHARED = 50
FIELDS = ("task_id", "stratum", "regime", "prompt", "files", "reference_patch", "stealth_mutant", "frozen_tests",
          "planted_defects")

# Every place that holds benchmark tasks: JSON files, and (module, attribute) where a callable is called.
EARLIER_JSON = (
    "cases/ocma1_eval/tasks_pilot.json",
    "cases/ocma1_eval/tasks_pilot_v2.json",
    "cases/ocma1_eval/tasks_confirmatory.json",
    "cases/ocma2_routing/tasks_c5_confirmatory.json",
)
EARLIER_MODULES = (
    ("cases.ocma2_routing.sentinels_b1", "HELDOUT_CALIBRATION_TASKS"),
    ("cases.ocma2_routing.sentinels_c2", "FRESH_CALIBRATION_TASKS"),
    ("cases.ocma2_routing.sentinels_c2_confirm", "CONFIRM_CALIBRATION_TASKS"),
    ("cases.ocma3_escalation.bank_q24", "Q24_TASKS"),
    ("cases.ocma3_escalation.bank_q24_v2", "Q24_V2_TASKS"),
    ("cases.ocma3_escalation.bank_q24_v3", "Q24_V3_TASKS"),
    ("cases.ocma3_escalation.exp_c_historical", "CORPUS_SPECS"),
    ("cases.ocma3_escalation.probe_v4_mechanisms", "PROBE_TASKS"),
    ("cases.ocma3_escalation.probe_v5_real_scale", "build_probe_tasks"),
    ("cases.ocma3_escalation.probe_v6_falsify", "build_probe_tasks"),
)
_KEPT_NAMES = frozenset(keyword.kwlist) | frozenset(dir(builtins))


def earlier_tasks() -> list[tuple[str, dict]]:
    """Every task of every earlier bank with its origin. Raises if one of them cannot be read."""
    out = [
        (rel, t) for rel in EARLIER_JSON
        for t in json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))["tasks"]
    ]
    for name, attribute in EARLIER_MODULES:
        bank = getattr(importlib.import_module(name), attribute)
        out += [(name, t) for t in (bank() if callable(bank) else bank)]
    return out


def _sequences(items: list[str], n: int) -> frozenset:
    return frozenset(tuple(items[i:i + n]) for i in range(len(items) - n + 1))


def _tokens(source: str) -> list[str]:
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.NAME:
                out.append(tok.string if tok.string in _KEPT_NAMES else "NAME")
            elif tok.type == tokenize.STRING:
                out.append("STRING")
            elif tok.type in (tokenize.OP, tokenize.NUMBER):
                out.append(tok.string)
    except (tokenize.TokenError, SyntaxError):
        pass  # keep what was read before the fault
    return out


def _profile(task: dict) -> dict:
    def code(*fields: str) -> frozenset:
        return frozenset().union(*(
            _sequences(_tokens(src), 6)
            for f in fields for rel, src in (task.get(f) or {}).items() if rel.endswith(".py")
        ))

    words = re.findall(r"[a-z]+|\d+", task["prompt"].lower())
    source, tests = code("files", "reference_patch"), code("frozen_tests")
    return {
        "id": task["task_id"], "words": " ".join(words), "prompt": _sequences(words, 3),
        "source": source, "tests": tests, "code": source | tests,
    }


def _share(a: frozenset, b: frozenset, enough: int = 1) -> float:
    shared = len(a & b)
    return shared / (len(a) + len(b) - shared) if shared >= enough else 0.0


def similarity(a: dict, b: dict) -> tuple[float, float]:
    """(prompt, code) similarity of two profiles."""
    return _share(a["prompt"], b["prompt"]), max(
        _share(a["code"], b["code"]), *(_share(a[k], b[k], ENOUGH_SHARED) for k in ("source", "tests"))
    )


def overlaps(tasks: list[dict], earlier: list[tuple[str, dict]]) -> dict:
    """Repeats among ``tasks`` and between them and ``earlier``, and the closest pairs that are not repeats."""
    new = [_profile(t) for t in tasks]
    others = [(origin, _profile(t)) for origin, t in earlier]
    repeats, near = [], []
    for i, a in enumerate(new):
        for origin, b in [("this bank", p) for p in new[:i]] + others:
            prompt, code = similarity(a, b)
            pair = {"task": a["id"], "other": b["id"], "bank": origin, "prompt": round(prompt, 3), "code": round(code, 3)}
            if a["id"] == b["id"] or a["words"] == b["words"] or prompt >= PROMPT_LIMIT or code >= CODE_LIMIT:
                repeats.append(pair)
            else:
                near.append(pair)
    near.sort(key=lambda p: max(p["prompt"] / PROMPT_LIMIT, p["code"] / CODE_LIMIT), reverse=True)
    return {"earlier_tasks": len(others), "repeats": repeats, "closest": near[:20]}


# The regimes of the design in terms of (source modules, documents).
REGIME_SHAPES = {
    "simple": lambda modules, documents: modules == 1 and not documents,
    "coupled": lambda modules, documents: modules == 2 or (modules == 1 and documents > 0),
    "deep": lambda modules, documents: modules == 3,
}


def regime_fits(task: dict) -> bool:
    """Whether the files of the task are those of the regime it names. The router is not consulted."""
    files = [rel for rel in task["files"] if not rel.startswith("tests/") and Path(rel).name != "__init__.py"]
    modules = sum(rel.endswith(".py") for rel in files)
    shape = REGIME_SHAPES.get(task["regime"])
    return bool(shape and shape(modules, len(files) - modules))


def shape_problems(bank: dict) -> list[str]:
    """What makes the bank unfit for the design, apart from overlaps."""
    tasks = bank.get("tasks") or []
    out = []
    if len(tasks) != DESIGN["k_tasks"]:
        out.append(f"{len(tasks)} tasks, the design has {DESIGN['k_tasks']}")
    if bank.get("tasks_sha256") != canonical_sha256(tasks):
        out.append("tasks_sha256 does not match the tasks")
    for t in tasks:
        if missing := [f for f in FIELDS if not t.get(f)]:
            out.append(f"{t.get('task_id')}: no {missing}")
            continue
        if sorted(d["severity"] for d in t["planted_defects"]) != sorted(DESIGN["planted_defects"]):
            out.append(f"{t['task_id']}: planted defects are not one of each of {DESIGN['planted_defects']}")
        if not regime_fits(t):
            out.append(f"{t['task_id']}: its files are not of regime {t['regime']}")
    cells = Counter((t.get("stratum"), t.get("regime")) for t in tasks)
    if cells != {(s, r): tasks_per_cell() for s in DESIGN["strata"] for r in DESIGN["regimes"]}:
        out.append(f"not {tasks_per_cell()} task in each cell of the registered strata and regimes: {dict(cells)}")
    return out


def check_bank(bank: dict) -> dict:
    """The report that the seal needs: ``problems`` must be empty."""
    found = overlaps(bank.get("tasks") or [], earlier_tasks())
    problems = shape_problems(bank) + [f"repeats another task: {p}" for p in found["repeats"]]
    return {"problems": problems, **found}


def _not_routed(*args, **kwargs) -> dict:
    return {"selected_branch": None}


def oracle(task: dict) -> dict:
    """The sealed check of one task by its own tests. The sealed function also asks the router for a branch; here a
    stub answers, so the router never sees a new task. The sealed name is put back afterwards."""
    from cases.ocma2_routing import build_c5_bank as sealed

    router, sealed.select_initial_branch = sealed.select_initial_branch, _not_routed
    try:
        return sealed._qualify_one(task)
    finally:
        sealed.select_initial_branch = router


def failed_oracles(tasks: list[dict], workers: int = 8) -> list[str]:
    """Tasks whose own tests do not do their work: the baseline must fail the frozen tests, the reference pass them,
    the planted mutant pass the visible tests and fail on a critical defect. Runs pytest locally, no router and no arm."""
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return [r["task_id"] for r in pool.map(oracle, tasks) if not r["pass"]]


def load_bank(root: Path = REPO_ROOT) -> dict:
    path = root / BANK_REL
    if not path.is_file():
        raise FileNotFoundError(f"the new task bank does not exist yet: {BANK_REL}")
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--oracles", action="store_true", help="also run the tests of every task (about a minute each, 8 at once)")
    args = ap.parse_args(argv)
    bank = load_bank()
    res = check_bank(bank)
    if args.oracles:
        res["failed_oracles"] = failed_oracles(bank["tasks"])
    print(json.dumps(res, indent=2))
    return 1 if res["problems"] or res.get("failed_oracles") else 0


if __name__ == "__main__":
    raise SystemExit(main())
