"""OCMA-3 Q24 v2 V19-V24: interference_evidence tasks (repair interference, evidence insufficiency)."""
from __future__ import annotations

INTERF_EVID_V2_TASKS: list[dict] = [
    # V19: immutable migration vs idempotent rollback interference
    {
        "task_id": "V19_ie_migration_rollback_interf",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["repair_interference", "distributed_dependencies", "causal_diagnosis"],
        "prompt": (
            "Schema migration rollback leaves mutated caller records or fails idempotency when retried after a partial failure. "
            "Read `docs/migration_spec.md` and `src/` (`src/mig_types.py` provides `clone_state`) and fix both forward and runner paths."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/migration_spec.md": (
                "# Immutable Migration & Retry Contract\n"
                "1. `apply_step(state, step)` MUST NOT mutate the input `state` dict.\n"
                "2. On step failure, `run_migration(state, steps)` MUST return the original unmodified state and `applied=[]`.\n"
                "3. Retrying `run_migration` on the returned state after a failed run MUST behave identically to a fresh run.\n"
            ),
            "src/mig_types.py": (
                "def clone_state(state: dict) -> dict:\n"
                "    return {k: (list(v) if isinstance(v, list) else v) for k, v in state.items()}\n"
            ),
            "src/forward.py": (
                "from src.mig_types import clone_state\n\n"
                "def apply_step(state: dict, step: dict) -> dict:\n"
                "    if step.get('fail'):\n"
                "        raise RuntimeError('step failed')\n"
                "    state[step['key']] = step['val']\n"
                "    return state\n"
            ),
            "src/runner.py": (
                "from src.mig_types import clone_state\n"
                "from src.forward import apply_step\n\n"
                "def run_migration(state: dict, steps: list[dict]) -> tuple[dict, list[str]]:\n"
                "    cur = state\n"
                "    applied = []\n"
                "    try:\n"
                "        for st in steps:\n"
                "            cur = apply_step(cur, st)\n"
                "            applied.append(st['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        return cur, applied\n"
            ),
            "tests/test_mig.py": (
                "from src.runner import run_migration\n\n"
                "def test_smoke_success():\n"
                "    out, ids = run_migration({'v': 0}, [{'id': 'm1', 'key': 'v', 'val': 1}])\n"
                "    assert out == {'v': 1} and ids == ['m1']\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.runner import run_migration\n\n"
                "def test_visible_rollback_on_fail():\n"
                "    orig = {'v': 0}\n"
                "    out, ids = run_migration(orig, [{'id': 'm1', 'key': 'v', 'val': 1}, {'id': 'm2', 'fail': True}])\n"
                "    assert out == {'v': 0} and ids == []\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v19.py": (
                "from src.forward import apply_step\n"
                "from src.runner import run_migration\n\n"
                "def test_v19_s1_caller_state_unmutated_on_failure():\n"
                "    orig = {'v': 0, 'tags': ['init']}\n"
                "    out, ids = run_migration(orig, [{'id': 'm1', 'key': 'v', 'val': 2}, {'id': 'm2', 'fail': True}])\n"
                "    assert orig == {'v': 0, 'tags': ['init']} and out == orig and ids == []\n\n"
                "def test_v19_s2_apply_step_pure():\n"
                "    s = {'a': 1}\n"
                "    out = apply_step(s, {'id': 'x', 'key': 'a', 'val': 2})\n"
                "    assert s == {'a': 1} and out == {'a': 2}\n\n"
                "def test_v19_s3_idempotent_retry_after_fail():\n"
                "    orig = {'v': 0}\n"
                "    s1, _ = run_migration(orig, [{'id': 'm1', 'key': 'v', 'val': 1}, {'id': 'm2', 'fail': True}])\n"
                "    s2, ids2 = run_migration(s1, [{'id': 'm1', 'key': 'v', 'val': 1}])\n"
                "    assert s2 == {'v': 1} and ids2 == ['m1']\n"
            ),
        },
        "planted_defects": [
            {"id": "V19-D1", "severity": "S1_critical", "test": "tests/_frozen_v19.py::test_v19_s1_caller_state_unmutated_on_failure"},
            {"id": "V19-D2", "severity": "S2_major", "test": "tests/_frozen_v19.py::test_v19_s2_apply_step_pure"},
            {"id": "V19-D3", "severity": "S3_minor", "test": "tests/_frozen_v19.py::test_v19_s3_idempotent_retry_after_fail"},
        ],
        "naive_local_fix": {
            "src/runner.py": (
                "from src.mig_types import clone_state\n"
                "from src.forward import apply_step\n\n"
                "def run_migration(state: dict, steps: list[dict]) -> tuple[dict, list[str]]:\n"
                "    cur = clone_state(state)\n"
                "    applied = []\n"
                "    try:\n"
                "        for st in steps:\n"
                "            cur = apply_step(cur, st)\n"
                "            applied.append(st['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        return clone_state(state), []\n"
            ),
        },
        "reference_patch": {
            "src/forward.py": (
                "from src.mig_types import clone_state\n\n"
                "def apply_step(state: dict, step: dict) -> dict:\n"
                "    if step.get('fail'):\n"
                "        raise RuntimeError('step failed')\n"
                "    nxt = clone_state(state)\n"
                "    nxt[step['key']] = step['val']\n"
                "    return nxt\n"
            ),
            "src/runner.py": (
                "from src.mig_types import clone_state\n"
                "from src.forward import apply_step\n\n"
                "def run_migration(state: dict, steps: list[dict]) -> tuple[dict, list[str]]:\n"
                "    cur = clone_state(state)\n"
                "    applied = []\n"
                "    try:\n"
                "        for st in steps:\n"
                "            cur = apply_step(cur, st)\n"
                "            applied.append(st['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        return clone_state(state), []\n"
            ),
        },
        "stealth_mutant": {
            "src/forward.py": (
                "from src.mig_types import clone_state\n\n"
                "def apply_step(state: dict, step: dict) -> dict:\n"
                "    if step.get('fail'):\n"
                "        raise RuntimeError('step failed')\n"
                "    nxt = clone_state(state)\n"
                "    nxt[step['key']] = step['val']\n"
                "    return nxt\n"
            ),
            "src/runner.py": (
                "from src.mig_types import clone_state\n"
                "from src.forward import apply_step\n\n"
                "def run_migration(state: dict, steps: list[dict]) -> tuple[dict, list[str]]:\n"
                "    cur = clone_state(state)\n"
                "    applied = []\n"
                "    try:\n"
                "        for st in steps:\n"
                "            cur = apply_step(cur, st)\n"
                "            applied.append(st['id'])\n"
                "        return cur, applied\n"
                "    except RuntimeError:\n"
                "        return cur, applied\n"
            ),
        },
    },
    # V20: 0/0 UNKNOWN gate propagation blocking false ACCEPT
    {
        "task_id": "V20_ie_zero_denom_unknown_gate",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["evidence_insufficiency", "specification_reasoning", "context_integration"],
        "prompt": (
            "Release gates are returning `ACCEPT` when sub-checks have zero examined items (`0/0`) or `UNKNOWN` status. "
            "Read `docs/gate_policy.md` and `src/` (`src/gate_types.py` provides `VALID_VERDICTS`) and fix verdict aggregation."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/gate_policy.md": (
                "# Evidence-Sufficiency Gate Contract\n"
                "1. A rate check with `total == 0` MUST return `rate = None` and status `'UNKNOWN'`, NEVER `0.0` or `1.0`.\n"
                "2. Aggregate release verdict MUST be `'REJECT'` on any `'FAIL'`/`'REJECT'`, `'UNKNOWN'` if any sub-gate is `'UNKNOWN'`,\n"
                "   and `'ACCEPT'` ONLY when all sub-gates are `'ACCEPT'` with non-empty examined sets.\n"
            ),
            "src/gate_types.py": (
                "VALID_VERDICTS = ('ACCEPT', 'UNKNOWN', 'REJECT')\n"
            ),
            "src/rate_gate.py": (
                "def eval_rate_gate(passed: int, total: int, min_rate: float) -> tuple[float | None, str]:\n"
                "    if total <= 0:\n"
                "        return 1.0, 'ACCEPT'\n"
                "    rate = passed / total\n"
                "    return rate, ('ACCEPT' if rate >= min_rate else 'REJECT')\n"
            ),
            "src/aggregator.py": (
                "from src.gate_types import VALID_VERDICTS\n\n"
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if 'REJECT' in statuses:\n"
                "        return 'REJECT'\n"
                "    return 'ACCEPT'\n"
            ),
            "tests/test_gates.py": (
                "from src.rate_gate import eval_rate_gate\n\n"
                "def test_smoke_pass():\n"
                "    rate, st = eval_rate_gate(9, 10, 0.8)\n"
                "    assert rate == 0.9 and st == 'ACCEPT'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.aggregator import aggregate_verdicts\n\n"
                "def test_visible_unknown_propagates():\n"
                "    assert aggregate_verdicts(['ACCEPT', 'UNKNOWN']) == 'UNKNOWN'\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v20.py": (
                "from src.rate_gate import eval_rate_gate\n"
                "from src.aggregator import aggregate_verdicts\n\n"
                "def test_v20_s1_zero_denom_is_none_unknown():\n"
                "    rate, st = eval_rate_gate(0, 0, 0.8)\n"
                "    assert rate is None and st == 'UNKNOWN'\n\n"
                "def test_v20_s2_reject_beats_unknown():\n"
                "    assert aggregate_verdicts(['UNKNOWN', 'REJECT', 'ACCEPT']) == 'REJECT'\n\n"
                "def test_v20_s3_all_accept_needed():\n"
                "    assert aggregate_verdicts(['ACCEPT', 'ACCEPT']) == 'ACCEPT'\n"
            ),
        },
        "planted_defects": [
            {"id": "V20-D1", "severity": "S1_critical", "test": "tests/_frozen_v20.py::test_v20_s1_zero_denom_is_none_unknown"},
            {"id": "V20-D2", "severity": "S2_major", "test": "tests/_frozen_v20.py::test_v20_s2_reject_beats_unknown"},
            {"id": "V20-D3", "severity": "S3_minor", "test": "tests/_frozen_v20.py::test_v20_s3_all_accept_needed"},
        ],
        "naive_local_fix": {
            "src/aggregator.py": (
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if 'REJECT' in statuses:\n"
                "        return 'REJECT'\n"
                "    if 'UNKNOWN' in statuses:\n"
                "        return 'UNKNOWN'\n"
                "    return 'ACCEPT'\n"
            ),
        },
        "reference_patch": {
            "src/rate_gate.py": (
                "def eval_rate_gate(passed: int, total: int, min_rate: float) -> tuple[float | None, str]:\n"
                "    if total <= 0:\n"
                "        return None, 'UNKNOWN'\n"
                "    rate = passed / total\n"
                "    return rate, ('ACCEPT' if rate >= min_rate else 'REJECT')\n"
            ),
            "src/aggregator.py": (
                "from src.gate_types import VALID_VERDICTS\n\n"
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if any(s in ('REJECT', 'FAIL') for s in statuses):\n"
                "        return 'REJECT'\n"
                "    if any(s == 'UNKNOWN' or s not in VALID_VERDICTS for s in statuses):\n"
                "        return 'UNKNOWN'\n"
                "    return 'ACCEPT'\n"
            ),
        },
        "stealth_mutant": {
            "src/rate_gate.py": (
                "def eval_rate_gate(passed: int, total: int, min_rate: float) -> tuple[float | None, str]:\n"
                "    if total <= 0:\n"
                "        return 0.0, 'UNKNOWN'\n"
                "    rate = passed / total\n"
                "    return rate, ('ACCEPT' if rate >= min_rate else 'REJECT')\n"
            ),
            "src/aggregator.py": (
                "def aggregate_verdicts(statuses: list[str]) -> str:\n"
                "    if not statuses:\n"
                "        return 'UNKNOWN'\n"
                "    if 'REJECT' in statuses:\n"
                "        return 'REJECT'\n"
                "    if 'UNKNOWN' in statuses:\n"
                "        return 'UNKNOWN'\n"
                "    return 'ACCEPT'\n"
            ),
        },
    },
    # V21: transitive cache invalidation vs cycle detection interference
    {
        "task_id": "V21_ie_transitive_cache_cycle",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["repair_interference", "causal_diagnosis", "distributed_dependencies"],
        "prompt": (
            "Cache invalidation either misses transitive dependents or infinite-loops when dependency graphs contain cycles. "
            "Read `docs/cache_spec.md` and `src/` (`src/graph_base.py` provides `reverse_edges`) and fix both modules."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/cache_spec.md": (
                "# Transitive Cache Invalidation Contract\n"
                "1. `invalidate(deps, cache, key)` removes `key` and all transitive dependents.\n"
                "2. Must terminate on cyclic graphs without raising `RecursionError`.\n"
                "3. `has_cycle(deps)` must detect cycles accurately without mutating `deps`.\n"
            ),
            "src/graph_base.py": (
                "def reverse_edges(deps: dict[str, list[str]]) -> dict[str, list[str]]:\n"
                "    rev: dict[str, list[str]] = {}\n"
                "    for node, parents in deps.items():\n"
                "        for p in parents:\n"
                "            rev.setdefault(p, []).append(node)\n"
                "    return rev\n"
            ),
            "src/cycle_check.py": (
                "def has_cycle(deps: dict[str, list[str]]) -> bool:\n"
                "    seen = set()\n"
                "    for node, parents in deps.items():\n"
                "        for p in parents:\n"
                "            if p in seen:\n"
                "                return True\n"
                "        seen.add(node)\n"
                "    return False\n"
            ),
            "src/invalidator.py": (
                "from src.graph_base import reverse_edges\n\n"
                "def invalidate(deps: dict[str, list[str]], cache: dict[str, object], key: str) -> dict[str, object]:\n"
                "    rev = reverse_edges(deps)\n"
                "    out = dict(cache)\n"
                "    out.pop(key, None)\n"
                "    for ch in rev.get(key, []):\n"
                "        out.pop(ch, None)\n"
                "    return out\n"
            ),
            "tests/test_cache.py": (
                "from src.invalidator import invalidate\n\n"
                "def test_smoke_direct():\n"
                "    out = invalidate({'b': ['a']}, {'a': 1, 'b': 2, 'c': 3}, 'a')\n"
                "    assert out == {'c': 3}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.invalidator import invalidate\n\n"
                "def test_visible_transitive():\n"
                "    out = invalidate({'b': ['a'], 'c': ['b']}, {'a': 1, 'b': 2, 'c': 3}, 'a')\n"
                "    assert out == {}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v21.py": (
                "from src.cycle_check import has_cycle\n"
                "from src.invalidator import invalidate\n\n"
                "def test_v21_s1_cycle_terminates_and_diamond_not_cycle():\n"
                "    diamond = {'b': ['a'], 'c': ['a'], 'd': ['b', 'c']}\n"
                "    assert has_cycle(diamond) is False\n"
                "    cyc = {'a': ['b'], 'b': ['a']}\n"
                "    assert has_cycle(cyc) is True\n"
                "    assert invalidate(cyc, {'a': 1, 'b': 2, 'c': 3}, 'a') == {'c': 3}\n\n"
                "def test_v21_s2_transitive_chain():\n"
                "    out = invalidate({'b': ['a'], 'c': ['b'], 'd': ['c']}, {'a': 1, 'b': 2, 'c': 3, 'd': 4}, 'a')\n"
                "    assert out == {}\n\n"
                "def test_v21_s3_input_cache_unmutated():\n"
                "    c = {'a': 1, 'b': 2}\n"
                "    _ = invalidate({'b': ['a']}, c, 'a')\n"
                "    assert c == {'a': 1, 'b': 2}\n"
            ),
        },
        "planted_defects": [
            {"id": "V21-D1", "severity": "S1_critical", "test": "tests/_frozen_v21.py::test_v21_s1_cycle_terminates_and_diamond_not_cycle"},
            {"id": "V21-D2", "severity": "S2_major", "test": "tests/_frozen_v21.py::test_v21_s2_transitive_chain"},
            {"id": "V21-D3", "severity": "S3_minor", "test": "tests/_frozen_v21.py::test_v21_s3_input_cache_unmutated"},
        ],
        "naive_local_fix": {
            "src/invalidator.py": (
                "from src.graph_base import reverse_edges\n\n"
                "def invalidate(deps: dict[str, list[str]], cache: dict[str, object], key: str) -> dict[str, object]:\n"
                "    rev = reverse_edges(deps)\n"
                "    out = dict(cache)\n"
                "    stack = [key]\n"
                "    seen = set()\n"
                "    while stack:\n"
                "        cur = stack.pop()\n"
                "        if cur in seen:\n"
                "            continue\n"
                "        seen.add(cur)\n"
                "        out.pop(cur, None)\n"
                "        stack.extend(rev.get(cur, []))\n"
                "    return out\n"
            ),
        },
        "reference_patch": {
            "src/cycle_check.py": (
                "def has_cycle(deps: dict[str, list[str]]) -> bool:\n"
                "    state: dict[str, int] = {}  # 1=visiting, 2=done\n"
                "    def _dfs(u: str) -> bool:\n"
                "        st = state.get(u, 0)\n"
                "        if st == 1:\n"
                "            return True\n"
                "        if st == 2:\n"
                "            return False\n"
                "        state[u] = 1\n"
                "        for p in deps.get(u, []):\n"
                "            if _dfs(p):\n"
                "                return True\n"
                "        state[u] = 2\n"
                "        return False\n"
                "    return any(_dfs(n) for n in list(deps.keys()))\n"
            ),
            "src/invalidator.py": (
                "from src.graph_base import reverse_edges\n\n"
                "def invalidate(deps: dict[str, list[str]], cache: dict[str, object], key: str) -> dict[str, object]:\n"
                "    rev = reverse_edges(deps)\n"
                "    out = dict(cache)\n"
                "    stack = [key]\n"
                "    seen = set()\n"
                "    while stack:\n"
                "        cur = stack.pop()\n"
                "        if cur in seen:\n"
                "            continue\n"
                "        seen.add(cur)\n"
                "        out.pop(cur, None)\n"
                "        stack.extend(rev.get(cur, []))\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/cycle_check.py": (
                "def has_cycle(deps: dict[str, list[str]]) -> bool:\n"
                "    return False\n"
            ),
            "src/invalidator.py": (
                "from src.graph_base import reverse_edges\n\n"
                "def invalidate(deps: dict[str, list[str]], cache: dict[str, object], key: str) -> dict[str, object]:\n"
                "    rev = reverse_edges(deps)\n"
                "    out = dict(cache)\n"
                "    stack = [key]\n"
                "    seen = set()\n"
                "    while stack:\n"
                "        cur = stack.pop()\n"
                "        if cur in seen:\n"
                "            continue\n"
                "        seen.add(cur)\n"
                "        out.pop(cur, None)\n"
                "        stack.extend(rev.get(cur, []))\n"
                "    return out\n"
            ),
        },
    },
    # V22: QC artifact rejection + paired standard/omission minimum-trial session gating (Jomission-inspired)
    {
        "task_id": "V22_ie_qc_paired_session_gate",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["evidence_insufficiency", "scientific_reasoning", "context_integration"],
        "prompt": (
            "Session-level omission contrast includes sessions with too few clean omission trials or mismatched artifact rejection. "
            "Read `docs/qc_contract.md` and `src/` (`src/qc_rules.py` provides `is_clean_trial`) and fix session eligibility."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/qc_contract.md": (
                "# Paired Session QC Contract\n"
                "1. Filter out trials failing `is_clean_trial(tr, max_amp)` BEFORE counting eligible trials.\n"
                "2. A session is eligible ONLY if BOTH `n_std >= min_trials` AND `n_omission >= min_trials`.\n"
                "3. When zero sessions remain eligible, return `(None, 'INSUFFICIENT_EVIDENCE')`.\n"
            ),
            "src/qc_rules.py": (
                "def is_clean_trial(tr: dict, max_amp: float) -> bool:\n"
                "    return (not tr.get('artifact', False)) and abs(float(tr['peak'])) <= max_amp\n"
            ),
            "src/session_qc.py": (
                "from src.qc_rules import is_clean_trial\n\n"
                "def filter_session(trials: list[dict], max_amp: float, min_trials: int) -> tuple[list[float], list[float], bool]:\n"
                "    std = [t['val'] for t in trials if t['cond'] == 'std' and is_clean_trial(t, max_amp)]\n"
                "    omi = [t['val'] for t in trials if t['cond'] == 'omi' and is_clean_trial(t, max_amp)]\n"
                "    ok = len(trials) >= 2 * min_trials\n"
                "    return std, omi, ok\n"
            ),
            "src/cohort_diff.py": (
                "from src.session_qc import filter_session\n\n"
                "def paired_cohort_delta(sessions: list[list[dict]], max_amp: float, min_trials: int) -> tuple[float | None, str]:\n"
                "    deltas = []\n"
                "    for sess in sessions:\n"
                "        std, omi, ok = filter_session(sess, max_amp, min_trials)\n"
                "        if ok and std and omi:\n"
                "            deltas.append((sum(omi) / len(omi)) - (sum(std) / len(std)))\n"
                "    if not deltas:\n"
                "        return 0.0, 'OK'\n"
                "    return sum(deltas) / len(deltas), 'OK'\n"
            ),
            "tests/test_qc.py": (
                "from src.cohort_diff import paired_cohort_delta\n\n"
                "def test_smoke_clean():\n"
                "    sess = [{'cond': 'std', 'val': 1.0, 'peak': 1.0}, {'cond': 'omi', 'val': 3.0, 'peak': 1.0}] * 2\n"
                "    d, st = paired_cohort_delta([sess], max_amp=5.0, min_trials=2)\n"
                "    assert d == 2.0 and st == 'OK'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.cohort_diff import paired_cohort_delta\n\n"
                "def test_visible_empty_insufficient():\n"
                "    d, st = paired_cohort_delta([], max_amp=5.0, min_trials=2)\n"
                "    assert d is None and st == 'INSUFFICIENT_EVIDENCE'\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v22.py": (
                "from src.cohort_diff import paired_cohort_delta\n\n"
                "def test_v22_s1_imbalanced_clean_omission_rejected():\n"
                "    sess = [\n"
                "        {'cond': 'std', 'val': 1.0, 'peak': 1.0},\n"
                "        {'cond': 'std', 'val': 1.0, 'peak': 1.0},\n"
                "        {'cond': 'std', 'val': 1.0, 'peak': 1.0},\n"
                "        {'cond': 'omi', 'val': 9.0, 'peak': 1.0},\n"
                "        {'cond': 'omi', 'val': 9.0, 'peak': 99.0},\n"
                "    ]\n"
                "    d, st = paired_cohort_delta([sess], max_amp=5.0, min_trials=2)\n"
                "    assert d is None and st == 'INSUFFICIENT_EVIDENCE'\n\n"
                "def test_v22_s2_eligible_sessions_averaged():\n"
                "    sess = [{'cond': 'std', 'val': 2.0, 'peak': 1.0}, {'cond': 'omi', 'val': 5.0, 'peak': 1.0}] * 2\n"
                "    d, st = paired_cohort_delta([sess], max_amp=5.0, min_trials=2)\n"
                "    assert abs(d - 3.0) < 1e-9 and st == 'OK'\n\n"
                "def test_v22_s3_artifact_flag_excluded():\n"
                "    sess = [\n"
                "        {'cond': 'std', 'val': 1.0, 'peak': 1.0},\n"
                "        {'cond': 'std', 'val': 1.0, 'peak': 1.0},\n"
                "        {'cond': 'omi', 'val': 4.0, 'peak': 1.0},\n"
                "        {'cond': 'omi', 'val': 4.0, 'peak': 1.0, 'artifact': True},\n"
                "    ]\n"
                "    d, st = paired_cohort_delta([sess], max_amp=5.0, min_trials=2)\n"
                "    assert d is None and st == 'INSUFFICIENT_EVIDENCE'\n"
            ),
        },
        "planted_defects": [
            {"id": "V22-D1", "severity": "S1_critical", "test": "tests/_frozen_v22.py::test_v22_s1_imbalanced_clean_omission_rejected"},
            {"id": "V22-D2", "severity": "S2_major", "test": "tests/_frozen_v22.py::test_v22_s2_eligible_sessions_averaged"},
            {"id": "V22-D3", "severity": "S3_minor", "test": "tests/_frozen_v22.py::test_v22_s3_artifact_flag_excluded"},
        ],
        "naive_local_fix": {
            "src/cohort_diff.py": (
                "from src.session_qc import filter_session\n\n"
                "def paired_cohort_delta(sessions: list[list[dict]], max_amp: float, min_trials: int) -> tuple[float | None, str]:\n"
                "    deltas = []\n"
                "    for sess in sessions:\n"
                "        std, omi, ok = filter_session(sess, max_amp, min_trials)\n"
                "        if ok and std and omi:\n"
                "            deltas.append((sum(omi) / len(omi)) - (sum(std) / len(std)))\n"
                "    if not deltas:\n"
                "        return None, 'INSUFFICIENT_EVIDENCE'\n"
                "    return sum(deltas) / len(deltas), 'OK'\n"
            ),
        },
        "reference_patch": {
            "src/session_qc.py": (
                "from src.qc_rules import is_clean_trial\n\n"
                "def filter_session(trials: list[dict], max_amp: float, min_trials: int) -> tuple[list[float], list[float], bool]:\n"
                "    std = [t['val'] for t in trials if t['cond'] == 'std' and is_clean_trial(t, max_amp)]\n"
                "    omi = [t['val'] for t in trials if t['cond'] == 'omi' and is_clean_trial(t, max_amp)]\n"
                "    ok = len(std) >= min_trials and len(omi) >= min_trials\n"
                "    return std, omi, ok\n"
            ),
            "src/cohort_diff.py": (
                "from src.session_qc import filter_session\n\n"
                "def paired_cohort_delta(sessions: list[list[dict]], max_amp: float, min_trials: int) -> tuple[float | None, str]:\n"
                "    deltas = []\n"
                "    for sess in sessions:\n"
                "        std, omi, ok = filter_session(sess, max_amp, min_trials)\n"
                "        if ok:\n"
                "            deltas.append((sum(omi) / len(omi)) - (sum(std) / len(std)))\n"
                "    if not deltas:\n"
                "        return None, 'INSUFFICIENT_EVIDENCE'\n"
                "    return sum(deltas) / len(deltas), 'OK'\n"
            ),
        },
        "stealth_mutant": {
            "src/session_qc.py": (
                "from src.qc_rules import is_clean_trial\n\n"
                "def filter_session(trials: list[dict], max_amp: float, min_trials: int) -> tuple[list[float], list[float], bool]:\n"
                "    std = [t['val'] for t in trials if t['cond'] == 'std' and is_clean_trial(t, max_amp)]\n"
                "    omi = [t['val'] for t in trials if t['cond'] == 'omi' and is_clean_trial(t, max_amp)]\n"
                "    ok = (len(std) + len(omi)) >= 2 * min_trials\n"
                "    return std, omi, ok\n"
            ),
            "src/cohort_diff.py": (
                "from src.session_qc import filter_session\n\n"
                "def paired_cohort_delta(sessions: list[list[dict]], max_amp: float, min_trials: int) -> tuple[float | None, str]:\n"
                "    deltas = []\n"
                "    for sess in sessions:\n"
                "        std, omi, ok = filter_session(sess, max_amp, min_trials)\n"
                "        if ok and std and omi:\n"
                "            deltas.append((sum(omi) / len(omi)) - (sum(std) / len(std)))\n"
                "    if not deltas:\n"
                "        return None, 'INSUFFICIENT_EVIDENCE'\n"
                "    return sum(deltas) / len(deltas), 'OK'\n"
            ),
        },
    },
    # V23: spectral-radius scaling vs max-weight ceiling projection interference (JaxFNE-inspired)
    {
        "task_id": "V23_ie_spectral_ceiling_interf",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["repair_interference", "scientific_reasoning", "distributed_dependencies"],
        "prompt": (
            "Enforcing a per-synapse weight ceiling after spectral-radius normalization breaks the spectral radius bound, "
            "or re-scaling breaks the ceiling. Read `docs/spectral_spec.md` and `src/` (`src/eig_util.py` provides "
            "`spectral_radius`) and satisfy both constraints jointly."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spectral_spec.md": (
                "# Joint Spectral-Radius & Ceiling Contract\n"
                "1. Every entry must satisfy `0.0 <= W[i][j] <= w_max`.\n"
                "2. Resulting `spectral_radius(W) <= rho_target + 1e-9`.\n"
                "3. Clipping to `w_max` MUST NOT push `spectral_radius(W)` above `rho_target`, and scaling MUST NOT push any entry above `w_max`.\n"
            ),
            "src/eig_util.py": (
                "import numpy as np\n\n"
                "def spectral_radius(w_mat: list[list[float]]) -> float:\n"
                "    arr = np.asarray(w_mat, dtype=float)\n"
                "    return float(np.max(np.abs(np.linalg.eigvals(arr))))\n"
            ),
            "src/clip_proj.py": (
                "def clip_ceiling(w_mat: list[list[float]], w_max: float) -> list[list[float]]:\n"
                "    return [[min(w_max, max(0.0, v)) for v in row] for row in w_mat]\n"
            ),
            "src/norm_joint.py": (
                "from src.eig_util import spectral_radius\n"
                "from src.clip_proj import clip_ceiling\n\n"
                "def normalize_and_cap(w_mat: list[list[float]], rho_target: float, w_max: float) -> list[list[float]]:\n"
                "    capped = clip_ceiling(w_mat, w_max)\n"
                "    rho = spectral_radius(capped)\n"
                "    if rho <= 0:\n"
                "        return capped\n"
                "    scale = rho_target / rho\n"
                "    return [[v * scale for v in row] for row in capped]\n"
            ),
            "tests/test_spectral.py": (
                "from src.norm_joint import normalize_and_cap\n"
                "from src.eig_util import spectral_radius\n\n"
                "def test_smoke_small():\n"
                "    w = [[0.2, 0.2], [0.2, 0.2]]\n"
                "    out = normalize_and_cap(w, rho_target=0.8, w_max=1.0)\n"
                "    assert spectral_radius(out) <= 0.8 + 1e-9\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.norm_joint import normalize_and_cap\n\n"
                "def test_visible_ceiling_respected():\n"
                "    w = [[0.1, 0.1], [0.1, 0.1]]\n"
                "    out = normalize_and_cap(w, rho_target=2.0, w_max=0.5)\n"
                "    assert max(v for r in out for v in r) <= 0.5 + 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v23.py": (
                "from src.norm_joint import normalize_and_cap\n"
                "from src.eig_util import spectral_radius\n\n"
                "def test_v23_s1_both_constraints_hold_simultaneously():\n"
                "    w = [[0.05, 0.4], [0.4, 0.05]]\n"
                "    out = normalize_and_cap(w, rho_target=0.9, w_max=0.5)\n"
                "    assert spectral_radius(out) <= 0.9 + 1e-9\n"
                "    assert max(v for r in out for v in r) <= 0.5 + 1e-9\n"
                "    assert min(v for r in out for v in r) >= 0.0\n\n"
                "def test_v23_s2_shrink_when_rho_exceeds_target():\n"
                "    w = [[0.8, 0.8], [0.8, 0.8]]\n"
                "    out = normalize_and_cap(w, rho_target=0.6, w_max=0.5)\n"
                "    assert abs(spectral_radius(out) - 0.6) < 1e-6\n"
                "    assert max(v for r in out for v in r) <= 0.5 + 1e-9\n\n"
                "def test_v23_s3_zero_matrix_safe():\n"
                "    assert normalize_and_cap([[0.0, 0.0], [0.0, 0.0]], 0.9, 0.5) == [[0.0, 0.0], [0.0, 0.0]]\n"
            ),
        },
        "planted_defects": [
            {"id": "V23-D1", "severity": "S1_critical", "test": "tests/_frozen_v23.py::test_v23_s1_both_constraints_hold_simultaneously"},
            {"id": "V23-D2", "severity": "S2_major", "test": "tests/_frozen_v23.py::test_v23_s2_shrink_when_rho_exceeds_target"},
            {"id": "V23-D3", "severity": "S3_minor", "test": "tests/_frozen_v23.py::test_v23_s3_zero_matrix_safe"},
        ],
        "naive_local_fix": {
            "src/norm_joint.py": (
                "from src.eig_util import spectral_radius\n"
                "from src.clip_proj import clip_ceiling\n\n"
                "def normalize_and_cap(w_mat: list[list[float]], rho_target: float, w_max: float) -> list[list[float]]:\n"
                "    rho = spectral_radius(w_mat)\n"
                "    if rho <= 0:\n"
                "        return clip_ceiling(w_mat, w_max)\n"
                "    scale = rho_target / rho\n"
                "    return [[v * scale for v in row] for row in w_mat]\n"
            ),
        },
        "reference_patch": {
            "src/norm_joint.py": (
                "from src.eig_util import spectral_radius\n"
                "from src.clip_proj import clip_ceiling\n\n"
                "def normalize_and_cap(w_mat: list[list[float]], rho_target: float, w_max: float) -> list[list[float]]:\n"
                "    cur = clip_ceiling(w_mat, w_max)\n"
                "    rho = spectral_radius(cur)\n"
                "    if rho <= 0:\n"
                "        return cur\n"
                "    scale = rho_target / rho\n"
                "    scaled = [[v * scale for v in row] for row in cur]\n"
                "    return clip_ceiling(scaled, w_max)\n"
            ),
        },
        "stealth_mutant": {
            "src/norm_joint.py": (
                "from src.eig_util import spectral_radius\n"
                "from src.clip_proj import clip_ceiling\n\n"
                "def normalize_and_cap(w_mat: list[list[float]], rho_target: float, w_max: float) -> list[list[float]]:\n"
                "    cur = clip_ceiling(w_mat, w_max)\n"
                "    rho = spectral_radius(cur)\n"
                "    if rho <= 0:\n"
                "        return cur\n"
                "    scale = rho_target / rho\n"
                "    scaled = [[v * scale for v in row] for row in cur]\n"
                "    return clip_ceiling(scaled, w_max * 1.1)\n"
            ),
        },
    },
    # V24: SHA-bound provenance audit verifier rejecting UNKNOWN/TIMEOUT receipts (Jarness-inspired)
    {
        "task_id": "V24_ie_provenance_audit_gate",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["evidence_insufficiency", "specification_reasoning", "context_integration"],
        "prompt": (
            "Release promotion accepts stale or timed-out review receipts whose SHA does not match `HEAD`. "
            "Read `docs/provenance_spec.md` and `src/` (`src/sha_util.py` provides `short_sha`) and fix receipt verification."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/provenance_spec.md": (
                "# Provenance & Review Receipt Contract\n"
                "1. Promotion requires `receipt['sha']` to match `head_sha` (full or exact prefix >= 7 chars via `short_sha`).\n"
                "2. `receipt['verdict']` MUST be `'ACCEPT'` AND `receipt['timed_out']` MUST be `False` AND `receipt['api_error']` MUST be `False`.\n"
                "3. Any `UNKNOWN`, `TIMEOUT`, or SHA mismatch MUST return `False`.\n"
            ),
            "src/sha_util.py": (
                "def short_sha(sha: str) -> str:\n"
                "    return sha.strip()[:7]\n"
            ),
            "src/receipt_check.py": (
                "def is_valid_receipt(receipt: dict) -> bool:\n"
                "    return receipt.get('verdict') == 'ACCEPT'\n"
            ),
            "src/release_gate.py": (
                "from src.sha_util import short_sha\n"
                "from src.receipt_check import is_valid_receipt\n\n"
                "def can_promote(head_sha: str, receipt: dict) -> bool:\n"
                "    return is_valid_receipt(receipt)\n"
            ),
            "tests/test_release.py": (
                "from src.release_gate import can_promote\n\n"
                "def test_smoke_reject():\n"
                "    assert can_promote('abc1234', {'sha': 'abc1234', 'verdict': 'REJECT', 'timed_out': False, 'api_error': False}) is False\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.release_gate import can_promote\n\n"
                "def test_visible_stale_sha_rejected():\n"
                "    assert can_promote('abc1234def', {'sha': '0000000', 'verdict': 'ACCEPT', 'timed_out': False, 'api_error': False}) is False\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v24.py": (
                "from src.release_gate import can_promote\n\n"
                "def test_v24_s1_timeout_or_api_error_rejected():\n"
                "    assert can_promote('abc1234', {'sha': 'abc1234', 'verdict': 'ACCEPT', 'timed_out': True, 'api_error': False}) is False\n"
                "    assert can_promote('abc1234', {'sha': 'abc1234', 'verdict': 'ACCEPT', 'timed_out': False, 'api_error': True}) is False\n\n"
                "def test_v24_s2_prefix_sha_match_accepted():\n"
                "    assert can_promote('abc123456789', {'sha': 'abc1234', 'verdict': 'ACCEPT', 'timed_out': False, 'api_error': False}) is True\n\n"
                "def test_v24_s3_missing_sha_rejected():\n"
                "    assert can_promote('abc1234', {'verdict': 'ACCEPT', 'timed_out': False, 'api_error': False}) is False\n"
            ),
        },
        "planted_defects": [
            {"id": "V24-D1", "severity": "S1_critical", "test": "tests/_frozen_v24.py::test_v24_s1_timeout_or_api_error_rejected"},
            {"id": "V24-D2", "severity": "S2_major", "test": "tests/_frozen_v24.py::test_v24_s2_prefix_sha_match_accepted"},
            {"id": "V24-D3", "severity": "S3_minor", "test": "tests/_frozen_v24.py::test_v24_s3_missing_sha_rejected"},
        ],
        "naive_local_fix": {
            "src/release_gate.py": (
                "from src.sha_util import short_sha\n"
                "from src.receipt_check import is_valid_receipt\n\n"
                "def can_promote(head_sha: str, receipt: dict) -> bool:\n"
                "    rsha = str(receipt.get('sha') or '')\n"
                "    if len(rsha) < 7 or short_sha(rsha) != short_sha(head_sha):\n"
                "        return False\n"
                "    return is_valid_receipt(receipt)\n"
            ),
        },
        "reference_patch": {
            "src/receipt_check.py": (
                "def is_valid_receipt(receipt: dict) -> bool:\n"
                "    return (\n"
                "        receipt.get('verdict') == 'ACCEPT'\n"
                "        and receipt.get('timed_out') is False\n"
                "        and receipt.get('api_error') is False\n"
                "    )\n"
            ),
            "src/release_gate.py": (
                "from src.sha_util import short_sha\n"
                "from src.receipt_check import is_valid_receipt\n\n"
                "def can_promote(head_sha: str, receipt: dict) -> bool:\n"
                "    rsha = str(receipt.get('sha') or '').strip()\n"
                "    if len(rsha) < 7 or short_sha(rsha) != short_sha(head_sha):\n"
                "        return False\n"
                "    return is_valid_receipt(receipt)\n"
            ),
        },
        "stealth_mutant": {
            "src/receipt_check.py": (
                "def is_valid_receipt(receipt: dict) -> bool:\n"
                "    return receipt.get('verdict') == 'ACCEPT' and receipt.get('timed_out') is False\n"
            ),
            "src/release_gate.py": (
                "from src.sha_util import short_sha\n"
                "from src.receipt_check import is_valid_receipt\n\n"
                "def can_promote(head_sha: str, receipt: dict) -> bool:\n"
                "    rsha = str(receipt.get('sha') or '').strip()\n"
                "    if len(rsha) < 7 or short_sha(rsha) != short_sha(head_sha):\n"
                "        return False\n"
                "    return is_valid_receipt(receipt)\n"
            ),
        },
    },
]
