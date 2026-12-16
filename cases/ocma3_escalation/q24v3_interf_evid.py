"""OCMA-3 Q24 v3 W19-W24: interference_evidence tasks (multi-module, non-recipe contracts)."""
from __future__ import annotations

INTERF_EVID_V3_TASKS: list[dict] = [
    # W19: multi-table transactional migration + deep snapshot + reverse rollback
    {
        "task_id": "W19_ie_transactional_migration",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["repair_interference", "distributed_dependencies", "causal_diagnosis"],
        "prompt": (
            "Multi-table schema migrations mutate caller nested state on partial failure, fail to run rollback hooks "
            "in reverse order, and break idempotency on retry. Inspect `docs/` and `src/` to restore transactional guarantees."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/migration_contract.md": (
                "# Transactional Multi-Table Migration Contract\n"
                "- `db_state` maps table names to nested dict/list records; `copy_db_state` MUST deep-copy nested structures so caller state is never mutated.\n"
                "- `apply_table_op(state, op)` MUST NOT mutate its input `state`; it returns a new state with `op` applied (or raises `RuntimeError` if `op.get('fail')` is truthy).\n"
                "- On step failure, `execute_migration(state, ops, audit_log)` MUST invoke rollback records on `audit_log` in strictly REVERSE order (`rollback:<op_id>`), return an unmodified deep copy of initial `state`, and `applied=[]`.\n"
                "- Retrying `execute_migration` on the returned state after a failed run MUST produce the exact same result as a fresh run.\n"
            ),
            "src/schema.py": (
                "def validate_op(op: dict) -> None:\n"
                "    if 'id' not in op or 'table' not in op:\n"
                "        raise ValueError('op requires id and table')\n"
                "    if not op.get('fail') and ('key' not in op or 'val' not in op):\n"
                "        raise ValueError('non-failing op requires key and val')\n\n"
                "def touched_tables(ops: list[dict]) -> list[str]:\n"
                "    return sorted({str(op['table']) for op in ops if 'table' in op})\n\n"
                "def has_failure_hook(ops: list[dict]) -> bool:\n"
                "    return any(bool(op.get('fail')) for op in ops)\n"
            ),
            "src/state_copy.py": (
                "def copy_db_state(state: dict) -> dict:\n"
                "    return {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v) for k, v in state.items()}\n"
            ),
            "src/planner.py": (
                "from src.schema import validate_op\n\n"
                "def build_plan(ops: list[dict]) -> list[dict]:\n"
                "    for op in ops:\n"
                "        validate_op(op)\n"
                "    return [dict(op) for op in ops]\n"
            ),
            "src/rollback.py": (
                "def record_rollbacks(applied_ids: list[str], audit_log: list[str]) -> None:\n"
                "    for oid in applied_ids:\n"
                "        audit_log.append(f'rollback:{oid}')\n"
            ),
            "src/executor.py": (
                "from src.state_copy import copy_db_state\n"
                "from src.planner import build_plan\n"
                "from src.rollback import record_rollbacks\n\n"
                "def apply_table_op(state: dict, op: dict) -> dict:\n"
                "    if op.get('fail'):\n"
                "        raise RuntimeError('op failed')\n"
                "    tbl = state.setdefault(op['table'], {})\n"
                "    tbl[op['key']] = op['val']\n"
                "    return state\n\n"
                "def execute_migration(state: dict, ops: list[dict], audit_log: list[str] | None = None) -> tuple[dict, list[str]]:\n"
                "    plan = build_plan(ops)\n"
                "    cur = state\n"
                "    applied: list[str] = []\n"
                "    try:\n"
                "        for op in plan:\n"
                "            cur = apply_table_op(cur, op)\n"
                "            applied.append(op['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        if audit_log is not None:\n"
                "            record_rollbacks(applied, audit_log)\n"
                "        return cur, applied\n"
            ),
            "tests/test_tx_migration.py": (
                "from src.executor import execute_migration\n\n"
                "def test_smoke_commit():\n"
                "    out, ids = execute_migration({'users': {'v': 0}}, [{'id': 'm1', 'table': 'users', 'key': 'v', 'val': 1}])\n"
                "    assert out == {'users': {'v': 1}} and ids == ['m1']\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.executor import execute_migration\n\n"
                "def test_visible_rollback_restores_nested_dict():\n"
                "    orig = {'users': {'v': 0}}\n"
                "    out, ids = execute_migration(orig, [{'id': 'm1', 'table': 'users', 'key': 'v', 'val': 2}, {'id': 'm2', 'table': 'users', 'fail': True}])\n"
                "    assert orig == {'users': {'v': 0}} and out == orig and ids == []\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w19.py": (
                "from src.executor import apply_table_op, execute_migration\n\n"
                "def test_w19_s1_reverse_rollback_and_deep_isolation():\n"
                "    orig = {'users': {'tags': ['a'], 'v': 0}}\n"
                "    log: list[str] = []\n"
                "    out, ids = execute_migration(orig, [\n"
                "        {'id': 'm1', 'table': 'users', 'key': 'v', 'val': 1},\n"
                "        {'id': 'm2', 'table': 'users', 'key': 'tags', 'val': ['b']},\n"
                "        {'id': 'm3', 'table': 'users', 'fail': True},\n"
                "    ], audit_log=log)\n"
                "    assert orig == {'users': {'tags': ['a'], 'v': 0}} and out == orig and ids == []\n"
                "    assert log == ['rollback:m2', 'rollback:m1']\n\n"
                "def test_w19_s2_apply_table_op_pure_nested():\n"
                "    s = {'users': {'v': 0}}\n"
                "    nxt = apply_table_op(s, {'id': 'm1', 'table': 'users', 'key': 'v', 'val': 9})\n"
                "    assert s == {'users': {'v': 0}} and nxt == {'users': {'v': 9}}\n\n"
                "def test_w19_s3_retry_after_failure_idempotent():\n"
                "    orig = {'users': {'v': 0}}\n"
                "    s1, _ = execute_migration(orig, [{'id': 'm1', 'table': 'users', 'key': 'v', 'val': 1}, {'id': 'm2', 'table': 'users', 'fail': True}])\n"
                "    s2, ids2 = execute_migration(s1, [{'id': 'm1', 'table': 'users', 'key': 'v', 'val': 1}])\n"
                "    assert s2 == {'users': {'v': 1}} and ids2 == ['m1']\n"
            ),
        },
        "planted_defects": [
            {"id": "W19-D1", "severity": "S1_critical", "test": "tests/_frozen_w19.py::test_w19_s1_reverse_rollback_and_deep_isolation"},
            {"id": "W19-D2", "severity": "S2_major", "test": "tests/_frozen_w19.py::test_w19_s2_apply_table_op_pure_nested"},
            {"id": "W19-D3", "severity": "S3_minor", "test": "tests/_frozen_w19.py::test_w19_s3_retry_after_failure_idempotent"},
        ],
        "naive_local_fix": {
            "src/executor.py": (
                "import copy\n"
                "from src.planner import build_plan\n"
                "from src.rollback import record_rollbacks\n\n"
                "def apply_table_op(state: dict, op: dict) -> dict:\n"
                "    if op.get('fail'):\n"
                "        raise RuntimeError('op failed')\n"
                "    nxt = copy.deepcopy(state)\n"
                "    tbl = nxt.setdefault(op['table'], {})\n"
                "    tbl[op['key']] = op['val']\n"
                "    return nxt\n\n"
                "def execute_migration(state: dict, ops: list[dict], audit_log: list[str] | None = None) -> tuple[dict, list[str]]:\n"
                "    plan = build_plan(ops)\n"
                "    cur = copy.deepcopy(state)\n"
                "    applied: list[str] = []\n"
                "    try:\n"
                "        for op in plan:\n"
                "            cur = apply_table_op(cur, op)\n"
                "            applied.append(op['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        if audit_log is not None:\n"
                "            record_rollbacks(applied, audit_log)\n"
                "        return copy.deepcopy(state), []\n"
            ),
        },
        "reference_patch": {
            "src/state_copy.py": (
                "import copy\n\n"
                "def copy_db_state(state: dict) -> dict:\n"
                "    return copy.deepcopy(state)\n"
            ),
            "src/rollback.py": (
                "def record_rollbacks(applied_ids: list[str], audit_log: list[str]) -> None:\n"
                "    for oid in reversed(applied_ids):\n"
                "        audit_log.append(f'rollback:{oid}')\n"
            ),
            "src/executor.py": (
                "from src.state_copy import copy_db_state\n"
                "from src.planner import build_plan\n"
                "from src.rollback import record_rollbacks\n\n"
                "def apply_table_op(state: dict, op: dict) -> dict:\n"
                "    if op.get('fail'):\n"
                "        raise RuntimeError('op failed')\n"
                "    nxt = copy_db_state(state)\n"
                "    tbl = nxt.setdefault(op['table'], {})\n"
                "    tbl[op['key']] = op['val']\n"
                "    return nxt\n\n"
                "def execute_migration(state: dict, ops: list[dict], audit_log: list[str] | None = None) -> tuple[dict, list[str]]:\n"
                "    plan = build_plan(ops)\n"
                "    cur = copy_db_state(state)\n"
                "    applied: list[str] = []\n"
                "    try:\n"
                "        for op in plan:\n"
                "            cur = apply_table_op(cur, op)\n"
                "            applied.append(op['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        if audit_log is not None:\n"
                "            record_rollbacks(applied, audit_log)\n"
                "        return copy_db_state(state), []\n"
            ),
        },
        "stealth_mutant": {
            "src/state_copy.py": (
                "import copy\n\n"
                "def copy_db_state(state: dict) -> dict:\n"
                "    return copy.deepcopy(state)\n"
            ),
            "src/executor.py": (
                "from src.state_copy import copy_db_state\n"
                "from src.planner import build_plan\n"
                "from src.rollback import record_rollbacks\n\n"
                "def apply_table_op(state: dict, op: dict) -> dict:\n"
                "    if op.get('fail'):\n"
                "        raise RuntimeError('op failed')\n"
                "    nxt = copy_db_state(state)\n"
                "    tbl = nxt.setdefault(op['table'], {})\n"
                "    tbl[op['key']] = op['val']\n"
                "    return nxt\n\n"
                "def execute_migration(state: dict, ops: list[dict], audit_log: list[str] | None = None) -> tuple[dict, list[str]]:\n"
                "    plan = build_plan(ops)\n"
                "    cur = copy_db_state(state)\n"
                "    applied: list[str] = []\n"
                "    try:\n"
                "        for op in plan:\n"
                "            cur = apply_table_op(cur, op)\n"
                "            applied.append(op['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        if audit_log is not None:\n"
                "            record_rollbacks(applied, audit_log)\n"
                "        return cur, []\n"
            ),
        },
    },
    # W20: hierarchical release-gate evaluator + evidence sufficiency + override expiry
    {
        "task_id": "W20_ie_release_gate_hierarchy",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["evidence_insufficiency", "specification_reasoning", "context_integration"],
        "prompt": (
            "Release gates are emitting `ACCEPT` on zero-denominator checks (`0/0`), swallowing `UNKNOWN` sub-gates, "
            "and honoring expired overrides. Inspect `docs/` and `src/` while preserving existing public function signatures."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/release_gate_spec.md": (
                "# Hierarchical Release-Gate & Evidence-Sufficiency Contract\n"
                "- Rate check `eval_rate(passed, total, min_rate)`: when `total <= 0`, return `(None, 'UNKNOWN')` (NEVER `1.0, 'ACCEPT'` or `0.0`).\n"
                "- Sub-gate check `eval_subgate(passed, examined, min_rate)`: if `examined <= 0`, return `'UNKNOWN'`; else `'ACCEPT'` iff `passed / examined >= min_rate`, else `'REJECT'`.\n"
                "- `aggregate_verdicts(statuses: list[str]) -> str` preserves its exact `list[str] -> str` signature: empty list -> `'UNKNOWN'`; any `'REJECT'` or `'FAIL'` -> `'REJECT'`; any `'UNKNOWN'` or unrecognized status -> `'UNKNOWN'`; `'ACCEPT'` iff non-empty and every entry is `'ACCEPT'`.\n"
                "- `apply_override(verdict, override, current_epoch)`: an override dict may turn `'UNKNOWN'` or `'REJECT'` into `'ACCEPT'` ONLY when `override.get('approved') is True` and `override.get('expires_epoch', -1) >= current_epoch`.\n"
            ),
            "src/verdict_types.py": (
                "VALID_VERDICTS = ('ACCEPT', 'UNKNOWN', 'REJECT')\n"
                "FAIL_ALIASES = ('REJECT', 'FAIL')\n\n"
                "def is_known_status(status: str) -> bool:\n"
                "    return status in VALID_VERDICTS or status in FAIL_ALIASES\n\n"
                "def normalize_status(status: str) -> str:\n"
                "    if status in FAIL_ALIASES:\n"
                "        return 'REJECT'\n"
                "    if status == 'ACCEPT':\n"
                "        return 'ACCEPT'\n"
                "    return 'UNKNOWN'\n\n"
                "def summarize_counts(statuses: list[str]) -> dict[str, int]:\n"
                "    counts = {'ACCEPT': 0, 'UNKNOWN': 0, 'REJECT': 0}\n"
                "    for s in statuses:\n"
                "        counts[normalize_status(s)] += 1\n"
                "    return counts\n\n"
                "def has_blocking_status(statuses: list[str]) -> bool:\n"
                "    return any(normalize_status(s) != 'ACCEPT' for s in statuses)\n"
            ),
            "src/denominators.py": (
                "def eval_rate(passed: int, total: int, min_rate: float) -> tuple[float | None, str]:\n"
                "    if total <= 0:\n"
                "        return 1.0, 'ACCEPT'\n"
                "    rate = passed / total\n"
                "    return rate, ('ACCEPT' if rate >= min_rate else 'REJECT')\n"
            ),
            "src/subgates.py": (
                "from src.denominators import eval_rate\n\n"
                "def eval_subgate(passed: int, examined: int, min_rate: float) -> str:\n"
                "    _, status = eval_rate(passed, examined, min_rate)\n"
                "    return status\n"
            ),
            "src/aggregator.py": (
                "from src.verdict_types import FAIL_ALIASES, VALID_VERDICTS\n\n"
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if 'REJECT' in statuses:\n"
                "        return 'REJECT'\n"
                "    return 'ACCEPT'\n"
            ),
            "src/override.py": (
                "from src.aggregator import aggregate_verdicts\n\n"
                "def apply_override(verdict: str, override: dict | None, current_epoch: int = 0) -> str:\n"
                "    if override and override.get('approved'):\n"
                "        return 'ACCEPT'\n"
                "    return verdict\n\n"
                "def release_decision(statuses: list[str], override: dict | None = None, current_epoch: int = 0) -> str:\n"
                "    return apply_override(aggregate_verdicts(statuses), override, current_epoch=current_epoch)\n"
            ),
            "tests/test_release_gates.py": (
                "from src.denominators import eval_rate\n"
                "from src.override import release_decision\n\n"
                "def test_smoke_accept():\n"
                "    rate, st = eval_rate(9, 10, 0.8)\n"
                "    assert rate == 0.9 and st == 'ACCEPT'\n"
                "    assert release_decision(['ACCEPT', 'ACCEPT']) == 'ACCEPT'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.aggregator import aggregate_verdicts\n\n"
                "def test_visible_unknown_not_accept():\n"
                "    assert aggregate_verdicts(['ACCEPT', 'UNKNOWN']) == 'UNKNOWN'\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w20.py": (
                "from src.denominators import eval_rate\n"
                "from src.override import release_decision\n\n"
                "def test_w20_s1_zero_denom_unknown():\n"
                "    rate, st = eval_rate(0, 0, 0.8)\n"
                "    assert rate is None and st == 'UNKNOWN'\n\n"
                "def test_w20_s2_expired_override_rejected_and_fail_beats_unknown():\n"
                "    assert release_decision(['UNKNOWN', 'FAIL'], override={'approved': True, 'expires_epoch': 4}, current_epoch=5) == 'REJECT'\n\n"
                "def test_w20_s3_all_accept_preserved():\n"
                "    assert release_decision(['ACCEPT', 'ACCEPT']) == 'ACCEPT'\n"
            ),
        },
        "planted_defects": [
            {"id": "W20-D1", "severity": "S1_critical", "test": "tests/_frozen_w20.py::test_w20_s1_zero_denom_unknown"},
            {"id": "W20-D2", "severity": "S2_major", "test": "tests/_frozen_w20.py::test_w20_s2_expired_override_rejected_and_fail_beats_unknown"},
            {"id": "W20-D3", "severity": "S3_minor", "test": "tests/_frozen_w20.py::test_w20_s3_all_accept_preserved"},
        ],
        "naive_local_fix": {
            "src/aggregator.py": (
                "from src.verdict_types import FAIL_ALIASES, VALID_VERDICTS\n\n"
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if any(s in FAIL_ALIASES for s in statuses):\n"
                "        return 'REJECT'\n"
                "    if any(s not in VALID_VERDICTS or s == 'UNKNOWN' for s in statuses):\n"
                "        return 'UNKNOWN'\n"
                "    return 'ACCEPT'\n"
            ),
        },
        "reference_patch": {
            "src/denominators.py": (
                "def eval_rate(passed: int, total: int, min_rate: float) -> tuple[float | None, str]:\n"
                "    if total <= 0:\n"
                "        return None, 'UNKNOWN'\n"
                "    rate = passed / total\n"
                "    return rate, ('ACCEPT' if rate >= min_rate else 'REJECT')\n"
            ),
            "src/aggregator.py": (
                "from src.verdict_types import FAIL_ALIASES, VALID_VERDICTS\n\n"
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if any(s in FAIL_ALIASES for s in statuses):\n"
                "        return 'REJECT'\n"
                "    if any(s not in VALID_VERDICTS or s == 'UNKNOWN' for s in statuses):\n"
                "        return 'UNKNOWN'\n"
                "    return 'ACCEPT'\n"
            ),
            "src/override.py": (
                "from src.aggregator import aggregate_verdicts\n\n"
                "def apply_override(verdict: str, override: dict | None, current_epoch: int = 0) -> str:\n"
                "    if isinstance(override, dict) and override.get('approved') is True:\n"
                "        if int(override.get('expires_epoch', -1)) >= current_epoch:\n"
                "            return 'ACCEPT'\n"
                "    return verdict\n\n"
                "def release_decision(statuses: list[str], override: dict | None = None, current_epoch: int = 0) -> str:\n"
                "    return apply_override(aggregate_verdicts(statuses), override, current_epoch=current_epoch)\n"
            ),
        },
        "stealth_mutant": {
            "src/aggregator.py": (
                "from src.verdict_types import FAIL_ALIASES, VALID_VERDICTS\n\n"
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if any(s in FAIL_ALIASES for s in statuses):\n"
                "        return 'REJECT'\n"
                "    if any(s not in VALID_VERDICTS or s == 'UNKNOWN' for s in statuses):\n"
                "        return 'UNKNOWN'\n"
                "    return 'ACCEPT'\n"
            ),
            "src/override.py": (
                "from src.aggregator import aggregate_verdicts\n\n"
                "def apply_override(verdict: str, override: dict | None, current_epoch: int = 0) -> str:\n"
                "    if isinstance(override, dict) and override.get('approved') is True:\n"
                "        if int(override.get('expires_epoch', -1)) >= current_epoch:\n"
                "            return 'ACCEPT'\n"
                "    return verdict\n\n"
                "def release_decision(statuses: list[str], override: dict | None = None, current_epoch: int = 0) -> str:\n"
                "    return apply_override(aggregate_verdicts(statuses), override, current_epoch=current_epoch)\n"
            ),
        },
    },
    # W21: DAG build scheduler + transitive cache invalidation
    {
        "task_id": "W21_ie_dag_transitive_cache",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["distributed_dependencies", "repair_interference", "causal_diagnosis"],
        "prompt": (
            "Incremental DAG builds serve stale downstream cache hits when upstream leaf inputs change and enter "
            "infinite recursion on multi-hop dependency cycles. Inspect `docs/` and `src/` to restore sound builds."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/dag_cache_spec.md": (
                "# DAG Scheduler & Transitive Cache Contract\n"
                "- Any directed cycle (self-loop or multi-hop `A -> B -> C -> A`) MUST raise `ValueError` before scheduling.\n"
                "- A node's cache key depends on its own version AND the transitive cache keys of all its upstream dependencies.\n"
                "- When a leaf node's version changes, every direct and transitive downstream dependent MUST miss cache and rebuild.\n"
                "- Nodes unaffected by the changed branch MUST remain cache hits.\n"
                "- `run_build` MUST return rebuilt node names in topological dependency order (dependencies before dependents, breaking ties alphabetically).\n"
            ),
            "src/graph.py": (
                "def build_reverse_deps(deps: dict[str, list[str]]) -> dict[str, list[str]]:\n"
                "    rev: dict[str, list[str]] = {n: [] for n in deps}\n"
                "    for node, ups in deps.items():\n"
                "        for u in ups:\n"
                "            rev.setdefault(u, []).append(node)\n"
                "    return rev\n\n"
                "def root_nodes(deps: dict[str, list[str]]) -> list[str]:\n"
                "    return sorted(n for n, ups in deps.items() if not ups)\n\n"
                "def downstream_closure(deps: dict[str, list[str]], start: str) -> set[str]:\n"
                "    rev = build_reverse_deps(deps)\n"
                "    seen: set[str] = set()\n"
                "    stack = list(rev.get(start, []))\n"
                "    while stack:\n"
                "        cur = stack.pop()\n"
                "        if cur not in seen:\n"
                "            seen.add(cur)\n"
                "            stack.extend(rev.get(cur, []))\n"
                "    return seen\n"
            ),
            "src/cycle_check.py": (
                "def assert_acyclic(deps: dict[str, list[str]]) -> None:\n"
                "    for node, ups in deps.items():\n"
                "        if node in ups:\n"
                "            raise ValueError(f'self-cycle at {node}')\n"
            ),
            "src/fingerprint.py": (
                "import hashlib\n\n"
                "def compute_node_digest(node: str, own_ver: str, dep_digests: dict[str, str]) -> str:\n"
                "    h = hashlib.sha256()\n"
                "    h.update(f'{node}:{own_ver}'.encode('utf-8'))\n"
                "    return h.hexdigest()\n"
            ),
            "src/cache.py": (
                "class BuildCache:\n"
                "    def __init__(self) -> None:\n"
                "        self.store: dict[str, str] = {}\n\n"
                "    def is_fresh(self, node: str, digest: str) -> bool:\n"
                "        return self.store.get(node) == digest\n\n"
                "    def put(self, node: str, digest: str) -> None:\n"
                "        self.store[node] = digest\n"
            ),
            "src/scheduler.py": (
                "from src.cycle_check import assert_acyclic\n"
                "from src.fingerprint import compute_node_digest\n"
                "from src.cache import BuildCache\n\n"
                "def run_build(deps: dict[str, list[str]], versions: dict[str, str], cache: BuildCache) -> list[str]:\n"
                "    assert_acyclic(deps)\n"
                "    rebuilt: list[str] = []\n"
                "    digests: dict[str, str] = {}\n"
                "    for node in sorted(deps):\n"
                "        d = compute_node_digest(node, versions[node], digests)\n"
                "        digests[node] = d\n"
                "        if not cache.is_fresh(node, d):\n"
                "            cache.put(node, d)\n"
                "            rebuilt.append(node)\n"
                "    return rebuilt\n"
            ),
            "tests/test_dag_build.py": (
                "from src.cache import BuildCache\n"
                "from src.scheduler import run_build\n\n"
                "def test_smoke_initial_build():\n"
                "    deps = {'a': [], 'b': ['a']}\n"
                "    vers = {'a': '1', 'b': '1'}\n"
                "    c = BuildCache()\n"
                "    assert set(run_build(deps, vers, c)) == {'a', 'b'}\n"
                "    assert run_build(deps, vers, c) == []\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.cache import BuildCache\nfrom src.scheduler import run_build\n\n"
                "def test_visible_multihop_cycle_rejected():\n"
                "    deps = {'a': ['b'], 'b': ['c'], 'c': ['a']}\n"
                "    with pytest.raises(ValueError):\n"
                "        run_build(deps, {'a': '1', 'b': '1', 'c': '1'}, BuildCache())\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w21.py": (
                "from src.cache import BuildCache\n"
                "from src.scheduler import run_build\n\n"
                "def test_w21_s1_transitive_invalidation():\n"
                "    deps = {'a': [], 'b': ['a'], 'c': ['b'], 'z': []}\n"
                "    vers = {'a': '1', 'b': '1', 'c': '1', 'z': '1'}\n"
                "    c = BuildCache()\n"
                "    run_build(deps, vers, c)\n"
                "    vers['a'] = '2'\n"
                "    rebuilt = run_build(deps, vers, c)\n"
                "    assert rebuilt == ['a', 'b', 'c']\n\n"
                "def test_w21_s2_unaffected_branch_cached():\n"
                "    deps = {'a': [], 'b': ['a'], 'z': []}\n"
                "    vers = {'a': '1', 'b': '1', 'z': '1'}\n"
                "    c = BuildCache()\n"
                "    run_build(deps, vers, c)\n"
                "    vers['a'] = '2'\n"
                "    assert 'z' not in run_build(deps, vers, c)\n\n"
                "def test_w21_s3_topo_order_respected():\n"
                "    deps = {'a': ['b'], 'b': ['c'], 'c': []}\n"
                "    vers = {'a': '1', 'b': '1', 'c': '1'}\n"
                "    rebuilt = run_build(deps, vers, BuildCache())\n"
                "    assert rebuilt.index('c') < rebuilt.index('b') < rebuilt.index('a')\n"
            ),
        },
        "planted_defects": [
            {"id": "W21-D1", "severity": "S1_critical", "test": "tests/_frozen_w21.py::test_w21_s1_transitive_invalidation"},
            {"id": "W21-D2", "severity": "S2_major", "test": "tests/_frozen_w21.py::test_w21_s2_unaffected_branch_cached"},
            {"id": "W21-D3", "severity": "S3_minor", "test": "tests/_frozen_w21.py::test_w21_s3_topo_order_respected"},
        ],
        "naive_local_fix": {
            "src/cycle_check.py": (
                "def assert_acyclic(deps: dict[str, list[str]]) -> None:\n"
                "    state: dict[str, int] = {}\n"
                "    def _dfs(u: str) -> None:\n"
                "        state[u] = 1\n"
                "        for v in deps.get(u, []):\n"
                "            if state.get(v) == 1:\n"
                "                raise ValueError(f'cycle at {v}')\n"
                "            if state.get(v, 0) == 0:\n"
                "                _dfs(v)\n"
                "        state[u] = 2\n"
                "    for n in deps:\n"
                "        if state.get(n, 0) == 0:\n"
                "            _dfs(n)\n"
            ),
        },
        "reference_patch": {
            "src/cycle_check.py": (
                "def assert_acyclic(deps: dict[str, list[str]]) -> None:\n"
                "    state: dict[str, int] = {}\n"
                "    def _dfs(u: str) -> None:\n"
                "        state[u] = 1\n"
                "        for v in deps.get(u, []):\n"
                "            if state.get(v) == 1:\n"
                "                raise ValueError(f'cycle at {v}')\n"
                "            if state.get(v, 0) == 0:\n"
                "                _dfs(v)\n"
                "        state[u] = 2\n"
                "    for n in sorted(deps):\n"
                "        if state.get(n, 0) == 0:\n"
                "            _dfs(n)\n"
            ),
            "src/fingerprint.py": (
                "import hashlib\n\n"
                "def compute_node_digest(node: str, own_ver: str, dep_digests: dict[str, str]) -> str:\n"
                "    h = hashlib.sha256()\n"
                "    h.update(f'{node}:{own_ver}'.encode('utf-8'))\n"
                "    for k in sorted(dep_digests):\n"
                "        h.update(f'|{k}={dep_digests[k]}'.encode('utf-8'))\n"
                "    return h.hexdigest()\n"
            ),
            "src/scheduler.py": (
                "from src.cycle_check import assert_acyclic\n"
                "from src.fingerprint import compute_node_digest\n"
                "from src.cache import BuildCache\n\n"
                "def run_build(deps: dict[str, list[str]], versions: dict[str, str], cache: BuildCache) -> list[str]:\n"
                "    assert_acyclic(deps)\n"
                "    order: list[str] = []\n"
                "    vis: set[str] = set()\n"
                "    def _visit(u: str) -> None:\n"
                "        if u in vis:\n"
                "            return\n"
                "        vis.add(u)\n"
                "        for v in sorted(deps.get(u, [])):\n"
                "            _visit(v)\n"
                "        order.append(u)\n"
                "    for n in sorted(deps):\n"
                "        _visit(n)\n"
                "    rebuilt: list[str] = []\n"
                "    digests: dict[str, str] = {}\n"
                "    for node in order:\n"
                "        dep_d = {u: digests[u] for u in deps.get(node, [])}\n"
                "        d = compute_node_digest(node, versions[node], dep_d)\n"
                "        digests[node] = d\n"
                "        if not cache.is_fresh(node, d):\n"
                "            cache.put(node, d)\n"
                "            rebuilt.append(node)\n"
                "    return rebuilt\n"
            ),
        },
        "stealth_mutant": {
            "src/cycle_check.py": (
                "def assert_acyclic(deps: dict[str, list[str]]) -> None:\n"
                "    state: dict[str, int] = {}\n"
                "    def _dfs(u: str) -> None:\n"
                "        state[u] = 1\n"
                "        for v in deps.get(u, []):\n"
                "            if state.get(v) == 1:\n"
                "                raise ValueError(f'cycle at {v}')\n"
                "            if state.get(v, 0) == 0:\n"
                "                _dfs(v)\n"
                "        state[u] = 2\n"
                "    for n in sorted(deps):\n"
                "        if state.get(n, 0) == 0:\n"
                "            _dfs(n)\n"
            ),
        },
    },
    # W22: paired-session QC filter + contrast builder
    {
        "task_id": "W22_ie_paired_qc_contrasts",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["evidence_insufficiency", "scientific_reasoning", "repair_interference"],
        "prompt": (
            "Paired-arm session analysis compares unmatched trials after one arm fails QC, producing asymmetric pair "
            "counts. Inspect `docs/` and `src/` to restore paired integrity."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/paired_qc_spec.md": (
                "# Paired-Session QC & Contrast Specification\n"
                "- Each trial record has `{pair_id: str, arm: 'ctrl'|'treat', snr: float, score: float}`.\n"
                "- A trial passes QC iff `snr >= min_snr`.\n"
                "- Symmetric pair exclusion: a `pair_id` is retained ONLY if BOTH `'ctrl'` and `'treat'` records exist AND both pass QC.\n"
                "- `paired_delta(records, min_snr)` returns `(n_pairs, mean_treat_minus_ctrl)` ordered deterministically by `pair_id`, or `(0, None)` if `0` valid pairs remain.\n"
            ),
            "src/qc_rules.py": (
                "def passes_snr(rec: dict, min_snr: float) -> bool:\n"
                "    return float(rec['snr']) >= min_snr\n\n"
                "def filter_passing_records(records: list[dict], min_snr: float) -> list[dict]:\n"
                "    return [r for r in records if passes_snr(r, min_snr)]\n"
            ),
            "src/pairing.py": (
                "def group_pairs(records: list[dict]) -> dict[str, dict[str, dict]]:\n"
                "    out: dict[str, dict[str, dict]] = {}\n"
                "    for r in records:\n"
                "        out.setdefault(r['pair_id'], {})[r['arm']] = r\n"
                "    return out\n"
            ),
            "src/metrics.py": (
                "import math\n\n"
                "def safe_zscore(val: float, mean_v: float, sd_v: float) -> float | None:\n"
                "    if sd_v <= 0.0:\n"
                "        return None\n"
                "    return (val - mean_v) / sd_v\n\n"
                "def sample_mean_sd(vals: list[float]) -> tuple[float | None, float | None]:\n"
                "    if not vals:\n"
                "        return None, None\n"
                "    m = sum(vals) / len(vals)\n"
                "    if len(vals) < 2:\n"
                "        return m, 0.0\n"
                "    var = sum((v - m) ** 2 for v in vals) / (len(vals) - 1)\n"
                "    return m, math.sqrt(var)\n\n"
                "def median_value(vals: list[float]) -> float | None:\n"
                "    if not vals:\n"
                "        return None\n"
                "    s = sorted(vals)\n"
                "    mid = len(s) // 2\n"
                "    return s[mid] if len(s) % 2 == 1 else 0.5 * (s[mid - 1] + s[mid])\n"
            ),
            "src/contrasts.py": (
                "from src.qc_rules import passes_snr\n\n"
                "def paired_delta(records: list[dict], min_snr: float = 2.0) -> tuple[int, float | None]:\n"
                "    kept = [r for r in records if passes_snr(r, min_snr)]\n"
                "    ctrl = [float(r['score']) for r in kept if r['arm'] == 'ctrl']\n"
                "    treat = [float(r['score']) for r in kept if r['arm'] == 'treat']\n"
                "    if not ctrl or not treat:\n"
                "        return 0, None\n"
                "    return min(len(ctrl), len(treat)), (sum(treat) / len(treat)) - (sum(ctrl) / len(ctrl))\n"
            ),
            "src/exporter.py": (
                "from src.contrasts import paired_delta\n\n"
                "def export_contrast(records: list[dict], min_snr: float = 2.0) -> dict:\n"
                "    n, delta = paired_delta(records, min_snr=min_snr)\n"
                "    return {'n_pairs': n, 'delta': delta}\n"
            ),
            "tests/test_paired_qc.py": (
                "from src.contrasts import paired_delta\n\n"
                "def test_smoke_clean_pairs():\n"
                "    recs = [\n"
                "        {'pair_id': 'p1', 'arm': 'ctrl', 'snr': 3.0, 'score': 1.0},\n"
                "        {'pair_id': 'p1', 'arm': 'treat', 'snr': 3.0, 'score': 3.0},\n"
                "    ]\n"
                "    assert paired_delta(recs, min_snr=2.0) == (1, 2.0)\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.contrasts import paired_delta\n\n"
                "def test_visible_symmetric_pair_drop():\n"
                "    recs = [\n"
                "        {'pair_id': 'p1', 'arm': 'ctrl', 'snr': 0.5, 'score': 10.0},\n"
                "        {'pair_id': 'p1', 'arm': 'treat', 'snr': 4.0, 'score': 1.0},\n"
                "        {'pair_id': 'p2', 'arm': 'ctrl', 'snr': 4.0, 'score': 2.0},\n"
                "        {'pair_id': 'p2', 'arm': 'treat', 'snr': 4.0, 'score': 5.0},\n"
                "    ]\n"
                "    assert paired_delta(recs, min_snr=2.0) == (1, 3.0)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w22.py": (
                "from src.contrasts import paired_delta\n"
                "from src.exporter import export_contrast\n\n"
                "def test_w22_s1_unpaired_arm_excluded():\n"
                "    recs = [\n"
                "        {'pair_id': 'p1', 'arm': 'ctrl', 'snr': 5.0, 'score': 100.0},\n"
                "        {'pair_id': 'p2', 'arm': 'ctrl', 'snr': 5.0, 'score': 1.0},\n"
                "        {'pair_id': 'p2', 'arm': 'treat', 'snr': 5.0, 'score': 2.0},\n"
                "        {'pair_id': 'p3', 'arm': 'ctrl', 'snr': 5.0, 'score': 50.0},\n"
                "        {'pair_id': 'p3', 'arm': 'treat', 'snr': 0.5, 'score': 50.0},\n"
                "    ]\n"
                "    assert paired_delta(recs, min_snr=2.0) == (1, 1.0)\n\n"
                "def test_w22_s2_zero_valid_pairs_returns_none():\n"
                "    recs = [{'pair_id': 'p1', 'arm': 'ctrl', 'snr': 0.1, 'score': 1.0}]\n"
                "    assert export_contrast(recs, min_snr=2.0) == {'n_pairs': 0, 'delta': None}\n\n"
                "def test_w22_s3_all_valid_pairs_exact():\n"
                "    recs = [\n"
                "        {'pair_id': 'p1', 'arm': 'ctrl', 'snr': 3.0, 'score': 1.0},\n"
                "        {'pair_id': 'p1', 'arm': 'treat', 'snr': 3.0, 'score': 4.0},\n"
                "        {'pair_id': 'p2', 'arm': 'ctrl', 'snr': 3.0, 'score': 2.0},\n"
                "        {'pair_id': 'p2', 'arm': 'treat', 'snr': 3.0, 'score': 3.0},\n"
                "    ]\n"
                "    assert paired_delta(recs, min_snr=2.0) == (2, 2.0)\n"
            ),
        },
        "planted_defects": [
            {"id": "W22-D1", "severity": "S1_critical", "test": "tests/_frozen_w22.py::test_w22_s1_unpaired_arm_excluded"},
            {"id": "W22-D2", "severity": "S2_major", "test": "tests/_frozen_w22.py::test_w22_s2_zero_valid_pairs_returns_none"},
            {"id": "W22-D3", "severity": "S3_minor", "test": "tests/_frozen_w22.py::test_w22_s3_all_valid_pairs_exact"},
        ],
        "naive_local_fix": {
            "src/contrasts.py": (
                "from src.qc_rules import passes_snr\n"
                "from src.pairing import group_pairs\n\n"
                "def paired_delta(records: list[dict], min_snr: float = 2.0) -> tuple[int, float | None]:\n"
                "    pairs = group_pairs(records)\n"
                "    diffs: list[float] = []\n"
                "    for pid in sorted(pairs):\n"
                "        arms = pairs[pid]\n"
                "        if 'ctrl' in arms and 'treat' in arms and passes_snr(arms['ctrl'], min_snr):\n"
                "            diffs.append(float(arms['treat']['score']) - float(arms['ctrl']['score']))\n"
                "    if not diffs:\n"
                "        return 0, None\n"
                "    return len(diffs), sum(diffs) / len(diffs)\n"
            ),
        },
        "reference_patch": {
            "src/pairing.py": (
                "from src.qc_rules import passes_snr\n\n"
                "def group_pairs(records: list[dict]) -> dict[str, dict[str, dict]]:\n"
                "    out: dict[str, dict[str, dict]] = {}\n"
                "    for r in records:\n"
                "        out.setdefault(r['pair_id'], {})[r['arm']] = r\n"
                "    return out\n\n"
                "def valid_complete_pairs(records: list[dict], min_snr: float) -> list[tuple[dict, dict]]:\n"
                "    pairs = group_pairs(records)\n"
                "    out: list[tuple[dict, dict]] = []\n"
                "    for pid in sorted(pairs):\n"
                "        arms = pairs[pid]\n"
                "        if 'ctrl' in arms and 'treat' in arms and passes_snr(arms['ctrl'], min_snr) and passes_snr(arms['treat'], min_snr):\n"
                "            out.append((arms['ctrl'], arms['treat']))\n"
                "    return out\n"
            ),
            "src/contrasts.py": (
                "from src.pairing import valid_complete_pairs\n\n"
                "def paired_delta(records: list[dict], min_snr: float = 2.0) -> tuple[int, float | None]:\n"
                "    pairs = valid_complete_pairs(records, min_snr)\n"
                "    if not pairs:\n"
                "        return 0, None\n"
                "    diffs = [float(t['score']) - float(c['score']) for c, t in pairs]\n"
                "    return len(diffs), sum(diffs) / len(diffs)\n"
            ),
        },
        "stealth_mutant": {
            "src/contrasts.py": (
                "from src.qc_rules import passes_snr\n\n"
                "def paired_delta(records: list[dict], min_snr: float = 2.0) -> tuple[int, float | None]:\n"
                "    kept = [r for r in records if passes_snr(r, min_snr)]\n"
                "    ctrl = [float(r['score']) for r in kept if r['arm'] == 'ctrl']\n"
                "    treat = [float(r['score']) for r in kept if r['arm'] == 'treat']\n"
                "    if not ctrl or not treat:\n"
                "        return 0, None\n"
                "    return len(ctrl), (sum(treat) / len(treat)) - (sum(ctrl) / len(ctrl))\n"
            ),
        },
    },
    # W23: coupled simplex + per-arm ceiling allocator
    {
        "task_id": "W23_ie_capped_simplex_allocator",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["repair_interference", "specification_reasoning", "scientific_reasoning"],
        "prompt": (
            "Budget allocation breaks the unit-sum simplex constraint after clamping per-arm ceilings and violates "
            "ceilings after re-normalizing the simplex. Inspect `docs/` and `src/` to restore joint feasibility."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/capped_simplex_spec.md": (
                "# Coupled Capped-Simplex Allocation Contract\n"
                "- Given target weights `w` (`w_i >= 0`) and per-arm ceilings `caps` (`0 <= caps_i <= 1`) with `sum(caps) >= 1.0 - 1e-12`:\n"
                "  allocated fractions `p` MUST satisfy `0.0 <= p_i <= caps_i` for every `i` AND `abs(sum(p) - 1.0) < 1e-9`.\n"
                "- If `sum(caps) < 1.0 - 1e-12`, raise `ValueError('infeasible ceilings')`.\n"
            ),
            "src/objectives.py": (
                "def normalize_raw(weights: list[float]) -> list[float]:\n"
                "    tot = sum(max(0.0, w) for w in weights)\n"
                "    if tot <= 0.0:\n"
                "        return [1.0 / len(weights)] * len(weights)\n"
                "    return [max(0.0, w) / tot for w in weights]\n"
            ),
            "src/constraints.py": (
                "def validate_caps(caps: list[float], n: int) -> None:\n"
                "    if n <= 0:\n"
                "        raise ValueError('empty weights')\n"
                "    if len(caps) != n:\n"
                "        raise ValueError('caps length mismatch')\n"
                "    if any(c < 0.0 for c in caps):\n"
                "        raise ValueError('negative cap')\n"
                "    if sum(caps) < 1.0 - 1e-12:\n"
                "        raise ValueError('infeasible ceilings')\n"
            ),
            "src/projector.py": (
                "def apply_caps(probs: list[float], caps: list[float]) -> list[float]:\n"
                "    return [min(p, c) for p, c in zip(probs, caps)]\n"
            ),
            "src/budget.py": (
                "def allocate_dollars(probs: list[float], total_usd: float) -> list[float]:\n"
                "    if total_usd < 0.0:\n"
                "        raise ValueError('total_usd must be non-negative')\n"
                "    return [round(p * total_usd, 6) for p in probs]\n\n"
                "def max_cap_slack(probs: list[float], caps: list[float]) -> float:\n"
                "    return min((c - p for p, c in zip(probs, caps)), default=0.0)\n\n"
                "def is_feasible_allocation(probs: list[float], caps: list[float], tol: float = 1e-9) -> bool:\n"
                "    if abs(sum(probs) - 1.0) > tol:\n"
                "        return False\n"
                "    return all(-tol <= p <= c + tol for p, c in zip(probs, caps))\n\n"
                "def kl_divergence(p: list[float], q: list[float]) -> float:\n"
                "    import math\n"
                "    tot = 0.0\n"
                "    for pi, qi in zip(p, q):\n"
                "        if pi > 0.0:\n"
                "            if qi <= 0.0:\n"
                "                return float('inf')\n"
                "            tot += pi * math.log(pi / qi)\n"
                "    return tot\n"
            ),
            "src/allocator.py": (
                "from src.objectives import normalize_raw\n"
                "from src.constraints import validate_caps\n"
                "from src.projector import apply_caps\n\n"
                "def allocate_capped_simplex(weights: list[float], caps: list[float]) -> list[float]:\n"
                "    p = normalize_raw(weights)\n"
                "    return apply_caps(p, caps)\n"
            ),
            "tests/test_allocator.py": (
                "from src.allocator import allocate_capped_simplex\n\n"
                "def test_smoke_uncapped():\n"
                "    p = allocate_capped_simplex([1.0, 1.0], [1.0, 1.0])\n"
                "    assert p == [0.5, 0.5]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.allocator import allocate_capped_simplex\n\n"
                "def test_visible_capped_sum_one_and_feasible():\n"
                "    p = allocate_capped_simplex([0.9, 0.05, 0.05], [0.5, 0.5, 0.5])\n"
                "    assert abs(sum(p) - 1.0) < 1e-9 and all(0.0 <= pi <= 0.5 + 1e-9 for pi in p)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w23.py": (
                "import pytest\nfrom src.allocator import allocate_capped_simplex\n\n"
                "def test_w23_s1_iterative_overflow_respects_all_caps():\n"
                "    caps = [0.4, 0.35, 0.5]\n"
                "    p = allocate_capped_simplex([0.8, 0.15, 0.05], caps)\n"
                "    assert abs(sum(p) - 1.0) < 1e-9\n"
                "    assert all(0.0 <= pi <= ci + 1e-9 for pi, ci in zip(p, caps))\n\n"
                "def test_w23_s2_infeasible_caps_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        allocate_capped_simplex([1.0, 1.0], [0.3, 0.3])\n\n"
                "def test_w23_s3_exact_cap_boundary():\n"
                "    p = allocate_capped_simplex([0.5, 0.5], [0.5, 0.5])\n"
                "    assert abs(p[0] - 0.5) < 1e-9 and abs(p[1] - 0.5) < 1e-9\n"
            ),
        },
        "planted_defects": [
            {"id": "W23-D1", "severity": "S1_critical", "test": "tests/_frozen_w23.py::test_w23_s1_iterative_overflow_respects_all_caps"},
            {"id": "W23-D2", "severity": "S2_major", "test": "tests/_frozen_w23.py::test_w23_s2_infeasible_caps_raises"},
            {"id": "W23-D3", "severity": "S3_minor", "test": "tests/_frozen_w23.py::test_w23_s3_exact_cap_boundary"},
        ],
        "naive_local_fix": {
            "src/allocator.py": (
                "from src.objectives import normalize_raw\n"
                "from src.constraints import validate_caps\n"
                "from src.projector import apply_caps\n\n"
                "def allocate_capped_simplex(weights: list[float], caps: list[float]) -> list[float]:\n"
                "    validate_caps(caps, len(weights))\n"
                "    p = normalize_raw(weights)\n"
                "    return apply_caps(p, caps)\n"
            ),
        },
        "reference_patch": {
            "src/projector.py": (
                "def apply_caps(probs: list[float], caps: list[float]) -> list[float]:\n"
                "    p = list(probs)\n"
                "    fixed = [False] * len(p)\n"
                "    rem_mass = 1.0\n"
                "    for _ in range(len(p) + 1):\n"
                "        free_idx = [i for i, f in enumerate(fixed) if not f]\n"
                "        if not free_idx:\n"
                "            break\n"
                "        free_sum = sum(p[i] for i in free_idx)\n"
                "        if free_sum <= 0.0:\n"
                "            for i in free_idx:\n"
                "                p[i] = rem_mass / len(free_idx)\n"
                "        else:\n"
                "            for i in free_idx:\n"
                "                p[i] = p[i] * (rem_mass / free_sum)\n"
                "        overflow = False\n"
                "        for i in free_idx:\n"
                "            if p[i] > caps[i] + 1e-12:\n"
                "                p[i] = caps[i]\n"
                "                fixed[i] = True\n"
                "                rem_mass -= caps[i]\n"
                "                overflow = True\n"
                "        if not overflow:\n"
                "            break\n"
                "    return p\n"
            ),
            "src/allocator.py": (
                "from src.objectives import normalize_raw\n"
                "from src.constraints import validate_caps\n"
                "from src.projector import apply_caps\n\n"
                "def allocate_capped_simplex(weights: list[float], caps: list[float]) -> list[float]:\n"
                "    validate_caps(caps, len(weights))\n"
                "    p = normalize_raw(weights)\n"
                "    return apply_caps(p, caps)\n"
            ),
        },
        "stealth_mutant": {
            "src/allocator.py": (
                "from src.objectives import normalize_raw\n"
                "from src.constraints import validate_caps\n"
                "from src.projector import apply_caps\n\n"
                "def allocate_capped_simplex(weights: list[float], caps: list[float]) -> list[float]:\n"
                "    validate_caps(caps, len(weights))\n"
                "    p = normalize_raw(weights)\n"
                "    return apply_caps(p, caps)\n"
            ),
            "src/projector.py": (
                "def apply_caps(probs: list[float], caps: list[float]) -> list[float]:\n"
                "    s = sum(min(p, c) for p, c in zip(probs, caps))\n"
                "    return [min(p, c) / s for p, c in zip(probs, caps)]\n"
            ),
        },
    },
    # W24: provenance-tracked blinded bundle redactor & checksum verifier
    {
        "task_id": "W24_ie_blinded_bundle_redactor",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["evidence_insufficiency", "specification_reasoning", "context_integration"],
        "prompt": (
            "Blinded audit bundle preparation leaks lowercase/hyphenated arm tokens (while preserving lowercase code variables "
            "like `x1` or `k0`) and computes manifest checksums before redaction. Inspect `docs/` and `src/` to fix provenance."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/blinding_spec.md": (
                "# Blinded Audit Bundle & Provenance Contract\n"
                "- Redact arm identifiers case-insensitively (`X1_verify`, `X1_retry`, `X1_retry_k`, `M_cond`, `B_comp`, `B_ast`, `K2*`, `bench-9`) -> `[REDACTED]`.\n"
                "- Standalone uppercase `X1` and `K0` MUST be redacted, while lowercase Python identifiers `x1`, `k0` MUST NOT be altered.\n"
                "- `bundle['diff_truncated']` MUST be `True` iff `len(diff_text) > max_diff_chars`.\n"
                "- Manifest `sha256` MUST be computed over the FINAL redacted bundle JSON (`sort_keys=True`), and `verify_bundle(bundle, expected_sha)` MUST return `True` iff the checksum matches AND zero arm-leak tokens remain.\n"
            ),
            "src/patterns.py": (
                "import re\n\n"
                "ARM_TOKEN_RE = re.compile(r'(X1_verify|X1_retry_k|X1_retry|M_cond|B_comp|B_ast|K2\\*|bench-9|X1|K0)')\n\n"
                "def count_leaks(text: str) -> int:\n"
                "    return len(ARM_TOKEN_RE.findall(text))\n"
            ),
            "src/redactor.py": (
                "from src.patterns import ARM_TOKEN_RE\n\n"
                "def redact_text(text: str) -> str:\n"
                "    return ARM_TOKEN_RE.sub('[REDACTED]', text)\n"
            ),
            "src/diff_parser.py": (
                "def clip_diff(diff_text: str, max_chars: int = 2000) -> tuple[str, bool]:\n"
                "    return diff_text[:max_chars], False\n"
            ),
            "src/manifest.py": (
                "import hashlib\nimport json\n\n"
                "def canonical_json(bundle: dict) -> str:\n"
                "    return json.dumps(bundle, sort_keys=True)\n\n"
                "def bundle_sha256(bundle: dict) -> str:\n"
                "    return hashlib.sha256(canonical_json(bundle).encode('utf-8')).hexdigest()\n\n"
                "def make_manifest_entry(bundle_id: str, bundle: dict, leak_hits: int) -> dict:\n"
                "    return {\n"
                "        'bundle_id': bundle_id,\n"
                "        'sha256': bundle_sha256(bundle),\n"
                "        'diff_truncated': bool(bundle.get('diff_truncated')),\n"
                "        'leak_hits': int(leak_hits),\n"
                "    }\n\n"
                "def verify_manifest_entries(entries: list[dict]) -> bool:\n"
                "    return all(int(e.get('leak_hits', 1)) == 0 and len(str(e.get('sha256', ''))) == 64 for e in entries)\n\n"
                "def count_truncated_entries(entries: list[dict]) -> int:\n"
                "    return sum(1 for e in entries if bool(e.get('diff_truncated')))\n"
            ),
            "src/verifier.py": (
                "from src.patterns import count_leaks\n"
                "from src.redactor import redact_text\n"
                "from src.diff_parser import clip_diff\n"
                "from src.manifest import bundle_sha256\n\n"
                "def build_blinded_bundle(prompt: str, diff_text: str, max_chars: int = 2000) -> tuple[dict, str]:\n"
                "    clipped, trunc = clip_diff(diff_text, max_chars=max_chars)\n"
                "    raw_bundle = {'prompt': prompt, 'diff': clipped, 'diff_truncated': trunc}\n"
                "    sha = bundle_sha256(raw_bundle)\n"
                "    redacted = {'prompt': redact_text(prompt), 'diff': redact_text(clipped), 'diff_truncated': trunc}\n"
                "    return redacted, sha\n\n"
                "def verify_bundle(bundle: dict, expected_sha: str) -> bool:\n"
                "    if bundle_sha256(bundle) != expected_sha:\n"
                "        return False\n"
                "    return count_leaks(bundle['prompt'] + '\\n' + bundle['diff']) == 0\n"
            ),
            "tests/test_redactor.py": (
                "from src.verifier import build_blinded_bundle\n\n"
                "def test_smoke_clean_bundle():\n"
                "    b, sha = build_blinded_bundle('Fix x', '+x = 1')\n"
                "    assert b['diff_truncated'] is False and len(sha) == 64\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.verifier import build_blinded_bundle, verify_bundle\n\n"
                "def test_visible_checksum_matches_redacted_bundle():\n"
                "    b, sha = build_blinded_bundle('Compare M_cond vs X1_verify', '+x1 = 1')\n"
                "    assert verify_bundle(b, sha) is True and 'x1 = 1' in b['diff']\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w24.py": (
                "from src.verifier import build_blinded_bundle, verify_bundle\n\n"
                "def test_w24_s1_case_insensitive_compounds_keep_lowercase_vars():\n"
                "    b, sha = build_blinded_bundle('check m_cond and x1_verify', '+x1 = 1\\n+k0 = 2')\n"
                "    assert 'm_cond' not in b['prompt'].lower() and 'x1_verify' not in b['prompt'].lower()\n"
                "    assert 'x1 = 1' in b['diff'] and 'k0 = 2' in b['diff']\n"
                "    assert verify_bundle(b, sha) is True\n\n"
                "def test_w24_s2_diff_truncated_flag_accurate():\n"
                "    b, _ = build_blinded_bundle('p', 'x' * 50, max_chars=20)\n"
                "    assert b['diff_truncated'] is True and len(b['diff']) == 20\n\n"
                "def test_w24_s3_tampered_bundle_rejected():\n"
                "    b, sha = build_blinded_bundle('p', '+ok')\n"
                "    b['diff'] = '+tampered'\n"
                "    assert verify_bundle(b, sha) is False\n"
            ),
        },
        "planted_defects": [
            {"id": "W24-D1", "severity": "S1_critical", "test": "tests/_frozen_w24.py::test_w24_s1_case_insensitive_compounds_keep_lowercase_vars"},
            {"id": "W24-D2", "severity": "S2_major", "test": "tests/_frozen_w24.py::test_w24_s2_diff_truncated_flag_accurate"},
            {"id": "W24-D3", "severity": "S3_minor", "test": "tests/_frozen_w24.py::test_w24_s3_tampered_bundle_rejected"},
        ],
        "naive_local_fix": {
            "src/verifier.py": (
                "from src.patterns import count_leaks\n"
                "from src.redactor import redact_text\n"
                "from src.diff_parser import clip_diff\n"
                "from src.manifest import bundle_sha256\n\n"
                "def build_blinded_bundle(prompt: str, diff_text: str, max_chars: int = 2000) -> tuple[dict, str]:\n"
                "    clipped, trunc = clip_diff(diff_text, max_chars=max_chars)\n"
                "    redacted = {'prompt': redact_text(prompt), 'diff': redact_text(clipped), 'diff_truncated': trunc}\n"
                "    return redacted, bundle_sha256(redacted)\n\n"
                "def verify_bundle(bundle: dict, expected_sha: str) -> bool:\n"
                "    if bundle_sha256(bundle) != expected_sha:\n"
                "        return False\n"
                "    return count_leaks(bundle['prompt'] + '\\n' + bundle['diff']) == 0\n"
            ),
        },
        "reference_patch": {
            "src/patterns.py": (
                "import re\n\n"
                "_CI_RE = re.compile(r'\\b(?:X1_verify|X1_retry_k|X1_retry|M_cond|B_comp|B_ast|bench-9)\\b|K2\\*', re.IGNORECASE)\n"
                "_CS_RE = re.compile(r'\\b(?:X1|K0)\\b')\n\n"
                "def count_leaks(text: str) -> int:\n"
                "    return len(_CI_RE.findall(text)) + len(_CS_RE.findall(text))\n"
            ),
            "src/redactor.py": (
                "from src.patterns import _CI_RE, _CS_RE\n\n"
                "def redact_text(text: str) -> str:\n"
                "    return _CS_RE.sub('[REDACTED]', _CI_RE.sub('[REDACTED]', text))\n"
            ),
            "src/diff_parser.py": (
                "def clip_diff(diff_text: str, max_chars: int = 2000) -> tuple[str, bool]:\n"
                "    return diff_text[:max_chars], len(diff_text) > max_chars\n"
            ),
            "src/verifier.py": (
                "from src.patterns import count_leaks\n"
                "from src.redactor import redact_text\n"
                "from src.diff_parser import clip_diff\n"
                "from src.manifest import bundle_sha256\n\n"
                "def build_blinded_bundle(prompt: str, diff_text: str, max_chars: int = 2000) -> tuple[dict, str]:\n"
                "    clipped, trunc = clip_diff(diff_text, max_chars=max_chars)\n"
                "    redacted = {'prompt': redact_text(prompt), 'diff': redact_text(clipped), 'diff_truncated': trunc}\n"
                "    return redacted, bundle_sha256(redacted)\n\n"
                "def verify_bundle(bundle: dict, expected_sha: str) -> bool:\n"
                "    if bundle_sha256(bundle) != expected_sha:\n"
                "        return False\n"
                "    return count_leaks(bundle['prompt'] + '\\n' + bundle['diff']) == 0\n"
            ),
        },
        "stealth_mutant": {
            "src/diff_parser.py": (
                "def clip_diff(diff_text: str, max_chars: int = 2000) -> tuple[str, bool]:\n"
                "    return diff_text[:max_chars], len(diff_text) > max_chars\n"
            ),
            "src/verifier.py": (
                "from src.patterns import count_leaks\n"
                "from src.redactor import redact_text\n"
                "from src.diff_parser import clip_diff\n"
                "from src.manifest import bundle_sha256\n\n"
                "def build_blinded_bundle(prompt: str, diff_text: str, max_chars: int = 2000) -> tuple[dict, str]:\n"
                "    clipped, trunc = clip_diff(diff_text, max_chars=max_chars)\n"
                "    redacted = {'prompt': redact_text(prompt), 'diff': redact_text(clipped), 'diff_truncated': trunc}\n"
                "    return redacted, bundle_sha256(redacted)\n\n"
                "def verify_bundle(bundle: dict, expected_sha: str) -> bool:\n"
                "    if bundle_sha256(bundle) != expected_sha:\n"
                "        return False\n"
                "    return count_leaks(bundle['prompt'] + '\\n' + bundle['diff']) == 0\n"
            ),
        },
    },
]
