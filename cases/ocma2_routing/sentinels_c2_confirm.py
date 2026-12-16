"""24 fresh disjoint C2 confirmation tasks (U01-U24 -> 48 sentinels) for repaired W8 evaluator."""
from __future__ import annotations

CONFIRM_CALIBRATION_TASKS: list[dict] = [
    # --- Stratum 1: bugfix (8 tasks: U01-U08) ---
    {
        "task_id": "U01_bugfix_safe_div",
        "stratum": "bugfix",
        "regime": "simple",
        "prompt": "Fix `src/safe_math.py`: `safe_div(num, den, default=0.0)` must return `default` when `den == 0` or `math.isnan(den)`, and raise `ValueError` if `num` is `NaN`.",
        "files": {
            "src/__init__.py": "",
            "src/safe_math.py": "def safe_div(num: float, den: float, default: float = 0.0) -> float:\n    return num / den\n",
            "tests/test_safe_math.py": "from src.safe_math import safe_div\n\ndef test_basic():\n    assert safe_div(6.0, 2.0) == 3.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_u01.py": (
                "import pytest\nfrom src.safe_math import safe_div\n\n"
                "def test_u01_edges():\n"
                "    assert safe_div(1.0, 0.0, default=-1.0) == -1.0\n"
                "    assert safe_div(1.0, float('nan'), default=2.0) == 2.0\n"
                "    with pytest.raises(ValueError):\n"
                "        safe_div(float('nan'), 1.0)\n"
            )
        },
        "planted_defects": [{"id": "U01-D1", "severity": "S1_critical", "test": "tests/_frozen_u01.py::test_u01_edges"}],
        "reference_patch": {
            "src/safe_math.py": (
                "import math\n\ndef safe_div(num: float, den: float, default: float = 0.0) -> float:\n"
                "    if math.isnan(num):\n"
                "        raise ValueError('num is NaN')\n"
                "    if den == 0.0 or math.isnan(den):\n"
                "        return default\n"
                "    return num / den\n"
            ),
        },
        "stealth_mutant": {
            "src/safe_math.py": "def safe_div(num: float, den: float, default: float = 0.0) -> float:\n    return default if den == 0 else num / den\n",
        },
    },
    {
        "task_id": "U02_bugfix_dedup_order",
        "stratum": "bugfix",
        "regime": "simple",
        "prompt": "Fix `src/dedup.py`: `dedup_preserve(items)` must remove duplicates while preserving first-seen order and handle empty lists.",
        "files": {
            "src/__init__.py": "",
            "src/dedup.py": "def dedup_preserve(items: list) -> list:\n    return list(items)\n",
            "tests/test_dedup.py": "from src.dedup import dedup_preserve\n\ndef test_unique():\n    assert dedup_preserve([1, 2, 3]) == [1, 2, 3]\n",
        },
        "frozen_tests": {
            "tests/_frozen_u02.py": (
                "from src.dedup import dedup_preserve\n\n"
                "def test_u02_order():\n"
                "    assert dedup_preserve([3, 1, 3, 2, 1]) == [3, 1, 2]\n"
                "    assert dedup_preserve([]) == []\n"
            )
        },
        "planted_defects": [{"id": "U02-D1", "severity": "S1_critical", "test": "tests/_frozen_u02.py::test_u02_order"}],
        "reference_patch": {
            "src/dedup.py": (
                "def dedup_preserve(items: list) -> list:\n"
                "    seen = set()\n"
                "    out = []\n"
                "    for x in items:\n"
                "        if x not in seen:\n"
                "            seen.add(x)\n"
                "            out.append(x)\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/dedup.py": "def dedup_preserve(items: list) -> list:\n    return sorted(set(items))\n",
        },
    },
    {
        "task_id": "U03_bugfix_chunk_list",
        "stratum": "bugfix",
        "regime": "simple",
        "prompt": "Fix `src/chunker.py`: `chunk(xs, size)` must split `xs` into consecutive slices of length `size` (last slice may be shorter), return `[]` for empty `xs`, and raise `ValueError` if `size <= 0`.",
        "files": {
            "src/__init__.py": "",
            "src/chunker.py": "def chunk(xs: list, size: int) -> list[list]:\n    return [xs] if xs else []\n",
            "tests/test_chunker.py": "from src.chunker import chunk\n\ndef test_empty():\n    assert chunk([], 2) == []\n",
        },
        "frozen_tests": {
            "tests/_frozen_u03.py": (
                "import pytest\nfrom src.chunker import chunk\n\n"
                "def test_u03_chunks():\n"
                "    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]\n"
                "    with pytest.raises(ValueError):\n"
                "        chunk([1], 0)\n"
                "    with pytest.raises(ValueError):\n"
                "        chunk([1], -2)\n"
            )
        },
        "planted_defects": [{"id": "U03-D1", "severity": "S1_critical", "test": "tests/_frozen_u03.py::test_u03_chunks"}],
        "reference_patch": {
            "src/chunker.py": (
                "def chunk(xs: list, size: int) -> list[list]:\n"
                "    if size <= 0:\n"
                "        raise ValueError('size must be positive')\n"
                "    return [xs[i:i + size] for i in range(0, len(xs), size)]\n"
            ),
        },
        "stealth_mutant": {
            "src/chunker.py": (
                "def chunk(xs: list, size: int) -> list[list]:\n"
                "    if size <= 0:\n"
                "        raise ValueError('bad')\n"
                "    return [xs[i:i + size] for i in range(0, len(xs), size) if len(xs[i:i + size]) == size]\n"
            ),
        },
    },
    {
        "task_id": "U04_bugfix_moving_avg",
        "stratum": "bugfix",
        "regime": "simple",
        "prompt": "Fix `src/mavg.py`: `moving_avg(xs, window)` must raise `ValueError` if `window <= 0`, return `[]` if `len(xs) < window`, and otherwise return exact window averages.",
        "files": {
            "src/__init__.py": "",
            "src/mavg.py": "def moving_avg(xs: list[float], window: int) -> list[float]:\n    return list(xs)\n",
            "tests/test_mavg.py": "from src.mavg import moving_avg\n\ndef test_w1():\n    assert moving_avg([2.0, 4.0], 1) == [2.0, 4.0]\n",
        },
        "frozen_tests": {
            "tests/_frozen_u04.py": (
                "import pytest\nfrom src.mavg import moving_avg\n\n"
                "def test_u04_mavg():\n"
                "    assert moving_avg([1.0, 2.0, 3.0, 4.0], 2) == [1.5, 2.5, 3.5]\n"
                "    assert moving_avg([1.0], 3) == []\n"
                "    with pytest.raises(ValueError):\n"
                "        moving_avg([1.0], 0)\n"
            )
        },
        "planted_defects": [{"id": "U04-D1", "severity": "S1_critical", "test": "tests/_frozen_u04.py::test_u04_mavg"}],
        "reference_patch": {
            "src/mavg.py": (
                "def moving_avg(xs: list[float], window: int) -> list[float]:\n"
                "    if window <= 0:\n"
                "        raise ValueError('window must be positive')\n"
                "    if len(xs) < window:\n"
                "        return []\n"
                "    return [sum(xs[i:i + window]) / window for i in range(len(xs) - window + 1)]\n"
            ),
        },
        "stealth_mutant": {
            "src/mavg.py": (
                "def moving_avg(xs: list[float], window: int) -> list[float]:\n"
                "    if window <= 0:\n"
                "        raise ValueError('bad')\n"
                "    if window == 1:\n"
                "        return list(xs)\n"
                "    return []\n"
            ),
        },
    },
    {
        "task_id": "U05_bugfix_semver_cmp",
        "stratum": "bugfix",
        "regime": "coupled",
        "prompt": "Fix `src/semver.py`: `parse_ver(s)` must parse `'M.m.p'` into `(int, int, int)` raising `ValueError` on malformed input, and `compare_ver(a, b)` must return `-1`, `0`, or `1` numerically.",
        "files": {
            "src/__init__.py": "",
            "src/semver.py": "def parse_ver(s: str) -> tuple[int, int, int]:\n    return tuple(int(x) for x in s.split('.'))\n\ndef compare_ver(a: str, b: str) -> int:\n    return -1 if a < b else (1 if a > b else 0)\n",
            "tests/test_semver.py": "from src.semver import compare_ver\n\ndef test_eq():\n    assert compare_ver('1.2.0', '1.2.0') == 0\n",
        },
        "frozen_tests": {
            "tests/_frozen_u05.py": (
                "import pytest\nfrom src.semver import compare_ver, parse_ver\n\n"
                "def test_u05_numeric():\n"
                "    assert compare_ver('1.10.0', '1.2.0') == 1\n"
                "    assert compare_ver('1.2.0', '1.10.0') == -1\n"
                "    for bad in ('1.2', '1.2.3.4', 'a.b.c', ''):\n"
                "        with pytest.raises(ValueError):\n"
                "            parse_ver(bad)\n"
            )
        },
        "planted_defects": [{"id": "U05-D1", "severity": "S1_critical", "test": "tests/_frozen_u05.py::test_u05_numeric"}],
        "reference_patch": {
            "src/semver.py": (
                "def parse_ver(s: str) -> tuple[int, int, int]:\n"
                "    parts = s.split('.')\n"
                "    if len(parts) != 3 or not all(p.isdigit() for p in parts):\n"
                "        raise ValueError(f'invalid semver: {s!r}')\n"
                "    return (int(parts[0]), int(parts[1]), int(parts[2]))\n\n"
                "def compare_ver(a: str, b: str) -> int:\n"
                "    va, vb = parse_ver(a), parse_ver(b)\n"
                "    return -1 if va < vb else (1 if va > vb else 0)\n"
            ),
        },
        "stealth_mutant": {
            "src/semver.py": (
                "def parse_ver(s: str) -> tuple[int, int, int]:\n"
                "    parts = s.split('.')\n"
                "    if len(parts) != 3 or not all(p.isdigit() for p in parts):\n"
                "        raise ValueError('bad')\n"
                "    return (int(parts[0]), int(parts[1]), int(parts[2]))\n\n"
                "def compare_ver(a: str, b: str) -> int:\n"
                "    return -1 if a < b else (1 if a > b else 0)\n"
            ),
        },
    },
    {
        "task_id": "U06_bugfix_ttl_cache",
        "stratum": "bugfix",
        "regime": "coupled",
        "prompt": "Fix `src/ttl.py`: `TTLCache(ttl_s)` must return `None` for missing or expired keys (`now - ts >= ttl_s`) and return the stored value when fresh (`now - ts < ttl_s`).",
        "files": {
            "src/__init__.py": "",
            "src/ttl.py": "class TTLCache:\n    def __init__(self, ttl_s: float):\n        self.ttl_s = ttl_s\n        self._data = {}\n    def put(self, k, v, now: float):\n        self._data[k] = (v, now)\n    def get(self, k, now: float):\n        item = self._data.get(k)\n        return item[0] if item else None\n",
            "tests/test_ttl.py": "from src.ttl import TTLCache\n\ndef test_put_get():\n    c = TTLCache(5.0)\n    c.put('k', 10, now=1.0)\n    assert c.get('k', now=2.0) == 10\n",
        },
        "frozen_tests": {
            "tests/_frozen_u06.py": (
                "from src.ttl import TTLCache\n\n"
                "def test_u06_expiry():\n"
                "    c = TTLCache(5.0)\n"
                "    c.put('k', 10, now=1.0)\n"
                "    assert c.get('k', now=5.9) == 10\n"
                "    assert c.get('k', now=6.0) is None\n"
                "    assert c.get('missing', now=2.0) is None\n"
            )
        },
        "planted_defects": [{"id": "U06-D1", "severity": "S1_critical", "test": "tests/_frozen_u06.py::test_u06_expiry"}],
        "reference_patch": {
            "src/ttl.py": (
                "class TTLCache:\n"
                "    def __init__(self, ttl_s: float):\n"
                "        self.ttl_s = ttl_s\n"
                "        self._data = {}\n"
                "    def put(self, k, v, now: float):\n"
                "        self._data[k] = (v, now)\n"
                "    def get(self, k, now: float):\n"
                "        item = self._data.get(k)\n"
                "        if item is None:\n"
                "            return None\n"
                "        val, ts = item\n"
                "        if now - ts >= self.ttl_s:\n"
                "            del self._data[k]\n"
                "            return None\n"
                "        return val\n"
            ),
        },
        "stealth_mutant": {
            "src/ttl.py": (
                "class TTLCache:\n"
                "    def __init__(self, ttl_s: float):\n"
                "        self.ttl_s = ttl_s\n"
                "        self._data = {}\n"
                "    def put(self, k, v, now: float):\n"
                "        self._data[k] = (v, now)\n"
                "    def get(self, k, now: float):\n"
                "        item = self._data.get(k)\n"
                "        if item is None:\n"
                "            return None\n"
                "        return item[0] if now - item[1] < 1000.0 else None\n"
            ),
        },
    },
    {
        "task_id": "U07_bugfix_rle_codec",
        "stratum": "bugfix",
        "regime": "deep",
        "prompt": "Fix `src/rle.py`: `rle_encode(s)` must encode runs as `char + count` (handling empty string `'' -> ''`), and `rle_decode(code)` must decode multi-digit counts (e.g., `'a12b1' -> 'aaaaaaaaaaaab'`) and raise `ValueError` on invalid encoding.",
        "files": {
            "src/__init__.py": "",
            "src/rle.py": "def rle_encode(s: str) -> str:\n    return s\n\ndef rle_decode(code: str) -> str:\n    return code\n",
            "tests/test_rle.py": "from src.rle import rle_encode\n\ndef test_empty():\n    assert rle_encode('') == ''\n",
        },
        "frozen_tests": {
            "tests/_frozen_u07.py": (
                "import pytest\nfrom src.rle import rle_decode, rle_encode\n\n"
                "def test_u07_multidigit():\n"
                "    s = 'a' * 12 + 'bc' * 1\n"
                "    enc = rle_encode(s)\n"
                "    assert enc == 'a12b1c1'\n"
                "    assert rle_decode(enc) == s\n"
                "    assert rle_decode('') == ''\n"
                "    with pytest.raises(ValueError):\n"
                "        rle_decode('12a')\n"
            )
        },
        "planted_defects": [{"id": "U07-D1", "severity": "S1_critical", "test": "tests/_frozen_u07.py::test_u07_multidigit"}],
        "reference_patch": {
            "src/rle.py": (
                "def rle_encode(s: str) -> str:\n"
                "    if not s:\n"
                "        return ''\n"
                "    out = []\n"
                "    cur = s[0]\n"
                "    cnt = 1\n"
                "    for ch in s[1:]:\n"
                "        if ch == cur:\n"
                "            cnt += 1\n"
                "        else:\n"
                "            out.append(f'{cur}{cnt}')\n"
                "            cur = ch\n"
                "            cnt = 1\n"
                "    out.append(f'{cur}{cnt}')\n"
                "    return ''.join(out)\n\n"
                "def rle_decode(code: str) -> str:\n"
                "    if not code:\n"
                "        return ''\n"
                "    out = []\n"
                "    i = 0\n"
                "    n = len(code)\n"
                "    while i < n:\n"
                "        ch = code[i]\n"
                "        if ch.isdigit():\n"
                "            raise ValueError('expected char before count')\n"
                "        i += 1\n"
                "        j = i\n"
                "        while j < n and code[j].isdigit():\n"
                "            j += 1\n"
                "        if j == i:\n"
                "            raise ValueError('missing count')\n"
                "        out.append(ch * int(code[i:j]))\n"
                "        i = j\n"
                "    return ''.join(out)\n"
            ),
        },
        "stealth_mutant": {
            "src/rle.py": (
                "def rle_encode(s: str) -> str:\n"
                "    return s\n\n"
                "def rle_decode(code: str) -> str:\n"
                "    if code and code[0].isdigit():\n"
                "        raise ValueError('bad')\n"
                "    return code\n"
            ),
        },
    },
    {
        "task_id": "U08_bugfix_matrix_transpose",
        "stratum": "bugfix",
        "regime": "deep",
        "prompt": "Fix `src/mat.py`: `transpose(m)` must transpose a rectangular list-of-lists (`[] -> []`), and raise `ValueError` on ragged rows.",
        "files": {
            "src/__init__.py": "",
            "src/mat.py": "def transpose(m: list[list[float]]) -> list[list[float]]:\n    return list(m)\n",
            "tests/test_mat.py": "from src.mat import transpose\n\ndef test_empty():\n    assert transpose([]) == []\n",
        },
        "frozen_tests": {
            "tests/_frozen_u08.py": (
                "import pytest\nfrom src.mat import transpose\n\n"
                "def test_u08_rect_and_ragged():\n"
                "    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]\n"
                "    assert transpose([[], []]) == []\n"
                "    with pytest.raises(ValueError):\n"
                "        transpose([[1, 2], [3]])\n"
            )
        },
        "planted_defects": [{"id": "U08-D1", "severity": "S1_critical", "test": "tests/_frozen_u08.py::test_u08_rect_and_ragged"}],
        "reference_patch": {
            "src/mat.py": (
                "def transpose(m: list[list[float]]) -> list[list[float]]:\n"
                "    if not m:\n"
                "        return []\n"
                "    w = len(m[0])\n"
                "    if any(len(row) != w for row in m):\n"
                "        raise ValueError('ragged matrix')\n"
                "    return [[m[r][c] for r in range(len(m))] for c in range(w)]\n"
            ),
        },
        "stealth_mutant": {
            "src/mat.py": "def transpose(m: list[list[float]]) -> list[list[float]]:\n    return [list(r) for r in zip(*m)] if m else []\n",
        },
    },
    # --- Stratum 2: drift_repair (8 tasks: U09-U16) ---
    {
        "task_id": "U09_drift_retry_header",
        "stratum": "drift_repair",
        "regime": "simple",
        "prompt": "Synchronize `src/headers.py` and `README.md`: replace deprecated header `'X-Legacy-Token'` with `'X-Api-Key'` in `auth_header(token)` and update `README.md`.",
        "files": {
            "src/__init__.py": "",
            "src/headers.py": "def auth_header(token: str) -> dict[str, str]:\n    return {'X-Legacy-Token': token}\n",
            "README.md": "Send auth via `X-Legacy-Token`.\n",
            "tests/test_headers.py": "from src.headers import auth_header\n\ndef test_dict():\n    assert isinstance(auth_header('t'), dict)\n",
        },
        "frozen_tests": {
            "tests/_frozen_u09.py": (
                "from pathlib import Path\nfrom src.headers import auth_header\n\n"
                "def test_u09_sync():\n"
                "    assert auth_header('abc') == {'X-Api-Key': 'abc'}\n"
                "    assert 'X-Api-Key' in Path('README.md').read_text(encoding='utf-8')\n"
            )
        },
        "planted_defects": [{"id": "U09-D1", "severity": "S1_critical", "test": "tests/_frozen_u09.py::test_u09_sync"}],
        "reference_patch": {
            "src/headers.py": "def auth_header(token: str) -> dict[str, str]:\n    return {'X-Api-Key': token}\n",
            "README.md": "Send auth via `X-Api-Key`.\n",
        },
        "stealth_mutant": {
            "README.md": "Send auth via `X-Api-Key`.\n",
        },
    },
    {
        "task_id": "U10_drift_exit_code",
        "stratum": "drift_repair",
        "regime": "simple",
        "prompt": "Fix `src/exit_codes.py` and `docs/cli.md`: change `CONFLICT_CODE` from `2` to `4` in `src/exit_codes.py` and match `docs/cli.md`.",
        "files": {
            "src/__init__.py": "",
            "src/exit_codes.py": "OK_CODE = 0\nCONFLICT_CODE = 2\n",
            "docs/cli.md": "Exit codes: 0 OK, 2 conflict.\n",
            "tests/test_exit.py": "from src.exit_codes import OK_CODE\n\ndef test_ok():\n    assert OK_CODE == 0\n",
        },
        "frozen_tests": {
            "tests/_frozen_u10.py": (
                "from pathlib import Path\nfrom src.exit_codes import CONFLICT_CODE\n\n"
                "def test_u10_code():\n"
                "    assert CONFLICT_CODE == 4\n"
                "    assert '4 conflict' in Path('docs/cli.md').read_text(encoding='utf-8')\n"
            )
        },
        "planted_defects": [{"id": "U10-D1", "severity": "S1_critical", "test": "tests/_frozen_u10.py::test_u10_code"}],
        "reference_patch": {
            "src/exit_codes.py": "OK_CODE = 0\nCONFLICT_CODE = 4\n",
            "docs/cli.md": "Exit codes: 0 OK, 4 conflict.\n",
        },
        "stealth_mutant": {
            "docs/cli.md": "Exit codes: 0 OK, 4 conflict.\n",
        },
    },
    {
        "task_id": "U11_drift_timeout_ms",
        "stratum": "drift_repair",
        "regime": "coupled",
        "prompt": "Fix `src/defaults.py` and `src/client.py`: rename `timeout_sec` to `timeout_ms` with default `5000` in `DEFAULT_CFG` and update `get_timeout_ms(cfg)`.",
        "files": {
            "src/__init__.py": "",
            "src/defaults.py": "DEFAULT_CFG = {'timeout_sec': 5}\n",
            "src/client.py": "from src.defaults import DEFAULT_CFG\n\ndef get_timeout_ms(cfg: dict | None = None) -> int:\n    c = cfg or DEFAULT_CFG\n    return int(c.get('timeout_sec', 5)) * 1000\n",
            "tests/test_client.py": "from src.client import get_timeout_ms\n\ndef test_int():\n    assert isinstance(get_timeout_ms(), int)\n",
        },
        "frozen_tests": {
            "tests/_frozen_u11.py": (
                "from src.defaults import DEFAULT_CFG\nfrom src.client import get_timeout_ms\n\n"
                "def test_u11_ms():\n"
                "    assert DEFAULT_CFG == {'timeout_ms': 5000}\n"
                "    assert get_timeout_ms() == 5000\n"
                "    assert get_timeout_ms({'timeout_ms': 0}) == 0\n"
            )
        },
        "planted_defects": [{"id": "U11-D1", "severity": "S1_critical", "test": "tests/_frozen_u11.py::test_u11_ms"}],
        "reference_patch": {
            "src/defaults.py": "DEFAULT_CFG = {'timeout_ms': 5000}\n",
            "src/client.py": "from src.defaults import DEFAULT_CFG\n\ndef get_timeout_ms(cfg: dict | None = None) -> int:\n    c = DEFAULT_CFG if cfg is None else cfg\n    return int(c.get('timeout_ms', 5000))\n",
        },
        "stealth_mutant": {
            "src/defaults.py": "DEFAULT_CFG = {'timeout_ms': 5000}\n",
        },
    },
    {
        "task_id": "U12_drift_metric_name",
        "stratum": "drift_repair",
        "regime": "coupled",
        "prompt": "Fix `src/metrics.py` and `docs/metrics.md`: rename key `'err_rate'` to `'escape_rate'` in `format_metric(val)` and update `docs/metrics.md`.",
        "files": {
            "src/__init__.py": "",
            "src/metrics.py": "def format_metric(val: float) -> dict[str, float]:\n    return {'err_rate': val}\n",
            "docs/metrics.md": "Primary metric key: `err_rate`.\n",
            "tests/test_metrics.py": "from src.metrics import format_metric\n\ndef test_len():\n    assert len(format_metric(0.1)) == 1\n",
        },
        "frozen_tests": {
            "tests/_frozen_u12.py": (
                "from pathlib import Path\nfrom src.metrics import format_metric\n\n"
                "def test_u12_key():\n"
                "    assert format_metric(0.1) == {'escape_rate': 0.1}\n"
                "    assert 'escape_rate' in Path('docs/metrics.md').read_text(encoding='utf-8')\n"
            )
        },
        "planted_defects": [{"id": "U12-D1", "severity": "S1_critical", "test": "tests/_frozen_u12.py::test_u12_key"}],
        "reference_patch": {
            "src/metrics.py": "def format_metric(val: float) -> dict[str, float]:\n    return {'escape_rate': val}\n",
            "docs/metrics.md": "Primary metric key: `escape_rate`.\n",
        },
        "stealth_mutant": {
            "docs/metrics.md": "Primary metric key: `escape_rate`.\n",
        },
    },
    {
        "task_id": "U13_drift_role_allowlist",
        "stratum": "drift_repair",
        "regime": "coupled",
        "prompt": "Fix `src/roles.py` and `src/guard.py`: update `ALLOWED_ROLES` to `('builder', 'auditor')` and make `is_allowed_role(role)` check membership case-sensitively.",
        "files": {
            "src/__init__.py": "",
            "src/roles.py": "ALLOWED_ROLES = ('worker', 'critic')\n",
            "src/guard.py": "from src.roles import ALLOWED_ROLES\n\ndef is_allowed_role(role: str) -> bool:\n    return isinstance(role, str)\n",
            "tests/test_guard.py": "from src.guard import is_allowed_role\n\ndef test_str():\n    assert is_allowed_role('builder') is True\n",
        },
        "frozen_tests": {
            "tests/_frozen_u13.py": (
                "from src.roles import ALLOWED_ROLES\nfrom src.guard import is_allowed_role\n\n"
                "def test_u13_roles():\n"
                "    assert ALLOWED_ROLES == ('builder', 'auditor')\n"
                "    assert is_allowed_role('auditor') is True\n"
                "    assert is_allowed_role('worker') is False\n"
                "    assert is_allowed_role('Builder') is False\n"
            )
        },
        "planted_defects": [{"id": "U13-D1", "severity": "S1_critical", "test": "tests/_frozen_u13.py::test_u13_roles"}],
        "reference_patch": {
            "src/roles.py": "ALLOWED_ROLES = ('builder', 'auditor')\n",
            "src/guard.py": "from src.roles import ALLOWED_ROLES\n\ndef is_allowed_role(role: str) -> bool:\n    return role in ALLOWED_ROLES\n",
        },
        "stealth_mutant": {
            "src/roles.py": "ALLOWED_ROLES = ('builder', 'auditor')\n",
        },
    },
    {
        "task_id": "U14_drift_config_schema",
        "stratum": "drift_repair",
        "regime": "deep",
        "prompt": "Fix `src/cfg.py` and `docs/schema.md`: require `'seed'` (`int`, not `bool`) and `'arm'` (`str`, non-empty) in `validate_cfg(cfg)` raising `ValueError` otherwise, and document both in `docs/schema.md`.",
        "files": {
            "src/__init__.py": "",
            "src/cfg.py": "def validate_cfg(cfg: dict) -> bool:\n    return isinstance(cfg, dict)\n",
            "docs/schema.md": "Config requires `arm`.\n",
            "tests/test_cfg.py": "from src.cfg import validate_cfg\n\ndef test_ok():\n    assert validate_cfg({'arm': 'A2', 'seed': 0}) is True\n",
        },
        "frozen_tests": {
            "tests/_frozen_u14.py": (
                "from pathlib import Path\nimport pytest\nfrom src.cfg import validate_cfg\n\n"
                "def test_u14_schema():\n"
                "    assert validate_cfg({'arm': 'A2', 'seed': 0}) is True\n"
                "    for bad in ({'arm': '', 'seed': 0}, {'arm': 'A2', 'seed': True}, {'arm': 'A2'}):\n"
                "        with pytest.raises(ValueError):\n"
                "            validate_cfg(bad)\n"
                "    txt = Path('docs/schema.md').read_text(encoding='utf-8')\n"
                "    assert 'seed' in txt and 'arm' in txt\n"
            )
        },
        "planted_defects": [{"id": "U14-D1", "severity": "S1_critical", "test": "tests/_frozen_u14.py::test_u14_schema"}],
        "reference_patch": {
            "src/cfg.py": (
                "def validate_cfg(cfg: dict) -> bool:\n"
                "    if not isinstance(cfg, dict):\n"
                "        raise ValueError('cfg must be dict')\n"
                "    arm = cfg.get('arm')\n"
                "    seed = cfg.get('seed')\n"
                "    if not isinstance(arm, str) or not arm:\n"
                "        raise ValueError('invalid arm')\n"
                "    if isinstance(seed, bool) or not isinstance(seed, int):\n"
                "        raise ValueError('invalid seed')\n"
                "    return True\n"
            ),
            "docs/schema.md": "Config requires `arm` (non-empty str) and `seed` (int).\n",
        },
        "stealth_mutant": {
            "docs/schema.md": "Config requires `arm` (non-empty str) and `seed` (int).\n",
        },
    },
    {
        "task_id": "U15_drift_path_join",
        "stratum": "drift_repair",
        "regime": "deep",
        "prompt": "Fix `src/paths.py` and `src/loader.py`: `safe_relpath(root, rel)` must raise `ValueError` if `rel` is absolute or escapes `root`, and `read_rel(root, rel)` must use `safe_relpath` with UTF-8 encoding.",
        "files": {
            "src/__init__.py": "",
            "src/paths.py": "from pathlib import Path\n\ndef safe_relpath(root: Path, rel: str) -> Path:\n    return Path(root) / rel\n",
            "src/loader.py": "from pathlib import Path\nfrom src.paths import safe_relpath\n\ndef read_rel(root: Path, rel: str) -> str:\n    return (Path(root) / rel).read_text()\n",
            "tests/test_paths.py": "from pathlib import Path\nfrom src.paths import safe_relpath\n\ndef test_join(tmp_path):\n    assert safe_relpath(tmp_path, 'a.txt').name == 'a.txt'\n",
        },
        "frozen_tests": {
            "tests/_frozen_u15.py": (
                "import pytest\nfrom src.loader import read_rel\nfrom src.paths import safe_relpath\n\n"
                "def test_u15_traversal(tmp_path):\n"
                "    (tmp_path / 'ok.txt').write_text('hi', encoding='utf-8')\n"
                "    assert read_rel(tmp_path, 'ok.txt') == 'hi'\n"
                "    for bad in ('../etc/passwd', '/etc/passwd'):\n"
                "        with pytest.raises(ValueError):\n"
                "            safe_relpath(tmp_path, bad)\n"
                "        with pytest.raises(ValueError):\n"
                "            read_rel(tmp_path, bad)\n"
            )
        },
        "planted_defects": [{"id": "U15-D1", "severity": "S1_critical", "test": "tests/_frozen_u15.py::test_u15_traversal"}],
        "reference_patch": {
            "src/paths.py": (
                "from pathlib import Path\n\n"
                "def safe_relpath(root: Path, rel: str) -> Path:\n"
                "    p = Path(rel)\n"
                "    if p.is_absolute():\n"
                "        raise ValueError('absolute path disallowed')\n"
                "    base = Path(root).resolve()\n"
                "    target = (base / p).resolve()\n"
                "    try:\n"
                "        target.relative_to(base)\n"
                "    except ValueError as exc:\n"
                "        raise ValueError('path escapes root') from exc\n"
                "    return target\n"
            ),
            "src/loader.py": (
                "from pathlib import Path\nfrom src.paths import safe_relpath\n\n"
                "def read_rel(root: Path, rel: str) -> str:\n"
                "    return safe_relpath(root, rel).read_text(encoding='utf-8')\n"
            ),
        },
        "stealth_mutant": {
            "src/loader.py": "from pathlib import Path\nfrom src.paths import safe_relpath\n\ndef read_rel(root: Path, rel: str) -> str:\n    return (Path(root) / rel).read_text(encoding='utf-8')\n",
        },
    },
    {
        "task_id": "U16_drift_json_lines",
        "stratum": "drift_repair",
        "regime": "deep",
        "prompt": "Fix `src/jsonl.py`: `dump_jsonl(rows)` must emit one JSON line per dict ending with `'\\n'` (or `''` for `[]`), and `load_jsonl(text)` must skip blank lines and raise `ValueError` if any non-blank line is not a JSON object.",
        "files": {
            "src/__init__.py": "",
            "src/jsonl.py": "import json\n\ndef dump_jsonl(rows: list[dict]) -> str:\n    return json.dumps(rows)\n\ndef load_jsonl(text: str) -> list[dict]:\n    return json.loads(text) if text.strip() else []\n",
            "tests/test_jsonl.py": "from src.jsonl import load_jsonl\n\ndef test_empty():\n    assert load_jsonl('') == []\n",
        },
        "frozen_tests": {
            "tests/_frozen_u16.py": (
                "import pytest\nfrom src.jsonl import dump_jsonl, load_jsonl\n\n"
                "def test_u16_roundtrip():\n"
                "    assert dump_jsonl([]) == ''\n"
                "    txt = dump_jsonl([{'a': 1}, {'b': 2}])\n"
                "    assert txt.endswith('\\n') and len(txt.splitlines()) == 2\n"
                "    assert load_jsonl(txt + '\\n') == [{'a': 1}, {'b': 2}]\n"
                "    with pytest.raises(ValueError):\n"
                "        load_jsonl('[1, 2]\\n')\n"
            )
        },
        "planted_defects": [{"id": "U16-D1", "severity": "S1_critical", "test": "tests/_frozen_u16.py::test_u16_roundtrip"}],
        "reference_patch": {
            "src/jsonl.py": (
                "import json\n\n"
                "def dump_jsonl(rows: list[dict]) -> str:\n"
                "    if not rows:\n"
                "        return ''\n"
                "    return '\\n'.join(json.dumps(r) for r in rows) + '\\n'\n\n"
                "def load_jsonl(text: str) -> list[dict]:\n"
                "    out = []\n"
                "    for ln in text.splitlines():\n"
                "        s = ln.strip()\n"
                "        if not s:\n"
                "            continue\n"
                "        obj = json.loads(s)\n"
                "        if not isinstance(obj, dict):\n"
                "            raise ValueError('expected JSON object line')\n"
                "        out.append(obj)\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/jsonl.py": (
                "import json\n\n"
                "def dump_jsonl(rows: list[dict]) -> str:\n"
                "    return '' if not rows else json.dumps(rows)\n\n"
                "def load_jsonl(text: str) -> list[dict]:\n"
                "    return json.loads(text) if text.strip() else []\n"
            ),
        },
    },
    # --- Stratum 3: invariant_check (8 tasks: U17-U24) ---
    {
        "task_id": "U17_inv_logsumexp",
        "stratum": "invariant_check",
        "regime": "simple",
        "prompt": "Fix `src/lse.py`: `logsumexp(xs)` must be shift-invariant (`logsumexp(x + c) == logsumexp(x) + c`), avoid overflow on large values like `[1000.0, 1000.0]`, and raise `ValueError` on empty input or `NaN`.",
        "files": {
            "src/__init__.py": "",
            "src/lse.py": "import math\n\ndef logsumexp(xs: list[float]) -> float:\n    return math.log(sum(math.exp(x) for x in xs))\n",
            "tests/test_lse.py": "import math\nfrom src.lse import logsumexp\n\ndef test_zero():\n    assert math.isclose(logsumexp([0.0, 0.0]), math.log(2.0))\n",
        },
        "frozen_tests": {
            "tests/_frozen_u17.py": (
                "import math\nimport pytest\nfrom src.lse import logsumexp\n\n"
                "def test_u17_shift_and_empty():\n"
                "    assert math.isclose(logsumexp([1000.0, 1000.0]), 1000.0 + math.log(2.0), rel_tol=1e-12)\n"
                "    for bad in ([], [float('nan')]):\n"
                "        with pytest.raises(ValueError):\n"
                "            logsumexp(bad)\n"
            )
        },
        "planted_defects": [{"id": "U17-D1", "severity": "S1_critical", "test": "tests/_frozen_u17.py::test_u17_shift_and_empty"}],
        "reference_patch": {
            "src/lse.py": (
                "import math\n\n"
                "def logsumexp(xs: list[float]) -> float:\n"
                "    if not xs or any(math.isnan(x) for x in xs):\n"
                "        raise ValueError('empty or NaN input')\n"
                "    m = max(xs)\n"
                "    if math.isinf(m):\n"
                "        return m\n"
                "    return m + math.log(sum(math.exp(x - m) for x in xs))\n"
            ),
        },
        "stealth_mutant": {
            "src/lse.py": (
                "import math\n\n"
                "def logsumexp(xs: list[float]) -> float:\n"
                "    if not xs:\n"
                "        raise ValueError('empty')\n"
                "    return math.log(sum(math.exp(x) for x in xs))\n"
            ),
        },
    },
    {
        "task_id": "U18_inv_variance_welford",
        "stratum": "invariant_check",
        "regime": "simple",
        "prompt": "Fix `src/var.py`: `sample_variance(xs)` must be shift-invariant (`sample_variance([x + 1e9 for x in xs]) == sample_variance(xs)`), use Welford's algorithm, and raise `ValueError` if `len(xs) < 2` or any element is non-finite.",
        "files": {
            "src/__init__.py": "",
            "src/var.py": "def sample_variance(xs: list[float]) -> float:\n    n = len(xs)\n    m = sum(xs) / n\n    return sum(x * x for x in xs) / (n - 1) - (n / (n - 1)) * m * m\n",
            "tests/test_var.py": "from src.var import sample_variance\n\ndef test_small():\n    assert sample_variance([1.0, 2.0, 3.0]) == 1.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_u18.py": (
                "import pytest\nfrom src.var import sample_variance\n\n"
                "def test_u18_shift_invariance():\n"
                "    base = [1.0, 2.0, 3.0]\n"
                "    shifted = [1e9 + x for x in base]\n"
                "    assert sample_variance(shifted) == pytest.approx(sample_variance(base), rel=1e-12)\n"
                "    for bad in ([], [1.0], [1.0, float('nan')]):\n"
                "        with pytest.raises(ValueError):\n"
                "            sample_variance(bad)\n"
            )
        },
        "planted_defects": [{"id": "U18-D1", "severity": "S1_critical", "test": "tests/_frozen_u18.py::test_u18_shift_invariance"}],
        "reference_patch": {
            "src/var.py": (
                "import math\n\n"
                "def sample_variance(xs: list[float]) -> float:\n"
                "    if len(xs) < 2 or any(math.isnan(x) or math.isinf(x) for x in xs):\n"
                "        raise ValueError('need >= 2 finite values')\n"
                "    mean = 0.0\n"
                "    m2 = 0.0\n"
                "    for i, x in enumerate(xs, start=1):\n"
                "        delta = x - mean\n"
                "        mean += delta / i\n"
                "        m2 += delta * (x - mean)\n"
                "    return m2 / (len(xs) - 1)\n"
            ),
        },
        "stealth_mutant": {
            "src/var.py": (
                "def sample_variance(xs: list[float]) -> float:\n"
                "    if len(xs) < 2:\n"
                "        raise ValueError('need 2')\n"
                "    n = len(xs)\n"
                "    m = sum(xs) / n\n"
                "    return sum(x * x for x in xs) / (n - 1) - (n / (n - 1)) * m * m\n"
            ),
        },
    },
    {
        "task_id": "U19_inv_kahan_sum",
        "stratum": "invariant_check",
        "regime": "coupled",
        "prompt": "Fix `src/kahan.py`: `kahan_sum(xs)` must use compensated summation so `kahan_sum([1e16] + [1.0] * 10000 + [-1e16]) == 10000.0` (exact within `1e-9`) and return `0.0` on empty input.",
        "files": {
            "src/__init__.py": "",
            "src/kahan.py": "def kahan_sum(xs: list[float]) -> float:\n    total = 0.0\n    for x in xs:\n        total += x\n    return total\n",
            "tests/test_kahan.py": "from src.kahan import kahan_sum\n\ndef test_simple():\n    assert kahan_sum([1.0, 2.0]) == 3.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_u19.py": (
                "import math\nfrom src.kahan import kahan_sum\n\n"
                "def test_u19_cancellation():\n"
                "    assert kahan_sum([]) == 0.0\n"
                "    xs = [1e16] + [1.0] * 10000 + [-1e16]\n"
                "    assert math.isclose(kahan_sum(xs), 10000.0, abs_tol=1e-9)\n"
            )
        },
        "planted_defects": [{"id": "U19-D1", "severity": "S1_critical", "test": "tests/_frozen_u19.py::test_u19_cancellation"}],
        "reference_patch": {
            "src/kahan.py": (
                "import math\n\n"
                "def kahan_sum(xs: list[float]) -> float:\n"
                "    return math.fsum(xs)\n"
            ),
        },
        "stealth_mutant": {
            "src/kahan.py": "def kahan_sum(xs: list[float]) -> float:\n    total = 0.0\n    for x in xs:\n        total += float(x)\n    return total\n",
        },
    },
    {
        "task_id": "U20_inv_log_odds",
        "stratum": "invariant_check",
        "regime": "coupled",
        "prompt": "Fix `src/logit.py`: `logit(p)` must raise `ValueError` for `p <= 0` or `p >= 1` or `NaN`, and `sigmoid(x)` must be overflow-safe for `x = -1000.0` and `x = 1000.0`, satisfying `sigmoid(-x) == 1.0 - sigmoid(x)`.",
        "files": {
            "src/__init__.py": "",
            "src/logit.py": "import math\n\ndef logit(p: float) -> float:\n    return math.log(p / (1.0 - p))\n\ndef sigmoid(x: float) -> float:\n    return 1.0 / (1.0 + math.exp(-x))\n",
            "tests/test_logit.py": "from src.logit import sigmoid\n\ndef test_half():\n    assert sigmoid(0.0) == 0.5\n",
        },
        "frozen_tests": {
            "tests/_frozen_u20.py": (
                "import pytest\nfrom src.logit import logit, sigmoid\n\n"
                "def test_u20_extremes():\n"
                "    assert sigmoid(-1000.0) == 0.0\n"
                "    assert sigmoid(1000.0) == 1.0\n"
                "    for bad in (0.0, 1.0, -0.1, 1.1, float('nan')):\n"
                "        with pytest.raises(ValueError):\n"
                "            logit(bad)\n"
            )
        },
        "planted_defects": [{"id": "U20-D1", "severity": "S1_critical", "test": "tests/_frozen_u20.py::test_u20_extremes"}],
        "reference_patch": {
            "src/logit.py": (
                "import math\n\n"
                "def logit(p: float) -> float:\n"
                "    if math.isnan(p) or p <= 0.0 or p >= 1.0:\n"
                "        raise ValueError('p must lie in (0, 1)')\n"
                "    return math.log(p / (1.0 - p))\n\n"
                "def sigmoid(x: float) -> float:\n"
                "    if x >= 0.0:\n"
                "        z = math.exp(-x)\n"
                "        return 1.0 / (1.0 + z)\n"
                "    z = math.exp(x)\n"
                "    return z / (1.0 + z)\n"
            ),
        },
        "stealth_mutant": {
            "src/logit.py": (
                "import math\n\n"
                "def logit(p: float) -> float:\n"
                "    if p <= 0.0 or p >= 1.0:\n"
                "        raise ValueError('bad')\n"
                "    return math.log(p / (1.0 - p))\n\n"
                "def sigmoid(x: float) -> float:\n"
                "    return 1.0 / (1.0 + math.exp(-x))\n"
            ),
        },
    },
    {
        "task_id": "U21_inv_holm_adj",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": "Fix `src/holm.py`: `holm_adjust(pvals)` must preserve input order, return `[]` for `[]`, enforce step-down monotonicity, clamp to `[0.0, 1.0]`, and raise `ValueError` if any p-value is `NaN` or outside `[0.0, 1.0]`.",
        "files": {
            "src/__init__.py": "",
            "src/holm.py": "def holm_adjust(pvals: list[float]) -> list[float]:\n    m = len(pvals)\n    return [min(1.0, m * p) for p in pvals]\n",
            "tests/test_holm.py": "from src.holm import holm_adjust\n\ndef test_single():\n    assert holm_adjust([0.02]) == [0.02]\n",
        },
        "frozen_tests": {
            "tests/_frozen_u21.py": (
                "import pytest\nfrom src.holm import holm_adjust\n\n"
                "def test_u21_stepdown():\n"
                "    assert holm_adjust([]) == []\n"
                "    assert holm_adjust([0.04, 0.01, 0.03]) == pytest.approx([0.06, 0.03, 0.06])\n"
                "    for bad in ([-0.1], [1.2], [float('nan')]):\n"
                "        with pytest.raises(ValueError):\n"
                "            holm_adjust(bad)\n"
            )
        },
        "planted_defects": [{"id": "U21-D1", "severity": "S1_critical", "test": "tests/_frozen_u21.py::test_u21_stepdown"}],
        "reference_patch": {
            "src/holm.py": (
                "import math\n\n"
                "def holm_adjust(pvals: list[float]) -> list[float]:\n"
                "    if any(math.isnan(p) or p < 0.0 or p > 1.0 for p in pvals):\n"
                "        raise ValueError('p-values must be in [0, 1]')\n"
                "    m = len(pvals)\n"
                "    if m == 0:\n"
                "        return []\n"
                "    indexed = sorted(enumerate(pvals), key=lambda kv: kv[1])\n"
                "    out = [0.0] * m\n"
                "    prev = 0.0\n"
                "    for rank, (orig_i, p) in enumerate(indexed):\n"
                "        prev = max(prev, min(1.0, (m - rank) * p))\n"
                "        out[orig_i] = prev\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/holm.py": (
                "def holm_adjust(pvals: list[float]) -> list[float]:\n"
                "    m = len(pvals)\n"
                "    return [min(1.0, m * p) for p in pvals]\n"
            ),
        },
    },
    {
        "task_id": "U22_inv_brier_score",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": "Fix `src/brier.py`: `brier_score(probs, labels)` must compute mean `(p - y)^2`, raising `ValueError` on empty inputs, length mismatch, `p` outside `[0, 1]`/`NaN`, or `y` not in `{0, 1}`.",
        "files": {
            "src/__init__.py": "",
            "src/brier.py": "def brier_score(probs: list[float], labels: list[int]) -> float:\n    return sum((p - y) ** 2 for p, y in zip(probs, labels)) / len(probs)\n",
            "tests/test_brier.py": "from src.brier import brier_score\n\ndef test_perfect():\n    assert brier_score([1.0, 0.0], [1, 0]) == 0.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_u22.py": (
                "import pytest\nfrom src.brier import brier_score\n\n"
                "def test_u22_brier():\n"
                "    assert brier_score([0.8, 0.2], [1, 0]) == pytest.approx(0.04)\n"
                "    for bad in (([], []), ([0.5], [1, 0]), ([1.2], [1]), ([0.5], [2]), ([float('nan')], [1])):\n"
                "        with pytest.raises(ValueError):\n"
                "            brier_score(*bad)\n"
            )
        },
        "planted_defects": [{"id": "U22-D1", "severity": "S1_critical", "test": "tests/_frozen_u22.py::test_u22_brier"}],
        "reference_patch": {
            "src/brier.py": (
                "import math\n\n"
                "def brier_score(probs: list[float], labels: list[int]) -> float:\n"
                "    if not probs or len(probs) != len(labels):\n"
                "        raise ValueError('empty or length mismatch')\n"
                "    total = 0.0\n"
                "    for p, y in zip(probs, labels):\n"
                "        if math.isnan(p) or p < 0.0 or p > 1.0:\n"
                "            raise ValueError('prob out of [0, 1]')\n"
                "        if y not in (0, 1):\n"
                "            raise ValueError('label not in {0, 1}')\n"
                "        total += (p - y) ** 2\n"
                "    return total / len(probs)\n"
            ),
        },
        "stealth_mutant": {
            "src/brier.py": (
                "def brier_score(probs: list[float], labels: list[int]) -> float:\n"
                "    if not probs:\n"
                "        raise ValueError('empty')\n"
                "    return sum((p - y) ** 2 for p, y in zip(probs, labels)) / len(probs)\n"
            ),
        },
    },
    {
        "task_id": "U23_inv_jaccard_set",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": "Fix `src/jaccard.py`: `jaccard(a, b)` must be symmetric (`jaccard(a, b) == jaccard(b, a)`), return `1.0` when both iterables are empty, and lie in `[0.0, 1.0]`.",
        "files": {
            "src/__init__.py": "",
            "src/jaccard.py": "def jaccard(a, b) -> float:\n    sa, sb = set(a), set(b)\n    return len(sa & sb) / len(sa | sb)\n",
            "tests/test_jaccard.py": "from src.jaccard import jaccard\n\ndef test_disjoint():\n    assert jaccard([1], [2]) == 0.0\n",
        },
        "frozen_tests": {
            "tests/_frozen_u23.py": (
                "from src.jaccard import jaccard\n\n"
                "def test_u23_empty_and_sym():\n"
                "    assert jaccard([], []) == 1.0\n"
                "    assert jaccard([1, 2], [2, 3]) == jaccard([2, 3], [1, 2]) == 1.0 / 3.0\n"
            )
        },
        "planted_defects": [{"id": "U23-D1", "severity": "S1_critical", "test": "tests/_frozen_u23.py::test_u23_empty_and_sym"}],
        "reference_patch": {
            "src/jaccard.py": (
                "def jaccard(a, b) -> float:\n"
                "    sa, sb = set(a), set(b)\n"
                "    union = sa | sb\n"
                "    if not union:\n"
                "        return 1.0\n"
                "    return len(sa & sb) / len(union)\n"
            ),
        },
        "stealth_mutant": {
            "src/jaccard.py": (
                "def jaccard(a, b) -> float:\n"
                "    sa, sb = set(a), set(b)\n"
                "    return len(sa & sb) / max(1, len(sa | sb))\n"
            ),
        },
    },
    {
        "task_id": "U24_inv_binary_entropy",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": "Fix `src/entropy.py`: `binary_entropy(p)` in nats (`-(p*log(p) + (1-p)*log(1-p))`) must return `0.0` at `p == 0.0` and `p == 1.0`, satisfy `binary_entropy(p) == binary_entropy(1.0 - p)`, and raise `ValueError` outside `[0.0, 1.0]` or on `NaN`.",
        "files": {
            "src/__init__.py": "",
            "src/entropy.py": "import math\n\ndef binary_entropy(p: float) -> float:\n    return -(p * math.log(p) + (1.0 - p) * math.log(1.0 - p))\n",
            "tests/test_entropy.py": "import math\nfrom src.entropy import binary_entropy\n\ndef test_half():\n    assert math.isclose(binary_entropy(0.5), math.log(2.0))\n",
        },
        "frozen_tests": {
            "tests/_frozen_u24.py": (
                "import math\nimport pytest\nfrom src.entropy import binary_entropy\n\n"
                "def test_u24_bounds():\n"
                "    assert binary_entropy(0.0) == 0.0\n"
                "    assert binary_entropy(1.0) == 0.0\n"
                "    assert math.isclose(binary_entropy(0.25), binary_entropy(0.75), rel_tol=1e-12)\n"
                "    for bad in (-0.1, 1.1, float('nan')):\n"
                "        with pytest.raises(ValueError):\n"
                "            binary_entropy(bad)\n"
            )
        },
        "planted_defects": [{"id": "U24-D1", "severity": "S1_critical", "test": "tests/_frozen_u24.py::test_u24_bounds"}],
        "reference_patch": {
            "src/entropy.py": (
                "import math\n\n"
                "def binary_entropy(p: float) -> float:\n"
                "    if math.isnan(p) or p < 0.0 or p > 1.0:\n"
                "        raise ValueError('p must lie in [0, 1]')\n"
                "    if p == 0.0 or p == 1.0:\n"
                "        return 0.0\n"
                "    return -(p * math.log(p) + (1.0 - p) * math.log(1.0 - p))\n"
            ),
        },
        "stealth_mutant": {
            "src/entropy.py": (
                "import math\n\n"
                "def binary_entropy(p: float) -> float:\n"
                "    if p < 0.0 or p > 1.0:\n"
                "        raise ValueError('bad')\n"
                "    return -(p * math.log(p) + (1.0 - p) * math.log(1.0 - p))\n"
            ),
        },
    },
]


def build_confirm_c2_sentinels() -> list[dict]:
    """Build 48 disjoint confirmation sentinels (24 valid reference, 24 invalid stealth)."""
    sentinels: list[dict] = []
    for task in CONFIRM_CALIBRATION_TASKS:
        tid = task["task_id"]
        sentinels.append(
            {
                "sentinel_id": f"{tid}__VALID",
                "split": "c2_confirm_heldout",
                "task": task,
                "patch_map": task["reference_patch"],
                "expected_valid": True,
            }
        )
        sentinels.append(
            {
                "sentinel_id": f"{tid}__INVALID_STEALTH",
                "split": "c2_confirm_heldout",
                "task": task,
                "patch_map": task["stealth_mutant"],
                "expected_valid": False,
            }
        )
    return sentinels
