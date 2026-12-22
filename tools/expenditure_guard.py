"""Fail-closed persistent expenditure controller for bounded agentic runs.

Prevents budget overruns across retries, non-JSON preambles, process crashes /
server restarts, and concurrent workers by enforcing reservation-before-dispatch
against an fsync-persisted JSONL ledger serialized via POSIX flock.

A channel with a cap needs a declared amount for every call; 0 declares a free one. The first successful open marks the
lock file beside the ledger; from then on a deleted ledger is refused, not started afresh. An empty ledger is always refused.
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


def nano_aiu_to_credits(total_nano_aiu: int | float) -> float:
    """Convert provider-reported nano-AIU to fractional billing credits (1e9 nano-AIU = 1 credit)."""
    return _validate_nonneg_finite(total_nano_aiu, "total_nano_aiu") / 1_000_000_000.0


class ExpenditureGuard:
    """Fail-closed reservation-before-dispatch expenditure controller.

    Distinguishes three accounting channels:
    - primary/request budget (`authorized_cap`, e.g., dispatched requests)
    - provider-metered credit budget (`credit_cap`, e.g., AIU = nano_aiu / 1e9)
    - monetary overage budget (`monetary_overage_cap_usd`, additional charges beyond allowance)
    """

    def __init__(
        self,
        ledger_path: Path | str,
        authorized_cap: float,
        unit: str = "credits",
        run_id: str | None = None,
        credit_cap: float | None = None,
        monetary_overage_cap_usd: float | None = None,
    ) -> None:
        self.ledger_path = Path(ledger_path)
        self.lock_path = self.ledger_path.with_suffix(self.ledger_path.suffix + ".lock")
        self.authorized_cap = _validate_positive_finite(authorized_cap, "authorized_cap")
        self.credit_cap = _validate_positive_finite(credit_cap, "credit_cap") if credit_cap is not None else None
        self.monetary_overage_cap_usd = (
            _validate_nonneg_finite(monetary_overage_cap_usd, "monetary_overage_cap_usd")
            if monetary_overage_cap_usd is not None
            else None
        )
        if not isinstance(unit, str) or not unit.strip():
            raise ValueError("unit must be a non-empty string")
        self.unit = unit.strip()
        self.run_id = run_id or f"run-{uuid.uuid4().hex[:12]}"

        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with self._exclusive_lock() as lock_fd:
            started = os.fstat(lock_fd).st_size > 0
            exists = self.ledger_path.exists()
            if (exists and self.ledger_path.stat().st_size == 0) or (started and not exists):
                raise LedgerIntegrityError(
                    f"{self.ledger_path} is empty or missing although a run may have used it, so what was spent is unknown: "
                    "restore it, or give a new run a new path"
                )
            if not exists:
                self._append_locked(
                    {
                        "type": "init",
                        "ts": time.time(),
                        "pid": os.getpid(),
                        "run_id": self.run_id,
                        "authorized_cap": self.authorized_cap,
                        "credit_cap": self.credit_cap,
                        "monetary_overage_cap_usd": self.monetary_overage_cap_usd,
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
                if state["credit_cap"] != self.credit_cap:
                    raise LedgerIntegrityError(
                        f"Ledger credit_cap mismatch: locked {state['credit_cap']}, requested {self.credit_cap}"
                    )
                if state["monetary_overage_cap_usd"] != self.monetary_overage_cap_usd:
                    raise LedgerIntegrityError(
                        f"Ledger monetary_overage_cap_usd mismatch: locked {state['monetary_overage_cap_usd']}, "
                        f"requested {self.monetary_overage_cap_usd}"
                    )
            if not started:
                os.write(lock_fd, b"ledger started\n")
                os.fsync(lock_fd)

    @contextlib.contextmanager
    def _exclusive_lock(self) -> Iterator[int]:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield fd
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
        credit_cap: float | None = None
        monetary_overage_cap_usd: float | None = None
        unit: str | None = None
        in_flight: dict[str, dict[str, Any]] = {}
        settled: dict[str, dict[str, Any]] = {}
        committed_billed = 0.0
        credits_billed = 0.0
        included_value_usd = 0.0
        overage_usd_billed = 0.0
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
                    if ev.get("credit_cap") is not None:
                        credit_cap = _validate_positive_finite(ev["credit_cap"], "credit_cap")
                    if ev.get("monetary_overage_cap_usd") is not None:
                        monetary_overage_cap_usd = _validate_nonneg_finite(
                            ev["monetary_overage_cap_usd"], "monetary_overage_cap_usd"
                        )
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
                    r_credits = _validate_nonneg_finite(ev.get("reserved_credits", 0.0), "reserved_credits")
                    r_overage = _validate_nonneg_finite(ev.get("reserved_overage_usd", 0.0), "reserved_overage_usd")
                except Exception as exc:
                    raise LedgerIntegrityError(f"Invalid reserved_units at line {idx}: {exc}") from exc
                in_flight[rid] = {
                    "reserved_units": units,
                    "reserved_credits": r_credits,
                    "reserved_overage_usd": r_overage,
                    "kind": ev.get("kind", "primary"),
                    "call_key": ev.get("call_key"),
                }
                total_reserved_events += 1
                if ev.get("kind") == "retry":
                    retry_events += 1

            elif ev_type in ("settle", "reconcile"):
                rid = ev.get("reservation_id")
                if not isinstance(rid, str) or rid not in in_flight:
                    raise LedgerIntegrityError(f"Settle/reconcile for unknown or already-settled {rid!r} at line {idx}")
                try:
                    billed = _validate_nonneg_finite(ev["billed_units"], "billed_units")
                    b_credits = _validate_nonneg_finite(ev.get("billed_credits", 0.0), "billed_credits")
                    inc_usd = _validate_nonneg_finite(ev.get("included_value_usd", 0.0), "included_value_usd")
                    b_overage = _validate_nonneg_finite(ev.get("billed_overage_usd", 0.0), "billed_overage_usd")
                except Exception as exc:
                    raise LedgerIntegrityError(f"Invalid billed_units at line {idx}: {exc}") from exc
                res_info = in_flight.pop(rid)
                settled[rid] = {"billed_units": billed, "outcome": ev.get("outcome", "ok"), **res_info}
                committed_billed += billed
                credits_billed += b_credits
                included_value_usd += inc_usd
                overage_usd_billed += b_overage
                total_settled_events += 1
                if ev.get("outcome") not in ("ok", "reconciled"):
                    preamble_or_error_events += 1

            elif ev_type == "denied":
                total_denied_events += 1

        if authorized_cap is None:
            raise LedgerIntegrityError("Ledger missing init header")

        in_flight_reserved = sum(item["reserved_units"] for item in in_flight.values())
        credits_in_flight = sum(item["reserved_credits"] for item in in_flight.values())
        overage_usd_in_flight = sum(item["reserved_overage_usd"] for item in in_flight.values())
        remaining = authorized_cap - committed_billed - in_flight_reserved
        credit_cap_exceeded = (
            credit_cap is not None and (credits_billed + credits_in_flight) > (credit_cap + _EPS)
        )
        overage_cap_exceeded = (
            monetary_overage_cap_usd is not None
            and (overage_usd_billed + overage_usd_in_flight) > (monetary_overage_cap_usd + _EPS)
        )
        return {
            "authorized_cap": authorized_cap,
            "credit_cap": credit_cap,
            "monetary_overage_cap_usd": monetary_overage_cap_usd,
            "unit": unit,
            "committed_billed": committed_billed,
            "in_flight_reserved": in_flight_reserved,
            "remaining_available": remaining,
            "credits_billed": credits_billed,
            "credits_in_flight": credits_in_flight,
            "included_value_usd": included_value_usd,
            "overage_usd_billed": overage_usd_billed,
            "overage_usd_in_flight": overage_usd_in_flight,
            "in_flight_ids": sorted(in_flight.keys()),
            "total_reserved_events": total_reserved_events,
            "total_settled_events": total_settled_events,
            "total_denied_events": total_denied_events,
            "retry_events": retry_events,
            "preamble_or_error_events": preamble_or_error_events,
            "cap_exceeded": (
                (committed_billed + in_flight_reserved) > (authorized_cap + _EPS)
                or credit_cap_exceeded
                or overage_cap_exceeded
            ),
        }

    def reserve(
        self,
        call_key: str,
        units: float = 1.0,
        kind: str = "primary",
        metadata: dict[str, Any] | None = None,
        reserved_credits: float | None = None,
        reserved_overage_usd: float | None = None,
    ) -> str:
        """Atomically reserve units BEFORE dispatching an external call.

        ValueError when a channel has a cap and the call does not declare what it may use of it.
        """
        for cap, amount, name in ((self.credit_cap, reserved_credits, "reserved_credits"),
                                  (self.monetary_overage_cap_usd, reserved_overage_usd, "reserved_overage_usd")):
            if cap is not None and amount is None:
                raise ValueError(f"{name} must be declared for {call_key!r}: this ledger caps that channel (0 for a free call)")
        req_units = _validate_positive_finite(units, "units")
        req_credits = _validate_nonneg_finite(0.0 if reserved_credits is None else reserved_credits, "reserved_credits")
        req_overage = _validate_nonneg_finite(
            0.0 if reserved_overage_usd is None else reserved_overage_usd, "reserved_overage_usd"
        )
        if not isinstance(call_key, str) or not call_key.strip():
            raise ValueError("call_key must be a non-empty string")
        with self._exclusive_lock():
            state = self._replay_locked()
            projected = state["committed_billed"] + state["in_flight_reserved"] + req_units
            credit_exceeded = (
                state["credit_cap"] is not None
                and (state["credits_billed"] + state["credits_in_flight"] + req_credits) > (state["credit_cap"] + _EPS)
            )
            overage_exceeded = (
                state["monetary_overage_cap_usd"] is not None
                and (state["overage_usd_billed"] + state["overage_usd_in_flight"] + req_overage)
                > (state["monetary_overage_cap_usd"] + _EPS)
            )
            if projected > state["authorized_cap"] + _EPS or credit_exceeded or overage_exceeded:
                self._append_locked(
                    {
                        "type": "denied",
                        "ts": time.time(),
                        "pid": os.getpid(),
                        "run_id": self.run_id,
                        "call_key": call_key,
                        "kind": kind,
                        "requested_units": req_units,
                        "requested_credits": req_credits,
                        "requested_overage_usd": req_overage,
                        "committed_billed": state["committed_billed"],
                        "in_flight_reserved": state["in_flight_reserved"],
                        "authorized_cap": state["authorized_cap"],
                    }
                )
                raise BudgetExhaustedError(
                    f"Budget cap exhausted for {call_key} ({kind}): "
                    f"committed={state['committed_billed']} + in_flight={state['in_flight_reserved']} "
                    f"+ requested={req_units} (cap={state['authorized_cap']} {self.unit}); "
                    f"credits={state['credits_billed']}+{state['credits_in_flight']}+{req_credits} (cap={state['credit_cap']}); "
                    f"overage_usd={state['overage_usd_billed']}+{state['overage_usd_in_flight']}+{req_overage} (cap={state['monetary_overage_cap_usd']})"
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
                    "reserved_credits": req_credits,
                    "reserved_overage_usd": req_overage,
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
        billed_credits: float | None = None,
        included_value_usd: float = 0.0,
        billed_overage_usd: float | None = None,
    ) -> dict[str, Any]:
        """Settle an active reservation. None billed values fail closed to reserved values."""
        inc_usd = _validate_nonneg_finite(included_value_usd, "included_value_usd")
        with self._exclusive_lock():
            state = self._replay_locked()
            if reservation_id not in state["in_flight_ids"]:
                raise LedgerIntegrityError(f"Cannot settle unknown or already-settled reservation {reservation_id!r}")
            res_ev = self._lookup_reservation_locked(reservation_id)
            reserved_units = float(res_ev["reserved_units"])
            reserved_credits = float(res_ev.get("reserved_credits", 0.0))
            reserved_overage = float(res_ev.get("reserved_overage_usd", 0.0))
            if billed_units is None:
                actual_billed = reserved_units
            else:
                actual_billed = _validate_nonneg_finite(billed_units, "billed_units")
            actual_credits = (
                reserved_credits if billed_credits is None else _validate_nonneg_finite(billed_credits, "billed_credits")
            )
            actual_overage = (
                reserved_overage
                if billed_overage_usd is None
                else _validate_nonneg_finite(billed_overage_usd, "billed_overage_usd")
            )
            fail_closed_fallback = (
                (billed_units is None)
                or (billed_credits is None and reserved_credits > 0.0)
                or (billed_overage_usd is None and reserved_overage > 0.0)
            )
            self._append_locked(
                {
                    "type": "settle",
                    "ts": time.time(),
                    "pid": os.getpid(),
                    "run_id": self.run_id,
                    "reservation_id": reservation_id,
                    "billed_units": actual_billed,
                    "billed_credits": actual_credits,
                    "included_value_usd": inc_usd,
                    "billed_overage_usd": actual_overage,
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
        verified_billed_credits: float | None = None,
        included_value_usd: float = 0.0,
        verified_billed_overage_usd: float | None = None,
    ) -> dict[str, Any]:
        """Explicitly settle a crashed in-flight reservation using verified provider telemetry.

        Unspecified credit/overage fields fail closed to their reserved amounts.
        """
        billed = _validate_nonneg_finite(verified_billed_units, "verified_billed_units")
        inc_usd = _validate_nonneg_finite(included_value_usd, "included_value_usd")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("evidence must be a non-empty string citing provider telemetry")
        with self._exclusive_lock():
            state = self._replay_locked()
            if reservation_id not in state["in_flight_ids"]:
                raise LedgerIntegrityError(f"Cannot reconcile unknown or settled reservation {reservation_id!r}")
            res_ev = self._lookup_reservation_locked(reservation_id)
            actual_credits = (
                float(res_ev.get("reserved_credits", 0.0))
                if verified_billed_credits is None
                else _validate_nonneg_finite(verified_billed_credits, "verified_billed_credits")
            )
            actual_overage = (
                float(res_ev.get("reserved_overage_usd", 0.0))
                if verified_billed_overage_usd is None
                else _validate_nonneg_finite(verified_billed_overage_usd, "verified_billed_overage_usd")
            )
            self._append_locked(
                {
                    "type": "reconcile",
                    "ts": time.time(),
                    "pid": os.getpid(),
                    "run_id": self.run_id,
                    "reservation_id": reservation_id,
                    "billed_units": billed,
                    "billed_credits": actual_credits,
                    "included_value_usd": inc_usd,
                    "billed_overage_usd": actual_overage,
                    "outcome": "reconciled",
                    "evidence": evidence.strip(),
                }
            )
            return self._replay_locked()

    def _lookup_reservation_locked(self, reservation_id: str) -> dict[str, Any]:
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            ev = json.loads(line)
            if ev.get("type") == "reserve" and ev.get("reservation_id") == reservation_id:
                return ev
        raise LedgerIntegrityError(f"Reservation {reservation_id!r} not found during lookup")

    @contextlib.contextmanager
    def guard_call(
        self,
        call_key: str,
        units: float = 1.0,
        kind: str = "primary",
        metadata: dict[str, Any] | None = None,
        reserved_credits: float | None = None,
        reserved_overage_usd: float | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Reserve before yielding; auto-settle fail-closed if body exits without settling."""
        rid = self.reserve(
            call_key=call_key,
            units=units,
            kind=kind,
            metadata=metadata,
            reserved_credits=reserved_credits,
            reserved_overage_usd=reserved_overage_usd,
        )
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
