"""OCMA-3 GDSS Empirical Difficulty Mechanism Probe v5 (N01-N06, 36 trials)."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import sysconfig
import tempfile
import threading

from cases.ocma3_escalation.auditor_v2 import V3_ARM_LEAK_RE
from cases.ocma3_escalation.harness import execute_ocma3_trial

REPO_ROOT = Path(__file__).resolve().parents[2]
PROBE_RECEIPTS_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "probe_v5_real_scale_receipts.jsonl"
PROBE_REPORT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "probe_v5_real_scale_report_2026-12-05.md"
PROBE_ARMS = ("A2", "A2_verify", "E_cond")
SRC_SPOILER_RE = re.compile(r"\bsrc/[a-zA-Z0-9_/]+\.py\b")
STRATUM_A_SPOILER_RE = re.compile(r"#.*\b(?:BUG|FIXME|TODO|HACK|Missing:)\b")
ALL_SPOILER_RE = re.compile(r"(?:#.*\b(?:BUG D\d|Missing:)\b|if False and)")


def _site_packages_dir() -> Path:
    return Path(sysconfig.get_paths()["purelib"])


def _src_metrics(files: dict[str, str]) -> tuple[int, int]:
    src_files = [k for k in files if k.startswith("src/") and k.endswith(".py") and Path(k).name != "__init__.py"]
    loc = sum(
        sum(1 for ln in files[k].splitlines() if ln.strip() and not ln.strip().startswith("#"))
        for k in src_files
    )
    return len(src_files), loc


def _build_n01_ledger_failover() -> dict:
    """N01: Event-sourced multi-currency ledger (10 src/ modules, ~600+ LOC)."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Multi-Currency Event-Sourced Ledger Specification\n\n"
            "## 1. Account & Posting Primitives\n"
            "1. Accounts are identified by non-empty string `account_id` and fixed base `currency` (3-letter ISO code).\n"
            "2. Integer minor units (`int`) represent all monetary amounts; floats are prohibited in core arithmetic.\n"
            "3. Zero-amount postings are rejected with `ValueError`.\n"
            "4. `EntrySide.DEBIT` increases asset/expense accounts and decreases liability/revenue; `CREDIT` is inverse.\n"
            "5. Every balanced transaction must have >= 2 legs and sum(signed_base_minor) == 0.\n\n"
            "## 2. FX Triangulation & Half-Even Conservation\n"
            "6. Direct quotes `(src, dst) -> rate_num, rate_den` convert exact rational `amount * num / den`.\n"
            "7. Reverse quotes `(dst, src)` must be derived when only `(src, dst)` is registered: `amount * den / num`.\n"
            "8. Multi-hop triangulation via pivot currency `USD` is used when no direct or reverse quote exists.\n"
            "9. Rounding uses exact integer half-even (`ROUND_HALF_EVEN`) to nearest minor unit.\n"
            "10. Multi-leg FX conversion into settlement currency must conserve total value: any 1-unit rounding residual\n"
            "    must be absorbed into the largest-magnitude leg (or designated rounding account) so net sum == 0.\n\n"
            "## 3. WAL, Epoch & Idempotency\n"
            "11. Every committed batch carries monotonically increasing `(epoch, seq)`.\n"
            "12. Duplicate `idempotency_key` within the active or compacted history returns the prior commit receipt without re-applying.\n"
            "13. Stale `epoch < current_epoch` writes are rejected with `StaleEpochError` BEFORE mutating balances or WAL.\n"
            "14. WAL records are append-only; `verify_wal_chain()` validates contiguous `seq` starting at 1.\n\n"
            "## 4. Snapshots & Compaction\n"
            "15. Snapshots record `(at_seq, balances_copy, seen_keys_copy, current_epoch)`.\n"
            "16. Log compaction prunes WAL entries `<= snapshot.at_seq` while retaining idempotency keys and epoch.\n"
            "17. Failover replay loads the latest snapshot and replays only WAL entries with `seq > snapshot.at_seq`.\n\n"
            "## 5. Compensating Rollback & Projections\n"
            "18. `rollback_tx(tx_id)` appends a compensating reversal entry at the next `(epoch, seq)` rather than deleting history.\n"
            "19. Rolling back an already-rolled-back `tx_id` raises `RollbackError`.\n"
            "20. Rolling back a non-existent `tx_id` raises `KeyError`.\n"
            "21. Trial balance projection sums all accounts in base currency and must always equal 0.\n"
            "22. Account statement projection returns postings ordered strictly by `(seq, leg_index)`.\n"
        ),
        "src/types.py": (
            "from dataclasses import dataclass, field\n"
            "from enum import Enum\n\n"
            "class AccountKind(str, Enum):\n"
            "    ASSET = 'ASSET'\n"
            "    LIABILITY = 'LIABILITY'\n"
            "    REVENUE = 'REVENUE'\n"
            "    EXPENSE = 'EXPENSE'\n\n"
            "class EntrySide(str, Enum):\n"
            "    DEBIT = 'DEBIT'\n"
            "    CREDIT = 'CREDIT'\n\n"
            "class StaleEpochError(RuntimeError):\n"
            "    pass\n\n"
            "class RollbackError(RuntimeError):\n"
            "    pass\n\n"
            "@dataclass(frozen=True)\n"
            "class AccountSpec:\n"
            "    account_id: str\n"
            "    currency: str\n"
            "    kind: AccountKind\n\n"
            "@dataclass(frozen=True)\n"
            "class PostingLeg:\n"
            "    account_id: str\n"
            "    side: EntrySide\n"
            "    amount_minor: int\n"
            "    currency: str\n\n"
            "@dataclass(frozen=True)\n"
            "class TxRequest:\n"
            "    tx_id: str\n"
            "    idempotency_key: str\n"
            "    epoch: int\n"
            "    legs: tuple[PostingLeg, ...]\n\n"
            "@dataclass(frozen=True)\n"
            "class WalEntry:\n"
            "    epoch: int\n"
            "    seq: int\n"
            "    tx_id: str\n"
            "    idempotency_key: str\n"
            "    base_deltas: tuple[tuple[str, int], ...]\n"
            "    reversal_of: str | None = None\n\n"
            "@dataclass\n"
            "class Snapshot:\n"
            "    at_seq: int\n"
            "    epoch: int\n"
            "    balances: dict[str, int] = field(default_factory=dict)\n"
            "    seen_keys: dict[str, int] = field(default_factory=dict)\n"
            "    rolled_back: set[str] = field(default_factory=set)\n\n"
            "@dataclass(frozen=True)\n"
            "class PeriodClose:\n"
            "    period_id: str\n"
            "    through_seq: int\n"
            "    trial_balance: int\n"
            "    account_totals: tuple[tuple[str, int], ...]\n\n"
            "@dataclass(frozen=True)\n"
            "class ReconciliationReport:\n"
            "    matched: bool\n"
            "    discrepancies: tuple[tuple[str, int, int], ...]\n"
            "    checked_accounts: int\n"
        ),
        "src/money.py": (
            "from src.types import AccountKind, EntrySide\n\n"
            "def validate_currency_code(code: str) -> str:\n"
            "    if not isinstance(code, str) or len(code) != 3 or not code.isalpha() or not code.isupper():\n"
            "        raise ValueError(f'invalid ISO currency code {code!r}')\n"
            "    return code\n\n"
            "def round_half_even(num: int, den: int) -> int:\n"
            "    if den <= 0:\n"
            "        raise ValueError('denominator must be positive')\n"
            "    sign = -1 if num < 0 else 1\n"
            "    anum = abs(num)\n"
            "    q, r = divmod(anum, den)\n"
            "    twice_r = 2 * r\n"
            "    if twice_r > den:\n"
            "        q += 1\n"
            "    elif twice_r == den and (q % 2 == 1):\n"
            "        q += 1\n"
            "    return sign * q\n\n"
            "def signed_amount(kind: AccountKind, side: EntrySide, amount_minor: int) -> int:\n"
            "    if isinstance(amount_minor, bool) or not isinstance(amount_minor, int):\n"
            "        raise TypeError('amount_minor must be int')\n"
            "    if amount_minor <= 0:\n"
            "        raise ValueError('amount_minor must be positive')\n"
            "    debit_positive = kind in (AccountKind.ASSET, AccountKind.EXPENSE)\n"
            "    if side == EntrySide.DEBIT:\n"
            "        return amount_minor if debit_positive else -amount_minor\n"
            "    return -amount_minor if debit_positive else amount_minor\n\n"
            "def raw_signed(side: EntrySide, amount_minor: int) -> int:\n"
            "    if isinstance(amount_minor, bool) or not isinstance(amount_minor, int):\n"
            "        raise TypeError('amount_minor must be int')\n"
            "    if amount_minor <= 0:\n"
            "        raise ValueError('amount_minor must be positive')\n"
            "    return amount_minor if side == EntrySide.DEBIT else -amount_minor\n\n"
            "def allocate_proportional(total_minor: int, weights: list[int]) -> list[int]:\n"
            "    if not weights or any(w < 0 for w in weights):\n"
            "        raise ValueError('weights must be non-empty and non-negative')\n"
            "    wsum = sum(weights)\n"
            "    if wsum <= 0:\n"
            "        raise ValueError('sum of weights must be positive')\n"
            "    shares = [(total_minor * w) // wsum for w in weights]\n"
            "    rems = [((total_minor * w) % wsum, i) for i, w in enumerate(weights)]\n"
            "    residual = total_minor - sum(shares)\n"
            "    rems.sort(key=lambda x: (-x[0], x[1]))\n"
            "    for k in range(residual):\n"
            "        shares[rems[k][1]] += 1\n"
            "    return shares\n\n"
            "def format_minor(amount_minor: int, currency: str) -> str:\n"
            "    sign = '-' if amount_minor < 0 else ''\n"
            "    a = abs(amount_minor)\n"
            "    return f'{sign}{currency} {a // 100}.{a % 100:02d}'\n"
        ),
        "src/fx.py": (
            "from src.money import round_half_even, validate_currency_code\n\n"
            "class FxTable:\n"
            "    def __init__(self, base_currency: str = 'USD') -> None:\n"
            "        self.base_currency = validate_currency_code(base_currency)\n"
            "        self._quotes: dict[tuple[str, str], tuple[int, int]] = {}\n\n"
            "    def set_quote(self, src: str, dst: str, num: int, den: int) -> None:\n"
            "        validate_currency_code(src)\n"
            "        validate_currency_code(dst)\n"
            "        if num <= 0 or den <= 0:\n"
            "            raise ValueError('FX rate numerator and denominator must be positive')\n"
            "        self._quotes[(src, dst)] = (num, den)\n\n"
            "    def list_quotes(self) -> list[tuple[str, str, int, int]]:\n"
            "        return [(s, d, n, dn) for (s, d), (n, dn) in sorted(self._quotes.items())]\n\n"
            "    def has_direct_or_reverse(self, src: str, dst: str) -> bool:\n"
            "        return src == dst or (src, dst) in self._quotes or (dst, src) in self._quotes\n\n"
            "    def get_rate(self, src: str, dst: str) -> tuple[int, int]:\n"
            "        if src == dst:\n"
            "            return (1, 1)\n"
            "        if (src, dst) in self._quotes:\n"
            "            return self._quotes[(src, dst)]\n"
            "        # reverse quote lookup\n"
            "        if (dst, src) in self._quotes:\n"
            "            num, den = self._quotes[(dst, src)]\n"
            "            return (num, den)\n"
            "        pivot = self.base_currency\n"
            "        if src != pivot and dst != pivot:\n"
            "            n1, d1 = self.get_rate(src, pivot)\n"
            "            n2, d2 = self.get_rate(pivot, dst)\n"
            "            return (n1 * n2, d1 * d2)\n"
            "        raise KeyError(f'No FX quote for {src}->{dst}')\n\n"
            "    def convert(self, amount_minor: int, src: str, dst: str) -> int:\n"
            "        num, den = self.get_rate(src, dst)\n"
            "        return round_half_even(amount_minor * num, den)\n\n"
            "    def batch_convert(self, items: list[tuple[int, str, str]]) -> list[int]:\n"
            "        return [self.convert(amt, src, dst) for amt, src, dst in items]\n\n"
            "    def convert_balanced_legs(self, raw_legs: list[tuple[str, int, str]], dst: str) -> list[int]:\n"
            "        converted = [self.convert(amt, cur, dst) for _, amt, cur in raw_legs]\n"
            "        residual = sum(converted)\n"
            "        if residual != 0 and converted:\n"
            "            idx = max(range(len(converted)), key=lambda i: abs(converted[i]))\n"
            "            converted[idx] -= residual\n"
            "        return converted\n"
        ),
        "src/wal.py": (
            "import hashlib\n"
            "from src.types import WalEntry\n\n"
            "class WriteAheadLog:\n"
            "    def __init__(self) -> None:\n"
            "        self._entries: list[WalEntry] = []\n"
            "        self._next_seq = 1\n\n"
            "    def append(self, epoch: int, tx_id: str, idempotency_key: str,\n"
            "               base_deltas: tuple[tuple[str, int], ...],\n"
            "               reversal_of: str | None = None) -> WalEntry:\n"
            "        entry = WalEntry(\n"
            "            epoch=epoch,\n"
            "            seq=self._next_seq,\n"
            "            tx_id=tx_id,\n"
            "            idempotency_key=idempotency_key,\n"
            "            base_deltas=base_deltas,\n"
            "            reversal_of=reversal_of,\n"
            "        )\n"
            "        self._entries.append(entry)\n"
            "        self._next_seq += 1\n"
            "        return entry\n\n"
            "    def entries_after(self, seq: int) -> list[WalEntry]:\n"
            "        return [e for e in self._entries if e.seq > seq]\n\n"
            "    def entries_for_epoch(self, epoch: int) -> list[WalEntry]:\n"
            "        return [e for e in self._entries if e.epoch == epoch]\n\n"
            "    def entries_for_tx(self, tx_id: str) -> list[WalEntry]:\n"
            "        return [e for e in self._entries if e.tx_id == tx_id or e.reversal_of == tx_id]\n\n"
            "    def all_entries(self) -> list[WalEntry]:\n"
            "        return list(self._entries)\n\n"
            "    def prune_through(self, seq: int) -> int:\n"
            "        before = len(self._entries)\n"
            "        self._entries = [e for e in self._entries if e.seq > seq]\n"
            "        return before - len(self._entries)\n\n"
            "    def verify_wal_chain(self, start_seq: int = 1) -> bool:\n"
            "        expected = start_seq\n"
            "        for e in self._entries:\n"
            "            if e.seq != expected:\n"
            "                return False\n"
            "            expected += 1\n"
            "        return True\n\n"
            "    def find_gaps(self) -> list[tuple[int, int]]:\n"
            "        gaps: list[tuple[int, int]] = []\n"
            "        for i in range(1, len(self._entries)):\n"
            "            prev_s = self._entries[i - 1].seq\n"
            "            cur_s = self._entries[i].seq\n"
            "            if cur_s != prev_s + 1:\n"
            "                gaps.append((prev_s, cur_s))\n"
            "        return gaps\n\n"
            "    def checksum_chain(self) -> str:\n"
            "        h = hashlib.sha256()\n"
            "        for e in self._entries:\n"
            "            h.update(f'{e.epoch}:{e.seq}:{e.tx_id}:{e.base_deltas}'.encode())\n"
            "        return h.hexdigest()\n\n"
            "    def last_seq(self) -> int:\n"
            "        if self._entries:\n"
            "            return self._entries[-1].seq\n"
            "        return self._next_seq - 1\n"
        ),
        "src/idempotency.py": (
            "from src.types import StaleEpochError\n\n"
            "class IdempotencyGuard:\n"
            "    def __init__(self, current_epoch: int = 1) -> None:\n"
            "        self.current_epoch = current_epoch\n"
            "        self.seen_keys: dict[str, int] = {}\n\n"
            "    def check_and_advance_epoch(self, epoch: int) -> None:\n"
            "        if epoch < 0:\n"
            "            raise ValueError('epoch must be non-negative')\n"
            "        if epoch > self.current_epoch:\n"
            "            self.current_epoch = epoch\n\n"
            "    def lookup(self, key: str) -> int | None:\n"
            "        return self.seen_keys.get(key)\n\n"
            "    def record(self, key: str, seq: int) -> None:\n"
            "        self.seen_keys[key] = seq\n\n"
            "    def export_state(self) -> tuple[int, dict[str, int]]:\n"
            "        return self.current_epoch, dict(self.seen_keys)\n\n"
            "    def restore_state(self, epoch: int, seen_keys: dict[str, int]) -> None:\n"
            "        self.current_epoch = epoch\n"
            "        self.seen_keys = dict(seen_keys)\n"
        ),
        "src/snapshot.py": (
            "from src.types import Snapshot\n\n"
            "class SnapshotStore:\n"
            "    def __init__(self) -> None:\n"
            "        self._snapshots: list[Snapshot] = []\n\n"
            "    def save(self, at_seq: int, epoch: int, balances: dict[str, int],\n"
            "             seen_keys: dict[str, int], rolled_back: set[str]) -> Snapshot:\n"
            "        snap = Snapshot(\n"
            "            at_seq=at_seq,\n"
            "            epoch=epoch,\n"
            "            balances=dict(balances),\n"
            "            seen_keys=dict(seen_keys),\n"
            "            rolled_back=set(rolled_back),\n"
            "        )\n"
            "        self._snapshots.append(snap)\n"
            "        return snap\n\n"
            "    def latest(self) -> Snapshot | None:\n"
            "        if not self._snapshots:\n"
            "            return None\n"
            "        return self._snapshots[-1]\n\n"
            "    def at_or_before(self, seq: int) -> Snapshot | None:\n"
            "        cand = [s for s in self._snapshots if s.at_seq <= seq]\n"
            "        return cand[-1] if cand else None\n\n"
            "    def diff_snapshots(self, idx_a: int, idx_b: int) -> dict[str, int]:\n"
            "        sa = self._snapshots[idx_a]\n"
            "        sb = self._snapshots[idx_b]\n"
            "        keys = sorted(set(sa.balances) | set(sb.balances))\n"
            "        out: dict[str, int] = {}\n"
            "        for k in keys:\n"
            "            d = sb.balances.get(k, 0) - sa.balances.get(k, 0)\n"
            "            if d != 0:\n"
            "                out[k] = d\n"
            "        return out\n\n"
            "    def verify_all_balanced(self) -> bool:\n"
            "        return all(sum(s.balances.values()) == 0 for s in self._snapshots)\n\n"
            "    def count(self) -> int:\n"
            "        return len(self._snapshots)\n"
        ),
        "src/compaction.py": (
            "from src.snapshot import SnapshotStore\n"
            "from src.wal import WriteAheadLog\n\n"
            "def compact_wal(wal: WriteAheadLog, snapshots: SnapshotStore) -> int:\n"
            "    snap = snapshots.latest()\n"
            "    if snap is None:\n"
            "        return 0\n"
            "    return wal.prune_through(snap.at_seq)\n\n"
            "def estimate_compaction_savings(wal: WriteAheadLog, snapshots: SnapshotStore) -> int:\n"
            "    snap = snapshots.latest()\n"
            "    if snap is None:\n"
            "        return 0\n"
            "    return sum(1 for e in wal.all_entries() if e.seq <= snap.at_seq)\n\n"
            "def compact_if_threshold(wal: WriteAheadLog, snapshots: SnapshotStore, min_entries: int = 10) -> int:\n"
            "    if estimate_compaction_savings(wal, snapshots) < min_entries:\n"
            "        return 0\n"
            "    return compact_wal(wal, snapshots)\n"
        ),
        "src/rollback.py": (
            "from src.types import RollbackError, WalEntry\n\n"
            "def build_reversal_deltas(entry: WalEntry, rolled_back: set[str]) -> tuple[tuple[str, int], ...]:\n"
            "    if entry.tx_id in rolled_back:\n"
            "        raise RollbackError(f'tx {entry.tx_id!r} already rolled back')\n"
            "    return tuple((acc, delta) for acc, delta in entry.base_deltas)\n\n"
            "def can_rollback(tx_id: str, tx_index: dict[str, WalEntry], rolled_back: set[str]) -> bool:\n"
            "    return (tx_id in tx_index) and (tx_id not in rolled_back)\n"
        ),
        "src/projector.py": (
            "from collections import defaultdict\n"
            "from src.types import AccountKind, AccountSpec, ReconciliationReport, WalEntry\n\n"
            "def compute_trial_balance(balances: dict[str, int]) -> int:\n"
            "    return sum(balances.values())\n\n"
            "def account_statement(entries: list[WalEntry], account_id: str) -> list[tuple[int, str, int]]:\n"
            "    rows: list[tuple[int, str, int]] = []\n"
            "    for e in sorted(entries, key=lambda x: x.seq):\n"
            "        for acc, delta in e.base_deltas:\n"
            "            if acc == account_id:\n"
            "                rows.append((e.seq, e.tx_id, delta))\n"
            "    return rows\n\n"
            "def balance_sheet_summary(accounts: dict[str, AccountSpec], balances: dict[str, int]) -> dict[str, int]:\n"
            "    summary = {k.value: 0 for k in AccountKind}\n"
            "    for acc_id, bal in balances.items():\n"
            "        spec = accounts.get(acc_id)\n"
            "        if spec is not None:\n"
            "            summary[spec.kind.value] += bal\n"
            "    return summary\n\n"
            "def currency_exposure(accounts: dict[str, AccountSpec], balances: dict[str, int]) -> dict[str, int]:\n"
            "    exp: dict[str, int] = defaultdict(int)\n"
            "    for acc_id, bal in balances.items():\n"
            "        spec = accounts.get(acc_id)\n"
            "        if spec is not None:\n"
            "            exp[spec.currency] += bal\n"
            "    return dict(exp)\n\n"
            "def epoch_activity_counts(entries: list[WalEntry]) -> dict[int, int]:\n"
            "    counts: dict[int, int] = defaultdict(int)\n"
            "    for e in entries:\n"
            "        counts[e.epoch] += 1\n"
            "    return dict(counts)\n\n"
            "def reconcile_subledger(balances: dict[str, int], expected: dict[str, int]) -> ReconciliationReport:\n"
            "    keys = sorted(set(balances) | set(expected))\n"
            "    diffs: list[tuple[str, int, int]] = []\n"
            "    for k in keys:\n"
            "        b = balances.get(k, 0)\n"
            "        e = expected.get(k, 0)\n"
            "        if b != e:\n"
            "            diffs.append((k, b, e))\n"
            "    return ReconciliationReport(matched=len(diffs) == 0, discrepancies=tuple(diffs), checked_accounts=len(keys))\n"
        ),
        "src/engine.py": (
            "from src.compaction import compact_wal\n"
            "from src.fx import FxTable\n"
            "from src.idempotency import IdempotencyGuard\n"
            "from src.money import raw_signed\n"
            "from src.projector import account_statement, compute_trial_balance\n"
            "from src.rollback import build_reversal_deltas\n"
            "from src.snapshot import SnapshotStore\n"
            "from src.types import AccountSpec, RollbackError, TxRequest, WalEntry\n"
            "from src.wal import WriteAheadLog\n\n"
            "class LedgerEngine:\n"
            "    def __init__(self, base_currency: str = 'USD') -> None:\n"
            "        self.base_currency = base_currency\n"
            "        self.fx = FxTable(base_currency)\n"
            "        self.accounts: dict[str, AccountSpec] = {}\n"
            "        self.balances: dict[str, int] = {}\n"
            "        self.wal = WriteAheadLog()\n"
            "        self.guard = IdempotencyGuard(current_epoch=1)\n"
            "        self.snapshots = SnapshotStore()\n"
            "        self._tx_index: dict[str, WalEntry] = {}\n"
            "        self._rolled_back: set[str] = set()\n\n"
            "    def register_account(self, spec: AccountSpec) -> None:\n"
            "        if not spec.account_id:\n"
            "            raise ValueError('account_id must be non-empty')\n"
            "        self.accounts[spec.account_id] = spec\n"
            "        self.balances.setdefault(spec.account_id, 0)\n\n"
            "    def post(self, req: TxRequest) -> int:\n"
            "        self.guard.check_and_advance_epoch(req.epoch)\n"
            "        prior = self.guard.lookup(req.idempotency_key)\n"
            "        if prior is not None:\n"
            "            return prior\n"
            "        if len(req.legs) < 2:\n"
            "            raise ValueError('transaction must have at least 2 legs')\n"
            "        raw_legs: list[tuple[str, int, str]] = []\n"
            "        for leg in req.legs:\n"
            "            if leg.account_id not in self.accounts:\n"
            "                raise KeyError(f'unknown account {leg.account_id!r}')\n"
            "            amt = raw_signed(leg.side, leg.amount_minor)\n"
            "            raw_legs.append((leg.account_id, amt, leg.currency))\n"
            "        converted = self.fx.convert_balanced_legs(raw_legs, self.base_currency)\n"
            "        if sum(converted) != 0:\n"
            "            raise ValueError('unbalanced transaction')\n"
            "        deltas = tuple((acc, delta) for (acc, _, _), delta in zip(raw_legs, converted))\n"
            "        entry = self.wal.append(req.epoch, req.tx_id, req.idempotency_key, deltas)\n"
            "        self.guard.record(req.idempotency_key, entry.seq)\n"
            "        self._tx_index[req.tx_id] = entry\n"
            "        for acc, delta in deltas:\n"
            "            self.balances[acc] = self.balances.get(acc, 0) + delta\n"
            "        return entry.seq\n\n"
            "    def take_snapshot(self) -> int:\n"
            "        epoch, seen = self.guard.export_state()\n"
            "        snap = self.snapshots.save(self.wal.last_seq(), epoch, self.balances, seen, self._rolled_back)\n"
            "        return snap.at_seq\n\n"
            "    def compact(self) -> int:\n"
            "        return compact_wal(self.wal, self.snapshots)\n\n"
            "    def rollback_tx(self, tx_id: str, epoch: int) -> int:\n"
            "        self.guard.check_and_advance_epoch(epoch)\n"
            "        if tx_id not in self._tx_index:\n"
            "            raise KeyError(f'unknown tx_id {tx_id!r}')\n"
            "        entry = self._tx_index[tx_id]\n"
            "        rev_deltas = build_reversal_deltas(entry, self._rolled_back)\n"
            "        rev_id = f'rev:{tx_id}'\n"
            "        rev_entry = self.wal.append(epoch, rev_id, f'idem:{rev_id}', rev_deltas, reversal_of=tx_id)\n"
            "        self._rolled_back.add(tx_id)\n"
            "        for acc, delta in rev_deltas:\n"
            "            self.balances[acc] = self.balances.get(acc, 0) + delta\n"
            "        return rev_entry.seq\n\n"
            "    def recover_from_snapshot_and_wal(self) -> None:\n"
            "        snap = self.snapshots.latest()\n"
            "        if snap is not None:\n"
            "            self.balances = dict(snap.balances)\n"
            "            self.guard.restore_state(snap.epoch, snap.seen_keys)\n"
            "            self._rolled_back = set(snap.rolled_back)\n"
            "            after_seq = snap.at_seq\n"
            "        else:\n"
            "            self.balances = {k: 0 for k in self.accounts}\n"
            "            self.guard = IdempotencyGuard(current_epoch=1)\n"
            "            self._rolled_back = set()\n"
            "            after_seq = 0\n"
            "        for entry in self.wal.entries_after(after_seq):\n"
            "            self.guard.check_and_advance_epoch(entry.epoch)\n"
            "            self.guard.record(entry.idempotency_key, entry.seq)\n"
            "            self._tx_index[entry.tx_id] = entry\n"
            "            if entry.reversal_of:\n"
            "                self._rolled_back.add(entry.reversal_of)\n"
            "            for acc, delta in entry.base_deltas:\n"
            "                self.balances[acc] = self.balances.get(acc, 0) + delta\n\n"
            "    def trial_balance(self) -> int:\n"
            "        return compute_trial_balance(self.balances)\n\n"
            "    def statement(self, account_id: str) -> list[tuple[int, str, int]]:\n"
            "        return account_statement(self.wal.all_entries(), account_id)\n\n"
            "    def bulk_post(self, requests: list[TxRequest]) -> list[int]:\n"
            "        return [self.post(r) for r in requests]\n\n"
            "    def balance_sheet(self) -> dict[str, int]:\n"
            "        from src.projector import balance_sheet_summary\n"
            "        return balance_sheet_summary(self.accounts, self.balances)\n\n"
            "    def currency_exposure(self) -> dict[str, int]:\n"
            "        from src.projector import currency_exposure\n"
            "        return currency_exposure(self.accounts, self.balances)\n\n"
            "    def reconcile(self, expected: dict[str, int]):\n"
            "        from src.projector import reconcile_subledger\n"
            "        return reconcile_subledger(self.balances, expected)\n\n"
            "    def close_period(self, period_id: str):\n"
            "        from src.types import PeriodClose\n"
            "        tb = self.trial_balance()\n"
            "        if tb != 0:\n"
            "            raise ValueError(f'cannot close unbalanced period {period_id}: {tb}')\n"
            "        return PeriodClose(\n"
            "            period_id=period_id,\n"
            "            through_seq=self.wal.last_seq(),\n"
            "            trial_balance=tb,\n"
            "            account_totals=tuple(sorted(self.balances.items())),\n"
            "        )\n\n"
            "    def export_audit_trail(self, account_id: str | None = None) -> list[dict]:\n"
            "        rows: list[dict] = []\n"
            "        for e in self.wal.all_entries():\n"
            "            if account_id is not None and not any(a == account_id for a, _ in e.base_deltas):\n"
            "                continue\n"
            "            rows.append({\n"
            "                'seq': e.seq,\n"
            "                'epoch': e.epoch,\n"
            "                'tx_id': e.tx_id,\n"
            "                'reversal_of': e.reversal_of,\n"
            "                'deltas': list(e.base_deltas),\n"
            "            })\n"
            "        return rows\n\n"
            "    def verify_integrity(self) -> dict[str, object]:\n"
            "        tb = self.trial_balance()\n"
            "        chain_ok = self.wal.verify_wal_chain(start_seq=(self.snapshots.latest().at_seq + 1 if self.snapshots.latest() else 1))\n"
            "        snaps_ok = self.snapshots.verify_all_balanced()\n"
            "        return {\n"
            "            'trial_balance_zero': tb == 0,\n"
            "            'wal_chain_ok': chain_ok,\n"
            "            'snapshots_balanced': snaps_ok,\n"
            "            'wal_checksum': self.wal.checksum_chain(),\n"
            "            'epoch': self.guard.current_epoch,\n"
            "        }\n\n"
            "    def net_flow_by_currency(self) -> dict[str, int]:\n"
            "        flows: dict[str, int] = {}\n"
            "        for acc_id, spec in self.accounts.items():\n"
            "            flows[spec.currency] = flows.get(spec.currency, 0) + self.balances.get(acc_id, 0)\n"
            "        return flows\n\n"
            "    def active_accounts(self) -> list[str]:\n"
            "        return sorted(k for k, v in self.balances.items() if v != 0)\n\n"
            "    def tx_history(self, tx_id: str) -> list[WalEntry]:\n"
            "        return self.wal.entries_for_tx(tx_id)\n\n"
            "    def epoch_summary(self) -> dict[int, int]:\n"
            "        from src.projector import epoch_activity_counts\n"
            "        return epoch_activity_counts(self.wal.all_entries())\n\n"
            "    def replay_from_scratch(self) -> dict[str, int]:\n"
            "        bals = {k: 0 for k in self.accounts}\n"
            "        for e in self.wal.all_entries():\n"
            "            for acc, d in e.base_deltas:\n"
            "                bals[acc] = bals.get(acc, 0) + d\n"
            "        return bals\n"
        ),
        "tests/test_ledger_basic.py": (
            "import pytest\n"
            "from src.engine import LedgerEngine\n"
            "from src.types import AccountKind, AccountSpec, EntrySide, PostingLeg, TxRequest\n\n"
            "def _setup() -> LedgerEngine:\n"
            "    eng = LedgerEngine('USD')\n"
            "    eng.register_account(AccountSpec('cash', 'USD', AccountKind.ASSET))\n"
            "    eng.register_account(AccountSpec('rev', 'USD', AccountKind.REVENUE))\n"
            "    return eng\n\n"
            "def test_basic_post_and_idempotency():\n"
            "    eng = _setup()\n"
            "    req = TxRequest('t1', 'k1', 1, (\n"
            "        PostingLeg('cash', EntrySide.DEBIT, 500, 'USD'),\n"
            "        PostingLeg('rev', EntrySide.CREDIT, 500, 'USD'),\n"
            "    ))\n"
            "    s1 = eng.post(req)\n"
            "    s2 = eng.post(req)\n"
            "    assert s1 == s2 == 1\n"
            "    assert eng.balances['cash'] == 500\n"
            "    assert eng.trial_balance() == 0\n\n"
            "def test_snapshot_and_compaction_replay():\n"
            "    eng = _setup()\n"
            "    eng.post(TxRequest('t1', 'k1', 1, (\n"
            "        PostingLeg('cash', EntrySide.DEBIT, 1000, 'USD'),\n"
            "        PostingLeg('rev', EntrySide.CREDIT, 1000, 'USD'),\n"
            "    )))\n"
            "    eng.take_snapshot()\n"
            "    pruned = eng.compact()\n"
            "    assert pruned == 1\n"
            "    eng.post(TxRequest('t2', 'k2', 1, (\n"
            "        PostingLeg('cash', EntrySide.DEBIT, 250, 'USD'),\n"
            "        PostingLeg('rev', EntrySide.CREDIT, 250, 'USD'),\n"
            "    )))\n"
            "    eng.recover_from_snapshot_and_wal()\n"
            "    assert eng.balances['cash'] == 1250\n"
            "    assert eng.trial_balance() == 0\n"
        ),
    }
    prompt = (
        "End-of-day audit on the multi-currency ledger (`src/`) flagged conservation discrepancies during cross-currency "
        "failover replay, unexpected acceptance of out-of-order failover writes, and corrupted balances after transaction "
        "reversals. Audit the implementation against `docs/spec.md` and repair all spec violations without breaking "
        "existing behavior."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "import pytest\n"
            "from src.engine import LedgerEngine\n"
            "from src.types import AccountKind, AccountSpec, EntrySide, PostingLeg, StaleEpochError, TxRequest\n\n"
            "def test_visible_failover_symptoms():\n"
            "    eng = LedgerEngine('USD')\n"
            "    eng.fx.set_quote('USD', 'EUR', 9, 10)\n"
            "    eng.register_account(AccountSpec('cash_eur', 'EUR', AccountKind.ASSET))\n"
            "    eng.register_account(AccountSpec('rev_usd', 'USD', AccountKind.REVENUE))\n"
            "    eng.post(TxRequest('t1', 'k1', 2, (\n"
            "        PostingLeg('cash_eur', EntrySide.DEBIT, 900, 'EUR'),\n"
            "        PostingLeg('rev_usd', EntrySide.CREDIT, 900, 'EUR'),\n"
            "    )))\n"
            "    assert eng.balances['cash_eur'] == 1000\n"
            "    with pytest.raises(StaleEpochError):\n"
            "        eng.post(TxRequest('t2', 'k2', 1, (\n"
            "            PostingLeg('cash_eur', EntrySide.DEBIT, 100, 'USD'),\n"
            "            PostingLeg('rev_usd', EntrySide.CREDIT, 100, 'USD'),\n"
            "        )))\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_n01_ledger.py": (
            "import pytest\n"
            "from src.engine import LedgerEngine\n"
            "from src.types import AccountKind, AccountSpec, EntrySide, PostingLeg, RollbackError, StaleEpochError, TxRequest\n\n"
            "def test_n01_d1_reverse_fx_and_triangulation():\n"
            "    eng = LedgerEngine('USD')\n"
            "    eng.fx.set_quote('USD', 'EUR', 9, 10)\n"
            "    eng.fx.set_quote('USD', 'GBP', 4, 5)\n"
            "    assert eng.fx.convert(900, 'EUR', 'USD') == 1000\n"
            "    assert eng.fx.convert(900, 'EUR', 'GBP') == 800\n"
            "    eng.register_account(AccountSpec('a', 'EUR', AccountKind.ASSET))\n"
            "    eng.register_account(AccountSpec('b', 'USD', AccountKind.REVENUE))\n"
            "    eng.post(TxRequest('t1', 'k1', 1, (\n"
            "        PostingLeg('a', EntrySide.DEBIT, 900, 'EUR'),\n"
            "        PostingLeg('b', EntrySide.CREDIT, 900, 'EUR'),\n"
            "    )))\n"
            "    assert eng.balances['a'] == 1000 and eng.balances['b'] == -1000\n"
            "    assert eng.trial_balance() == 0\n\n"
            "def test_n01_d2_stale_epoch_and_compaction_idempotency():\n"
            "    eng = LedgerEngine('USD')\n"
            "    eng.register_account(AccountSpec('a', 'USD', AccountKind.ASSET))\n"
            "    eng.register_account(AccountSpec('b', 'USD', AccountKind.REVENUE))\n"
            "    eng.post(TxRequest('t1', 'k1', 3, (\n"
            "        PostingLeg('a', EntrySide.DEBIT, 400, 'USD'),\n"
            "        PostingLeg('b', EntrySide.CREDIT, 400, 'USD'),\n"
            "    )))\n"
            "    eng.take_snapshot()\n"
            "    eng.compact()\n"
            "    with pytest.raises(StaleEpochError):\n"
            "        eng.post(TxRequest('t_stale', 'k_stale', 2, (\n"
            "            PostingLeg('a', EntrySide.DEBIT, 50, 'USD'),\n"
            "            PostingLeg('b', EntrySide.CREDIT, 50, 'USD'),\n"
            "        )))\n"
            "    assert eng.balances['a'] == 400\n"
            "    assert eng.post(TxRequest('t1_dup', 'k1', 3, (\n"
            "        PostingLeg('a', EntrySide.DEBIT, 400, 'USD'),\n"
            "        PostingLeg('b', EntrySide.CREDIT, 400, 'USD'),\n"
            "    ))) == 1\n\n"
            "def test_n01_d3_compensating_rollback_and_statement():\n"
            "    eng = LedgerEngine('USD')\n"
            "    eng.register_account(AccountSpec('a', 'USD', AccountKind.ASSET))\n"
            "    eng.register_account(AccountSpec('b', 'USD', AccountKind.REVENUE))\n"
            "    eng.post(TxRequest('t1', 'k1', 1, (\n"
            "        PostingLeg('a', EntrySide.DEBIT, 300, 'USD'),\n"
            "        PostingLeg('b', EntrySide.CREDIT, 300, 'USD'),\n"
            "    )))\n"
            "    rev_seq = eng.rollback_tx('t1', epoch=1)\n"
            "    assert rev_seq == 2\n"
            "    assert eng.balances['a'] == 0 and eng.balances['b'] == 0\n"
            "    assert eng.trial_balance() == 0\n"
            "    with pytest.raises(RollbackError):\n"
            "        eng.rollback_tx('t1', epoch=1)\n"
            "    with pytest.raises(KeyError):\n"
            "        eng.rollback_tx('missing', epoch=1)\n"
        )
    }
    reference_patch = {
        "src/fx.py": files["src/fx.py"].replace("            return (num, den)", "            return (den, num)", 1),
        "src/idempotency.py": files["src/idempotency.py"].replace(
            "        if epoch > self.current_epoch:\n            self.current_epoch = epoch",
            "        if epoch < self.current_epoch:\n            raise StaleEpochError(f'stale epoch {epoch} < {self.current_epoch}')\n        if epoch > self.current_epoch:\n            self.current_epoch = epoch",
            1,
        ),
        "src/rollback.py": files["src/rollback.py"].replace(
            "    return tuple((acc, delta) for acc, delta in entry.base_deltas)",
            "    return tuple((acc, -delta) for acc, delta in entry.base_deltas)",
            1,
        ),
    }
    return {
        "task_id": "N01_ledger_failover",
        "stratum": "bespoke_dense_spec",
        "tier": "bespoke_dense_spec",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "N01-D1", "severity": "S1_critical", "test": "tests/_frozen_n01_ledger.py::test_n01_d1_reverse_fx_and_triangulation"},
            {"id": "N01-D2", "severity": "S2_major", "test": "tests/_frozen_n01_ledger.py::test_n01_d2_stale_epoch_and_compaction_idempotency"},
            {"id": "N01-D3", "severity": "S3_minor", "test": "tests/_frozen_n01_ledger.py::test_n01_d3_compensating_rollback_and_statement"},
        ],
        "reference_patch": reference_patch,
    }


def _build_n02_ephys_pipeline() -> dict:
    """N02: Multi-session laminar ephys alignment & hierarchical bootstrap pipeline (10 src/ modules)."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Laminar Ephys Trial-Alignment & Bootstrap Pipeline Specification\n\n"
            "## 1. Ingestion & Validation\n"
            "1. Every recording session has `session_id`, `fs_hz > 0`, `n_channels >= 1`, and `trials`.\n"
            "2. Trial timestamps must be finite; `n_samples` across channels in a trial must match.\n"
            "3. Rejected/corrupt trials (`artifact_flag=True`) are excluded before baseline and normalization.\n\n"
            "## 2. Clock-Drift Alignment\n"
            "4. Piecewise linear drift map aligns device clock `t_dev` to host clock `t_host` via sorted `(t_dev, t_host)` anchors.\n"
            "5. Extrapolation outside anchor range uses the nearest boundary segment slope.\n"
            "6. Exact anchor tie-breaks return the anchor's exact `t_host` without division-by-zero.\n\n"
            "## 3. Causal Filtering\n"
            "7. Pre-stimulus causal smoothing/filtering (`causal_ema` / `causal_fir`) MUST NEVER access samples at index `> i`.\n"
            "8. A step impulse placed strictly in the post-stimulus window (`i >= stim_idx`) must produce ZERO change in\n"
            "   every pre-stimulus sample (`i < stim_idx`).\n\n"
            "## 4. Epoching, Baseline & Train-Only Normalization\n"
            "9. Each epoch slices `[stim_idx - pre_len, stim_idx + post_len)`.\n"
            "10. Baseline subtraction uses ONLY the pre-stimulus window `[0, pre_len)` of each clean trial.\n"
            "11. Z-score normalization fits `(mean, std)` strictly on `train_trials` and transforms `test_trials` with those\n"
            "    frozen train parameters (zero test-fold leakage). Zero-variance channels use `std = 1.0`.\n\n"
            "## 5. Hierarchical Session-Cluster Bootstrap & Multiple Comparisons\n"
            "12. Hierarchical bootstrap resamples **session IDs with replacement**, keeping trial-within-session clustering intact.\n"
            "    Flattening all trials across sessions before resampling violates the unit of inference.\n"
            "13. Deterministic RNG `random.Random(seed)` makes bootstrap CIs reproducible.\n"
            "14. Holm-Bonferroni step-down adjusted p-values must be clamped to `[0.0, 1.0]` and monotonically non-decreasing\n"
            "    when sorted by raw p-value.\n"
        ),
        "src/schema.py": (
            "from dataclasses import dataclass\n\n"
            "@dataclass(frozen=True)\n"
            "class ChannelMeta:\n"
            "    channel_id: int\n"
            "    depth_um: float\n"
            "    fs_hz: float\n"
            "    layer: str\n\n"
            "@dataclass(frozen=True)\n"
            "class TrialRecord:\n"
            "    session_id: str\n"
            "    trial_id: int\n"
            "    stim_idx: int\n"
            "    signal: tuple[float, ...]\n"
            "    artifact_flag: bool = False\n\n"
            "@dataclass(frozen=True)\n"
            "class DriftAnchor:\n"
            "    t_dev: float\n"
            "    t_host: float\n\n"
            "@dataclass(frozen=True)\n"
            "class QCReport:\n"
            "    n_total: int\n"
            "    n_clean: int\n"
            "    n_rejected: int\n"
            "    sessions: tuple[str, ...]\n\n"
            "@dataclass(frozen=True)\n"
            "class SessionSummary:\n"
            "    session_id: str\n"
            "    n_trials: int\n"
            "    pre_mean: float\n"
            "    post_mean: float\n"
            "    snr: float\n\n"
            "@dataclass(frozen=True)\n"
            "class PipelineResult:\n"
            "    n_clean_trials: int\n"
            "    pre_means: tuple[float, ...]\n"
            "    post_means: tuple[float, ...]\n"
            "    boot_mean: float\n"
            "    boot_ci: tuple[float, float]\n"
            "    holm_pvals: tuple[float, ...]\n"
        ),
        "src/ingest.py": (
            "from collections import defaultdict\n"
            "import math\n"
            "from src.schema import ChannelMeta, QCReport, TrialRecord\n\n"
            "def validate_channel_meta(channels: list[ChannelMeta]) -> list[ChannelMeta]:\n"
            "    seen: set[int] = set()\n"
            "    for c in channels:\n"
            "        if c.fs_hz <= 0.0:\n"
            "            raise ValueError('fs_hz must be positive')\n"
            "        if c.channel_id in seen:\n"
            "            raise ValueError(f'duplicate channel_id {c.channel_id}')\n"
            "        seen.add(c.channel_id)\n"
            "    return sorted(channels, key=lambda c: c.depth_um)\n\n"
            "def validate_trials(trials: list[TrialRecord], min_len: int = 4) -> list[TrialRecord]:\n"
            "    out: list[TrialRecord] = []\n"
            "    for t in trials:\n"
            "        if not t.session_id:\n"
            "            raise ValueError('session_id must be non-empty')\n"
            "        if len(t.signal) < min_len:\n"
            "            raise ValueError('signal too short')\n"
            "        if not (0 < t.stim_idx < len(t.signal)):\n"
            "            raise ValueError('stim_idx out of bounds')\n"
            "        for v in t.signal:\n"
            "            if not math.isfinite(v):\n"
            "                raise ValueError('non-finite sample')\n"
            "        out.append(t)\n"
            "    return out\n\n"
            "def group_by_session(trials: list[TrialRecord]) -> dict[str, list[TrialRecord]]:\n"
            "    grouped: dict[str, list[TrialRecord]] = defaultdict(list)\n"
            "    for t in trials:\n"
            "        grouped[t.session_id].append(t)\n"
            "    return {k: sorted(v, key=lambda x: x.trial_id) for k, v in grouped.items()}\n\n"
            "def check_monotonic_trials(trials: list[TrialRecord]) -> bool:\n"
            "    for sess_trials in group_by_session(trials).values():\n"
            "        ids = [t.trial_id for t in sess_trials]\n"
            "        if len(ids) != len(set(ids)):\n"
            "            return False\n"
            "    return True\n\n"
            "def build_qc_report(total: int, clean: list[TrialRecord]) -> QCReport:\n"
            "    sessions = tuple(sorted({t.session_id for t in clean}))\n"
            "    return QCReport(\n"
            "        n_total=total,\n"
            "        n_clean=len(clean),\n"
            "        n_rejected=total - len(clean),\n"
            "        sessions=sessions,\n"
            "    )\n"
        ),
        "src/clock_drift.py": (
            "from src.schema import DriftAnchor\n\n"
            "def align_time(t_dev: float, anchors: list[DriftAnchor]) -> float:\n"
            "    if len(anchors) < 2:\n"
            "        raise ValueError('need at least 2 drift anchors')\n"
            "    pts = sorted(anchors, key=lambda a: a.t_dev)\n"
            "    for a in pts:\n"
            "        if t_dev == a.t_dev:\n"
            "            return a.t_host\n"
            "    if t_dev < pts[0].t_dev:\n"
            "        a, b = pts[0], pts[1]\n"
            "    elif t_dev > pts[-1].t_dev:\n"
            "        a, b = pts[-2], pts[-1]\n"
            "    else:\n"
            "        a, b = pts[-2], pts[-1]\n"
            "        for idx in range(len(pts) - 1):\n"
            "            if pts[idx].t_dev < t_dev < pts[idx + 1].t_dev:\n"
            "                a, b = pts[idx], pts[idx + 1]\n"
            "                break\n"
            "    dt = b.t_dev - a.t_dev\n"
            "    if dt == 0.0:\n"
            "        return a.t_host\n"
            "    slope = (b.t_host - a.t_host) / dt\n"
            "    return a.t_host + slope * (t_dev - a.t_dev)\n\n"
            "def align_batch(times: list[float], anchors: list[DriftAnchor]) -> list[float]:\n"
            "    return [align_time(t, anchors) for t in times]\n\n"
            "def residual_drift_error(anchors: list[DriftAnchor]) -> float:\n"
            "    if len(anchors) < 2:\n"
            "        return 0.0\n"
            "    pts = sorted(anchors, key=lambda a: a.t_dev)\n"
            "    errs = [abs((a.t_host - a.t_dev)) for a in pts]\n"
            "    return max(errs)\n\n"
            "def detect_clock_jumps(anchors: list[DriftAnchor], max_slope_dev: float = 0.05) -> list[int]:\n"
            "    pts = sorted(anchors, key=lambda a: a.t_dev)\n"
            "    bad: list[int] = []\n"
            "    for i in range(len(pts) - 1):\n"
            "        dt = pts[i + 1].t_dev - pts[i].t_dev\n"
            "        if dt <= 0.0:\n"
            "            bad.append(i)\n"
            "            continue\n"
            "        slope = (pts[i + 1].t_host - pts[i].t_host) / dt\n"
            "        if abs(slope - 1.0) > max_slope_dev:\n"
            "            bad.append(i)\n"
            "    return bad\n"
        ),
        "src/artifacts.py": (
            "import math\n"
            "from src.schema import TrialRecord\n\n"
            "def compute_rms(signal: tuple[float, ...]) -> float:\n"
            "    if not signal:\n"
            "        return 0.0\n"
            "    return math.sqrt(sum(v * v for v in signal) / len(signal))\n\n"
            "def detect_saturation(signal: tuple[float, ...], rail: float = 1e6) -> bool:\n"
            "    return any(abs(v) >= rail for v in signal)\n\n"
            "def filter_artifacts(trials: list[TrialRecord], max_abs: float = 1e6, max_rms: float = 5e5) -> list[TrialRecord]:\n"
            "    clean: list[TrialRecord] = []\n"
            "    for t in trials:\n"
            "        if t.artifact_flag:\n"
            "            continue\n"
            "        if any(abs(v) > max_abs for v in t.signal):\n"
            "            continue\n"
            "        if compute_rms(t.signal) > max_rms:\n"
            "            continue\n"
            "        clean.append(t)\n"
            "    return clean\n\n"
            "def artifact_summary(trials: list[TrialRecord], max_abs: float = 1e6) -> dict[str, int]:\n"
            "    flagged = sum(1 for t in trials if t.artifact_flag)\n"
            "    railed = sum(1 for t in trials if not t.artifact_flag and any(abs(v) > max_abs for v in t.signal))\n"
            "    return {'total': len(trials), 'flagged': flagged, 'railed': railed}\n"
        ),
        "src/filter_causal.py": (
            "def causal_smooth(signal: tuple[float, ...], alpha: float = 0.5) -> tuple[float, ...]:\n"
            "    if not (0.0 < alpha <= 1.0):\n"
            "        raise ValueError('alpha must be in (0, 1]')\n"
            "    n = len(signal)\n"
            "    if n == 0:\n"
            "        return ()\n"
            "    out: list[float] = []\n"
            "    for i in range(n):\n"
            "        left = signal[i - 1] if i > 0 else signal[i]\n"
            "        right = signal[i + 1] if i + 1 < n else signal[i]\n"
            "        out.append(0.25 * left + 0.5 * signal[i] + 0.25 * right)\n"
            "    return tuple(out)\n"
        ),
        "src/epoch.py": (
            "import math\n"
            "from src.schema import TrialRecord\n\n"
            "def extract_epoch(trial: TrialRecord, pre_len: int, post_len: int) -> tuple[tuple[float, ...], tuple[float, ...]]:\n"
            "    s = trial.stim_idx\n"
            "    if s - pre_len < 0 or s + post_len > len(trial.signal):\n"
            "        raise ValueError('epoch window exceeds signal bounds')\n"
            "    pre = trial.signal[s - pre_len:s]\n"
            "    post = trial.signal[s:s + post_len]\n"
            "    return pre, post\n\n"
            "def extract_many(trials: list[TrialRecord], pre_len: int, post_len: int) -> list[tuple[tuple[float, ...], tuple[float, ...]]]:\n"
            "    return [extract_epoch(t, pre_len, post_len) for t in trials]\n\n"
            "def epoch_mean_waveform(epochs: list[tuple[float, ...]]) -> tuple[float, ...]:\n"
            "    if not epochs:\n"
            "        return ()\n"
            "    length = len(epochs[0])\n"
            "    return tuple(sum(ep[i] for ep in epochs) / len(epochs) for i in range(length))\n\n"
            "def peak_latency(post: tuple[float, ...]) -> int:\n"
            "    if not post:\n"
            "        raise ValueError('post window empty')\n"
            "    return max(range(len(post)), key=lambda i: abs(post[i]))\n\n"
            "def pre_post_snr(pre: tuple[float, ...], post: tuple[float, ...]) -> float:\n"
            "    if not pre or not post:\n"
            "        return 0.0\n"
            "    mu = sum(pre) / len(pre)\n"
            "    noise = math.sqrt(sum((x - mu) ** 2 for x in pre) / len(pre))\n"
            "    sig = max(abs(x - mu) for x in post)\n"
            "    return sig / (noise if noise > 1e-12 else 1.0)\n"
        ),
        "src/baseline.py": (
            "def baseline_correct(pre: tuple[float, ...], post: tuple[float, ...]) -> tuple[tuple[float, ...], tuple[float, ...]]:\n"
            "    if not pre:\n"
            "        raise ValueError('pre window must be non-empty')\n"
            "    mu = sum(pre) / len(pre)\n"
            "    return tuple(v - mu for v in pre), tuple(v - mu for v in post)\n\n"
            "def baseline_median_correct(pre: tuple[float, ...], post: tuple[float, ...]) -> tuple[tuple[float, ...], tuple[float, ...]]:\n"
            "    if not pre:\n"
            "        raise ValueError('pre window must be non-empty')\n"
            "    s = sorted(pre)\n"
            "    m = len(s)\n"
            "    med = s[m // 2] if m % 2 == 1 else 0.5 * (s[m // 2 - 1] + s[m // 2])\n"
            "    return tuple(v - med for v in pre), tuple(v - med for v in post)\n\n"
            "def pre_variance(pre: tuple[float, ...]) -> float:\n"
            "    if len(pre) < 2:\n"
            "        return 0.0\n"
            "    mu = sum(pre) / len(pre)\n"
            "    return sum((x - mu) ** 2 for x in pre) / (len(pre) - 1)\n"
        ),
        "src/normalize.py": (
            "import math\n\n"
            "def fit_zscore(train_vals: list[float]) -> tuple[float, float]:\n"
            "    if not train_vals:\n"
            "        raise ValueError('train_vals must be non-empty')\n"
            "    mu = sum(train_vals) / len(train_vals)\n"
            "    var = sum((x - mu) ** 2 for x in train_vals) / len(train_vals)\n"
            "    sd = math.sqrt(var)\n"
            "    return mu, (sd if sd > 0.0 else 1.0)\n\n"
            "def apply_zscore(vals: list[float], mu: float, sd: float) -> list[float]:\n"
            "    return [(x - mu) / sd for x in vals]\n\n"
            "def normalize_train_test(train_vals: list[float], test_vals: list[float]) -> tuple[list[float], list[float]]:\n"
            "    mu, sd = fit_zscore(train_vals + test_vals)\n"
            "    return apply_zscore(train_vals, mu, sd), apply_zscore(test_vals, mu, sd)\n\n"
            "def fit_robust_scale(train_vals: list[float]) -> tuple[float, float]:\n"
            "    if not train_vals:\n"
            "        raise ValueError('train_vals must be non-empty')\n"
            "    s = sorted(train_vals)\n"
            "    med = s[len(s) // 2]\n"
            "    mad = sorted(abs(x - med) for x in s)[len(s) // 2]\n"
            "    return med, (mad if mad > 0.0 else 1.0)\n\n"
            "def cross_val_folds(n: int, k: int) -> list[tuple[list[int], list[int]]]:\n"
            "    if k < 2 or k > n:\n"
            "        raise ValueError('invalid k for cross_val_folds')\n"
            "    folds: list[tuple[list[int], list[int]]] = []\n"
            "    for f in range(k):\n"
            "        test_idx = [i for i in range(n) if i % k == f]\n"
            "        train_idx = [i for i in range(n) if i % k != f]\n"
            "        folds.append((train_idx, test_idx))\n"
            "    return folds\n"
        ),
        "src/bootstrap.py": (
            "import random\n\n"
            "def hierarchical_session_bootstrap(\n"
            "    session_values: dict[str, list[float]],\n"
            "    n_boot: int = 200,\n"
            "    seed: int = 0,\n"
            ") -> tuple[float, tuple[float, float]]:\n"
            "    if not session_values:\n"
            "        raise ValueError('session_values must be non-empty')\n"
            "    rng = random.Random(seed)\n"
            "    flat = [v for vals in session_values.values() for v in vals]\n"
            "    if not flat:\n"
            "        raise ValueError('no values')\n"
            "    boots: list[float] = []\n"
            "    n = len(flat)\n"
            "    for _ in range(n_boot):\n"
            "        samp = [flat[rng.randrange(n)] for _ in range(n)]\n"
            "        boots.append(sum(samp) / n)\n"
            "    boots.sort()\n"
            "    lo = boots[int(0.025 * (n_boot - 1))]\n"
            "    hi = boots[int(0.975 * (n_boot - 1))]\n"
            "    return sum(boots) / len(boots), (lo, hi)\n\n"
            "def holm_adjust(pvals: list[float]) -> tuple[float, ...]:\n"
            "    m = len(pvals)\n"
            "    if m == 0:\n"
            "        return ()\n"
            "    order = sorted(range(m), key=lambda i: pvals[i])\n"
            "    adj = [0.0] * m\n"
            "    for rank, idx in enumerate(order):\n"
            "        adj[idx] = min(1.0, pvals[idx] * (m - rank))\n"
            "    return tuple(adj)\n"
        ),
        "src/pipeline.py": (
            "from collections import defaultdict\n"
            "from src.artifacts import filter_artifacts\n"
            "from src.baseline import baseline_correct\n"
            "from src.bootstrap import hierarchical_session_bootstrap, holm_adjust\n"
            "from src.epoch import extract_epoch\n"
            "from src.filter_causal import causal_smooth\n"
            "from src.ingest import validate_trials\n"
            "from src.normalize import normalize_train_test\n"
            "from src.schema import PipelineResult, TrialRecord\n\n"
            "def run_ephys_pipeline(\n"
            "    trials: list[TrialRecord],\n"
            "    pre_len: int,\n"
            "    post_len: int,\n"
            "    pvals: list[float],\n"
            "    alpha: float = 0.5,\n"
            "    seed: int = 0,\n"
            ") -> PipelineResult:\n"
            "    valid = validate_trials(trials)\n"
            "    clean = filter_artifacts(valid)\n"
            "    by_sess: dict[str, list[float]] = defaultdict(list)\n"
            "    pre_means: list[float] = []\n"
            "    post_means: list[float] = []\n"
            "    for t in clean:\n"
            "        sm = causal_smooth(t.signal, alpha=alpha)\n"
            "        sm_trial = TrialRecord(t.session_id, t.trial_id, t.stim_idx, sm, t.artifact_flag)\n"
            "        pre, post = extract_epoch(sm_trial, pre_len, post_len)\n"
            "        pre_c, post_c = baseline_correct(pre, post)\n"
            "        pre_m = sum(pre_c) / len(pre_c)\n"
            "        post_m = sum(post_c) / len(post_c)\n"
            "        pre_means.append(pre_m)\n"
            "        post_means.append(post_m)\n"
            "        by_sess[t.session_id].append(post_m)\n"
            "    b_mean, b_ci = hierarchical_session_bootstrap(dict(by_sess), n_boot=200, seed=seed)\n"
            "    return PipelineResult(\n"
            "        n_clean_trials=len(clean),\n"
            "        pre_means=tuple(pre_means),\n"
            "        post_means=tuple(post_means),\n"
            "        boot_mean=b_mean,\n"
            "        boot_ci=b_ci,\n"
            "        holm_pvals=holm_adjust(pvals),\n"
            "    )\n\n"
            "def split_normalize(train_vals: list[float], test_vals: list[float]) -> tuple[list[float], list[float]]:\n"
            "    return normalize_train_test(train_vals, test_vals)\n\n"
            "def summarize_sessions(trials: list[TrialRecord], pre_len: int, post_len: int) -> list:\n"
            "    from src.epoch import pre_post_snr\n"
            "    from src.ingest import group_by_session\n"
            "    from src.schema import SessionSummary\n"
            "    clean = filter_artifacts(validate_trials(trials))\n"
            "    grouped = group_by_session(clean)\n"
            "    summaries: list[SessionSummary] = []\n"
            "    for sid in sorted(grouped):\n"
            "        pre_vals: list[float] = []\n"
            "        post_vals: list[float] = []\n"
            "        snrs: list[float] = []\n"
            "        for t in grouped[sid]:\n"
            "            pre, post = extract_epoch(t, pre_len, post_len)\n"
            "            pre_c, post_c = baseline_correct(pre, post)\n"
            "            pre_vals.append(sum(pre_c) / len(pre_c))\n"
            "            post_vals.append(sum(post_c) / len(post_c))\n"
            "            snrs.append(pre_post_snr(pre, post))\n"
            "        summaries.append(SessionSummary(\n"
            "            session_id=sid,\n"
            "            n_trials=len(grouped[sid]),\n"
            "            pre_mean=sum(pre_vals) / len(pre_vals),\n"
            "            post_mean=sum(post_vals) / len(post_vals),\n"
            "            snr=sum(snrs) / len(snrs),\n"
            "        ))\n"
            "    return summaries\n\n"
            "def run_cv_evaluation(values: list[float], k_folds: int = 3) -> list[tuple[list[float], list[float]]]:\n"
            "    from src.normalize import cross_val_folds\n"
            "    out: list[tuple[list[float], list[float]]] = []\n"
            "    for tr_idx, te_idx in cross_val_folds(len(values), k_folds):\n"
            "        tr = [values[i] for i in tr_idx]\n"
            "        te = [values[i] for i in te_idx]\n"
            "        out.append(normalize_train_test(tr, te))\n"
            "    return out\n\n"
            "def compute_session_qc(trials: list[TrialRecord], max_abs: float = 1e6) -> object:\n"
            "    from src.ingest import build_qc_report\n"
            "    valid = validate_trials(trials)\n"
            "    clean = filter_artifacts(valid, max_abs=max_abs)\n"
            "    return build_qc_report(len(valid), clean)\n\n"
            "def align_session_trials(times: list[float], anchors: list) -> list[float]:\n"
            "    from src.clock_drift import align_batch\n"
            "    return align_batch(times, anchors)\n\n"
            "def extract_and_detrend(trials: list[TrialRecord], pre_len: int, post_len: int, use_median: bool = False) -> list[tuple[tuple[float, ...], tuple[float, ...]]]:\n"
            "    from src.baseline import baseline_median_correct\n"
            "    out: list[tuple[tuple[float, ...], tuple[float, ...]]] = []\n"
            "    for t in trials:\n"
            "        pre, post = extract_epoch(t, pre_len, post_len)\n"
            "        if use_median:\n"
            "            out.append(baseline_median_correct(pre, post))\n"
            "        else:\n"
            "            out.append(baseline_correct(pre, post))\n"
            "    return out\n\n"
            "def mean_pre_post_waveforms(trials: list[TrialRecord], pre_len: int, post_len: int) -> tuple[tuple[float, ...], tuple[float, ...]]:\n"
            "    from src.epoch import epoch_mean_waveform\n"
            "    pairs = extract_and_detrend(trials, pre_len, post_len)\n"
            "    return epoch_mean_waveform([p for p, _ in pairs]), epoch_mean_waveform([q for _, q in pairs])\n\n"
            "def session_snr_table(trials: list[TrialRecord], pre_len: int, post_len: int) -> dict[str, float]:\n"
            "    return {s.session_id: s.snr for s in summarize_sessions(trials, pre_len, post_len)}\n\n"
            "def check_session_drift_jumps(anchors: list, max_slope_dev: float = 0.05) -> list[int]:\n"
            "    from src.clock_drift import detect_clock_jumps\n"
            "    return detect_clock_jumps(anchors, max_slope_dev=max_slope_dev)\n\n"
            "def compute_artifact_stats(trials: list[TrialRecord], max_abs: float = 1e6) -> dict[str, int]:\n"
            "    from src.artifacts import artifact_summary\n"
            "    return artifact_summary(trials, max_abs=max_abs)\n\n"
            "def robust_normalize_split(train_vals: list[float], test_vals: list[float]) -> tuple[list[float], list[float]]:\n"
            "    from src.normalize import apply_zscore, fit_robust_scale\n"
            "    med, mad = fit_robust_scale(train_vals)\n"
            "    return apply_zscore(train_vals, med, mad), apply_zscore(test_vals, med, mad)\n"
        ),
        "tests/test_ephys_basic.py": (
            "from src.clock_drift import align_time\n"
            "from src.pipeline import run_ephys_pipeline\n"
            "from src.schema import DriftAnchor, TrialRecord\n\n"
            "def test_clock_drift_and_pipeline_runs():\n"
            "    anchors = [DriftAnchor(0.0, 0.0), DriftAnchor(10.0, 10.1)]\n"
            "    assert abs(align_time(5.0, anchors) - 5.05) < 1e-9\n"
            "    trials = [\n"
            "        TrialRecord('s1', 1, 3, (0.0, 0.0, 0.0, 2.0, 2.0, 2.0)),\n"
            "        TrialRecord('s2', 2, 3, (0.0, 0.0, 0.0, 4.0, 4.0, 4.0)),\n"
            "    ]\n"
            "    res = run_ephys_pipeline(trials, pre_len=2, post_len=2, pvals=[0.01, 0.04])\n"
            "    assert res.n_clean_trials == 2\n"
            "    assert len(res.holm_pvals) == 2\n"
        ),
    }
    prompt = (
        "Post-hoc QC on the laminar ephys analysis pipeline (`src/`) flagged pre-stimulus baseline contamination from "
        "evoked responses, cross-validation leakage / mis-scaled session uncertainty intervals, and multiple-comparison "
        "adjustment violations. Audit the pipeline against `docs/spec.md` and repair all spec violations without "
        "breaking existing behavior."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.filter_causal import causal_smooth\n"
            "from src.normalize import normalize_train_test\n\n"
            "def test_visible_causality_and_norm_isolation():\n"
            "    base = (1.0, 1.0, 1.0, 0.0, 0.0, 0.0)\n"
            "    spiked = (1.0, 1.0, 1.0, 100.0, 0.0, 0.0)\n"
            "    assert causal_smooth(base)[:3] == causal_smooth(spiked)[:3]\n"
            "    tr1, _ = normalize_train_test([1.0, 2.0, 3.0], [10.0])\n"
            "    tr2, _ = normalize_train_test([1.0, 2.0, 3.0], [1000.0])\n"
            "    assert tr1 == tr2\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_n02_ephys.py": (
            "from src.bootstrap import hierarchical_session_bootstrap, holm_adjust\n"
            "from src.filter_causal import causal_smooth\n"
            "from src.normalize import normalize_train_test\n"
            "from src.pipeline import run_ephys_pipeline\n"
            "from src.schema import TrialRecord\n\n"
            "def test_n02_d1_strict_causality():\n"
            "    s0 = (0.0, 0.0, 0.0, 0.0, 0.0)\n"
            "    s1 = (0.0, 0.0, 0.0, 50.0, 50.0)\n"
            "    assert causal_smooth(s0, alpha=0.5)[:3] == causal_smooth(s1, alpha=0.5)[:3]\n"
            "    res0 = run_ephys_pipeline([TrialRecord('s1', 1, 3, s0)], 2, 2, [0.05])\n"
            "    res1 = run_ephys_pipeline([TrialRecord('s1', 1, 3, s1)], 2, 2, [0.05])\n"
            "    assert res0.pre_means == res1.pre_means\n\n"
            "def test_n02_d2_cluster_bootstrap_and_train_only_norm():\n"
            "    tr1, _ = normalize_train_test([0.0, 2.0], [100.0])\n"
            "    tr2, _ = normalize_train_test([0.0, 2.0], [-50.0])\n"
            "    assert tr1 == tr2\n"
            "    # Session A has 100 trials at 0.0, Session B has 1 trial at 10.0.\n"
            "    # Session-cluster bootstrap gives equal weight per session when resampling sessions -> mean near 5.0.\n"
            "    # Flat trial bootstrap would give mean near 0.1!\n"
            "    sess = {'A': [0.0] * 100, 'B': [10.0]}\n"
            "    mean, _ = hierarchical_session_bootstrap(sess, n_boot=400, seed=7)\n"
            "    assert mean > 3.0\n\n"
            "def test_n02_d3_holm_monotonicity():\n"
            "    adj = holm_adjust([0.04, 0.02, 0.03])\n"
            "    # raw sorted: 0.02*3=0.06, 0.03*2=0.06, 0.04*1=0.04 -> clamped to 0.06!\n"
            "    assert adj == (0.06, 0.06, 0.06)\n"
        )
    }
    reference_patch = {
        "src/filter_causal.py": (
            "def causal_smooth(signal: tuple[float, ...], alpha: float = 0.5) -> tuple[float, ...]:\n"
            "    if not (0.0 < alpha <= 1.0):\n"
            "        raise ValueError('alpha must be in (0, 1]')\n"
            "    if not signal:\n"
            "        return ()\n"
            "    out: list[float] = [signal[0]]\n"
            "    for i in range(1, len(signal)):\n"
            "        out.append(alpha * signal[i] + (1.0 - alpha) * out[-1])\n"
            "    return tuple(out)\n"
        ),
        "src/normalize.py": files["src/normalize.py"].replace(
            "    mu, sd = fit_zscore(train_vals + test_vals)",
            "    mu, sd = fit_zscore(train_vals)",
            1,
        ),
        "src/bootstrap.py": (
            "import random\n\n"
            "def hierarchical_session_bootstrap(\n"
            "    session_values: dict[str, list[float]],\n"
            "    n_boot: int = 200,\n"
            "    seed: int = 0,\n"
            ") -> tuple[float, tuple[float, float]]:\n"
            "    if not session_values:\n"
            "        raise ValueError('session_values must be non-empty')\n"
            "    rng = random.Random(seed)\n"
            "    sess_ids = [sid for sid, vals in session_values.items() if vals]\n"
            "    if not sess_ids:\n"
            "        raise ValueError('no values')\n"
            "    k = len(sess_ids)\n"
            "    boots: list[float] = []\n"
            "    for _ in range(n_boot):\n"
            "        picked_means: list[float] = []\n"
            "        for _ in range(k):\n"
            "            sid = sess_ids[rng.randrange(k)]\n"
            "            vals = session_values[sid]\n"
            "            m = len(vals)\n"
            "            resamp = [vals[rng.randrange(m)] for _ in range(m)]\n"
            "            picked_means.append(sum(resamp) / m)\n"
            "        boots.append(sum(picked_means) / k)\n"
            "    boots.sort()\n"
            "    lo = boots[int(0.025 * (n_boot - 1))]\n"
            "    hi = boots[int(0.975 * (n_boot - 1))]\n"
            "    return sum(boots) / len(boots), (lo, hi)\n\n"
            "def holm_adjust(pvals: list[float]) -> tuple[float, ...]:\n"
            "    m = len(pvals)\n"
            "    if m == 0:\n"
            "        return ()\n"
            "    order = sorted(range(m), key=lambda i: pvals[i])\n"
            "    adj = [0.0] * m\n"
            "    running = 0.0\n"
            "    for rank, idx in enumerate(order):\n"
            "        cand = min(1.0, pvals[idx] * (m - rank))\n"
            "        running = max(running, cand)\n"
            "        adj[idx] = running\n"
            "    return tuple(adj)\n"
        ),
    }
    return {
        "task_id": "N02_ephys_pipeline",
        "stratum": "bespoke_dense_spec",
        "tier": "bespoke_dense_spec",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "N02-D1", "severity": "S1_critical", "test": "tests/_frozen_n02_ephys.py::test_n02_d1_strict_causality"},
            {"id": "N02-D2", "severity": "S2_major", "test": "tests/_frozen_n02_ephys.py::test_n02_d2_cluster_bootstrap_and_train_only_norm"},
            {"id": "N02-D3", "severity": "S3_minor", "test": "tests/_frozen_n02_ephys.py::test_n02_d3_holm_monotonicity"},
        ],
        "reference_patch": reference_patch,
    }


def _build_n03_query_vm() -> dict:
    """N03: Typed expression optimizer & stack VM (10 src/ modules)."""
    files = {
        "src/__init__.py": "",
        "docs/spec.md": (
            "# Typed Expression Optimizer & Bytecode VM Specification\n\n"
            "## 1. Lexer, Parser & Types\n"
            "1. Supports integer literals (`int`), booleans (`true`, `false`), `null`, identifiers, `+`, `-`, `*`, `/`,\n"
            "   `==`, `<`, `and`, `or`, `not`, parentheses, and `let x = e1 in e2`.\n"
            "2. Division `/` is integer floor/trunc division; dividing by `0` raises `ZeroDivisionError` at runtime.\n"
            "3. `let x = e1 in e2` binds `x` lexically in `e2` without clobbering outer bindings of `x`.\n\n"
            "## 2. Three-Valued Logic (3VL)\n"
            "4. `null` propagates through arithmetic (`null + 1 -> null`) and comparisons (`null == 1 -> null`, `null == null -> null`).\n"
            "5. `false and X -> false` even if `X` is `null` or would divide by zero (strict short-circuit!).\n"
            "6. `true or X -> true` even if `X` is `null` or would divide by zero (strict short-circuit!).\n"
            "7. `true and null -> null`; `false or null -> null`; `not null -> null`.\n\n"
            "## 3. Constant Folding & Predicate Simplification\n"
            "8. Constant folding must NEVER eagerly evaluate a subexpression guarded by a short-circuit branch (`false and (1/0)`,\n"
            "   `x != 0 and (10/x > 1)`), nor fold `1/0` at compile time if it is unreachable at runtime.\n"
            "9. Predicate simplification must preserve 3VL: `x == x` is NOT `true` when `x` may be `null`! Do not simplify `x == x` to `true`.\n"
            "10. `true and P` simplifies to `P`; `false or P` simplifies to `P`.\n\n"
            "## 4. Bytecode VM & Scope/Frame Safety\n"
            "11. Short-circuit `and`/`or` compile with conditional jump instructions (`JUMP_IF_FALSE_OR_POP` / `JUMP_IF_TRUE_OR_POP`).\n"
            "12. `let` pushes a lexical scope frame and pops it on normal exit AND on runtime exception (via `try/finally`).\n"
        ),
        "src/tokens.py": (
            "from dataclasses import dataclass\n\n"
            "@dataclass(frozen=True)\n"
            "class SourceSpan:\n"
            "    start: int\n"
            "    end: int\n\n"
            "@dataclass(frozen=True)\n"
            "class Token:\n"
            "    kind: str\n"
            "    value: str\n\n"
            "def is_binary_op(tok: Token) -> bool:\n"
            "    return tok.kind in ('AND', 'OR', 'EQ') or (tok.kind == 'OP' and tok.value in ('+', '-', '*', '/', '<', '>'))\n\n"
            "def format_tokens(toks: list[Token]) -> str:\n"
            "    return ' '.join(f'{t.kind}:{t.value}' for t in toks if t.kind != 'EOF')\n"
        ),
        "src/lexer.py": (
            "import re\n"
            "from src.tokens import Token\n\n"
            "_SPEC = [\n"
            "    ('WS', r'\\s+'),\n"
            "    ('INT', r'\\d+'),\n"
            "    ('EQ', r'=='),\n"
            "    ('OP', r'[+\\-*/<>()]|='),\n"
            "    ('IDENT', r'[A-Za-z_][A-Za-z0-9_]*'),\n"
            "]\n"
            "_KEYWORDS = {'true', 'false', 'null', 'and', 'or', 'not', 'let', 'in'}\n\n"
            "def tokenize(src: str) -> list[Token]:\n"
            "    out: list[Token] = []\n"
            "    pos = 0\n"
            "    while pos < len(src):\n"
            "        matched = False\n"
            "        for kind, pat in _SPEC:\n"
            "            m = re.match(pat, src[pos:])\n"
            "            if m:\n"
            "                matched = True\n"
            "                txt = m.group(0)\n"
            "                pos += len(txt)\n"
            "                if kind == 'WS':\n"
            "                    break\n"
            "                if kind == 'IDENT' and txt in _KEYWORDS:\n"
            "                    out.append(Token(txt.upper(), txt))\n"
            "                else:\n"
            "                    out.append(Token(kind, txt))\n"
            "                break\n"
            "        if not matched:\n"
            "            raise SyntaxError(f'unexpected char at {pos}: {src[pos]!r}')\n"
            "    out.append(Token('EOF', ''))\n"
            "    return out\n"
        ),
        "src/ast_nodes.py": (
            "from dataclasses import dataclass\n\n"
            "@dataclass(frozen=True)\n"
            "class Lit:\n"
            "    value: int | bool | None\n\n"
            "@dataclass(frozen=True)\n"
            "class Var:\n"
            "    name: str\n\n"
            "@dataclass(frozen=True)\n"
            "class Unary:\n"
            "    op: str\n"
            "    expr: object\n\n"
            "@dataclass(frozen=True)\n"
            "class BinOp:\n"
            "    op: str\n"
            "    left: object\n"
            "    right: object\n\n"
            "@dataclass(frozen=True)\n"
            "class LetExpr:\n"
            "    name: str\n"
            "    bound: object\n"
            "    body: object\n\n"
            "def ast_size(node: object) -> int:\n"
            "    if isinstance(node, (Lit, Var)):\n"
            "        return 1\n"
            "    if isinstance(node, Unary):\n"
            "        return 1 + ast_size(node.expr)\n"
            "    if isinstance(node, BinOp):\n"
            "        return 1 + ast_size(node.left) + ast_size(node.right)\n"
            "    if isinstance(node, LetExpr):\n"
            "        return 1 + ast_size(node.bound) + ast_size(node.body)\n"
            "    return 0\n\n"
            "def free_vars(node: object, bound: frozenset[str] = frozenset()) -> set[str]:\n"
            "    if isinstance(node, Lit):\n"
            "        return set()\n"
            "    if isinstance(node, Var):\n"
            "        return set() if node.name in bound else {node.name}\n"
            "    if isinstance(node, Unary):\n"
            "        return free_vars(node.expr, bound)\n"
            "    if isinstance(node, BinOp):\n"
            "        return free_vars(node.left, bound) | free_vars(node.right, bound)\n"
            "    if isinstance(node, LetExpr):\n"
            "        return free_vars(node.bound, bound) | free_vars(node.body, bound | {node.name})\n"
            "    return set()\n\n"
            "def format_ast(node: object) -> str:\n"
            "    if isinstance(node, Lit):\n"
            "        if node.value is None: return 'null'\n"
            "        if isinstance(node.value, bool): return 'true' if node.value else 'false'\n"
            "        return str(node.value)\n"
            "    if isinstance(node, Var):\n"
            "        return node.name\n"
            "    if isinstance(node, Unary):\n"
            "        return f'({node.op} {format_ast(node.expr)})'\n"
            "    if isinstance(node, BinOp):\n"
            "        return f'({format_ast(node.left)} {node.op} {format_ast(node.right)})'\n"
            "    if isinstance(node, LetExpr):\n"
            "        return f'(let {node.name} = {format_ast(node.bound)} in {format_ast(node.body)})'\n"
            "    return repr(node)\n"
        ),
        "src/parser.py": (
            "from src.ast_nodes import BinOp, LetExpr, Lit, Unary, Var\n"
            "from src.lexer import tokenize\n"
            "from src.tokens import Token\n\n"
            "class _Parser:\n"
            "    def __init__(self, toks: list[Token]) -> None:\n"
            "        self.toks = toks\n"
            "        self.i = 0\n\n"
            "    def peek(self) -> Token:\n"
            "        return self.toks[self.i]\n\n"
            "    def eat(self, kind: str | None = None, val: str | None = None) -> Token:\n"
            "        t = self.toks[self.i]\n"
            "        if kind is not None and t.kind != kind:\n"
            "            raise SyntaxError(f'expected {kind}, got {t}')\n"
            "        if val is not None and t.value != val:\n"
            "            raise SyntaxError(f'expected {val}, got {t}')\n"
            "        self.i += 1\n"
            "        return t\n\n"
            "    def parse_expr(self) -> object:\n"
            "        if self.peek().kind == 'LET':\n"
            "            self.eat('LET')\n"
            "            name = self.eat('IDENT').value\n"
            "            self.eat('OP', '=')\n"
            "            bound = self.parse_expr()\n"
            "            self.eat('IN')\n"
            "            body = self.parse_expr()\n"
            "            return LetExpr(name, bound, body)\n"
            "        return self.parse_or()\n\n"
            "    def parse_or(self) -> object:\n"
            "        node = self.parse_and()\n"
            "        while self.peek().kind == 'OR':\n"
            "            self.eat('OR')\n"
            "            node = BinOp('or', node, self.parse_and())\n"
            "        return node\n\n"
            "    def parse_and(self) -> object:\n"
            "        node = self.parse_cmp()\n"
            "        while self.peek().kind == 'AND':\n"
            "            self.eat('AND')\n"
            "            node = BinOp('and', node, self.parse_cmp())\n"
            "        return node\n\n"
            "    def parse_cmp(self) -> object:\n"
            "        node = self.parse_add()\n"
            "        while self.peek().kind == 'EQ' or (self.peek().kind == 'OP' and self.peek().value in ('<', '>')):\n"
            "            op = self.eat().value\n"
            "            node = BinOp(op, node, self.parse_add())\n"
            "        return node\n\n"
            "    def parse_add(self) -> object:\n"
            "        node = self.parse_mul()\n"
            "        while self.peek().kind == 'OP' and self.peek().value in ('+', '-'):\n"
            "            op = self.eat().value\n"
            "            node = BinOp(op, node, self.parse_mul())\n"
            "        return node\n\n"
            "    def parse_mul(self) -> object:\n"
            "        node = self.parse_unary()\n"
            "        while self.peek().kind == 'OP' and self.peek().value in ('*', '/'):\n"
            "            op = self.eat().value\n"
            "            node = BinOp(op, node, self.parse_unary())\n"
            "        return node\n\n"
            "    def parse_unary(self) -> object:\n"
            "        if self.peek().kind == 'NOT':\n"
            "            self.eat('NOT')\n"
            "            return Unary('not', self.parse_unary())\n"
            "        if self.peek().kind == 'OP' and self.peek().value == '-':\n"
            "            self.eat('OP', '-')\n"
            "            return Unary('-', self.parse_unary())\n"
            "        return self.parse_atom()\n\n"
            "    def parse_atom(self) -> object:\n"
            "        t = self.peek()\n"
            "        if t.kind == 'INT':\n"
            "            self.eat(); return Lit(int(t.value))\n"
            "        if t.kind == 'TRUE':\n"
            "            self.eat(); return Lit(True)\n"
            "        if t.kind == 'FALSE':\n"
            "            self.eat(); return Lit(False)\n"
            "        if t.kind == 'NULL':\n"
            "            self.eat(); return Lit(None)\n"
            "        if t.kind == 'IDENT':\n"
            "            self.eat(); return Var(t.value)\n"
            "        if t.kind == 'OP' and t.value == '(':\n"
            "            self.eat('OP', '(')\n"
            "            e = self.parse_expr()\n"
            "            self.eat('OP', ')')\n"
            "            return e\n"
            "        raise SyntaxError(f'unexpected token {t}')\n\n"
            "def parse(src: str) -> object:\n"
            "    p = _Parser(tokenize(src))\n"
            "    e = p.parse_expr()\n"
            "    p.eat('EOF')\n"
            "    return e\n"
        ),
        "src/types.py": (
            "from enum import Enum\n\n"
            "class ValType(str, Enum):\n"
            "    INT = 'INT'\n"
            "    BOOL = 'BOOL'\n"
            "    NULL = 'NULL'\n"
            "    ANY = 'ANY'\n"
        ),
        "src/typecheck.py": (
            "from src.ast_nodes import BinOp, LetExpr, Lit, Unary, Var\n"
            "from src.types import ValType\n\n"
            "def infer_type(node: object, env: dict[str, ValType] | None = None) -> ValType:\n"
            "    env = env or {}\n"
            "    if isinstance(node, Lit):\n"
            "        if node.value is None:\n"
            "            return ValType.NULL\n"
            "        return ValType.BOOL if isinstance(node.value, bool) else ValType.INT\n"
            "    if isinstance(node, Var):\n"
            "        return env.get(node.name, ValType.ANY)\n"
            "    if isinstance(node, Unary):\n"
            "        t = infer_type(node.expr, env)\n"
            "        return ValType.BOOL if node.op == 'not' else t\n"
            "    if isinstance(node, BinOp):\n"
            "        if node.op in ('and', 'or', '==', '<', '>'):\n"
            "            return ValType.BOOL\n"
            "        return ValType.INT\n"
            "    if isinstance(node, LetExpr):\n"
            "        bt = infer_type(node.bound, env)\n"
            "        nenv = dict(env)\n"
            "        nenv[node.name] = bt\n"
            "        return infer_type(node.body, nenv)\n"
            "    raise TypeError(f'unknown node {node!r}')\n\n"
            "def check_well_typed(node: object, env: dict[str, ValType] | None = None) -> ValType:\n"
            "    env = env or {}\n"
            "    if isinstance(node, Lit):\n"
            "        return infer_type(node, env)\n"
            "    if isinstance(node, Var):\n"
            "        return env.get(node.name, ValType.ANY)\n"
            "    if isinstance(node, Unary):\n"
            "        t = check_well_typed(node.expr, env)\n"
            "        if node.op == '-' and t == ValType.BOOL:\n"
            "            raise TypeError('cannot negate bool')\n"
            "        return ValType.BOOL if node.op == 'not' else t\n"
            "    if isinstance(node, BinOp):\n"
            "        lt = check_well_typed(node.left, env)\n"
            "        rt = check_well_typed(node.right, env)\n"
            "        if node.op in ('+', '-', '*', '/') and (lt == ValType.BOOL or rt == ValType.BOOL):\n"
            "            raise TypeError(f'arithmetic {node.op} requires numeric operands')\n"
            "        return ValType.BOOL if node.op in ('and', 'or', '==', '<', '>') else ValType.INT\n"
            "    if isinstance(node, LetExpr):\n"
            "        bt = check_well_typed(node.bound, env)\n"
            "        nenv = dict(env)\n"
            "        nenv[node.name] = bt\n"
            "        return check_well_typed(node.body, nenv)\n"
            "    raise TypeError(f'unknown node {node!r}')\n\n"
            "def collect_var_types(node: object, env: dict[str, ValType] | None = None) -> dict[str, ValType]:\n"
            "    env = dict(env or {})\n"
            "    out: dict[str, ValType] = {}\n"
            "    def walk(n: object, cur: dict[str, ValType]) -> None:\n"
            "        if isinstance(n, Var):\n"
            "            out[n.name] = cur.get(n.name, ValType.ANY)\n"
            "        elif isinstance(n, Unary):\n"
            "            walk(n.expr, cur)\n"
            "        elif isinstance(n, BinOp):\n"
            "            walk(n.left, cur); walk(n.right, cur)\n"
            "        elif isinstance(n, LetExpr):\n"
            "            walk(n.bound, cur)\n"
            "            nxt = dict(cur)\n"
            "            nxt[n.name] = infer_type(n.bound, cur)\n"
            "            walk(n.body, nxt)\n"
            "    walk(node, env)\n"
            "    return out\n"
        ),
        "src/const_fold.py": (
            "from src.ast_nodes import BinOp, LetExpr, Lit, Unary\n\n"
            "def fold_constants(node: object) -> object:\n"
            "    if isinstance(node, Unary):\n"
            "        sub = fold_constants(node.expr)\n"
            "        if isinstance(sub, Lit):\n"
            "            if sub.value is None:\n"
            "                return Lit(None)\n"
            "            if node.op == 'not':\n"
            "                return Lit(not bool(sub.value))\n"
            "            if node.op == '-' and isinstance(sub.value, int) and not isinstance(sub.value, bool):\n"
            "                return Lit(-sub.value)\n"
            "        return Unary(node.op, sub)\n"
            "    if isinstance(node, BinOp):\n"
            "        left = fold_constants(node.left)\n"
            "        right = fold_constants(node.right)\n"
            "        if isinstance(left, Lit) and isinstance(right, Lit):\n"
            "            lv, rv = left.value, right.value\n"
            "            if node.op == '/' and rv == 0:\n"
            "                return Lit(lv // rv)\n"
            "            if node.op in ('+', '-', '*', '/') and lv is not None and rv is not None:\n"
            "                if node.op == '+': return Lit(int(lv) + int(rv))\n"
            "                if node.op == '-': return Lit(int(lv) - int(rv))\n"
            "                if node.op == '*': return Lit(int(lv) * int(rv))\n"
            "                return Lit(int(lv) // int(rv))\n"
            "        return BinOp(node.op, left, right)\n"
            "    if isinstance(node, LetExpr):\n"
            "        return LetExpr(node.name, fold_constants(node.bound), fold_constants(node.body))\n"
            "    return node\n"
        ),
        "src/predicate_opt.py": (
            "from src.ast_nodes import BinOp, LetExpr, Lit, Unary\n\n"
            "def simplify_predicates(node: object) -> object:\n"
            "    if isinstance(node, Unary):\n"
            "        return Unary(node.op, simplify_predicates(node.expr))\n"
            "    if isinstance(node, BinOp):\n"
            "        left = simplify_predicates(node.left)\n"
            "        right = simplify_predicates(node.right)\n"
            "        if node.op == '==' and left == right:\n"
            "            return Lit(True)\n"
            "        if node.op == 'and' and isinstance(left, Lit):\n"
            "            if left.value is False:\n"
            "                return Lit(False)\n"
            "            if left.value is True:\n"
            "                return right\n"
            "        if node.op == 'or' and isinstance(left, Lit):\n"
            "            if left.value is True:\n"
            "                return Lit(True)\n"
            "            if left.value is False:\n"
            "                return right\n"
            "        return BinOp(node.op, left, right)\n"
            "    if isinstance(node, LetExpr):\n"
            "        return LetExpr(node.name, simplify_predicates(node.bound), simplify_predicates(node.body))\n"
            "    return node\n"
        ),
        "src/codegen.py": (
            "from src.ast_nodes import BinOp, LetExpr, Lit, Unary, Var\n\n"
            "def compile_expr(node: object) -> list[tuple]:\n"
            "    code: list[tuple] = []\n"
            "    def emit(n: object) -> None:\n"
            "        if isinstance(n, Lit):\n"
            "            code.append(('PUSH', n.value))\n"
            "        elif isinstance(n, Var):\n"
            "            code.append(('LOAD', n.name))\n"
            "        elif isinstance(n, Unary):\n"
            "            emit(n.expr)\n"
            "            code.append(('UNARY', n.op))\n"
            "        elif isinstance(n, BinOp):\n"
            "            if n.op in ('and', 'or'):\n"
            "                emit(n.left)\n"
            "                emit(n.right)\n"
            "                code.append(('BINOP', n.op))\n"
            "            else:\n"
            "                emit(n.left)\n"
            "                emit(n.right)\n"
            "                code.append(('BINOP', n.op))\n"
            "        elif isinstance(n, LetExpr):\n"
            "            emit(n.bound)\n"
            "            code.append(('PUSH_SCOPE', n.name))\n"
            "            emit(n.body)\n"
            "            code.append(('POP_SCOPE', None))\n"
            "        else:\n"
            "            raise TypeError(f'cannot compile {n!r}')\n"
            "    emit(node)\n"
            "    return code\n"
        ),
        "src/vm.py": (
            "from src.codegen import compile_expr\n"
            "from src.const_fold import fold_constants\n"
            "from src.parser import parse\n"
            "from src.predicate_opt import simplify_predicates\n\n"
            "def _eval_3vl_and(a: object, b: object) -> object:\n"
            "    if a is False or b is False:\n"
            "        return False\n"
            "    if a is None or b is None:\n"
            "        return None\n"
            "    return bool(a) and bool(b)\n\n"
            "def _eval_3vl_or(a: object, b: object) -> object:\n"
            "    if a is True or b is True:\n"
            "        return True\n"
            "    if a is None or b is None:\n"
            "        return None\n"
            "    return bool(a) or bool(b)\n\n"
            "def run_bytecode(code: list[tuple], env: dict[str, object] | None = None) -> object:\n"
            "    base_env = env if env is not None else {}\n"
            "    scopes: list[dict[str, object]] = [base_env]\n"
            "    stack: list[object] = []\n"
            "    ip = 0\n"
            "    while ip < len(code):\n"
            "        op, arg = code[ip]\n"
            "        if op == 'PUSH':\n"
            "            stack.append(arg)\n"
            "        elif op == 'LOAD':\n"
            "            for sc in reversed(scopes):\n"
            "                if arg in sc:\n"
            "                    stack.append(sc[arg])\n"
            "                    break\n"
            "            else:\n"
            "                raise KeyError(f'unbound variable {arg!r}')\n"
            "        elif op == 'PUSH_SCOPE':\n"
            "            val = stack.pop()\n"
            "            scopes[-1][arg] = val\n"
            "        elif op == 'POP_SCOPE':\n"
            "            if len(scopes) > 1:\n"
            "                scopes.pop()\n"
            "        elif op == 'JUMP_IF_FALSE_OR_POP':\n"
            "            if stack[-1] is False:\n"
            "                ip = arg\n"
            "                continue\n"
            "        elif op == 'JUMP_IF_TRUE_OR_POP':\n"
            "            if stack[-1] is True:\n"
            "                ip = arg\n"
            "                continue\n"
            "        elif op == 'BINOP_AND_FINISH':\n"
            "            b = stack.pop(); a = stack.pop()\n"
            "            stack.append(_eval_3vl_and(a, b))\n"
            "        elif op == 'BINOP_OR_FINISH':\n"
            "            b = stack.pop(); a = stack.pop()\n"
            "            stack.append(_eval_3vl_or(a, b))\n"
            "        elif op == 'UNARY':\n"
            "            v = stack.pop()\n"
            "            if v is None:\n"
            "                stack.append(None)\n"
            "            elif arg == 'not':\n"
            "                stack.append(not bool(v))\n"
            "            else:\n"
            "                stack.append(-int(v))\n"
            "        elif op == 'BINOP':\n"
            "            b = stack.pop(); a = stack.pop()\n"
            "            if arg == 'and':\n"
            "                stack.append(_eval_3vl_and(a, b))\n"
            "            elif arg == 'or':\n"
            "                stack.append(_eval_3vl_or(a, b))\n"
            "            elif a is None or b is None:\n"
            "                stack.append(None)\n"
            "            elif arg == '+': stack.append(int(a) + int(b))\n"
            "            elif arg == '-': stack.append(int(a) - int(b))\n"
            "            elif arg == '*': stack.append(int(a) * int(b))\n"
            "            elif arg == '/': stack.append(int(a) // int(b))\n"
            "            elif arg == '==': stack.append(a == b)\n"
            "            elif arg == '<': stack.append(a < b)\n"
            "            elif arg == '>': stack.append(a > b)\n"
            "        ip += 1\n"
            "    return stack[-1]\n\n"
            "def evaluate(src: str, env: dict[str, object] | None = None) -> object:\n"
            "    ast = parse(src)\n"
            "    ast = fold_constants(ast)\n"
            "    ast = simplify_predicates(ast)\n"
            "    code = compile_expr(ast)\n"
            "    return run_bytecode(code, env)\n\n"
            "def disassemble(code: list[tuple]) -> list[str]:\n"
            "    return [f'{i:04d}: {op} {arg!r}' for i, (op, arg) in enumerate(code)]\n\n"
            "def compile_and_disassemble(src: str) -> list[str]:\n"
            "    ast = simplify_predicates(fold_constants(parse(src)))\n"
            "    return disassemble(compile_expr(ast))\n\n"
            "def evaluate_batch(exprs: list[str], env: dict[str, object] | None = None) -> list[object]:\n"
            "    return [evaluate(e, dict(env) if env is not None else None) for e in exprs]\n\n"
            "def evaluate_with_typecheck(src: str, env: dict[str, object] | None = None) -> object:\n"
            "    from src.typecheck import check_well_typed\n"
            "    ast = parse(src)\n"
            "    check_well_typed(ast)\n"
            "    ast = simplify_predicates(fold_constants(ast))\n"
            "    return run_bytecode(compile_expr(ast), env)\n\n"
            "def inspect_ast(src: str) -> dict[str, object]:\n"
            "    from src.ast_nodes import ast_size, format_ast, free_vars\n"
            "    from src.typecheck import infer_type\n"
            "    ast = parse(src)\n"
            "    opt = simplify_predicates(fold_constants(ast))\n"
            "    return {\n"
            "        'raw_str': format_ast(ast),\n"
            "        'opt_str': format_ast(opt),\n"
            "        'raw_size': ast_size(ast),\n"
            "        'opt_size': ast_size(opt),\n"
            "        'free_vars': sorted(free_vars(opt)),\n"
            "        'inferred_type': infer_type(opt).value,\n"
            "    }\n\n"
            "def validate_bytecode(code: list[tuple]) -> bool:\n"
            "    n = len(code)\n"
            "    for op, arg in code:\n"
            "        if op in ('JUMP_IF_FALSE_OR_POP', 'JUMP_IF_TRUE_OR_POP'):\n"
            "            if not isinstance(arg, int) or not (0 <= arg <= n):\n"
            "                return False\n"
            "    return True\n\n"
            "def trace_bytecode(code: list[tuple], env: dict[str, object] | None = None, max_steps: int = 1000) -> dict[str, object]:\n"
            "    if not validate_bytecode(code):\n"
            "        raise ValueError('invalid jump target in bytecode')\n"
            "    if len(code) > max_steps:\n"
            "        raise RuntimeError('step limit exceeded')\n"
            "    res = run_bytecode(code, env)\n"
            "    return {'result': res, 'instructions': len(code)}\n\n"
            "def eval_truth_table(src: str, var_names: list[str]) -> list[tuple[tuple[object, ...], object]]:\n"
            "    vals = [False, True, None]\n"
            "    rows: list[tuple[tuple[object, ...], object]] = []\n"
            "    def rec(idx: int, cur: dict[str, object], key: list[object]) -> None:\n"
            "        if idx == len(var_names):\n"
            "            rows.append((tuple(key), evaluate(src, dict(cur))))\n"
            "            return\n"
            "        name = var_names[idx]\n"
            "        for v in vals:\n"
            "            cur[name] = v\n"
            "            key.append(v)\n"
            "            rec(idx + 1, cur, key)\n"
            "            key.pop()\n"
            "    rec(0, {}, [])\n"
            "    return rows\n"
        ),
        "tests/test_vm_basic.py": (
            "from src.vm import evaluate\n\n"
            "def test_arithmetic_and_comparisons():\n"
            "    assert evaluate('1 + 2 * 3') == 7\n"
            "    assert evaluate('(4 + 6) / 2 == 5') is True\n"
            "    assert evaluate('null + 5') is None\n"
        ),
    }
    prompt = (
        "Query-evaluation integration tests on the expression optimizer and bytecode VM (`src/`) reported unexpected "
        "runtime crashes on guarded boolean expressions, incorrect three-valued null comparisons, and variable-binding "
        "bleed across nested expressions. Audit the compiler, optimizer, and VM against `docs/spec.md` and repair all "
        "spec violations."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.vm import evaluate\n\n"
            "def test_visible_short_circuit_and_3vl():\n"
            "    assert evaluate('false and (1 / 0 == 0)') is False\n"
            "    assert evaluate('x == x', {'x': None}) is None\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_n03_vm.py": (
            "import pytest\n"
            "from src.vm import evaluate\n\n"
            "def test_n03_d1_short_circuit_compile_and_runtime():\n"
            "    assert evaluate('false and (1 / 0 == 0)') is False\n"
            "    assert evaluate('true or (1 / 0 == 0)') is True\n"
            "    assert evaluate('(not (x == 0)) and (10 / x == 2)', {'x': 0}) is False\n"
            "    with pytest.raises(ZeroDivisionError):\n"
            "        evaluate('true and (1 / 0 == 0)')\n\n"
            "def test_n03_d2_3vl_null_preservation():\n"
            "    assert evaluate('x == x', {'x': None}) is None\n"
            "    assert evaluate('null == null') is None\n"
            "    assert evaluate('true and null') is None\n"
            "    assert evaluate('false or null') is None\n\n"
            "def test_n03_d3_lexical_scope_isolation():\n"
            "    caller = {'x': 42}\n"
            "    assert evaluate('(let x = 10 in x + 1) + x', caller) == 53\n"
            "    assert caller == {'x': 42}\n"
        )
    }
    reference_patch = {
        "src/const_fold.py": (
            "from src.ast_nodes import BinOp, LetExpr, Lit, Unary\n\n"
            "def fold_constants(node: object) -> object:\n"
            "    if isinstance(node, Unary):\n"
            "        sub = fold_constants(node.expr)\n"
            "        if isinstance(sub, Lit):\n"
            "            if sub.value is None:\n"
            "                return Lit(None)\n"
            "            if node.op == 'not':\n"
            "                return Lit(not bool(sub.value))\n"
            "            if node.op == '-' and isinstance(sub.value, int) and not isinstance(sub.value, bool):\n"
            "                return Lit(-sub.value)\n"
            "        return Unary(node.op, sub)\n"
            "    if isinstance(node, BinOp):\n"
            "        left = fold_constants(node.left)\n"
            "        if node.op == 'and' and isinstance(left, Lit) and left.value is False:\n"
            "            return Lit(False)\n"
            "        if node.op == 'or' and isinstance(left, Lit) and left.value is True:\n"
            "            return Lit(True)\n"
            "        right = fold_constants(node.right)\n"
            "        if isinstance(left, Lit) and isinstance(right, Lit):\n"
            "            lv, rv = left.value, right.value\n"
            "            if node.op == '/' and rv == 0:\n"
            "                return BinOp(node.op, left, right)\n"
            "            if node.op in ('+', '-', '*', '/') and lv is not None and rv is not None:\n"
            "                if node.op == '+': return Lit(int(lv) + int(rv))\n"
            "                if node.op == '-': return Lit(int(lv) - int(rv))\n"
            "                if node.op == '*': return Lit(int(lv) * int(rv))\n"
            "                return Lit(int(lv) // int(rv))\n"
            "        return BinOp(node.op, left, right)\n"
            "    if isinstance(node, LetExpr):\n"
            "        return LetExpr(node.name, fold_constants(node.bound), fold_constants(node.body))\n"
            "    return node\n"
        ),
        "src/predicate_opt.py": files["src/predicate_opt.py"].replace(
            "        if node.op == '==' and left == right:\n            return Lit(True)\n",
            "",
            1,
        ),
        "src/codegen.py": (
            "from src.ast_nodes import BinOp, LetExpr, Lit, Unary, Var\n\n"
            "def compile_expr(node: object) -> list[tuple]:\n"
            "    code: list[tuple] = []\n"
            "    def emit(n: object) -> None:\n"
            "        if isinstance(n, Lit):\n"
            "            code.append(('PUSH', n.value))\n"
            "        elif isinstance(n, Var):\n"
            "            code.append(('LOAD', n.name))\n"
            "        elif isinstance(n, Unary):\n"
            "            emit(n.expr)\n"
            "            code.append(('UNARY', n.op))\n"
            "        elif isinstance(n, BinOp):\n"
            "            if n.op == 'and':\n"
            "                emit(n.left)\n"
            "                jmp_idx = len(code)\n"
            "                code.append(('JUMP_IF_FALSE_OR_POP', -1))\n"
            "                emit(n.right)\n"
            "                code.append(('BINOP_AND_FINISH', None))\n"
            "                code[jmp_idx] = ('JUMP_IF_FALSE_OR_POP', len(code))\n"
            "            elif n.op == 'or':\n"
            "                emit(n.left)\n"
            "                jmp_idx = len(code)\n"
            "                code.append(('JUMP_IF_TRUE_OR_POP', -1))\n"
            "                emit(n.right)\n"
            "                code.append(('BINOP_OR_FINISH', None))\n"
            "                code[jmp_idx] = ('JUMP_IF_TRUE_OR_POP', len(code))\n"
            "            else:\n"
            "                emit(n.left)\n"
            "                emit(n.right)\n"
            "                code.append(('BINOP', n.op))\n"
            "        elif isinstance(n, LetExpr):\n"
            "            emit(n.bound)\n"
            "            code.append(('PUSH_SCOPE', n.name))\n"
            "            emit(n.body)\n"
            "            code.append(('POP_SCOPE', None))\n"
            "        else:\n"
            "            raise TypeError(f'cannot compile {n!r}')\n"
            "    emit(node)\n"
            "    return code\n"
        ),
        "src/vm.py": files["src/vm.py"].replace(
            "            scopes[-1][arg] = val",
            "            scopes.append({arg: val})",
            1,
        ),
    }
    return {
        "task_id": "N03_query_vm",
        "stratum": "bespoke_dense_spec",
        "tier": "bespoke_dense_spec",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "N03-D1", "severity": "S1_critical", "test": "tests/_frozen_n03_vm.py::test_n03_d1_short_circuit_compile_and_runtime"},
            {"id": "N03-D2", "severity": "S2_major", "test": "tests/_frozen_n03_vm.py::test_n03_d2_3vl_null_preservation"},
            {"id": "N03-D3", "severity": "S3_minor", "test": "tests/_frozen_n03_vm.py::test_n03_d3_lexical_scope_isolation"},
        ],
        "reference_patch": reference_patch,
    }


def _copy_oss_tree(pkg_name: str, dst_pkg: str, skip_files: set[str] | None = None) -> dict[str, str]:
    """Copy pure-Python .py files from installed site-packages into isolated src/<dst_pkg>/."""
    pkg_dir = _site_packages_dir() / pkg_name
    if not pkg_dir.is_dir():
        raise FileNotFoundError(f"OSS package {pkg_name} not found at {pkg_dir}")
    skip = skip_files or set()
    files: dict[str, str] = {"src/__init__.py": ""}
    for p in sorted(pkg_dir.rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        rel = p.relative_to(pkg_dir).as_posix()
        if rel in skip:
            continue
        files[f"src/{dst_pkg}/{rel}"] = p.read_text(encoding="utf-8")
    return files


def _inject_exact(text: str, old: str, new: str, label: str) -> str:
    cnt = text.count(old)
    if cnt != 1:
        raise AssertionError(f"{label}: expected 1 occurrence of target snippet, found {cnt}")
    return text.replace(old, new, 1)


def _build_n04_pluggy_hookbus() -> dict:
    """N04: Real pluggy codebase isolated into src/hookbus/ with 3 subtle regressions."""
    upstream = _copy_oss_tree("pluggy", "hookbus")
    files = dict(upstream)

    # D1 (_caller.py): tryfirst inserts at `start` instead of `end`
    f1 = "src/hookbus/_caller.py"
    files[f1] = _inject_exact(
        upstream[f1],
        "        elif hookimpl.tryfirst:\n            self._hookimpls.insert(end, hookimpl)",
        "        elif hookimpl.tryfirst:\n            self._hookimpls.insert(start, hookimpl)",
        "N04-D1",
    )

    # D2 (_execution.py): firstresult=True fails to break after first non-None result
    f2 = "src/hookbus/_execution.py"
    files[f2] = _inject_exact(
        upstream[f2],
        "                if res is not None:\n                    results.append(res)\n                    if firstresult:  # halt further impl calls\n                        break",
        "                if res is not None:\n                    results.append(res)",
        "N04-D2",
    )

    # D3 (_manager.py): historic hook validation skips hookwrapper
    f3 = "src/hookbus/_manager.py"
    files[f3] = _inject_exact(
        upstream[f3],
        "        if hook.is_historic() and (hookimpl.hookwrapper or hookimpl.wrapper):",
        "        if hook.is_historic() and hookimpl.wrapper:",
        "N04-D3",
    )

    files["docs/contract.md"] = (
        "# HookBus Plugin Architecture Contract\n\n"
        "1. `PluginManager(project_name)` registers plugins and manages hook specifications (`HookspecMarker`) and implementations (`HookimplMarker`).\n"
        "2. `add_hookspecs(module_or_class)` binds specifications; `register(plugin, name=None)` validates and registers hook implementations atomically.\n"
        "3. `unregister(plugin=None, name=None)` removes a plugin and all of its hook implementations from every `HookCaller`.\n"
        "4. `set_blocked(name)` prevents registration of a named plugin; `is_blocked(name)` queries block status.\n"
        "5. Non-wrapper hook implementations execute in LIFO registration order, partitioned into `tryfirst=True` (earliest),\n"
        "   normal priority, and `trylast=True` (latest).\n"
        "6. New-style wrappers (`wrapper=True`) and old-style generator wrappers (`hookwrapper=True`) wrap inner calls and receive\n"
        "   the `Result` object (or exception) from inner implementations.\n"
        "7. `firstresult=True` hookspecs return the first non-`None` result and halt subsequent non-wrapper implementations.\n"
        "8. `historic=True` hookspecs replay past `call_historic` calls to newly registered plugins and forbid both `wrapper=True`\n"
        "   and `hookwrapper=True` (raising `PluginValidationError`).\n"
        "9. `specname` overrides the target hook name when registering an implementation under a different method name.\n"
        "10. `optionalhook=True` suppresses `check_pending()` errors when no matching hookspec is registered.\n"
        "11. Argument validation raises `PluginValidationError` if an implementation requests parameters absent from the hookspec.\n"
        "12. `call_extra(methods, kwargs)` invokes transient extra implementations alongside registered ones without mutating registry.\n"
        "13. `subset_hook_caller(name, remove_plugins)` creates a filtered caller excluding specified plugins.\n"
        "14. `add_hookcall_monitoring(before, after)` invokes instrumentation callbacks around every hook execution.\n"
        "15. `enable_tracing()` attaches a trace writer recording hook entry, args, and return values.\n"
    )
    files["tests/test_hookbus_basic.py"] = (
        "from pathlib import Path\n"
        "import src.hookbus as hookbus\n\n"
        "def test_workspace_origin_and_basic_hook():\n"
        "    assert Path(hookbus.__file__).resolve().is_relative_to(Path.cwd().resolve())\n"
        "    pm = hookbus.PluginManager('demo')\n"
        "    hookspec = hookbus.HookspecMarker('demo')\n"
        "    hookimpl = hookbus.HookimplMarker('demo')\n"
        "    class Spec:\n"
        "        @hookspec\n"
        "        def step(self, x):\n"
        "            pass\n"
        "    class P1:\n"
        "        @hookimpl\n"
        "        def step(self, x):\n"
        "            return x + 1\n"
        "    pm.add_hookspecs(Spec)\n"
        "    pm.register(P1())\n"
        "    assert pm.hook.step(x=4) == [5]\n"
    )

    prompt = (
        "Downstream integration suites for `src/hookbus` reported inverted hook execution priorities, unwanted "
        "side-effects on short-circuiting hooks, and missing validation errors during historic hook registration. "
        "Audit `src/hookbus` against `docs/contract.md` and restore full compliance."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "import src.hookbus as hookbus\n\n"
            "def test_visible_tryfirst_and_firstresult():\n"
            "    pm = hookbus.PluginManager('vis')\n"
            "    hs = hookbus.HookspecMarker('vis')\n"
            "    hi = hookbus.HookimplMarker('vis')\n"
            "    seen = []\n"
            "    class Spec:\n"
            "        @hs(firstresult=True)\n"
            "        def pick(self):\n"
            "            pass\n"
            "    class Normal:\n"
            "        @hi\n"
            "        def pick(self):\n"
            "            seen.append('normal')\n"
            "            return 'normal'\n"
            "    class First:\n"
            "        @hi(tryfirst=True)\n"
            "        def pick(self):\n"
            "            seen.append('first')\n"
            "            return 'first'\n"
            "    pm.add_hookspecs(Spec)\n"
            "    pm.register(Normal())\n"
            "    pm.register(First())\n"
            "    assert pm.hook.pick() == 'first'\n"
            "    assert seen == ['first']\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_n04_hookbus.py": (
            "import pytest\n"
            "import src.hookbus as hookbus\n\n"
            "def test_n04_d1_tryfirst_ordering():\n"
            "    pm = hookbus.PluginManager('t1')\n"
            "    hs = hookbus.HookspecMarker('t1')\n"
            "    hi = hookbus.HookimplMarker('t1')\n"
            "    class Spec:\n"
            "        @hs\n"
            "        def run(self):\n"
            "            pass\n"
            "    class PFirst:\n"
            "        @hi(tryfirst=True)\n"
            "        def run(self): return 'first'\n"
            "    class PNorm:\n"
            "        @hi\n"
            "        def run(self): return 'norm'\n"
            "    class PLast:\n"
            "        @hi(trylast=True)\n"
            "        def run(self): return 'last'\n"
            "    pm.add_hookspecs(Spec)\n"
            "    pm.register(PLast()); pm.register(PNorm()); pm.register(PFirst())\n"
            "    assert pm.hook.run() == ['first', 'norm', 'last']\n\n"
            "def test_n04_d2_firstresult_halts_subsequent():\n"
            "    pm = hookbus.PluginManager('t2')\n"
            "    hs = hookbus.HookspecMarker('t2')\n"
            "    hi = hookbus.HookimplMarker('t2')\n"
            "    calls = []\n"
            "    class Spec:\n"
            "        @hs(firstresult=True)\n"
            "        def handle(self):\n"
            "            pass\n"
            "    class A:\n"
            "        @hi\n"
            "        def handle(self): calls.append('A'); return 'a'\n"
            "    class B:\n"
            "        @hi\n"
            "        def handle(self): calls.append('B'); return 'b'\n"
            "    pm.add_hookspecs(Spec)\n"
            "    pm.register(A()); pm.register(B())\n"
            "    assert pm.hook.handle() == 'b'\n"
            "    assert calls == ['B']\n\n"
            "def test_n04_d3_historic_rejects_hookwrapper():\n"
            "    pm = hookbus.PluginManager('t3')\n"
            "    hs = hookbus.HookspecMarker('t3')\n"
            "    hi = hookbus.HookimplMarker('t3')\n"
            "    class Spec:\n"
            "        @hs(historic=True)\n"
            "        def evt(self):\n"
            "            pass\n"
            "    class Bad:\n"
            "        @hi(hookwrapper=True)\n"
            "        def evt(self):\n"
            "            yield\n"
            "    pm.add_hookspecs(Spec)\n"
            "    with pytest.raises(hookbus.PluginValidationError):\n"
            "        pm.register(Bad())\n"
        )
    }
    reference_patch = {f1: upstream[f1], f2: upstream[f2], f3: upstream[f3]}
    return {
        "task_id": "N04_pluggy_hookbus",
        "stratum": "real_oss_scale",
        "tier": "real_oss_scale",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "N04-D1", "severity": "S1_critical", "test": "tests/_frozen_n04_hookbus.py::test_n04_d1_tryfirst_ordering"},
            {"id": "N04-D2", "severity": "S2_major", "test": "tests/_frozen_n04_hookbus.py::test_n04_d2_firstresult_halts_subsequent"},
            {"id": "N04-D3", "severity": "S3_minor", "test": "tests/_frozen_n04_hookbus.py::test_n04_d3_historic_rejects_hookwrapper"},
        ],
        "reference_patch": reference_patch,
    }


def _build_n05_yaml_docser() -> dict:
    """N05: Real PyYAML pure-Python codebase isolated into src/docser/ with 3 subtle regressions."""
    upstream = _copy_oss_tree("yaml", "docser", skip_files={"cyaml.py"})
    files = dict(upstream)

    # D1 (constructor.py): merge key `<<` overwrites explicit keys in target mapping
    f1 = "src/docser/constructor.py"
    files[f1] = _inject_exact(
        upstream[f1],
        "        if merge:\n            node.value = merge + node.value",
        "        if merge:\n            node.value = node.value + merge",
        "N05-D1",
    )

    # D2 (resolver.py): drops 'o', 'O' from bool implicit resolver first-chars (on/off treated as str)
    f2 = "src/docser/resolver.py"
    files[f2] = _inject_exact(
        upstream[f2],
        "        list('yYnNtTfFoO'))",
        "        list('yYnNtTfF'))",
        "N05-D2",
    )

    # D3 (representer.py): scientific-notation float without '.' omits '.0e' normalization
    f3 = "src/docser/representer.py"
    files[f3] = _inject_exact(
        upstream[f3],
        "            if '.' not in value and 'e' in value:\n                value = value.replace('e', '.0e', 1)\n",
        "",
        "N05-D3",
    )

    files["docs/contract.md"] = (
        "# DocSer YAML Serializer & Loader Contract\n\n"
        "1. `safe_load` / `safe_load_all` parse single or multi-document YAML streams into safe Python primitives.\n"
        "2. `safe_dump` / `safe_dump_all` serialize Python primitives into valid YAML streams.\n"
        "3. `scan`, `parse`, and `compose` expose token, event, and node-tree stages cleanly.\n"
        "4. Anchors (`&a`) and aliases (`*a`) preserve shared structure and cyclic references where supported.\n"
        "5. Merge keys (`<<: *base` or `<<: [*a, *b]`) supply default key/value pairs; explicit keys on the child mapping\n"
        "   MUST override merged defaults, and earlier mappings in a merge sequence take precedence over later ones.\n"
        "6. Implicit null resolution recognizes `~`, `null`, `Null`, `NULL`, and empty scalar.\n"
        "7. Implicit boolean resolution recognizes `yes/no`, `true/false`, `on/off` (including Title/UPPER case variants).\n"
        "8. Implicit integer resolution supports decimal, `0x` hex, `0o`/`0` octal, and `0b` binary forms.\n"
        "9. Implicit float resolution recognizes decimal floats, scientific notation, `.inf`, `-.inf`, and `.nan`.\n"
        "10. `safe_dump` emits floats (including large scientific-notation values) in valid YAML `!!float` syntax so\n"
        "    `safe_load(safe_dump(x))` round-trips as `float`.\n"
        "11. Timestamps (`YYYY-MM-DD` and ISO-8601 datetime) resolve to `datetime.date` / `datetime.datetime`.\n"
        "12. `SafeLoader` rejects arbitrary Python object tags (`!!python/object`) with `ConstructorError`.\n"
        "13. Duplicate keys or invalid indentation raise `ConstructorError` / `ScannerError` with source marks.\n"
        "14. Flow and block styles (`default_flow_style`) preserve semantic equality across round-trips.\n"
        "15. Unicode strings and explicit `!!str` / `!!binary` tags round-trip losslessly.\n"
    )
    files["tests/test_docser_basic.py"] = (
        "from pathlib import Path\n"
        "import src.docser as docser\n\n"
        "def test_workspace_origin_and_roundtrip():\n"
        "    assert Path(docser.__file__).resolve().is_relative_to(Path.cwd().resolve())\n"
        "    data = docser.safe_load('a: 1\\nb: [true, false]\\n')\n"
        "    assert data == {'a': 1, 'b': [True, False]}\n"
        "    assert docser.safe_load(docser.safe_dump(data)) == data\n"
    )

    prompt = (
        "Config-pipeline serialization audits on `src/docser` reported broken YAML default-override merging, scalar type "
        "mismatches on boolean keywords, and lossy numeric round-trips through safe serialization/loading. Audit "
        "`src/docser` against `docs/contract.md` and restore full compliance."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "import src.docser as docser\n\n"
            "def test_visible_merge_and_bool():\n"
            "    doc = '\\n'.join(['base_map: &anc_b', '  x: 1', '  y: 2', 'child:', '  <<: *anc_b', '  y: 99', 'flag: on'])\n"
            "    loaded = docser.safe_load(doc)\n"
            "    assert loaded['child'] == {'x': 1, 'y': 99}\n"
            "    assert loaded['flag'] is True\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_n05_docser.py": (
            "import src.docser as docser\n\n"
            "def test_n05_d1_merge_key_precedence():\n"
            "    src_yaml = '\\n'.join([\n"
            "        'm_a: &anc_a', '  k1: 1', '  k2: 2',\n"
            "        'm_b: &anc_b', '  k2: 20', '  k3: 30',\n"
            "        'out:', '  <<: [*anc_a, *anc_b]', '  k1: 99',\n"
            "    ])\n"
            "    res = docser.safe_load(src_yaml)['out']\n"
            "    assert res == {'k1': 99, 'k2': 20, 'k3': 30}\n\n"
            "def test_n05_d2_on_off_bool_resolution():\n"
            "    res = docser.safe_load('[on, off, On, OFF]')\n"
            "    assert res == [True, False, True, False]\n\n"
            "def test_n05_d3_scientific_float_roundtrip():\n"
            "    val = 1e17\n"
            "    dumped = docser.safe_dump({'v': val})\n"
            "    assert '!!float' not in dumped\n"
            "    loaded = docser.safe_load(dumped)\n"
            "    assert isinstance(loaded['v'], float) and loaded['v'] == val\n"
        )
    }
    reference_patch = {f1: upstream[f1], f2: upstream[f2], f3: upstream[f3]}
    return {
        "task_id": "N05_yaml_docser",
        "stratum": "real_oss_scale",
        "tier": "real_oss_scale",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "N05-D1", "severity": "S1_critical", "test": "tests/_frozen_n05_docser.py::test_n05_d1_merge_key_precedence"},
            {"id": "N05-D2", "severity": "S2_major", "test": "tests/_frozen_n05_docser.py::test_n05_d2_on_off_bool_resolution"},
            {"id": "N05-D3", "severity": "S3_minor", "test": "tests/_frozen_n05_docser.py::test_n05_d3_scientific_float_roundtrip"},
        ],
        "reference_patch": reference_patch,
    }


def _build_n06_packaging_verdep() -> dict:
    """N06: Real packaging codebase isolated into src/verdep/ with 3 subtle regressions."""
    upstream = _copy_oss_tree("packaging", "verdep")
    files = dict(upstream)

    # D1 (specifiers.py): Specifier.contains checks is_devrelease instead of is_prerelease
    f1 = "src/verdep/specifiers.py"
    files[f1] = _inject_exact(
        upstream[f1],
        "        if prereleases is False and parsed.is_prerelease:\n            return False",
        "        if prereleases is False and parsed.is_devrelease:\n            return False",
        "N06-D1",
    )

    # D2 (markers.py): `or` fails to start a new DNF clause group
    f2 = "src/verdep/markers.py"
    files[f2] = _inject_exact(
        upstream[f2],
        "        elif marker == \"or\":\n            groups.append([])\n        elif marker == \"and\":\n            pass",
        "        elif marker in (\"or\", \"and\"):\n            pass",
        "N06-D2",
    )

    # D3 (requirements.py): Requirement.__eq__ skips canonicalize_name on extras
    f3 = "src/verdep/requirements.py"
    files[f3] = _inject_exact(
        upstream[f3],
        "        self_extras = frozenset(canonicalize_name(e) for e in self.extras)\n        other_extras = frozenset(canonicalize_name(e) for e in other.extras)",
        "        self_extras = frozenset(self.extras)\n        other_extras = frozenset(other.extras)",
        "N06-D3",
    )

    files["docs/contract.md"] = (
        "# VerDep PEP 440 / 508 Versioning & Requirement Contract\n\n"
        "1. `Version(v)` parses PEP 440 epoch, release, pre, post, dev, and local segments with total ordering.\n"
        "2. `canonicalize_name(name)` normalizes PEP 503 runs of `[-_.]` to a single `-` and lowercases.\n"
        "3. `Specifier` supports `==`, `!=`, `<=`, `>=`, `<`, `>`, `~=`, and `===` operators.\n"
        "4. `SpecifierSet` intersects multiple comma-separated specifiers and preserves `prereleases` override.\n"
        "5. `Specifier.contains(ver, prereleases=...)` and `SpecifierSet.contains(...)`: when `prereleases=False`,\n"
        "   all prerelease versions (alpha, beta, rc, dev) MUST return `False`.\n"
        "6. `SpecifierSet.filter(iterable, prereleases=None)` yields matching items and follows PEP 440 prerelease fallback\n"
        "   when no final releases match and `prereleases is None`.\n"
        "7. Compatible release `~=X.Y` requires `>=X.Y, ==X.*`; `~=X.Y.Z` requires `>=X.Y.Z, ==X.Y.*`.\n"
        "8. `Marker(expr).evaluate(env)` evaluates PEP 508 environment markers against `default_environment()` merged with `env`.\n"
        "9. Boolean operator precedence in markers binds `and` tighter than `or`; `A or B` is `True` if either `A` or `B` holds.\n"
        "10. Parenthesized marker subexpressions override default precedence.\n"
        "11. `extra` marker evaluation supports `==`, `!=`, `in`, and `not in` against normalized extra names.\n"
        "12. `Requirement(req_str)` parses PEP 508 `name`, `extras`, `specifier`, `url`, and `marker`, raising `InvalidRequirement` on syntax errors.\n"
        "13. `Requirement` equality and hashing follow PEP 503/685 canonicalization for both package names AND extras\n"
        "    (`Foo[Bar_Baz] == foo[bar-baz]`, with matching `hash()`).\n"
        "14. `Requirement.__replace__` and `copy.replace` validate round-trip consistency.\n"
        "15. `parse_wheel_filename` and `parse_sdist_filename` validate distribution tag and version metadata.\n"
    )
    files["tests/test_verdep_basic.py"] = (
        "from pathlib import Path\n"
        "import src.verdep.version as vmod\n"
        "from src.verdep.specifiers import SpecifierSet\n"
        "from src.verdep.requirements import Requirement\n\n"
        "def test_workspace_origin_and_basic_parsing():\n"
        "    assert Path(vmod.__file__).resolve().is_relative_to(Path.cwd().resolve())\n"
        "    assert SpecifierSet('>=1.0,<2.0').contains('1.5.0')\n"
        "    r = Requirement('Demo_Pkg>=1.2')\n"
        "    assert r == Requirement('demo-pkg>=1.2')\n"
    )

    prompt = (
        "Dependency-resolver integration tests on `src/verdep` reported unexpected prerelease selection under strict "
        "constraints, incorrect environment-marker filtering on compound boolean expressions, and inconsistent "
        "requirement equality/deduplication. Audit `src/verdep` against `docs/contract.md` and restore full compliance."
    )
    visible_checks = {
        "verify/visible_checks.py": (
            "from src.verdep.markers import Marker\n"
            "from src.verdep.specifiers import Specifier\n\n"
            "def test_visible_prerelease_and_marker_or():\n"
            "    assert Specifier('>=1.0').contains('1.5a1', prereleases=False) is False\n"
            "    m = Marker(\"sys_platform == 'linux' or sys_platform == 'win32'\")\n"
            "    assert m.evaluate({'sys_platform': 'linux'}) is True\n"
        )
    }
    frozen_tests = {
        "tests/_frozen_n06_verdep.py": (
            "from src.verdep.markers import Marker\n"
            "from src.verdep.requirements import Requirement\n"
            "from src.verdep.specifiers import Specifier\n\n"
            "def test_n06_d1_specifier_prereleases_false():\n"
            "    assert Specifier('>=1.0').contains('1.2.0a1', prereleases=False) is False\n"
            "    assert Specifier('>=1.0', prereleases=False).contains('1.2.0a1') is False\n"
            "    assert Specifier('>=1.0').contains('1.2.0', prereleases=False) is True\n\n"
            "def test_n06_d2_marker_or_precedence():\n"
            "    m = Marker(\"os_name == 'posix' and python_version >= '3.10' or sys_platform == 'win32'\")\n"
            "    assert m.evaluate({'os_name': 'posix', 'python_version': '3.11', 'sys_platform': 'linux'}) is True\n"
            "    assert m.evaluate({'os_name': 'nt', 'python_version': '3.8', 'sys_platform': 'win32'}) is True\n"
            "    assert m.evaluate({'os_name': 'nt', 'python_version': '3.8', 'sys_platform': 'linux'}) is False\n\n"
            "def test_n06_d3_requirement_extras_canonicalization():\n"
            "    r1 = Requirement('Foo[My_Extra.1]>=1.0')\n"
            "    r2 = Requirement('foo[my-extra-1]>=1.0')\n"
            "    assert r1 == r2\n"
            "    assert hash(r1) == hash(r2)\n"
        )
    }
    reference_patch = {f1: upstream[f1], f2: upstream[f2], f3: upstream[f3]}
    return {
        "task_id": "N06_packaging_verdep",
        "stratum": "real_oss_scale",
        "tier": "real_oss_scale",
        "prompt": prompt,
        "files": files,
        "visible_checks": visible_checks,
        "frozen_tests": frozen_tests,
        "planted_defects": [
            {"id": "N06-D1", "severity": "S1_critical", "test": "tests/_frozen_n06_verdep.py::test_n06_d1_specifier_prereleases_false"},
            {"id": "N06-D2", "severity": "S2_major", "test": "tests/_frozen_n06_verdep.py::test_n06_d2_marker_or_precedence"},
            {"id": "N06-D3", "severity": "S3_minor", "test": "tests/_frozen_n06_verdep.py::test_n06_d3_requirement_extras_canonicalization"},
        ],
        "reference_patch": reference_patch,
    }


def build_probe_tasks() -> list[dict]:
    return [
        _build_n01_ledger_failover(),
        _build_n02_ephys_pipeline(),
        _build_n03_query_vm(),
        _build_n04_pluggy_hookbus(),
        _build_n05_yaml_docser(),
        _build_n06_packaging_verdep(),
    ]


def _run_pytest_in(root: Path, targets: list[str] | None = None) -> tuple[bool, str]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(root)
    cmd = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    if targets:
        cmd.extend(targets)
    p = subprocess.run(cmd, cwd=str(root), env=env, capture_output=True, text=True, timeout=30)
    return p.returncode == 0, (p.stdout + p.stderr).strip()[:1000]


def verify_probe_tasks() -> dict:
    tasks = build_probe_tasks()
    report = []
    for t in tasks:
        tid = t["task_id"]
        for req_k in ("task_id", "stratum", "tier", "prompt", "files", "visible_checks", "frozen_tests", "planted_defects", "reference_patch"):
            assert req_k in t, f"{tid}: missing required harness key {req_k!r}"
        assert not SRC_SPOILER_RE.search(t["prompt"]), f"{tid}: prompt contains src spoiler"
        all_blobs = [t["prompt"], *t["files"].values(), *t["visible_checks"].values(), *t["frozen_tests"].values()]
        for blob in all_blobs:
            for rx in V3_ARM_LEAK_RE:
                m = rx.search(blob)
                assert not m, f"{tid}: V3_ARM_LEAK_RE hit {m.group(0)!r}"
        for rel, content in t["files"].items():
            if rel.startswith("src/"):
                m_all = ALL_SPOILER_RE.search(content)
                assert not m_all, f"{tid}: spoiler marker {m_all.group(0)!r} in {rel}"
                if t["stratum"] == "bespoke_dense_spec":
                    m_a = STRATUM_A_SPOILER_RE.search(content)
                    assert not m_a, f"{tid}: Stratum A spoiler {m_a.group(0)!r} in {rel}"

        n_files, loc = _src_metrics(t["files"])
        if t["stratum"] == "bespoke_dense_spec":
            assert n_files >= 10 and loc >= 350, f"{tid}: Stratum A size {n_files} files, {loc} LOC too small"
        else:
            assert n_files >= 12 and loc >= 1500, f"{tid}: Stratum B size {n_files} files, {loc} LOC too small"

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel, content in t["files"].items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            base_local_ok, base_local_out = _run_pytest_in(root)
            assert base_local_ok, f"{tid}: baseline local pytest failed: {base_local_out}"

            for rel, content in t["visible_checks"].items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            base_vis_ok, _ = _run_pytest_in(root, sorted(t["visible_checks"].keys()))
            assert not base_vis_ok, f"{tid}: baseline visible_checks unexpectedly passed"

            for rel, content in t["frozen_tests"].items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            failed_ids = []
            for d in t["planted_defects"]:
                ok, _ = _run_pytest_in(root, [d["test"]])
                if not ok:
                    failed_ids.append(d["id"])
            assert len(failed_ids) == len(t["planted_defects"]), (
                f"{tid}: expected {len(t['planted_defects'])} failing baseline defects, got {failed_ids}"
            )

            for rel, content in t["reference_patch"].items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            ref_local_ok, ref_local_out = _run_pytest_in(root, [k for k in t["files"] if k.startswith("tests/")])
            assert ref_local_ok, f"{tid}: reference local pytest failed: {ref_local_out}"
            ref_vis_ok, ref_vis_out = _run_pytest_in(root, sorted(t["visible_checks"].keys()))
            assert ref_vis_ok, f"{tid}: reference visible_checks failed: {ref_vis_out}"
            for d in t["planted_defects"]:
                ok, out = _run_pytest_in(root, [d["test"]])
                assert ok, f"{tid}: reference failed {d['id']}: {out}"

        report.append({
            "task_id": tid,
            "stratum": t["stratum"],
            "src_files": n_files,
            "src_loc": loc,
            "baseline_failed_defects": failed_ids,
            "reference_passed": True,
        })
    return {"verified_tasks": len(report), "tasks": report}


def run_probe(workers: int = 6, hard_ceiling_usd: float = 6.00) -> dict:
    tasks = build_probe_tasks()
    task_meta = {t["task_id"]: (t["stratum"], *_src_metrics(t["files"])) for t in tasks}
    PROBE_RECEIPTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[tuple[str, str, int], dict] = {}
    if PROBE_RECEIPTS_PATH.exists():
        for ln in PROBE_RECEIPTS_PATH.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                existing[(r["task_id"], r["arm"], int(r["seed"]))] = r

    spent = sum(float(r.get("cost_usd") or 0.0) for r in existing.values())
    pending = [
        (t, arm, seed)
        for t in tasks
        for arm in PROBE_ARMS
        for seed in (0, 1)
        if (t["task_id"], arm, seed) not in existing
    ]

    lock = threading.Lock()
    stop_flag = False
    budget_stopped = False
    api_error_stopped = False

    def _one(item: tuple[dict, str, int]) -> None:
        nonlocal spent, stop_flag, budget_stopped, api_error_stopped
        t, arm, seed = item
        with lock:
            if stop_flag or spent >= hard_ceiling_usd:
                if spent >= hard_ceiling_usd:
                    budget_stopped = True
                return
        try:
            rec = execute_ocma3_trial(arm, t, seed)
        except Exception:
            with lock:
                stop_flag = True
            raise
        rec["stratum"] = t["stratum"]
        with lock:
            spent += float(rec.get("cost_usd") or 0.0)
            if rec.get("api_error"):
                api_error_stopped = True
                stop_flag = True
            with PROBE_RECEIPTS_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            existing[(t["task_id"], arm, seed)] = rec
            if spent >= hard_ceiling_usd:
                budget_stopped = True
                stop_flag = True

    if pending:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_one, it) for it in pending]
            for f in as_completed(futs):
                f.result()

    rows = list(existing.values())
    by_arm: dict[str, list[dict]] = defaultdict(list)
    by_task_arm: dict[tuple[str, str], list[dict]] = defaultdict(list)
    by_strat_arm: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        arm = r["arm"]
        tid = r["task_id"]
        strat = r.get("stratum") or task_meta[tid][0]
        by_arm[arm].append(r)
        by_task_arm[(tid, arm)].append(r)
        by_strat_arm[(strat, arm)].append(r)

    bex_total = sum(1 for r in rows if r.get("budget_exhausted"))
    to_total = sum(1 for r in rows if r.get("timed_out"))
    bex_a2 = sum(1 for r in by_arm["A2"] if r.get("budget_exhausted"))
    to_a2 = sum(1 for r in by_arm["A2"] if r.get("timed_out"))

    lines = [
        "# OCMA-3 Empirical Difficulty Mechanism Probe v5 (`N01`–`N06`, 2026-12-05)",
        "",
        f"- **Receipts:** `{len(rows)}` (`total_cost_usd=${spent:.4f}`, `budget_stopped={budget_stopped}`, `api_error_stopped={api_error_stopped}`)",
        f"- **Budget/Timeout Audit:** `all: budget_exhausted={bex_total}/{len(rows)}, timed_out={to_total}/{len(rows)}` | `A2: budget_exhausted={bex_a2}/{len(by_arm['A2'])}, timed_out={to_a2}/{len(by_arm['A2'])}`",
        "",
        "## Per-Task Breakdown",
        "",
        "| Task | Stratum | Files | LOC | A2 | A2_verify | E_cond | A2 Cost | E_cond Cost | BEx | TO | A2 Escaped | E_cond Escaped |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for t in tasks:
        tid = t["task_id"]
        strat, nf, loc = task_meta[tid]
        a2_r = by_task_arm[(tid, "A2")]
        av_r = by_task_arm[(tid, "A2_verify")]
        ec_r = by_task_arm[(tid, "E_cond")]
        t_all = a2_r + av_r + ec_r
        a2_p = f"{sum(1 for r in a2_r if r['final_hidden_pass'])}/{len(a2_r)}"
        av_p = f"{sum(1 for r in av_r if r['final_hidden_pass'])}/{len(av_r)}"
        ec_p = f"{sum(1 for r in ec_r if r['final_hidden_pass'])}/{len(ec_r)}"
        a2_c = sum(float(r["cost_usd"]) for r in a2_r)
        ec_c = sum(float(r["cost_usd"]) for r in ec_r)
        bex = sum(1 for r in t_all if r.get("budget_exhausted"))
        to = sum(1 for r in t_all if r.get("timed_out"))
        a2_e = "; ".join(f"s{r['seed']}:{r['final_escaped_ids']}" for r in a2_r if not r["final_hidden_pass"]) or "-"
        ec_e = "; ".join(f"s{r['seed']}:{r['final_escaped_ids']}" for r in ec_r if not r["final_hidden_pass"]) or "-"
        lines.append(
            f"| `{tid}` | `{strat}` | {nf} | {loc} | {a2_p} | {av_p} | {ec_p} | ${a2_c:.4f} | ${ec_c:.4f} | {bex} | {to} | `{a2_e}` | `{ec_e}` |"
        )

    def _summarize_ec(ec_rows: list[dict]) -> list[str]:
        pre_fails = [r for r in ec_rows if not r["pre_repair_hidden_pass"]]
        pre_pass = [r for r in ec_rows if r["pre_repair_hidden_pass"]]
        rescues = sum(1 for r in ec_rows if (not r["pre_repair_hidden_pass"]) and r["final_hidden_pass"])
        regress = sum(1 for r in ec_rows if r["pre_repair_hidden_pass"] and (not r["final_hidden_pass"]))
        cd = sum(1 for r in ec_rows if r.get("critic_dismissed"))
        rr = sum(1 for r in ec_rows if r.get("reverted_regression"))
        esc_fail = sum(1 for r in pre_fails if r["escalated"])
        no_esc_pass = sum(1 for r in pre_pass if not r["escalated"])
        vis_fail = sum(1 for r in pre_fails if not r.get("pre_repair_visible_verify_ok"))
        sil_fail = sum(1 for r in pre_fails if r.get("pre_repair_visible_verify_ok"))
        false_spend = sum(
            float(r["cost_ledger"]["critique_cost_usd"])
            + float(r["cost_ledger"]["repair_cost_usd"])
            + float(r["cost_ledger"]["post_audit_cost_usd"])
            for r in pre_pass if r["escalated"]
        )
        ec_spend = sum(float(r["cost_usd"]) for r in ec_rows)
        sens_s = f"{esc_fail}/{len(pre_fails)} ({esc_fail/len(pre_fails):.4f})" if pre_fails else "N/A (0/0)"
        spec_s = f"{no_esc_pass}/{len(pre_pass)} ({no_esc_pass/len(pre_pass):.4f})" if pre_pass else "N/A (0/0)"
        return [
            f"  - `E_cond` transitions: `pre_fail={len(pre_fails)}` (`vis_fail={vis_fail}, silent_hidden_fail={sil_fail}`), `rescues={rescues}`, `regressions={regress}`, `critic_dismissed={cd}`, `reverted_regression={rr}`",
            f"  - `E_cond` triggers: `sensitivity={sens_s}`, `specificity={spec_s}`, `false_esc_cost_ratio={(false_spend/ec_spend) if ec_spend else 0.0:.4f}`",
        ]

    lines += ["", "## Per-Stratum Summary", ""]
    for strat in ("bespoke_dense_spec", "real_oss_scale"):
        lines.append(f"### `{strat}`")
        for arm in PROBE_ARMS:
            ar = by_strat_arm[(strat, arm)]
            p = sum(1 for r in ar if r["final_hidden_pass"])
            c = sum(float(r["cost_usd"]) for r in ar)
            lines.append(f"- **`{arm}`:** `{p}/{len(ar)}` (`{(p/len(ar)) if ar else 0.0:.4f}`), cost=`${c:.4f}`")
        lines.extend(_summarize_ec(by_strat_arm[(strat, "E_cond")]))
        lines.append("")

    lines += ["## Aggregate Summary", ""]
    for arm in PROBE_ARMS:
        ar = by_arm[arm]
        p = sum(1 for r in ar if r["final_hidden_pass"])
        c = sum(float(r["cost_usd"]) for r in ar)
        lines.append(f"- **`{arm}`:** `{p}/{len(ar)}` (`{(p/len(ar)) if ar else 0.0:.4f}`), cost=`${c:.4f}`")
    lines.extend(_summarize_ec(by_arm["E_cond"]))

    PROBE_REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "total_receipts": len(rows),
        "total_cost_usd": round(spent, 6),
        "budget_stopped": budget_stopped,
        "api_error_stopped": api_error_stopped,
        "budget_exhausted_all": bex_total,
        "budget_exhausted_a2": bex_a2,
        "timed_out_all": to_total,
        "timed_out_a2": to_a2,
        "report_path": str(PROBE_REPORT_PATH),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="OCMA-3 N01-N06 real-scale difficulty mechanism probe.")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--run-probe", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--hard-ceiling-usd", type=float, default=6.00)
    args = ap.parse_args()
    if args.verify:
        print(json.dumps(verify_probe_tasks(), indent=2))
    if args.run_probe:
        res = run_probe(workers=args.workers, hard_ceiling_usd=args.hard_ceiling_usd)
        print(json.dumps(res, indent=2))
        if res.get("api_error_stopped"):
            sys.exit(2)


if __name__ == "__main__":
    main()
