"""36 invariant_check confirmatory tasks (T073-T108: 12 simple, 12 coupled, 12 deep)."""
from __future__ import annotations


def _task(
    tid: str,
    regime: str,
    title: str,
    prompt: str,
    files: dict[str, str],
    d1_code: str,
    d2_code: str,
    d3_code: str,
    ref_patch: dict[str, str],
    stealth: dict[str, str],
    imports: str = "",
) -> dict:
    slug = tid.lower()
    frozen_body = (
        f"{imports}\n"
        f"def test_{slug}_d1():\n{d1_code}\n\n"
        f"def test_{slug}_d2():\n{d2_code}\n\n"
        f"def test_{slug}_d3():\n{d3_code}\n"
    )
    return {
        "task_id": tid,
        "stratum": "invariant_check",
        "regime": regime,
        "title": title,
        "prompt": prompt,
        "files": {"src/__init__.py": "", **files},
        "frozen_tests": {f"tests/_frozen_{slug}.py": frozen_body},
        "planted_defects": [
            {"id": f"{tid}-D1", "severity": "S1_critical", "test": f"tests/_frozen_{slug}.py::test_{slug}_d1"},
            {"id": f"{tid}-D2", "severity": "S2_major", "test": f"tests/_frozen_{slug}.py::test_{slug}_d2"},
            {"id": f"{tid}-D3", "severity": "S3_minor", "test": f"tests/_frozen_{slug}.py::test_{slug}_d3"},
        ],
        "reference_patch": ref_patch,
        "stealth_mutant": stealth,
    }


INVARIANT_36_TASKS: list[dict] = [
    # --- 12 SIMPLE (T073-T084) ---
    _task(
        "T073_ic_s_prob_simplex",
        "simple",
        "Enforce probability simplex invariant in normalize_probs",
        "Fix `src/simplex.py`: `normalize_probs(weights)` must reject empty, `bool`, `NaN`/`Inf`, or negative weights with `ValueError`, reject zero-sum with `ValueError`, and return floats summing to `1.0`.",
        {
            "src/simplex.py": "def normalize_probs(weights: list[float]) -> list[float]:\n    total = sum(weights)\n    return [w / total for w in weights]\n",
            "tests/test_simplex.py": "from src.simplex import normalize_probs\ndef test_basic():\n    assert abs(sum(normalize_probs([1, 3])) - 1.0) < 1e-9\n",
        },
        "    import pytest\n    for bad in ([], [True, 1.0], [float('nan'), 1.0], [-0.1, 1.0], [0.0, 0.0]):\n        with pytest.raises(ValueError):\n            normalize_probs(bad)",
        "    out = normalize_probs([2, 6])\n    assert abs(out[0] - 0.25) < 1e-9 and abs(out[1] - 0.75) < 1e-9",
        "    assert all(isinstance(x, float) for x in normalize_probs([1, 1]))",
        {
            "src/simplex.py": (
                "import math\n"
                "def normalize_probs(weights: list[float]) -> list[float]:\n"
                "    if not weights:\n"
                "        raise ValueError('empty weights')\n"
                "    vals: list[float] = []\n"
                "    for w in weights:\n"
                "        if isinstance(w, bool) or not isinstance(w, (int, float)):\n"
                "            raise ValueError('invalid weight type')\n"
                "        fw = float(w)\n"
                "        if not math.isfinite(fw) or fw < 0.0:\n"
                "            raise ValueError('non-finite or negative weight')\n"
                "        vals.append(fw)\n"
                "    total = sum(vals)\n"
                "    if total <= 0.0:\n"
                "        raise ValueError('zero total weight')\n"
                "    return [v / total for v in vals]\n"
            )
        },
        {
            "src/simplex.py": (
                "def normalize_probs(weights: list[float]) -> list[float]:\n"
                "    total = sum(weights)\n"
                "    return [float(w) / total for w in weights]\n"
            )
        },
        "from src.simplex import normalize_probs",
    ),
    _task(
        "T074_ic_s_monotonic_ts",
        "simple",
        "Enforce strictly increasing timestamps in assert_monotonic_ts",
        "Fix `src/ts_guard.py`: `assert_monotonic_ts(ts)` must raise `ValueError` for `bool`, `NaN`/`Inf`, or any `ts[i] <= ts[i-1]`, and return `True` for empty or strictly increasing sequences.",
        {
            "src/ts_guard.py": "def assert_monotonic_ts(ts: list[float]) -> bool:\n    return all(ts[i] >= ts[i - 1] for i in range(1, len(ts)))\n",
            "tests/test_ts_guard.py": "from src.ts_guard import assert_monotonic_ts\ndef test_ok():\n    assert assert_monotonic_ts([1.0, 2.0, 3.0]) is True\n",
        },
        "    import pytest\n    for bad in ([1.0, 1.0], [2.0, 1.0], [True, 2.0], [1.0, float('nan')]):\n        with pytest.raises(ValueError):\n            assert_monotonic_ts(bad)",
        "    assert assert_monotonic_ts([]) is True\n    assert assert_monotonic_ts([5.0]) is True",
        "    assert assert_monotonic_ts([-2.0, -1.0, 0.5]) is True",
        {
            "src/ts_guard.py": (
                "import math\n"
                "def assert_monotonic_ts(ts: list[float]) -> bool:\n"
                "    prev = None\n"
                "    for x in ts:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)):\n"
                "            raise ValueError('invalid timestamp type')\n"
                "        fx = float(x)\n"
                "        if not math.isfinite(fx):\n"
                "            raise ValueError('non-finite timestamp')\n"
                "        if prev is not None and fx <= prev:\n"
                "            raise ValueError('timestamps must be strictly increasing')\n"
                "        prev = fx\n"
                "    return True\n"
            )
        },
        {
            "src/ts_guard.py": (
                "def assert_monotonic_ts(ts: list[float]) -> bool:\n"
                "    return all(ts[i] >= ts[i - 1] for i in range(1, len(ts)))\n"
            )
        },
        "from src.ts_guard import assert_monotonic_ts",
    ),
    _task(
        "T075_ic_s_idempotent_dedup",
        "simple",
        "Preserve order and idempotence in stable_unique",
        "Fix `src/dedup.py`: `stable_unique(items)` must preserve first-seen order without mutating `items`, allow `None`, and deduplicate equal hashable items while distinguishing `bool` from `int`/`float` (`True` vs `1`, `False` vs `0`), while still treating equal numeric non-booleans (e.g. `1` and `1.0`) as equal.",
        {
            "src/dedup.py": "def stable_unique(items: list) -> list:\n    return list(set(items))\n",
            "tests/test_dedup.py": "from src.dedup import stable_unique\ndef test_len():\n    assert len(stable_unique(['a', 'b', 'a'])) == 2\n",
        },
        "    assert stable_unique([1, True, 0, False, 1]) == [1, True, 0, False]\n    assert stable_unique(['b', 'a', 'b', 'c']) == ['b', 'a', 'c']",
        "    orig = [3, 1, 3]\n    res = stable_unique(orig)\n    assert orig == [3, 1, 3] and stable_unique(res) == res",
        "    assert stable_unique([None, 1, 1.0, None]) == [None, 1]",
        {
            "src/dedup.py": (
                "def stable_unique(items: list) -> list:\n"
                "    seen: set = set()\n"
                "    out: list = []\n"
                "    for item in items:\n"
                "        key = (bool, item) if isinstance(item, bool) else (object, item)\n"
                "        if key not in seen:\n"
                "            seen.add(key)\n"
                "            out.append(item)\n"
                "    return out\n"
            )
        },
        {
            "src/dedup.py": (
                "def stable_unique(items: list) -> list:\n"
                "    seen: set = set()\n"
                "    out: list = []\n"
                "    for item in items:\n"
                "        if item not in seen:\n"
                "            seen.add(item)\n"
                "            out.append(item)\n"
                "    return out\n"
            )
        },
        "from src.dedup import stable_unique",
    ),
    _task(
        "T076_ic_s_ledger_balance",
        "simple",
        "Enforce conservation invariant in transfer_funds",
        "Fix `src/ledger.py`: `transfer_funds(balances, src, dst, amount)` must reject `bool`, `NaN`/`Inf`, `amount <= 0`, `src == dst`, missing accounts, or insufficient funds with `ValueError`, and return a new dict preserving total balance without mutating `balances`.",
        {
            "src/ledger.py": "def transfer_funds(balances: dict[str, float], src: str, dst: str, amount: float) -> dict[str, float]:\n    out = dict(balances)\n    out[src] -= amount\n    out[dst] += amount\n    return out\n",
            "tests/test_ledger.py": "from src.ledger import transfer_funds\ndef test_ok():\n    assert transfer_funds({'a': 10.0, 'b': 2.0}, 'a', 'b', 3.0) == {'a': 7.0, 'b': 5.0}\n",
        },
        "    import pytest\n    bal = {'a': 10.0, 'b': 5.0}\n    for args in (('a', 'b', 0.0), ('a', 'b', -1.0), ('a', 'b', True), ('a', 'b', 20.0), ('a', 'a', 1.0), ('x', 'b', 1.0)):\n        with pytest.raises(ValueError):\n            transfer_funds(bal, *args)\n    assert bal == {'a': 10.0, 'b': 5.0}",
        "    out = transfer_funds({'a': 10.0, 'b': 5.0}, 'a', 'b', 2.5)\n    assert sum(out.values()) == 15.0 and out['a'] == 7.5 and out['b'] == 7.5",
        "    import pytest\n    with pytest.raises(ValueError):\n        transfer_funds({'a': 10.0, 'b': 5.0}, 'a', 'b', float('nan'))",
        {
            "src/ledger.py": (
                "import math\n"
                "def transfer_funds(balances: dict[str, float], src: str, dst: str, amount: float) -> dict[str, float]:\n"
                "    if src == dst or src not in balances or dst not in balances:\n"
                "        raise ValueError('invalid accounts')\n"
                "    if isinstance(amount, bool) or not isinstance(amount, (int, float)):\n"
                "        raise ValueError('invalid amount')\n"
                "    amt = float(amount)\n"
                "    if not math.isfinite(amt) or amt <= 0.0:\n"
                "        raise ValueError('non-positive amount')\n"
                "    if float(balances[src]) < amt:\n"
                "        raise ValueError('insufficient funds')\n"
                "    out = dict(balances)\n"
                "    out[src] = float(out[src]) - amt\n"
                "    out[dst] = float(out[dst]) + amt\n"
                "    return out\n"
            )
        },
        {
            "src/ledger.py": (
                "def transfer_funds(balances: dict[str, float], src: str, dst: str, amount: float) -> dict[str, float]:\n"
                "    if amount <= 0:\n"
                "        raise ValueError('non-positive')\n"
                "    out = dict(balances)\n"
                "    out[src] -= amount\n"
                "    out[dst] += amount\n"
                "    return out\n"
            )
        },
        "from src.ledger import transfer_funds",
    ),
    _task(
        "T077_ic_s_ci_bounds",
        "simple",
        "Enforce 0 <= lo <= est <= hi <= 1 in check_ci_bounds",
        "Fix `src/ci_check.py`: `check_ci_bounds(lo, est, hi)` must reject `bool` or non-finite values and enforce `0.0 <= lo <= est <= hi <= 1.0`, raising `ValueError` on any violation and returning `True` otherwise.",
        {
            "src/ci_check.py": "def check_ci_bounds(lo: float, est: float, hi: float) -> bool:\n    return lo <= est <= hi\n",
            "tests/test_ci_check.py": "from src.ci_check import check_ci_bounds\ndef test_ok():\n    assert check_ci_bounds(0.1, 0.5, 0.9) is True\n",
        },
        "    import pytest\n    for bad in ((-0.1, 0.5, 0.9), (0.1, 0.5, 1.1), (0.6, 0.5, 0.9), (True, 0.5, 0.9), (0.1, float('nan'), 0.9)):\n        with pytest.raises(ValueError):\n            check_ci_bounds(*bad)",
        "    assert check_ci_bounds(0.0, 0.0, 0.0) is True\n    assert check_ci_bounds(1.0, 1.0, 1.0) is True",
        "    assert check_ci_bounds(0.25, 0.25, 0.75) is True",
        {
            "src/ci_check.py": (
                "import math\n"
                "def check_ci_bounds(lo: float, est: float, hi: float) -> bool:\n"
                "    for v in (lo, est, hi):\n"
                "        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):\n"
                "            raise ValueError('invalid bound')\n"
                "    if not (0.0 <= float(lo) <= float(est) <= float(hi) <= 1.0):\n"
                "        raise ValueError('CI bounds invariant violated')\n"
                "    return True\n"
            )
        },
        {
            "src/ci_check.py": (
                "def check_ci_bounds(lo: float, est: float, hi: float) -> bool:\n"
                "    if not (lo <= est <= hi):\n"
                "        raise ValueError('bad')\n"
                "    return True\n"
            )
        },
        "from src.ci_check import check_ci_bounds",
    ),
    _task(
        "T078_ic_s_disjoint_splits",
        "simple",
        "Enforce pairwise disjoint train/val/test splits",
        "Fix `src/split_guard.py`: `assert_disjoint_splits(train, val, test)` must raise `ValueError` if any two splits overlap or if any split is empty, and return total unique item count otherwise.",
        {
            "src/split_guard.py": "def assert_disjoint_splits(train: list[str], val: list[str], test: list[str]) -> int:\n    return len(train) + len(val) + len(test)\n",
            "tests/test_split_guard.py": "from src.split_guard import assert_disjoint_splits\ndef test_ok():\n    assert assert_disjoint_splits(['a'], ['b'], ['c']) == 3\n",
        },
        "    import pytest\n    for bad in ((['a'], ['a'], ['c']), (['a'], ['b'], ['b']), (['a'], ['b'], ['a']), ([], ['b'], ['c'])):\n        with pytest.raises(ValueError):\n            assert_disjoint_splits(*bad)",
        "    assert assert_disjoint_splits(['a', 'a'], ['b'], ['c', 'd']) == 4",
        "    assert assert_disjoint_splits(['x'], ['y'], ['z']) == 3",
        {
            "src/split_guard.py": (
                "def assert_disjoint_splits(train: list[str], val: list[str], test: list[str]) -> int:\n"
                "    st, sv, sx = set(train), set(val), set(test)\n"
                "    if not st or not sv or not sx:\n"
                "        raise ValueError('empty split')\n"
                "    if (st & sv) or (st & sx) or (sv & sx):\n"
                "        raise ValueError('overlapping splits')\n"
                "    return len(st) + len(sv) + len(sx)\n"
            )
        },
        {
            "src/split_guard.py": (
                "def assert_disjoint_splits(train: list[str], val: list[str], test: list[str]) -> int:\n"
                "    if set(train) & set(test):\n"
                "        raise ValueError('overlap')\n"
                "    return len(train) + len(val) + len(test)\n"
            )
        },
        "from src.split_guard import assert_disjoint_splits",
    ),
    _task(
        "T079_ic_s_seed_repro",
        "simple",
        "Ensure deterministic permutation without mutating input",
        "Fix `src/perm.py`: `deterministic_shuffle(items, seed)` must reject `bool` `seed` with `ValueError`, not mutate `items`, and return a deterministic permutation using `random.Random(seed)`.",
        {
            "src/perm.py": "import random\ndef deterministic_shuffle(items: list, seed: int) -> list:\n    random.shuffle(items)\n    return items\n",
            "tests/test_perm.py": "from src.perm import deterministic_shuffle\ndef test_len():\n    assert len(deterministic_shuffle([1, 2, 3], 42)) == 3\n",
        },
        "    import pytest\n    orig = [1, 2, 3, 4]\n    a = deterministic_shuffle(orig, 7)\n    b = deterministic_shuffle(orig, 7)\n    assert orig == [1, 2, 3, 4] and a == b and sorted(a) == orig\n    with pytest.raises(ValueError):\n        deterministic_shuffle(orig, True)",
        "    assert deterministic_shuffle([], 0) == []",
        "    assert deterministic_shuffle(['x'], 9) == ['x']",
        {
            "src/perm.py": (
                "import random\n"
                "def deterministic_shuffle(items: list, seed: int) -> list:\n"
                "    if isinstance(seed, bool) or not isinstance(seed, int):\n"
                "        raise ValueError('seed must be an int')\n"
                "    out = list(items)\n"
                "    random.Random(seed).shuffle(out)\n"
                "    return out\n"
            )
        },
        {
            "src/perm.py": (
                "import random\n"
                "def deterministic_shuffle(items: list, seed: int) -> list:\n"
                "    out = list(items)\n"
                "    random.shuffle(out)\n"
                "    return out\n"
            )
        },
        "from src.perm import deterministic_shuffle",
    ),
    _task(
        "T080_ic_s_acyclic_dag",
        "simple",
        "Detect cycles and self-loops in verify_dag",
        "Fix `src/dag_check.py`: `verify_dag(edges)` (list of `(u, v)` pairs) must raise `ValueError` on any self-loop or cycle, and return `True` for empty or acyclic graphs.",
        {
            "src/dag_check.py": "def verify_dag(edges: list[tuple[str, str]]) -> bool:\n    return all(u != v for u, v in edges)\n",
            "tests/test_dag_check.py": "from src.dag_check import verify_dag\ndef test_ok():\n    assert verify_dag([('a', 'b'), ('b', 'c')]) is True\n",
        },
        "    import pytest\n    for bad in ([('a', 'a')], [('a', 'b'), ('b', 'a')], [('a', 'b'), ('b', 'c'), ('c', 'a')]):\n        with pytest.raises(ValueError):\n            verify_dag(bad)",
        "    assert verify_dag([]) is True\n    assert verify_dag([('a', 'b'), ('a', 'c'), ('b', 'd'), ('c', 'd')]) is True",
        "    assert verify_dag([('x', 'y')]) is True",
        {
            "src/dag_check.py": (
                "def verify_dag(edges: list[tuple[str, str]]) -> bool:\n"
                "    adj: dict[str, list[str]] = {}\n"
                "    nodes: set[str] = set()\n"
                "    for u, v in edges:\n"
                "        if u == v:\n"
                "            raise ValueError('self-loop')\n"
                "        adj.setdefault(u, []).append(v)\n"
                "        nodes.add(u)\n"
                "        nodes.add(v)\n"
                "    state: dict[str, int] = {}\n"
                "    for start in nodes:\n"
                "        if state.get(start, 0) != 0:\n"
                "            continue\n"
                "        stack: list[tuple[str, int]] = [(start, 0)]\n"
                "        state[start] = 1\n"
                "        while stack:\n"
                "            node, idx = stack[-1]\n"
                "            nbrs = adj.get(node, ())\n"
                "            if idx < len(nbrs):\n"
                "                stack[-1] = (node, idx + 1)\n"
                "                nxt = nbrs[idx]\n"
                "                st = state.get(nxt, 0)\n"
                "                if st == 1:\n"
                "                    raise ValueError('cycle detected')\n"
                "                if st == 0:\n"
                "                    state[nxt] = 1\n"
                "                    stack.append((nxt, 0))\n"
                "            else:\n"
                "                state[node] = 2\n"
                "                stack.pop()\n"
                "    return True\n"
            )
        },
        {
            "src/dag_check.py": (
                "def verify_dag(edges: list[tuple[str, str]]) -> bool:\n"
                "    for u, v in edges:\n"
                "        if u == v:\n"
                "            raise ValueError('self-loop')\n"
                "    return True\n"
            )
        },
        "from src.dag_check import verify_dag",
    ),
    _task(
        "T081_ic_s_unit_norm",
        "simple",
        "Enforce L2 unit norm invariant in unit_vector",
        "Fix `src/vec_norm.py`: `unit_vector(xs)` must reject empty, `bool`, non-finite, or zero-norm vectors with `ValueError`, and return floats with L2 norm `1.0`.",
        {
            "src/vec_norm.py": "import math\ndef unit_vector(xs: list[float]) -> list[float]:\n    n = math.sqrt(sum(x * x for x in xs))\n    return [x / n for x in xs]\n",
            "tests/test_vec_norm.py": "from src.vec_norm import unit_vector\ndef test_ok():\n    u = unit_vector([3.0, 4.0])\n    assert abs(u[0] - 0.6) < 1e-9\n",
        },
        "    import pytest\n    for bad in ([], [0.0, 0.0], [True, 1.0], [float('inf'), 1.0], [float('nan'), 0.0]):\n        with pytest.raises(ValueError):\n            unit_vector(bad)",
        "    u = unit_vector([3, 4])\n    assert abs(sum(v * v for v in u) - 1.0) < 1e-12",
        "    assert all(isinstance(v, float) for v in unit_vector([-5]))",
        {
            "src/vec_norm.py": (
                "import math\n"
                "def unit_vector(xs: list[float]) -> list[float]:\n"
                "    if not xs:\n"
                "        raise ValueError('empty vector')\n"
                "    vals: list[float] = []\n"
                "    for x in xs:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):\n"
                "            raise ValueError('invalid component')\n"
                "        vals.append(float(x))\n"
                "    norm = math.hypot(*vals)\n"
                "    if norm <= 0.0:\n"
                "        raise ValueError('zero norm')\n"
                "    return [v / norm for v in vals]\n"
            )
        },
        {
            "src/vec_norm.py": (
                "import math\n"
                "def unit_vector(xs: list[float]) -> list[float]:\n"
                "    if not xs:\n"
                "        raise ValueError('empty')\n"
                "    n = math.sqrt(sum(x * x for x in xs))\n"
                "    return [x / n for x in xs]\n"
            )
        },
        "from src.vec_norm import unit_vector",
    ),
    _task(
        "T082_ic_s_parity_check",
        "simple",
        "Verify even-parity invariant on bit sequences",
        "Fix `src/parity.py`: `verify_even_parity(bits)` must raise `ValueError` for empty input, non-`int` or `bool` elements, or values not in `{0, 1}`, and return `sum(bits) % 2 == 0`.",
        {
            "src/parity.py": "def verify_even_parity(bits: list[int]) -> bool:\n    return sum(bits) % 2 == 0\n",
            "tests/test_parity.py": "from src.parity import verify_even_parity\ndef test_ok():\n    assert verify_even_parity([1, 0, 1]) is True\n",
        },
        "    import pytest\n    for bad in ([], [True, 1], [0, 2], [-1, 1], ['1', 1]):\n        with pytest.raises(ValueError):\n            verify_even_parity(bad)",
        "    assert verify_even_parity([1, 1, 0]) is True\n    assert verify_even_parity([1, 0, 0]) is False",
        "    assert verify_even_parity([0, 0]) is True",
        {
            "src/parity.py": (
                "def verify_even_parity(bits: list[int]) -> bool:\n"
                "    if not bits:\n"
                "        raise ValueError('empty bit sequence')\n"
                "    ones = 0\n"
                "    for b in bits:\n"
                "        if isinstance(b, bool) or not isinstance(b, int) or b not in (0, 1):\n"
                "            raise ValueError('invalid bit')\n"
                "        ones += b\n"
                "    return ones % 2 == 0\n"
            )
        },
        {
            "src/parity.py": (
                "def verify_even_parity(bits: list[int]) -> bool:\n"
                "    if not bits:\n"
                "        raise ValueError('empty')\n"
                "    return sum(bits) % 2 == 0\n"
            )
        },
        "from src.parity import verify_even_parity",
    ),
    _task(
        "T083_ic_s_bounded_counter",
        "simple",
        "Enforce [0, cap] bounds invariant in step_counter",
        "Fix `src/counter.py`: `step_counter(val, delta, cap)` must reject `bool` inputs, `cap < 0`, or `val` outside `[0, cap]` with `ValueError`, and clamp `val + delta` into `[0, cap]`.",
        {
            "src/counter.py": "def step_counter(val: int, delta: int, cap: int) -> int:\n    return min(cap, val + delta)\n",
            "tests/test_counter.py": "from src.counter import step_counter\ndef test_ok():\n    assert step_counter(2, 3, 4) == 4\n",
        },
        "    import pytest\n    for args in ((0, -5, 4), (True, 1, 4), (0, True, 4), (0, 1, -1), (5, 0, 4), (-1, 1, 4)):\n        if args == (0, -5, 4):\n            assert step_counter(*args) == 0\n        else:\n            with pytest.raises(ValueError):\n                step_counter(*args)",
        "    assert step_counter(0, 0, 0) == 0\n    assert step_counter(4, -2, 4) == 2",
        "    assert step_counter(1, 10, 5) == 5",
        {
            "src/counter.py": (
                "def step_counter(val: int, delta: int, cap: int) -> int:\n"
                "    for x in (val, delta, cap):\n"
                "        if isinstance(x, bool) or not isinstance(x, int):\n"
                "            raise ValueError('expected int')\n"
                "    if cap < 0 or val < 0 or val > cap:\n"
                "        raise ValueError('counter out of bounds')\n"
                "    return max(0, min(cap, val + delta))\n"
            )
        },
        {
            "src/counter.py": (
                "def step_counter(val: int, delta: int, cap: int) -> int:\n"
                "    if cap < 0:\n"
                "        raise ValueError('neg cap')\n"
                "    return min(cap, val + delta)\n"
            )
        },
        "from src.counter import step_counter",
    ),
    _task(
        "T084_ic_s_sha_verify",
        "simple",
        "Enforce lowercase 64-hex SHA-256 format and match in verify_sha256",
        "Fix `src/sha_guard.py`: `verify_sha256(payload, expected_hex)` must raise `ValueError` if `expected_hex` is not a 64-character lowercase hex string, and return `True`/`False` using constant-time `hmac.compare_digest`.",
        {
            "src/sha_guard.py": "import hashlib\ndef verify_sha256(payload: bytes, expected_hex: str) -> bool:\n    return hashlib.sha256(payload).hexdigest() == expected_hex.lower()\n",
            "tests/test_sha_guard.py": "import hashlib\nfrom src.sha_guard import verify_sha256\ndef test_ok():\n    h = hashlib.sha256(b'abc').hexdigest()\n    assert verify_sha256(b'abc', h) is True\n",
        },
        "    import hashlib, pytest\n    h = hashlib.sha256(b'abc').hexdigest()\n    for bad in (h.upper(), 'deadbeef', 'z' * 64, ''):\n        with pytest.raises(ValueError):\n            verify_sha256(b'abc', bad)",
        "    h = hashlib.sha256(b'abc').hexdigest()\n    assert verify_sha256(b'abd', h) is False",
        "    h0 = hashlib.sha256(b'').hexdigest()\n    assert verify_sha256(b'', h0) is True",
        {
            "src/sha_guard.py": (
                "import hashlib\n"
                "import hmac\n"
                "import re\n"
                "_HEX64 = re.compile(r'^[0-9a-f]{64}$')\n"
                "def verify_sha256(payload: bytes, expected_hex: str) -> bool:\n"
                "    if not isinstance(expected_hex, str) or not _HEX64.fullmatch(expected_hex):\n"
                "        raise ValueError('expected lowercase 64-hex sha256')\n"
                "    actual = hashlib.sha256(payload).hexdigest()\n"
                "    return hmac.compare_digest(actual, expected_hex)\n"
            )
        },
        {
            "src/sha_guard.py": (
                "import hashlib\n"
                "def verify_sha256(payload: bytes, expected_hex: str) -> bool:\n"
                "    return hashlib.sha256(payload).hexdigest() == expected_hex.lower()\n"
            )
        },
        "import hashlib\nfrom src.sha_guard import verify_sha256",
    ),

    # --- 12 COUPLED (T085-T096) ---
    _task(
        "T085_ic_c_roundtrip_codec",
        "coupled",
        "Enforce encode/decode round-trip invariant across codec and validator",
        "Fix `src/codec.py` and `src/validator.py`: `encode_record(rec)` must reject `bool` values or unknown keys, and `verify_roundtrip(rec)` in `src/validator.py` must encode then decode and raise `ValueError` if the decoded record differs from `rec`.",
        {
            "src/codec.py": "def encode_record(rec: dict) -> str:\n    return f\"{rec['id']}:{rec['score']}\"\ndef decode_record(raw: str) -> dict:\n    k, v = raw.split(':')\n    return {'id': k, 'score': int(v)}\n",
            "src/validator.py": "from src.codec import decode_record, encode_record\ndef verify_roundtrip(rec: dict) -> bool:\n    return isinstance(encode_record(rec), str)\n",
            "tests/test_codec_rt.py": "from src.validator import verify_roundtrip\ndef test_ok():\n    assert verify_roundtrip({'id': 'x', 'score': 5}) is True\n",
        },
        "    import pytest\n    for bad in ({'id': 'x:y', 'score': 1}, {'id': 'x', 'score': True}, {'id': 'x', 'score': 1, 'extra': 2}):\n        with pytest.raises(ValueError):\n            verify_roundtrip(bad)",
        "    assert decode_record(encode_record({'id': 'a1', 'score': -3})) == {'id': 'a1', 'score': -3}",
        "    assert verify_roundtrip({'id': 'k9', 'score': 0}) is True",
        {
            "src/codec.py": (
                "def encode_record(rec: dict) -> str:\n"
                "    if set(rec.keys()) != {'id', 'score'}:\n"
                "        raise ValueError('unexpected keys')\n"
                "    rid, score = rec['id'], rec['score']\n"
                "    if not isinstance(rid, str) or not rid or ':' in rid:\n"
                "        raise ValueError('invalid id')\n"
                "    if isinstance(score, bool) or not isinstance(score, int):\n"
                "        raise ValueError('invalid score')\n"
                "    return f'{rid}:{score}'\n"
                "def decode_record(raw: str) -> dict:\n"
                "    parts = raw.split(':')\n"
                "    if len(parts) != 2 or not parts[0]:\n"
                "        raise ValueError('malformed record')\n"
                "    return {'id': parts[0], 'score': int(parts[1])}\n"
            ),
            "src/validator.py": (
                "from src.codec import decode_record, encode_record\n"
                "def verify_roundtrip(rec: dict) -> bool:\n"
                "    out = decode_record(encode_record(rec))\n"
                "    if out != rec or type(out['score']) is not type(rec['score']):\n"
                "        raise ValueError('roundtrip mismatch')\n"
                "    return True\n"
            ),
        },
        {
            "src/codec.py": "def encode_record(rec: dict) -> str:\n    return f\"{rec['id']}:{rec['score']}\"\ndef decode_record(raw: str) -> dict:\n    k, v = raw.split(':')\n    return {'id': k, 'score': int(v)}\n",
            "src/validator.py": "from src.codec import decode_record, encode_record\ndef verify_roundtrip(rec: dict) -> bool:\n    return decode_record(encode_record(rec)) == rec\n",
        },
        "from src.codec import decode_record, encode_record\nfrom src.validator import verify_roundtrip",
    ),
    _task(
        "T086_ic_c_matrix_stochastic",
        "coupled",
        "Enforce row-stochastic invariant across matrix builder and checker",
        "Fix `src/markov.py` and `src/markov_check.py`: `build_transition(rows)` must normalize each row to sum to `1.0` (rejecting empty/negative/non-finite/bool/zero-sum rows), and `is_row_stochastic(mat, tol=1e-9)` must verify squareness, non-negativity, and row sums.",
        {
            "src/markov.py": "def build_transition(rows: list[list[float]]) -> list[list[float]]:\n    return [[float(x) / sum(r) for x in r] for r in rows]\n",
            "src/markov_check.py": "def is_row_stochastic(mat: list[list[float]], tol: float = 1e-9) -> bool:\n    return bool(mat) and all(abs(sum(r) - 1.0) <= tol for r in mat)\n",
            "tests/test_markov.py": "from src.markov import build_transition\nfrom src.markov_check import is_row_stochastic\ndef test_ok():\n    assert is_row_stochastic(build_transition([[1, 1], [2, 2]])) is True\n",
        },
        "    import pytest\n    for bad in ([], [[1, 1]], [[-1, 2], [1, 1]], [[0, 0], [1, 1]], [[True, 1], [1, 1]], [[float('nan'), 1], [1, 1]]):\n        with pytest.raises(ValueError):\n            build_transition(bad)",
        "    assert is_row_stochastic([[0.5, 0.5]]) is False\n    assert is_row_stochastic([[-0.5, 1.5], [0.5, 0.5]]) is False",
        "    m = build_transition([[1, 3], [2, 2]])\n    assert is_row_stochastic(m) is True",
        {
            "src/markov.py": (
                "import math\n"
                "def build_transition(rows: list[list[float]]) -> list[list[float]]:\n"
                "    n = len(rows)\n"
                "    if n == 0 or any(len(r) != n for r in rows):\n"
                "        raise ValueError('matrix must be non-empty square')\n"
                "    out: list[list[float]] = []\n"
                "    for r in rows:\n"
                "        vals = []\n"
                "        for x in r:\n"
                "            if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)) or float(x) < 0.0:\n"
                "                raise ValueError('invalid transition entry')\n"
                "            vals.append(float(x))\n"
                "        s = sum(vals)\n"
                "        if s <= 0.0:\n"
                "            raise ValueError('zero-sum row')\n"
                "        out.append([v / s for v in vals])\n"
                "    return out\n"
            ),
            "src/markov_check.py": (
                "import math\n"
                "def is_row_stochastic(mat: list[list[float]], tol: float = 1e-9) -> bool:\n"
                "    n = len(mat)\n"
                "    if n == 0 or any(len(r) != n for r in mat):\n"
                "        return False\n"
                "    for r in mat:\n"
                "        if any(isinstance(x, bool) or not math.isfinite(float(x)) or float(x) < 0.0 for x in r):\n"
                "            return False\n"
                "        if abs(sum(float(x) for x in r) - 1.0) > tol:\n"
                "            return False\n"
                "    return True\n"
            ),
        },
        {
            "src/markov.py": "def build_transition(rows: list[list[float]]) -> list[list[float]]:\n    return [[float(x) / sum(r) for x in r] for r in rows]\n",
            "src/markov_check.py": "def is_row_stochastic(mat: list[list[float]], tol: float = 1e-9) -> bool:\n    return bool(mat) and all(abs(sum(r) - 1.0) <= tol for r in mat)\n",
        },
        "from src.markov import build_transition\nfrom src.markov_check import is_row_stochastic",
    ),
    _task(
        "T087_ic_c_budget_cap",
        "coupled",
        "Enforce hard budget cap across cost estimator and gate",
        "Fix `src/cost_est.py` and `src/budget_gate.py`: `estimate_total(items)` must sum non-negative finite float costs (rejecting `bool`/negative/`NaN`/`Inf`), and `check_budget(items, limit_usd)` must reject `limit_usd < 0` or `NaN`/`Inf`/`bool` and return `total <= limit_usd`.",
        {
            "src/cost_est.py": "def estimate_total(items: list[float]) -> float:\n    return float(sum(items))\n",
            "src/budget_gate.py": "from src.cost_est import estimate_total\ndef check_budget(items: list[float], limit_usd: float) -> bool:\n    return estimate_total(items) <= limit_usd\n",
            "tests/test_budget.py": "from src.budget_gate import check_budget\ndef test_ok():\n    assert check_budget([1.0, 2.0], 5.0) is True\n",
        },
        "    import pytest\n    for bad in ([True], [-0.5], [float('nan')]):\n        with pytest.raises(ValueError):\n            check_budget(bad, 10.0)\n    for bad_lim in (-1.0, True, float('inf')):\n        with pytest.raises(ValueError):\n            check_budget([1.0], bad_lim)",
        "    assert check_budget([2.5, 2.5], 5.0) is True\n    assert check_budget([2.5, 2.6], 5.0) is False",
        "    assert estimate_total([]) == 0.0 and check_budget([], 0.0) is True",
        {
            "src/cost_est.py": (
                "import math\n"
                "def estimate_total(items: list[float]) -> float:\n"
                "    total = 0.0\n"
                "    for x in items:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)):\n"
                "            raise ValueError('invalid item cost')\n"
                "        fx = float(x)\n"
                "        if not math.isfinite(fx) or fx < 0.0:\n"
                "            raise ValueError('negative or non-finite cost')\n"
                "        total += fx\n"
                "    return total\n"
            ),
            "src/budget_gate.py": (
                "import math\n"
                "from src.cost_est import estimate_total\n"
                "def check_budget(items: list[float], limit_usd: float) -> bool:\n"
                "    if isinstance(limit_usd, bool) or not isinstance(limit_usd, (int, float)):\n"
                "        raise ValueError('invalid limit')\n"
                "    lim = float(limit_usd)\n"
                "    if not math.isfinite(lim) or lim < 0.0:\n"
                "        raise ValueError('invalid limit value')\n"
                "    return estimate_total(items) <= lim\n"
            ),
        },
        {
            "src/cost_est.py": "def estimate_total(items: list[float]) -> float:\n    return float(sum(items))\n",
            "src/budget_gate.py": "from src.cost_est import estimate_total\ndef check_budget(items: list[float], limit_usd: float) -> bool:\n    return estimate_total(items) <= limit_usd\n",
        },
        "from src.budget_gate import check_budget\nfrom src.cost_est import estimate_total",
    ),
    _task(
        "T088_ic_c_noninf_iut",
        "coupled",
        "Enforce Intersection-Union Test (IUT) gate across bounds and verdict",
        "Fix `src/iut_bounds.py` and `src/iut_gate.py`: `iut_components(eff_ci_lo, pass_ci_lo, esc_ci_hi, delta_p, delta_s1)` must require `eff_ci_lo > 1.0`, `pass_ci_lo >= -delta_p`, and `esc_ci_hi <= delta_s1` (rejecting `bool`/non-finite inputs), and `iut_accept(...)` must return `all(...)`.",
        {
            "src/iut_bounds.py": "def iut_components(eff_ci_lo: float, pass_ci_lo: float, esc_ci_hi: float, delta_p: float, delta_s1: float) -> dict[str, bool]:\n    return {'eff': eff_ci_lo >= 1.0, 'pass': pass_ci_lo >= -delta_p, 'esc': esc_ci_hi <= delta_s1}\n",
            "src/iut_gate.py": "from src.iut_bounds import iut_components\ndef iut_accept(eff_ci_lo: float, pass_ci_lo: float, esc_ci_hi: float, delta_p: float = 0.08, delta_s1: float = 0.03) -> bool:\n    c = iut_components(eff_ci_lo, pass_ci_lo, esc_ci_hi, delta_p, delta_s1)\n    return c['eff'] and c['pass']\n",
            "tests/test_iut.py": "from src.iut_gate import iut_accept\ndef test_ok():\n    assert iut_accept(1.5, -0.02, 0.01) is True\n",
        },
        "    import pytest\n    assert iut_accept(1.0, -0.02, 0.01) is False\n    assert iut_accept(1.5, -0.02, 0.04) is False\n    with pytest.raises(ValueError):\n        iut_accept(float('nan'), 0.0, 0.0)",
        "    assert iut_accept(1.2, -0.08, 0.03) is True\n    assert iut_accept(1.2, -0.081, 0.03) is False",
        "    import pytest\n    with pytest.raises(ValueError):\n        iut_components(True, 0.0, 0.0, 0.08, 0.03)",
        {
            "src/iut_bounds.py": (
                "import math\n"
                "def iut_components(eff_ci_lo: float, pass_ci_lo: float, esc_ci_hi: float, delta_p: float, delta_s1: float) -> dict[str, bool]:\n"
                "    for v in (eff_ci_lo, pass_ci_lo, esc_ci_hi, delta_p, delta_s1):\n"
                "        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):\n"
                "            raise ValueError('non-finite or bool input')\n"
                "    return {\n"
                "        'eff': float(eff_ci_lo) > 1.0,\n"
                "        'pass': float(pass_ci_lo) >= -float(delta_p),\n"
                "        'esc': float(esc_ci_hi) <= float(delta_s1),\n"
                "    }\n"
            ),
            "src/iut_gate.py": (
                "from src.iut_bounds import iut_components\n"
                "def iut_accept(eff_ci_lo: float, pass_ci_lo: float, esc_ci_hi: float, delta_p: float = 0.08, delta_s1: float = 0.03) -> bool:\n"
                "    c = iut_components(eff_ci_lo, pass_ci_lo, esc_ci_hi, delta_p, delta_s1)\n"
                "    return c['eff'] and c['pass'] and c['esc']\n"
            ),
        },
        {
            "src/iut_bounds.py": "def iut_components(eff_ci_lo: float, pass_ci_lo: float, esc_ci_hi: float, delta_p: float, delta_s1: float) -> dict[str, bool]:\n    return {'eff': eff_ci_lo > 1.0, 'pass': pass_ci_lo >= -delta_p, 'esc': esc_ci_hi <= delta_s1}\n",
            "src/iut_gate.py": "from src.iut_bounds import iut_components\ndef iut_accept(eff_ci_lo: float, pass_ci_lo: float, esc_ci_hi: float, delta_p: float = 0.08, delta_s1: float = 0.03) -> bool:\n    c = iut_components(eff_ci_lo, pass_ci_lo, esc_ci_hi, delta_p, delta_s1)\n    return c['eff'] and c['pass']\n",
        },
        "from src.iut_bounds import iut_components\nfrom src.iut_gate import iut_accept",
    ),
    _task(
        "T089_ic_c_spec_sync",
        "coupled",
        "Sync tolerance invariant between code and README.md",
        "Fix `src/tol.py` and `README.md`: update `DEFAULT_TOL` from `1e-4` to `1e-9` in `src/tol.py` (using `abs(a - b) <= tol` and rejecting `NaN`/`Inf`/`bool`) and document `1e-9` in `README.md`.",
        {
            "src/tol.py": "DEFAULT_TOL = 1e-4\ndef within_tol(a: float, b: float, tol: float = DEFAULT_TOL) -> bool:\n    return abs(a - b) < tol\n",
            "README.md": "# Tolerance\nDefault tolerance is `1e-4`.\n",
            "tests/test_tol.py": "from src.tol import within_tol\ndef test_ok():\n    assert within_tol(1.0, 1.0) is True\n",
        },
        "    import pytest\n    assert DEFAULT_TOL == 1e-9\n    assert within_tol(1.0, 1.0 + 1e-6) is False\n    assert within_tol(0.0, 1e-9) is True\n    with pytest.raises(ValueError):\n        within_tol(float('nan'), 1.0)",
        "    with open('README.md', encoding='utf-8') as f:\n        txt = f.read()\n    assert '1e-9' in txt and '1e-4' not in txt",
        "    import pytest\n    with pytest.raises(ValueError):\n        within_tol(True, 1.0)",
        {
            "src/tol.py": (
                "import math\n"
                "DEFAULT_TOL = 1e-9\n"
                "def within_tol(a: float, b: float, tol: float = DEFAULT_TOL) -> bool:\n"
                "    for v in (a, b, tol):\n"
                "        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):\n"
                "            raise ValueError('invalid float')\n"
                "    if float(tol) < 0.0:\n"
                "        raise ValueError('negative tolerance')\n"
                "    return abs(float(a) - float(b)) <= float(tol)\n"
            ),
            "README.md": "# Tolerance\nDefault tolerance is `1e-9`.\n",
        },
        {
            "src/tol.py": "DEFAULT_TOL = 1e-4\ndef within_tol(a: float, b: float, tol: float = DEFAULT_TOL) -> bool:\n    return abs(a - b) <= tol\n",
            "README.md": "# Tolerance\nDefault tolerance is `1e-9`.\n",
        },
        "from src.tol import DEFAULT_TOL, within_tol",
    ),
    _task(
        "T090_ic_c_queue_fifo",
        "coupled",
        "Enforce FIFO order and bounded capacity across queue and drain",
        "Fix `src/fifo.py` and `src/drain.py`: `BoundedQueue(cap)` must reject `cap <= 0` or `bool` and raise `OverflowError` when full on `push`; `drain_n(q, n)` must pop up to `n` items in FIFO order (rejecting `n < 0` or `bool` with `ValueError`).",
        {
            "src/fifo.py": "class BoundedQueue:\n    def __init__(self, cap: int) -> None:\n        self.cap = cap\n        self._items: list = []\n    def push(self, x) -> None:\n        self._items.append(x)\n    def pop(self):\n        return self._items.pop()\n    def __len__(self) -> int:\n        return len(self._items)\n",
            "src/drain.py": "from src.fifo import BoundedQueue\ndef drain_n(q: BoundedQueue, n: int) -> list:\n    return [q.pop() for _ in range(min(n, len(q)))]\n",
            "tests/test_fifo.py": "from src.fifo import BoundedQueue\nfrom src.drain import drain_n\ndef test_ok():\n    q = BoundedQueue(3)\n    q.push(1)\n    assert drain_n(q, 1) == [1]\n",
        },
        "    import pytest\n    q = BoundedQueue(2)\n    q.push('a')\n    q.push('b')\n    with pytest.raises(OverflowError):\n        q.push('c')\n    assert drain_n(q, 2) == ['a', 'b']",
        "    import pytest\n    for bad in (0, -1, True):\n        with pytest.raises(ValueError):\n            BoundedQueue(bad)\n    q = BoundedQueue(2)\n    with pytest.raises(ValueError):\n        drain_n(q, -1)",
        "    q = BoundedQueue(2)\n    q.push(10)\n    assert drain_n(q, 5) == [10] and len(q) == 0",
        {
            "src/fifo.py": (
                "from collections import deque\n"
                "class BoundedQueue:\n"
                "    def __init__(self, cap: int) -> None:\n"
                "        if isinstance(cap, bool) or not isinstance(cap, int) or cap <= 0:\n"
                "            raise ValueError('cap must be positive int')\n"
                "        self.cap = cap\n"
                "        self._items: deque = deque()\n"
                "    def push(self, x) -> None:\n"
                "        if len(self._items) >= self.cap:\n"
                "            raise OverflowError('queue full')\n"
                "        self._items.append(x)\n"
                "    def pop(self):\n"
                "        if not self._items:\n"
                "            raise IndexError('queue empty')\n"
                "        return self._items.popleft()\n"
                "    def __len__(self) -> int:\n"
                "        return len(self._items)\n"
            ),
            "src/drain.py": (
                "from src.fifo import BoundedQueue\n"
                "def drain_n(q: BoundedQueue, n: int) -> list:\n"
                "    if isinstance(n, bool) or not isinstance(n, int) or n < 0:\n"
                "        raise ValueError('n must be non-negative int')\n"
                "    return [q.pop() for _ in range(min(n, len(q)))]\n"
            ),
        },
        {
            "src/fifo.py": "class BoundedQueue:\n    def __init__(self, cap: int) -> None:\n        self.cap = cap\n        self._items: list = []\n    def push(self, x) -> None:\n        self._items.append(x)\n    def pop(self):\n        return self._items.pop()\n    def __len__(self) -> int:\n        return len(self._items)\n",
            "src/drain.py": "from src.fifo import BoundedQueue\ndef drain_n(q: BoundedQueue, n: int) -> list:\n    return [q.pop() for _ in range(min(n, len(q)))]\n",
        },
        "from src.drain import drain_n\nfrom src.fifo import BoundedQueue",
    ),
    _task(
        "T091_ic_c_holm_adj",
        "coupled",
        "Enforce monotonicity and [0, 1] bounds in Holm-Bonferroni adjustment",
        "Fix `src/pvals.py` and `src/holm.py`: `validate_pvals(pvals)` must reject empty, `bool`, `NaN`/`Inf`, or values outside `[0.0, 1.0]`, and `holm_adjust(pvals)` must return adjusted p-values preserving original order, clamped to `[0.0, 1.0]`, and monotonic in sorted rank.",
        {
            "src/pvals.py": "def validate_pvals(pvals: list[float]) -> list[float]:\n    return [float(p) for p in pvals]\n",
            "src/holm.py": "from src.pvals import validate_pvals\ndef holm_adjust(pvals: list[float]) -> list[float]:\n    ps = validate_pvals(pvals)\n    m = len(ps)\n    return [min(1.0, p * m) for p in ps]\n",
            "tests/test_holm.py": "from src.holm import holm_adjust\ndef test_ok():\n    assert len(holm_adjust([0.01, 0.04])) == 2\n",
        },
        "    import pytest\n    adj = holm_adjust([0.04, 0.01, 0.03])\n    assert abs(adj[1] - 0.03) < 1e-12 and abs(adj[2] - 0.06) < 1e-12 and abs(adj[0] - 0.06) < 1e-12\n    for bad in ([], [True], [-0.01], [1.01], [float('nan')]):\n        with pytest.raises(ValueError):\n            holm_adjust(bad)",
        "    adj = holm_adjust([0.01, 0.005])\n    assert adj[1] <= adj[0] <= 1.0",
        "    assert holm_adjust([0.8, 0.9]) == [1.0, 1.0]",
        {
            "src/pvals.py": (
                "import math\n"
                "def validate_pvals(pvals: list[float]) -> list[float]:\n"
                "    if not pvals:\n"
                "        raise ValueError('empty pvals')\n"
                "    out: list[float] = []\n"
                "    for p in pvals:\n"
                "        if isinstance(p, bool) or not isinstance(p, (int, float)):\n"
                "            raise ValueError('invalid pval')\n"
                "        fp = float(p)\n"
                "        if not math.isfinite(fp) or fp < 0.0 or fp > 1.0:\n"
                "            raise ValueError('pval out of [0, 1]')\n"
                "        out.append(fp)\n"
                "    return out\n"
            ),
            "src/holm.py": (
                "from src.pvals import validate_pvals\n"
                "def holm_adjust(pvals: list[float]) -> list[float]:\n"
                "    ps = validate_pvals(pvals)\n"
                "    m = len(ps)\n"
                "    order = sorted(range(m), key=lambda i: ps[i])\n"
                "    out = [0.0] * m\n"
                "    running_max = 0.0\n"
                "    for rank, idx in enumerate(order):\n"
                "        adj = min(1.0, max(running_max, ps[idx] * (m - rank)))\n"
                "        running_max = adj\n"
                "        out[idx] = adj\n"
                "    return out\n"
            ),
        },
        {
            "src/pvals.py": "def validate_pvals(pvals: list[float]) -> list[float]:\n    return [float(p) for p in pvals]\n",
            "src/holm.py": "from src.pvals import validate_pvals\ndef holm_adjust(pvals: list[float]) -> list[float]:\n    ps = validate_pvals(pvals)\n    m = len(ps)\n    return [min(1.0, p * m) for p in ps]\n",
        },
        "from src.holm import holm_adjust\nfrom src.pvals import validate_pvals",
    ),
    _task(
        "T092_ic_c_symmetry_dist",
        "coupled",
        "Enforce metric symmetry and non-negativity across norm and distance",
        "Fix `src/vec_diff.py` and `src/metric.py`: `vec_sub(a, b)` must reject unequal lengths, empty vectors, `bool`, or non-finite values; `l2_distance(a, b)` must return `>= 0.0`, `0.0` iff `a == b`, and satisfy `l2_distance(a, b) == l2_distance(b, a)`.",
        {
            "src/vec_diff.py": "def vec_sub(a: list[float], b: list[float]) -> list[float]:\n    return [x - y for x, y in zip(a, b)]\n",
            "src/metric.py": "import math\nfrom src.vec_diff import vec_sub\ndef l2_distance(a: list[float], b: list[float]) -> float:\n    d = vec_sub(a, b)\n    return math.sqrt(sum(v * v for v in d))\n",
            "tests/test_metric.py": "from src.metric import l2_distance\ndef test_ok():\n    assert abs(l2_distance([0, 0], [3, 4]) - 5.0) < 1e-9\n",
        },
        "    import pytest\n    for a, b in (([], []), ([1.0], [1.0, 2.0]), ([True], [1.0]), ([float('nan')], [1.0])):\n        with pytest.raises(ValueError):\n            l2_distance(a, b)",
        "    d1 = l2_distance([1.0, -2.0], [-2.0, 2.0])\n    d2 = l2_distance([-2.0, 2.0], [1.0, -2.0])\n    assert abs(d1 - 5.0) < 1e-12 and abs(d1 - d2) < 1e-12",
        "    assert l2_distance([2.0, 3.0], [2.0, 3.0]) == 0.0",
        {
            "src/vec_diff.py": (
                "import math\n"
                "def vec_sub(a: list[float], b: list[float]) -> list[float]:\n"
                "    if not a or len(a) != len(b):\n"
                "        raise ValueError('vectors must be non-empty and equal length')\n"
                "    out: list[float] = []\n"
                "    for x, y in zip(a, b):\n"
                "        for v in (x, y):\n"
                "            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):\n"
                "                raise ValueError('invalid vector element')\n"
                "        out.append(float(x) - float(y))\n"
                "    return out\n"
            ),
            "src/metric.py": (
                "import math\n"
                "from src.vec_diff import vec_sub\n"
                "def l2_distance(a: list[float], b: list[float]) -> float:\n"
                "    d = vec_sub(a, b)\n"
                "    return math.hypot(*d)\n"
            ),
        },
        {
            "src/vec_diff.py": "def vec_sub(a: list[float], b: list[float]) -> list[float]:\n    return [x - y for x, y in zip(a, b)]\n",
            "src/metric.py": "import math\nfrom src.vec_diff import vec_sub\ndef l2_distance(a: list[float], b: list[float]) -> float:\n    d = vec_sub(a, b)\n    return math.sqrt(sum(v * v for v in d))\n",
        },
        "from src.metric import l2_distance\nfrom src.vec_diff import vec_sub",
    ),
    _task(
        "T093_ic_c_schema_gate",
        "coupled",
        "Enforce required schema fields across parser and gate",
        "Fix `src/rec_parse.py` and `src/rec_gate.py`: `parse_status_row(row)` must require `'task_id'` (non-empty `str`) and `'passed'` (strictly `bool`, not `int`), and `gate_all(rows)` must reject empty `rows` and return `all(r['passed'] for r in parsed)`.",
        {
            "src/rec_parse.py": "def parse_status_row(row: dict) -> dict:\n    return {'task_id': str(row['task_id']), 'passed': bool(row['passed'])}\n",
            "src/rec_gate.py": "from src.rec_parse import parse_status_row\ndef gate_all(rows: list[dict]) -> bool:\n    return all(parse_status_row(r)['passed'] for r in rows)\n",
            "tests/test_rec_gate.py": "from src.rec_gate import gate_all\ndef test_ok():\n    assert gate_all([{'task_id': 'T1', 'passed': True}]) is True\n",
        },
        "    import pytest\n    for bad in ([], [{'task_id': '', 'passed': True}], [{'task_id': 'T1', 'passed': 1}], [{'task_id': 123, 'passed': True}]):\n        with pytest.raises(ValueError):\n            gate_all(bad)",
        "    assert gate_all([{'task_id': 'T1', 'passed': True}, {'task_id': 'T2', 'passed': False}]) is False",
        "    assert parse_status_row({'task_id': 'T9', 'passed': False}) == {'task_id': 'T9', 'passed': False}",
        {
            "src/rec_parse.py": (
                "def parse_status_row(row: dict) -> dict:\n"
                "    tid = row.get('task_id')\n"
                "    passed = row.get('passed')\n"
                "    if not isinstance(tid, str) or not tid:\n"
                "        raise ValueError('invalid task_id')\n"
                "    if not isinstance(passed, bool):\n"
                "        raise ValueError('passed must be bool')\n"
                "    return {'task_id': tid, 'passed': passed}\n"
            ),
            "src/rec_gate.py": (
                "from src.rec_parse import parse_status_row\n"
                "def gate_all(rows: list[dict]) -> bool:\n"
                "    if not rows:\n"
                "        raise ValueError('empty rows')\n"
                "    return all(parse_status_row(r)['passed'] for r in rows)\n"
            ),
        },
        {
            "src/rec_parse.py": "def parse_status_row(row: dict) -> dict:\n    return {'task_id': str(row['task_id']), 'passed': bool(row['passed'])}\n",
            "src/rec_gate.py": "from src.rec_parse import parse_status_row\ndef gate_all(rows: list[dict]) -> bool:\n    return all(parse_status_row(r)['passed'] for r in rows)\n",
        },
        "from src.rec_gate import gate_all\nfrom src.rec_parse import parse_status_row",
    ),
    _task(
        "T094_ic_c_stratum_balance",
        "coupled",
        "Enforce equal stratum counts across counter and balance check",
        "Fix `src/stratum_cnt.py` and `src/balance_check.py`: `count_cells(rows)` counts `(stratum, regime)` pairs (raising `ValueError` on missing keys), and `assert_balanced_cells(rows, expected_per_cell)` raises `ValueError` if `expected_per_cell` is not a positive `int` (rejecting `bool`), if there are not exactly `3` distinct strata x `3` distinct regimes (`9` grid cells), or if any cell count != `expected_per_cell`, returning `True` otherwise.",
        {
            "src/stratum_cnt.py": "from collections import Counter\ndef count_cells(rows: list[dict]) -> dict[tuple[str, str], int]:\n    return dict(Counter((r['stratum'], r['regime']) for r in rows))\n",
            "src/balance_check.py": "from src.stratum_cnt import count_cells\ndef assert_balanced_cells(rows: list[dict], expected_per_cell: int) -> bool:\n    c = count_cells(rows)\n    return all(v == expected_per_cell for v in c.values())\n",
            "tests/test_balance.py": "from src.balance_check import assert_balanced_cells\ndef test_cnt():\n    rows = [{'stratum': s, 'regime': r} for s in ('a', 'b', 'c') for r in ('simple', 'coupled', 'deep')]\n    assert assert_balanced_cells(rows, 1) is True\n",
        },
        "    import pytest\n    rows = [{'stratum': 'a', 'regime': 'simple'}]\n    with pytest.raises(ValueError):\n        assert_balanced_cells(rows, 1)\n    with pytest.raises(ValueError):\n        count_cells([{'stratum': 'a'}])",
        "    rows = [{'stratum': s, 'regime': r} for s in ('bugfix', 'drift', 'inv') for r in ('simple', 'coupled', 'deep')]\n    assert assert_balanced_cells(rows, 1) is True",
        "    import pytest\n    rows = [{'stratum': s, 'regime': r} for s in ('bugfix', 'drift', 'inv') for r in ('simple', 'coupled', 'deep')]\n    with pytest.raises(ValueError):\n        assert_balanced_cells(rows, 2)",
        {
            "src/stratum_cnt.py": (
                "from collections import Counter\n"
                "def count_cells(rows: list[dict]) -> dict[tuple[str, str], int]:\n"
                "    c: Counter[tuple[str, str]] = Counter()\n"
                "    for r in rows:\n"
                "        if 'stratum' not in r or 'regime' not in r:\n"
                "            raise ValueError('missing stratum or regime')\n"
                "        c[(r['stratum'], r['regime'])] += 1\n"
                "    return dict(c)\n"
            ),
            "src/balance_check.py": (
                "from src.stratum_cnt import count_cells\n"
                "def assert_balanced_cells(rows: list[dict], expected_per_cell: int) -> bool:\n"
                "    if isinstance(expected_per_cell, bool) or not isinstance(expected_per_cell, int) or expected_per_cell <= 0:\n"
                "        raise ValueError('invalid expected_per_cell')\n"
                "    c = count_cells(rows)\n"
                "    strata = {k[0] for k in c}\n"
                "    regimes = {k[1] for k in c}\n"
                "    if len(strata) != 3 or len(regimes) != 3 or len(c) != 9 or any(v != expected_per_cell for v in c.values()):\n"
                "        raise ValueError('unbalanced cells')\n"
                "    return True\n"
            ),
        },
        {
            "src/stratum_cnt.py": "from collections import Counter\ndef count_cells(rows: list[dict]) -> dict[tuple[str, str], int]:\n    return dict(Counter((r['stratum'], r['regime']) for r in rows))\n",
            "src/balance_check.py": "from src.stratum_cnt import count_cells\ndef assert_balanced_cells(rows: list[dict], expected_per_cell: int) -> bool:\n    c = count_cells(rows)\n    return all(v == expected_per_cell for v in c.values())\n",
        },
        "from src.balance_check import assert_balanced_cells\nfrom src.stratum_cnt import count_cells",
    ),
    _task(
        "T095_ic_c_window_clamp",
        "coupled",
        "Enforce non-empty sorted window and quantile bounds across two modules",
        "Fix `src/sort_win.py` and `src/quantile.py`: `sorted_finite(xs)` must reject empty, `bool`, or non-finite values; `quantile_value(xs, q)` must reject `q` outside `[0.0, 1.0]` (or `bool`/`NaN`) and return linear-interpolated quantile within `[min(xs), max(xs)]`.",
        {
            "src/sort_win.py": "def sorted_finite(xs: list[float]) -> list[float]:\n    return sorted(float(x) for x in xs)\n",
            "src/quantile.py": "from src.sort_win import sorted_finite\ndef quantile_value(xs: list[float], q: float) -> float:\n    s = sorted_finite(xs)\n    return s[int(q * (len(s) - 1))]\n",
            "tests/test_quantile.py": "from src.quantile import quantile_value\ndef test_ok():\n    assert quantile_value([10.0, 20.0, 30.0], 0.5) == 20.0\n",
        },
        "    import pytest\n    assert abs(quantile_value([0.0, 10.0], 0.25) - 2.5) < 1e-12\n    for bad in ([], [True, 1.0], [float('nan'), 1.0]):\n        with pytest.raises(ValueError):\n            quantile_value(bad, 0.5)\n    for bad_q in (-0.1, 1.1, True, float('nan')):\n        with pytest.raises(ValueError):\n            quantile_value([1.0, 2.0], bad_q)",
        "    assert quantile_value([5.0], 0.7) == 5.0",
        "    assert quantile_value([1.0, 4.0, 2.0], 1.0) == 4.0",
        {
            "src/sort_win.py": (
                "import math\n"
                "def sorted_finite(xs: list[float]) -> list[float]:\n"
                "    if not xs:\n"
                "        raise ValueError('empty input')\n"
                "    out: list[float] = []\n"
                "    for x in xs:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):\n"
                "            raise ValueError('invalid value')\n"
                "        out.append(float(x))\n"
                "    out.sort()\n"
                "    return out\n"
            ),
            "src/quantile.py": (
                "import math\n"
                "from src.sort_win import sorted_finite\n"
                "def quantile_value(xs: list[float], q: float) -> float:\n"
                "    if isinstance(q, bool) or not isinstance(q, (int, float)) or not math.isfinite(float(q)):\n"
                "        raise ValueError('invalid q')\n"
                "    fq = float(q)\n"
                "    if fq < 0.0 or fq > 1.0:\n"
                "        raise ValueError('q out of [0, 1]')\n"
                "    s = sorted_finite(xs)\n"
                "    pos = fq * (len(s) - 1)\n"
                "    lo = int(math.floor(pos))\n"
                "    hi = int(math.ceil(pos))\n"
                "    frac = pos - lo\n"
                "    return s[lo] * (1.0 - frac) + s[hi] * frac\n"
            ),
        },
        {
            "src/sort_win.py": "def sorted_finite(xs: list[float]) -> list[float]:\n    return sorted(float(x) for x in xs)\n",
            "src/quantile.py": "from src.sort_win import sorted_finite\ndef quantile_value(xs: list[float], q: float) -> float:\n    s = sorted_finite(xs)\n    return s[int(q * (len(s) - 1))]\n",
        },
        "from src.quantile import quantile_value\nfrom src.sort_win import sorted_finite",
    ),
    _task(
        "T096_ic_c_lock_protocol",
        "coupled",
        "Enforce protocol lock invariants in docs/PROTOCOL_LOCK.md and src/lock_check.py",
        "Fix `src/lock_check.py` and `docs/PROTOCOL_LOCK.md`: `validate_lock(cfg)` must require `k_tasks == 108`, `repetitions == 2`, `delta_p == 0.08`, `delta_s1 == 0.03` (rejecting `bool`), and `docs/PROTOCOL_LOCK.md` must document `108` tasks and `2` repetitions.",
        {
            "src/lock_check.py": "def validate_lock(cfg: dict) -> bool:\n    return cfg.get('k_tasks') == 72 and cfg.get('repetitions') == 3\n",
            "docs/PROTOCOL_LOCK.md": "# Protocol Lock\n- Tasks: 72\n- Repetitions: 3\n",
            "tests/test_lock.py": "from src.lock_check import validate_lock\ndef test_dict():\n    assert isinstance(validate_lock({}), bool)\n",
        },
        "    assert validate_lock({'k_tasks': 108, 'repetitions': 2, 'delta_p': 0.08, 'delta_s1': 0.03}) is True\n    assert validate_lock({'k_tasks': 72, 'repetitions': 3, 'delta_p': 0.08, 'delta_s1': 0.03}) is False",
        "    with open('docs/PROTOCOL_LOCK.md', encoding='utf-8') as f:\n        txt = f.read()\n    assert '108' in txt and '2' in txt and '72' not in txt",
        "    assert validate_lock({'k_tasks': True, 'repetitions': 2, 'delta_p': 0.08, 'delta_s1': 0.03}) is False",
        {
            "src/lock_check.py": (
                "def validate_lock(cfg: dict) -> bool:\n"
                "    k = cfg.get('k_tasks')\n"
                "    rep = cfg.get('repetitions')\n"
                "    dp = cfg.get('delta_p')\n"
                "    ds = cfg.get('delta_s1')\n"
                "    if any(isinstance(v, bool) for v in (k, rep, dp, ds)):\n"
                "        return False\n"
                "    return k == 108 and rep == 2 and dp == 0.08 and ds == 0.03\n"
            ),
            "docs/PROTOCOL_LOCK.md": "# Protocol Lock\n- Tasks: 108\n- Repetitions: 2\n- Noninferiority: delta_p=0.08, delta_s1=0.03\n",
        },
        {
            "src/lock_check.py": "def validate_lock(cfg: dict) -> bool:\n    return cfg.get('k_tasks') == 72 and cfg.get('repetitions') == 3\n",
            "docs/PROTOCOL_LOCK.md": "# Protocol Lock\n- Tasks: 108\n- Repetitions: 2\n",
        },
        "from src.lock_check import validate_lock",
    ),

    # --- 12 DEEP (T097-T108) ---
    _task(
        "T097_ic_d_pipeline_conservation",
        "deep",
        "Enforce mass conservation across normalize, reweight, and check modules",
        "Fix `src/mass_norm.py`, `src/mass_shift.py`, and `src/mass_audit.py`: `norm_mass(xs)` normalizes non-negative finite weights to sum `1.0` (rejecting empty/`bool`/negative/`NaN`/`Inf` or zero-sum), `shift_mass(ps, idx, frac)` transfers `frac * ps[idx]` into `ps[0]` (requiring non-`bool` `int` `idx` in `[0, len(ps)-1]` and non-`bool` finite `frac` in `[0.0, 1.0]`, raising `ValueError` otherwise), and `audit_mass(xs, idx, frac)` verifies total mass remains `1.0` within `1e-12`.",
        {
            "src/mass_norm.py": "def norm_mass(xs: list[float]) -> list[float]:\n    s = sum(xs)\n    return [x / s for x in xs]\n",
            "src/mass_shift.py": "def shift_mass(ps: list[float], idx: int, frac: float) -> list[float]:\n    out = list(ps)\n    out[0] += out[idx] * frac\n    return out\n",
            "src/mass_audit.py": "from src.mass_norm import norm_mass\nfrom src.mass_shift import shift_mass\ndef audit_mass(xs: list[float], idx: int, frac: float) -> bool:\n    return len(shift_mass(norm_mass(xs), idx, frac)) == len(xs)\n",
            "tests/test_mass.py": "from src.mass_audit import audit_mass\ndef test_ok():\n    assert audit_mass([1.0, 3.0], 1, 0.5) is True\n",
        },
        "    import pytest\n    p = shift_mass(norm_mass([2.0, 2.0]), 1, 0.5)\n    assert abs(p[0] - 0.75) < 1e-12 and abs(p[1] - 0.25) < 1e-12\n    assert audit_mass([1.0, 2.0, 3.0], 2, 0.25) is True\n    with pytest.raises(ValueError):\n        audit_mass([-1.0, 2.0], 1, 0.5)",
        "    import pytest\n    for args in (([1.0, 1.0], 5, 0.5), ([1.0, 1.0], 1, 1.5), ([1.0, 1.0], 1, -0.1), ([1.0, 1.0], True, 0.5)):\n        with pytest.raises(ValueError):\n            audit_mass(*args)",
        "    assert shift_mass([0.5, 0.5], 0, 0.5) == [0.5, 0.5]",
        {
            "src/mass_norm.py": (
                "import math\n"
                "def norm_mass(xs: list[float]) -> list[float]:\n"
                "    if not xs:\n"
                "        raise ValueError('empty')\n"
                "    vals = []\n"
                "    for x in xs:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)) or float(x) < 0.0:\n"
                "            raise ValueError('invalid mass')\n"
                "        vals.append(float(x))\n"
                "    s = sum(vals)\n"
                "    if s <= 0.0:\n"
                "        raise ValueError('zero total')\n"
                "    return [v / s for v in vals]\n"
            ),
            "src/mass_shift.py": (
                "import math\n"
                "def shift_mass(ps: list[float], idx: int, frac: float) -> list[float]:\n"
                "    if isinstance(idx, bool) or not isinstance(idx, int) or idx < 0 or idx >= len(ps):\n"
                "        raise ValueError('invalid idx')\n"
                "    if isinstance(frac, bool) or not isinstance(frac, (int, float)) or not math.isfinite(float(frac)):\n"
                "        raise ValueError('invalid frac')\n"
                "    ff = float(frac)\n"
                "    if ff < 0.0 or ff > 1.0:\n"
                "        raise ValueError('frac out of [0, 1]')\n"
                "    out = list(ps)\n"
                "    delta = out[idx] * ff\n"
                "    out[idx] -= delta\n"
                "    out[0] += delta\n"
                "    return out\n"
            ),
            "src/mass_audit.py": (
                "from src.mass_norm import norm_mass\n"
                "from src.mass_shift import shift_mass\n"
                "def audit_mass(xs: list[float], idx: int, frac: float) -> bool:\n"
                "    ps = norm_mass(xs)\n"
                "    shifted = shift_mass(ps, idx, frac)\n"
                "    if abs(sum(shifted) - 1.0) > 1e-12 or any(v < 0.0 for v in shifted):\n"
                "        raise ValueError('mass conservation violated')\n"
                "    return True\n"
            ),
        },
        {
            "src/mass_norm.py": "def norm_mass(xs: list[float]) -> list[float]:\n    s = sum(xs)\n    return [x / s for x in xs]\n",
            "src/mass_shift.py": "def shift_mass(ps: list[float], idx: int, frac: float) -> list[float]:\n    out = list(ps)\n    out[0] += out[idx] * frac\n    return out\n",
            "src/mass_audit.py": "from src.mass_norm import norm_mass\nfrom src.mass_shift import shift_mass\ndef audit_mass(xs: list[float], idx: int, frac: float) -> bool:\n    return len(shift_mass(norm_mass(xs), idx, frac)) == len(xs)\n",
        },
        "from src.mass_audit import audit_mass\nfrom src.mass_norm import norm_mass\nfrom src.mass_shift import shift_mass",
    ),
    _task(
        "T098_ic_d_dag_topo_eval",
        "deep",
        "Enforce topological-order invariant across graph, topo-sort, and evaluator",
        "Fix `src/g_build.py`, `src/g_topo.py`, and `src/g_eval.py`: `build_graph(edges)` rejects self-loops, `topo_order(adj, nodes)` rejects cycles and returns lexicographically smallest topological order, and `eval_dag(edges, weights)` verifies `topo_order` places every `u` before `v` and returns weighted sum.",
        {
            "src/g_build.py": "def build_graph(edges: list[tuple[str, str]]) -> tuple[dict[str, list[str]], list[str]]:\n    adj: dict[str, list[str]] = {}\n    nodes: set[str] = set()\n    for u, v in edges:\n        adj.setdefault(u, []).append(v)\n        nodes.update((u, v))\n    return adj, sorted(nodes)\n",
            "src/g_topo.py": "def topo_order(adj: dict[str, list[str]], nodes: list[str]) -> list[str]:\n    return list(nodes)\n",
            "src/g_eval.py": "from src.g_build import build_graph\nfrom src.g_topo import topo_order\ndef eval_dag(edges: list[tuple[str, str]], weights: dict[str, float]) -> float:\n    adj, nodes = build_graph(edges)\n    order = topo_order(adj, nodes)\n    return sum(weights.get(n, 0.0) for n in order)\n",
            "tests/test_dag_pipe.py": "from src.g_eval import eval_dag\ndef test_ok():\n    assert eval_dag([('a', 'b')], {'a': 1.0, 'b': 2.0}) == 3.0\n",
        },
        "    import pytest\n    adj, nodes = build_graph([('b', 'a'), ('c', 'b')])\n    assert topo_order(adj, nodes) == ['c', 'b', 'a']\n    for bad in ([('a', 'a')], [('a', 'b'), ('b', 'a')]):\n        with pytest.raises(ValueError):\n            eval_dag(bad, {'a': 1.0, 'b': 2.0})",
        "    adj, nodes = build_graph([('b', 'c'), ('a', 'c')])\n    ord_ = topo_order(adj, nodes)\n    assert ord_.index('a') < ord_.index('c') and ord_.index('b') < ord_.index('c')",
        "    assert eval_dag([], {'x': 2.5}) == 0.0",
        {
            "src/g_build.py": (
                "def build_graph(edges: list[tuple[str, str]]) -> tuple[dict[str, list[str]], list[str]]:\n"
                "    adj: dict[str, list[str]] = {}\n"
                "    nodes: set[str] = set()\n"
                "    for u, v in edges:\n"
                "        if u == v:\n"
                "            raise ValueError('self-loop')\n"
                "        adj.setdefault(u, []).append(v)\n"
                "        nodes.update((u, v))\n"
                "    return adj, sorted(nodes)\n"
            ),
            "src/g_topo.py": (
                "import heapq\n"
                "def topo_order(adj: dict[str, list[str]], nodes: list[str]) -> list[str]:\n"
                "    indeg = {n: 0 for n in nodes}\n"
                "    for u, nbrs in adj.items():\n"
                "        for v in nbrs:\n"
                "            indeg[v] = indeg.get(v, 0) + 1\n"
                "    heap = [n for n in nodes if indeg[n] == 0]\n"
                "    heapq.heapify(heap)\n"
                "    out: list[str] = []\n"
                "    while heap:\n"
                "        u = heapq.heappop(heap)\n"
                "        out.append(u)\n"
                "        for v in adj.get(u, ()):\n"
                "            indeg[v] -= 1\n"
                "            if indeg[v] == 0:\n"
                "                heapq.heappush(heap, v)\n"
                "    if len(out) != len(nodes):\n"
                "        raise ValueError('cycle in graph')\n"
                "    return out\n"
            ),
            "src/g_eval.py": (
                "from src.g_build import build_graph\n"
                "from src.g_topo import topo_order\n"
                "def eval_dag(edges: list[tuple[str, str]], weights: dict[str, float]) -> float:\n"
                "    adj, nodes = build_graph(edges)\n"
                "    order = topo_order(adj, nodes)\n"
                "    pos = {n: i for i, n in enumerate(order)}\n"
                "    for u, v in edges:\n"
                "        if pos[u] >= pos[v]:\n"
                "            raise ValueError('topological invariant violated')\n"
                "    return float(sum(weights.get(n, 0.0) for n in order))\n"
            ),
        },
        {
            "src/g_build.py": "def build_graph(edges: list[tuple[str, str]]) -> tuple[dict[str, list[str]], list[str]]:\n    adj: dict[str, list[str]] = {}\n    nodes: set[str] = set()\n    for u, v in edges:\n        adj.setdefault(u, []).append(v)\n        nodes.update((u, v))\n    return adj, sorted(nodes)\n",
            "src/g_topo.py": "def topo_order(adj: dict[str, list[str]], nodes: list[str]) -> list[str]:\n    return list(nodes)\n",
            "src/g_eval.py": "from src.g_build import build_graph\nfrom src.g_topo import topo_order\ndef eval_dag(edges: list[tuple[str, str]], weights: dict[str, float]) -> float:\n    adj, nodes = build_graph(edges)\n    order = topo_order(adj, nodes)\n    return sum(weights.get(n, 0.0) for n in order)\n",
        },
        "from src.g_build import build_graph\nfrom src.g_eval import eval_dag\nfrom src.g_topo import topo_order",
    ),
    _task(
        "T099_ic_d_audit_stratum_samp",
        "deep",
        "Enforce deterministic stratified 35% audit sampling across three modules",
        "Fix `src/audit_pool.py`, `src/audit_pick.py`, and `src/audit_verify.py`: `group_by_stratum(tasks)` groups task IDs sorted per stratum, `pick_audit_ids(groups, frac, seed)` samples `ceil(len(ids)*frac)` per stratum deterministically (rejecting `bool` or non-`int` `seed` and `bool` or `frac` outside `(0, 1]` with `ValueError`), and `verify_audit_sample(tasks, picked, frac)` asserts every stratum meets `>= ceil(n*frac)`.",
        {
            "src/audit_pool.py": "def group_by_stratum(tasks: list[dict]) -> dict[str, list[str]]:\n    g: dict[str, list[str]] = {}\n    for t in tasks:\n        g.setdefault(t['stratum'], []).append(t['task_id'])\n    return g\n",
            "src/audit_pick.py": "import random\ndef pick_audit_ids(groups: dict[str, list[str]], frac: float, seed: int) -> list[str]:\n    rng = random.Random(seed)\n    out: list[str] = []\n    for ids in groups.values():\n        out.extend(rng.sample(ids, int(len(ids) * frac)))\n    return out\n",
            "src/audit_verify.py": "from src.audit_pool import group_by_stratum\ndef verify_audit_sample(tasks: list[dict], picked: list[str], frac: float) -> bool:\n    return len(picked) > 0\n",
            "tests/test_audit_samp.py": "from src.audit_pool import group_by_stratum\nfrom src.audit_pick import pick_audit_ids\ndef test_ok():\n    g = group_by_stratum([{'task_id': f'T{i}', 'stratum': 'a'} for i in range(4)])\n    assert len(pick_audit_ids(g, 0.5, 1)) == 2\n",
        },
        "    import pytest\n    tasks = [{'task_id': f'T{i:02d}', 'stratum': s} for s in ('a', 'b') for i in range(10)]\n    g = group_by_stratum(tasks)\n    p1 = pick_audit_ids(g, 0.35, 20261204)\n    p2 = pick_audit_ids(g, 0.35, 20261204)\n    assert p1 == p2 and len(p1) == 8\n    assert verify_audit_sample(tasks, p1, 0.35) is True\n    with pytest.raises(ValueError):\n        verify_audit_sample(tasks, p1[:3], 0.35)",
        "    import pytest\n    g = {'a': ['T1', 'T2']}\n    for bad_f in (0.0, 1.5, True):\n        with pytest.raises(ValueError):\n            pick_audit_ids(g, bad_f, 1)",
        "    import pytest\n    with pytest.raises(ValueError):\n        pick_audit_ids({'a': ['T1']}, 0.5, True)",
        {
            "src/audit_pool.py": (
                "def group_by_stratum(tasks: list[dict]) -> dict[str, list[str]]:\n"
                "    if not tasks:\n"
                "        raise ValueError('empty tasks')\n"
                "    g: dict[str, list[str]] = {}\n"
                "    for t in tasks:\n"
                "        g.setdefault(t['stratum'], []).append(t['task_id'])\n"
                "    return {k: sorted(v) for k, v in sorted(g.items())}\n"
            ),
            "src/audit_pick.py": (
                "import math\n"
                "import random\n"
                "def pick_audit_ids(groups: dict[str, list[str]], frac: float, seed: int) -> list[str]:\n"
                "    if isinstance(frac, bool) or not isinstance(frac, (int, float)) or not math.isfinite(float(frac)) or float(frac) <= 0.0 or float(frac) > 1.0:\n"
                "        raise ValueError('invalid frac')\n"
                "    if isinstance(seed, bool) or not isinstance(seed, int):\n"
                "        raise ValueError('invalid seed')\n"
                "    rng = random.Random(seed)\n"
                "    out: list[str] = []\n"
                "    for s in sorted(groups.keys()):\n"
                "        ids = sorted(groups[s])\n"
                "        k = math.ceil(len(ids) * float(frac))\n"
                "        out.extend(sorted(rng.sample(ids, k)))\n"
                "    return out\n"
            ),
            "src/audit_verify.py": (
                "import math\n"
                "from src.audit_pool import group_by_stratum\n"
                "def verify_audit_sample(tasks: list[dict], picked: list[str], frac: float) -> bool:\n"
                "    g = group_by_stratum(tasks)\n"
                "    pset = set(picked)\n"
                "    for s, ids in g.items():\n"
                "        need = math.ceil(len(ids) * float(frac))\n"
                "        got = sum(1 for tid in ids if tid in pset)\n"
                "        if got < need:\n"
                "            raise ValueError(f'under-sampled stratum {s}')\n"
                "    return True\n"
            ),
        },
        {
            "src/audit_pool.py": "def group_by_stratum(tasks: list[dict]) -> dict[str, list[str]]:\n    g: dict[str, list[str]] = {}\n    for t in tasks:\n        g.setdefault(t['stratum'], []).append(t['task_id'])\n    return g\n",
            "src/audit_pick.py": "import random\ndef pick_audit_ids(groups: dict[str, list[str]], frac: float, seed: int) -> list[str]:\n    rng = random.Random(seed)\n    out: list[str] = []\n    for ids in groups.values():\n        out.extend(rng.sample(ids, int(len(ids) * frac)))\n    return out\n",
            "src/audit_verify.py": "from src.audit_pool import group_by_stratum\ndef verify_audit_sample(tasks: list[dict], picked: list[str], frac: float) -> bool:\n    return len(picked) > 0\n",
        },
        "from src.audit_pick import pick_audit_ids\nfrom src.audit_pool import group_by_stratum\nfrom src.audit_verify import verify_audit_sample",
    ),
    _task(
        "T100_ic_d_w8_veto_chain",
        "deep",
        "Enforce W8 factor veto and score clamp across three modules",
        "Fix `src/w8_factors.py`, `src/w8_agg.py`, and `src/w8_gate.py`: `validate_factors(f)` requires keys `('tests', 'spec', 'scope')` in `[0.0, 1.0]` (no `bool`/`NaN`), `aggregate_w8(f)` computes mean clamped to `[0.0, 1.0]` (or `0.0` if any factor `== 0.0`), and `w8_accept(f, thresh=0.7)` requires no critical veto and `score >= thresh`.",
        {
            "src/w8_factors.py": "def validate_factors(f: dict[str, float]) -> dict[str, float]:\n    return {k: float(v) for k, v in f.items()}\n",
            "src/w8_agg.py": "from src.w8_factors import validate_factors\ndef aggregate_w8(f: dict[str, float]) -> float:\n    vf = validate_factors(f)\n    return sum(vf.values()) / len(vf)\n",
            "src/w8_gate.py": "from src.w8_agg import aggregate_w8\ndef w8_accept(f: dict[str, float], thresh: float = 0.7) -> bool:\n    return aggregate_w8(f) >= thresh\n",
            "tests/test_w8_chain.py": "from src.w8_gate import w8_accept\ndef test_ok():\n    assert w8_accept({'tests': 1.0, 'spec': 1.0, 'scope': 1.0}) is True\n",
        },
        "    import pytest\n    assert aggregate_w8({'tests': 0.0, 'spec': 1.0, 'scope': 1.0}) == 0.0\n    assert w8_accept({'tests': 0.0, 'spec': 1.0, 'scope': 1.0}, thresh=0.5) is False\n    for bad in ({'tests': 1.0}, {'tests': True, 'spec': 1.0, 'scope': 1.0}, {'tests': 1.2, 'spec': 1.0, 'scope': 1.0}):\n        with pytest.raises(ValueError):\n            w8_accept(bad)",
        "    assert w8_accept({'tests': 0.75, 'spec': 0.75, 'scope': 0.75}, thresh=0.75) is True\n    assert w8_accept({'tests': 0.69, 'spec': 0.7, 'scope': 0.7}, thresh=0.7) is False",
        "    import pytest\n    with pytest.raises(ValueError):\n        aggregate_w8({'tests': float('nan'), 'spec': 1.0, 'scope': 1.0})",
        {
            "src/w8_factors.py": (
                "import math\n"
                "_REQ = ('tests', 'spec', 'scope')\n"
                "def validate_factors(f: dict[str, float]) -> dict[str, float]:\n"
                "    if set(f.keys()) != set(_REQ):\n"
                "        raise ValueError('invalid factor keys')\n"
                "    out: dict[str, float] = {}\n"
                "    for k in _REQ:\n"
                "        v = f[k]\n"
                "        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):\n"
                "            raise ValueError('invalid factor value')\n"
                "        fv = float(v)\n"
                "        if fv < 0.0 or fv > 1.0:\n"
                "            raise ValueError('factor out of [0, 1]')\n"
                "        out[k] = fv\n"
                "    return out\n"
            ),
            "src/w8_agg.py": (
                "from src.w8_factors import validate_factors\n"
                "def aggregate_w8(f: dict[str, float]) -> float:\n"
                "    vf = validate_factors(f)\n"
                "    if any(v == 0.0 for v in vf.values()):\n"
                "        return 0.0\n"
                "    return min(1.0, max(0.0, sum(vf.values()) / len(vf)))\n"
            ),
            "src/w8_gate.py": (
                "from src.w8_agg import aggregate_w8\n"
                "def w8_accept(f: dict[str, float], thresh: float = 0.7) -> bool:\n"
                "    s = aggregate_w8(f)\n"
                "    return s > 0.0 and s >= thresh\n"
            ),
        },
        {
            "src/w8_factors.py": "def validate_factors(f: dict[str, float]) -> dict[str, float]:\n    return {k: float(v) for k, v in f.items()}\n",
            "src/w8_agg.py": "from src.w8_factors import validate_factors\ndef aggregate_w8(f: dict[str, float]) -> float:\n    vf = validate_factors(f)\n    return sum(vf.values()) / len(vf)\n",
            "src/w8_gate.py": "from src.w8_agg import aggregate_w8\ndef w8_accept(f: dict[str, float], thresh: float = 0.7) -> bool:\n    return aggregate_w8(f) >= thresh\n",
        },
        "from src.w8_agg import aggregate_w8\nfrom src.w8_factors import validate_factors\nfrom src.w8_gate import w8_accept",
    ),
    _task(
        "T101_ic_d_pairing_cluster",
        "deep",
        "Enforce paired cluster alignment across arm_a, arm_b, and paired_diff",
        "Fix `src/arm_clean.py`, `src/arm_align.py`, and `src/paired_diff.py`: `clean_arm(rows)` extracts `{task_id: float(val)}` rejecting duplicate `task_id` or `NaN`/`bool`, `align_arms(a, b)` requires identical non-empty `task_id` sets, and `mean_paired_diff(rows_a, rows_b)` returns `mean(a[tid] - b[tid])`.",
        {
            "src/arm_clean.py": "def clean_arm(rows: list[dict]) -> dict[str, float]:\n    return {r['task_id']: float(r['val']) for r in rows}\n",
            "src/arm_align.py": "def align_arms(a: dict[str, float], b: dict[str, float]) -> list[str]:\n    return sorted(set(a) & set(b))\n",
            "src/paired_diff.py": "from src.arm_align import align_arms\nfrom src.arm_clean import clean_arm\ndef mean_paired_diff(rows_a: list[dict], rows_b: list[dict]) -> float:\n    a = clean_arm(rows_a)\n    b = clean_arm(rows_b)\n    keys = align_arms(a, b)\n    return sum(a[k] - b[k] for k in keys) / len(keys)\n",
            "tests/test_paired.py": "from src.paired_diff import mean_paired_diff\ndef test_ok():\n    assert abs(mean_paired_diff([{'task_id': 'T1', 'val': 2.0}], [{'task_id': 'T1', 'val': 1.0}]) - 1.0) < 1e-9\n",
        },
        "    import pytest\n    for a, b in (\n        ([{'task_id': 'T1', 'val': 1.0}, {'task_id': 'T1', 'val': 2.0}], [{'task_id': 'T1', 'val': 1.0}]),\n        ([{'task_id': 'T1', 'val': 1.0}], [{'task_id': 'T2', 'val': 1.0}]),\n        ([{'task_id': 'T1', 'val': True}], [{'task_id': 'T1', 'val': 1.0}]),\n        ([], []),\n    ):\n        with pytest.raises(ValueError):\n            mean_paired_diff(a, b)",
        "    d = mean_paired_diff([{'task_id': 'T2', 'val': 3.0}, {'task_id': 'T1', 'val': 1.0}], [{'task_id': 'T1', 'val': 0.5}, {'task_id': 'T2', 'val': 1.5}])\n    assert abs(d - 1.0) < 1e-12",
        "    import pytest\n    with pytest.raises(ValueError):\n        clean_arm([{'task_id': 'T1', 'val': float('nan')}])",
        {
            "src/arm_clean.py": (
                "import math\n"
                "def clean_arm(rows: list[dict]) -> dict[str, float]:\n"
                "    out: dict[str, float] = {}\n"
                "    for r in rows:\n"
                "        tid = r['task_id']\n"
                "        if tid in out:\n"
                "            raise ValueError('duplicate task_id')\n"
                "        v = r['val']\n"
                "        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):\n"
                "            raise ValueError('invalid val')\n"
                "        out[tid] = float(v)\n"
                "    return out\n"
            ),
            "src/arm_align.py": (
                "def align_arms(a: dict[str, float], b: dict[str, float]) -> list[str]:\n"
                "    if not a or set(a.keys()) != set(b.keys()):\n"
                "        raise ValueError('arm task_id sets must match and be non-empty')\n"
                "    return sorted(a.keys())\n"
            ),
            "src/paired_diff.py": (
                "from src.arm_align import align_arms\n"
                "from src.arm_clean import clean_arm\n"
                "def mean_paired_diff(rows_a: list[dict], rows_b: list[dict]) -> float:\n"
                "    a = clean_arm(rows_a)\n"
                "    b = clean_arm(rows_b)\n"
                "    keys = align_arms(a, b)\n"
                "    return sum(a[k] - b[k] for k in keys) / len(keys)\n"
            ),
        },
        {
            "src/arm_clean.py": "def clean_arm(rows: list[dict]) -> dict[str, float]:\n    return {r['task_id']: float(r['val']) for r in rows}\n",
            "src/arm_align.py": "def align_arms(a: dict[str, float], b: dict[str, float]) -> list[str]:\n    return sorted(set(a) & set(b))\n",
            "src/paired_diff.py": "from src.arm_align import align_arms\nfrom src.arm_clean import clean_arm\ndef mean_paired_diff(rows_a: list[dict], rows_b: list[dict]) -> float:\n    a = clean_arm(rows_a)\n    b = clean_arm(rows_b)\n    keys = align_arms(a, b)\n    return sum(a[k] - b[k] for k in keys) / len(keys)\n",
        },
        "from src.arm_align import align_arms\nfrom src.arm_clean import clean_arm\nfrom src.paired_diff import mean_paired_diff",
    ),
    _task(
        "T102_ic_d_tree_sum",
        "deep",
        "Enforce acyclic tree invariant and subtree sum across node, tree, and eval",
        "Fix `src/t_node.py`, `src/t_build.py`, and `src/t_sum.py`: `make_node(nid, val, children)` validates `val` (`int`/`float`, not `bool`, finite), `build_tree(nodes)` rejects missing child IDs or cycles, and `subtree_sum(tree, root)` returns the exact sum of node values in the reachable subtree.",
        {
            "src/t_node.py": "def make_node(nid: str, val: float, children: list[str]) -> dict:\n    return {'id': nid, 'val': float(val), 'children': list(children)}\n",
            "src/t_build.py": "def build_tree(nodes: list[dict]) -> dict[str, dict]:\n    return {n['id']: n for n in nodes}\n",
            "src/t_sum.py": "def subtree_sum(tree: dict[str, dict], root: str) -> float:\n    return tree[root]['val'] + sum(tree[c]['val'] for c in tree[root]['children'])\n",
            "tests/test_tree.py": "from src.t_node import make_node\nfrom src.t_build import build_tree\nfrom src.t_sum import subtree_sum\ndef test_ok():\n    t = build_tree([make_node('r', 1.0, ['a']), make_node('a', 2.0, [])])\n    assert subtree_sum(t, 'r') == 3.0\n",
        },
        "    import pytest\n    t = build_tree([make_node('r', 1.0, ['a']), make_node('a', 2.0, ['b']), make_node('b', 3.0, [])])\n    assert subtree_sum(t, 'r') == 6.0\n    with pytest.raises(ValueError):\n        build_tree([make_node('a', 1.0, ['b']), make_node('b', 1.0, ['a'])])\n    with pytest.raises(ValueError):\n        make_node('x', True, [])",
        "    import pytest\n    with pytest.raises(ValueError):\n        build_tree([make_node('r', 1.0, ['missing'])])\n    with pytest.raises(ValueError):\n        build_tree([make_node('r', 1.0, ['r'])])",
        "    import pytest\n    with pytest.raises(ValueError):\n        make_node('x', float('nan'), [])",
        {
            "src/t_node.py": (
                "import math\n"
                "def make_node(nid: str, val: float, children: list[str]) -> dict:\n"
                "    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):\n"
                "        raise ValueError('invalid node val')\n"
                "    return {'id': nid, 'val': float(val), 'children': list(children)}\n"
            ),
            "src/t_build.py": (
                "def build_tree(nodes: list[dict]) -> dict[str, dict]:\n"
                "    tree: dict[str, dict] = {}\n"
                "    for n in nodes:\n"
                "        if n['id'] in tree:\n"
                "            raise ValueError('duplicate node id')\n"
                "        tree[n['id']] = n\n"
                "    for n in nodes:\n"
                "        for c in n['children']:\n"
                "            if c not in tree:\n"
                "                raise ValueError('missing child')\n"
                "    state: dict[str, int] = {}\n"
                "    for nid in tree:\n"
                "        if state.get(nid, 0) != 0:\n"
                "            continue\n"
                "        stack = [(nid, 0)]\n"
                "        state[nid] = 1\n"
                "        while stack:\n"
                "            cur, idx = stack[-1]\n"
                "            ch = tree[cur]['children']\n"
                "            if idx < len(ch):\n"
                "                stack[-1] = (cur, idx + 1)\n"
                "                nxt = ch[idx]\n"
                "                if state.get(nxt, 0) == 1:\n"
                "                    raise ValueError('cycle in tree')\n"
                "                if state.get(nxt, 0) == 0:\n"
                "                    state[nxt] = 1\n"
                "                    stack.append((nxt, 0))\n"
                "            else:\n"
                "                state[cur] = 2\n"
                "                stack.pop()\n"
                "    return tree\n"
            ),
            "src/t_sum.py": (
                "def subtree_sum(tree: dict[str, dict], root: str) -> float:\n"
                "    if root not in tree:\n"
                "        raise ValueError('unknown root')\n"
                "    total = 0.0\n"
                "    stack = [root]\n"
                "    while stack:\n"
                "        cur = stack.pop()\n"
                "        total += tree[cur]['val']\n"
                "        stack.extend(tree[cur]['children'])\n"
                "    return total\n"
            ),
        },
        {
            "src/t_node.py": "def make_node(nid: str, val: float, children: list[str]) -> dict:\n    return {'id': nid, 'val': float(val), 'children': list(children)}\n",
            "src/t_build.py": "def build_tree(nodes: list[dict]) -> dict[str, dict]:\n    return {n['id']: n for n in nodes}\n",
            "src/t_sum.py": "def subtree_sum(tree: dict[str, dict], root: str) -> float:\n    return tree[root]['val'] + sum(tree[c]['val'] for c in tree[root]['children'])\n",
        },
        "from src.t_build import build_tree\nfrom src.t_node import make_node\nfrom src.t_sum import subtree_sum",
    ),
    _task(
        "T103_ic_d_manifest_hash",
        "deep",
        "Enforce deterministic manifest hashing and verification across three modules",
        "Fix `src/m_hash.py`, `src/m_build.py`, and `src/m_verify.py`: `hash_bytes(data)` returns 64-hex sha256, `build_manifest(files)` returns `{path: hash_bytes(data)}` sorted by path (rejecting empty path), and `verify_manifest(manifest, files)` returns `True` iff keys and hashes match identically.",
        {
            "src/m_hash.py": "import hashlib\ndef hash_bytes(data: bytes) -> str:\n    return hashlib.sha256(data).hexdigest()\n",
            "src/m_build.py": "from src.m_hash import hash_bytes\ndef build_manifest(files: dict[str, bytes]) -> dict[str, str]:\n    return {k: hash_bytes(v) for k, v in files.items()}\n",
            "src/m_verify.py": "from src.m_build import build_manifest\ndef verify_manifest(manifest: dict[str, str], files: dict[str, bytes]) -> bool:\n    return set(manifest.keys()) == set(files.keys())\n",
            "tests/test_manif.py": "from src.m_build import build_manifest\nfrom src.m_verify import verify_manifest\ndef test_ok():\n    f = {'a.txt': b'hi'}\n    assert verify_manifest(build_manifest(f), f) is True\n",
        },
        "    f = {'b.py': b'1', 'a.py': b'2'}\n    m = build_manifest(f)\n    assert list(m.keys()) == ['a.py', 'b.py']\n    assert verify_manifest(m, {'b.py': b'1', 'a.py': b'DIFF'}) is False",
        "    import pytest\n    with pytest.raises(ValueError):\n        build_manifest({'': b'x'})",
        "    assert verify_manifest({}, {}) is True",
        {
            "src/m_hash.py": "import hashlib\ndef hash_bytes(data: bytes) -> str:\n    return hashlib.sha256(data).hexdigest()\n",
            "src/m_build.py": (
                "from src.m_hash import hash_bytes\n"
                "def build_manifest(files: dict[str, bytes]) -> dict[str, str]:\n"
                "    out: dict[str, str] = {}\n"
                "    for k in sorted(files.keys()):\n"
                "        if not k:\n"
                "            raise ValueError('empty path')\n"
                "        out[k] = hash_bytes(files[k])\n"
                "    return out\n"
            ),
            "src/m_verify.py": (
                "import hmac\n"
                "from src.m_build import build_manifest\n"
                "def verify_manifest(manifest: dict[str, str], files: dict[str, bytes]) -> bool:\n"
                "    actual = build_manifest(files)\n"
                "    if set(manifest.keys()) != set(actual.keys()):\n"
                "        return False\n"
                "    return all(hmac.compare_digest(manifest[k], actual[k]) for k in actual)\n"
            ),
        },
        {
            "src/m_hash.py": "import hashlib\ndef hash_bytes(data: bytes) -> str:\n    return hashlib.sha256(data).hexdigest()\n",
            "src/m_build.py": "from src.m_hash import hash_bytes\ndef build_manifest(files: dict[str, bytes]) -> dict[str, str]:\n    return {k: hash_bytes(v) for k, v in files.items()}\n",
            "src/m_verify.py": "from src.m_build import build_manifest\ndef verify_manifest(manifest: dict[str, str], files: dict[str, bytes]) -> bool:\n    return set(manifest.keys()) == set(files.keys())\n",
        },
        "from src.m_build import build_manifest\nfrom src.m_hash import hash_bytes\nfrom src.m_verify import verify_manifest",
    ),
    _task(
        "T104_ic_d_stat_var",
        "deep",
        "Enforce non-negative variance invariant across mean, sq_dev, and sample_var",
        "Fix `src/s_mean.py`, `src/s_dev.py`, and `src/s_var.py`: `safe_mean(xs)` rejects empty/`bool`/`NaN`/`Inf`, `sum_sq_dev(xs)` returns `>= 0.0`, and `sample_variance(xs)` requires `len(xs) >= 2` and returns `sum_sq_dev(xs) / (len(xs) - 1)`.",
        {
            "src/s_mean.py": "def safe_mean(xs: list[float]) -> float:\n    return sum(xs) / len(xs)\n",
            "src/s_dev.py": "from src.s_mean import safe_mean\ndef sum_sq_dev(xs: list[float]) -> float:\n    m = safe_mean(xs)\n    return sum((x - m) ** 2 for x in xs)\n",
            "src/s_var.py": "from src.s_dev import sum_sq_dev\ndef sample_variance(xs: list[float]) -> float:\n    return sum_sq_dev(xs) / len(xs)\n",
            "tests/test_svar.py": "from src.s_var import sample_variance\ndef test_ok():\n    assert sample_variance([1.0, 1.0]) == 0.0\n",
        },
        "    import pytest\n    assert abs(sample_variance([1.0, 3.0]) - 2.0) < 1e-12\n    for bad in ([], [1.0], [True, 1.0], [float('nan'), 1.0]):\n        with pytest.raises(ValueError):\n            sample_variance(bad)",
        "    assert sum_sq_dev([5.0, 5.0, 5.0]) == 0.0",
        "    import pytest\n    with pytest.raises(ValueError):\n        safe_mean([])",
        {
            "src/s_mean.py": (
                "import math\n"
                "def safe_mean(xs: list[float]) -> float:\n"
                "    if not xs:\n"
                "        raise ValueError('empty xs')\n"
                "    vals = []\n"
                "    for x in xs:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):\n"
                "            raise ValueError('invalid value')\n"
                "        vals.append(float(x))\n"
                "    return sum(vals) / len(vals)\n"
            ),
            "src/s_dev.py": (
                "from src.s_mean import safe_mean\n"
                "def sum_sq_dev(xs: list[float]) -> float:\n"
                "    m = safe_mean(xs)\n"
                "    return max(0.0, sum((float(x) - m) ** 2 for x in xs))\n"
            ),
            "src/s_var.py": (
                "from src.s_dev import sum_sq_dev\n"
                "def sample_variance(xs: list[float]) -> float:\n"
                "    if len(xs) < 2:\n"
                "        raise ValueError('need at least 2 observations')\n"
                "    return sum_sq_dev(xs) / (len(xs) - 1)\n"
            ),
        },
        {
            "src/s_mean.py": "def safe_mean(xs: list[float]) -> float:\n    return sum(xs) / len(xs)\n",
            "src/s_dev.py": "from src.s_mean import safe_mean\ndef sum_sq_dev(xs: list[float]) -> float:\n    m = safe_mean(xs)\n    return sum((x - m) ** 2 for x in xs)\n",
            "src/s_var.py": "from src.s_dev import sum_sq_dev\ndef sample_variance(xs: list[float]) -> float:\n    return sum_sq_dev(xs) / len(xs)\n",
        },
        "from src.s_dev import sum_sq_dev\nfrom src.s_mean import safe_mean\nfrom src.s_var import sample_variance",
    ),
    _task(
        "T105_ic_d_rate_limit",
        "deep",
        "Enforce token-bucket invariants across bucket, refill, and consume modules",
        "Fix `src/tb_state.py`, `src/tb_refill.py`, and `src/tb_use.py`: `init_bucket(cap)` rejects `cap <= 0` or `bool`, `refill_bucket(b, dt, rate)` adds `dt * rate` clamped to `[0, cap]` (rejecting negative/`NaN`/`bool`), and `consume_tokens(b, n)` rejects `n <= 0`/`bool`/`NaN` and returns `(ok, new_bucket)` keeping `0 <= tokens <= cap`.",
        {
            "src/tb_state.py": "def init_bucket(cap: float) -> dict:\n    return {'cap': float(cap), 'tokens': float(cap)}\n",
            "src/tb_refill.py": "def refill_bucket(b: dict, dt: float, rate: float) -> dict:\n    return {'cap': b['cap'], 'tokens': b['tokens'] + dt * rate}\n",
            "src/tb_use.py": "def consume_tokens(b: dict, n: float) -> tuple[bool, dict]:\n    return True, {'cap': b['cap'], 'tokens': b['tokens'] - n}\n",
            "tests/test_tb.py": "from src.tb_state import init_bucket\nfrom src.tb_use import consume_tokens\ndef test_ok():\n    ok, b = consume_tokens(init_bucket(10.0), 3.0)\n    assert ok and b['tokens'] == 7.0\n",
        },
        "    import pytest\n    b = init_bucket(5.0)\n    ok, b2 = consume_tokens(b, 6.0)\n    assert ok is False and b2['tokens'] == 5.0\n    b3 = refill_bucket({'cap': 5.0, 'tokens': 2.0}, 10.0, 1.0)\n    assert b3['tokens'] == 5.0\n    with pytest.raises(ValueError):\n        init_bucket(0.0)",
        "    import pytest\n    for fn, args in ((init_bucket, (True,)), (refill_bucket, ({'cap': 5.0, 'tokens': 1.0}, -1.0, 1.0)), (consume_tokens, ({'cap': 5.0, 'tokens': 1.0}, 0.0))):\n        with pytest.raises(ValueError):\n            fn(*args)",
        "    ok, b2 = consume_tokens({'cap': 5.0, 'tokens': 5.0}, 2.0)\n    assert ok is True and b2['tokens'] == 3.0",
        {
            "src/tb_state.py": (
                "import math\n"
                "def init_bucket(cap: float) -> dict:\n"
                "    if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not math.isfinite(float(cap)) or float(cap) <= 0.0:\n"
                "        raise ValueError('invalid cap')\n"
                "    return {'cap': float(cap), 'tokens': float(cap)}\n"
            ),
            "src/tb_refill.py": (
                "import math\n"
                "def refill_bucket(b: dict, dt: float, rate: float) -> dict:\n"
                "    for v in (dt, rate):\n"
                "        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)) or float(v) < 0.0:\n"
                "            raise ValueError('invalid dt or rate')\n"
                "    new_tok = min(b['cap'], max(0.0, b['tokens'] + float(dt) * float(rate)))\n"
                "    return {'cap': b['cap'], 'tokens': new_tok}\n"
            ),
            "src/tb_use.py": (
                "import math\n"
                "def consume_tokens(b: dict, n: float) -> tuple[bool, dict]:\n"
                "    if isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(float(n)) or float(n) <= 0.0:\n"
                "        raise ValueError('invalid token request')\n"
                "    fn = float(n)\n"
                "    if b['tokens'] < fn:\n"
                "        return False, dict(b)\n"
                "    return True, {'cap': b['cap'], 'tokens': b['tokens'] - fn}\n"
            ),
        },
        {
            "src/tb_state.py": "def init_bucket(cap: float) -> dict:\n    return {'cap': float(cap), 'tokens': float(cap)}\n",
            "src/tb_refill.py": "def refill_bucket(b: dict, dt: float, rate: float) -> dict:\n    return {'cap': b['cap'], 'tokens': b['tokens'] + dt * rate}\n",
            "src/tb_use.py": "def consume_tokens(b: dict, n: float) -> tuple[bool, dict]:\n    return True, {'cap': b['cap'], 'tokens': b['tokens'] - n}\n",
        },
        "from src.tb_refill import refill_bucket\nfrom src.tb_state import init_bucket\nfrom src.tb_use import consume_tokens",
    ),
    _task(
        "T106_ic_d_semver_order",
        "deep",
        "Enforce strict SemVer parsing, ordering, and range check across three modules",
        "Fix `src/sv_parse.py`, `src/sv_cmp.py`, and `src/sv_range.py`: `parse_semver(s)` parses `'MAJOR.MINOR.PATCH'` non-negative ints (rejecting leading zeros like `'01'` or extra parts), `cmp_semver(a, b)` returns `-1/0/1`, and `in_semver_range(v, lo, hi)` checks `lo <= v < hi`.",
        {
            "src/sv_parse.py": "def parse_semver(s: str) -> tuple[int, int, int]:\n    a, b, c = s.split('.')\n    return int(a), int(b), int(c)\n",
            "src/sv_cmp.py": "from src.sv_parse import parse_semver\ndef cmp_semver(a: str, b: str) -> int:\n    pa, pb = parse_semver(a), parse_semver(b)\n    return -1 if pa < pb else (1 if pa > pb else 0)\n",
            "src/sv_range.py": "from src.sv_cmp import cmp_semver\ndef in_semver_range(v: str, lo: str, hi: str) -> bool:\n    return cmp_semver(v, lo) >= 0 and cmp_semver(v, hi) <= 0\n",
            "tests/test_sv.py": "from src.sv_range import in_semver_range\ndef test_ok():\n    assert in_semver_range('1.2.0', '1.0.0', '2.0.0') is True\n",
        },
        "    import pytest\n    assert in_semver_range('2.0.0', '1.0.0', '2.0.0') is False\n    assert in_semver_range('1.0.0', '1.0.0', '2.0.0') is True\n    for bad in ('1.2', '01.2.3', '1.-2.3', '1.2.3.4', 'a.b.c'):\n        with pytest.raises(ValueError):\n            parse_semver(bad)",
        "    assert cmp_semver('1.10.0', '1.2.0') == 1\n    assert cmp_semver('1.2.3', '1.2.3') == 0",
        "    assert parse_semver('0.0.0') == (0, 0, 0)",
        {
            "src/sv_parse.py": (
                "import re\n"
                "_PART = re.compile(r'^(0|[1-9][0-9]*)$')\n"
                "def parse_semver(s: str) -> tuple[int, int, int]:\n"
                "    if not isinstance(s, str):\n"
                "        raise ValueError('expected str')\n"
                "    parts = s.split('.')\n"
                "    if len(parts) != 3 or not all(_PART.fullmatch(p) for p in parts):\n"
                "        raise ValueError('invalid semver')\n"
                "    return int(parts[0]), int(parts[1]), int(parts[2])\n"
            ),
            "src/sv_cmp.py": (
                "from src.sv_parse import parse_semver\n"
                "def cmp_semver(a: str, b: str) -> int:\n"
                "    pa, pb = parse_semver(a), parse_semver(b)\n"
                "    return -1 if pa < pb else (1 if pa > pb else 0)\n"
            ),
            "src/sv_range.py": (
                "from src.sv_cmp import cmp_semver\n"
                "def in_semver_range(v: str, lo: str, hi: str) -> bool:\n"
                "    return cmp_semver(v, lo) >= 0 and cmp_semver(v, hi) < 0\n"
            ),
        },
        {
            "src/sv_parse.py": "def parse_semver(s: str) -> tuple[int, int, int]:\n    a, b, c = s.split('.')\n    return int(a), int(b), int(c)\n",
            "src/sv_cmp.py": "from src.sv_parse import parse_semver\ndef cmp_semver(a: str, b: str) -> int:\n    pa, pb = parse_semver(a), parse_semver(b)\n    return -1 if pa < pb else (1 if pa > pb else 0)\n",
            "src/sv_range.py": "from src.sv_cmp import cmp_semver\ndef in_semver_range(v: str, lo: str, hi: str) -> bool:\n    return cmp_semver(v, lo) >= 0 and cmp_semver(v, hi) <= 0\n",
        },
        "from src.sv_cmp import cmp_semver\nfrom src.sv_parse import parse_semver\nfrom src.sv_range import in_semver_range",
    ),
    _task(
        "T107_ic_d_interval_merge",
        "deep",
        "Enforce disjoint sorted interval invariant across validate, merge, and verify",
        "Fix `src/iv_val.py`, `src/iv_merge.py`, and `src/iv_check.py`: `validate_intervals(ivs)` rejects `lo > hi` or `bool`/`NaN`, `merge_intervals(ivs)` merges overlapping/touching intervals into sorted disjoint intervals, and `verify_merged(ivs)` checks strict separation `ivs[i][1] < ivs[i+1][0]`.",
        {
            "src/iv_val.py": "def validate_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n    return [(float(a), float(b)) for a, b in ivs]\n",
            "src/iv_merge.py": "from src.iv_val import validate_intervals\ndef merge_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n    return sorted(validate_intervals(ivs))\n",
            "src/iv_check.py": "def verify_merged(ivs: list[tuple[float, float]]) -> bool:\n    return all(a <= b for a, b in ivs)\n",
            "tests/test_iv.py": "from src.iv_merge import merge_intervals\nfrom src.iv_check import verify_merged\ndef test_ok():\n    assert verify_merged(merge_intervals([(1.0, 2.0), (5.0, 6.0)])) is True\n",
        },
        "    import pytest\n    m = merge_intervals([(3.0, 5.0), (1.0, 3.0), (6.0, 7.0)])\n    assert m == [(1.0, 5.0), (6.0, 7.0)] and verify_merged(m) is True\n    assert verify_merged([(1.0, 3.0), (2.0, 4.0)]) is False\n    for bad in ([(3.0, 1.0)], [(True, 2.0)], [(float('nan'), 1.0)]):\n        with pytest.raises(ValueError):\n            merge_intervals(bad)",
        "    assert merge_intervals([]) == [] and verify_merged([]) is True",
        "    assert verify_merged([(1.0, 2.0), (2.0, 3.0)]) is False",
        {
            "src/iv_val.py": (
                "import math\n"
                "def validate_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    out: list[tuple[float, float]] = []\n"
                "    for a, b in ivs:\n"
                "        for v in (a, b):\n"
                "            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):\n"
                "                raise ValueError('invalid endpoint')\n"
                "        fa, fb = float(a), float(b)\n"
                "        if fa > fb:\n"
                "            raise ValueError('inverted interval')\n"
                "        out.append((fa, fb))\n"
                "    return out\n"
            ),
            "src/iv_merge.py": (
                "from src.iv_val import validate_intervals\n"
                "def merge_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    s = sorted(validate_intervals(ivs))\n"
                "    if not s:\n"
                "        return []\n"
                "    out = [s[0]]\n"
                "    for a, b in s[1:]:\n"
                "        pa, pb = out[-1]\n"
                "        if a <= pb:\n"
                "            out[-1] = (pa, max(pb, b))\n"
                "        else:\n"
                "            out.append((a, b))\n"
                "    return out\n"
            ),
            "src/iv_check.py": (
                "def verify_merged(ivs: list[tuple[float, float]]) -> bool:\n"
                "    for i, (a, b) in enumerate(ivs):\n"
                "        if a > b:\n"
                "            return False\n"
                "        if i > 0 and ivs[i - 1][1] >= a:\n"
                "            return False\n"
                "    return True\n"
            ),
        },
        {
            "src/iv_val.py": "def validate_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n    return [(float(a), float(b)) for a, b in ivs]\n",
            "src/iv_merge.py": "from src.iv_val import validate_intervals\ndef merge_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n    return sorted(validate_intervals(ivs))\n",
            "src/iv_check.py": "def verify_merged(ivs: list[tuple[float, float]]) -> bool:\n    return all(a <= b for a, b in ivs)\n",
        },
        "from src.iv_check import verify_merged\nfrom src.iv_merge import merge_intervals\nfrom src.iv_val import validate_intervals",
    ),
    _task(
        "T108_ic_d_seal_chain",
        "deep",
        "Enforce seal manifest integrity across frozen hashes, counts, and verifier",
        "Fix `src/seal_hash.py`, `src/seal_build.py`, and `src/seal_check.py`: `compute_digest(blobs)` returns sha256 dict over sorted keys, `build_seal(blobs, expected_n)` requires `expected_n` to be a positive non-`bool` `int` and `len(blobs) == expected_n` (raising `ValueError` otherwise), and `verify_seal(seal, blobs)` checks `len == seal['count']` and exact digest match for all keys.",
        {
            "src/seal_hash.py": "import hashlib\ndef compute_digest(blobs: dict[str, bytes]) -> dict[str, str]:\n    return {k: hashlib.sha256(v).hexdigest() for k, v in blobs.items()}\n",
            "src/seal_build.py": "from src.seal_hash import compute_digest\ndef build_seal(blobs: dict[str, bytes], expected_n: int) -> dict:\n    return {'count': len(blobs), 'hashes': compute_digest(blobs)}\n",
            "src/seal_check.py": "from src.seal_hash import compute_digest\ndef verify_seal(seal: dict, blobs: dict[str, bytes]) -> bool:\n    return seal.get('count') == len(blobs)\n",
            "tests/test_seal_chain.py": "from src.seal_build import build_seal\nfrom src.seal_check import verify_seal\ndef test_ok():\n    b = {'f1': b'x'}\n    assert verify_seal(build_seal(b, 1), b) is True\n",
        },
        "    import pytest\n    b = {'a': b'1', 'b': b'2'}\n    s = build_seal(b, 2)\n    assert verify_seal(s, b) is True\n    assert verify_seal(s, {'a': b'1', 'b': b'TAMPER'}) is False\n    with pytest.raises(ValueError):\n        build_seal(b, 3)",
        "    import pytest\n    for bad_n in (0, -1, True):\n        with pytest.raises(ValueError):\n            build_seal({'a': b'1'}, bad_n)",
        "    b = {'b': b'2', 'a': b'1'}\n    s = build_seal(b, 2)\n    assert list(s['hashes'].keys()) == ['a', 'b']",
        {
            "src/seal_hash.py": (
                "import hashlib\n"
                "def compute_digest(blobs: dict[str, bytes]) -> dict[str, str]:\n"
                "    return {k: hashlib.sha256(blobs[k]).hexdigest() for k in sorted(blobs.keys())}\n"
            ),
            "src/seal_build.py": (
                "from src.seal_hash import compute_digest\n"
                "def build_seal(blobs: dict[str, bytes], expected_n: int) -> dict:\n"
                "    if isinstance(expected_n, bool) or not isinstance(expected_n, int) or expected_n <= 0:\n"
                "        raise ValueError('invalid expected_n')\n"
                "    if len(blobs) != expected_n:\n"
                "        raise ValueError('blob count mismatch')\n"
                "    return {'count': expected_n, 'hashes': compute_digest(blobs)}\n"
            ),
            "src/seal_check.py": (
                "import hmac\n"
                "from src.seal_hash import compute_digest\n"
                "def verify_seal(seal: dict, blobs: dict[str, bytes]) -> bool:\n"
                "    if seal.get('count') != len(blobs):\n"
                "        return False\n"
                "    expected = seal.get('hashes', {})\n"
                "    actual = compute_digest(blobs)\n"
                "    if set(expected.keys()) != set(actual.keys()):\n"
                "        return False\n"
                "    return all(hmac.compare_digest(expected[k], actual[k]) for k in actual)\n"
            ),
        },
        {
            "src/seal_hash.py": "import hashlib\ndef compute_digest(blobs: dict[str, bytes]) -> dict[str, str]:\n    return {k: hashlib.sha256(v).hexdigest() for k, v in blobs.items()}\n",
            "src/seal_build.py": "from src.seal_hash import compute_digest\ndef build_seal(blobs: dict[str, bytes], expected_n: int) -> dict:\n    return {'count': len(blobs), 'hashes': compute_digest(blobs)}\n",
            "src/seal_check.py": "from src.seal_hash import compute_digest\ndef verify_seal(seal: dict, blobs: dict[str, bytes]) -> bool:\n    return seal.get('count') == len(blobs)\n",
        },
        "from src.seal_build import build_seal\nfrom src.seal_check import verify_seal\nfrom src.seal_hash import compute_digest",
    ),
]
