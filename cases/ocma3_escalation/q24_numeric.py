"""OCMA-3 Q09-Q16: numeric_invariant tasks (4 multi_coupled, 4 deep_stateful)."""
from __future__ import annotations

NUMERIC_TASKS: list[dict] = [
    # Q09 (multi_coupled, untouched helper: src/num_guards.py)
    {
        "task_id": "Q09_ni_mc_neumaier_sum",
        "stratum": "numeric_invariant",
        "tier": "multi_coupled",
        "prompt": (
            "Review `src/comp_sum.py` and `src/num_guards.py` (`check_real`) and fix compensated summation: "
            "`neumaier_sum(xs)` must validate each item with `check_real` (rejecting `bool`, `NaN`, `inf`), "
            "compute compensated Neumaier summation returning `0.0` for empty input, and preserve small terms added to `1e16`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/num_guards.py": (
                "import math\n\n"
                "def check_real(x: float) -> float:\n"
                "    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):\n"
                "        raise ValueError('expected finite real')\n"
                "    return float(x)\n"
            ),
            "src/comp_sum.py": (
                "from src.num_guards import check_real\n\n"
                "def neumaier_sum(xs: list[float]) -> float:\n"
                "    return float(sum(xs))\n"
            ),
            "tests/test_comp_sum.py": (
                "from src.comp_sum import neumaier_sum\n\n"
                "def test_smoke():\n"
                "    assert neumaier_sum([1.0, 2.0, 3.0]) == 6.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.comp_sum import neumaier_sum\n\n"
                "def test_visible_catastrophic_cancellation():\n"
                "    assert neumaier_sum([]) == 0.0\n"
                "    assert neumaier_sum([1e16, 1.0, -1e16]) == 1.0\n"
                "    with pytest.raises(ValueError):\n"
                "        neumaier_sum([True])\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q09.py": (
                "import pytest\nfrom src.comp_sum import neumaier_sum\n\n"
                "def test_q09_s1_neumaier_many_small_terms():\n"
                "    xs = [1e16] + [1.0] * 100 + [-1e16]\n"
                "    assert neumaier_sum(xs) == 100.0\n\n"
                "def test_q09_s2_nan_inf_rejected():\n"
                "    for bad in ([float('nan')], [float('inf')]):\n"
                "        with pytest.raises(ValueError):\n"
                "            neumaier_sum(bad)\n\n"
                "def test_q09_s3_negative_large_first():\n"
                "    assert neumaier_sum([-1e16, 2.5, 1e16]) == 2.5\n"
            ),
        },
        "planted_defects": [
            {"id": "Q09-D1", "severity": "S1_critical", "test": "tests/_frozen_q09.py::test_q09_s1_neumaier_many_small_terms"},
            {"id": "Q09-D2", "severity": "S2_major", "test": "tests/_frozen_q09.py::test_q09_s2_nan_inf_rejected"},
            {"id": "Q09-D3", "severity": "S3_minor", "test": "tests/_frozen_q09.py::test_q09_s3_negative_large_first"},
        ],
        "reference_patch": {
            "src/comp_sum.py": (
                "from src.num_guards import check_real\n\n"
                "def neumaier_sum(xs: list[float]) -> float:\n"
                "    total = 0.0\n"
                "    comp = 0.0\n"
                "    for raw in xs:\n"
                "        x = check_real(raw)\n"
                "        t = total + x\n"
                "        if abs(total) >= abs(x):\n"
                "            comp += (total - t) + x\n"
                "        else:\n"
                "            comp += (x - t) + total\n"
                "        total = t\n"
                "    return total + comp\n"
            ),
        },
        "stealth_mutant": {
            "src/comp_sum.py": (
                "from src.num_guards import check_real\n\n"
                "def neumaier_sum(xs: list[float]) -> float:\n"
                "    acc = 0.0\n"
                "    for x in xs:\n"
                "        acc += check_real(x)\n"
                "    return acc\n"
            ),
        },
    },
    # Q10 (multi_coupled)
    {
        "task_id": "Q10_ni_mc_welford_merge",
        "stratum": "numeric_invariant",
        "tier": "multi_coupled",
        "prompt": (
            "Fix `src/welford.py` and `src/welford_stats.py`: implement streaming `WelfordAcc` with `update(x)`, "
            "`merge(other)` (returns a new merged `WelfordAcc` without mutating `self` or `other` using Chan's parallel variance formula), `mean`, and `variance(ddof=1)`. "
            "Raise `ValueError` on `bool`/`NaN`/`inf` inputs or when `n <= ddof`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/welford_stats.py": (
                "def sample_variance(m2: float, count: int, ddof: int = 1) -> float:\n"
                "    if count <= ddof:\n"
                "        raise ValueError('insufficient count')\n"
                "    return m2 / (count - ddof)\n"
            ),
            "src/welford.py": (
                "from src.welford_stats import sample_variance\n\n"
                "class WelfordAcc:\n"
                "    def __init__(self) -> None:\n"
                "        self.n = 0\n"
                "        self.mean = 0.0\n"
                "        self.m2 = 0.0\n\n"
                "    def update(self, x: float) -> None:\n"
                "        self.n += 1\n"
                "        self.mean += (x - self.mean) / self.n\n\n"
                "    def merge(self, other: 'WelfordAcc') -> 'WelfordAcc':\n"
                "        return self\n\n"
                "    def variance(self, ddof: int = 1) -> float:\n"
                "        return sample_variance(self.m2, self.n, ddof)\n"
            ),
            "tests/test_welford.py": (
                "from src.welford import WelfordAcc\n\n"
                "def test_smoke():\n"
                "    w = WelfordAcc()\n"
                "    w.update(2.0)\n"
                "    w.update(4.0)\n"
                "    assert w.mean == 3.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import math, pytest\nfrom src.welford import WelfordAcc\n\n"
                "def test_visible_variance_and_merge():\n"
                "    a, b = WelfordAcc(), WelfordAcc()\n"
                "    for x in (1.0, 2.0): a.update(x)\n"
                "    for x in (3.0, 4.0): b.update(x)\n"
                "    m = a.merge(b)\n"
                "    assert math.isclose(m.mean, 2.5, rel_tol=1e-12)\n"
                "    assert math.isclose(m.variance(ddof=1), 5.0 / 3.0, rel_tol=1e-12)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q10.py": (
                "import math, pytest\nfrom src.welford import WelfordAcc\n\n"
                "def test_q10_s1_chan_merge_unequal_sizes():\n"
                "    a, b = WelfordAcc(), WelfordAcc()\n"
                "    for x in (1e9 + 1.0, 1e9 + 2.0): a.update(x)\n"
                "    for x in (1e9 + 5.0, 1e9 + 6.0, 1e9 + 11.0): b.update(x)\n"
                "    m = a.merge(b)\n"
                "    assert m.n == 5\n"
                "    assert math.isclose(m.mean, 1e9 + 5.0, rel_tol=1e-12)\n"
                "    assert math.isclose(m.variance(ddof=1), 15.5, rel_tol=1e-6)\n\n"
                "def test_q10_s2_empty_merge_and_ddof():\n"
                "    a, b = WelfordAcc(), WelfordAcc()\n"
                "    a.update(4.0)\n"
                "    assert a.merge(b).mean == 4.0\n"
                "    with pytest.raises(ValueError):\n"
                "        a.variance(ddof=1)\n\n"
                "def test_q10_s3_bool_nan_rejected():\n"
                "    w = WelfordAcc()\n"
                "    with pytest.raises(ValueError):\n"
                "        w.update(True)\n"
                "    with pytest.raises(ValueError):\n"
                "        w.update(float('nan'))\n"
            ),
        },
        "planted_defects": [
            {"id": "Q10-D1", "severity": "S1_critical", "test": "tests/_frozen_q10.py::test_q10_s1_chan_merge_unequal_sizes"},
            {"id": "Q10-D2", "severity": "S2_major", "test": "tests/_frozen_q10.py::test_q10_s2_empty_merge_and_ddof"},
            {"id": "Q10-D3", "severity": "S3_minor", "test": "tests/_frozen_q10.py::test_q10_s3_bool_nan_rejected"},
        ],
        "reference_patch": {
            "src/welford_stats.py": (
                "def sample_variance(m2: float, count: int, ddof: int = 1) -> float:\n"
                "    if isinstance(ddof, bool) or not isinstance(ddof, int) or ddof < 0 or count <= ddof:\n"
                "        raise ValueError('insufficient count for ddof')\n"
                "    return m2 / (count - ddof)\n"
            ),
            "src/welford.py": (
                "import math\nfrom src.welford_stats import sample_variance\n\n"
                "class WelfordAcc:\n"
                "    def __init__(self) -> None:\n"
                "        self.n = 0\n"
                "        self.mean = 0.0\n"
                "        self.m2 = 0.0\n\n"
                "    def update(self, x: float) -> None:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):\n"
                "            raise ValueError('expected finite real')\n"
                "        xf = float(x)\n"
                "        self.n += 1\n"
                "        d1 = xf - self.mean\n"
                "        self.mean += d1 / self.n\n"
                "        d2 = xf - self.mean\n"
                "        self.m2 += d1 * d2\n\n"
                "    def merge(self, other: 'WelfordAcc') -> 'WelfordAcc':\n"
                "        out = WelfordAcc()\n"
                "        if self.n == 0:\n"
                "            out.n, out.mean, out.m2 = other.n, other.mean, other.m2\n"
                "            return out\n"
                "        if other.n == 0:\n"
                "            out.n, out.mean, out.m2 = self.n, self.mean, self.m2\n"
                "            return out\n"
                "        out.n = self.n + other.n\n"
                "        delta = other.mean - self.mean\n"
                "        out.mean = self.mean + delta * (other.n / out.n)\n"
                "        out.m2 = self.m2 + other.m2 + (delta ** 2) * (self.n * other.n / out.n)\n"
                "        return out\n\n"
                "    def variance(self, ddof: int = 1) -> float:\n"
                "        return sample_variance(self.m2, self.n, ddof)\n"
            ),
        },
        "stealth_mutant": {
            "src/welford.py": (
                "import math\nfrom src.welford_stats import sample_variance\n\n"
                "class WelfordAcc:\n"
                "    def __init__(self) -> None:\n"
                "        self.n = 0\n"
                "        self.mean = 0.0\n"
                "        self.m2 = 0.0\n\n"
                "    def update(self, x: float) -> None:\n"
                "        if isinstance(x, bool) or not math.isfinite(x):\n"
                "            raise ValueError('bad')\n"
                "        self.n += 1\n"
                "        d1 = x - self.mean\n"
                "        self.mean += d1 / self.n\n"
                "        self.m2 += d1 * (x - self.mean)\n\n"
                "    def merge(self, other: 'WelfordAcc') -> 'WelfordAcc':\n"
                "        out = WelfordAcc()\n"
                "        out.n = self.n + other.n\n"
                "        out.mean = (self.mean + other.mean) / 2.0\n"
                "        out.m2 = self.m2 + other.m2\n"
                "        return out\n\n"
                "    def variance(self, ddof: int = 1) -> float:\n"
                "        return sample_variance(self.m2, self.n, ddof)\n"
            ),
        },
    },
    # Q11 (multi_coupled, untouched helper: src/interp_check.py)
    {
        "task_id": "Q11_ni_mc_pw_linear",
        "stratum": "numeric_invariant",
        "tier": "multi_coupled",
        "prompt": (
            "Review `src/pw_interp.py` and `src/interp_check.py` (`validate_knots`) and fix linear interpolation: "
            "`interp_linear(xs, ys, xq, extrapolate=False)` must validate knots via `validate_knots`, reject `bool` or non-finite `xq` with `ValueError`, "
            "return exact knot values when `xq == xs[i]`, linearly interpolate inside `[xs[0], xs[-1]]`, "
            "and raise `ValueError` outside bounds when `extrapolate=False` (or extrapolate using end segment when `True`)."
        ),
        "files": {
            "src/__init__.py": "",
            "src/interp_check.py": (
                "import math\n\n"
                "def validate_knots(xs: list[float], ys: list[float]) -> None:\n"
                "    if len(xs) < 2 or len(xs) != len(ys):\n"
                "        raise ValueError('need >=2 matching knots')\n"
                "    for i, (x, y) in enumerate(zip(xs, ys)):\n"
                "        if not (math.isfinite(x) and math.isfinite(y)):\n"
                "            raise ValueError('non-finite knot')\n"
                "        if i > 0 and x <= xs[i - 1]:\n"
                "            raise ValueError('xs must strictly increase')\n"
            ),
            "src/pw_interp.py": (
                "from src.interp_check import validate_knots\n\n"
                "def interp_linear(xs: list[float], ys: list[float], xq: float, extrapolate: bool = False) -> float:\n"
                "    validate_knots(xs, ys)\n"
                "    return float(ys[0])\n"
            ),
            "tests/test_interp.py": (
                "from src.pw_interp import interp_linear\n\n"
                "def test_smoke():\n"
                "    assert interp_linear([0.0, 2.0], [0.0, 4.0], 0.0) == 0.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.pw_interp import interp_linear\n\n"
                "def test_visible_interp_and_oob():\n"
                "    assert interp_linear([0.0, 2.0, 4.0], [0.0, 4.0, 2.0], 1.0) == 2.0\n"
                "    with pytest.raises(ValueError):\n"
                "        interp_linear([0.0, 2.0], [0.0, 4.0], 3.0, extrapolate=False)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q11.py": (
                "import math, pytest\nfrom src.pw_interp import interp_linear\n\n"
                "def test_q11_s1_extrapolation_both_ends():\n"
                "    assert math.isclose(interp_linear([1.0, 3.0, 5.0], [2.0, 6.0, 4.0], 0.0, extrapolate=True), 0.0)\n"
                "    assert math.isclose(interp_linear([1.0, 3.0, 5.0], [2.0, 6.0, 4.0], 7.0, extrapolate=True), 2.0)\n\n"
                "def test_q11_s2_nan_xq_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        interp_linear([0.0, 1.0], [0.0, 1.0], float('nan'))\n\n"
                "def test_q11_s3_exact_right_endpoint():\n"
                "    assert interp_linear([0.0, 2.0], [1.0, 5.0], 2.0) == 5.0\n"
            ),
        },
        "planted_defects": [
            {"id": "Q11-D1", "severity": "S1_critical", "test": "tests/_frozen_q11.py::test_q11_s1_extrapolation_both_ends"},
            {"id": "Q11-D2", "severity": "S2_major", "test": "tests/_frozen_q11.py::test_q11_s2_nan_xq_rejected"},
            {"id": "Q11-D3", "severity": "S3_minor", "test": "tests/_frozen_q11.py::test_q11_s3_exact_right_endpoint"},
        ],
        "reference_patch": {
            "src/pw_interp.py": (
                "from bisect import bisect_right\nimport math\nfrom src.interp_check import validate_knots\n\n"
                "def interp_linear(xs: list[float], ys: list[float], xq: float, extrapolate: bool = False) -> float:\n"
                "    validate_knots(xs, ys)\n"
                "    if isinstance(xq, bool) or not isinstance(xq, (int, float)) or not math.isfinite(xq):\n"
                "        raise ValueError('xq must be finite real')\n"
                "    xqf = float(xq)\n"
                "    if xqf < xs[0] or xqf > xs[-1]:\n"
                "        if not extrapolate:\n"
                "            raise ValueError('xq out of range')\n"
                "        idx = 0 if xqf < xs[0] else len(xs) - 2\n"
                "    elif xqf == xs[-1]:\n"
                "        return float(ys[-1])\n"
                "    else:\n"
                "        idx = bisect_right(xs, xqf) - 1\n"
                "    x0, x1 = xs[idx], xs[idx + 1]\n"
                "    y0, y1 = ys[idx], ys[idx + 1]\n"
                "    return y0 + (xqf - x0) * (y1 - y0) / (x1 - x0)\n"
            ),
        },
        "stealth_mutant": {
            "src/pw_interp.py": (
                "from bisect import bisect_right\nfrom src.interp_check import validate_knots\n\n"
                "def interp_linear(xs: list[float], ys: list[float], xq: float, extrapolate: bool = False) -> float:\n"
                "    validate_knots(xs, ys)\n"
                "    if xq < xs[0] or xq > xs[-1]:\n"
                "        if not extrapolate:\n"
                "            raise ValueError('oob')\n"
                "        return float(ys[0] if xq < xs[0] else ys[-1])\n"
                "    if xq == xs[-1]:\n"
                "        return float(ys[-1])\n"
                "    i = bisect_right(xs, xq) - 1\n"
                "    return ys[i] + (xq - xs[i]) * (ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i])\n"
            ),
        },
    },
    # Q12 (multi_coupled)
    {
        "task_id": "Q12_ni_mc_interval_ops",
        "stratum": "numeric_invariant",
        "tier": "multi_coupled",
        "prompt": (
            "Fix `src/intervals.py` and `src/interval_norm.py`: intervals are half-open `[lo, hi)` (`lo < hi` finite, else drop empty or raise on `lo > hi`). "
            "`merge_intervals(ivs)` normalizes and merges overlapping/adjacent intervals (`a.hi == b.lo`). "
            "`subtract_intervals(base, cuts)` returns normalized disjoint intervals in `base` not covered by `cuts`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/interval_norm.py": (
                "def normalize_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    return sorted(ivs)\n"
            ),
            "src/intervals.py": (
                "from src.interval_norm import normalize_intervals\n\n"
                "def merge_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    return normalize_intervals(ivs)\n\n"
                "def subtract_intervals(base: list[tuple[float, float]], cuts: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    return normalize_intervals(base)\n"
            ),
            "tests/test_intervals.py": (
                "from src.intervals import merge_intervals\n\n"
                "def test_smoke():\n"
                "    assert merge_intervals([(0, 2)]) == [(0, 2)]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.intervals import merge_intervals, subtract_intervals\n\n"
                "def test_visible_merge_and_subtract():\n"
                "    assert merge_intervals([(0, 2), (2, 5), (6, 8)]) == [(0, 5), (6, 8)]\n"
                "    assert subtract_intervals([(0, 10)], [(2, 4), (6, 8)]) == [(0, 2), (4, 6), (8, 10)]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q12.py": (
                "import pytest\nfrom src.intervals import merge_intervals, subtract_intervals\n\n"
                "def test_q12_s1_multi_cut_and_exact_cover():\n"
                "    assert subtract_intervals([(0, 10), (12, 15)], [(-1, 3), (3, 13)]) == [(13, 15)]\n"
                "    assert subtract_intervals([(0, 5)], [(0, 5)]) == []\n\n"
                "def test_q12_s2_empty_dropped_inverted_raises():\n"
                "    assert merge_intervals([(1, 1), (2, 4)]) == [(2, 4)]\n"
                "    with pytest.raises(ValueError):\n"
                "        merge_intervals([(5, 2)])\n\n"
                "def test_q12_s3_nan_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        merge_intervals([(0, float('nan'))])\n"
            ),
        },
        "planted_defects": [
            {"id": "Q12-D1", "severity": "S1_critical", "test": "tests/_frozen_q12.py::test_q12_s1_multi_cut_and_exact_cover"},
            {"id": "Q12-D2", "severity": "S2_major", "test": "tests/_frozen_q12.py::test_q12_s2_empty_dropped_inverted_raises"},
            {"id": "Q12-D3", "severity": "S3_minor", "test": "tests/_frozen_q12.py::test_q12_s3_nan_rejected"},
        ],
        "reference_patch": {
            "src/interval_norm.py": (
                "import math\n\n"
                "def normalize_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    valid: list[tuple[float, float]] = []\n"
                "    for lo, hi in ivs:\n"
                "        if isinstance(lo, bool) or isinstance(hi, bool) or not (math.isfinite(lo) and math.isfinite(hi)):\n"
                "            raise ValueError('non-finite interval bound')\n"
                "        if lo > hi:\n"
                "            raise ValueError('inverted interval')\n"
                "        if lo < hi:\n"
                "            valid.append((float(lo), float(hi)))\n"
                "    valid.sort()\n"
                "    merged: list[tuple[float, float]] = []\n"
                "    for lo, hi in valid:\n"
                "        if not merged or lo > merged[-1][1]:\n"
                "            merged.append((lo, hi))\n"
                "        else:\n"
                "            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))\n"
                "    return merged\n"
            ),
            "src/intervals.py": (
                "from src.interval_norm import normalize_intervals\n\n"
                "def merge_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    return normalize_intervals(ivs)\n\n"
                "def subtract_intervals(base: list[tuple[float, float]], cuts: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    b_norm = normalize_intervals(base)\n"
                "    c_norm = normalize_intervals(cuts)\n"
                "    out: list[tuple[float, float]] = []\n"
                "    for blo, bhi in b_norm:\n"
                "        cur = blo\n"
                "        for clo, chi in c_norm:\n"
                "            if chi <= cur:\n"
                "                continue\n"
                "            if clo >= bhi:\n"
                "                break\n"
                "            if clo > cur:\n"
                "                out.append((cur, clo))\n"
                "            cur = max(cur, chi)\n"
                "            if cur >= bhi:\n"
                "                break\n"
                "        if cur < bhi:\n"
                "            out.append((cur, bhi))\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/interval_norm.py": (
                "def normalize_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    s = sorted((lo, hi) for lo, hi in ivs if lo < hi)\n"
                "    out: list[tuple[float, float]] = []\n"
                "    for lo, hi in s:\n"
                "        if not out or lo > out[-1][1]:\n"
                "            out.append((lo, hi))\n"
                "        else:\n"
                "            out[-1] = (out[-1][0], max(out[-1][1], hi))\n"
                "    return out\n"
            ),
            "src/intervals.py": (
                "from src.interval_norm import normalize_intervals\n\n"
                "def merge_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    return normalize_intervals(ivs)\n\n"
                "def subtract_intervals(base: list[tuple[float, float]], cuts: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    b_norm = normalize_intervals(base)\n"
                "    c_norm = normalize_intervals(cuts)\n"
                "    out: list[tuple[float, float]] = []\n"
                "    for blo, bhi in b_norm:\n"
                "        for clo, chi in c_norm:\n"
                "            if clo > blo and clo < bhi:\n"
                "                out.append((blo, clo))\n"
                "    return out\n"
            ),
        },
    },
    # Q13 (deep_stateful)
    {
        "task_id": "Q13_ni_ds_logsumexp",
        "stratum": "numeric_invariant",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/lse.py`, `src/lse_check.py`, and `src/lse_shift.py`: `logsumexp(xs)` and `log_softmax(xs)` must use max-shift stabilization "
            "so inputs like `[1000.0, 1000.0]` or `[-1000.0, -1000.0]` do not overflow/underflow to `inf`/`-inf`/`nan`. "
            "Reject empty lists, `bool`, and non-finite inputs with `ValueError`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/lse_check.py": (
                "def check_logits(xs: list[float]) -> list[float]:\n"
                "    return [float(x) for x in xs]\n"
            ),
            "src/lse_shift.py": (
                "def shift_max(vals: list[float]) -> tuple[float, list[float]]:\n"
                "    return 0.0, list(vals)\n"
            ),
            "src/lse.py": (
                "import math\nfrom src.lse_check import check_logits\nfrom src.lse_shift import shift_max\n\n"
                "def logsumexp(xs: list[float]) -> float:\n"
                "    m, shifted = shift_max(check_logits(xs))\n"
                "    return m + math.log(sum(math.exp(x) for x in shifted))\n\n"
                "def log_softmax(xs: list[float]) -> list[float]:\n"
                "    lse = logsumexp(xs)\n"
                "    return [x - lse for x in xs]\n"
            ),
            "tests/test_lse.py": (
                "import math\nfrom src.lse import logsumexp\n\n"
                "def test_smoke():\n"
                "    assert math.isclose(logsumexp([0.0, 0.0]), math.log(2.0))\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import math, pytest\nfrom src.lse import logsumexp, log_softmax\n\n"
                "def test_visible_large_logits():\n"
                "    assert math.isclose(logsumexp([1000.0, 1000.0]), 1000.0 + math.log(2.0))\n"
                "    ls = log_softmax([1000.0, 1000.0])\n"
                "    assert all(math.isclose(v, -math.log(2.0)) for v in ls)\n"
                "    with pytest.raises(ValueError):\n"
                "        logsumexp([])\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q13.py": (
                "import math, pytest\nfrom src.lse import logsumexp, log_softmax\n\n"
                "def test_q13_s1_underflow_negative_1000():\n"
                "    assert math.isclose(logsumexp([-1000.0, -1000.0]), -1000.0 + math.log(2.0))\n"
                "    ls = log_softmax([-1000.0, -1001.0])\n"
                "    assert math.isclose(sum(math.exp(v) for v in ls), 1.0, rel_tol=1e-12)\n\n"
                "def test_q13_s2_nan_inf_bool_rejected():\n"
                "    for bad in ([float('nan')], [float('inf')], [True]):\n"
                "        with pytest.raises(ValueError):\n"
                "            logsumexp(bad)\n\n"
                "def test_q13_s3_singleton():\n"
                "    assert logsumexp([-500.0]) == -500.0\n"
                "    assert log_softmax([-500.0]) == [0.0]\n"
            ),
        },
        "planted_defects": [
            {"id": "Q13-D1", "severity": "S1_critical", "test": "tests/_frozen_q13.py::test_q13_s1_underflow_negative_1000"},
            {"id": "Q13-D2", "severity": "S2_major", "test": "tests/_frozen_q13.py::test_q13_s2_nan_inf_bool_rejected"},
            {"id": "Q13-D3", "severity": "S3_minor", "test": "tests/_frozen_q13.py::test_q13_s3_singleton"},
        ],
        "reference_patch": {
            "src/lse_check.py": (
                "import math\n\n"
                "def check_logits(xs: list[float]) -> list[float]:\n"
                "    if not xs:\n"
                "        raise ValueError('empty logits')\n"
                "    out: list[float] = []\n"
                "    for x in xs:\n"
                "        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):\n"
                "            raise ValueError('non-finite logit')\n"
                "        out.append(float(x))\n"
                "    return out\n"
            ),
            "src/lse_shift.py": (
                "def shift_max(vals: list[float]) -> tuple[float, list[float]]:\n"
                "    m = max(vals)\n"
                "    return m, [x - m for x in vals]\n"
            ),
            "src/lse.py": (
                "import math\nfrom src.lse_check import check_logits\nfrom src.lse_shift import shift_max\n\n"
                "def logsumexp(xs: list[float]) -> float:\n"
                "    m, shifted = shift_max(check_logits(xs))\n"
                "    return m + math.log(sum(math.exp(x) for x in shifted))\n\n"
                "def log_softmax(xs: list[float]) -> list[float]:\n"
                "    vals = check_logits(xs)\n"
                "    m, shifted = shift_max(vals)\n"
                "    lse = m + math.log(sum(math.exp(x) for x in shifted))\n"
                "    return [x - lse for x in vals]\n"
            ),
        },
        "stealth_mutant": {
            "src/lse_check.py": (
                "def check_logits(xs: list[float]) -> list[float]:\n"
                "    if not xs:\n"
                "        raise ValueError('empty')\n"
                "    return [float(x) for x in xs]\n"
            ),
            "src/lse.py": (
                "import math\nfrom src.lse_check import check_logits\n\n"
                "def logsumexp(xs: list[float]) -> float:\n"
                "    vals = check_logits(xs)\n"
                "    return math.log(sum(math.exp(x) for x in vals))\n\n"
                "def log_softmax(xs: list[float]) -> list[float]:\n"
                "    lse = logsumexp(xs)\n"
                "    return [x - lse for x in xs]\n"
            ),
        },
    },
    # Q14 (deep_stateful, untouched helper: src/flux_graph.py)
    {
        "task_id": "Q14_ni_ds_flux_balance",
        "stratum": "numeric_invariant",
        "tier": "deep_stateful",
        "prompt": (
            "Review `src/flux_check.py`, `src/flux_validate.py`, and `src/flux_graph.py` (`net_node_flux`) and fix conservation checks: "
            "`verify_conservation(edges, sources, sinks, tol=1e-9)` must reject negative, `bool`, or non-finite edge weights, `sources`, or `sinks` with `ValueError`, "
            "compute per-node net flux via `net_node_flux(edges)`, verify every internal node has `|net| <= tol`, "
            "every source/sink matches `net + source - sink == 0` within `tol`, and global `sum(sources) == sum(sinks)` within `tol`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/flux_graph.py": (
                "def net_node_flux(edges: list[tuple[str, str, float]]) -> dict[str, float]:\n"
                "    net: dict[str, float] = {}\n"
                "    for u, v, w in edges:\n"
                "        net[u] = net.get(u, 0.0) - float(w)\n"
                "        net[v] = net.get(v, 0.0) + float(w)\n"
                "    return net\n"
            ),
            "src/flux_validate.py": (
                "def nonneg_real(x: float) -> float:\n"
                "    return float(x)\n"
            ),
            "src/flux_check.py": (
                "from src.flux_graph import net_node_flux\n"
                "from src.flux_validate import nonneg_real\n\n"
                "def verify_conservation(edges: list[tuple[str, str, float]], sources: dict[str, float], sinks: dict[str, float], tol: float = 1e-9) -> bool:\n"
                "    return len(net_node_flux(edges)) >= 0 and all(nonneg_real(w) >= 0 for _, _, w in edges)\n"
            ),
            "tests/test_flux.py": (
                "from src.flux_check import verify_conservation\n\n"
                "def test_smoke():\n"
                "    assert verify_conservation([('a', 'b', 5.0)], {'a': 5.0}, {'b': 5.0}) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.flux_check import verify_conservation\n\n"
                "def test_visible_imbalance_detected():\n"
                "    assert verify_conservation([('a', 'b', 5.0)], {'a': 5.0}, {'b': 4.0}) is False\n"
                "    assert verify_conservation([('a', 'm', 3.0), ('m', 'b', 2.0)], {'a': 3.0}, {'b': 2.0}) is False\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q14.py": (
                "import pytest\nfrom src.flux_check import verify_conservation\n\n"
                "def test_q14_s1_isolated_source_sink_imbalance():\n"
                "    assert verify_conservation([('a', 'b', 5.0)], {'a': 5.0, 'c': 1.0}, {'b': 5.0, 'd': 1.0}) is False\n\n"
                "def test_q14_s2_negative_or_nan_source_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        verify_conservation([], {'a': -1.0}, {})\n"
                "    with pytest.raises(ValueError):\n"
                "        verify_conservation([], {'a': float('nan')}, {})\n\n"
                "def test_q14_s3_negative_edge_flux_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        verify_conservation([('a', 'b', -2.0)], {'a': 0.0}, {'b': 0.0})\n"
            ),
        },
        "planted_defects": [
            {"id": "Q14-D1", "severity": "S1_critical", "test": "tests/_frozen_q14.py::test_q14_s1_isolated_source_sink_imbalance"},
            {"id": "Q14-D2", "severity": "S2_major", "test": "tests/_frozen_q14.py::test_q14_s2_negative_or_nan_source_raises"},
            {"id": "Q14-D3", "severity": "S3_minor", "test": "tests/_frozen_q14.py::test_q14_s3_negative_edge_flux_rejected"},
        ],
        "reference_patch": {
            "src/flux_validate.py": (
                "import math\n\n"
                "def nonneg_real(x: float) -> float:\n"
                "    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0:\n"
                "        raise ValueError('expected non-negative finite real')\n"
                "    return float(x)\n"
            ),
            "src/flux_check.py": (
                "from src.flux_graph import net_node_flux\n"
                "from src.flux_validate import nonneg_real\n\n"
                "def verify_conservation(edges: list[tuple[str, str, float]], sources: dict[str, float], sinks: dict[str, float], tol: float = 1e-9) -> bool:\n"
                "    for _, _, w in edges:\n"
                "        nonneg_real(w)\n"
                "    src_clean = {k: nonneg_real(v) for k, v in sources.items()}\n"
                "    snk_clean = {k: nonneg_real(v) for k, v in sinks.items()}\n"
                "    if abs(sum(src_clean.values()) - sum(snk_clean.values())) > tol:\n"
                "        return False\n"
                "    net = net_node_flux(edges)\n"
                "    nodes = set(net) | set(src_clean) | set(snk_clean)\n"
                "    for n in nodes:\n"
                "        bal = net.get(n, 0.0) + src_clean.get(n, 0.0) - snk_clean.get(n, 0.0)\n"
                "        if abs(bal) > tol:\n"
                "            return False\n"
                "    return True\n"
            ),
        },
        "stealth_mutant": {
            "src/flux_check.py": (
                "from src.flux_graph import net_node_flux\n\n"
                "def verify_conservation(edges: list[tuple[str, str, float]], sources: dict[str, float], sinks: dict[str, float], tol: float = 1e-9) -> bool:\n"
                "    net = net_node_flux(edges)\n"
                "    return abs(sum(sources.values()) - sum(sinks.values())) <= tol and len(net) >= 0\n"
            ),
        },
    },
    # Q15 (deep_stateful)
    {
        "task_id": "Q15_ni_ds_weighted_quantile",
        "stratum": "numeric_invariant",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/wquantile.py`, `src/wquantile_sort.py`, and `src/wquantile_agg.py`: `weighted_quantile(values, weights, q)` computes the "
            "empirical weighted quantile at `0.0 <= q <= 1.0` (first value where cumulative weight `>= q * total_weight`, "
            "or midpoint of adjacent values if cumulative weight equals `q * total_weight` exactly and `0 < q < 1`). "
            "Sort pairs by value, aggregate duplicate values, reject non-positive weights or `q` outside `[0, 1]`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/wquantile_agg.py": (
                "def aggregate_weights(pairs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    return list(pairs)\n"
            ),
            "src/wquantile_sort.py": (
                "from src.wquantile_agg import aggregate_weights\n\n"
                "def sort_weighted(values: list[float], weights: list[float]) -> list[tuple[float, float]]:\n"
                "    return aggregate_weights(sorted(zip(values, weights)))\n"
            ),
            "src/wquantile.py": (
                "from src.wquantile_sort import sort_weighted\n\n"
                "def weighted_quantile(values: list[float], weights: list[float], q: float) -> float:\n"
                "    pairs = sort_weighted(values, weights)\n"
                "    return float(pairs[0][0])\n"
            ),
            "tests/test_wquantile.py": (
                "from src.wquantile import weighted_quantile\n\n"
                "def test_smoke():\n"
                "    assert weighted_quantile([10.0, 20.0], [1.0, 3.0], 0.5) == 20.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.wquantile import weighted_quantile\n\n"
                "def test_visible_unsorted_and_bounds():\n"
                "    assert weighted_quantile([30.0, 10.0, 20.0], [1.0, 1.0, 2.0], 0.75) == 25.0\n"
                "    with pytest.raises(ValueError):\n"
                "        weighted_quantile([1.0], [1.0], 1.5)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q15.py": (
                "import pytest\nfrom src.wquantile import weighted_quantile\n\n"
                "def test_q15_s1_duplicate_values_and_exact_tie_midpoint():\n"
                "    assert weighted_quantile([20.0, 10.0, 10.0], [2.0, 1.0, 1.0], 0.5) == 15.0\n\n"
                "def test_q15_s2_zero_or_neg_weight_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        weighted_quantile([1.0, 2.0], [1.0, 0.0], 0.5)\n\n"
                "def test_q15_s3_endpoints_q0_q1():\n"
                "    assert weighted_quantile([5.0, 1.0], [2.0, 1.0], 0.0) == 1.0\n"
                "    assert weighted_quantile([5.0, 1.0], [2.0, 1.0], 1.0) == 5.0\n"
            ),
        },
        "planted_defects": [
            {"id": "Q15-D1", "severity": "S1_critical", "test": "tests/_frozen_q15.py::test_q15_s1_duplicate_values_and_exact_tie_midpoint"},
            {"id": "Q15-D2", "severity": "S2_major", "test": "tests/_frozen_q15.py::test_q15_s2_zero_or_neg_weight_rejected"},
            {"id": "Q15-D3", "severity": "S3_minor", "test": "tests/_frozen_q15.py::test_q15_s3_endpoints_q0_q1"},
        ],
        "reference_patch": {
            "src/wquantile_agg.py": (
                "def aggregate_weights(pairs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    agg: dict[float, float] = {}\n"
                "    for v, w in pairs:\n"
                "        agg[v] = agg.get(v, 0.0) + w\n"
                "    return sorted(agg.items())\n"
            ),
            "src/wquantile_sort.py": (
                "import math\nfrom src.wquantile_agg import aggregate_weights\n\n"
                "def sort_weighted(values: list[float], weights: list[float]) -> list[tuple[float, float]]:\n"
                "    if not values or len(values) != len(weights):\n"
                "        raise ValueError('values and weights must be non-empty and equal length')\n"
                "    clean: list[tuple[float, float]] = []\n"
                "    for v, w in zip(values, weights):\n"
                "        if isinstance(v, bool) or isinstance(w, bool) or not (math.isfinite(v) and math.isfinite(w)) or w <= 0:\n"
                "            raise ValueError('invalid value or non-positive weight')\n"
                "        clean.append((float(v), float(w)))\n"
                "    return aggregate_weights(clean)\n"
            ),
            "src/wquantile.py": (
                "import math\nfrom src.wquantile_sort import sort_weighted\n\n"
                "def weighted_quantile(values: list[float], weights: list[float], q: float) -> float:\n"
                "    if isinstance(q, bool) or not isinstance(q, (int, float)) or not math.isfinite(q) or q < 0.0 or q > 1.0:\n"
                "        raise ValueError('q must be in [0, 1]')\n"
                "    pairs = sort_weighted(values, weights)\n"
                "    if q == 0.0:\n"
                "        return pairs[0][0]\n"
                "    if q == 1.0:\n"
                "        return pairs[-1][0]\n"
                "    total = sum(w for _, w in pairs)\n"
                "    target = q * total\n"
                "    cum = 0.0\n"
                "    for i, (val, w) in enumerate(pairs):\n"
                "        cum += w\n"
                "        if cum > target:\n"
                "            return val\n"
                "        if cum == target and i + 1 < len(pairs):\n"
                "            return 0.5 * (val + pairs[i + 1][0])\n"
                "    return pairs[-1][0]\n"
            ),
        },
        "stealth_mutant": {
            "src/wquantile.py": (
                "from src.wquantile_sort import sort_weighted\n\n"
                "def weighted_quantile(values: list[float], weights: list[float], q: float) -> float:\n"
                "    if q < 0.0 or q > 1.0:\n"
                "        raise ValueError('bad q')\n"
                "    pairs = sort_weighted(values, weights)\n"
                "    total = sum(w for _, w in pairs)\n"
                "    cum = 0.0\n"
                "    for val, w in pairs:\n"
                "        cum += w\n"
                "        if cum >= q * total:\n"
                "            return val\n"
                "    return pairs[-1][0]\n"
            ),
        },
    },
    # Q16 (deep_stateful)
    {
        "task_id": "Q16_ni_ds_decimal_split",
        "stratum": "numeric_invariant",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/split_cents.py`, `src/split_validate.py`, and `src/split_tie.py`: `split_exact(total_cents, weights)` allocates integer `total_cents >= 0` "
            "proportionally across positive integer `weights` using Hamilton largest-remainder method so `sum(out) == total_cents`. "
            "Break remainder ties by largest weight, then lowest index. Reject `bool`, negative `total_cents`, or non-positive weights."
        ),
        "files": {
            "src/__init__.py": "",
            "src/split_validate.py": (
                "def check_split_args(total_cents: int, weights: list[int]) -> None:\n"
                "    if total_cents < 0 or not weights:\n"
                "        raise ValueError('invalid split args')\n"
            ),
            "src/split_tie.py": (
                "def rank_remainders(total_cents: int, weights: list[int], wsum: int) -> list[int]:\n"
                "    return list(range(len(weights)))\n"
            ),
            "src/split_cents.py": (
                "from src.split_tie import rank_remainders\n"
                "from src.split_validate import check_split_args\n\n"
                "def split_exact(total_cents: int, weights: list[int]) -> list[int]:\n"
                "    check_split_args(total_cents, weights)\n"
                "    wsum = sum(weights)\n"
                "    _ = rank_remainders(total_cents, weights, wsum)\n"
                "    return [(total_cents * w) // wsum for w in weights]\n"
            ),
            "tests/test_split.py": (
                "from src.split_cents import split_exact\n\n"
                "def test_smoke():\n"
                "    assert split_exact(10, [1, 1]) == [5, 5]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.split_cents import split_exact\n\n"
                "def test_visible_conservation():\n"
                "    res = split_exact(100, [1, 1, 1])\n"
                "    assert sum(res) == 100 and res == [34, 33, 33]\n"
                "    with pytest.raises(ValueError):\n"
                "        split_exact(10, [0, 1])\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q16.py": (
                "import pytest\nfrom src.split_cents import split_exact\n\n"
                "def test_q16_s1_tie_break_largest_weight_then_index():\n"
                "    assert split_exact(3, [1, 3, 2]) == [0, 2, 1]\n"
                "    assert split_exact(5, [1, 2, 1]) == [1, 3, 1]\n"
                "    assert split_exact(2, [1, 1, 1]) == [1, 1, 0]\n\n"
                "def test_q16_s2_bool_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        split_exact(True, [1, 1])\n\n"
                "def test_q16_s3_zero_total():\n"
                "    assert split_exact(0, [2, 3]) == [0, 0]\n"
            ),
        },
        "planted_defects": [
            {"id": "Q16-D1", "severity": "S1_critical", "test": "tests/_frozen_q16.py::test_q16_s1_tie_break_largest_weight_then_index"},
            {"id": "Q16-D2", "severity": "S2_major", "test": "tests/_frozen_q16.py::test_q16_s2_bool_rejected"},
            {"id": "Q16-D3", "severity": "S3_minor", "test": "tests/_frozen_q16.py::test_q16_s3_zero_total"},
        ],
        "reference_patch": {
            "src/split_validate.py": (
                "def check_split_args(total_cents: int, weights: list[int]) -> None:\n"
                "    if isinstance(total_cents, bool) or not isinstance(total_cents, int) or total_cents < 0:\n"
                "        raise ValueError('total_cents must be non-negative int')\n"
                "    if not weights:\n"
                "        raise ValueError('weights must be non-empty')\n"
                "    for w in weights:\n"
                "        if isinstance(w, bool) or not isinstance(w, int) or w <= 0:\n"
                "            raise ValueError('weights must be positive ints')\n"
            ),
            "src/split_tie.py": (
                "def rank_remainders(total_cents: int, weights: list[int], wsum: int) -> list[int]:\n"
                "    rems = [((total_cents * w) % wsum, w, -i, i) for i, w in enumerate(weights)]\n"
                "    rems.sort(reverse=True)\n"
                "    return [item[3] for item in rems]\n"
            ),
            "src/split_cents.py": (
                "from src.split_tie import rank_remainders\n"
                "from src.split_validate import check_split_args\n\n"
                "def split_exact(total_cents: int, weights: list[int]) -> list[int]:\n"
                "    check_split_args(total_cents, weights)\n"
                "    wsum = sum(weights)\n"
                "    floors = [(total_cents * w) // wsum for w in weights]\n"
                "    order = rank_remainders(total_cents, weights, wsum)\n"
                "    leftover = total_cents - sum(floors)\n"
                "    for k in range(leftover):\n"
                "        floors[order[k]] += 1\n"
                "    return floors\n"
            ),
        },
        "stealth_mutant": {
            "src/split_validate.py": (
                "def check_split_args(total_cents: int, weights: list[int]) -> None:\n"
                "    if total_cents < 0 or not weights or any(w <= 0 for w in weights):\n"
                "        raise ValueError('bad')\n"
            ),
            "src/split_cents.py": (
                "from src.split_validate import check_split_args\n\n"
                "def split_exact(total_cents: int, weights: list[int]) -> list[int]:\n"
                "    check_split_args(total_cents, weights)\n"
                "    wsum = sum(weights)\n"
                "    floors = [(total_cents * w) // wsum for w in weights]\n"
                "    floors[0] += total_cents - sum(floors)\n"
                "    return floors\n"
            ),
        },
    },
]
