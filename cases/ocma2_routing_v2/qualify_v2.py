"""Independent model check of the new tasks, paid from the shared ledger. It spends money: only after owner approval.

The question put to the model is the sealed one (``cases/ocma2_routing/qualify_c5_sonnet.py``). The free checks
(``bank_check``) must pass first. The report keeps one verdict for each task, bound to the hash of that task: a task
changed later is asked again, an unchanged one is not, so a flagged task cannot be asked until it passes.

A reply names every model that took part in the call, with its tokens, and does not say which one answered. The answer
is attributed to the model that wrote most of the output. A helper model beside the requested one is recorded and
accepted; anything else halts the stage, and its verdicts are not kept (``_fault``).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from cases.ocma2_routing_v2 import MODELS_SERVED, _RecordingSubprocess, load_sealed, valid_cost
from cases.ocma2_routing_v2.bank_check import REPO_ROOT, check_bank, failed_oracles, load_bank
from cases.ocma2_routing_v2.design import DESIGN, canonical_sha256
from cases.ocma2_routing_v2.spending import Stage

REPORT_REL = "cases/ocma2_routing_v2/qualification_v2.json"
SEVERITIES = ("none", "minor", "material")

_base = load_sealed("qualify_c5_sonnet")
_base.subprocess = _RecordingSubprocess()


def unfinished(tasks: list[dict], report: dict) -> dict[str, list[str]]:
    """Tasks without a verdict on their present text, and tasks that the verdict rejects."""
    verdicts = report.get("per_task", {})
    current = {t["task_id"]: verdicts.get(t["task_id"], {}) for t in tasks
               if verdicts.get(t["task_id"], {}).get("task_sha256") == canonical_sha256(t)}
    return {
        "missing": [t["task_id"] for t in tasks if t["task_id"] not in current],
        "flagged": [i for i, v in current.items() if not v["oracle_satisfies_spec"] or v["severity"] == "material"],
    }


def _usable(verdict: object, asked: set[str]) -> bool:
    return (
        isinstance(verdict, dict) and verdict.get("task_id") in asked and verdict.get("severity") in SEVERITIES
        and isinstance(verdict.get("oracle_satisfies_spec"), bool) and isinstance(verdict.get("defects"), list)
    )


def ask_batch(batch: list[dict]) -> dict:
    """One call. A call that failed gives no verdicts and an unknown cost."""
    served: list[tuple[str, int | None]] = []
    token = MODELS_SERVED.set(served)
    budget = DESIGN["batch_ceiling_usd"] - DESIGN["overshoot_allowance_usd"]
    try:
        out = _base._qualify_batch(0, batch, DESIGN["qualification_model"], budget)
    except Exception as e:  # noqa: BLE001 - the call may have been paid for
        out = {"results": [], "cost_usd": None, "raw_error": type(e).__name__}
    finally:
        MODELS_SERVED.reset(token)
    ids = [t["task_id"] for t in batch]
    results = out["results"] if isinstance(out["results"], list) else []
    usable = [r for r in results if _usable(r, set(ids))]
    once = [r for r in usable if sum(o["task_id"] == r["task_id"] for o in usable) == 1]
    known = valid_cost(out["cost_usd"])
    return {
        "task_ids": ids,
        "cost_usd": out["cost_usd"] if known else DESIGN["batch_ceiling_usd"],
        "cost_unknown": not known,
        "models_served": sorted(served, key=lambda m: m[0]),
        "error": str(out.get("raw_error") or "")[:300],
        "verdicts": once,
    }


def _fault(batch: dict) -> str | None:
    """Unless the requested model wrote more than all others together, or was alone, the answer is not known to be its."""
    served = batch["models_served"]
    if not served and batch["cost_unknown"]:
        return None
    requested = [n for m, n in served if m.startswith(DESIGN["qualification_model"])]
    helpers = [n for m, n in served if not m.startswith(DESIGN["qualification_model"])]
    if requested and (not helpers or (None not in requested + helpers and sum(requested) > sum(helpers))):
        return None
    return f"model served: {served}"


def qualify(tasks: list[dict], out: Path) -> dict:
    """Ask about every task that has no verdict yet, as far as the stage cap allows."""
    report = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {"per_task": {}, "batches": []}
    by_id = {t["task_id"]: t for t in tasks}
    todo = [by_id[i] for i in unfinished(tasks, report)["missing"]]
    size = DESIGN["qualification_batch"]

    def record(batch: dict) -> None:
        for v in [] if _fault(batch) else batch["verdicts"]:  # another model's verdicts are not kept
            report["per_task"][v["task_id"]] = {
                "task_sha256": canonical_sha256(by_id[v["task_id"]]),
                **{k: v[k] for k in ("oracle_satisfies_spec", "severity", "defects")},
            }
        report["batches"].append({k: v for k, v in batch.items() if k != "verdicts"})
        write()

    def write() -> None:
        tmp = out.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, out)

    with Stage("qualification", out, ledger_id=report.get("ledger_id"), create=not report["batches"]) as stage:
        report.update(ledger_id=stage.ledger_id, model=DESIGN["qualification_model"])
        write()
        halted = stage.spend(
            [[todo[i:i + size]] for i in range(0, len(todo), size)], DESIGN["batch_ceiling_usd"],
            key=lambda b: f"{b[0]['task_id']}+{len(b) - 1}", call=ask_batch, record=record, fault=_fault,
            cost=lambda b: (b["cost_usd"], b["cost_unknown"]), workers=DESIGN["qualification_workers"],
        )
        report.update(charged_usd=round(stage.charged(), 6), halted=halted, **unfinished(tasks, report))
        write()
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spend", action="store_true", help="make the paid calls; without it only the free checks run")
    args = ap.parse_args(argv)
    bank = load_bank()
    problems = check_bank(bank)["problems"]
    problems = problems or [f"{i}: its own tests do not do their work" for i in failed_oracles(bank["tasks"])]
    if problems or not args.spend:
        print(json.dumps({"problems": problems}, indent=2))
        return 1 if problems else 0
    os.environ["DISABLE_AUTOUPDATER"] = "1"
    report = qualify(bank["tasks"], REPO_ROOT / REPORT_REL)
    print(json.dumps({k: report[k] for k in ("charged_usd", "halted", "missing", "flagged")}, indent=2))
    return 1 if report["missing"] or report["flagged"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
