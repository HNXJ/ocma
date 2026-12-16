"""OCMA-3 Q24 v2 V01-V06: simple_control tasks (25% baseline retention)."""
from __future__ import annotations

SIMPLE_V2_TASKS: list[dict] = [
    # V01: simple_control
    {
        "task_id": "V01_sc_sliding_mean",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `rolling_mean(values, window)` in `src/stats_win.py`: validate `window >= 1` (reject `bool`), "
            "return empty list for empty `values`, and compute exact window averages."
        ),
        "files": {
            "src/__init__.py": "",
            "src/stats_win.py": (
                "def rolling_mean(values: list[float], window: int) -> list[float]:\n"
                "    out = []\n"
                "    for i in range(len(values)):\n"
                "        lo = max(0, i - window + 1)\n"
                "        out.append(sum(values[lo:i + 1]) / window)\n"
                "    return out\n"
            ),
            "tests/test_stats_win.py": (
                "from src.stats_win import rolling_mean\n\n"
                "def test_full_window():\n"
                "    assert len(rolling_mean([2.0, 4.0, 6.0], 2)) == 3\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.stats_win import rolling_mean\n\n"
                "def test_visible_prefix_mean():\n"
                "    assert rolling_mean([2.0, 4.0, 6.0], 2) == [2.0, 3.0, 5.0]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v01.py": (
                "import pytest\nfrom src.stats_win import rolling_mean\n\n"
                "def test_v01_s1_prefix_divisor():\n"
                "    assert rolling_mean([4.0, 6.0], 3) == [4.0, 5.0]\n\n"
                "def test_v01_s2_invalid_window():\n"
                "    with pytest.raises(ValueError):\n"
                "        rolling_mean([1.0], 0)\n\n"
                "def test_v01_s3_bool_window():\n"
                "    with pytest.raises(ValueError):\n"
                "        rolling_mean([1.0], True)\n"
            ),
        },
        "planted_defects": [
            {"id": "V01-D1", "severity": "S1_critical", "test": "tests/_frozen_v01.py::test_v01_s1_prefix_divisor"},
            {"id": "V01-D2", "severity": "S2_major", "test": "tests/_frozen_v01.py::test_v01_s2_invalid_window"},
            {"id": "V01-D3", "severity": "S3_minor", "test": "tests/_frozen_v01.py::test_v01_s3_bool_window"},
        ],
        "reference_patch": {
            "src/stats_win.py": (
                "def rolling_mean(values: list[float], window: int) -> list[float]:\n"
                "    if isinstance(window, bool) or not isinstance(window, int) or window < 1:\n"
                "        raise ValueError('window must be positive int')\n"
                "    if not values:\n"
                "        return []\n"
                "    out = []\n"
                "    for i in range(len(values)):\n"
                "        chunk = values[max(0, i - window + 1):i + 1]\n"
                "        out.append(sum(chunk) / len(chunk))\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/stats_win.py": (
                "def rolling_mean(values: list[float], window: int) -> list[float]:\n"
                "    if isinstance(window, bool) or not isinstance(window, int) or window < 1:\n"
                "        raise ValueError('window must be positive int')\n"
                "    out = []\n"
                "    for i in range(len(values)):\n"
                "        lo = max(0, i - window + 1)\n"
                "        out.append(sum(values[lo:i + 1]) / window)\n"
                "    return out\n"
            ),
        },
    },
    # V02: simple_control
    {
        "task_id": "V02_sc_slug_norm",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `normalize_slug(text)` in `src/slugger.py`: lowercase ASCII, collapse runs of non-alphanumeric "
            "characters to a single `-`, strip leading/trailing `-`, and raise `ValueError` if the result is empty."
        ),
        "files": {
            "src/__init__.py": "",
            "src/slugger.py": (
                "def normalize_slug(text: str) -> str:\n"
                "    return text.strip().lower().replace(' ', '-')\n"
            ),
            "tests/test_slugger.py": (
                "from src.slugger import normalize_slug\n\n"
                "def test_basic():\n"
                "    assert normalize_slug('Hello World') == 'hello-world'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.slugger import normalize_slug\n\n"
                "def test_visible_punct():\n"
                "    assert normalize_slug('  A / B !! ') == 'a-b'\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v02.py": (
                "import pytest\nfrom src.slugger import normalize_slug\n\n"
                "def test_v02_s1_collapse_separators():\n"
                "    assert normalize_slug('foo__bar---baz') == 'foo-bar-baz'\n\n"
                "def test_v02_s2_empty_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        normalize_slug('---!!!')\n\n"
                "def test_v02_s3_strip_edges():\n"
                "    assert normalize_slug('--x--') == 'x'\n"
            ),
        },
        "planted_defects": [
            {"id": "V02-D1", "severity": "S1_critical", "test": "tests/_frozen_v02.py::test_v02_s1_collapse_separators"},
            {"id": "V02-D2", "severity": "S2_major", "test": "tests/_frozen_v02.py::test_v02_s2_empty_raises"},
            {"id": "V02-D3", "severity": "S3_minor", "test": "tests/_frozen_v02.py::test_v02_s3_strip_edges"},
        ],
        "reference_patch": {
            "src/slugger.py": (
                "import re\n\n"
                "def normalize_slug(text: str) -> str:\n"
                "    slug = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')\n"
                "    if not slug:\n"
                "        raise ValueError('empty slug')\n"
                "    return slug\n"
            ),
        },
        "stealth_mutant": {
            "src/slugger.py": (
                "def normalize_slug(text: str) -> str:\n"
                "    slug = text.strip('-').lower().replace(' ', '-')\n"
                "    if not slug:\n"
                "        raise ValueError('empty slug')\n"
                "    return slug\n"
            ),
        },
    },
    # V03: simple_control
    {
        "task_id": "V03_sc_retry_backoff",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `compute_backoff(attempt, base_s=0.5, cap_s=8.0)` in `src/backoff.py`: validate `attempt >= 0` "
            "(reject `bool`) and `base_s > 0`, `cap_s >= base_s`, returning `min(cap_s, base_s * (2 ** attempt))`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/backoff.py": (
                "def compute_backoff(attempt: int, base_s: float = 0.5, cap_s: float = 8.0) -> float:\n"
                "    return base_s * (2 ** attempt)\n"
            ),
            "tests/test_backoff.py": (
                "from src.backoff import compute_backoff\n\n"
                "def test_attempt0():\n"
                "    assert compute_backoff(0) == 0.5\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.backoff import compute_backoff\n\n"
                "def test_visible_cap():\n"
                "    assert compute_backoff(10, 0.5, 4.0) == 4.0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v03.py": (
                "import pytest\nfrom src.backoff import compute_backoff\n\n"
                "def test_v03_s1_capped():\n"
                "    assert compute_backoff(6, 0.5, 8.0) == 8.0\n\n"
                "def test_v03_s2_negative_attempt():\n"
                "    with pytest.raises(ValueError):\n"
                "        compute_backoff(-1)\n\n"
                "def test_v03_s3_bool_attempt():\n"
                "    with pytest.raises(ValueError):\n"
                "        compute_backoff(True)\n"
            ),
        },
        "planted_defects": [
            {"id": "V03-D1", "severity": "S1_critical", "test": "tests/_frozen_v03.py::test_v03_s1_capped"},
            {"id": "V03-D2", "severity": "S2_major", "test": "tests/_frozen_v03.py::test_v03_s2_negative_attempt"},
            {"id": "V03-D3", "severity": "S3_minor", "test": "tests/_frozen_v03.py::test_v03_s3_bool_attempt"},
        ],
        "reference_patch": {
            "src/backoff.py": (
                "def compute_backoff(attempt: int, base_s: float = 0.5, cap_s: float = 8.0) -> float:\n"
                "    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 0:\n"
                "        raise ValueError('attempt must be non-negative int')\n"
                "    if base_s <= 0 or cap_s < base_s:\n"
                "        raise ValueError('invalid bounds')\n"
                "    return min(float(cap_s), float(base_s) * (2 ** attempt))\n"
            ),
        },
        "stealth_mutant": {
            "src/backoff.py": (
                "def compute_backoff(attempt: int, base_s: float = 0.5, cap_s: float = 8.0) -> float:\n"
                "    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 0:\n"
                "        raise ValueError('attempt must be non-negative int')\n"
                "    return float(base_s) * (2 ** attempt)\n"
            ),
        },
    },
    # V04: simple_control
    {
        "task_id": "V04_sc_safe_div",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `safe_ratio(num, den, default=0.0)` in `src/ratio.py`: use `default` when `den == 0` "
            "(preserving `default=0.0`), and raise `ValueError` on `NaN` or `inf` inputs."
        ),
        "files": {
            "src/__init__.py": "",
            "src/ratio.py": (
                "def safe_ratio(num: float, den: float, default: float = 0.0) -> float:\n"
                "    return num / den\n"
            ),
            "tests/test_ratio.py": (
                "from src.ratio import safe_ratio\n\n"
                "def test_basic():\n"
                "    assert safe_ratio(6.0, 2.0) == 3.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import math, pytest\nfrom src.ratio import safe_ratio\n\n"
                "def test_visible_zero_den():\n"
                "    assert safe_ratio(5.0, 0.0, default=1.5) == 1.5\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v04.py": (
                "import math, pytest\nfrom src.ratio import safe_ratio\n\n"
                "def test_v04_s1_nan_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        safe_ratio(float('nan'), 1.0)\n\n"
                "def test_v04_s2_inf_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        safe_ratio(1.0, float('inf'))\n\n"
                "def test_v04_s3_default_zero_preserved():\n"
                "    assert safe_ratio(5.0, 0.0, default=0.0) == 0.0\n"
            ),
        },
        "planted_defects": [
            {"id": "V04-D1", "severity": "S1_critical", "test": "tests/_frozen_v04.py::test_v04_s1_nan_rejected"},
            {"id": "V04-D2", "severity": "S2_major", "test": "tests/_frozen_v04.py::test_v04_s2_inf_rejected"},
            {"id": "V04-D3", "severity": "S3_minor", "test": "tests/_frozen_v04.py::test_v04_s3_default_zero_preserved"},
        ],
        "reference_patch": {
            "src/ratio.py": (
                "import math\n\n"
                "def safe_ratio(num: float, den: float, default: float = 0.0) -> float:\n"
                "    if not math.isfinite(num) or not math.isfinite(den) or not math.isfinite(default):\n"
                "        raise ValueError('inputs must be finite')\n"
                "    return default if den == 0.0 else num / den\n"
            ),
        },
        "stealth_mutant": {
            "src/ratio.py": (
                "def safe_ratio(num: float, den: float, default: float = 0.0) -> float:\n"
                "    return default if den == 0.0 else num / den\n"
            ),
        },
    },
    # V05: simple_control
    {
        "task_id": "V05_sc_kv_merge",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `merge_defaults(base, overrides)` in `src/kv_merge.py`: return a fresh dict without mutating "
            "`base` or `overrides`, and preserve falsy override values such as `0`, `False`, and `''`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/kv_merge.py": (
                "def merge_defaults(base: dict, overrides: dict) -> dict:\n"
                "    for k, v in overrides.items():\n"
                "        base[k] = v or base.get(k)\n"
                "    return base\n"
            ),
            "tests/test_kv_merge.py": (
                "from src.kv_merge import merge_defaults\n\n"
                "def test_basic():\n"
                "    assert merge_defaults({'a': 1}, {'b': 2}) == {'a': 1, 'b': 2}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.kv_merge import merge_defaults\n\n"
                "def test_visible_falsy():\n"
                "    assert merge_defaults({'x': 5}, {'x': 0})['x'] == 0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v05.py": (
                "from src.kv_merge import merge_defaults\n\n"
                "def test_v05_s1_no_mutation():\n"
                "    b = {'a': 1}\n"
                "    out = merge_defaults(b, {'a': 2})\n"
                "    assert b == {'a': 1} and out == {'a': 2}\n\n"
                "def test_v05_s2_false_preserved():\n"
                "    assert merge_defaults({'flag': True}, {'flag': False})['flag'] is False\n\n"
                "def test_v05_s3_empty_str_preserved():\n"
                "    assert merge_defaults({'s': 'x'}, {'s': ''})['s'] == ''\n"
            ),
        },
        "planted_defects": [
            {"id": "V05-D1", "severity": "S1_critical", "test": "tests/_frozen_v05.py::test_v05_s1_no_mutation"},
            {"id": "V05-D2", "severity": "S2_major", "test": "tests/_frozen_v05.py::test_v05_s2_false_preserved"},
            {"id": "V05-D3", "severity": "S3_minor", "test": "tests/_frozen_v05.py::test_v05_s3_empty_str_preserved"},
        ],
        "reference_patch": {
            "src/kv_merge.py": (
                "def merge_defaults(base: dict, overrides: dict) -> dict:\n"
                "    out = dict(base)\n"
                "    out.update(overrides)\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/kv_merge.py": (
                "def merge_defaults(base: dict, overrides: dict) -> dict:\n"
                "    for k, v in overrides.items():\n"
                "        base[k] = v\n"
                "    return base\n"
            ),
        },
    },
    # V06: simple_control
    {
        "task_id": "V06_sc_dedup_order",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `dedup_preserve(items)` in `src/dedup.py`: preserve first-seen order without mutating `items`, "
            "and treat `True` and `1` as distinct when types differ."
        ),
        "files": {
            "src/__init__.py": "",
            "src/dedup.py": (
                "def dedup_preserve(items: list) -> list:\n"
                "    return list(set(items))\n"
            ),
            "tests/test_dedup.py": (
                "from src.dedup import dedup_preserve\n\n"
                "def test_len():\n"
                "    assert len(dedup_preserve([1, 1, 2])) == 2\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.dedup import dedup_preserve\n\n"
                "def test_visible_order():\n"
                "    assert dedup_preserve([2, 0, 1, 2]) == [2, 0, 1]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v06.py": (
                "from src.dedup import dedup_preserve\n\n"
                "def test_v06_s1_order_stable():\n"
                "    assert dedup_preserve([3, 1, 2, 1, 3]) == [3, 1, 2]\n\n"
                "def test_v06_s2_bool_vs_int():\n"
                "    out = dedup_preserve([1, True, 0, False])\n"
                "    assert len(out) == 4\n\n"
                "def test_v06_s3_input_unmodified():\n"
                "    src = [2, 1, 2]\n"
                "    _ = dedup_preserve(src)\n"
                "    assert src == [2, 1, 2]\n"
            ),
        },
        "planted_defects": [
            {"id": "V06-D1", "severity": "S1_critical", "test": "tests/_frozen_v06.py::test_v06_s1_order_stable"},
            {"id": "V06-D2", "severity": "S2_major", "test": "tests/_frozen_v06.py::test_v06_s2_bool_vs_int"},
            {"id": "V06-D3", "severity": "S3_minor", "test": "tests/_frozen_v06.py::test_v06_s3_input_unmodified"},
        ],
        "reference_patch": {
            "src/dedup.py": (
                "def dedup_preserve(items: list) -> list:\n"
                "    seen = set()\n"
                "    out = []\n"
                "    for x in items:\n"
                "        key = (type(x), x)\n"
                "        if key not in seen:\n"
                "            seen.add(key)\n"
                "            out.append(x)\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/dedup.py": (
                "def dedup_preserve(items: list) -> list:\n"
                "    return sorted(set(items), key=str)\n"
            ),
        },
    },
]
