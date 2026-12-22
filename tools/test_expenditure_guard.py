"""Adversarial regression tests for tools/expenditure_guard.py."""

from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from tools.expenditure_guard import (
    BudgetExhaustedError,
    ExpenditureGuard,
    LedgerIntegrityError,
    nano_aiu_to_credits,
)


def test_attempt5_overrun_replay_hard_stops_at_48(tmp_path: Path) -> None:
    """Replay the v1.4 Attempt #5/#6 overrun (retries + server-restart crashes + Attempt #6): 0 overrun."""
    ledger = tmp_path / "v14_cap48.jsonl"
    guard_batch1 = ExpenditureGuard(ledger, authorized_cap=48, unit="credits", run_id="batch1")

    # Simulate 20 calls in Batch 1: 18 settle at 1 credit, 2 are left in-flight when server restarts
    for i in range(18):
        rid = guard_batch1.reserve(f"CAL-{i+1:02d}", units=1, kind="primary")
        guard_batch1.settle(rid, billed_units=1, outcome="ok")
    guard_batch1.reserve("CAL-19", units=1, kind="primary")  # crashed mid-flight
    guard_batch1.reserve("CAL-20", units=1, kind="primary")  # crashed mid-flight

    # Fresh instance after server restart MUST count the 2 crashed reservations (20/48 used)
    guard_batch2 = ExpenditureGuard(ledger, authorized_cap=48, unit="credits", run_id="batch2")
    s = guard_batch2.summary()
    assert s["committed_billed"] == 18.0
    assert s["in_flight_reserved"] == 2.0
    assert s["remaining_available"] == 28.0

    # Simulate 6 packets with non-JSON preamble retries (each retry billed 1) + Attempt #6
    dispatched = 0
    denied = 0
    for j in range(40):
        kind = "retry" if j % 3 == 1 else "primary"
        try:
            rid = guard_batch2.reserve(f"CALL-{j:02d}", units=1, kind=kind)
            dispatched += 1
            guard_batch2.settle(rid, billed_units=1, outcome="preamble_error" if kind == "retry" else "ok")
        except BudgetExhaustedError:
            denied += 1

    assert dispatched == 28
    assert denied == 12
    final = guard_batch2.summary()
    assert final["committed_billed"] + final["in_flight_reserved"] == 48.0
    assert final["remaining_available"] == 0.0
    assert final["cap_exceeded"] is False
    assert final["total_denied_events"] == 12


def test_non_json_preamble_retry_permanently_charges_all_attempts(tmp_path: Path) -> None:
    """Failed preamble attempts (billed=1 or billed=None fail-closed) are never erased by retries."""
    ledger = tmp_path / "preamble.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=3, unit="credits")

    r1 = guard.reserve("CAL-16", units=1, kind="primary")
    guard.settle(r1, billed_units=1, outcome="non_json_preamble")

    r2 = guard.reserve("CAL-16", units=1, kind="retry")
    guard.settle(r2, billed_units=None, outcome="timeout_unknown_billing")  # fails closed to 1

    r3 = guard.reserve("CAL-16", units=1, kind="retry")
    guard.settle(r3, billed_units=1, outcome="ok")

    with pytest.raises(BudgetExhaustedError):
        guard.reserve("CAL-17", units=1, kind="primary")

    s = guard.summary()
    assert s["committed_billed"] == 3.0
    assert s["retry_events"] == 2
    assert s["preamble_or_error_events"] == 2


def test_crash_resumption_fails_closed_and_requires_evidence_to_reconcile(tmp_path: Path) -> None:
    """Crashed in-flight reservations stay charged across restarts until explicitly reconciled."""
    ledger = tmp_path / "crash.jsonl"
    g1 = ExpenditureGuard(ledger, authorized_cap=2, unit="credits")
    rid1 = g1.reserve("CAL-13", units=1, kind="primary")
    rid2 = g1.reserve("CAL-14", units=1, kind="primary")
    g1.settle(rid2, billed_units=1, outcome="ok")
    # rid1 left unsettled (simulated SIGKILL)

    g2 = ExpenditureGuard(ledger, authorized_cap=2, unit="credits")
    with pytest.raises(BudgetExhaustedError):
        g2.reserve("CAL-15", units=1, kind="primary")

    with pytest.raises(ValueError):
        g2.reconcile_crashed(rid1, verified_billed_units=0, evidence="   ")

    # Verified provider telemetry proves aborted call billed 0 -> frees 1 credit
    g2.reconcile_crashed(rid1, verified_billed_units=0, evidence="provider_log:session_abc:premiumRequests=0")
    s = g2.summary()
    assert s["committed_billed"] == 1.0
    assert s["in_flight_reserved"] == 0.0
    assert s["remaining_available"] == 1.0

    rid3 = g2.reserve("CAL-15", units=1, kind="primary")
    g2.settle(rid3, billed_units=1, outcome="ok")
    assert g2.summary()["remaining_available"] == 0.0


def test_concurrent_threads_strictly_respect_cap(tmp_path: Path) -> None:
    """8 threads racing for the last 3 credits: exactly 3 succeed, 5 denied, 0 overrun."""
    ledger = tmp_path / "race.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=10, unit="credits")
    for i in range(7):
        rid = guard.reserve(f"INIT-{i}", units=1)
        guard.settle(rid, billed_units=1)

    def _worker(idx: int) -> bool:
        try:
            rid = guard.reserve(f"RACE-{idx}", units=1)
            guard.settle(rid, billed_units=1)
            return True
        except BudgetExhaustedError:
            return False

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(_worker, range(8)))

    assert sum(results) == 3
    assert results.count(False) == 5
    s = guard.summary()
    assert s["committed_billed"] == 10.0
    assert s["in_flight_reserved"] == 0.0
    assert s["total_denied_events"] == 5


def test_corrupt_or_truncated_ledger_fails_closed(tmp_path: Path) -> None:
    """A corrupt/truncated JSONL line raises LedgerIntegrityError instead of resetting to 0."""
    ledger = tmp_path / "corrupt.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=5, unit="credits")
    rid = guard.reserve("P1", units=1)
    guard.settle(rid, billed_units=1)

    with ledger.open("a", encoding="utf-8") as fh:
        fh.write('{"type":"reserve","reservation_id":"truncated\n')

    with pytest.raises(LedgerIntegrityError):
        guard.reserve("P2", units=1)
    with pytest.raises(LedgerIntegrityError):
        ExpenditureGuard(ledger, authorized_cap=5, unit="credits")


def test_unexpected_higher_billing_multiplier_tightens_cap(tmp_path: Path) -> None:
    """If provider unexpectedly bills 2x on a 1x reservation, committed_billed reflects 2x."""
    ledger = tmp_path / "mult.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=3, unit="credits")

    r1 = guard.reserve("P1", units=1)
    guard.settle(r1, billed_units=2, outcome="ok")  # unexpected 2x billing

    r2 = guard.reserve("P2", units=1)
    guard.settle(r2, billed_units=1, outcome="ok")

    with pytest.raises(BudgetExhaustedError):
        guard.reserve("P3", units=1)
    assert guard.summary()["committed_billed"] == 3.0


def test_invalid_inputs_and_cap_tampering_rejected(tmp_path: Path) -> None:
    """Reject <=0, NaN, inf, and attempts to raise authorized_cap on an existing ledger."""
    ledger = tmp_path / "invalid.jsonl"
    for bad in (0, -5, math.nan, math.inf, True):
        with pytest.raises(ValueError):
            ExpenditureGuard(ledger, authorized_cap=bad)  # type: ignore[arg-type]

    guard = ExpenditureGuard(ledger, authorized_cap=4, unit="credits")
    for bad in (0, -1, math.nan, math.inf):
        with pytest.raises(ValueError):
            guard.reserve("P1", units=bad)

    with pytest.raises(LedgerIntegrityError):
        ExpenditureGuard(ledger, authorized_cap=10, unit="credits")


def test_context_manager_and_mock_subprocess_never_dispatch_past_cap(tmp_path: Path) -> None:
    """guard_call settles fail-closed on exception and prevents subprocess dispatch past cap."""
    ledger = tmp_path / "ctx.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=2, unit="credits")
    popen_calls = 0

    def _mock_dispatch(call_key: str, fail_mid_call: bool = False) -> bool:
        nonlocal popen_calls
        with guard.guard_call(call_key, units=1) as handle:
            popen_calls += 1
            if fail_mid_call:
                raise RuntimeError("simulated subprocess crash")
            guard.settle(handle["reservation_id"], billed_units=1, outcome="ok")
            handle["settled"] = True
        return True

    assert _mock_dispatch("C1") is True
    with pytest.raises(RuntimeError):
        _mock_dispatch("C2", fail_mid_call=True)

    # Cap is now 2/2 (1 ok + 1 fail-closed exception); C3 must NEVER reach popen_calls
    with pytest.raises(BudgetExhaustedError):
        _mock_dispatch("C3")

    assert popen_calls == 2
    assert guard.summary()["committed_billed"] == 2.0


def test_three_channel_accounting_requests_credits_and_monetary_overage(tmp_path: Path) -> None:
    """Distinguish request count, fractional AIU credits (nano_aiu / 1e9), included value, and $0 overage."""
    assert abs(nano_aiu_to_credits(120_597_600_000) - 120.5976) < 1e-9
    ledger = tmp_path / "three_channel.jsonl"
    guard = ExpenditureGuard(
        ledger,
        authorized_cap=10,
        unit="requests",
        credit_cap=200.0,
        monetary_overage_cap_usd=0.0,
    )
    rid = guard.reserve("CAL-01", units=1, reserved_credits=2.5, reserved_overage_usd=0.0)
    guard.settle(
        rid,
        billed_units=1,
        billed_credits=nano_aiu_to_credits(1_675_000_000),
        included_value_usd=0.01675,
        billed_overage_usd=0.0,
    )
    s = guard.summary()
    assert s["committed_billed"] == 1.0
    assert abs(s["credits_billed"] - 1.675) < 1e-9
    assert abs(s["included_value_usd"] - 0.01675) < 1e-9
    assert s["overage_usd_billed"] == 0.0

    with pytest.raises(BudgetExhaustedError):
        guard.reserve("CAL-02", units=1, reserved_credits=1.0, reserved_overage_usd=0.01)


def test_credit_cap_blocks_independently_of_request_cap(tmp_path: Path) -> None:
    """A high-AIU model hitting credit_cap is blocked even when request_cap has headroom."""
    ledger = tmp_path / "credit_cap.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=50, unit="requests", credit_cap=5.0)
    r1 = guard.reserve("C1", units=1, reserved_credits=2.5)
    guard.settle(r1, billed_units=1, billed_credits=3.2)
    with pytest.raises(BudgetExhaustedError):
        guard.reserve("C2", units=1, reserved_credits=2.0)
    assert guard.summary()["committed_billed"] == 1.0
    assert abs(guard.summary()["credits_billed"] - 3.2) < 1e-9


def test_three_channel_fail_closed_reconcile_cap_exceeded_and_reopen_mismatch(tmp_path: Path) -> None:
    """Crash reconcile and None settle fail closed on Channels 2/3; cap_exceeded checks all channels."""
    ledger = tmp_path / "three_fail_closed.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=10, unit="requests", credit_cap=5.0, monetary_overage_cap_usd=1.0)

    # 1. settle(..., billed_credits=None, billed_overage_usd=None) fails closed to reserved values
    r1 = guard.reserve("C1", units=1, reserved_credits=2.0, reserved_overage_usd=0.25)
    guard.settle(r1, billed_units=1, billed_credits=None, billed_overage_usd=None)
    s1 = guard.summary()
    assert abs(s1["credits_billed"] - 2.0) < 1e-9
    assert abs(s1["overage_usd_billed"] - 0.25) < 1e-9

    # 2. reconcile_crashed without explicit credit/overage telemetry fails closed to reserved values
    r2 = guard.reserve("C2", units=1, reserved_credits=2.5, reserved_overage_usd=0.50)
    guard.reconcile_crashed(r2, verified_billed_units=1, evidence="session_log:crashed_after_dispatch")
    s2 = guard.summary()
    assert abs(s2["credits_billed"] - 4.5) < 1e-9
    assert abs(s2["overage_usd_billed"] - 0.75) < 1e-9

    # 3. Settling above credit_cap marks cap_exceeded=True
    r3 = guard.reserve("C3", units=1, reserved_credits=0.5, reserved_overage_usd=0.0)
    guard.settle(r3, billed_units=1, billed_credits=1.2, billed_overage_usd=0.0)
    assert guard.summary()["cap_exceeded"] is True

    # 4. Reopening with mismatched credit_cap raises LedgerIntegrityError
    with pytest.raises(LedgerIntegrityError):
        ExpenditureGuard(ledger, authorized_cap=10, unit="requests", credit_cap=99.0, monetary_overage_cap_usd=1.0)


@pytest.mark.parametrize("caps, declared, missing", [
    ({"credit_cap": 5.0}, {}, "reserved_credits"),
    ({"monetary_overage_cap_usd": 0.0}, {}, "reserved_overage_usd"),
    ({"credit_cap": 5.0, "monetary_overage_cap_usd": 1.0}, {"reserved_credits": 1.0}, "reserved_overage_usd"),
])
def test_a_call_that_declares_nothing_on_a_capped_channel_is_refused(tmp_path: Path, caps, declared, missing) -> None:
    guard = ExpenditureGuard(tmp_path / "undeclared.jsonl", authorized_cap=50, unit="requests", **caps)
    with pytest.raises(ValueError, match=missing):
        guard.reserve("C1", units=1, **declared)
    with pytest.raises(ValueError, match=missing), guard.guard_call("C1", units=1, **declared):
        pytest.fail("the call was dispatched")
    assert guard.summary()["total_reserved_events"] == 0
    free = {"reserved_credits": 0.0, "reserved_overage_usd": 0.0}
    guard.settle(guard.reserve("C2", units=1, **free), billed_units=1)  # a declared 0 is a free call


def test_a_channel_without_a_cap_needs_no_declaration(tmp_path: Path) -> None:
    guard = ExpenditureGuard(tmp_path / "uncapped.jsonl", authorized_cap=2, unit="requests")
    guard.settle(guard.reserve("C1", units=1), billed_units=1)
    assert guard.summary()["credits_billed"] == guard.summary()["overage_usd_billed"] == 0.0


@pytest.mark.parametrize("lose", [lambda p: p.write_text(""), lambda p: p.unlink()], ids=["emptied", "deleted"])
def test_a_lost_ledger_does_not_reopen_with_a_full_budget(tmp_path: Path, lose) -> None:
    ledger = tmp_path / "lost.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=1, unit="credits")
    guard.settle(guard.reserve("C1", units=1), billed_units=1)
    lose(ledger)
    for _ in range(2):
        with pytest.raises(LedgerIntegrityError, match="empty or missing"):
            ExpenditureGuard(ledger, authorized_cap=1, unit="credits")


def test_a_ledger_from_before_the_mark_opens_and_is_then_protected(tmp_path: Path) -> None:
    ledger = tmp_path / "older.jsonl"
    guard = ExpenditureGuard(ledger, authorized_cap=1, unit="credits")
    guard.settle(guard.reserve("C1", units=1), billed_units=1)
    guard.lock_path.write_text("")  # what the older version left
    assert ExpenditureGuard(ledger, authorized_cap=1, unit="credits").summary()["remaining_available"] == 0.0
    ledger.unlink()
    with pytest.raises(LedgerIntegrityError, match="empty or missing"):
        ExpenditureGuard(ledger, authorized_cap=1, unit="credits")


def test_guards_opened_at_once_share_one_new_ledger(tmp_path: Path) -> None:
    ledger = tmp_path / "race.jsonl"
    with ThreadPoolExecutor(max_workers=8) as ex:
        guards = list(ex.map(lambda _: ExpenditureGuard(ledger, authorized_cap=5, unit="credits"), range(32)))
    assert len(guards) == 32
    assert ledger.read_text().count('"type":"init"') == 1
