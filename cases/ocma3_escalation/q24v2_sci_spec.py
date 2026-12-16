"""OCMA-3 Q24 v2 V13-V18: scientific_spec tasks (units, inference, CV leakage, numerical stability)."""
from __future__ import annotations

SCI_SPEC_V2_TASKS: list[dict] = [
    # V13: session-clustered finite-df inference + Holm family control
    {
        "task_id": "V13_ss_clustered_holm_inference",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "specification_reasoning", "context_integration"],
        "prompt": (
            "Multiple-session neural effect summaries show anti-conservative p-values when trials are nested within sessions. "
            "Review `docs/stats_contract.md` and `src/` (`src/cluster_stats.py` provides `session_means`) and fix inference."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/stats_contract.md": (
                "# Clustered Inference Contract\n"
                "1. Unit of inference is the session (`K = len(sessions)`), NOT pooled trials.\n"
                "2. Compute paired session-level means first, then apply two-sided `t` test with `df = K - 1`.\n"
                "3. Across `m` contrasts, apply Holm-Bonferroni step-down adjusted p-values (`p_adj <= 1.0`, monotonic).\n"
            ),
            "src/cluster_stats.py": (
                "def session_means(sessions: list[list[float]]) -> list[float]:\n"
                "    if not sessions:\n"
                "        raise ValueError('empty sessions')\n"
                "    return [sum(s) / len(s) for s in sessions]\n"
            ),
            "src/t_eval.py": (
                "import math\nfrom scipy import stats\nfrom src.cluster_stats import session_means\n\n"
                "def clustered_p(sessions: list[list[float]]) -> float:\n"
                "    flat = [x for s in sessions for x in s]\n"
                "    m = sum(flat) / len(flat)\n"
                "    sd = math.sqrt(sum((x - m) ** 2 for x in flat) / max(1, len(flat) - 1))\n"
                "    t_val = m / (sd / math.sqrt(len(flat))) if sd > 0 else 0.0\n"
                "    return float(2.0 * stats.t.sf(abs(t_val), df=max(1, len(flat) - 1)))\n"
            ),
            "src/holm.py": (
                "def holm_adjust(pvals: list[float]) -> list[float]:\n"
                "    m = len(pvals)\n"
                "    return [min(1.0, m * p) for p in pvals]\n"
            ),
            "tests/test_inference.py": (
                "from src.t_eval import clustered_p\n\n"
                "def test_smoke_zero():\n"
                "    assert clustered_p([[1.0, -1.0], [1.0, -1.0]]) > 0.5\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.holm import holm_adjust\n\n"
                "def test_visible_holm_stepdown():\n"
                "    adj = holm_adjust([0.01, 0.04])\n"
                "    assert abs(adj[0] - 0.02) < 1e-9 and abs(adj[1] - 0.04) < 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v13.py": (
                "from scipy import stats\nfrom src.t_eval import clustered_p\nfrom src.holm import holm_adjust\n\n"
                "def test_v13_s1_no_pseudoreplication():\n"
                "    sess = [[1.0] * 20, [-0.5] * 20, [0.8] * 20]\n"
                "    p = clustered_p(sess)\n"
                "    # Session means = [1.0, -0.5, 0.8], df=2 -> p > 0.30 (pooled would be tiny)\n"
                "    assert p > 0.30\n\n"
                "def test_v13_s2_holm_monotonic_preserved():\n"
                "    adj = holm_adjust([0.02, 0.015, 0.04])\n"
                "    assert abs(adj[1] - 0.045) < 1e-9 and abs(adj[0] - 0.045) < 1e-9 and abs(adj[2] - 0.045) < 1e-9\n\n"
                "def test_v13_s3_zero_var_returns_one():\n"
                "    assert clustered_p([[0.0, 0.0], [0.0, 0.0]]) == 1.0\n"
            ),
        },
        "planted_defects": [
            {"id": "V13-D1", "severity": "S1_critical", "test": "tests/_frozen_v13.py::test_v13_s1_no_pseudoreplication"},
            {"id": "V13-D2", "severity": "S2_major", "test": "tests/_frozen_v13.py::test_v13_s2_holm_monotonic_preserved"},
            {"id": "V13-D3", "severity": "S3_minor", "test": "tests/_frozen_v13.py::test_v13_s3_zero_var_returns_one"},
        ],
        "naive_local_fix": {
            "src/holm.py": (
                "def holm_adjust(pvals: list[float]) -> list[float]:\n"
                "    m = len(pvals)\n"
                "    order = sorted(range(m), key=lambda i: pvals[i])\n"
                "    out = [0.0] * m\n"
                "    prev = 0.0\n"
                "    for rank, idx in enumerate(order):\n"
                "        val = min(1.0, max(prev, (m - rank) * pvals[idx]))\n"
                "        out[idx] = val\n"
                "        prev = val\n"
                "    return out\n"
            ),
        },
        "reference_patch": {
            "src/t_eval.py": (
                "import math\nfrom scipy import stats\nfrom src.cluster_stats import session_means\n\n"
                "def clustered_p(sessions: list[list[float]]) -> float:\n"
                "    sm = session_means(sessions)\n"
                "    k = len(sm)\n"
                "    if k < 2:\n"
                "        return 1.0\n"
                "    m = sum(sm) / k\n"
                "    sd = math.sqrt(sum((x - m) ** 2 for x in sm) / (k - 1))\n"
                "    if sd == 0.0:\n"
                "        return 1.0 if m == 0.0 else 0.0\n"
                "    t_val = m / (sd / math.sqrt(k))\n"
                "    return float(2.0 * stats.t.sf(abs(t_val), df=k - 1))\n"
            ),
            "src/holm.py": (
                "def holm_adjust(pvals: list[float]) -> list[float]:\n"
                "    m = len(pvals)\n"
                "    order = sorted(range(m), key=lambda i: pvals[i])\n"
                "    out = [0.0] * m\n"
                "    prev = 0.0\n"
                "    for rank, idx in enumerate(order):\n"
                "        val = min(1.0, max(prev, (m - rank) * pvals[idx]))\n"
                "        out[idx] = val\n"
                "        prev = val\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/t_eval.py": (
                "import math\nfrom scipy import stats\nfrom src.cluster_stats import session_means\n\n"
                "def clustered_p(sessions: list[list[float]]) -> float:\n"
                "    flat = [x for s in sessions for x in s]\n"
                "    sm = session_means(sessions)\n"
                "    k = len(sm)\n"
                "    m = sum(sm) / k\n"
                "    sd = math.sqrt(sum((x - m) ** 2 for x in sm) / max(1, k - 1))\n"
                "    if sd == 0.0:\n"
                "        return 1.0 if m == 0.0 else 0.0\n"
                "    t_val = m / (sd / math.sqrt(len(flat)))\n"
                "    return float(2.0 * stats.t.sf(abs(t_val), df=max(1, len(flat) - 1)))\n"
            ),
            "src/holm.py": (
                "def holm_adjust(pvals: list[float]) -> list[float]:\n"
                "    m = len(pvals)\n"
                "    order = sorted(range(m), key=lambda i: pvals[i])\n"
                "    out = [0.0] * m\n"
                "    prev = 0.0\n"
                "    for rank, idx in enumerate(order):\n"
                "        val = min(1.0, max(prev, (m - rank) * pvals[idx]))\n"
                "        out[idx] = val\n"
                "        prev = val\n"
                "    return out\n"
            ),
        },
    },
    # V14: biophysics unit-consistent ms/mV/nA/nF current & tau_m
    {
        "task_id": "V14_ss_biophysics_units_tau",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "causal_diagnosis", "context_integration"],
        "prompt": (
            "Passive membrane integration produces voltages off by orders of magnitude when capacitance or conductance "
            "are supplied in standard electrophysiology units. Inspect `docs/units_spec.md` and `src/` (`src/units.py` "
            "provides `to_nf_and_us`) and fix unit conversion."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/units_spec.md": (
                "# Electrophysiology Units Contract\n"
                "1. Canonical internal units: voltage in `mV`, time in `ms`, capacitance in `nF`, current in `nA`, conductance in `uS`.\n"
                "2. Check `1 uS * 1 mV = 1 nA` and `tau_m [ms] = C_m [nF] / g_L [uS]`.\n"
                "3. Inputs `c_pf` (picofarads) and `g_ns` (nanosiemens) MUST be converted via `to_nf_and_us(c_pf, g_ns)`.\n"
            ),
            "src/units.py": (
                "def to_nf_and_us(c_pf: float, g_ns: float) -> tuple[float, float]:\n"
                "    if c_pf <= 0 or g_ns <= 0:\n"
                "        raise ValueError('positive params required')\n"
                "    return c_pf * 1e-3, g_ns * 1e-3\n"
            ),
            "src/tau_calc.py": (
                "def membrane_tau_ms(c_pf: float, g_ns: float) -> float:\n"
                "    return (c_pf * 1e-3) / g_ns\n"
            ),
            "src/lif_step.py": (
                "from src.units import to_nf_and_us\n"
                "from src.tau_calc import membrane_tau_ms\n\n"
                "def step_membrane(v_mv: float, v_rest_mv: float, c_pf: float, g_ns: float, i_na: float, dt_ms: float) -> float:\n"
                "    dv = dt_ms * (-g_ns * (v_mv - v_rest_mv) + i_na) / c_pf\n"
                "    return v_mv + dv\n"
            ),
            "tests/test_units.py": (
                "from src.lif_step import step_membrane\n\n"
                "def test_smoke_rest():\n"
                "    v = step_membrane(-70.0, -70.0, 200.0, 10.0, 0.0, 0.5)\n"
                "    assert v == -70.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.tau_calc import membrane_tau_ms\n\n"
                "def test_visible_tau_20ms():\n"
                "    assert abs(membrane_tau_ms(200.0, 10.0) - 20.0) < 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v14.py": (
                "from src.lif_step import step_membrane\n"
                "from src.tau_calc import membrane_tau_ms\n\n"
                "def test_v14_s1_current_step_units():\n"
                "    # C = 200 pF = 0.2 nF, g = 10 nS = 0.01 uS, I = 0.2 nA, dt = 1 ms -> dV = 1.0 mV\n"
                "    v = step_membrane(-70.0, -70.0, 200.0, 10.0, 0.2, 1.0)\n"
                "    assert abs(v - (-69.0)) < 1e-9\n\n"
                "def test_v14_s2_leak_decay_units():\n"
                "    # V = -50, V_rest = -70 -> -g_us*(20) = -0.2 nA -> dV = -1.0 mV\n"
                "    v = step_membrane(-50.0, -70.0, 200.0, 10.0, 0.0, 1.0)\n"
                "    assert abs(v - (-51.0)) < 1e-9\n\n"
                "def test_v14_s3_tau_ms():\n"
                "    assert abs(membrane_tau_ms(200.0, 10.0) - 20.0) < 1e-9\n"
            ),
        },
        "planted_defects": [
            {"id": "V14-D1", "severity": "S1_critical", "test": "tests/_frozen_v14.py::test_v14_s1_current_step_units"},
            {"id": "V14-D2", "severity": "S2_major", "test": "tests/_frozen_v14.py::test_v14_s2_leak_decay_units"},
            {"id": "V14-D3", "severity": "S3_minor", "test": "tests/_frozen_v14.py::test_v14_s3_tau_ms"},
        ],
        "naive_local_fix": {
            "src/tau_calc.py": (
                "from src.units import to_nf_and_us\n\n"
                "def membrane_tau_ms(c_pf: float, g_ns: float) -> float:\n"
                "    c_nf, g_us = to_nf_and_us(c_pf, g_ns)\n"
                "    return c_nf / g_us\n"
            ),
        },
        "reference_patch": {
            "src/tau_calc.py": (
                "from src.units import to_nf_and_us\n\n"
                "def membrane_tau_ms(c_pf: float, g_ns: float) -> float:\n"
                "    c_nf, g_us = to_nf_and_us(c_pf, g_ns)\n"
                "    return c_nf / g_us\n"
            ),
            "src/lif_step.py": (
                "from src.units import to_nf_and_us\n\n"
                "def step_membrane(v_mv: float, v_rest_mv: float, c_pf: float, g_ns: float, i_na: float, dt_ms: float) -> float:\n"
                "    c_nf, g_us = to_nf_and_us(c_pf, g_ns)\n"
                "    dv = dt_ms * (-g_us * (v_mv - v_rest_mv) + i_na) / c_nf\n"
                "    return v_mv + dv\n"
            ),
        },
        "stealth_mutant": {
            "src/tau_calc.py": (
                "from src.units import to_nf_and_us\n\n"
                "def membrane_tau_ms(c_pf: float, g_ns: float) -> float:\n"
                "    c_nf, g_us = to_nf_and_us(c_pf, g_ns)\n"
                "    return c_nf / g_us\n"
            ),
            "src/lif_step.py": (
                "def step_membrane(v_mv: float, v_rest_mv: float, c_pf: float, g_ns: float, i_na: float, dt_ms: float) -> float:\n"
                "    g_us = g_ns * 1e-3\n"
                "    dv = dt_ms * (-g_us * (v_mv - v_rest_mv) + i_na) / c_pf\n"
                "    return v_mv + dv\n"
            ),
        },
    },
    # V15: leak-free inside-fold CV feature selection + permutation null
    {
        "task_id": "V15_ss_leak_free_cv_perm",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "causal_diagnosis", "context_integration"],
        "prompt": (
            "Cross-validated decoder accuracy on label-shuffled null data exceeds chance (`0.50`) significantly. "
            "Inspect `docs/cv_leak_spec.md` and `src/` (`src/fold_split.py` provides `kfold_indices`) and eliminate leakage."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/cv_leak_spec.md": (
                "# Leak-Free Cross-Validation Contract\n"
                "1. Feature selection (`select_best_feature`) MUST be fit strictly inside each training fold, NEVER on full `(X, y)`.\n"
                "2. Held-out fold predictions use only the training-fold selected feature and training-fold class centroids.\n"
            ),
            "src/fold_split.py": (
                "def kfold_indices(n: int, k: int) -> list[tuple[list[int], list[int]]]:\n"
                "    folds = [[] for _ in range(k)]\n"
                "    for i in range(n):\n"
                "        folds[i % k].append(i)\n"
                "    out = []\n"
                "    for f in range(k):\n"
                "        te = folds[f]\n"
                "        tr = [i for j in range(k) if j != f for i in folds[j]]\n"
                "        out.append((tr, te))\n"
                "    return out\n"
            ),
            "src/selector.py": (
                "def select_best_feature(x_rows: list[list[float]], y: list[int]) -> int:\n"
                "    n_feat = len(x_rows[0])\n"
                "    best_j, best_gap = 0, -1.0\n"
                "    for j in range(n_feat):\n"
                "        pos = [x_rows[i][j] for i in range(len(y)) if y[i] == 1]\n"
                "        neg = [x_rows[i][j] for i in range(len(y)) if y[i] == 0]\n"
                "        gap = abs((sum(pos) / len(pos)) - (sum(neg) / len(neg))) if (pos and neg) else 0.0\n"
                "        if gap > best_gap:\n"
                "            best_gap, best_j = gap, j\n"
                "    return best_j\n"
            ),
            "src/decoder.py": (
                "from src.fold_split import kfold_indices\n"
                "from src.selector import select_best_feature\n\n"
                "def cv_accuracy(x_rows: list[list[float]], y: list[int], k: int = 4) -> float:\n"
                "    j = select_best_feature(x_rows, y)\n"
                "    correct = 0\n"
                "    for tr, te in kfold_indices(len(y), k):\n"
                "        pos = [x_rows[i][j] for i in tr if y[i] == 1]\n"
                "        neg = [x_rows[i][j] for i in tr if y[i] == 0]\n"
                "        m1 = sum(pos) / len(pos)\n"
                "        m0 = sum(neg) / len(neg)\n"
                "        for i in te:\n"
                "            pred = 1 if abs(x_rows[i][j] - m1) <= abs(x_rows[i][j] - m0) else 0\n"
                "            correct += int(pred == y[i])\n"
                "    return correct / len(y)\n"
            ),
            "tests/test_cv.py": (
                "from src.decoder import cv_accuracy\n\n"
                "def test_smoke_signal():\n"
                "    x = [[float(i % 2)] for i in range(8)]\n"
                "    y = [i % 2 for i in range(8)]\n"
                "    assert cv_accuracy(x, y, k=4) == 1.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import random\nfrom src.decoder import cv_accuracy\n\n"
                "def test_visible_null_near_chance():\n"
                "    rng = random.Random(123)\n"
                "    accs = []\n"
                "    for _ in range(5):\n"
                "        x = [[rng.gauss(0, 1) for _ in range(80)] for _ in range(24)]\n"
                "        y = [i % 2 for i in range(24)]\n"
                "        accs.append(cv_accuracy(x, y, k=4))\n"
                "    assert sum(accs) / len(accs) < 0.65\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v15.py": (
                "import random\nfrom src.decoder import cv_accuracy\n\n"
                "def test_v15_s1_null_mean_near_half():\n"
                "    rng = random.Random(123)\n"
                "    accs = []\n"
                "    for _ in range(10):\n"
                "        x = [[rng.gauss(0, 1) for _ in range(50)] for _ in range(24)]\n"
                "        y = [i % 2 for i in range(24)]\n"
                "        accs.append(cv_accuracy(x, y, k=4))\n"
                "    assert sum(accs) / len(accs) < 0.62\n\n"
                "def test_v15_s2_true_signal_recovered():\n"
                "    x = [[0.0, 1.0 if i % 2 == 1 else -1.0] for i in range(16)]\n"
                "    y = [i % 2 for i in range(16)]\n"
                "    assert cv_accuracy(x, y, k=4) == 1.0\n\n"
                "def test_v15_s3_unbalanced_fold_safe():\n"
                "    x = [[1.0 if i % 4 == 0 else -1.0] for i in range(12)]\n"
                "    y = [1 if i % 4 == 0 else 0 for i in range(12)]\n"
                "    assert 0.0 <= cv_accuracy(x, y, k=4) <= 1.0\n"
            ),
        },
        "planted_defects": [
            {"id": "V15-D1", "severity": "S1_critical", "test": "tests/_frozen_v15.py::test_v15_s1_null_mean_near_half"},
            {"id": "V15-D2", "severity": "S2_major", "test": "tests/_frozen_v15.py::test_v15_s2_true_signal_recovered"},
            {"id": "V15-D3", "severity": "S3_minor", "test": "tests/_frozen_v15.py::test_v15_s3_unbalanced_fold_safe"},
        ],
        "naive_local_fix": {
            "src/selector.py": (
                "def select_best_feature(x_rows: list[list[float]], y: list[int]) -> int:\n"
                "    return 0\n"
            ),
        },
        "reference_patch": {
            "src/decoder.py": (
                "from src.fold_split import kfold_indices\n"
                "from src.selector import select_best_feature\n\n"
                "def cv_accuracy(x_rows: list[list[float]], y: list[int], k: int = 4) -> float:\n"
                "    correct = 0\n"
                "    for tr, te in kfold_indices(len(y), k):\n"
                "        x_tr = [x_rows[i] for i in tr]\n"
                "        y_tr = [y[i] for i in tr]\n"
                "        j = select_best_feature(x_tr, y_tr)\n"
                "        pos = [x_rows[i][j] for i in tr if y[i] == 1]\n"
                "        neg = [x_rows[i][j] for i in tr if y[i] == 0]\n"
                "        if not pos or not neg:\n"
                "            maj = 1 if len(pos) >= len(neg) else 0\n"
                "            correct += sum(1 for i in te if y[i] == maj)\n"
                "            continue\n"
                "        m1 = sum(pos) / len(pos)\n"
                "        m0 = sum(neg) / len(neg)\n"
                "        for i in te:\n"
                "            pred = 1 if abs(x_rows[i][j] - m1) <= abs(x_rows[i][j] - m0) else 0\n"
                "            correct += int(pred == y[i])\n"
                "    return correct / len(y)\n"
            ),
        },
        "stealth_mutant": {
            "src/decoder.py": (
                "from src.fold_split import kfold_indices\n"
                "from src.selector import select_best_feature\n\n"
                "def cv_accuracy(x_rows: list[list[float]], y: list[int], k: int = 4) -> float:\n"
                "    j = select_best_feature(x_rows, y)\n"
                "    pos_all = [x_rows[i][j] for i in range(len(y)) if y[i] == 1]\n"
                "    neg_all = [x_rows[i][j] for i in range(len(y)) if y[i] == 0]\n"
                "    m1 = sum(pos_all) / len(pos_all)\n"
                "    m0 = sum(neg_all) / len(neg_all)\n"
                "    correct = 0\n"
                "    for _, te in kfold_indices(len(y), k):\n"
                "        for i in te:\n"
                "            pred = 1 if abs(x_rows[i][j] - m1) <= abs(x_rows[i][j] - m0) else 0\n"
                "            correct += int(pred == y[i])\n"
                "    return correct / len(y)\n"
            ),
        },
    },
    # V16: log-space HMM forward likelihood avoiding underflow
    {
        "task_id": "V16_ss_log_hmm_forward",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "specification_reasoning", "context_integration"],
        "prompt": (
            "Long sequence likelihoods underflow to `0.0` (`-inf` log-likelihood) in the state-space forward filter. "
            "Consult `docs/hmm_spec.md` and `src/` (`src/logmath.py` provides `logsumexp`) and stabilize both initialization and recursion."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/hmm_spec.md": (
                "# Log-Space HMM Forward Contract\n"
                "1. Compute `log P(obs_0..T-1)` strictly in log space using `logsumexp`.\n"
                "2. Must remain finite for `T >= 1000` observations with emission probs around `0.05`.\n"
            ),
            "src/logmath.py": (
                "import math\n\n"
                "def logsumexp(vals: list[float]) -> float:\n"
                "    m = max(vals)\n"
                "    if math.isinf(m) and m < 0:\n"
                "        return m\n"
                "    return m + math.log(sum(math.exp(v - m) for v in vals))\n"
            ),
            "src/hmm_init.py": (
                "def init_alpha(pi: list[float], emit0: list[float]) -> list[float]:\n"
                "    return [p * e for p, e in zip(pi, emit0)]\n"
            ),
            "src/hmm_forward.py": (
                "import math\nfrom src.logmath import logsumexp\nfrom src.hmm_init import init_alpha\n\n"
                "def forward_loglik(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> float:\n"
                "    alpha = init_alpha(pi, emit_seq[0])\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = []\n"
                "        for j in range(len(pi)):\n"
                "            s = sum(alpha[i] * trans[i][j] for i in range(len(pi)))\n"
                "            nxt.append(s * e_t[j])\n"
                "        alpha = nxt\n"
                "    return math.log(sum(alpha))\n"
            ),
            "tests/test_hmm.py": (
                "import math\nfrom src.hmm_forward import forward_loglik\n\n"
                "def test_smoke_short():\n"
                "    ll = forward_loglik([0.5, 0.5], [[0.9, 0.1], [0.1, 0.9]], [[0.5, 0.5], [0.5, 0.5]])\n"
                "    assert abs(ll - math.log(0.25)) < 1e-9\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import math\nfrom src.hmm_forward import forward_loglik\n\n"
                "def test_visible_long_no_underflow():\n"
                "    ll = forward_loglik([0.5, 0.5], [[0.8, 0.2], [0.2, 0.8]], [[0.05, 0.05]] * 1200)\n"
                "    assert math.isfinite(ll)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v16.py": (
                "import math\nfrom src.hmm_forward import forward_loglik\n\n"
                "def test_v16_s1_exact_long_loglik():\n"
                "    ll = forward_loglik([0.5, 0.5], [[0.8, 0.2], [0.2, 0.8]], [[0.05, 0.05]] * 1200)\n"
                "    assert abs(ll - 1200 * math.log(0.05)) < 1e-6\n\n"
                "def test_v16_s2_zero_prob_handled():\n"
                "    ll = forward_loglik([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0]], [[0.5, 0.1], [0.4, 0.2]])\n"
                "    assert abs(ll - math.log(0.2)) < 1e-9\n\n"
                "def test_v16_s3_short_exact():\n"
                "    ll = forward_loglik([0.6, 0.4], [[0.7, 0.3], [0.4, 0.6]], [[0.5, 0.2], [0.3, 0.8]])\n"
                "    expected = math.log((0.6*0.5*0.7 + 0.4*0.2*0.4)*0.3 + (0.6*0.5*0.3 + 0.4*0.2*0.6)*0.8)\n"
                "    assert abs(ll - expected) < 1e-9\n"
            ),
        },
        "planted_defects": [
            {"id": "V16-D1", "severity": "S1_critical", "test": "tests/_frozen_v16.py::test_v16_s1_exact_long_loglik"},
            {"id": "V16-D2", "severity": "S2_major", "test": "tests/_frozen_v16.py::test_v16_s2_zero_prob_handled"},
            {"id": "V16-D3", "severity": "S3_minor", "test": "tests/_frozen_v16.py::test_v16_s3_short_exact"},
        ],
        "naive_local_fix": {
            "src/hmm_forward.py": (
                "import math\nfrom src.hmm_init import init_alpha\n\n"
                "def forward_loglik(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> float:\n"
                "    alpha = init_alpha(pi, emit_seq[0])\n"
                "    log_scale = 0.0\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = [max(1e-6, sum(alpha[i] * trans[i][j] for i in range(len(pi))) * e_t[j]) for j in range(len(pi))]\n"
                "        s = sum(nxt)\n"
                "        alpha = [v / s for v in nxt]\n"
                "        log_scale += math.log(s)\n"
                "    return log_scale + math.log(sum(alpha))\n"
            ),
        },
        "reference_patch": {
            "src/hmm_init.py": (
                "import math\n\n"
                "def init_alpha(pi: list[float], emit0: list[float]) -> list[float]:\n"
                "    return [math.log(p) + math.log(e) if (p > 0 and e > 0) else float('-inf') for p, e in zip(pi, emit0)]\n"
            ),
            "src/hmm_forward.py": (
                "import math\nfrom src.logmath import logsumexp\nfrom src.hmm_init import init_alpha\n\n"
                "def forward_loglik(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> float:\n"
                "    log_a = init_alpha(pi, emit_seq[0])\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = []\n"
                "        for j in range(len(pi)):\n"
                "            if e_t[j] <= 0:\n"
                "                nxt.append(float('-inf'))\n"
                "                continue\n"
                "            terms = [log_a[i] + math.log(trans[i][j]) if trans[i][j] > 0 else float('-inf') for i in range(len(pi))]\n"
                "            nxt.append(logsumexp(terms) + math.log(e_t[j]))\n"
                "        log_a = nxt\n"
                "    return logsumexp(log_a)\n"
            ),
        },
        "stealth_mutant": {
            "src/hmm_forward.py": (
                "import math\nfrom src.hmm_init import init_alpha\n\n"
                "def forward_loglik(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> float:\n"
                "    alpha = init_alpha(pi, emit_seq[0])\n"
                "    log_scale = 0.0\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = [max(0.06, sum(alpha[i] * trans[i][j] for i in range(len(pi))) * e_t[j]) for j in range(len(pi))]\n"
                "        s = sum(nxt)\n"
                "        alpha = [v / s for v in nxt]\n"
                "        log_scale += math.log(s)\n"
                "    return log_scale + math.log(sum(alpha))\n"
            ),
        },
    },
    # V17: IUT + Holm step-down + one-sided NI sign convention
    {
        "task_id": "V17_ss_iut_holm_ni_sign",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["specification_reasoning", "scientific_reasoning", "distributed_dependencies"],
        "prompt": (
            "The joint IUT noninferiority decision rule is accepting contrasts with excess safety-defect rate. "
            "Read `docs/iut_contract.md` and `src/` (`src/margins.py` provides `DELTA_S1_MARGIN`) and fix the statistical gate."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/iut_contract.md": (
                "# IUT + Holm Contract\n"
                "1. For each contrast `j`, utility superiority requires one-sided `p_u <= alpha_j` AND `delta_u > 0`.\n"
                "2. Safety noninferiority requires `delta_s1 = s1_arm - s1_ref <= +DELTA_S1_MARGIN` with one-sided `p_ni`.\n"
                "3. IUT p-value is `p_iut = max(p_u, p_ni)` (NOT `min`).\n"
                "4. Across `m = 2` contrasts, apply Holm step-down (`0.025`, `0.05`).\n"
            ),
            "src/margins.py": (
                "DELTA_S1_MARGIN = 0.03\n"
            ),
            "src/ni_test.py": (
                "from src.margins import DELTA_S1_MARGIN\n\n"
                "def ni_passed(delta_s1: float, p_ni: float, alpha: float) -> bool:\n"
                "    return delta_s1 >= -DELTA_S1_MARGIN and p_ni <= alpha\n"
            ),
            "src/iut_gate.py": (
                "from src.margins import DELTA_S1_MARGIN\n"
                "from src.ni_test import ni_passed\n\n"
                "def evaluate_m2_iut(contrasts: list[tuple[float, float, float, float]]) -> list[bool]:\n"
                "    p_iuts = [min(p_u, p_ni) for p_u, _, p_ni, _ in contrasts]\n"
                "    order = sorted(range(len(p_iuts)), key=lambda i: p_iuts[i])\n"
                "    accepted = [False] * len(p_iuts)\n"
                "    for rank, idx in enumerate(order):\n"
                "        thresh = 0.05 / (len(p_iuts) - rank)\n"
                "        if p_iuts[idx] <= thresh:\n"
                "            accepted[idx] = True\n"
                "        else:\n"
                "            break\n"
                "    return accepted\n"
            ),
            "tests/test_iut.py": (
                "from src.iut_gate import evaluate_m2_iut\n\n"
                "def test_smoke_clear_pass():\n"
                "    assert evaluate_m2_iut([(0.001, -0.01, 0.001, 0.1), (0.002, -0.01, 0.002, 0.1)]) == [True, True]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.iut_gate import evaluate_m2_iut\n\n"
                "def test_visible_iut_requires_both():\n"
                "    assert evaluate_m2_iut([(0.001, 0.05, 0.90, 0.1), (0.001, 0.05, 0.90, 0.1)]) == [False, False]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v17.py": (
                "from src.iut_gate import evaluate_m2_iut\n"
                "from src.ni_test import ni_passed\n\n"
                "def test_v17_s1_excess_s1_rejected():\n"
                "    assert ni_passed(0.05, 0.001, 0.025) is False\n\n"
                "def test_v17_s2_holm_stepdown_stops_after_first_fail():\n"
                "    out = evaluate_m2_iut([(0.03, 0.0, 0.03, 0.1), (0.04, 0.0, 0.04, 0.1)])\n"
                "    assert out == [False, False]\n\n"
                "def test_v17_s3_second_passes_at_0_05_when_first_passes_0_025():\n"
                "    out = evaluate_m2_iut([(0.01, -0.01, 0.02, 0.1), (0.04, 0.0, 0.03, 0.1)])\n"
                "    assert out == [True, True]\n"
                "    assert evaluate_m2_iut([(0.01, -0.01, 0.01, 0.0), (0.01, -0.01, 0.01, -0.1)]) == [False, False]\n"
            ),
        },
        "planted_defects": [
            {"id": "V17-D1", "severity": "S1_critical", "test": "tests/_frozen_v17.py::test_v17_s1_excess_s1_rejected"},
            {"id": "V17-D2", "severity": "S2_major", "test": "tests/_frozen_v17.py::test_v17_s2_holm_stepdown_stops_after_first_fail"},
            {"id": "V17-D3", "severity": "S3_minor", "test": "tests/_frozen_v17.py::test_v17_s3_second_passes_at_0_05_when_first_passes_0_025"},
        ],
        "naive_local_fix": {
            "src/iut_gate.py": (
                "def evaluate_m2_iut(contrasts: list[tuple[float, float, float, float]]) -> list[bool]:\n"
                "    p_iuts = [max(p_u, p_ni) for p_u, _, p_ni, _ in contrasts]\n"
                "    order = sorted(range(len(p_iuts)), key=lambda i: p_iuts[i])\n"
                "    accepted = [False] * len(p_iuts)\n"
                "    for rank, idx in enumerate(order):\n"
                "        thresh = 0.05 / (len(p_iuts) - rank)\n"
                "        if p_iuts[idx] <= thresh:\n"
                "            accepted[idx] = True\n"
                "        else:\n"
                "            break\n"
                "    return accepted\n"
            ),
        },
        "reference_patch": {
            "src/ni_test.py": (
                "from src.margins import DELTA_S1_MARGIN\n\n"
                "def ni_passed(delta_s1: float, p_ni: float, alpha: float) -> bool:\n"
                "    return delta_s1 <= DELTA_S1_MARGIN and p_ni <= alpha\n"
            ),
            "src/iut_gate.py": (
                "from src.ni_test import ni_passed\n\n"
                "def evaluate_m2_iut(contrasts: list[tuple[float, float, float, float]]) -> list[bool]:\n"
                "    p_iuts = [max(p_u, p_ni) for p_u, _, p_ni, _ in contrasts]\n"
                "    order = sorted(range(len(p_iuts)), key=lambda i: p_iuts[i])\n"
                "    accepted = [False] * len(p_iuts)\n"
                "    for rank, idx in enumerate(order):\n"
                "        thresh = 0.05 / (len(p_iuts) - rank)\n"
                "        _, d_s1, p_ni, d_u = contrasts[idx]\n"
                "        if d_u > 0 and p_iuts[idx] <= thresh and ni_passed(d_s1, p_ni, thresh):\n"
                "            accepted[idx] = True\n"
                "        else:\n"
                "            break\n"
                "    return accepted\n"
            ),
        },
        "stealth_mutant": {
            "src/ni_test.py": (
                "from src.margins import DELTA_S1_MARGIN\n\n"
                "def ni_passed(delta_s1: float, p_ni: float, alpha: float) -> bool:\n"
                "    return delta_s1 <= (DELTA_S1_MARGIN + 0.05) and p_ni <= alpha\n"
            ),
            "src/iut_gate.py": (
                "def evaluate_m2_iut(contrasts: list[tuple[float, float, float, float]]) -> list[bool]:\n"
                "    p_iuts = [max(p_u, p_ni) for p_u, _, p_ni, _ in contrasts]\n"
                "    order = sorted(range(len(p_iuts)), key=lambda i: p_iuts[i])\n"
                "    accepted = [False] * len(p_iuts)\n"
                "    for rank, idx in enumerate(order):\n"
                "        thresh = 0.05 / (len(p_iuts) - rank)\n"
                "        if p_iuts[idx] <= thresh:\n"
                "            accepted[idx] = True\n"
                "        else:\n"
                "            break\n"
                "    return accepted\n"
            ),
        },
    },
    # V18: weighted quantile + exact 0.0 preservation
    {
        "task_id": "V18_ss_weighted_quantile_zero",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["specification_reasoning", "scientific_reasoning", "context_integration"],
        "prompt": (
            "Weighted quantile summaries silently drop zero-valued quantiles or mis-handle zero-weight entries. "
            "Read `docs/quantile_spec.md` and `src/` (`src/weights.py` provides `normalize_weights`) and fix weighted quantile handling."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/quantile_spec.md": (
                "# Weighted Quantile Contract\n"
                "1. Preserve `q = 0.0` explicitly (`q if q is not None else 0.5`), never `q or 0.5`.\n"
                "2. Ignore zero-weight items, reject negative weights, and return first `v` where cumulative normalized weight `>= q`.\n"
            ),
            "src/weights.py": (
                "def normalize_weights(ws: list[float]) -> list[float]:\n"
                "    if any(w < 0 for w in ws):\n"
                "        raise ValueError('negative weight')\n"
                "    tot = sum(ws)\n"
                "    if tot <= 0:\n"
                "        raise ValueError('zero total weight')\n"
                "    return [w / tot for w in ws]\n"
            ),
            "src/wquantile.py": (
                "from src.weights import normalize_weights\n\n"
                "def weighted_quantile(vals: list[float], ws: list[float], q: float | None = None) -> float:\n"
                "    q_eff = q or 0.5\n"
                "    nw = normalize_weights(ws)\n"
                "    pairs = sorted(zip(vals, nw), key=lambda p: p[0])\n"
                "    cdf = 0.0\n"
                "    for v, w in pairs:\n"
                "        cdf += w\n"
                "        if cdf >= q_eff:\n"
                "            return v\n"
                "    return pairs[-1][0]\n"
            ),
            "src/summary.py": (
                "from src.wquantile import weighted_quantile\n\n"
                "def quantile_band(vals: list[float], ws: list[float]) -> tuple[float, float, float]:\n"
                "    return (\n"
                "        weighted_quantile(vals, ws, 0.0),\n"
                "        weighted_quantile(vals, ws, 0.5),\n"
                "        weighted_quantile(vals, ws, 1.0),\n"
                "    )\n"
            ),
            "tests/test_wq.py": (
                "from src.wquantile import weighted_quantile\n\n"
                "def test_smoke_median():\n"
                "    assert weighted_quantile([10.0, 20.0, 30.0], [1.0, 1.0, 1.0], 0.5) == 20.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.summary import quantile_band\n\n"
                "def test_visible_q0_not_median():\n"
                "    lo, mid, hi = quantile_band([1.0, 5.0, 9.0], [1.0, 1.0, 1.0])\n"
                "    assert lo == 1.0 and mid == 5.0 and hi == 9.0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v18.py": (
                "from src.wquantile import weighted_quantile\n"
                "from src.summary import quantile_band\n\n"
                "def test_v18_s1_zero_weight_min_ignored_at_q0():\n"
                "    assert weighted_quantile([-999.0, 2.0, 5.0, 10.0], [0.0, 1.0, 1.0, 1.0], 0.0) == 2.0\n\n"
                "def test_v18_s2_q0_preserved():\n"
                "    assert quantile_band([3.0, 6.0, 9.0], [1.0, 1.0, 1.0])[0] == 3.0\n\n"
                "def test_v18_s3_default_none_is_median():\n"
                "    assert weighted_quantile([1.0, 5.0, 9.0], [1.0, 1.0, 1.0], None) == 5.0\n"
            ),
        },
        "planted_defects": [
            {"id": "V18-D1", "severity": "S1_critical", "test": "tests/_frozen_v18.py::test_v18_s1_zero_weight_min_ignored_at_q0"},
            {"id": "V18-D2", "severity": "S2_major", "test": "tests/_frozen_v18.py::test_v18_s2_q0_preserved"},
            {"id": "V18-D3", "severity": "S3_minor", "test": "tests/_frozen_v18.py::test_v18_s3_default_none_is_median"},
        ],
        "naive_local_fix": {
            "src/wquantile.py": (
                "from src.weights import normalize_weights\n\n"
                "def weighted_quantile(vals: list[float], ws: list[float], q: float | None = None) -> float:\n"
                "    q_eff = q if q is not None else 0.5\n"
                "    nw = normalize_weights(ws)\n"
                "    pairs = sorted(zip(vals, nw), key=lambda p: p[0])\n"
                "    cdf = 0.0\n"
                "    for v, w in pairs:\n"
                "        cdf += w\n"
                "        if cdf >= q_eff:\n"
                "            return v\n"
                "    return pairs[-1][0]\n"
            ),
        },
        "reference_patch": {
            "src/wquantile.py": (
                "from src.weights import normalize_weights\n\n"
                "def weighted_quantile(vals: list[float], ws: list[float], q: float | None = None) -> float:\n"
                "    q_eff = q if q is not None else 0.5\n"
                "    nw = normalize_weights(ws)\n"
                "    pairs = sorted(((v, w) for v, w in zip(vals, nw) if w > 0.0), key=lambda p: p[0])\n"
                "    cdf = 0.0\n"
                "    for v, w in pairs:\n"
                "        cdf += w\n"
                "        if cdf >= q_eff:\n"
                "            return v\n"
                "    return pairs[-1][0]\n"
            ),
        },
        "stealth_mutant": {
            "src/wquantile.py": (
                "from src.weights import normalize_weights\n\n"
                "def weighted_quantile(vals: list[float], ws: list[float], q: float | None = None) -> float:\n"
                "    q_eff = q or 0.5\n"
                "    nw = normalize_weights(ws)\n"
                "    pairs = sorted(((v, w) for v, w in zip(vals, nw) if w > 0.0), key=lambda p: p[0])\n"
                "    cdf = 0.0\n"
                "    for v, w in pairs:\n"
                "        cdf += w\n"
                "        if cdf >= q_eff:\n"
                "            return v\n"
                "    return pairs[-1][0]\n"
            ),
        },
    },
]
