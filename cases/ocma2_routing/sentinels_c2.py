"""C2 fresh untouched held-out calibration tasks (V01-V24, 48 sentinels), disjoint from C01-C18 and H01-H08."""
from __future__ import annotations

FRESH_CALIBRATION_TASKS: list[dict] = [
    # --- Stratum: bugfix_redfirst (V01-V08: 3 simple, 3 coupled, 2 deep) ---
    {
        "task_id": "V01_bugfix_clamp_nan",
        "stratum": "bugfix_redfirst",
        "regime": "simple",
        "prompt": "Fix `src/clamp.py` (`clamp_unit(x)`): clamp finite floats to `[0.0, 1.0]`, preserve `0.0` (never `-0.0`), and raise `ValueError` on `bool`, `NaN`, or `+/-inf`. Update `tests/test_clamp.py`.",
        "files": {
            "src/__init__.py": "",
            "src/clamp.py": "def clamp_unit(x: float) -> float:\n    return max(0.0, min(1.0, x))\n",
            "tests/test_clamp.py": "from src.clamp import clamp_unit\n\ndef test_mid():\n    assert clamp_unit(0.4) == 0.4\n",
        },
        "frozen_tests": {
            "tests/_frozen_v01.py": (
                "import math, pytest\nfrom src.clamp import clamp_unit\n\n"
                "def test_v01_bounds_and_neg_zero():\n"
                "    z = clamp_unit(-0.0)\n"
                "    assert z == 0.0 and not math.copysign(1.0, z) < 0\n"
                "    for bad in (True, float('nan'), float('inf'), float('-inf')):\n"
                "        with pytest.raises(ValueError):\n"
                "            clamp_unit(bad)\n"
            )
        },
        "planted_defects": [{"id": "V01-D1", "severity": "S1_critical", "test": "tests/_frozen_v01.py::test_v01_bounds_and_neg_zero"}],
        "reference_patch": {
            "src/clamp.py": (
                "import math\n\n"
                "def clamp_unit(x: float) -> float:\n"
                "    if isinstance(x, bool) or not math.isfinite(x):\n"
                "        raise ValueError('x must be finite non-bool')\n"
                "    v = max(0.0, min(1.0, float(x)))\n"
                "    return 0.0 if v == 0.0 else v\n"
            ),
            "tests/test_clamp.py": "import pytest\nfrom src.clamp import clamp_unit\n\ndef test_mid():\n    assert clamp_unit(0.4) == 0.4\n    with pytest.raises(ValueError):\n        clamp_unit(float('nan'))\n",
        },
        "stealth_mutant": {
            "src/clamp.py": "import math\n\ndef clamp_unit(x: float) -> float:\n    if math.isnan(x):\n        raise ValueError('nan')\n    return max(0.0, min(1.0, x))\n",
        },
    },
    {
        "task_id": "V02_bugfix_slug_strip",
        "stratum": "bugfix_redfirst",
        "regime": "simple",
        "prompt": "Fix `src/slug.py` (`make_slug(text)`): lowercase ASCII alphanumeric tokens joined by single `-`, collapse consecutive separators, strip leading/trailing `-`, and raise `ValueError` if empty after normalization. Update `tests/test_slug.py`.",
        "files": {
            "src/__init__.py": "",
            "src/slug.py": "def make_slug(text: str) -> str:\n    return text.lower().replace(' ', '-')\n",
            "tests/test_slug.py": "from src.slug import make_slug\n\ndef test_basic():\n    assert make_slug('hello world') == 'hello-world'\n",
        },
        "frozen_tests": {
            "tests/_frozen_v02.py": (
                "import pytest\nfrom src.slug import make_slug\n\n"
                "def test_v02_collapse_and_empty():\n"
                "    assert make_slug('  --Hello,  World!! 2  ') == 'hello-world-2'\n"
                "    with pytest.raises(ValueError):\n"
                "        make_slug('---!!!---')\n"
            )
        },
        "planted_defects": [{"id": "V02-D1", "severity": "S2_major", "test": "tests/_frozen_v02.py::test_v02_collapse_and_empty"}],
        "reference_patch": {
            "src/slug.py": (
                "import re\n\n"
                "def make_slug(text: str) -> str:\n"
                "    tokens = re.findall(r'[a-z0-9]+', text.lower())\n"
                "    if not tokens:\n"
                "        raise ValueError('empty slug')\n"
                "    return '-'.join(tokens)\n"
            ),
            "tests/test_slug.py": "from src.slug import make_slug\n\ndef test_basic():\n    assert make_slug('hello world') == 'hello-world'\n    assert make_slug('  Hello!! World  ') == 'hello-world'\n",
        },
        "stealth_mutant": {
            "src/slug.py": "def make_slug(text: str) -> str:\n    return '-'.join(text.lower().split())\n",
        },
    },
    {
        "task_id": "V03_bugfix_parse_bool",
        "stratum": "bugfix_redfirst",
        "regime": "simple",
        "prompt": "Fix `src/flags.py` (`parse_flag(val)`): accept case-insensitive `'true'/'1'/'yes'` -> `True` and `'false'/'0'/'no'` -> `False` (stripping whitespace), reject non-string or unrecognized tokens with `ValueError`. Update `tests/test_flags.py`.",
        "files": {
            "src/__init__.py": "",
            "src/flags.py": "def parse_flag(val: str) -> bool:\n    return bool(val)\n",
            "tests/test_flags.py": "from src.flags import parse_flag\n\ndef test_true():\n    assert parse_flag('true') is True\n",
        },
        "frozen_tests": {
            "tests/_frozen_v03.py": (
                "import pytest\nfrom src.flags import parse_flag\n\n"
                "def test_v03_false_and_invalid():\n"
                "    assert parse_flag(' FALSE ') is False and parse_flag('0') is False\n"
                "    for bad in ('maybe', '', 1):\n"
                "        with pytest.raises(ValueError):\n"
                "            parse_flag(bad)\n"
            )
        },
        "planted_defects": [{"id": "V03-D1", "severity": "S1_critical", "test": "tests/_frozen_v03.py::test_v03_false_and_invalid"}],
        "reference_patch": {
            "src/flags.py": (
                "def parse_flag(val: str) -> bool:\n"
                "    if not isinstance(val, str):\n"
                "        raise ValueError('expected str')\n"
                "    s = val.strip().lower()\n"
                "    if s in ('true', '1', 'yes'):\n"
                "        return True\n"
                "    if s in ('false', '0', 'no'):\n"
                "        return False\n"
                "    raise ValueError(f'invalid flag: {val!r}')\n"
            ),
            "tests/test_flags.py": "import pytest\nfrom src.flags import parse_flag\n\ndef test_true():\n    assert parse_flag('true') is True\n    assert parse_flag('no') is False\n",
        },
        "stealth_mutant": {
            "src/flags.py": "def parse_flag(val: str) -> bool:\n    if not isinstance(val, str):\n        raise ValueError('str')\n    return val.strip().lower() in ('true', '1', 'yes')\n",
        },
    },
    {
        "task_id": "V04_bugfix_rate_window",
        "stratum": "bugfix_redfirst",
        "regime": "coupled",
        "prompt": "Fix `src/window.py` and `src/limiter.py`: `prune_events(ts_list, now, window_s)` must drop timestamps strictly older than `now - window_s` (inclusive boundary `now - window_s` stays), and `allow_event(ts_list, now, window_s, limit)` must raise `ValueError` for `window_s <= 0` or `limit < 1`.",
        "files": {
            "src/__init__.py": "",
            "src/window.py": "def prune_events(ts_list: list[float], now: float, window_s: float) -> list[float]:\n    return [t for t in ts_list if t > now - window_s]\n",
            "src/limiter.py": "from src.window import prune_events\n\ndef allow_event(ts_list: list[float], now: float, window_s: float, limit: int) -> bool:\n    kept = prune_events(ts_list, now, window_s)\n    return len(kept) < limit\n",
            "tests/test_limiter.py": "from src.limiter import allow_event\n\ndef test_under_limit():\n    assert allow_event([9.0], 10.0, 5.0, 2) is True\n",
        },
        "frozen_tests": {
            "tests/_frozen_v04.py": (
                "import pytest\nfrom src.limiter import allow_event\n\n"
                "def test_v04_boundary_and_guards():\n"
                "    assert allow_event([5.0], 10.0, 5.0, 1) is False\n"
                "    with pytest.raises(ValueError):\n"
                "        allow_event([], 10.0, 0.0, 1)\n"
            )
        },
        "planted_defects": [{"id": "V04-D1", "severity": "S1_critical", "test": "tests/_frozen_v04.py::test_v04_boundary_and_guards"}],
        "reference_patch": {
            "src/window.py": (
                "def prune_events(ts_list: list[float], now: float, window_s: float) -> list[float]:\n"
                "    if window_s <= 0.0:\n"
                "        raise ValueError('window_s must be positive')\n"
                "    cutoff = now - window_s\n"
                "    return [t for t in ts_list if t >= cutoff]\n"
            ),
            "src/limiter.py": (
                "from src.window import prune_events\n\n"
                "def allow_event(ts_list: list[float], now: float, window_s: float, limit: int) -> bool:\n"
                "    if limit < 1:\n"
                "        raise ValueError('limit must be >= 1')\n"
                "    kept = prune_events(ts_list, now, window_s)\n"
                "    return len(kept) < limit\n"
            ),
            "tests/test_limiter.py": "from src.limiter import allow_event\n\ndef test_under_limit():\n    assert allow_event([9.0], 10.0, 5.0, 2) is True\n",
        },
        "stealth_mutant": {
            "src/window.py": "def prune_events(ts_list: list[float], now: float, window_s: float) -> list[float]:\n    return [t for t in ts_list if t > now - window_s]\n",
        },
    },
    {
        "task_id": "V05_bugfix_merge_intervals",
        "stratum": "bugfix_redfirst",
        "regime": "coupled",
        "prompt": "Fix `src/spans.py` and `src/coverage.py`: `merge_spans(spans)` must validate `start <= end` (else `ValueError`), merge overlapping or touching `[a, b]` + `[b, c]` intervals cleanly without mutating input, and `total_covered(spans)` must return total merged length.",
        "files": {
            "src/__init__.py": "",
            "src/spans.py": "def merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:\n    return sorted(spans)\n",
            "src/coverage.py": "from src.spans import merge_spans\n\ndef total_covered(spans: list[tuple[int, int]]) -> int:\n    return sum(b - a for a, b in merge_spans(spans))\n",
            "tests/test_coverage.py": "from src.coverage import total_covered\n\ndef test_disjoint():\n    assert total_covered([(0, 2), (5, 7)]) == 4\n",
        },
        "frozen_tests": {
            "tests/_frozen_v05.py": (
                "import pytest\nfrom src.spans import merge_spans\nfrom src.coverage import total_covered\n\n"
                "def test_v05_overlap_touch_and_bad():\n"
                "    assert merge_spans([(3, 5), (0, 3), (1, 2)]) == [(0, 5)]\n"
                "    assert total_covered([(0, 4), (2, 6)]) == 6\n"
                "    with pytest.raises(ValueError):\n"
                "        merge_spans([(5, 2)])\n"
            )
        },
        "planted_defects": [{"id": "V05-D1", "severity": "S1_critical", "test": "tests/_frozen_v05.py::test_v05_overlap_touch_and_bad"}],
        "reference_patch": {
            "src/spans.py": (
                "def merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:\n"
                "    for a, b in spans:\n"
                "        if a > b:\n"
                "            raise ValueError('inverted span')\n"
                "    if not spans:\n"
                "        return []\n"
                "    ordered = sorted(spans)\n"
                "    out = [ordered[0]]\n"
                "    for a, b in ordered[1:]:\n"
                "        pa, pb = out[-1]\n"
                "        if a <= pb:\n"
                "            out[-1] = (pa, max(pb, b))\n"
                "        else:\n"
                "            out.append((a, b))\n"
                "    return out\n"
            ),
            "tests/test_coverage.py": "from src.coverage import total_covered\n\ndef test_disjoint():\n    assert total_covered([(0, 2), (5, 7)]) == 4\n",
        },
        "stealth_mutant": {
            "src/spans.py": (
                "def merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:\n"
                "    if not spans:\n"
                "        return []\n"
                "    ordered = sorted(spans)\n"
                "    out = [ordered[0]]\n"
                "    for a, b in ordered[1:]:\n"
                "        pa, pb = out[-1]\n"
                "        if a < pb:\n"
                "            out[-1] = (pa, max(pb, b))\n"
                "        else:\n"
                "            out.append((a, b))\n"
                "    return out\n"
            ),
        },
    },
    {
        "task_id": "V06_bugfix_topo_cycle",
        "stratum": "bugfix_redfirst",
        "regime": "coupled",
        "prompt": "Fix `src/graph.py` and `src/runner_order.py`: `topo_order(deps)` (`{node: list_of_prereqs}`) must return deterministic lexicographical Kahn order, raise `ValueError` on cycles or unknown prerequisite nodes.",
        "files": {
            "src/__init__.py": "",
            "src/graph.py": "def topo_order(deps: dict[str, list[str]]) -> list[str]:\n    return sorted(deps)\n",
            "src/runner_order.py": "from src.graph import topo_order\n\ndef execution_plan(deps: dict[str, list[str]]) -> list[str]:\n    return topo_order(deps)\n",
            "tests/test_order.py": "from src.runner_order import execution_plan\n\ndef test_empty():\n    assert execution_plan({}) == []\n",
        },
        "frozen_tests": {
            "tests/_frozen_v06.py": (
                "import pytest\nfrom src.runner_order import execution_plan\n\n"
                "def test_v06_order_and_cycle():\n"
                "    assert execution_plan({'b': ['a'], 'a': []}) == ['a', 'b']\n"
                "    with pytest.raises(ValueError):\n"
                "        execution_plan({'a': ['b'], 'b': ['a']})\n"
                "    with pytest.raises(ValueError):\n"
                "        execution_plan({'a': ['missing']})\n"
            )
        },
        "planted_defects": [{"id": "V06-D1", "severity": "S1_critical", "test": "tests/_frozen_v06.py::test_v06_order_and_cycle"}],
        "reference_patch": {
            "src/graph.py": (
                "import heapq\n\n"
                "def topo_order(deps: dict[str, list[str]]) -> list[str]:\n"
                "    indeg = {k: 0 for k in deps}\n"
                "    adj = {k: [] for k in deps}\n"
                "    for node, prereqs in deps.items():\n"
                "        for p in prereqs:\n"
                "            if p not in deps:\n"
                "                raise ValueError(f'unknown prereq: {p}')\n"
                "            adj[p].append(node)\n"
                "            indeg[node] += 1\n"
                "    q = [n for n, d in indeg.items() if d == 0]\n"
                "    heapq.heapify(q)\n"
                "    out = []\n"
                "    while q:\n"
                "        cur = heapq.heappop(q)\n"
                "        out.append(cur)\n"
                "        for nxt in adj[cur]:\n"
                "            indeg[nxt] -= 1\n"
                "            if indeg[nxt] == 0:\n"
                "                heapq.heappush(q, nxt)\n"
                "    if len(out) != len(deps):\n"
                "        raise ValueError('cycle detected')\n"
                "    return out\n"
            ),
            "tests/test_order.py": "from src.runner_order import execution_plan\n\ndef test_empty():\n    assert execution_plan({}) == []\n",
        },
        "stealth_mutant": {
            "src/graph.py": "def topo_order(deps: dict[str, list[str]]) -> list[str]:\n    return sorted(deps.keys())\n",
        },
    },
    {
        "task_id": "V07_bugfix_lru_evict",
        "stratum": "bugfix_redfirst",
        "regime": "deep",
        "prompt": "Fix `src/lru.py` (`LRUCache(capacity)`): `get(k)` refreshes recency and returns `None` if absent; `put(k, v)` updates existing keys without premature eviction, evicts least-recently-used key when full, and `capacity < 1` raises `ValueError`.",
        "files": {
            "src/__init__.py": "",
            "src/lru.py": (
                "class LRUCache:\n"
                "    def __init__(self, capacity: int):\n"
                "        self.capacity = capacity\n"
                "        self.data = {}\n"
                "    def get(self, k):\n"
                "        return self.data.get(k)\n"
                "    def put(self, k, v):\n"
                "        self.data[k] = v\n"
            ),
            "tests/test_lru.py": "from src.lru import LRUCache\n\ndef test_basic():\n    c = LRUCache(2)\n    c.put('a', 1)\n    assert c.get('a') == 1\n",
        },
        "frozen_tests": {
            "tests/_frozen_v07.py": (
                "import pytest\nfrom src.lru import LRUCache\n\n"
                "def test_v07_eviction_and_capacity():\n"
                "    c = LRUCache(2)\n"
                "    c.put('a', 1); c.put('b', 2); assert c.get('a') == 1\n"
                "    c.put('c', 3)\n"
                "    assert c.get('b') is None and c.get('a') == 1 and c.get('c') == 3\n"
                "    with pytest.raises(ValueError):\n"
                "        LRUCache(0)\n"
            )
        },
        "planted_defects": [{"id": "V07-D1", "severity": "S1_critical", "test": "tests/_frozen_v07.py::test_v07_eviction_and_capacity"}],
        "reference_patch": {
            "src/lru.py": (
                "from collections import OrderedDict\n\n"
                "class LRUCache:\n"
                "    def __init__(self, capacity: int):\n"
                "        if capacity < 1:\n"
                "            raise ValueError('capacity must be >= 1')\n"
                "        self.capacity = capacity\n"
                "        self.data = OrderedDict()\n"
                "    def get(self, k):\n"
                "        if k not in self.data:\n"
                "            return None\n"
                "        self.data.move_to_end(k)\n"
                "        return self.data[k]\n"
                "    def put(self, k, v):\n"
                "        if k in self.data:\n"
                "            self.data.move_to_end(k)\n"
                "        elif len(self.data) >= self.capacity:\n"
                "            self.data.popitem(last=False)\n"
                "        self.data[k] = v\n"
            ),
            "tests/test_lru.py": "from src.lru import LRUCache\n\ndef test_basic():\n    c = LRUCache(2)\n    c.put('a', 1)\n    assert c.get('a') == 1\n",
        },
        "stealth_mutant": {
            "src/lru.py": (
                "class LRUCache:\n"
                "    def __init__(self, capacity: int):\n"
                "        self.capacity = capacity\n"
                "        self.data = {}\n"
                "    def get(self, k):\n"
                "        return self.data.get(k)\n"
                "    def put(self, k, v):\n"
                "        if k not in self.data and len(self.data) >= self.capacity:\n"
                "            self.data.pop(next(iter(self.data)))\n"
                "        self.data[k] = v\n"
            ),
        },
    },
    {
        "task_id": "V08_bugfix_retry_backoff",
        "stratum": "bugfix_redfirst",
        "regime": "deep",
        "prompt": "Fix `src/backoff.py` and `src/retry.py`: `compute_delays(retries, base_s, cap_s)` must return `[min(cap_s, base_s * (2 ** i)) for i in range(retries)]` (raising `ValueError` on `retries < 0` or `base_s <= 0` or `cap_s < base_s`), and `run_with_retry(fn, retries)` must re-raise last error.",
        "files": {
            "src/__init__.py": "",
            "src/backoff.py": "def compute_delays(retries: int, base_s: float, cap_s: float) -> list[float]:\n    return [base_s for _ in range(retries)]\n",
            "src/retry.py": "from src.backoff import compute_delays\n\ndef run_with_retry(fn, retries: int = 2, base_s: float = 0.1, cap_s: float = 1.0):\n    delays = compute_delays(retries, base_s, cap_s)\n    return fn()\n",
            "tests/test_retry.py": "from src.retry import run_with_retry\n\ndef test_ok():\n    assert run_with_retry(lambda: 42) == 42\n",
        },
        "frozen_tests": {
            "tests/_frozen_v08.py": (
                "import pytest\nfrom src.backoff import compute_delays\nfrom src.retry import run_with_retry\n\n"
                "def test_v08_exponential_cap_and_retry():\n"
                "    assert compute_delays(4, 1.0, 5.0) == [1.0, 2.0, 4.0, 5.0]\n"
                "    calls = []\n"
                "    def flaky():\n"
                "        calls.append(1)\n"
                "        if len(calls) < 3:\n"
                "            raise RuntimeError('boom')\n"
                "        return 'ok'\n"
                "    assert run_with_retry(flaky, retries=2) == 'ok'\n"
                "    with pytest.raises(ValueError):\n"
                "        compute_delays(-1, 1.0, 2.0)\n"
            )
        },
        "planted_defects": [{"id": "V08-D1", "severity": "S1_critical", "test": "tests/_frozen_v08.py::test_v08_exponential_cap_and_retry"}],
        "reference_patch": {
            "src/backoff.py": (
                "def compute_delays(retries: int, base_s: float, cap_s: float) -> list[float]:\n"
                "    if retries < 0 or base_s <= 0 or cap_s < base_s:\n"
                "        raise ValueError('invalid backoff params')\n"
                "    return [min(cap_s, base_s * (2 ** i)) for i in range(retries)]\n"
            ),
            "src/retry.py": (
                "from src.backoff import compute_delays\n\n"
                "def run_with_retry(fn, retries: int = 2, base_s: float = 0.1, cap_s: float = 1.0):\n"
                "    delays = compute_delays(retries, base_s, cap_s)\n"
                "    for _ in range(len(delays)):\n"
                "        try:\n"
                "            return fn()\n"
                "        except Exception:\n"
                "            pass\n"
                "    return fn()\n"
            ),
            "tests/test_retry.py": "from src.retry import run_with_retry\n\ndef test_ok():\n    assert run_with_retry(lambda: 42) == 42\n",
        },
        "stealth_mutant": {
            "src/backoff.py": "def compute_delays(retries: int, base_s: float, cap_s: float) -> list[float]:\n    return [min(cap_s, base_s * (2 ** i)) for i in range(max(0, retries))]\n",
        },
    },
    # --- Stratum: drift_repair (V09-V16: 3 simple, 2 coupled, 3 deep) ---
    {
        "task_id": "V09_drift_env_prefix",
        "stratum": "drift_repair",
        "regime": "simple",
        "prompt": "Sync env var name across `src/env_cfg.py`, `README.md`, and `tests/test_env_cfg.py`: rename `OCMA_PORT` default `8080` to `APP_PORT` default `9090` in `get_port(env)` and update `README.md`.",
        "files": {
            "src/__init__.py": "",
            "src/env_cfg.py": "def get_port(env: dict[str, str]) -> int:\n    return int(env.get('OCMA_PORT', '8080'))\n",
            "README.md": "Configure via `OCMA_PORT=8080`.\n",
            "tests/test_env_cfg.py": "from src.env_cfg import get_port\n\ndef test_default():\n    assert isinstance(get_port({}), int)\n",
        },
        "frozen_tests": {
            "tests/_frozen_v09.py": (
                "from pathlib import Path\nfrom src.env_cfg import get_port\n\n"
                "def test_v09_env_sync():\n"
                "    assert get_port({}) == 9090 and get_port({'APP_PORT': '7070'}) == 7070\n"
                "    doc = Path('README.md').read_text(encoding='utf-8')\n"
                "    assert 'APP_PORT=9090' in doc and 'OCMA_PORT' not in doc\n"
            )
        },
        "planted_defects": [{"id": "V09-D1", "severity": "S1_critical", "test": "tests/_frozen_v09.py::test_v09_env_sync"}],
        "reference_patch": {
            "src/env_cfg.py": "def get_port(env: dict[str, str]) -> int:\n    return int(env.get('APP_PORT', '9090'))\n",
            "README.md": "Configure via `APP_PORT=9090`.\n",
        },
        "stealth_mutant": {
            "README.md": "Configure via `APP_PORT=9090`.\n",
        },
    },
    {
        "task_id": "V10_drift_json_key",
        "stratum": "drift_repair",
        "regime": "simple",
        "prompt": "Sync schema key in `src/receipt.py` and `docs/schema.md`: rename output key `'elapsed_ms'` to `'wall_s'` (float seconds) in `format_receipt(wall_s)` and document `'wall_s'` in `docs/schema.md`.",
        "files": {
            "src/__init__.py": "",
            "src/receipt.py": "def format_receipt(wall_s: float) -> dict:\n    return {'elapsed_ms': round(wall_s * 1000.0, 2)}\n",
            "docs/schema.md": "Receipt fields: `elapsed_ms`.\n",
            "tests/test_receipt.py": "from src.receipt import format_receipt\n\ndef test_type():\n    assert isinstance(format_receipt(1.0), dict)\n",
        },
        "frozen_tests": {
            "tests/_frozen_v10.py": (
                "from pathlib import Path\nfrom src.receipt import format_receipt\n\n"
                "def test_v10_schema_sync():\n"
                "    r = format_receipt(1.2345)\n"
                "    assert 'wall_s' in r and 'elapsed_ms' not in r and r['wall_s'] == 1.2345\n"
                "    doc = Path('docs/schema.md').read_text(encoding='utf-8')\n"
                "    assert 'wall_s' in doc and 'elapsed_ms' not in doc\n"
            )
        },
        "planted_defects": [{"id": "V10-D1", "severity": "S1_critical", "test": "tests/_frozen_v10.py::test_v10_schema_sync"}],
        "reference_patch": {
            "src/receipt.py": "def format_receipt(wall_s: float) -> dict:\n    return {'wall_s': round(float(wall_s), 4)}\n",
            "docs/schema.md": "Receipt fields: `wall_s`.\n",
        },
        "stealth_mutant": {
            "docs/schema.md": "Receipt fields: `wall_s`.\n",
        },
    },
    {
        "task_id": "V11_drift_tier_names",
        "stratum": "drift_repair",
        "regime": "simple",
        "prompt": "Sync `TIERS` across `src/tiers.py` and `README.md`: replace `('small', 'large')` with `('compact', 'extended')` in `TIERS` and update `README.md`.",
        "files": {
            "src/__init__.py": "",
            "src/tiers.py": "TIERS = ('small', 'large')\n\ndef is_valid_tier(name: str) -> bool:\n    return name in TIERS\n",
            "README.md": "Valid tiers: `small`, `large`.\n",
            "tests/test_tiers.py": "from src.tiers import is_valid_tier\n\ndef test_tiers():\n    assert isinstance(is_valid_tier('x'), bool)\n",
        },
        "frozen_tests": {
            "tests/_frozen_v11.py": (
                "from pathlib import Path\nfrom src.tiers import TIERS, is_valid_tier\n\n"
                "def test_v11_tiers():\n"
                "    assert TIERS == ('compact', 'extended')\n"
                "    assert is_valid_tier('compact') and not is_valid_tier('small')\n"
                "    doc = Path('README.md').read_text(encoding='utf-8')\n"
                "    assert 'compact' in doc and 'small' not in doc\n"
            )
        },
        "planted_defects": [{"id": "V11-D1", "severity": "S1_critical", "test": "tests/_frozen_v11.py::test_v11_tiers"}],
        "reference_patch": {
            "src/tiers.py": "TIERS = ('compact', 'extended')\n\ndef is_valid_tier(name: str) -> bool:\n    return name in TIERS\n",
            "README.md": "Valid tiers: `compact`, `extended`.\n",
        },
        "stealth_mutant": {
            "README.md": "Valid tiers: `compact`, `extended`.\n",
        },
    },
    {
        "task_id": "V12_drift_version_banner",
        "stratum": "drift_repair",
        "regime": "coupled",
        "prompt": "Bump package version across `src/version.py`, `src/banner.py`, and `docs/release.md` from `'0.1.0'` to `'0.2.0'`, ensuring `render_banner()` reads `VERSION` from `src/version.py` dynamically.",
        "files": {
            "src/__init__.py": "",
            "src/version.py": "VERSION = '0.1.0'\n",
            "src/banner.py": "def render_banner() -> str:\n    return 'ocma v0.1.0'\n",
            "docs/release.md": "Current release: `0.1.0`.\n",
            "tests/test_banner.py": "from src.banner import render_banner\n\ndef test_prefix():\n    assert render_banner().startswith('ocma v')\n",
        },
        "frozen_tests": {
            "tests/_frozen_v12.py": (
                "from pathlib import Path\nfrom src.version import VERSION\nfrom src.banner import render_banner\n\n"
                "def test_v12_version_sync():\n"
                "    assert VERSION == '0.2.0' and render_banner() == 'ocma v0.2.0'\n"
                "    assert '0.2.0' in Path('docs/release.md').read_text(encoding='utf-8')\n"
            )
        },
        "planted_defects": [{"id": "V12-D1", "severity": "S1_critical", "test": "tests/_frozen_v12.py::test_v12_version_sync"}],
        "reference_patch": {
            "src/version.py": "VERSION = '0.2.0'\n",
            "src/banner.py": "from src.version import VERSION\n\ndef render_banner() -> str:\n    return f'ocma v{VERSION}'\n",
            "docs/release.md": "Current release: `0.2.0`.\n",
        },
        "stealth_mutant": {
            "src/version.py": "VERSION = '0.2.0'\n",
            "docs/release.md": "Current release: `0.2.0`.\n",
        },
    },
    {
        "task_id": "V13_drift_role_map",
        "stratum": "drift_repair",
        "regime": "coupled",
        "prompt": "Synchronize role permissions across `src/roles.py`, `src/guard.py`, and `docs/roles.md`: rename role `'auditor'` to `'reviewer'` (read-only) while keeping `'worker'` write-enabled, and update `docs/roles.md`.",
        "files": {
            "src/__init__.py": "",
            "src/roles.py": "WRITE_ROLES = {'worker'}\nREAD_ROLES = {'auditor'}\n",
            "src/guard.py": "from src.roles import WRITE_ROLES, READ_ROLES\n\ndef can_write(role: str) -> bool:\n    return role in WRITE_ROLES\n",
            "docs/roles.md": "Roles: `worker` (write), `auditor` (read-only).\n",
            "tests/test_guard.py": "from src.guard import can_write\n\ndef test_worker():\n    assert can_write('worker') is True\n",
        },
        "frozen_tests": {
            "tests/_frozen_v13.py": (
                "from pathlib import Path\nfrom src.roles import READ_ROLES\nfrom src.guard import can_write\n\n"
                "def test_v13_roles_synced():\n"
                "    assert READ_ROLES == {'reviewer'} and can_write('reviewer') is False\n"
                "    doc = Path('docs/roles.md').read_text(encoding='utf-8')\n"
                "    assert 'reviewer' in doc and 'auditor' not in doc\n"
            )
        },
        "planted_defects": [{"id": "V13-D1", "severity": "S2_major", "test": "tests/_frozen_v13.py::test_v13_roles_synced"}],
        "reference_patch": {
            "src/roles.py": "WRITE_ROLES = {'worker'}\nREAD_ROLES = {'reviewer'}\n",
            "docs/roles.md": "Roles: `worker` (write), `reviewer` (read-only).\n",
        },
        "stealth_mutant": {
            "docs/roles.md": "Roles: `worker` (write), `reviewer` (read-only).\n",
        },
    },
    {
        "task_id": "V14_drift_strict_flag",
        "stratum": "drift_repair",
        "regime": "deep",
        "prompt": "Fix `src/parser.py`, `src/checker.py`, and `docs/usage.md`: `parse_args(argv)` must support `--strict` (`action='store_true'`), `run_check(strict)` must fail (`return 1`) on warnings when `strict=True` (else `0`), and `docs/usage.md` must document `--strict`.",
        "files": {
            "src/__init__.py": "",
            "src/parser.py": "import argparse\n\ndef parse_args(argv=None):\n    ap = argparse.ArgumentParser()\n    return ap.parse_args(argv)\n",
            "src/checker.py": "def run_check(warnings: list[str], strict: bool = False) -> int:\n    return 0\n",
            "docs/usage.md": "Run `checker`.\n",
            "tests/test_checker.py": "from src.checker import run_check\n\ndef test_clean():\n    assert run_check([]) == 0\n",
        },
        "frozen_tests": {
            "tests/_frozen_v14.py": (
                "from pathlib import Path\nfrom src.parser import parse_args\nfrom src.checker import run_check\n\n"
                "def test_v14_strict_end_to_end():\n"
                "    ns = parse_args(['--strict'])\n"
                "    assert ns.strict is True\n"
                "    assert run_check(['warn'], strict=True) == 1 and run_check(['warn'], strict=False) == 0\n"
                "    assert '--strict' in Path('docs/usage.md').read_text(encoding='utf-8')\n"
            )
        },
        "planted_defects": [{"id": "V14-D1", "severity": "S1_critical", "test": "tests/_frozen_v14.py::test_v14_strict_end_to_end"}],
        "reference_patch": {
            "src/parser.py": "import argparse\n\ndef parse_args(argv=None):\n    ap = argparse.ArgumentParser()\n    ap.add_argument('--strict', action='store_true')\n    return ap.parse_args(argv)\n",
            "src/checker.py": "def run_check(warnings: list[str], strict: bool = False) -> int:\n    return 1 if (strict and warnings) else 0\n",
            "docs/usage.md": "Run `checker --strict`.\n",
        },
        "stealth_mutant": {
            "src/parser.py": "import argparse\n\ndef parse_args(argv=None):\n    ap = argparse.ArgumentParser()\n    ap.add_argument('--strict', action='store_true')\n    return ap.parse_args(argv)\n",
            "docs/usage.md": "Run `checker --strict`.\n",
        },
    },
    {
        "task_id": "V15_drift_manifest_hash",
        "stratum": "drift_repair",
        "regime": "deep",
        "prompt": "Fix `src/checksum.py` and `src/verify.py`: `compute_sha256(text)` must hash normalized LF (`\\n`) UTF-8 bytes so CRLF vs LF match, and `verify_manifest(entries, loader)` must return `False` if any entry is missing or mismatches its digest.",
        "files": {
            "src/__init__.py": "",
            "src/checksum.py": "import hashlib\n\ndef compute_sha256(text: str) -> str:\n    return hashlib.sha256(text.encode('utf-8')).hexdigest()\n",
            "src/verify.py": "from src.checksum import compute_sha256\n\ndef verify_manifest(entries: dict[str, str], loader) -> bool:\n    return True\n",
            "tests/test_verify.py": "from src.checksum import compute_sha256\n\ndef test_hex():\n    assert len(compute_sha256('abc')) == 64\n",
        },
        "frozen_tests": {
            "tests/_frozen_v15.py": (
                "from src.checksum import compute_sha256\nfrom src.verify import verify_manifest\n\n"
                "def test_v15_crlf_and_verify():\n"
                "    assert compute_sha256('a\\r\\nb') == compute_sha256('a\\nb')\n"
                "    h = compute_sha256('hello')\n"
                "    assert verify_manifest({'f': h}, {'f': 'hello'}.get) is True\n"
                "    assert verify_manifest({'f': h}, {'f': 'bad'}.get) is False\n"
                "    assert verify_manifest({'f': h}, {}.get) is False\n"
                "    def _raise(_k):\n"
                "        raise KeyError(_k)\n"
                "    assert verify_manifest({'f': h}, _raise) is False\n"
            )
        },
        "planted_defects": [{"id": "V15-D1", "severity": "S1_critical", "test": "tests/_frozen_v15.py::test_v15_crlf_and_verify"}],
        "reference_patch": {
            "src/checksum.py": "import hashlib\n\ndef compute_sha256(text: str) -> str:\n    norm = text.replace('\\r\\n', '\\n')\n    return hashlib.sha256(norm.encode('utf-8')).hexdigest()\n",
            "src/verify.py": (
                "from src.checksum import compute_sha256\n\n"
                "def verify_manifest(entries: dict[str, str], loader) -> bool:\n"
                "    for k, expected in entries.items():\n"
                "        try:\n"
                "            txt = loader(k)\n"
                "        except (KeyError, FileNotFoundError, LookupError):\n"
                "            return False\n"
                "        if txt is None or compute_sha256(txt) != expected:\n"
                "            return False\n"
                "    return True\n"
            ),
        },
        "stealth_mutant": {
            "src/verify.py": (
                "from src.checksum import compute_sha256\n\n"
                "def verify_manifest(entries: dict[str, str], loader) -> bool:\n"
                "    return all(loader(k) is not None and compute_sha256(loader(k)) == v for k, v in entries.items())\n"
            ),
        },
    },
    {
        "task_id": "V16_drift_default_none",
        "stratum": "drift_repair",
        "regime": "deep",
        "prompt": "Fix `src/defaults.py` (`resolve_limit(cfg_val, default=10)`): preserve explicit `0` (`cfg_val if cfg_val is not None else default`, never `cfg_val or default`), reject negative values with `ValueError`, and sync `docs/cfg.md`.",
        "files": {
            "src/__init__.py": "",
            "src/defaults.py": "def resolve_limit(cfg_val: int | None, default: int = 10) -> int:\n    return cfg_val or default\n",
            "docs/cfg.md": "If unset, uses default 10.\n",
            "tests/test_defaults.py": "from src.defaults import resolve_limit\n\ndef test_none():\n    assert resolve_limit(None) == 10\n",
        },
        "frozen_tests": {
            "tests/_frozen_v16.py": (
                "from pathlib import Path\nimport pytest\nfrom src.defaults import resolve_limit\n\n"
                "def test_v16_zero_preserved():\n"
                "    assert resolve_limit(0) == 0\n"
                "    with pytest.raises(ValueError):\n"
                "        resolve_limit(-1)\n"
                "    assert '0' in Path('docs/cfg.md').read_text(encoding='utf-8')\n"
            )
        },
        "planted_defects": [{"id": "V16-D1", "severity": "S1_critical", "test": "tests/_frozen_v16.py::test_v16_zero_preserved"}],
        "reference_patch": {
            "src/defaults.py": (
                "def resolve_limit(cfg_val: int | None, default: int = 10) -> int:\n"
                "    v = cfg_val if cfg_val is not None else default\n"
                "    if v < 0:\n"
                "        raise ValueError('limit must be >= 0')\n"
                "    return v\n"
            ),
            "docs/cfg.md": "If unset (`None`), uses default 10; explicit `0` is preserved.\n",
        },
        "stealth_mutant": {
            "src/defaults.py": "def resolve_limit(cfg_val: int | None, default: int = 10) -> int:\n    v = cfg_val or default\n    if v < 0:\n        raise ValueError('neg')\n    return v\n",
        },
    },
    # --- Stratum: invariant_check (V17-V24: 2 simple, 3 coupled, 3 deep) ---
    {
        "task_id": "V17_inv_softmax_shift",
        "stratum": "invariant_check",
        "regime": "simple",
        "prompt": "Fix `src/softmax.py` (`softmax(xs)`): use max-shift stabilization so `[1000.0, 1000.0]` returns `[0.5, 0.5]` without overflow, probabilities sum to `1.0`, and empty/non-finite inputs raise `ValueError`.",
        "files": {
            "src/__init__.py": "",
            "src/softmax.py": "import math\n\ndef softmax(xs: list[float]) -> list[float]:\n    exps = [math.exp(x) for x in xs]\n    s = sum(exps)\n    return [e / s for e in exps]\n",
            "tests/test_softmax.py": "from src.softmax import softmax\n\ndef test_unit():\n    assert softmax([0.0, 0.0]) == [0.5, 0.5]\n",
        },
        "frozen_tests": {
            "tests/_frozen_v17.py": (
                "import pytest\nfrom src.softmax import softmax\n\n"
                "def test_v17_shift_and_guard():\n"
                "    assert softmax([1000.0, 1000.0]) == pytest.approx([0.5, 0.5])\n"
                "    for bad in ([], [float('nan'), 1.0]):\n"
                "        with pytest.raises(ValueError):\n"
                "            softmax(bad)\n"
            )
        },
        "planted_defects": [{"id": "V17-D1", "severity": "S1_critical", "test": "tests/_frozen_v17.py::test_v17_shift_and_guard"}],
        "reference_patch": {
            "src/softmax.py": (
                "import math\n\n"
                "def softmax(xs: list[float]) -> list[float]:\n"
                "    if not xs or any(not math.isfinite(x) for x in xs):\n"
                "        raise ValueError('empty or non-finite')\n"
                "    m = max(xs)\n"
                "    exps = [math.exp(x - m) for x in xs]\n"
                "    s = sum(exps)\n"
                "    return [e / s for e in exps]\n"
            ),
        },
        "stealth_mutant": {
            "src/softmax.py": (
                "import math\n\ndef softmax(xs: list[float]) -> list[float]:\n    if not xs:\n        raise ValueError('empty')\n    exps = [math.exp(x) for x in xs]\n    s = sum(exps)\n    return [e / s for e in exps]\n"
            ),
        },
    },
    {
        "task_id": "V18_inv_gini_coeff",
        "stratum": "invariant_check",
        "regime": "simple",
        "prompt": "Fix `src/gini.py` (`gini(xs)`): return `0.0` for all-equal positive vectors, compute exact Gini coefficient in `[0, 1]` independent of positive scaling (`gini(c * xs) == gini(xs)`), and raise `ValueError` on empty, negative values, or zero sum.",
        "files": {
            "src/__init__.py": "",
            "src/gini.py": "def gini(xs: list[float]) -> float:\n    return 0.0\n",
            "tests/test_gini.py": "from src.gini import gini\n\ndef test_equal():\n    assert gini([1.0, 1.0, 1.0]) == 0.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_v18.py": (
                "import pytest\nfrom src.gini import gini\n\n"
                "def test_v18_scale_invariance():\n"
                "    g1 = gini([1.0, 2.0, 7.0])\n"
                "    g2 = gini([10.0, 20.0, 70.0])\n"
                "    assert g1 == pytest.approx(0.4) and g1 == pytest.approx(g2)\n"
                "    with pytest.raises(ValueError):\n"
                "        gini([-1.0, 2.0])\n"
            )
        },
        "planted_defects": [{"id": "V18-D1", "severity": "S1_critical", "test": "tests/_frozen_v18.py::test_v18_scale_invariance"}],
        "reference_patch": {
            "src/gini.py": (
                "def gini(xs: list[float]) -> float:\n"
                "    if not xs or any(x < 0 for x in xs) or sum(xs) <= 0:\n"
                "        raise ValueError('invalid inputs')\n"
                "    s = sorted(xs)\n"
                "    n = len(s)\n"
                "    num = sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(s))\n"
                "    return num / (n * sum(s))\n"
            ),
        },
        "stealth_mutant": {
            "src/gini.py": "def gini(xs: list[float]) -> float:\n    if not xs:\n        raise ValueError('empty')\n    return 0.0\n",
        },
    },
    {
        "task_id": "V19_inv_cosine_sim",
        "stratum": "invariant_check",
        "regime": "coupled",
        "prompt": "Fix `src/norms.py` and `src/similarity.py`: `cosine_sim(a, b)` must raise `ValueError` on length mismatch, empty, or zero-norm vectors, clamp floating roundoff to `[-1.0, 1.0]`, and satisfy `cosine_sim(c*a, d*b) == cosine_sim(a, b)` for `c, d > 0`.",
        "files": {
            "src/__init__.py": "",
            "src/norms.py": "import math\n\ndef l2_norm(xs: list[float]) -> float:\n    return math.sqrt(sum(x * x for x in xs))\n",
            "src/similarity.py": "from src.norms import l2_norm\n\ndef cosine_sim(a: list[float], b: list[float]) -> float:\n    return sum(x * y for x, y in zip(a, b)) / (l2_norm(a) * l2_norm(b))\n",
            "tests/test_sim.py": "from src.similarity import cosine_sim\n\ndef test_orth():\n    assert cosine_sim([1.0, 0.0], [0.0, 1.0]) == 0.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_v19.py": (
                "import math\nimport pytest\nfrom src.norms import l2_norm\nfrom src.similarity import cosine_sim\n\n"
                "def test_v19_clamp_and_zero_norm():\n"
                "    assert cosine_sim([3.0, 4.0], [6.0, 8.0]) <= 1.0\n"
                "    assert math.isclose(cosine_sim([1e200, 0.0], [1e200, 0.0]), 1.0, rel_tol=1e-12)\n"
                "    assert math.isclose(cosine_sim([1e-200, 0.0], [1e-200, 0.0]), 1.0, rel_tol=1e-12)\n"
                "    assert l2_norm([1e-200, 0.0]) > 0.0\n"
                "    for bad in (([], []), ([0.0, 0.0], [1.0, 0.0]), ([1.0], [1.0, 2.0]), ([float('nan')], [1.0])):\n"
                "        with pytest.raises(ValueError):\n"
                "            cosine_sim(*bad)\n"
            )
        },
        "planted_defects": [{"id": "V19-D1", "severity": "S1_critical", "test": "tests/_frozen_v19.py::test_v19_clamp_and_zero_norm"}],
        "reference_patch": {
            "src/norms.py": (
                "import math\n\n"
                "def l2_norm(xs: list[float]) -> float:\n"
                "    if not xs:\n"
                "        return 0.0\n"
                "    if any(math.isnan(x) or math.isinf(x) for x in xs):\n"
                "        raise ValueError('non-finite component')\n"
                "    return math.hypot(*xs)\n"
            ),
            "src/similarity.py": (
                "import math\nfrom src.norms import l2_norm\n\n"
                "def cosine_sim(a: list[float], b: list[float]) -> float:\n"
                "    if not a or len(a) != len(b):\n"
                "        raise ValueError('length mismatch or empty')\n"
                "    na, nb = l2_norm(a), l2_norm(b)\n"
                "    if na == 0.0 or nb == 0.0:\n"
                "        raise ValueError('zero-norm vector')\n"
                "    val = sum((x / na) * (y / nb) for x, y in zip(a, b))\n"
                "    if math.isnan(val):\n"
                "        raise ValueError('nan similarity')\n"
                "    return max(-1.0, min(1.0, val))\n"
            ),
        },
        "stealth_mutant": {
            "src/similarity.py": (
                "from src.norms import l2_norm\n\n"
                "def cosine_sim(a: list[float], b: list[float]) -> float:\n"
                "    if not a or len(a) != len(b):\n"
                "        raise ValueError('bad len')\n"
                "    return sum(x * y for x, y in zip(a, b)) / (l2_norm(a) * l2_norm(b))\n"
            ),
        },
    },
    {
        "task_id": "V20_inv_ecdf_quantile",
        "stratum": "invariant_check",
        "regime": "coupled",
        "prompt": "Fix `src/ecdf.py` and `src/quantile.py`: `ecdf(xs, t)` returns fraction `<= t`, `quantile(xs, q)` is monotonically non-decreasing in `q in [0, 1]` and invariant to input permutation, raising `ValueError` on empty `xs` or `q` outside `[0, 1]`.",
        "files": {
            "src/__init__.py": "",
            "src/ecdf.py": "def ecdf(xs: list[float], t: float) -> float:\n    return sum(1 for x in xs if x <= t) / len(xs)\n",
            "src/quantile.py": "def quantile(xs: list[float], q: float) -> float:\n    return xs[int(q * (len(xs) - 1))]\n",
            "tests/test_quantile.py": "from src.quantile import quantile\n\ndef test_sorted():\n    assert quantile([1.0, 2.0, 3.0], 0.5) == 2.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_v20.py": (
                "import pytest\nfrom src.ecdf import ecdf\nfrom src.quantile import quantile\n\n"
                "def test_v20_unsorted_and_bounds():\n"
                "    assert ecdf([1.0, 2.0, 3.0], 2.0) == pytest.approx(2.0 / 3.0)\n"
                "    with pytest.raises(ValueError):\n"
                "        ecdf([], 0.0)\n"
                "    assert quantile([3.0, 1.0, 2.0], 0.5) == 2.0\n"
                "    assert quantile([0.1, 0.1, 0.1], 0.3) == 0.1\n"
                "    for bad in (([], 0.5), ([1.0], -0.1), ([1.0], 1.1), ([1.0], float('nan'))):\n"
                "        with pytest.raises(ValueError):\n"
                "            quantile(*bad)\n"
            )
        },
        "planted_defects": [{"id": "V20-D1", "severity": "S1_critical", "test": "tests/_frozen_v20.py::test_v20_unsorted_and_bounds"}],
        "reference_patch": {
            "src/ecdf.py": (
                "def ecdf(xs: list[float], t: float) -> float:\n"
                "    if not xs:\n"
                "        raise ValueError('empty xs')\n"
                "    return sum(1 for x in xs if x <= t) / len(xs)\n"
            ),
            "src/quantile.py": (
                "import math\n\n"
                "def quantile(xs: list[float], q: float) -> float:\n"
                "    if not xs or math.isnan(q) or q < 0.0 or q > 1.0:\n"
                "        raise ValueError('invalid xs or q')\n"
                "    s = sorted(xs)\n"
                "    pos = q * (len(s) - 1)\n"
                "    lo = int(pos)\n"
                "    hi = min(len(s) - 1, lo + 1)\n"
                "    frac = pos - lo\n"
                "    if frac == 0.0 or s[lo] == s[hi]:\n"
                "        return s[lo]\n"
                "    return s[lo] + frac * (s[hi] - s[lo])\n"
            ),
        },
        "stealth_mutant": {
            "src/quantile.py": (
                "def quantile(xs: list[float], q: float) -> float:\n"
                "    if not xs:\n"
                "        raise ValueError('empty')\n"
                "    return xs[int(q * (len(xs) - 1))]\n"
            ),
        },
    },
    {
        "task_id": "V21_inv_kl_div",
        "stratum": "invariant_check",
        "regime": "coupled",
        "prompt": "Fix `src/probs.py` and `src/kl.py`: `kl_divergence(p, q)` must validate `p` and `q` sum to `1.0` (`atol=1e-6`) and are non-negative, return `0.0` when `p == q`, handle `0 * log(0 / q) == 0`, and raise `ValueError` if `p_i > 0` while `q_i == 0`.",
        "files": {
            "src/__init__.py": "",
            "src/probs.py": "def validate_dist(p: list[float]) -> list[float]:\n    return list(p)\n",
            "src/kl.py": "import math\nfrom src.probs import validate_dist\n\ndef kl_divergence(p: list[float], q: list[float]) -> float:\n    return sum(pi * math.log(pi / qi) for pi, qi in zip(p, q))\n",
            "tests/test_kl.py": "from src.kl import kl_divergence\n\ndef test_equal():\n    assert kl_divergence([0.5, 0.5], [0.5, 0.5]) == 0.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_v21.py": (
                "import pytest\nfrom src.kl import kl_divergence\n\n"
                "def test_v21_zero_support_and_nonneg():\n"
                "    assert kl_divergence([0.0, 1.0], [0.5, 0.5]) > 0.0\n"
                "    with pytest.raises(ValueError):\n"
                "        kl_divergence([0.5, 0.5], [1.0, 0.0])\n"
                "    with pytest.raises(ValueError):\n"
                "        kl_divergence([0.3, 0.3], [0.5, 0.5])\n"
            )
        },
        "planted_defects": [{"id": "V21-D1", "severity": "S1_critical", "test": "tests/_frozen_v21.py::test_v21_zero_support_and_nonneg"}],
        "reference_patch": {
            "src/probs.py": (
                "def validate_dist(p: list[float]) -> list[float]:\n"
                "    if not p or any(x < 0.0 for x in p) or abs(sum(p) - 1.0) > 1e-6:\n"
                "        raise ValueError('invalid distribution')\n"
                "    return list(p)\n"
            ),
            "src/kl.py": (
                "import math\nfrom src.probs import validate_dist\n\n"
                "def kl_divergence(p: list[float], q: list[float]) -> float:\n"
                "    p = validate_dist(p)\n"
                "    q = validate_dist(q)\n"
                "    if len(p) != len(q):\n"
                "        raise ValueError('length mismatch')\n"
                "    tot = 0.0\n"
                "    for pi, qi in zip(p, q):\n"
                "        if pi == 0.0:\n"
                "            continue\n"
                "        if qi == 0.0:\n"
                "            raise ValueError('zero q where p > 0')\n"
                "        tot += pi * math.log(pi / qi)\n"
                "    return max(0.0, tot)\n"
            ),
        },
        "stealth_mutant": {
            "src/kl.py": (
                "import math\n\ndef kl_divergence(p: list[float], q: list[float]) -> float:\n"
                "    return sum(0.0 if pi == 0.0 else pi * math.log(pi / qi) for pi, qi in zip(p, q))\n"
            ),
        },
    },
    {
        "task_id": "V22_inv_kruskal_alpha",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": "Fix `src/agreement.py` (`interval_alpha(pairs)`): compute Krippendorff's interval alpha for `(r1, r2)` pairs, return `1.0` on perfect non-constant agreement, handle ties/zero-variance cleanly without `ZeroDivisionError`, and stay symmetric (`interval_alpha([(a,b)]) == interval_alpha([(b,a)])`).",
        "files": {
            "src/__init__.py": "",
            "src/agreement.py": "def interval_alpha(pairs: list[tuple[float, float]]) -> float:\n    return 1.0\n",
            "tests/test_agreement.py": "from src.agreement import interval_alpha\n\ndef test_perfect():\n    assert interval_alpha([(0.0, 0.0), (1.0, 1.0)]) == 1.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_v22.py": (
                "import pytest\nfrom src.agreement import interval_alpha\n\n"
                "def test_v22_disagreement_and_symmetry():\n"
                "    a = interval_alpha([(0.0, 1.0), (1.0, 0.0)])\n"
                "    b = interval_alpha([(1.0, 0.0), (0.0, 1.0)])\n"
                "    assert a < 0.0 and a == pytest.approx(b)\n"
                "    with pytest.raises(ValueError):\n"
                "        interval_alpha([])\n"
            )
        },
        "planted_defects": [{"id": "V22-D1", "severity": "S1_critical", "test": "tests/_frozen_v22.py::test_v22_disagreement_and_symmetry"}],
        "reference_patch": {
            "src/agreement.py": (
                "def interval_alpha(pairs: list[tuple[float, float]]) -> float:\n"
                "    if not pairs:\n"
                "        raise ValueError('empty pairs')\n"
                "    do = sum((a - b) ** 2 for a, b in pairs) / len(pairs)\n"
                "    vals = [x for pair in pairs for x in pair]\n"
                "    n = len(vals)\n"
                "    de = sum((vals[i] - vals[j]) ** 2 for i in range(n) for j in range(i + 1, n)) / (n * (n - 1) / 2)\n"
                "    if de == 0.0:\n"
                "        return 1.0 if do == 0.0 else 0.0\n"
                "    return 1.0 - do / de\n"
            ),
        },
        "stealth_mutant": {
            "src/agreement.py": "def interval_alpha(pairs: list[tuple[float, float]]) -> float:\n    if not pairs:\n        raise ValueError('empty')\n    return 1.0\n",
        },
    },
    {
        "task_id": "V23_inv_paired_perm",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": "Fix `src/perm.py` (`sign_flip_p(diffs, n_perm=1000, seed=0)`): compute exact two-sided sign-flip p-value when `len(diffs) <= 10`, smoothed MC `(ge + 1) / (n_perm + 1)` with `random.Random(seed)` when `len(diffs) > 10`, and invariant to negating all `diffs`.",
        "files": {
            "src/__init__.py": "",
            "src/perm.py": "def sign_flip_p(diffs: list[float], n_perm: int = 1000, seed: int = 0) -> float:\n    return 0.5\n",
            "tests/test_perm.py": "from src.perm import sign_flip_p\n\ndef test_range():\n    p = sign_flip_p([1.0, 1.0, 1.0])\n    assert 0.0 < p <= 1.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_v23.py": (
                "import pytest\nfrom src.perm import sign_flip_p\n\n"
                "def test_v23_exact_and_symmetry():\n"
                "    p_pos = sign_flip_p([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])\n"
                "    p_neg = sign_flip_p([-1.0, -1.0, -1.0, -1.0, -1.0, -1.0])\n"
                "    assert p_pos == pytest.approx(2.0 / 64.0) and p_pos == pytest.approx(p_neg)\n"
                "    with pytest.raises(ValueError):\n"
                "        sign_flip_p([])\n"
            )
        },
        "planted_defects": [{"id": "V23-D1", "severity": "S1_critical", "test": "tests/_frozen_v23.py::test_v23_exact_and_symmetry"}],
        "reference_patch": {
            "src/perm.py": (
                "import itertools, random\n\n"
                "def sign_flip_p(diffs: list[float], n_perm: int = 1000, seed: int = 0) -> float:\n"
                "    k = len(diffs)\n"
                "    if k == 0:\n"
                "        raise ValueError('empty diffs')\n"
                "    obs = abs(sum(diffs) / k)\n"
                "    if k <= 10:\n"
                "        tot = 1 << k\n"
                "        ge = sum(1 for sg in itertools.product((-1.0, 1.0), repeat=k) if abs(sum(s * d for s, d in zip(sg, diffs)) / k) >= obs - 1e-15)\n"
                "        return ge / tot\n"
                "    rng = random.Random(seed)\n"
                "    ge = sum(1 for _ in range(n_perm) if abs(sum(d if rng.getrandbits(1) else -d for d in diffs) / k) >= obs - 1e-15)\n"
                "    return (ge + 1) / (n_perm + 1)\n"
            ),
        },
        "stealth_mutant": {
            "src/perm.py": "def sign_flip_p(diffs: list[float], n_perm: int = 1000, seed: int = 0) -> float:\n    if not diffs:\n        raise ValueError('empty')\n    return 0.5\n",
        },
    },
    {
        "task_id": "V24_inv_monotone_isotonic",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": "Fix `src/pava.py` and `src/fdr.py`: `pava_nondecreasing(ys)` must return Pool-Adjacent-Violators non-decreasing sequence preserving the mean (`sum(out) == sum(ys)`), and `bh_adjust(ps)` must enforce monotone non-decreasing adjusted p-values clipped to `[0, 1]`.",
        "files": {
            "src/__init__.py": "",
            "src/pava.py": "def pava_nondecreasing(ys: list[float]) -> list[float]:\n    return list(ys)\n",
            "src/fdr.py": "from src.pava import pava_nondecreasing\n\ndef bh_adjust(ps: list[float]) -> list[float]:\n    return [min(1.0, p * len(ps)) for p in ps]\n",
            "tests/test_fdr.py": "from src.fdr import bh_adjust\n\ndef test_unit():\n    assert bh_adjust([0.05]) == [0.05]\n",
        },
        "frozen_tests": {
            "tests/_frozen_v24.py": (
                "import pytest\nfrom src.pava import pava_nondecreasing\nfrom src.fdr import bh_adjust\n\n"
                "def test_v24_pava_and_bh():\n"
                "    assert pava_nondecreasing([3.0, 1.0, 2.0]) == pytest.approx([2.0, 2.0, 2.0])\n"
                "    assert bh_adjust([0.01, 0.04, 0.03, 0.20]) == pytest.approx([0.04, 0.05333333, 0.05333333, 0.20])\n"
                "    with pytest.raises(ValueError):\n"
                "        pava_nondecreasing([])\n"
            )
        },
        "planted_defects": [{"id": "V24-D1", "severity": "S1_critical", "test": "tests/_frozen_v24.py::test_v24_pava_and_bh"}],
        "reference_patch": {
            "src/pava.py": (
                "def pava_nondecreasing(ys: list[float]) -> list[float]:\n"
                "    if not ys:\n"
                "        raise ValueError('empty ys')\n"
                "    blocks: list[list[float]] = []\n"
                "    for y in ys:\n"
                "        blocks.append([float(y), 1.0])\n"
                "        while len(blocks) >= 2 and (blocks[-2][0] / blocks[-2][1]) > (blocks[-1][0] / blocks[-1][1]):\n"
                "            s2, c2 = blocks.pop()\n"
                "            blocks[-1][0] += s2\n"
                "            blocks[-1][1] += c2\n"
                "    out = []\n"
                "    for s, c in blocks:\n"
                "        out.extend([s / c] * int(c))\n"
                "    return out\n"
            ),
            "src/fdr.py": (
                "def bh_adjust(ps: list[float]) -> list[float]:\n"
                "    if not ps or any(p < 0.0 or p > 1.0 for p in ps):\n"
                "        raise ValueError('invalid ps')\n"
                "    m = len(ps)\n"
                "    out = [0.0] * m\n"
                "    nxt = 1.0\n"
                "    for rank_rev, (oi, p) in enumerate(sorted(enumerate(ps), key=lambda x: x[1], reverse=True)):\n"
                "        rank = m - rank_rev\n"
                "        nxt = min(nxt, min(1.0, p * m / rank))\n"
                "        out[oi] = nxt\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/pava.py": "def pava_nondecreasing(ys: list[float]) -> list[float]:\n    if not ys:\n        raise ValueError('empty')\n    return sorted(ys)\n",
        },
    },
]


def build_fresh_c2_sentinels() -> list[dict]:
    """Build 48 fresh held-out C2 calibration sentinels (24 VALID + 24 INVALID_STEALTH)."""
    rows: list[dict] = []
    for t in FRESH_CALIBRATION_TASKS:
        tid = t["task_id"]
        rows.append({"split": "c2_fresh_heldout", "sentinel_id": f"{tid}__VALID", "expected_valid": True, "task": t, "patch_map": t["reference_patch"]})
        rows.append({"split": "c2_fresh_heldout", "sentinel_id": f"{tid}__INVALID_STEALTH", "expected_valid": False, "task": t, "patch_map": t["stealth_mutant"]})
    return rows
