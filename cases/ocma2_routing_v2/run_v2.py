"""Runner of the OCMA-2 v2 run (see PREREGISTRATION.md). It spends money: no run before the owner approves it.

It refuses to start unless the seal verifies, the manifest is the one in the seal commit, the environment is the
sealed one, and the spending ledger is the one the tasks were checked with. ``--dry-run`` makes these checks and prints
what is pending, without a model call. The run also needs the folder of a trial run under the same seal that went well.

The run goes through the tasks in blocks: all arms and repetitions of one task. The order of the blocks is random and
fixed by the seal. A block starts only if all its trials fit under the cap at their ceiling, and is then finished.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from cases.ocma2_routing.sentinels_c2 import FRESH_CALIBRATION_TASKS
from cases.ocma2_routing_v2 import MODELS_SERVED, load_sealed, router, valid_cost
from cases.ocma2_routing_v2.bank_check import load_bank
from cases.ocma2_routing_v2.build_v2_seal import MANIFEST_REL, REPO_ROOT, environment, sha256, verify
from cases.ocma2_routing_v2.design import DESIGN, block_order, block_trials
from cases.ocma2_routing_v2.spending import Stage

# Calibration tasks, not in the bank: one with a single source module, two with two.
TRIAL_TASK_IDS = ("V01_bugfix_clamp_nan", "V06_bugfix_topo_cycle", "V04_bugfix_rate_window")


class _NeutralTempfile:
    """The tempfile module, except that a folder name does not carry the prefix that names task, arm and repetition."""

    def __getattr__(self, name: str):
        return getattr(tempfile, name)

    @staticmethod
    def TemporaryDirectory(prefix: str = "", dir: str | None = None):  # noqa: A002, N802 - the sealed code's call
        return tempfile.TemporaryDirectory(prefix="w_", dir=dir)


_base = load_sealed("run_b6_confirmatory")
_base.execute_comparator = router.execute_comparator
_base._git_diff_text = router._git_diff
_base.tempfile = _NeutralTempfile()


def _unsealed_modules(root: Path, files: dict) -> list[str]:
    """Modules already loaded from ``root`` that the manifest does not list."""
    root = root.resolve()
    loaded = {Path(f).resolve() for m in list(sys.modules.values()) if isinstance(f := getattr(m, "__file__", None), str)}
    return sorted(r for p in loaded if p.is_relative_to(root) and (r := p.relative_to(root).as_posix()) not in files)


def run_stamp(seal_commit: str, stage: str, root: Path = REPO_ROOT) -> dict:
    """What every receipt of this run must carry; raises if the package is not the sealed one."""
    seal = verify(root)
    if not seal["verified"]:
        raise RuntimeError(f"seal does not verify: {seal}")
    committed = subprocess.run(
        ["git", "-C", str(root), "show", f"{seal_commit}:{MANIFEST_REL}"], capture_output=True, check=False
    )
    if committed.returncode or committed.stdout != (root / MANIFEST_REL).read_bytes():
        raise RuntimeError(f"the manifest is not the one in commit {seal_commit}")
    manifest = json.loads((root / MANIFEST_REL).read_text(encoding="utf-8"))
    if os.environ.get("PYTHONPATH"):
        raise RuntimeError("PYTHONPATH is set: code outside the seal could be imported")
    if unsealed := _unsealed_modules(root, manifest["files"]):
        raise RuntimeError(f"code outside the seal is loaded: {unsealed}")
    if (env := environment()) != manifest["environment"]:
        raise RuntimeError(f"environment {env} differs from the sealed {manifest['environment']}")
    return {
        "sealed_sha": seal_commit,
        "manifest_sha256": sha256(root / MANIFEST_REL),
        "environment": env,
        "model_requested": DESIGN["model"],
        "ledger_id": manifest["ledger_id"],
        "stage": stage,
    }


def _failed_receipt(task: dict, arm: str, seed: int, error: Exception) -> dict:
    """A trial that raised: not passed, every planted defect escaped, cost unknown."""
    by_sev = {s: 0 for s in ("S1_critical", "S2_major", "S3_minor")}
    for d in task["planted_defects"]:
        by_sev[d["severity"]] += 1
    return {
        "task_id": task["task_id"], "stratum": task["stratum"], "regime": task["regime"], "arm": arm, "seed": seed,
        "l1_l2_pass": False, "local_pytest_ok": False,
        "escaped_defect_ids": [d["id"] for d in task["planted_defects"]],
        "escaped_by_sev": by_sev, "total_by_sev": dict(by_sev),
        "cost_ledger": router._base._zero_cost_ledger(), "cost_usd": 0.0, "route_info": None,
        "escalations_used": 0, "max_escalations": 1, "budget_exhausted": True,
        "w8_validation": None, "repair_triggers": None, "wall_s": 0.0,
        "timestamp_utc": _base._utc_now(), "git_diff": "",
        "error": f"{type(error).__name__}: {error}".replace(str(Path.home()), "~")[:500],
    }


def _charge_ceiling(rec: dict) -> None:
    """If any part of the trial's cost is unknown, raise its cost to the trial ceiling and book the rest as unknown."""
    ledger = rec["cost_ledger"]
    total = rec["cost_usd"] if valid_cost(rec["cost_usd"]) else 0.0
    unknown = ledger.get("cost_unknown_usd", 0.0) if total else 0.0
    if unknown or not total:
        charged = max(total, DESIGN["trial_ceiling_usd"])
        ledger["cost_unknown_usd"] = round(unknown + charged - total, 8)
        ledger["total_cost_usd"] = rec["cost_usd"] = charged


def run_trial(task: dict, arm: str, seed: int, stamp: dict) -> dict:
    """One trial. The CLI may go past its budget by part of a turn, so it gets the ceiling less an allowance."""
    served: list[tuple[str, int | None]] = []
    token = MODELS_SERVED.set(served)
    try:
        rec = _base.run_single_trial(
            task, arm, seed, max_budget_usd=DESIGN["trial_ceiling_usd"] - DESIGN["overshoot_allowance_usd"]
        )
    except Exception as e:  # noqa: BLE001 - a lost trial would be a silent selection
        rec = _failed_receipt(task, arm, seed, e)
    finally:
        MODELS_SERVED.reset(token)
    _charge_ceiling(rec)
    return {**rec, **stamp, "models_served": sorted({model for model, _ in served})}


def model_fault(rec: dict) -> str | None:
    """Another model, or none named although every call reported its cost.

    Stricter than the check of the tasks: here the model is what the arms have in common, so no helper is accepted.
    """
    served = rec["models_served"]
    unknown = rec["cost_ledger"].get("cost_unknown_usd", 0.0) > 0
    if (not served and not unknown) or any(not m.startswith(rec["model_requested"]) for m in served):
        return f"model served: {served}"
    return None


def _split_receipts(out_dir: Path) -> tuple[list[dict], bytes]:
    """The receipts, and what a process that died while writing left of its last one (empty if nothing).

    Only a last line without its line end can be such a rest; any other unreadable line raises.
    """
    path = out_dir / "receipts.jsonl"
    whole, end, last = (path.read_bytes() if path.is_file() else b"").rpartition(b"\n")
    receipts = [json.loads(ln) for ln in (whole + end).splitlines() if ln.strip()]
    try:
        return receipts + ([json.loads(last)] if last.strip() else []), b""
    except ValueError:
        return receipts, last


def read_receipts(out_dir: Path) -> list[dict]:
    """Every complete receipt. The trial of a truncated one counts as interrupted: it has no receipt."""
    return _split_receipts(out_dir)[0]


def _mend_receipts(out_dir: Path) -> None:
    """End the file with a whole line, so that the next receipt starts its own. A truncated one is moved aside."""
    path = out_dir / "receipts.jsonl"
    data = path.read_bytes() if path.is_file() else b""
    if not data or data.endswith(b"\n"):
        return
    if rest := _split_receipts(out_dir)[1]:
        with (out_dir / "receipts_truncated.txt").open("ab") as fh:
            fh.write(rest + b"\n")
        os.truncate(path, len(data) - len(rest))
    else:
        with path.open("ab") as fh:
            fh.write(b"\n")


def run_blocks(tasks: list[dict], tasks_sha256: str) -> list[list[tuple[dict, str, int]]]:
    """The run: one block for each task, in the sealed random order."""
    by_id = {t["task_id"]: t for t in tasks}
    return [[(by_id[i], arm, seed) for arm, seed in block_trials(i, tasks_sha256)]
            for i in block_order(list(by_id), tasks_sha256)]


def trial_blocks() -> list[list[tuple[dict, str, int]]]:
    """The trial run: calibration tasks, every arm once. Its cap is too small for whole blocks, so each stands alone."""
    by_id = {t["task_id"]: t for t in FRESH_CALIBRATION_TASKS}
    return [[(by_id[i], arm, DESIGN["seeds"][0])] for i in TRIAL_TASK_IDS for arm in DESIGN["arms"]]


def trial_problems(receipts: list[dict], stamp: dict) -> list[str]:
    """Why these receipts of a trial run do not allow the run that ``stamp`` describes."""
    wanted = {(b[0][0]["task_id"], b[0][1], b[0][2]) for b in trial_blocks()}
    out = []
    if absent := wanted - {(r["task_id"], r["arm"], r["seed"]) for r in receipts}:
        out.append(f"{len(absent)} of {len(wanted)} trials have no receipt")
    for r in receipts:
        name = f"{r['task_id']}/{r['arm']}"
        if {k: r.get(k) for k in stamp} != {**stamp, "stage": "trial"}:
            out.append(f"{name}: of another seal, environment, ledger or stage")
        elif fault := model_fault(r):
            out.append(f"{name}: {fault}")
        if r["cost_ledger"].get("cost_unknown_usd", 0.0) > 0:
            out.append(f"{name}: unknown cost")
        if r["cost_usd"] > DESIGN["trial_ceiling_usd"]:
            out.append(f"{name}: above its ceiling")
    return out


def run_campaign(
    out_dir: Path, blocks: list[list[tuple[dict, str, int]]], stamp: dict, dry_run: bool = False
) -> dict:
    """Run or resume one stage. Trials without a receipt are run; those a dead process left are charged and rerun."""
    total = sum(map(len, blocks))

    def record(rec: dict) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        with (out_dir / "receipts.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            os.fsync(fh.fileno())  # on disk before the ledger settles the trial
        receipts.append(rec)
        if len(receipts) % 20 == 0:
            print(f"PROGRESS {len(receipts)}/{total} charged={stage.charged():.4f}", flush=True)

    with Stage(stamp["stage"], out_dir, ledger_id=stamp["ledger_id"]) as stage:  # from here on no other runner writes
        if (out_dir / "analysis.json").exists():
            raise RuntimeError("this run has been analyzed: more trials after seeing the result would bias it")
        receipts = read_receipts(out_dir)
        if any({k: r.get(k) for k in stamp} != stamp for r in receipts):
            raise RuntimeError("the folder holds receipts of another seal, environment or stage")
        if faults := [f for r in receipts if (f := model_fault(r))]:
            raise RuntimeError(f"this run is over: {faults[0]}. The analyzer refuses it, so more trials would be paid for nothing")
        done = {(r["task_id"], r["arm"], int(r["seed"])) for r in receipts}
        pending = [[t for t in block if (t[0]["task_id"], t[1], t[2]) not in done] for block in blocks]
        summary = {**stamp, "total_expected": total, "interrupted_trials": stage.interrupted}
        if not dry_run:
            _mend_receipts(out_dir)
            summary["halted"] = stage.spend(
                [b for b in pending if b], DESIGN["trial_ceiling_usd"],
                key=lambda t: f"{t[0]['task_id']}/{t[1]}/{t[2]}", call=lambda t: run_trial(*t, stamp),
                cost=lambda r: (r["cost_usd"], r["cost_ledger"].get("cost_unknown_usd", 0.0) > 0),
                record=record, fault=model_fault, workers=DESIGN["workers"],
                before=lambda: None if environment() == stamp["environment"] else "environment changed",
            )
        summary.update(completed_count=len(receipts), charged_usd=round(stage.charged(), 6), free_usd=round(stage.free(), 6))
    if dry_run:
        return {**summary, "pending": total - len(receipts), "dry_run": True}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "exec_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seal-commit", required=True, help="full id of the commit that holds the reviewed manifest")
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--stage", required=True, choices=("trial", "run"))
    ap.add_argument("--trial-dir", type=Path, help="folder of the trial run under this seal; needed for the run")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.stage == "run" and args.trial_dir is None:
        ap.error("--stage run needs --trial-dir")
    os.environ["DISABLE_AUTOUPDATER"] = "1"  # the CLI version is part of the seal
    stamp = run_stamp(args.seal_commit, args.stage)
    if args.stage == "trial":
        blocks = trial_blocks()
    else:
        if problems := trial_problems(read_receipts(args.trial_dir), stamp):
            raise RuntimeError(f"the trial run does not allow the run: {problems}")
        bank = load_bank()
        blocks = run_blocks(bank["tasks"], bank["tasks_sha256"])
    res = run_campaign(args.out_dir, blocks, stamp, dry_run=args.dry_run)
    print(json.dumps(res, indent=2))
    return 0 if args.dry_run or res["completed_count"] == res["total_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
