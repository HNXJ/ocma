"""Fail-closed persistent expenditure controller for bounded agentic runs.

Prevents budget overruns across retries, non-JSON preambles, process crashes /
server restarts, and concurrent workers by enforcing reservation-before-dispatch
against an fsync-persisted JSONL ledger serialized via POSIX flock.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import math
import os
import time
import uuid
from pathlib import Path
from typing import Any, Iterator

_EPS = 1e-9
_VALID_EVENT_TYPES = frozenset({"init", "reserve", "settle", "reconcile", "denied"})


class ExpenditureGuardError(RuntimeError):
    """Base error for fail-closed expenditure control."""


class BudgetExhaustedError(ExpenditureGuardError):
    """Raised before dispatch when reserving a call would exceed authorized_cap."""


class LedgerIntegrityError(ExpenditureGuardError):
    """Raised when the expenditure ledger is corrupt, tampered, or inconsistent."""


def _validate_positive_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{name} must be numeric, got {type(val).__name__}")
    fval = float(val)
    if not math.isfinite(fval) or fval <= 0.0:
        raise ValueError(f"{name} must be finite and > 0, got {val!r}")
    return fval


def _validate_nonneg_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{name} must be numeric, got {type(val).__name__}")
    fval = float(val)
    if not math.isfinite(fval) or fval < 0.0:
        raise ValueError(f"{name} must be finite and >= 0, got {val!r}")
    return fval


class ExpenditureGuard:
    """Fail-closed reservation-before-dispatch expenditure controller."""

    def __init__(
        self,
        ledger_path: Path | str,
        authorized_cap: float,
        unit: str = "credits",
        run_id: str | None = None,
    ) -> None:
        self.ledger_path = Path(ledger_path)
        self.lock_path = self.ledger_path.with_suffix(self.ledger_path.suffix + ".lock")
        self.authorized_cap = _validate_positive_finite(authorized_cap, "authorized_cap")
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError("unit must be a non-empty string")
        self.unit = unit.strip()
        self.run_id = run_id or f"run-{uuid.uuid4().hex[:12]}"

        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with self._exclusive_lock():
            if not self.ledger_path.exists() or self.ledger_path.stat().st_size == 0:
                self._append_locked(
                    {
                        "type": "init",
                        "ts": time.time(),
                        "pid": os.getpid(),
                        "run_id": self.run_id,
                        "authorized_cap": self.authorized_cap,
                        "unit": self.unit,
                    }
                )
            else:
                state = self._replay_locked()
                if state["authorized_cap"] is None:
                    raise LedgerIntegrityError("Existing ledger missing immutable init header")
                if abs(state["authorized_cap"] - self.authorized_cap) > _EPS:
                    raise LedgerIntegrityError(
                        f"Ledger cap mismatch: ledger locked at {state['authorized_cap']}, "
                        f"requested {self.authorized_cap} (cannot alter cap on existing ledger)"
                    )
                if state["unit"] != self.unit:
                    raise LedgerIntegrityError(
                        f"Ledger unit mismatch: ledger locked at {state['unit']!r}, requested {self.unit!r}"
                    )

    @contextlib.contextmanager
    def _exclusive_lock(self) -> Iterator[None]:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)

    def _append_locked(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
        fd = os.open(str(self.ledger_path), os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
        try:
            os.write(fd, line.encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)

    def _replay_locked(self) -> dict[str, Any]:
        if not self.ledger_path.exists():
            raise LedgerIntegrityError(f"Ledger missing: {self.ledger_path}")
        raw = self.ledger_path.read_text(encoding="utf-8")
        lines = raw.splitlines()
        if not lines:
            raise LedgerIntegrityError("Ledger is empty (expected init header)")

        authorized_cap: float | None = None
        unit: str | None = None
        in_flight: dict[str, dict[str, Any]] = {}
        settled: dict[str, dict[str, Any]] = {}
        committed_billed = 0.0
        total_reserved_events = 0
        total_settled_events = 0
        total_denied_events = 0
        retry_events = 0
        preamble_or_error_events = 0

        for idx, line in enumerate(lines, start=1):
            if not line.strip():
                raise LedgerIntegrityError(f"Blank/corrupt line at ledger line {idx}")
            try:
                ev = json.loads(line)
            except Exception as exc:
                raise LedgerIntegrityError(f"Unparseable JSON at ledger line {idx}: {exc}") from exc
            if not isinstance(ev, dict):
                raise LedgerIntegrityError(f"Non-object record at ledger line {idx}")
            ev_type = ev.get("type")
            if ev_type not in _VALID_EVENT_TYPES:
                raise LedgerIntegrityError(f"Unknown event type {ev_type!r} at ledger line {idx}")

            if ev_type == "init":
                if idx != 1 or authorized_cap is not None:
                    raise LedgerIntegrityError(f"Duplicate or misplaced init at line {idx}")
                try:
                    authorized_cap = _validate_positive_finite(ev["authorized_cap"], "authorized_cap")
                except Exception as exc:
                    raise LedgerIntegrityError(f"Invalid init cap at line {idx}: {exc}") from exc
                unit = ev.get("unit")
                if not isinstance(unit, str) or not unit:
                    raise LedgerIntegrityError(f"Invalid init unit at line {idx}")

            elif ev_type == "reserve":
                rid = ev.get("reservation_id")
                if not isinstance(rid, str) or not rid or rid in in_flight or rid in settled:
                    raise LedgerIntegrityError(f"Invalid or duplicate reservation_id {rid!r} at line {idx}")
                try:
                    units = _validate_positive_finite(ev["reserved_units"], "reserved_units")
                except Exception as exc:
                    raise LedgerIntegrityError(f"Invalid reserved_units at line {idx}: {exc}") from exc
                in_flight[rid] = {"reserved_units": units, "kind": ev.get("kind", "primary"), "call_key": ev.get("call_key")}
                total_reserved_events += 1
                if ev.get("kind") == "retry":
                    retry_events += 1

            elif ev_type in ("settle", "reconcile"):
                rid = ev.get("reservation_id")
                if not isinstance(rid, str) or rid not in in_flight:
                    raise LedgerIntegrityError(f"Settle/reconcile for unknown or already-settled {rid!r} at line {idx}")
                try:
                    billed = _validate_nonneg_finite(ev["billed_units"], "billed_units")
                except Exception as exc:
                    raise LedgerIntegrityError(f"Invalid billed_units at line {idx}: {exc}") from exc
                res_info = in_flight.pop(rid)
                settled[rid] = {"billed_units": billed, "outcome": ev.get("outcome", "ok"), **res_info}
                committed_billed += billed
                total_settled_events += 1
                if ev.get("outcome") not in ("ok", "reconciled"):
                    preamble_or_error_events += 1

            elif ev_type == "denied":
                total_denied_events += 1

        if authorized_cap is None:
            raise LedgerIntegrityError("Ledger missing init header")

        in_flight_reserved = sum(item["reserved_units"] for item in in_flight.values())
        remaining = authorized_cap - committed_billed - in_flight_reserved
        return {
            "authorized_cap": authorized_cap,
            "unit": unit,
            "committed_billed": committed_billed,
            "in_flight_reserved": in_flight_reserved,
            "remaining_available": remaining,
            "in_flight_ids": sorted(in_flight.keys()),
            "total_reserved_events": total_reserved_events,
            "total_settled_events": total_settled_events,
            "total_denied_events": total_denied_events,
            "retry_events": retry_events,
            "preamble_or_error_events": preamble_or_error_events,
            "cap_exceeded": (committed_billed + in_flight_reserved) > (authorized_cap + _EPS),
        }

    def reserve(
        self,
        call_key: str,
        units: float = 1.0,
        kind: str = "primary",
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Atomically reserve units BEFORE dispatching an external call."""
        req_units = _validate_positive_finite(units, "units")
        if not isinstance(call_key, str) or not call_key.strip():
            raise ValueError("call_key must be a non-empty string")
        with self._exclusive_lock():
            state = self._replay_locked()
            projected = state["committed_billed"] + state["in_flight_reserved"] + req_units
            if projected > state["authorized_cap"] + _EPS:
                self._append_locked(
                    {
                        "type": "denied",
                        "ts": time.time(),
                        "pid": os.getpid(),
                        "run_id": self.run_id,
                        "call_key": call_key,
                        "kind": kind,
                        "requested_units": req_units,
                        "committed_billed": state["committed_billed"],
                        "in_flight_reserved": state["in_flight_reserved"],
                        "authorized_cap": state["authorized_cap"],
                    }
                )
                raise BudgetExhaustedError(
                    f"Budget cap exhausted for {call_key} ({kind}): "
                    f"committed={state['committed_billed']} + in_flight={state['in_flight_reserved']} "
                    f"+ requested={req_units} > cap={state['authorized_cap']} {self.unit}"
                )
            rid = f"res-{uuid.uuid4().hex[:16]}"
            self._append_locked(
                {
                    "type": "reserve",
                    "ts": time.time(),
                    "pid": os.getpid(),
                    "run_id": self.run_id,
                    "reservation_id": rid,
                    "call_key": call_key,
                    "kind": kind,
                    "reserved_units": req_units,
                    "metadata": metadata or {},
                }
            )
            return rid

    def settle(
        self,
        reservation_id: str,
        billed_units: float | None,
        outcome: str = "ok",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Settle an active reservation. None billed_units fails closed at reserved_units."""
        with self._exclusive_lock():
            state = self._replay_locked()
            if reservation_id not in state["in_flight_ids"]:
                raise LedgerIntegrityError(f"Cannot settle unknown or already-settled reservation {reservation_id!r}")
            # Recover exact reserved_units from ledger for fail-closed fallback
            reserved_units = self._lookup_reserved_units_locked(reservation_id)
            if billed_units is None:
                actual_billed = reserved_units
                fail_closed_fallback = True
            else:
                actual_billed = _validate_nonneg_finite(billed_units, "billed_units")
                fail_closed_fallback = False
            self._append_locked(
                {
                    "type": "settle",
                    "ts": time.time(),
                    "pid": os.getpid(),
                    "run_id": self.run_id,
                    "reservation_id": reservation_id,
                    "billed_units": actual_billed,
                    "fail_closed_fallback": fail_closed_fallback,
                    "outcome": outcome,
                    "metadata": metadata or {},
                }
            )
            return self._replay_locked()

    def reconcile_crashed(
        self,
        reservation_id: str,
        verified_billed_units: float,
        evidence: str,
    ) -> dict[str, Any]:
        """Explicitly settle a crashed in-flight reservation using verified provider telemetry."""
        billed = _validate_nonneg_finite(verified_billed_units, "verified_billed_units")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("evidence must be a non-empty string citing provider telemetry")
        with self._exclusive_lock():
            state = self._replay_locked()
            if reservation_id not in state["in_flight_ids"]:
                raise LedgerIntegrityError(f"Cannot reconcile unknown or settled reservation {reservation_id!r}")
            self._append_locked(
                {
                    "type": "reconcile",
                    "ts": time.time(),
                    "pid": os.getpid(),
                    "run_id": self.run_id,
                    "reservation_id": reservation_id,
                    "billed_units": billed,
                    "outcome": "reconciled",
                    "evidence": evidence.strip(),
                }
            )
            return self._replay_locked()

    def _lookup_reserved_units_locked(self, reservation_id: str) -> float:
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            ev = json.loads(line)
            if ev.get("type") == "reserve" and ev.get("reservation_id") == reservation_id:
                return float(ev["reserved_units"])
        raise LedgerIntegrityError(f"Reservation {reservation_id!r} not found during lookup")

    @contextlib.contextmanager
    def guard_call(
        self,
        call_key: str,
        units: float = 1.0,
        kind: str = "primary",
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Reserve before yielding; auto-settle fail-closed if body exits without settling."""
        rid = self.reserve(call_key=call_key, units=units, kind=kind, metadata=metadata)
        handle: dict[str, Any] = {"reservation_id": rid, "settled": False}
        try:
            yield handle
        except BaseException:
            if not handle["settled"] and rid in self.summary()["in_flight_ids"]:
                self.settle(rid, billed_units=None, outcome="exception_fail_closed")
                handle["settled"] = True
            raise
        else:
            if not handle["settled"] and rid in self.summary()["in_flight_ids"]:
                self.settle(rid, billed_units=None, outcome="unsettled_fail_closed")
                handle["settled"] = True

    def summary(self) -> dict[str, Any]:
        """Return current fail-closed expenditure summary."""
        with self._exclusive_lock():
            return self._replay_locked()
