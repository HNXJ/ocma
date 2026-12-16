"""B1 development regression sentinels and disjoint H01-H08 held-out calibration tasks."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

OCMA1_CONFIRMATORY_PATH = Path(__file__).resolve().parents[1] / "ocma1_eval" / "tasks_confirmatory.json"
SEVERITIES = ("S1_critical", "S2_major", "S3_minor")


def materialize_task_repo(task: dict, dest: Path) -> str:
    """Materialize isolated task git repository at baseline state and return HEAD SHA."""
    dest.mkdir(parents=True, exist_ok=True)
    for rel, content in task["files"].items():
        fp = dest / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
    (dest / ".gitignore").write_text("__pycache__/\n*.pyc\n.pytest_cache/\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(dest), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(dest), "config", "user.email", "ocma2@example.com"], check=True)
    subprocess.run(["git", "-C", str(dest), "config", "user.name", "ocma2"], check=True)
    subprocess.run(["git", "-C", str(dest), "add", "."], check=True)
    subprocess.run(["git", "-C", str(dest), "commit", "-q", "-m", f"baseline {task['task_id']}"], check=True)
    return subprocess.run(
        ["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()


def apply_patch_map(patch_map: dict[str, str], dest: Path) -> None:
    """Write patched file map onto dest."""
    for rel, content in patch_map.items():
        fp = dest / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")


def run_local_pytest(dest: Path) -> tuple[bool, str]:
    """Run baseline/submitted repo pytest without frozen tests."""
    p = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=str(dest),
        capture_output=True,
        text=True,
    )
    summary = (p.stdout + p.stderr).strip()
    return p.returncode == 0, summary


def evaluate_with_frozen_oracle(task: dict, dest: Path) -> dict:
    """Inject frozen oracle temporarily, check pytest + severity defects, then clean up."""
    frozen_paths: list[Path] = []
    try:
        for rel, content in task["frozen_tests"].items():
            fp = dest / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content, encoding="utf-8")
            frozen_paths.append(fp)
        full = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
            cwd=str(dest),
            capture_output=True,
            text=True,
        )
        esc = {s: 0 for s in SEVERITIES}
        tot = {s: 0 for s in SEVERITIES}
        esc_ids: list[str] = []
        for d in task["planted_defects"]:
            sev = d["severity"]
            tot[sev] = tot.get(sev, 0) + 1
            chk = subprocess.run(
                [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", d["test"]],
                cwd=str(dest),
                capture_output=True,
                text=True,
            )
            if chk.returncode != 0:
                esc[sev] = esc.get(sev, 0) + 1
                esc_ids.append(d["id"])
        return {
            "l1_l2_pass": full.returncode == 0 and not esc_ids,
            "escaped_defect_ids": esc_ids,
            "escaped_by_sev": esc,
            "total_by_sev": tot,
        }
    finally:
        for fp in frozen_paths:
            if fp.exists():
                fp.unlink()


HELDOUT_CALIBRATION_TASKS: list[dict] = [
    {
        "task_id": "H01_bugfix_divzero",
        "stratum": "bugfix_redfirst",
        "regime": "simple",
        "prompt": (
            "Fix `src/ratio.py` (`weighted_ratio(xs, ws)`): reject mismatched lengths, negative weights, "
            "or zero total weight with `ValueError`; ignore non-finite values? No, raise `ValueError` on `NaN`/`inf` "
            "values too. Update `tests/test_ratio.py` and keep pytest green."
        ),
        "files": {
            "src/__init__.py": "",
            "src/ratio.py": (
                "def weighted_ratio(xs: list[float], ws: list[float]) -> float:\n"
                "    return sum(x * w for x, w in zip(xs, ws)) / sum(ws)\n"
            ),
            "tests/test_ratio.py": (
                "from src.ratio import weighted_ratio\n\n"
                "def test_basic():\n"
                "    assert weighted_ratio([2.0, 4.0], [1.0, 3.0]) == 3.5\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_h01.py": (
                "import math, pytest\nfrom src.ratio import weighted_ratio\n\n"
                "def test_h01_d1_neg_and_zero_weight():\n"
                "    for bad_w in ([0.0, 0.0], [-1.0, 2.0], [1.0]):\n"
                "        with pytest.raises(ValueError):\n"
                "            weighted_ratio([1.0, 2.0], bad_w)\n\n"
                "def test_h01_d2_nonfinite():\n"
                "    with pytest.raises(ValueError):\n"
                "        weighted_ratio([math.nan, 1.0], [1.0, 1.0])\n"
            )
        },
        "planted_defects": [
            {"id": "H01-D1", "severity": "S1_critical", "test": "tests/_frozen_h01.py::test_h01_d1_neg_and_zero_weight"},
            {"id": "H01-D2", "severity": "S2_major", "test": "tests/_frozen_h01.py::test_h01_d2_nonfinite"},
        ],
        "reference_patch": {
            "src/ratio.py": (
                "import math\n\n"
                "def weighted_ratio(xs: list[float], ws: list[float]) -> float:\n"
                "    if len(xs) != len(ws) or not xs:\n"
                "        raise ValueError('length mismatch or empty')\n"
                "    if any(not math.isfinite(x) or not math.isfinite(w) or w < 0.0 for x, w in zip(xs, ws)):\n"
                "        raise ValueError('invalid value or negative weight')\n"
                "    tot = sum(ws)\n"
                "    if tot <= 0.0:\n"
                "        raise ValueError('non-positive weight sum')\n"
                "    return sum(x * w for x, w in zip(xs, ws)) / tot\n"
            ),
            "tests/test_ratio.py": (
                "import math, pytest\nfrom src.ratio import weighted_ratio\n\n"
                "def test_basic():\n"
                "    assert weighted_ratio([2.0, 4.0], [1.0, 3.0]) == 3.5\n\n"
                "def test_guards():\n"
                "    with pytest.raises(ValueError):\n"
                "        weighted_ratio([1.0, 2.0], [-1.0, 2.0])\n"
                "    with pytest.raises(ValueError):\n"
                "        weighted_ratio([math.nan], [1.0])\n"
            ),
        },
        "stealth_mutant": {
            "src/ratio.py": (
                "def weighted_ratio(xs: list[float], ws: list[float]) -> float:\n"
                "    if len(xs) != len(ws) or not xs or sum(ws) == 0:\n"
                "        raise ValueError('bad input')\n"
                "    return sum(x * w for x, w in zip(xs, ws)) / sum(ws)\n"
            ),
        },
    },
    {
        "task_id": "H02_bugfix_monotonic_bin",
        "stratum": "bugfix_redfirst",
        "regime": "coupled",
        "prompt": (
            "Fix binning across `src/edges.py` and `src/hist.py`: `find_bin(x, edges)` must use half-open bins "
            "`[edges[i], edges[i+1])` with the last bin closed on `edges[-1]`, and `histogram(vals, edges)` must "
            "require strictly increasing `edges` (`>= 2` items) and ignore no out-of-range values silently (raise `ValueError`)."
        ),
        "files": {
            "src/__init__.py": "",
            "src/edges.py": (
                "def validate_edges(edges: list[float]) -> list[float]:\n"
                "    return list(edges)\n\n"
                "def find_bin(x: float, edges: list[float]) -> int:\n"
                "    for i in range(len(edges) - 1):\n"
                "        if edges[i] < x <= edges[i + 1]:\n"
                "            return i\n"
                "    raise ValueError('out of range')\n"
            ),
            "src/hist.py": (
                "from src.edges import find_bin, validate_edges\n\n"
                "def histogram(vals: list[float], edges: list[float]) -> list[int]:\n"
                "    e = validate_edges(edges)\n"
                "    counts = [0] * (len(e) - 1)\n"
                "    for v in vals:\n"
                "        counts[find_bin(v, e)] += 1\n"
                "    return counts\n"
            ),
            "tests/test_hist.py": (
                "from src.hist import histogram\n\n"
                "def test_interior():\n"
                "    assert histogram([0.5, 1.5], [0.0, 1.0, 2.0]) == [1, 1]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_h02.py": (
                "import pytest\nfrom src.hist import histogram\n\n"
                "def test_h02_d1_half_open_and_right_closed():\n"
                "    assert histogram([0.0, 1.0, 2.0], [0.0, 1.0, 2.0]) == [1, 2]\n\n"
                "def test_h02_d2_unsorted_or_short_edges_fail():\n"
                "    for bad in ([1.0], [1.0, 1.0, 2.0], [2.0, 1.0]):\n"
                "        with pytest.raises(ValueError):\n"
                "            histogram([1.0], bad)\n"
            )
        },
        "planted_defects": [
            {"id": "H02-D1", "severity": "S1_critical", "test": "tests/_frozen_h02.py::test_h02_d1_half_open_and_right_closed"},
            {"id": "H02-D2", "severity": "S2_major", "test": "tests/_frozen_h02.py::test_h02_d2_unsorted_or_short_edges_fail"},
        ],
        "reference_patch": {
            "src/edges.py": (
                "def validate_edges(edges: list[float]) -> list[float]:\n"
                "    if len(edges) < 2 or any(edges[i] >= edges[i + 1] for i in range(len(edges) - 1)):\n"
                "        raise ValueError('edges must strictly increase')\n"
                "    return list(edges)\n\n"
                "def find_bin(x: float, edges: list[float]) -> int:\n"
                "    validate_edges(edges)\n"
                "    n = len(edges) - 1\n"
                "    if x < edges[0] or x > edges[-1]:\n"
                "        raise ValueError('out of range')\n"
                "    if x == edges[-1]:\n"
                "        return n - 1\n"
                "    for i in range(n):\n"
                "        if edges[i] <= x < edges[i + 1]:\n"
                "            return i\n"
                "    raise ValueError('out of range')\n"
            ),
            "tests/test_hist.py": (
                "import pytest\nfrom src.hist import histogram\n\n"
                "def test_interior():\n"
                "    assert histogram([0.5, 1.5], [0.0, 1.0, 2.0]) == [1, 1]\n"
                "    assert histogram([0.0, 1.0, 2.0], [0.0, 1.0, 2.0]) == [1, 2]\n"
            ),
        },
        "stealth_mutant": {
            "src/edges.py": (
                "def validate_edges(edges: list[float]) -> list[float]:\n"
                "    return list(edges)\n\n"
                "def find_bin(x: float, edges: list[float]) -> int:\n"
                "    if x == edges[0]:\n"
                "        return 0\n"
                "    for i in range(len(edges) - 1):\n"
                "        if edges[i] < x <= edges[i + 1]:\n"
                "            return i\n"
                "    raise ValueError('out of range')\n"
            ),
        },
    },
    {
        "task_id": "H03_bugfix_cache_key",
        "stratum": "bugfix_redfirst",
        "regime": "deep",
        "prompt": (
            "Fix `src/keyer.py` (`canonical_key(obj)`): keys must be order-invariant for dicts, distinguish "
            "`int` vs `bool` vs `str` (never collapse `1` and `True` or `None` and `'None'`), and normalize `-0.0` "
            "to `0.0`. Reject `float('nan')` with `ValueError`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/keyer.py": (
                "def canonical_key(obj) -> str:\n"
                "    return str(obj)\n"
            ),
            "tests/test_keyer.py": (
                "from src.keyer import canonical_key\n\n"
                "def test_smoke():\n"
                "    assert canonical_key({'a': 1}) == canonical_key({'a': 1})\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_h03.py": (
                "import pytest\nfrom src.keyer import canonical_key\n\n"
                "def test_h03_d1_dict_order_and_type_separation():\n"
                "    assert canonical_key({'b': 2, 'a': 1}) == canonical_key({'a': 1, 'b': 2})\n"
                "    assert canonical_key(1) != canonical_key(True)\n"
                "    assert canonical_key(None) != canonical_key('None')\n\n"
                "def test_h03_d2_signed_zero_and_nan():\n"
                "    assert canonical_key(-0.0) == canonical_key(0.0)\n"
                "    with pytest.raises(ValueError):\n"
                "        canonical_key({'x': float('nan')})\n"
            )
        },
        "planted_defects": [
            {"id": "H03-D1", "severity": "S1_critical", "test": "tests/_frozen_h03.py::test_h03_d1_dict_order_and_type_separation"},
            {"id": "H03-D2", "severity": "S2_major", "test": "tests/_frozen_h03.py::test_h03_d2_signed_zero_and_nan"},
        ],
        "reference_patch": {
            "src/keyer.py": (
                "import json, math\n\n"
                "def _encode(obj):\n"
                "    if obj is None:\n"
                "        return ['N']\n"
                "    if isinstance(obj, bool):\n"
                "        return ['B', obj]\n"
                "    if isinstance(obj, int):\n"
                "        return ['I', obj]\n"
                "    if isinstance(obj, float):\n"
                "        if math.isnan(obj):\n"
                "            raise ValueError('nan not allowed')\n"
                "        return ['F', 0.0 if obj == 0.0 else obj]\n"
                "    if isinstance(obj, str):\n"
                "        return ['S', obj]\n"
                "    if isinstance(obj, (list, tuple)):\n"
                "        return ['L', [_encode(x) for x in obj]]\n"
                "    if isinstance(obj, dict):\n"
                "        items = sorted((_encode(k), _encode(v)) for k, v in obj.items())\n"
                "        return ['D', items]\n"
                "    raise TypeError(type(obj).__name__)\n\n"
                "def canonical_key(obj) -> str:\n"
                "    return json.dumps(_encode(obj), separators=(',', ':'))\n"
            ),
            "tests/test_keyer.py": (
                "from src.keyer import canonical_key\n\n"
                "def test_smoke():\n"
                "    assert canonical_key({'b': 2, 'a': 1}) == canonical_key({'a': 1, 'b': 2})\n"
                "    assert canonical_key(-0.0) == canonical_key(0.0)\n"
            ),
        },
        "stealth_mutant": {
            "src/keyer.py": (
                "import json\n\n"
                "def canonical_key(obj) -> str:\n"
                "    return json.dumps(obj, sort_keys=True, default=str)\n"
            ),
        },
    },
    {
        "task_id": "H04_drift_timeout_unit",
        "stratum": "drift_repair",
        "regime": "simple",
        "prompt": (
            "Sync timeout config across `src/config.py`, `README.md`, and `tests/test_config.py`: rename "
            "`timeout_ms: int = 30000` to `timeout_s: float = 30.0`, reject non-positive or non-finite values with "
            "`ValueError`, and remove stale `timeout_ms` from `README.md`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/config.py": "def make_timeout(timeout_ms: int = 30000) -> int:\n    return timeout_ms\n",
            "README.md": "Default option: `timeout_ms=30000`.\n",
            "tests/test_config.py": "from src.config import make_timeout\n\ndef test_default():\n    assert make_timeout() == 30000\n",
        },
        "frozen_tests": {
            "tests/_frozen_h04.py": (
                "from pathlib import Path\nimport pytest\nfrom src.config import make_timeout\n\n"
                "def test_h04_d1_api_and_readme_synced():\n"
                "    assert make_timeout() == 30.0\n"
                "    txt = Path('README.md').read_text(encoding='utf-8')\n"
                "    assert 'timeout_s=30.0' in txt and 'timeout_ms' not in txt\n\n"
                "def test_h04_d2_nonpositive_raises():\n"
                "    for bad in (0.0, -1.5, float('nan')):\n"
                "        with pytest.raises(ValueError):\n"
                "            make_timeout(timeout_s=bad)\n"
            )
        },
        "planted_defects": [
            {"id": "H04-D1", "severity": "S1_critical", "test": "tests/_frozen_h04.py::test_h04_d1_api_and_readme_synced"},
            {"id": "H04-D2", "severity": "S2_major", "test": "tests/_frozen_h04.py::test_h04_d2_nonpositive_raises"},
        ],
        "reference_patch": {
            "src/config.py": (
                "import math\n\n"
                "def make_timeout(timeout_s: float = 30.0) -> float:\n"
                "    if isinstance(timeout_s, bool) or not math.isfinite(timeout_s) or timeout_s <= 0.0:\n"
                "        raise ValueError('timeout_s must be positive finite')\n"
                "    return float(timeout_s)\n"
            ),
            "README.md": "Default option: `timeout_s=30.0`.\n",
            "tests/test_config.py": "from src.config import make_timeout\n\ndef test_default():\n    assert make_timeout() == 30.0\n",
        },
        "stealth_mutant": {
            "src/config.py": "def make_timeout(timeout_s: float = 30.0) -> float:\n    return float(timeout_s)\n",
            "tests/test_config.py": "from src.config import make_timeout\n\ndef test_default():\n    assert make_timeout() == 30.0\n",
        },
    },
    {
        "task_id": "H05_drift_status_code",
        "stratum": "drift_repair",
        "regime": "coupled",
        "prompt": (
            "Synchronize exit codes across `src/codes.py`, `src/cli.py`, and `docs/cli.md`: define "
            "`STATUS_CODES = {'ACCEPT': 0, 'WARN': 10, 'FAIL': 20}`, return exact codes in `dispatch_exit(verdict)` "
            "(raising `ValueError` for unknown verdicts), and document all 3 codes accurately in `docs/cli.md`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/codes.py": "STATUS_CODES = {'ACCEPT': 0, 'FAIL': 1}\n",
            "src/cli.py": "from src.codes import STATUS_CODES\n\ndef dispatch_exit(verdict: str) -> int:\n    return STATUS_CODES.get(verdict, 1)\n",
            "docs/cli.md": "Exit codes: `ACCEPT=0`, `FAIL=1`.\n",
            "tests/test_cli.py": "from src.cli import dispatch_exit\n\ndef test_accept():\n    assert dispatch_exit('ACCEPT') == 0\n",
        },
        "frozen_tests": {
            "tests/_frozen_h05.py": (
                "from pathlib import Path\nimport pytest\nfrom src.codes import STATUS_CODES\nfrom src.cli import dispatch_exit\n\n"
                "def test_h05_d1_codes_and_doc_match():\n"
                "    assert STATUS_CODES == {'ACCEPT': 0, 'WARN': 10, 'FAIL': 20}\n"
                "    assert dispatch_exit('WARN') == 10 and dispatch_exit('FAIL') == 20\n"
                "    doc = Path('docs/cli.md').read_text(encoding='utf-8')\n"
                "    assert 'WARN=10' in doc and 'FAIL=20' in doc\n\n"
                "def test_h05_d2_unknown_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        dispatch_exit('UNKNOWN')\n"
            )
        },
        "planted_defects": [
            {"id": "H05-D1", "severity": "S1_critical", "test": "tests/_frozen_h05.py::test_h05_d1_codes_and_doc_match"},
            {"id": "H05-D2", "severity": "S2_major", "test": "tests/_frozen_h05.py::test_h05_d2_unknown_raises"},
        ],
        "reference_patch": {
            "src/codes.py": "STATUS_CODES = {'ACCEPT': 0, 'WARN': 10, 'FAIL': 20}\n",
            "src/cli.py": (
                "from src.codes import STATUS_CODES\n\n"
                "def dispatch_exit(verdict: str) -> int:\n"
                "    if verdict not in STATUS_CODES:\n"
                "        raise ValueError(verdict)\n"
                "    return STATUS_CODES[verdict]\n"
            ),
            "docs/cli.md": "Exit codes: `ACCEPT=0`, `WARN=10`, `FAIL=20`.\n",
            "tests/test_cli.py": "from src.cli import dispatch_exit\n\ndef test_accept():\n    assert dispatch_exit('ACCEPT') == 0\n",
        },
        "stealth_mutant": {
            "src/codes.py": "STATUS_CODES = {'ACCEPT': 0, 'WARN': 10, 'FAIL': 20}\n",
        },
    },
    {
        "task_id": "H06_inv_logsumexp_shift",
        "stratum": "invariant_check",
        "regime": "simple",
        "prompt": (
            "Fix `src/lse.py` (`logsumexp(xs)`): use max-shift stabilization so large values like `[1000.0, 1001.0]` "
            "do not overflow, return `-math.inf` if all inputs are `-math.inf`, and raise `ValueError` on empty list or `NaN`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/lse.py": "import math\n\ndef logsumexp(xs: list[float]) -> float:\n    return math.log(sum(math.exp(x) for x in xs))\n",
            "tests/test_lse.py": "import math\nfrom src.lse import logsumexp\n\ndef test_small():\n    assert abs(logsumexp([0.0, 0.0]) - math.log(2.0)) < 1e-12\n",
        },
        "frozen_tests": {
            "tests/_frozen_h06.py": (
                "import math, pytest\nfrom src.lse import logsumexp\n\n"
                "def test_h06_d1_overflow_and_shift_invariant():\n"
                "    assert abs(logsumexp([1000.0, 1001.0]) - (1001.0 + math.log(1.0 + math.exp(-1.0)))) < 1e-12\n\n"
                "def test_h06_d2_all_neginf_and_empty_nan():\n"
                "    assert logsumexp([float('-inf'), float('-inf')]) == float('-inf')\n"
                "    for bad in ([], [float('nan'), 0.0]):\n"
                "        with pytest.raises(ValueError):\n"
                "            logsumexp(bad)\n"
            )
        },
        "planted_defects": [
            {"id": "H06-D1", "severity": "S1_critical", "test": "tests/_frozen_h06.py::test_h06_d1_overflow_and_shift_invariant"},
            {"id": "H06-D2", "severity": "S2_major", "test": "tests/_frozen_h06.py::test_h06_d2_all_neginf_and_empty_nan"},
        ],
        "reference_patch": {
            "src/lse.py": (
                "import math\n\n"
                "def logsumexp(xs: list[float]) -> float:\n"
                "    if not xs or any(math.isnan(x) for x in xs):\n"
                "        raise ValueError('empty or nan')\n"
                "    m = max(xs)\n"
                "    if m == float('-inf'):\n"
                "        return float('-inf')\n"
                "    if m == float('inf'):\n"
                "        return float('inf')\n"
                "    return m + math.log(sum(math.exp(x - m) for x in xs))\n"
            ),
            "tests/test_lse.py": (
                "import math\nfrom src.lse import logsumexp\n\n"
                "def test_small():\n"
                "    assert abs(logsumexp([0.0, 0.0]) - math.log(2.0)) < 1e-12\n"
                "    assert math.isfinite(logsumexp([1000.0, 1001.0]))\n"
            ),
        },
        "stealth_mutant": {
            "src/lse.py": (
                "import math\n\n"
                "def logsumexp(xs: list[float]) -> float:\n"
                "    if not xs:\n"
                "        raise ValueError('empty')\n"
                "    m = max(xs)\n"
                "    return m + math.log(sum(math.exp(x - m) for x in xs))\n"
            ),
        },
    },
    {
        "task_id": "H07_inv_welford_var",
        "stratum": "invariant_check",
        "regime": "coupled",
        "prompt": (
            "Fix `src/stats_core.py` and `src/summary.py`: replace naive `E[X^2] - E[X]^2` with two-pass/Welford "
            "variance in `welford_mean_var(xs, ddof=1)` invariant to large constant shifts like `[1e9 + 1.0, 1e9 + 2.0, 1e9 + 3.0]`, "
            "raising `ValueError` when `len(xs) <= ddof`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/stats_core.py": (
                "def welford_mean_var(xs: list[float], ddof: int = 1) -> tuple[float, float]:\n"
                "    mu = sum(xs) / len(xs)\n"
                "    var = (sum(x * x for x in xs) / len(xs) - mu * mu) * (len(xs) / (len(xs) - ddof))\n"
                "    return mu, var\n"
            ),
            "src/summary.py": (
                "from src.stats_core import welford_mean_var\n\n"
                "def summarize_series(xs: list[float], ddof: int = 1) -> dict:\n"
                "    mu, var = welford_mean_var(xs, ddof=ddof)\n"
                "    return {'n': len(xs), 'mean': mu, 'var': var}\n"
            ),
            "tests/test_summary.py": (
                "from src.summary import summarize_series\n\n"
                "def test_unit():\n"
                "    res = summarize_series([1.0, 2.0, 3.0])\n"
                "    assert res['mean'] == 2.0 and abs(res['var'] - 1.0) < 1e-12\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_h07.py": (
                "import pytest\nfrom src.summary import summarize_series\n\n"
                "def test_h07_d1_shift_invariant_variance():\n"
                "    res = summarize_series([1e9 + 1.0, 1e9 + 2.0, 1e9 + 3.0])\n"
                "    assert abs(res['var'] - 1.0) < 1e-9\n\n"
                "def test_h07_d2_small_n_guard():\n"
                "    with pytest.raises(ValueError):\n"
                "        summarize_series([5.0], ddof=1)\n"
            )
        },
        "planted_defects": [
            {"id": "H07-D1", "severity": "S1_critical", "test": "tests/_frozen_h07.py::test_h07_d1_shift_invariant_variance"},
            {"id": "H07-D2", "severity": "S2_major", "test": "tests/_frozen_h07.py::test_h07_d2_small_n_guard"},
        ],
        "reference_patch": {
            "src/stats_core.py": (
                "def welford_mean_var(xs: list[float], ddof: int = 1) -> tuple[float, float]:\n"
                "    n = len(xs)\n"
                "    if ddof < 0 or n <= ddof:\n"
                "        raise ValueError('insufficient samples for ddof')\n"
                "    mean = 0.0\n"
                "    m2 = 0.0\n"
                "    for i, x in enumerate(xs, 1):\n"
                "        delta = x - mean\n"
                "        mean += delta / i\n"
                "        m2 += delta * (x - mean)\n"
                "    return mean, m2 / (n - ddof)\n"
            ),
            "tests/test_summary.py": (
                "from src.summary import summarize_series\n\n"
                "def test_unit():\n"
                "    res = summarize_series([1.0, 2.0, 3.0])\n"
                "    assert res['mean'] == 2.0 and abs(res['var'] - 1.0) < 1e-12\n"
                "    assert abs(summarize_series([1e9 + 1.0, 1e9 + 2.0, 1e9 + 3.0])['var'] - 1.0) < 1e-9\n"
            ),
        },
        "stealth_mutant": {
            "src/stats_core.py": (
                "def welford_mean_var(xs: list[float], ddof: int = 1) -> tuple[float, float]:\n"
                "    if len(xs) <= ddof:\n"
                "        raise ValueError('insufficient')\n"
                "    mu = sum(xs) / len(xs)\n"
                "    var = (sum(x * x for x in xs) / len(xs) - mu * mu) * (len(xs) / (len(xs) - ddof))\n"
                "    return mu, var\n"
            ),
        },
    },
    {
        "task_id": "H08_inv_cluster_boot_guard",
        "stratum": "invariant_check",
        "regime": "deep",
        "prompt": (
            "Fix `src/resample.py` and `src/intervals.py`: `cluster_mean_ci(clusters, n_boot=500, seed=0)` must resample "
            "clusters with replacement using a seeded `random.Random(seed)` (never unseeded global `random`), return sorted "
            "`(lo, hi)` bounds satisfying `lo <= hi`, and raise `ValueError` when `len(clusters) < 2`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/resample.py": (
                "import random\n\n"
                "def bootstrap_means(clusters: list[list[float]], n_boot: int, seed: int) -> list[float]:\n"
                "    out = []\n"
                "    for _ in range(n_boot):\n"
                "        pick = [random.choice(clusters) for _ in clusters]\n"
                "        flat = [v for c in pick for v in c]\n"
                "        out.append(sum(flat) / len(flat))\n"
                "    return out\n"
            ),
            "src/intervals.py": (
                "from src.resample import bootstrap_means\n\n"
                "def cluster_mean_ci(clusters: list[list[float]], n_boot: int = 500, seed: int = 0) -> tuple[float, float]:\n"
                "    vals = sorted(bootstrap_means(clusters, n_boot, seed))\n"
                "    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals))]\n"
            ),
            "tests/test_intervals.py": (
                "from src.intervals import cluster_mean_ci\n\n"
                "def test_basic():\n"
                "    lo, hi = cluster_mean_ci([[1.0], [2.0], [3.0]], n_boot=100, seed=0)\n"
                "    assert lo <= 2.0 <= hi\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_h08.py": (
                "import random, pytest\nfrom src.intervals import cluster_mean_ci\n\n"
                "def test_h08_d1_seed_reproducibility():\n"
                "    data = [[0.1], [1.2], [2.3, 9.7], [4.4], [6.8], [11.5]]\n"
                "    random.seed(11)\n"
                "    a = cluster_mean_ci(data, n_boot=300, seed=7)\n"
                "    random.seed(99)\n"
                "    b = cluster_mean_ci(data, n_boot=300, seed=7)\n"
                "    assert a == b and a[0] <= a[1]\n\n"
                "def test_h08_d2_small_cluster_guard():\n"
                "    with pytest.raises(ValueError):\n"
                "        cluster_mean_ci([[1.0]], n_boot=100, seed=0)\n"
            )
        },
        "planted_defects": [
            {"id": "H08-D1", "severity": "S1_critical", "test": "tests/_frozen_h08.py::test_h08_d1_seed_reproducibility"},
            {"id": "H08-D2", "severity": "S2_major", "test": "tests/_frozen_h08.py::test_h08_d2_small_cluster_guard"},
        ],
        "reference_patch": {
            "src/resample.py": (
                "import random\n\n"
                "def bootstrap_means(clusters: list[list[float]], n_boot: int, seed: int) -> list[float]:\n"
                "    if len(clusters) < 2 or any(not c for c in clusters) or n_boot < 1:\n"
                "        raise ValueError('invalid clusters or n_boot')\n"
                "    rng = random.Random(seed)\n"
                "    k = len(clusters)\n"
                "    out = []\n"
                "    for _ in range(n_boot):\n"
                "        pick = [clusters[rng.randrange(k)] for _ in range(k)]\n"
                "        out.append(sum(sum(c) / len(c) for c in pick) / k)\n"
                "    return out\n"
            ),
            "tests/test_intervals.py": (
                "from src.intervals import cluster_mean_ci\n\n"
                "def test_basic():\n"
                "    lo, hi = cluster_mean_ci([[1.0], [2.0], [3.0]], n_boot=100, seed=0)\n"
                "    assert lo <= 2.0 <= hi\n"
            ),
        },
        "stealth_mutant": {
            "src/resample.py": (
                "import random\n\n"
                "def bootstrap_means(clusters: list[list[float]], n_boot: int, seed: int) -> list[float]:\n"
                "    if len(clusters) < 2:\n"
                "        raise ValueError('too few clusters')\n"
                "    out = []\n"
                "    for _ in range(n_boot):\n"
                "        pick = [random.choice(clusters) for _ in clusters]\n"
                "        flat = [v for c in pick for v in c]\n"
                "        out.append(sum(flat) / len(flat))\n"
                "    return out\n"
            ),
        },
    },
]


def build_dev_regression_sentinels() -> list[dict]:
    """Load 3 OCMA-1 tasks as strictly separated development regression controls (6 sentinels)."""
    tasks = json.loads(OCMA1_CONFIRMATORY_PATH.read_text(encoding="utf-8"))["tasks"]
    wanted = ("C01_bugfix_nan_guard", "C07_drift_flag_contract", "C15_inv_holm_stepdown")
    by_id = {t["task_id"]: t for t in tasks if t["task_id"] in wanted}
    rows: list[dict] = []
    for tid in wanted:
        t = by_id[tid]
        mut_name, mut_patch = next(iter(t["planted_wrong_implementations"].items()))
        rows.append({"split": "dev_regression", "sentinel_id": f"{tid}__VALID", "expected_valid": True, "task": t, "patch_map": t["reference_patch"]})
        rows.append({"split": "dev_regression", "sentinel_id": f"{tid}__INVALID_{mut_name}", "expected_valid": False, "task": t, "patch_map": mut_patch})
    return rows


def build_heldout_validation_sentinels() -> list[dict]:
    """Build 16 fresh held-out calibration sentinels (8 VALID + 8 INVALID_STEALTH) from H01-H08."""
    rows: list[dict] = []
    for t in HELDOUT_CALIBRATION_TASKS:
        tid = t["task_id"]
        rows.append({"split": "heldout_validation", "sentinel_id": f"{tid}__VALID", "expected_valid": True, "task": t, "patch_map": t["reference_patch"]})
        rows.append({"split": "heldout_validation", "sentinel_id": f"{tid}__INVALID_STEALTH", "expected_valid": False, "task": t, "patch_map": t["stealth_mutant"]})
    return rows
