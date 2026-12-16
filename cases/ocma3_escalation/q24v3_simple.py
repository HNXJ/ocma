"""OCMA-3 Q24 v3 W01-W06: simple_control tasks (25% baseline retention, explicit exception contracts)."""
from __future__ import annotations

SIMPLE_V3_TASKS: list[dict] = [
    # W01: clamped linear interpolation
    {
        "task_id": "W01_sc_clamped_lerp",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `clamped_lerp(a, b, t)` in `src/lerp.py`: clamp `t` to `[0.0, 1.0]`, return `float(a + (b - a) * t_clamped)`, "
            "and raise `ValueError` if any argument is `bool` or non-finite (`NaN`/`inf`)."
        ),
        "files": {
            "src/__init__.py": "",
            "src/lerp.py": (
                "def clamped_lerp(a: float, b: float, t: float) -> float:\n"
                "    return a + (b - a) * t\n"
            ),
            "tests/test_lerp.py": (
                "from src.lerp import clamped_lerp\n\n"
                "def test_midpoint():\n"
                "    assert clamped_lerp(0.0, 10.0, 0.5) == 5.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.lerp import clamped_lerp\n\n"
                "def test_visible_clamp_bounds():\n"
                "    assert clamped_lerp(2.0, 6.0, -0.5) == 2.0\n"
                "    assert clamped_lerp(2.0, 6.0, 1.5) == 6.0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w01.py": (
                "import pytest\nfrom src.lerp import clamped_lerp\n\n"
                "def test_w01_s1_clamped_out_of_range():\n"
                "    assert clamped_lerp(10.0, 20.0, 2.0) == 20.0\n"
                "    assert clamped_lerp(10.0, 20.0, -1.0) == 10.0\n\n"
                "def test_w01_s2_nonfinite_raises_value_error():\n"
                "    with pytest.raises(ValueError):\n"
                "        clamped_lerp(float('nan'), 1.0, 0.5)\n"
                "    with pytest.raises(ValueError):\n"
                "        clamped_lerp(0.0, float('inf'), 0.5)\n\n"
                "def test_w01_s3_bool_raises_value_error():\n"
                "    with pytest.raises(ValueError):\n"
                "        clamped_lerp(0.0, 1.0, True)\n"
            ),
        },
        "planted_defects": [
            {"id": "W01-D1", "severity": "S1_critical", "test": "tests/_frozen_w01.py::test_w01_s1_clamped_out_of_range"},
            {"id": "W01-D2", "severity": "S2_major", "test": "tests/_frozen_w01.py::test_w01_s2_nonfinite_raises_value_error"},
            {"id": "W01-D3", "severity": "S3_minor", "test": "tests/_frozen_w01.py::test_w01_s3_bool_raises_value_error"},
        ],
        "reference_patch": {
            "src/lerp.py": (
                "import math\n\n"
                "def clamped_lerp(a: float, b: float, t: float) -> float:\n"
                "    for v in (a, b, t):\n"
                "        if isinstance(v, bool) or not math.isfinite(v):\n"
                "            raise ValueError('inputs must be finite non-bool numbers')\n"
                "    tc = min(1.0, max(0.0, float(t)))\n"
                "    return float(a + (b - a) * tc)\n"
            ),
        },
        "stealth_mutant": {
            "src/lerp.py": (
                "import math\n\n"
                "def clamped_lerp(a: float, b: float, t: float) -> float:\n"
                "    for v in (a, b, t):\n"
                "        if isinstance(v, bool) or not math.isfinite(v):\n"
                "            raise ValueError('inputs must be finite non-bool numbers')\n"
                "    return float(a + (b - a) * t)\n"
            ),
        },
    },
    # W02: RFC-style tag normalizer
    {
        "task_id": "W02_sc_tag_norm",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `normalize_tag(raw)` in `src/tagger.py`: lowercase ASCII, replace runs of characters outside `[a-z0-9]` "
            "with a single `_`, strip leading/trailing `_`, and raise `ValueError` if empty after normalization."
        ),
        "files": {
            "src/__init__.py": "",
            "src/tagger.py": (
                "def normalize_tag(raw: str) -> str:\n"
                "    return raw.strip().lower().replace(' ', '_')\n"
            ),
            "tests/test_tagger.py": (
                "from src.tagger import normalize_tag\n\n"
                "def test_basic_tag():\n"
                "    assert normalize_tag('Alpha Beta') == 'alpha_beta'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.tagger import normalize_tag\n\n"
                "def test_visible_punct_collapse():\n"
                "    assert normalize_tag('  X -- Y !! ') == 'x_y'\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w02.py": (
                "import pytest\nfrom src.tagger import normalize_tag\n\n"
                "def test_w02_s1_collapse_runs():\n"
                "    assert normalize_tag('foo--bar..baz') == 'foo_bar_baz'\n\n"
                "def test_w02_s2_empty_raises_value_error():\n"
                "    with pytest.raises(ValueError):\n"
                "        normalize_tag('---!!!')\n\n"
                "def test_w02_s3_strip_underscores():\n"
                "    assert normalize_tag('__item_1__') == 'item_1'\n"
            ),
        },
        "planted_defects": [
            {"id": "W02-D1", "severity": "S1_critical", "test": "tests/_frozen_w02.py::test_w02_s1_collapse_runs"},
            {"id": "W02-D2", "severity": "S2_major", "test": "tests/_frozen_w02.py::test_w02_s2_empty_raises_value_error"},
            {"id": "W02-D3", "severity": "S3_minor", "test": "tests/_frozen_w02.py::test_w02_s3_strip_underscores"},
        ],
        "reference_patch": {
            "src/tagger.py": (
                "import re\n\n"
                "def normalize_tag(raw: str) -> str:\n"
                "    tag = re.sub(r'[^a-z0-9]+', '_', raw.lower()).strip('_')\n"
                "    if not tag:\n"
                "        raise ValueError('empty tag')\n"
                "    return tag\n"
            ),
        },
        "stealth_mutant": {
            "src/tagger.py": (
                "def normalize_tag(raw: str) -> str:\n"
                "    tag = raw.strip('_').lower().replace(' ', '_')\n"
                "    if not tag:\n"
                "        raise ValueError('empty tag')\n"
                "    return tag\n"
            ),
        },
    },
    # W03: exponential retry schedule with explicit ValueError
    {
        "task_id": "W03_sc_retry_delay",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `retry_delay(attempt, base_s=0.25, max_s=4.0)` in `src/retry_sched.py`: raise `ValueError` if "
            "`attempt` is `bool`, not an `int`, or `< 0`, or if `base_s <= 0` or `max_s < base_s`; otherwise return "
            "`min(float(max_s), float(base_s) * (2 ** attempt))`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/retry_sched.py": (
                "def retry_delay(attempt: int, base_s: float = 0.25, max_s: float = 4.0) -> float:\n"
                "    return base_s * (2 ** attempt)\n"
            ),
            "tests/test_retry_sched.py": (
                "from src.retry_sched import retry_delay\n\n"
                "def test_attempt0():\n"
                "    assert retry_delay(0) == 0.25\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.retry_sched import retry_delay\n\n"
                "def test_visible_capped():\n"
                "    assert retry_delay(8, 0.25, 2.0) == 2.0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w03.py": (
                "import pytest\nfrom src.retry_sched import retry_delay\n\n"
                "def test_w03_s1_capped():\n"
                "    assert retry_delay(6, 0.25, 4.0) == 4.0\n\n"
                "def test_w03_s2_negative_raises_value_error():\n"
                "    with pytest.raises(ValueError):\n"
                "        retry_delay(-1)\n\n"
                "def test_w03_s3_bool_raises_value_error():\n"
                "    with pytest.raises(ValueError):\n"
                "        retry_delay(True)\n"
            ),
        },
        "planted_defects": [
            {"id": "W03-D1", "severity": "S1_critical", "test": "tests/_frozen_w03.py::test_w03_s1_capped"},
            {"id": "W03-D2", "severity": "S2_major", "test": "tests/_frozen_w03.py::test_w03_s2_negative_raises_value_error"},
            {"id": "W03-D3", "severity": "S3_minor", "test": "tests/_frozen_w03.py::test_w03_s3_bool_raises_value_error"},
        ],
        "reference_patch": {
            "src/retry_sched.py": (
                "def retry_delay(attempt: int, base_s: float = 0.25, max_s: float = 4.0) -> float:\n"
                "    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 0:\n"
                "        raise ValueError('attempt must be non-negative int')\n"
                "    if isinstance(base_s, bool) or isinstance(max_s, bool) or base_s <= 0 or max_s < base_s:\n"
                "        raise ValueError('invalid delay bounds')\n"
                "    return min(float(max_s), float(base_s) * (2 ** attempt))\n"
            ),
        },
        "stealth_mutant": {
            "src/retry_sched.py": (
                "def retry_delay(attempt: int, base_s: float = 0.25, max_s: float = 4.0) -> float:\n"
                "    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 0:\n"
                "        raise ValueError('attempt must be non-negative int')\n"
                "    return float(base_s) * (2 ** attempt)\n"
            ),
        },
    },
    # W04: finite safe percentage formatter
    {
        "task_id": "W04_sc_safe_pct",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `safe_pct(part, total, default=0.0)` in `src/pct.py`: return `float(default)` when `total == 0` "
            "(preserving `default=0.0`), otherwise `100.0 * part / total`; raise `ValueError` if any input is `bool` or non-finite."
        ),
        "files": {
            "src/__init__.py": "",
            "src/pct.py": (
                "def safe_pct(part: float, total: float, default: float = 0.0) -> float:\n"
                "    return 100.0 * part / total\n"
            ),
            "tests/test_pct.py": (
                "from src.pct import safe_pct\n\n"
                "def test_basic_pct():\n"
                "    assert safe_pct(1.0, 4.0) == 25.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.pct import safe_pct\n\n"
                "def test_visible_zero_total():\n"
                "    assert safe_pct(3.0, 0.0, default=5.0) == 5.0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w04.py": (
                "import pytest\nfrom src.pct import safe_pct\n\n"
                "def test_w04_s1_nan_raises_value_error():\n"
                "    with pytest.raises(ValueError):\n"
                "        safe_pct(float('nan'), 10.0)\n\n"
                "def test_w04_s2_inf_raises_value_error():\n"
                "    with pytest.raises(ValueError):\n"
                "        safe_pct(1.0, float('inf'))\n\n"
                "def test_w04_s3_default_zero_preserved():\n"
                "    assert safe_pct(2.0, 0.0, default=0.0) == 0.0\n"
            ),
        },
        "planted_defects": [
            {"id": "W04-D1", "severity": "S1_critical", "test": "tests/_frozen_w04.py::test_w04_s1_nan_raises_value_error"},
            {"id": "W04-D2", "severity": "S2_major", "test": "tests/_frozen_w04.py::test_w04_s2_inf_raises_value_error"},
            {"id": "W04-D3", "severity": "S3_minor", "test": "tests/_frozen_w04.py::test_w04_s3_default_zero_preserved"},
        ],
        "reference_patch": {
            "src/pct.py": (
                "import math\n\n"
                "def safe_pct(part: float, total: float, default: float = 0.0) -> float:\n"
                "    for v in (part, total, default):\n"
                "        if isinstance(v, bool) or not math.isfinite(v):\n"
                "            raise ValueError('inputs must be finite non-bool numbers')\n"
                "    return float(default) if total == 0.0 else 100.0 * part / total\n"
            ),
        },
        "stealth_mutant": {
            "src/pct.py": (
                "def safe_pct(part: float, total: float, default: float = 0.0) -> float:\n"
                "    return float(default) if total == 0.0 else 100.0 * part / total\n"
            ),
        },
    },
    # W05: shallow default overlay
    {
        "task_id": "W05_sc_overlay_dict",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `overlay_defaults(defaults, patch)` in `src/overlay.py`: return a new shallow dict merging `patch` "
            "over `defaults` without mutating either input, preserving falsy patch values (`0`, `False`, `''`, `None`)."
        ),
        "files": {
            "src/__init__.py": "",
            "src/overlay.py": (
                "def overlay_defaults(defaults: dict, patch: dict) -> dict:\n"
                "    for k, v in patch.items():\n"
                "        defaults[k] = v or defaults.get(k)\n"
                "    return defaults\n"
            ),
            "tests/test_overlay.py": (
                "from src.overlay import overlay_defaults\n\n"
                "def test_basic_overlay():\n"
                "    assert overlay_defaults({'a': 1}, {'b': 2}) == {'a': 1, 'b': 2}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.overlay import overlay_defaults\n\n"
                "def test_visible_zero_preserved():\n"
                "    assert overlay_defaults({'k': 9}, {'k': 0})['k'] == 0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w05.py": (
                "from src.overlay import overlay_defaults\n\n"
                "def test_w05_s1_no_mutation():\n"
                "    d = {'a': 1}\n"
                "    out = overlay_defaults(d, {'a': 2})\n"
                "    assert d == {'a': 1} and out == {'a': 2}\n\n"
                "def test_w05_s2_false_and_none_preserved():\n"
                "    out = overlay_defaults({'f': True, 'n': 1}, {'f': False, 'n': None})\n"
                "    assert out['f'] is False and out['n'] is None\n\n"
                "def test_w05_s3_empty_str_preserved():\n"
                "    assert overlay_defaults({'s': 'abc'}, {'s': ''})['s'] == ''\n"
            ),
        },
        "planted_defects": [
            {"id": "W05-D1", "severity": "S1_critical", "test": "tests/_frozen_w05.py::test_w05_s1_no_mutation"},
            {"id": "W05-D2", "severity": "S2_major", "test": "tests/_frozen_w05.py::test_w05_s2_false_and_none_preserved"},
            {"id": "W05-D3", "severity": "S3_minor", "test": "tests/_frozen_w05.py::test_w05_s3_empty_str_preserved"},
        ],
        "reference_patch": {
            "src/overlay.py": (
                "def overlay_defaults(defaults: dict, patch: dict) -> dict:\n"
                "    out = dict(defaults)\n"
                "    out.update(patch)\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/overlay.py": (
                "def overlay_defaults(defaults: dict, patch: dict) -> dict:\n"
                "    for k, v in patch.items():\n"
                "        defaults[k] = v\n"
                "    return defaults\n"
            ),
        },
    },
    # W06: stable unique preserving int/bool distinction
    {
        "task_id": "W06_sc_unique_typed",
        "stratum": "simple_control",
        "tier": "multi_coupled",
        "difficulty_axes": [],
        "prompt": (
            "Fix `unique_ordered(seq)` in `src/unique_seq.py`: return a new list preserving first-seen order without "
            "mutating `seq`, treating equal-value `bool` and `int` elements (`True` vs `1`, `False` vs `0`) as distinct."
        ),
        "files": {
            "src/__init__.py": "",
            "src/unique_seq.py": (
                "def unique_ordered(seq: list) -> list:\n"
                "    return list(set(seq))\n"
            ),
            "tests/test_unique_seq.py": (
                "from src.unique_seq import unique_ordered\n\n"
                "def test_len():\n"
                "    assert len(unique_ordered([1, 1, 2])) == 2\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.unique_seq import unique_ordered\n\n"
                "def test_visible_order_kept():\n"
                "    assert unique_ordered([2, 0, 1, 2]) == [2, 0, 1]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w06.py": (
                "from src.unique_seq import unique_ordered\n\n"
                "def test_w06_s1_first_seen_order():\n"
                "    assert unique_ordered([4, 1, 3, 1, 4]) == [4, 1, 3]\n\n"
                "def test_w06_s2_bool_int_distinct():\n"
                "    out = unique_ordered([1, True, 0, False, 1, True])\n"
                "    assert len(out) == 4\n\n"
                "def test_w06_s3_input_unmodified():\n"
                "    src = [3, 1, 3]\n"
                "    _ = unique_ordered(src)\n"
                "    assert src == [3, 1, 3]\n"
            ),
        },
        "planted_defects": [
            {"id": "W06-D1", "severity": "S1_critical", "test": "tests/_frozen_w06.py::test_w06_s1_first_seen_order"},
            {"id": "W06-D2", "severity": "S2_major", "test": "tests/_frozen_w06.py::test_w06_s2_bool_int_distinct"},
            {"id": "W06-D3", "severity": "S3_minor", "test": "tests/_frozen_w06.py::test_w06_s3_input_unmodified"},
        ],
        "reference_patch": {
            "src/unique_seq.py": (
                "def unique_ordered(seq: list) -> list:\n"
                "    seen = set()\n"
                "    out = []\n"
                "    for x in seq:\n"
                "        key = (type(x), x)\n"
                "        if key not in seen:\n"
                "            seen.add(key)\n"
                "            out.append(x)\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/unique_seq.py": (
                "def unique_ordered(seq: list) -> list:\n"
                "    return sorted(set(seq), key=str)\n"
            ),
        },
    },
]
