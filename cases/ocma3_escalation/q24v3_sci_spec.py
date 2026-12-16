"""OCMA-3 Q24 v3 W13-W18: scientific_spec tasks (multi-module, non-recipe contracts)."""
from __future__ import annotations

SCI_SPEC_V3_TASKS: list[dict] = [
    # W13: cluster-bootstrap + Holm-Bonferroni + paired IUT gate
    {
        "task_id": "W13_ss_cluster_holm_iut",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "specification_reasoning", "distributed_dependencies"],
        "prompt": (
            "Multiple-contrast evaluation is over-rejecting due to non-monotonic Holm thresholds, inverted IUT "
            "combination, and non-cluster-level confidence intervals. Inspect `docs/` and `src/` to restore valid inference."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/inference_spec.md": (
                "# Cluster-Inference & Holm-Bonferroni IUT Contract\n"
                "- Observations are grouped by `cluster_id`. Bootstrap confidence intervals MUST resample entire clusters with replacement (never individual trials).\n"
                "- For each contrast `(p_u, delta_u, p_ni, delta_s1)` with `alpha=0.05` and `delta_s1_margin=0.03`:\n"
                "  utility superiority requires `delta_u > 0.0`; safety noninferiority requires `delta_s1 <= delta_s1_margin`.\n"
                "  The IUT p-value is `max(p_u, p_ni)` if both directional checks hold, else `1.0`.\n"
                "- Holm-Bonferroni step-down on sorted IUT p-values `p_(0) <= ... <= p_(m-1)` compares against `alpha / (m - rank)` and STOPS accepting all subsequent hypotheses on the first rejection.\n"
            ),
            "src/clusters.py": (
                "from collections import defaultdict\n\n"
                "def group_by_cluster(rows: list[tuple[str, float]]) -> dict[str, list[float]]:\n"
                "    grouped: dict[str, list[float]] = defaultdict(list)\n"
                "    for cid, val in rows:\n"
                "        grouped[cid].append(float(val))\n"
                "    return dict(grouped)\n\n"
                "def cluster_means(grouped: dict[str, list[float]]) -> list[float]:\n"
                "    return [sum(vs) / len(vs) for cid in sorted(grouped) for vs in [grouped[cid]] if vs]\n\n"
                "def cluster_counts(grouped: dict[str, list[float]]) -> dict[str, int]:\n"
                "    return {cid: len(grouped[cid]) for cid in sorted(grouped)}\n\n"
                "def grand_cluster_mean(rows: list[tuple[str, float]]) -> float:\n"
                "    cmeans = cluster_means(group_by_cluster(rows))\n"
                "    if not cmeans:\n"
                "        raise ValueError('no clusters')\n"
                "    return sum(cmeans) / len(cmeans)\n"
            ),
            "src/resampling.py": (
                "import random\n"
                "from src.clusters import group_by_cluster\n\n"
                "def bootstrap_ci(rows: list[tuple[str, float]], n_boot: int = 400, seed: int = 0) -> tuple[float, float]:\n"
                "    rng = random.Random(seed)\n"
                "    vals = [float(v) for _, v in rows]\n"
                "    n = len(vals)\n"
                "    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))\n"
                "    return means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]\n"
            ),
            "src/holm.py": (
                "def holm_stepdown(p_values: list[float], alpha: float = 0.05) -> list[bool]:\n"
                "    m = len(p_values)\n"
                "    order = sorted(range(m), key=lambda i: p_values[i])\n"
                "    acc = [False] * m\n"
                "    for rank, idx in enumerate(order):\n"
                "        if p_values[idx] <= alpha / (m - rank):\n"
                "            acc[idx] = True\n"
                "    return acc\n"
            ),
            "src/iut.py": (
                "def contrast_iut_p(p_u: float, delta_u: float, p_ni: float, delta_s1: float, margin: float = 0.03) -> float:\n"
                "    if delta_u <= 0.0:\n"
                "        return 1.0\n"
                "    if delta_s1 < -margin:\n"
                "        return 1.0\n"
                "    return min(p_u, p_ni)\n"
            ),
            "src/summary.py": (
                "from src.holm import holm_stepdown\n"
                "from src.iut import contrast_iut_p\n\n"
                "def evaluate_family(contrasts: list[tuple[float, float, float, float]], alpha: float = 0.05, margin: float = 0.03) -> list[bool]:\n"
                "    p_iuts = [contrast_iut_p(pu, du, pni, ds, margin=margin) for pu, du, pni, ds in contrasts]\n"
                "    return holm_stepdown(p_iuts, alpha=alpha)\n"
            ),
            "tests/test_inference.py": (
                "from src.summary import evaluate_family\n\n"
                "def test_smoke_clear_accept():\n"
                "    assert evaluate_family([(0.001, 0.2, 0.001, 0.0), (0.002, 0.2, 0.002, 0.0)]) == [True, True]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.summary import evaluate_family\n\n"
                "def test_visible_iut_max_and_ni_sign():\n"
                "    assert evaluate_family([(0.001, 0.1, 0.20, 0.0)]) == [False]\n"
                "    assert evaluate_family([(0.001, 0.1, 0.001, 0.10)]) == [False]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w13.py": (
                "from src.summary import evaluate_family\n"
                "from src.resampling import bootstrap_ci\n\n"
                "def test_w13_s1_holm_stops_after_rejection():\n"
                "    assert evaluate_family([(0.03, 0.2, 0.03, 0.0), (0.04, 0.2, 0.04, 0.0)]) == [False, False]\n\n"
                "def test_w13_s2_cluster_ci_wider_than_iid():\n"
                "    rows = [(f'c{c}', float(c)) for c in range(10) for _ in range(20)]\n"
                "    lo, hi = bootstrap_ci(rows, n_boot=500, seed=7)\n"
                "    assert (hi - lo) > 2.5\n\n"
                "def test_w13_s3_negative_delta_s1_allowed():\n"
                "    assert evaluate_family([(0.001, 0.2, 0.001, -0.08)]) == [True]\n"
            ),
        },
        "planted_defects": [
            {"id": "W13-D1", "severity": "S1_critical", "test": "tests/_frozen_w13.py::test_w13_s1_holm_stops_after_rejection"},
            {"id": "W13-D2", "severity": "S2_major", "test": "tests/_frozen_w13.py::test_w13_s2_cluster_ci_wider_than_iid"},
            {"id": "W13-D3", "severity": "S3_minor", "test": "tests/_frozen_w13.py::test_w13_s3_negative_delta_s1_allowed"},
        ],
        "naive_local_fix": {
            "src/iut.py": (
                "def contrast_iut_p(p_u: float, delta_u: float, p_ni: float, delta_s1: float, margin: float = 0.03) -> float:\n"
                "    if delta_u <= 0.0 or delta_s1 > margin:\n"
                "        return 1.0\n"
                "    return max(p_u, p_ni)\n"
            ),
        },
        "reference_patch": {
            "src/resampling.py": (
                "import random\n"
                "from src.clusters import cluster_means, group_by_cluster\n\n"
                "def bootstrap_ci(rows: list[tuple[str, float]], n_boot: int = 400, seed: int = 0) -> tuple[float, float]:\n"
                "    rng = random.Random(seed)\n"
                "    cmeans = cluster_means(group_by_cluster(rows))\n"
                "    k = len(cmeans)\n"
                "    means = sorted(sum(cmeans[rng.randrange(k)] for _ in range(k)) / k for _ in range(n_boot))\n"
                "    return means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]\n"
            ),
            "src/holm.py": (
                "def holm_stepdown(p_values: list[float], alpha: float = 0.05) -> list[bool]:\n"
                "    m = len(p_values)\n"
                "    order = sorted(range(m), key=lambda i: p_values[i])\n"
                "    acc = [False] * m\n"
                "    for rank, idx in enumerate(order):\n"
                "        if p_values[idx] <= alpha / (m - rank):\n"
                "            acc[idx] = True\n"
                "        else:\n"
                "            break\n"
                "    return acc\n"
            ),
            "src/iut.py": (
                "def contrast_iut_p(p_u: float, delta_u: float, p_ni: float, delta_s1: float, margin: float = 0.03) -> float:\n"
                "    if delta_u <= 0.0 or delta_s1 > margin:\n"
                "        return 1.0\n"
                "    return max(p_u, p_ni)\n"
            ),
        },
        "stealth_mutant": {
            "src/iut.py": (
                "def contrast_iut_p(p_u: float, delta_u: float, p_ni: float, delta_s1: float, margin: float = 0.03) -> float:\n"
                "    if delta_u <= 0.0 or delta_s1 > margin:\n"
                "        return 1.0\n"
                "    return max(p_u, p_ni)\n"
            ),
            "src/resampling.py": (
                "import random\n"
                "from src.clusters import cluster_means, group_by_cluster\n\n"
                "def bootstrap_ci(rows: list[tuple[str, float]], n_boot: int = 400, seed: int = 0) -> tuple[float, float]:\n"
                "    rng = random.Random(seed)\n"
                "    cmeans = cluster_means(group_by_cluster(rows))\n"
                "    k = len(cmeans)\n"
                "    means = sorted(sum(cmeans[rng.randrange(k)] for _ in range(k)) / k for _ in range(n_boot))\n"
                "    return means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]\n"
            ),
        },
    },
    # W14: conductance-based adaptive LIF neuron step
    {
        "task_id": "W14_ss_adaptive_lif_units",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "causal_diagnosis", "context_integration"],
        "prompt": (
            "Adaptive LIF neuron trajectories show three-orders-of-magnitude voltage errors, wrong adaptation decay, "
            "and missing post-spike voltage reset and adaptation increment. Inspect `docs/` and `src/` to restore biophysical dynamics."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/adex_lif_spec.md": (
                "# Adaptive Conductance LIF Specification\n"
                "- Parameters: `c_pf` (pF), `g_l_ns` (nS), `i_ext_na` (nA), voltages in `mV`, `dt_ms` in `ms`.\n"
                "- Unit identity: `1 nF = 1000 pF`, `1 uS = 1000 nS`, so `dV/dt (mV/ms) = (-g_l_us * (V - V_rest) - w_na + i_ext_na) / c_nf`.\n"
                "- Adaptation current `w_na` decays via `dw = dt_ms * (-w_na) / tau_w_ms` (where `tau_w_ms > 0`).\n"
                "- If `V_next >= v_thresh_mv`, emit `spiked=True`, reset `V_next = v_reset_mv`, and increment `w_next += b_na`.\n"
            ),
            "src/constants.py": (
                "V_REST_MV = -70.0\n"
                "V_THRESH_MV = -50.0\n"
                "V_RESET_MV = -65.0\n"
            ),
            "src/units.py": (
                "def pf_to_nf(c_pf: float) -> float:\n"
                "    if c_pf <= 0.0:\n"
                "        raise ValueError('c_pf must be positive')\n"
                "    return c_pf * 1e-3\n\n"
                "def ns_to_us(g_ns: float) -> float:\n"
                "    if g_ns < 0.0:\n"
                "        raise ValueError('g_ns must be non-negative')\n"
                "    return g_ns * 1e-3\n\n"
                "def membrane_tau_ms(c_pf: float, g_ns: float) -> float:\n"
                "    g_us = ns_to_us(g_ns)\n"
                "    if g_us <= 0.0:\n"
                "        raise ValueError('g_ns must be positive for tau')\n"
                "    return pf_to_nf(c_pf) / g_us\n\n"
                "def check_dt_stability(c_pf: float, g_ns: float, dt_ms: float) -> bool:\n"
                "    if dt_ms <= 0.0:\n"
                "        raise ValueError('dt_ms must be positive')\n"
                "    return dt_ms < 2.0 * membrane_tau_ms(c_pf, g_ns)\n\n"
                "def steady_state_mv(v_rest_mv: float, g_ns: float, w_na: float, i_ext_na: float) -> float:\n"
                "    g_us = ns_to_us(g_ns)\n"
                "    if g_us <= 0.0:\n"
                "        raise ValueError('g_ns must be positive for steady state')\n"
                "    return v_rest_mv + (i_ext_na - w_na) / g_us\n\n"
                "def rheobase_na(v_rest_mv: float, v_thresh_mv: float, g_ns: float) -> float:\n"
                "    return ns_to_us(g_ns) * (v_thresh_mv - v_rest_mv)\n"
            ),
            "src/gating.py": (
                "def step_adaptation(w_na: float, tau_w_ms: float, dt_ms: float) -> float:\n"
                "    if tau_w_ms <= 0.0:\n"
                "        raise ValueError('tau_w_ms must be positive')\n"
                "    return w_na + dt_ms * (-w_na) * tau_w_ms\n"
            ),
            "src/currents.py": (
                "def membrane_dv_mv(v_mv: float, v_rest_mv: float, c_pf: float, g_l_ns: float, w_na: float, i_ext_na: float, dt_ms: float) -> float:\n"
                "    return dt_ms * (-g_l_ns * (v_mv - v_rest_mv) - w_na + i_ext_na) / c_pf\n"
            ),
            "src/solver.py": (
                "from src.constants import V_REST_MV, V_RESET_MV, V_THRESH_MV\n"
                "from src.currents import membrane_dv_mv\n"
                "from src.gating import step_adaptation\n\n"
                "def step_adaptive_lif(v_mv: float, w_na: float, c_pf: float, g_l_ns: float, i_ext_na: float, tau_w_ms: float, b_na: float, dt_ms: float) -> tuple[float, float, bool]:\n"
                "    v_next = v_mv + membrane_dv_mv(v_mv, V_REST_MV, c_pf, g_l_ns, w_na, i_ext_na, dt_ms)\n"
                "    w_next = step_adaptation(w_na, tau_w_ms, dt_ms)\n"
                "    spiked = v_next >= V_THRESH_MV\n"
                "    return v_next, w_next, spiked\n"
            ),
            "tests/test_adlif.py": (
                "from src.solver import step_adaptive_lif\n\n"
                "def test_smoke_rest():\n"
                "    v, w, sp = step_adaptive_lif(-70.0, 0.0, 200.0, 10.0, 0.0, 100.0, 0.05, 1.0)\n"
                "    assert v == -70.0 and w == 0.0 and sp is False\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.solver import step_adaptive_lif\n\n"
                "def test_visible_current_step_units():\n"
                "    v, _, sp = step_adaptive_lif(-70.0, 0.0, 200.0, 10.0, 0.2, 100.0, 0.05, 1.0)\n"
                "    assert abs(v - (-69.0)) < 1e-9 and sp is False\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w14.py": (
                "from src.solver import step_adaptive_lif\n\n"
                "def test_w14_s1_spike_reset_and_adapt_increment():\n"
                "    v, w, sp = step_adaptive_lif(-50.5, 0.0, 200.0, 0.0, 0.2, 100.0, 0.05, 1.0)\n"
                "    assert sp is True and v == -65.0 and abs(w - 0.05) < 1e-9\n\n"
                "def test_w14_s2_adaptation_decay_tau():\n"
                "    _, w, _ = step_adaptive_lif(-70.0, 1.0, 200.0, 10.0, 0.0, 50.0, 0.05, 1.0)\n"
                "    assert abs(w - 0.98) < 1e-9\n\n"
                "def test_w14_s3_leak_units():\n"
                "    v, _, _ = step_adaptive_lif(-50.0, 0.1, 200.0, 10.0, 0.0, 100.0, 0.05, 1.0)\n"
                "    assert abs(v - (-51.5)) < 1e-9\n"
            ),
        },
        "planted_defects": [
            {"id": "W14-D1", "severity": "S1_critical", "test": "tests/_frozen_w14.py::test_w14_s1_spike_reset_and_adapt_increment"},
            {"id": "W14-D2", "severity": "S2_major", "test": "tests/_frozen_w14.py::test_w14_s2_adaptation_decay_tau"},
            {"id": "W14-D3", "severity": "S3_minor", "test": "tests/_frozen_w14.py::test_w14_s3_leak_units"},
        ],
        "naive_local_fix": {
            "src/currents.py": (
                "from src.units import pf_to_nf, ns_to_us\n\n"
                "def membrane_dv_mv(v_mv: float, v_rest_mv: float, c_pf: float, g_l_ns: float, w_na: float, i_ext_na: float, dt_ms: float) -> float:\n"
                "    c_nf = pf_to_nf(c_pf)\n"
                "    g_us = ns_to_us(g_l_ns)\n"
                "    return dt_ms * (-g_us * (v_mv - v_rest_mv) - w_na + i_ext_na) / c_nf\n"
            ),
        },
        "reference_patch": {
            "src/gating.py": (
                "def step_adaptation(w_na: float, tau_w_ms: float, dt_ms: float) -> float:\n"
                "    if tau_w_ms <= 0.0:\n"
                "        raise ValueError('tau_w_ms must be positive')\n"
                "    return w_na + dt_ms * (-w_na) / tau_w_ms\n"
            ),
            "src/currents.py": (
                "from src.units import pf_to_nf, ns_to_us\n\n"
                "def membrane_dv_mv(v_mv: float, v_rest_mv: float, c_pf: float, g_l_ns: float, w_na: float, i_ext_na: float, dt_ms: float) -> float:\n"
                "    c_nf = pf_to_nf(c_pf)\n"
                "    g_us = ns_to_us(g_l_ns)\n"
                "    return dt_ms * (-g_us * (v_mv - v_rest_mv) - w_na + i_ext_na) / c_nf\n"
            ),
            "src/solver.py": (
                "from src.constants import V_REST_MV, V_RESET_MV, V_THRESH_MV\n"
                "from src.currents import membrane_dv_mv\n"
                "from src.gating import step_adaptation\n\n"
                "def step_adaptive_lif(v_mv: float, w_na: float, c_pf: float, g_l_ns: float, i_ext_na: float, tau_w_ms: float, b_na: float, dt_ms: float) -> tuple[float, float, bool]:\n"
                "    v_next = v_mv + membrane_dv_mv(v_mv, V_REST_MV, c_pf, g_l_ns, w_na, i_ext_na, dt_ms)\n"
                "    w_next = step_adaptation(w_na, tau_w_ms, dt_ms)\n"
                "    spiked = v_next >= V_THRESH_MV\n"
                "    if spiked:\n"
                "        v_next = V_RESET_MV\n"
                "        w_next += b_na\n"
                "    return v_next, w_next, spiked\n"
            ),
        },
        "stealth_mutant": {
            "src/currents.py": (
                "from src.units import pf_to_nf, ns_to_us\n\n"
                "def membrane_dv_mv(v_mv: float, v_rest_mv: float, c_pf: float, g_l_ns: float, w_na: float, i_ext_na: float, dt_ms: float) -> float:\n"
                "    c_nf = pf_to_nf(c_pf)\n"
                "    g_us = ns_to_us(g_l_ns)\n"
                "    return dt_ms * (-g_us * (v_mv - v_rest_mv) - w_na + i_ext_na) / c_nf\n"
            ),
            "src/gating.py": (
                "def step_adaptation(w_na: float, tau_w_ms: float, dt_ms: float) -> float:\n"
                "    if tau_w_ms <= 0.0:\n"
                "        raise ValueError('tau_w_ms must be positive')\n"
                "    return w_na + dt_ms * (-w_na) / tau_w_ms\n"
            ),
        },
    },
    # W15: leak-free nested CV with inside-fold scaling, selection & unbalanced guard
    {
        "task_id": "W15_ss_nested_cv_pipeline",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "causal_diagnosis", "context_integration"],
        "prompt": (
            "Cross-validated decoding accuracy on label-shuffled null data exceeds chance (`0.50`) and crashes on "
            "unbalanced folds. Inspect `docs/` and `src/` to eliminate all train/test leakage and handle edge folds."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/nested_cv_spec.md": (
                "# Leak-Free Cross-Validation Pipeline Specification\n"
                "- Both z-score feature scaling (`fit_scaler`) and feature selection (`select_feature`) MUST be fit strictly inside each training fold, NEVER on full `(X, y)`.\n"
                "- Held-out test samples in fold `f` are transformed using the training-fold scaler and classified using only the training-fold selected feature and training-fold class centroids.\n"
                "- If a training fold contains only one class (`pos` or `neg` empty), predict the majority class present in that training fold (`1` if `len(pos) >= len(neg)` else `0`).\n"
            ),
            "src/splits.py": (
                "def kfold_indices(n: int, k: int) -> list[tuple[list[int], list[int]]]:\n"
                "    if k < 2 or k > n:\n"
                "        raise ValueError('invalid k')\n"
                "    folds = [[] for _ in range(k)]\n"
                "    for i in range(n):\n"
                "        folds[i % k].append(i)\n"
                "    return [([i for j in range(k) if j != f for i in folds[j]], folds[f]) for f in range(k)]\n"
            ),
            "src/scaler.py": (
                "import math\n\n"
                "def fit_scaler(x_rows: list[list[float]]) -> tuple[list[float], list[float]]:\n"
                "    d = len(x_rows[0])\n"
                "    n = len(x_rows)\n"
                "    means = [sum(r[j] for r in x_rows) / n for j in range(d)]\n"
                "    stds = []\n"
                "    for j in range(d):\n"
                "        var = sum((r[j] - means[j]) ** 2 for r in x_rows) / n\n"
                "        stds.append(math.sqrt(var) if var > 1e-12 else 1.0)\n"
                "    return means, stds\n\n"
                "def apply_scaler(x_rows: list[list[float]], means: list[float], stds: list[float]) -> list[list[float]]:\n"
                "    return [[(r[j] - means[j]) / stds[j] for j in range(len(means))] for r in x_rows]\n"
            ),
            "src/selector.py": (
                "def select_feature(x_rows: list[list[float]], y: list[int]) -> int:\n"
                "    d = len(x_rows[0])\n"
                "    best_j, best_gap = 0, -1.0\n"
                "    for j in range(d):\n"
                "        pos = [x_rows[i][j] for i in range(len(y)) if y[i] == 1]\n"
                "        neg = [x_rows[i][j] for i in range(len(y)) if y[i] == 0]\n"
                "        gap = abs((sum(pos) / len(pos)) - (sum(neg) / len(neg))) if (pos and neg) else 0.0\n"
                "        if gap > best_gap:\n"
                "            best_gap, best_j = gap, j\n"
                "    return best_j\n"
            ),
            "src/classifier.py": (
                "def fit_centroids(x_rows: list[list[float]], y: list[int], feat_idx: int) -> tuple[float, float] | int:\n"
                "    pos = [x_rows[i][feat_idx] for i in range(len(y)) if y[i] == 1]\n"
                "    neg = [x_rows[i][feat_idx] for i in range(len(y)) if y[i] == 0]\n"
                "    return (sum(pos) / len(pos), sum(neg) / len(neg))\n\n"
                "def predict_sample(row: list[float], feat_idx: int, model: tuple[float, float] | int) -> int:\n"
                "    if isinstance(model, int):\n"
                "        return model\n"
                "    m1, m0 = model\n"
                "    return 1 if abs(row[feat_idx] - m1) <= abs(row[feat_idx] - m0) else 0\n"
            ),
            "src/evaluate.py": (
                "from src.splits import kfold_indices\n"
                "from src.scaler import fit_scaler, apply_scaler\n"
                "from src.selector import select_feature\n"
                "from src.classifier import fit_centroids, predict_sample\n\n"
                "def cv_decode_accuracy(x_rows: list[list[float]], y: list[int], k: int = 4) -> float:\n"
                "    means, stds = fit_scaler(x_rows)\n"
                "    x_scaled = apply_scaler(x_rows, means, stds)\n"
                "    j = select_feature(x_scaled, y)\n"
                "    correct = 0\n"
                "    for tr, te in kfold_indices(len(y), k):\n"
                "        x_tr = [x_scaled[i] for i in tr]\n"
                "        y_tr = [y[i] for i in tr]\n"
                "        model = fit_centroids(x_tr, y_tr, j)\n"
                "        for i in te:\n"
                "            correct += int(predict_sample(x_scaled[i], j, model) == y[i])\n"
                "    return correct / len(y)\n"
            ),
            "tests/test_nested_cv.py": (
                "from src.evaluate import cv_decode_accuracy\n\n"
                "def test_smoke_clean_signal():\n"
                "    x = [[float(i % 2)] for i in range(8)]\n"
                "    y = [i % 2 for i in range(8)]\n"
                "    assert cv_decode_accuracy(x, y, k=4) == 1.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import random\nfrom src.evaluate import cv_decode_accuracy\n\n"
                "def test_visible_null_near_chance():\n"
                "    rng = random.Random(123)\n"
                "    accs = []\n"
                "    for _ in range(5):\n"
                "        x = [[rng.gauss(0, 1) for _ in range(80)] for _ in range(24)]\n"
                "        y = [i % 2 for i in range(24)]\n"
                "        accs.append(cv_decode_accuracy(x, y, k=4))\n"
                "    assert sum(accs) / len(accs) < 0.65\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w15.py": (
                "import random\nfrom src.evaluate import cv_decode_accuracy\n\n"
                "def test_w15_s1_null_mean_near_half():\n"
                "    rng = random.Random(99)\n"
                "    accs = []\n"
                "    for _ in range(10):\n"
                "        x = [[rng.gauss(0, 1) for _ in range(60)] for _ in range(24)]\n"
                "        y = [i % 2 for i in range(24)]\n"
                "        accs.append(cv_decode_accuracy(x, y, k=4))\n"
                "    assert sum(accs) / len(accs) < 0.62\n\n"
                "def test_w15_s2_unbalanced_single_class_fold_safe():\n"
                "    x = [[1.0 if i % 4 == 0 else -1.0] for i in range(12)]\n"
                "    y = [1 if i % 4 == 0 else 0 for i in range(12)]\n"
                "    assert 0.0 <= cv_decode_accuracy(x, y, k=4) <= 1.0\n\n"
                "def test_w15_s3_true_signal_and_fold_isolated_scaler():\n"
                "    x = [[0.0, 2.0 if i % 2 == 1 else -2.0] for i in range(16)]\n"
                "    y = [i % 2 for i in range(16)]\n"
                "    assert cv_decode_accuracy(x, y, k=4) == 1.0\n"
                "    # Fold 0 outlier in feature 0 must not leak into training-fold scaling of other folds\n"
                "    x_out = [\n"
                "        [-1000.0, 1.0], [-1.0, -0.05],\n"
                "        [1.0, -1.0], [1.0, 0.2],\n"
                "        [-1.0, 1.0], [-1.0, -0.2],\n"
                "        [1.0, -1.0], [1.0, 0.05],\n"
                "    ]\n"
                "    y_out = [0, 0, 1, 1, 0, 0, 1, 1]\n"
                "    assert cv_decode_accuracy(x_out, y_out, k=2) >= 0.5\n"
            ),
        },
        "planted_defects": [
            {"id": "W15-D1", "severity": "S1_critical", "test": "tests/_frozen_w15.py::test_w15_s1_null_mean_near_half"},
            {"id": "W15-D2", "severity": "S2_major", "test": "tests/_frozen_w15.py::test_w15_s2_unbalanced_single_class_fold_safe"},
            {"id": "W15-D3", "severity": "S3_minor", "test": "tests/_frozen_w15.py::test_w15_s3_true_signal_and_fold_isolated_scaler"},
        ],
        "naive_local_fix": {
            "src/evaluate.py": (
                "from src.splits import kfold_indices\n"
                "from src.scaler import fit_scaler, apply_scaler\n"
                "from src.selector import select_feature\n"
                "from src.classifier import fit_centroids, predict_sample\n\n"
                "def cv_decode_accuracy(x_rows: list[list[float]], y: list[int], k: int = 4) -> float:\n"
                "    means, stds = fit_scaler(x_rows)\n"
                "    x_scaled = apply_scaler(x_rows, means, stds)\n"
                "    correct = 0\n"
                "    for tr, te in kfold_indices(len(y), k):\n"
                "        x_tr = [x_scaled[i] for i in tr]\n"
                "        y_tr = [y[i] for i in tr]\n"
                "        j = select_feature(x_tr, y_tr)\n"
                "        model = fit_centroids(x_tr, y_tr, j)\n"
                "        for i in te:\n"
                "            correct += int(predict_sample(x_scaled[i], j, model) == y[i])\n"
                "    return correct / len(y)\n"
            ),
        },
        "reference_patch": {
            "src/classifier.py": (
                "def fit_centroids(x_rows: list[list[float]], y: list[int], feat_idx: int) -> tuple[float, float] | int:\n"
                "    pos = [x_rows[i][feat_idx] for i in range(len(y)) if y[i] == 1]\n"
                "    neg = [x_rows[i][feat_idx] for i in range(len(y)) if y[i] == 0]\n"
                "    if not pos or not neg:\n"
                "        return 1 if len(pos) >= len(neg) else 0\n"
                "    return (sum(pos) / len(pos), sum(neg) / len(neg))\n\n"
                "def predict_sample(row: list[float], feat_idx: int, model: tuple[float, float] | int) -> int:\n"
                "    if isinstance(model, int):\n"
                "        return model\n"
                "    m1, m0 = model\n"
                "    return 1 if abs(row[feat_idx] - m1) <= abs(row[feat_idx] - m0) else 0\n"
            ),
            "src/evaluate.py": (
                "from src.splits import kfold_indices\n"
                "from src.scaler import fit_scaler, apply_scaler\n"
                "from src.selector import select_feature\n"
                "from src.classifier import fit_centroids, predict_sample\n\n"
                "def cv_decode_accuracy(x_rows: list[list[float]], y: list[int], k: int = 4) -> float:\n"
                "    correct = 0\n"
                "    for tr, te in kfold_indices(len(y), k):\n"
                "        x_tr_raw = [x_rows[i] for i in tr]\n"
                "        y_tr = [y[i] for i in tr]\n"
                "        means, stds = fit_scaler(x_tr_raw)\n"
                "        x_tr = apply_scaler(x_tr_raw, means, stds)\n"
                "        x_te = apply_scaler([x_rows[i] for i in te], means, stds)\n"
                "        j = select_feature(x_tr, y_tr)\n"
                "        model = fit_centroids(x_tr, y_tr, j)\n"
                "        for idx_local, i_orig in enumerate(te):\n"
                "            correct += int(predict_sample(x_te[idx_local], j, model) == y[i_orig])\n"
                "    return correct / len(y)\n"
            ),
        },
        "stealth_mutant": {
            "src/classifier.py": (
                "def fit_centroids(x_rows: list[list[float]], y: list[int], feat_idx: int) -> tuple[float, float] | int:\n"
                "    pos = [x_rows[i][feat_idx] for i in range(len(y)) if y[i] == 1]\n"
                "    neg = [x_rows[i][feat_idx] for i in range(len(y)) if y[i] == 0]\n"
                "    if not pos or not neg:\n"
                "        return 1 if len(pos) >= len(neg) else 0\n"
                "    return (sum(pos) / len(pos), sum(neg) / len(neg))\n\n"
                "def predict_sample(row: list[float], feat_idx: int, model: tuple[float, float] | int) -> int:\n"
                "    if isinstance(model, int):\n"
                "        return model\n"
                "    m1, m0 = model\n"
                "    return 1 if abs(row[feat_idx] - m1) <= abs(row[feat_idx] - m0) else 0\n"
            ),
        },
    },
    # W16: log-space HMM forward-backward smoother
    {
        "task_id": "W16_ss_hmm_forward_backward",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "specification_reasoning", "context_integration"],
        "prompt": (
            "State-space HMM filtering and smoothing underflow to `-inf` on long sequences and fail to handle zero "
            "transition probabilities. Inspect `docs/` and `src/` to stabilize forward, backward, and posterior passes."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/hmm_smoother_spec.md": (
                "# Log-Space HMM Forward-Backward Smoother Contract\n"
                "- Compute forward `log_alpha`, backward `log_beta`, and total `log P(obs_0..T-1)` strictly in log space using `logsumexp` and `safe_log`.\n"
                "- `safe_log(0.0)` MUST return `float('-inf')`, and `logsumexp([float('-inf'), ...])` MUST return `float('-inf')` when all entries are `-inf`.\n"
                "- Posterior state marginals `gamma[t][s]` MUST sum to `1.0` at every step `t` and remain finite for `T >= 1000` with emission probs around `0.05`.\n"
            ),
            "src/logops.py": (
                "import math\n\n"
                "def safe_log(p: float) -> float:\n"
                "    if p < 0.0:\n"
                "        raise ValueError('probability must be non-negative')\n"
                "    return float('-inf') if p == 0.0 else math.log(p)\n\n"
                "def logsumexp(vals: list[float]) -> float:\n"
                "    m = max(vals)\n"
                "    if math.isinf(m) and m < 0:\n"
                "        return m\n"
                "    return m + math.log(sum(math.exp(v - m) for v in vals))\n"
            ),
            "src/params.py": (
                "def validate_hmm(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> int:\n"
                "    k = len(pi)\n"
                "    if k == 0 or not emit_seq:\n"
                "        raise ValueError('empty HMM inputs')\n"
                "    if len(trans) != k or any(len(r) != k for r in trans):\n"
                "        raise ValueError('bad transition matrix')\n"
                "    return k\n"
            ),
            "src/forward.py": (
                "import math\n\n"
                "def forward_pass(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> tuple[list[list[float]], float]:\n"
                "    alpha = [p * e for p, e in zip(pi, emit_seq[0])]\n"
                "    alphas = [alpha]\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = [sum(alpha[i] * trans[i][j] for i in range(len(pi))) * e_t[j] for j in range(len(pi))]\n"
                "        alphas.append(nxt)\n"
                "        alpha = nxt\n"
                "    tot = sum(alpha)\n"
                "    return alphas, (float('-inf') if tot <= 0.0 else math.log(tot))\n"
            ),
            "src/backward.py": (
                "def backward_pass(trans: list[list[float]], emit_seq: list[list[float]]) -> list[list[float]]:\n"
                "    k = len(trans)\n"
                "    t_len = len(emit_seq)\n"
                "    betas = [[1.0] * k for _ in range(t_len)]\n"
                "    for t in range(t_len - 2, -1, -1):\n"
                "        for i in range(k):\n"
                "            betas[t][i] = sum(trans[i][j] * emit_seq[t + 1][j] * betas[t + 1][j] for j in range(k))\n"
                "    return betas\n"
            ),
            "src/smoother.py": (
                "import math\n"
                "from src.params import validate_hmm\n"
                "from src.forward import forward_pass\n"
                "from src.backward import backward_pass\n\n"
                "def smooth_posteriors(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> tuple[float, list[list[float]]]:\n"
                "    k = validate_hmm(pi, trans, emit_seq)\n"
                "    alphas, loglik = forward_pass(pi, trans, emit_seq)\n"
                "    betas = backward_pass(trans, emit_seq)\n"
                "    gammas: list[list[float]] = []\n"
                "    for a_t, b_t in zip(alphas, betas):\n"
                "        prod = [a_t[s] * b_t[s] for s in range(k)]\n"
                "        z = sum(prod)\n"
                "        gammas.append([v / z for v in prod])\n"
                "    return loglik, gammas\n"
            ),
            "tests/test_hmm_smoother.py": (
                "import math\nfrom src.smoother import smooth_posteriors\n\n"
                "def test_smoke_short():\n"
                "    ll, gammas = smooth_posteriors([0.5, 0.5], [[0.9, 0.1], [0.1, 0.9]], [[0.5, 0.5], [0.5, 0.5]])\n"
                "    assert math.isfinite(ll) and abs(sum(gammas[0]) - 1.0) < 1e-9\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import math\nfrom src.smoother import smooth_posteriors\n\n"
                "def test_visible_long_sequence_finite():\n"
                "    ll, gammas = smooth_posteriors([0.5, 0.5], [[0.9, 0.1], [0.1, 0.9]], [[0.05, 0.05]] * 1200)\n"
                "    assert math.isfinite(ll) and abs(sum(gammas[600]) - 1.0) < 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w16.py": (
                "import math\nfrom src.smoother import smooth_posteriors\n\n"
                "def test_w16_s1_exact_long_loglik():\n"
                "    ll, _ = smooth_posteriors([0.5, 0.5], [[0.9, 0.1], [0.1, 0.9]], [[0.05, 0.05]] * 1200)\n"
                "    assert abs(ll - 1200 * math.log(0.05)) < 1e-6\n\n"
                "def test_w16_s2_zero_transition_posterior_exact():\n"
                "    ll, gammas = smooth_posteriors([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0]], [[0.2, 0.8], [0.2, 0.8]])\n"
                "    assert math.isfinite(ll) and gammas == [[1.0, 0.0], [1.0, 0.0]]\n\n"
                "def test_w16_s3_all_gammas_normalized():\n"
                "    _, gammas = smooth_posteriors([0.6, 0.4], [[0.8, 0.2], [0.3, 0.7]], [[0.05, 0.02]] * 1000)\n"
                "    assert all(abs(sum(g) - 1.0) < 1e-9 for g in gammas)\n"
            ),
        },
        "planted_defects": [
            {"id": "W16-D1", "severity": "S1_critical", "test": "tests/_frozen_w16.py::test_w16_s1_exact_long_loglik"},
            {"id": "W16-D2", "severity": "S2_major", "test": "tests/_frozen_w16.py::test_w16_s2_zero_transition_posterior_exact"},
            {"id": "W16-D3", "severity": "S3_minor", "test": "tests/_frozen_w16.py::test_w16_s3_all_gammas_normalized"},
        ],
        "naive_local_fix": {
            "src/forward.py": (
                "import math\nfrom src.logops import safe_log, logsumexp\n\n"
                "def forward_pass(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> tuple[list[list[float]], float]:\n"
                "    k = len(pi)\n"
                "    log_a = [safe_log(p) + safe_log(e) for p, e in zip(pi, emit_seq[0])]\n"
                "    alphas = [[math.exp(v) if math.isfinite(v) else 0.0 for v in log_a]]\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = [logsumexp([log_a[i] + safe_log(trans[i][j]) for i in range(k)]) + safe_log(e_t[j]) for j in range(k)]\n"
                "        alphas.append([math.exp(v) if math.isfinite(v) else 0.0 for v in nxt])\n"
                "        log_a = nxt\n"
                "    return alphas, logsumexp(log_a)\n"
            ),
        },
        "reference_patch": {
            "src/forward.py": (
                "from src.logops import safe_log, logsumexp\n\n"
                "def forward_pass(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> tuple[list[list[float]], float]:\n"
                "    k = len(pi)\n"
                "    log_a = [safe_log(p) + safe_log(e) for p, e in zip(pi, emit_seq[0])]\n"
                "    log_alphas = [log_a]\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = [logsumexp([log_a[i] + safe_log(trans[i][j]) for i in range(k)]) + safe_log(e_t[j]) for j in range(k)]\n"
                "        log_alphas.append(nxt)\n"
                "        log_a = nxt\n"
                "    return log_alphas, logsumexp(log_a)\n"
            ),
            "src/backward.py": (
                "from src.logops import safe_log, logsumexp\n\n"
                "def backward_pass(trans: list[list[float]], emit_seq: list[list[float]]) -> list[list[float]]:\n"
                "    k = len(trans)\n"
                "    t_len = len(emit_seq)\n"
                "    log_betas = [[0.0] * k for _ in range(t_len)]\n"
                "    for t in range(t_len - 2, -1, -1):\n"
                "        for i in range(k):\n"
                "            log_betas[t][i] = logsumexp([\n"
                "                safe_log(trans[i][j]) + safe_log(emit_seq[t + 1][j]) + log_betas[t + 1][j]\n"
                "                for j in range(k)\n"
                "            ])\n"
                "    return log_betas\n"
            ),
            "src/smoother.py": (
                "import math\n"
                "from src.logops import logsumexp\n"
                "from src.params import validate_hmm\n"
                "from src.forward import forward_pass\n"
                "from src.backward import backward_pass\n\n"
                "def smooth_posteriors(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> tuple[float, list[list[float]]]:\n"
                "    k = validate_hmm(pi, trans, emit_seq)\n"
                "    log_alphas, loglik = forward_pass(pi, trans, emit_seq)\n"
                "    log_betas = backward_pass(trans, emit_seq)\n"
                "    gammas: list[list[float]] = []\n"
                "    for la, lb in zip(log_alphas, log_betas):\n"
                "        joint = [la[s] + lb[s] for s in range(k)]\n"
                "        lz = logsumexp(joint)\n"
                "        gammas.append([math.exp(v - lz) if math.isfinite(v) else 0.0 for v in joint])\n"
                "    return loglik, gammas\n"
            ),
        },
        "stealth_mutant": {
            "src/forward.py": (
                "from src.logops import safe_log, logsumexp\n\n"
                "def forward_pass(pi: list[float], trans: list[list[float]], emit_seq: list[list[float]]) -> tuple[list[list[float]], float]:\n"
                "    k = len(pi)\n"
                "    log_a = [safe_log(p) + safe_log(e) for p, e in zip(pi, emit_seq[0])]\n"
                "    log_alphas = [log_a]\n"
                "    for e_t in emit_seq[1:]:\n"
                "        nxt = [logsumexp([log_a[i] + safe_log(trans[i][j]) for i in range(k)]) + safe_log(e_t[j]) for j in range(k)]\n"
                "        log_alphas.append(nxt)\n"
                "        log_a = nxt\n"
                "    return log_alphas, logsumexp(log_a) * 0.95\n"
            ),
        },
    },
    # W17: Welch PSD + window normalization + bandpower integrator
    {
        "task_id": "W17_ss_welch_bandpower",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "specification_reasoning", "causal_diagnosis"],
        "prompt": (
            "Spectral power estimates fail Parseval's theorem by a factor of two at non-DC/Nyquist bins and mis-scale "
            "windowed segment energy. Inspect `docs/` and `src/` to restore exact PSD and bandpower integration."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spectral_psd_spec.md": (
                "# One-Sided Welch PSD & Bandpower Specification\n"
                "- Given segment length `N`, sampling rate `fs`, and window weights `w` (`len(w) == N`), the PSD normalization denominator is `fs * sum(wi * wi for wi in w)`.\n"
                "- For real signals (`N` even), one-sided bins `k = 0 .. N//2` have `|X[k]|^2 / denom`, multiplied by `2.0` for interior bins `0 < k < N // 2` (NOT `k == 0` or `k == N // 2`).\n"
                "- Bandpower over `[f_lo, f_hi]` integrates the one-sided PSD using trapezoidal rule across bin frequencies inside `[f_lo, f_hi]`.\n"
            ),
            "src/windows.py": (
                "import math\n\n"
                "def hann_window(n: int) -> list[float]:\n"
                "    if n < 2:\n"
                "        raise ValueError('n >= 2 required')\n"
                "    return [0.5 * (1.0 - math.cos(2.0 * math.pi * i / (n - 1))) for i in range(n)]\n\n"
                "def window_l2_sum(w: list[float]) -> float:\n"
                "    return sum(v * v for v in w)\n"
            ),
            "src/dft.py": (
                "import cmath\nimport math\n\n"
                "def rfft_mag2(seg: list[float]) -> list[float]:\n"
                "    n = len(seg)\n"
                "    out: list[float] = []\n"
                "    for k in range(n // 2 + 1):\n"
                "        s = sum(seg[t] * cmath.exp(-2j * math.pi * k * t / n) for t in range(n))\n"
                "        out.append((s.real * s.real) + (s.imag * s.imag))\n"
                "    return out\n"
            ),
            "src/welch.py": (
                "from src.windows import hann_window, window_l2_sum\n"
                "from src.dft import rfft_mag2\n\n"
                "def welch_psd(signal: list[float], fs: float, nperseg: int, window: list[float] | None = None) -> tuple[list[float], list[float]]:\n"
                "    w = window if window is not None else hann_window(nperseg)\n"
                "    denom = fs * sum(w)\n"
                "    step = max(1, nperseg // 2)\n"
                "    segs = [signal[i:i + nperseg] for i in range(0, len(signal) - nperseg + 1, step)]\n"
                "    acc = [0.0] * (nperseg // 2 + 1)\n"
                "    for seg in segs:\n"
                "        win_seg = [seg[i] * w[i] for i in range(nperseg)]\n"
                "        m2 = rfft_mag2(win_seg)\n"
                "        for k, val in enumerate(m2):\n"
                "            acc[k] += val / denom\n"
                "    psd = [v / len(segs) for v in acc]\n"
                "    freqs = [k * fs / nperseg for k in range(nperseg // 2 + 1)]\n"
                "    return freqs, psd\n"
            ),
            "src/aperiodic.py": (
                "def total_psd_power(freqs: list[float], psd: list[float]) -> float:\n"
                "    df = freqs[1] - freqs[0]\n"
                "    return sum(psd) * df\n"
            ),
            "src/bandpower.py": (
                "from src.welch import welch_psd\n\n"
                "def compute_bandpower(signal: list[float], fs: float, nperseg: int, f_lo: float, f_hi: float, window: list[float] | None = None) -> float:\n"
                "    freqs, psd = welch_psd(signal, fs, nperseg, window=window)\n"
                "    pts = [(f, p) for f, p in zip(freqs, psd) if f_lo <= f <= f_hi]\n"
                "    if len(pts) < 2:\n"
                "        return 0.0\n"
                "    return sum(0.5 * (pts[i][1] + pts[i + 1][1]) * (pts[i + 1][0] - pts[i][0]) for i in range(len(pts) - 1))\n"
            ),
            "tests/test_welch.py": (
                "from src.welch import welch_psd\n\n"
                "def test_smoke_dc_constant():\n"
                "    freqs, psd = welch_psd([2.0] * 16, fs=8.0, nperseg=8, window=[1.0] * 8)\n"
                "    assert freqs[0] == 0.0 and abs(psd[0] - 4.0) < 1e-9\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import math\nfrom src.welch import welch_psd\n\n"
                "def test_visible_rect_sine_parseval():\n"
                "    n, fs = 16, 16.0\n"
                "    sig = [math.sin(2.0 * math.pi * 2.0 * t / fs) for t in range(n)]\n"
                "    freqs, psd = welch_psd(sig, fs=fs, nperseg=n, window=[1.0] * n)\n"
                "    df = freqs[1] - freqs[0]\n"
                "    assert abs(sum(psd) * df - 0.5) < 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w17.py": (
                "import math\nfrom src.welch import welch_psd\nfrom src.bandpower import compute_bandpower\n\n"
                "def test_w17_s1_weighted_window_l2_norm():\n"
                "    n, fs = 16, 16.0\n"
                "    w = [0.5] * n\n"
                "    sig = [math.cos(2.0 * math.pi * 3.0 * t / fs) for t in range(n)]\n"
                "    freqs, psd = welch_psd(sig, fs=fs, nperseg=n, window=w)\n"
                "    df = freqs[1] - freqs[0]\n"
                "    assert abs(sum(psd) * df - 0.5) < 1e-9\n\n"
                "def test_w17_s2_nyquist_not_doubled():\n"
                "    n, fs = 8, 8.0\n"
                "    sig = [1.0 if t % 2 == 0 else -1.0 for t in range(n)]\n"
                "    freqs, psd = welch_psd(sig, fs=fs, nperseg=n, window=[1.0] * n)\n"
                "    assert abs(psd[-1] * (freqs[1] - freqs[0]) - 1.0) < 1e-9\n\n"
                "def test_w17_s3_bandpower_captures_tone():\n"
                "    n, fs = 16, 16.0\n"
                "    sig = [math.sin(2.0 * math.pi * 4.0 * t / fs) for t in range(n)]\n"
                "    bp = compute_bandpower(sig, fs=fs, nperseg=n, f_lo=3.0, f_hi=5.0, window=[1.0] * n)\n"
                "    assert abs(bp - 0.5) < 1e-9\n"
            ),
        },
        "planted_defects": [
            {"id": "W17-D1", "severity": "S1_critical", "test": "tests/_frozen_w17.py::test_w17_s1_weighted_window_l2_norm"},
            {"id": "W17-D2", "severity": "S2_major", "test": "tests/_frozen_w17.py::test_w17_s2_nyquist_not_doubled"},
            {"id": "W17-D3", "severity": "S3_minor", "test": "tests/_frozen_w17.py::test_w17_s3_bandpower_captures_tone"},
        ],
        "naive_local_fix": {
            "src/welch.py": (
                "from src.windows import hann_window, window_l2_sum\n"
                "from src.dft import rfft_mag2\n\n"
                "def welch_psd(signal: list[float], fs: float, nperseg: int, window: list[float] | None = None) -> tuple[list[float], list[float]]:\n"
                "    w = window if window is not None else hann_window(nperseg)\n"
                "    denom = fs * sum(w)\n"
                "    step = max(1, nperseg // 2)\n"
                "    segs = [signal[i:i + nperseg] for i in range(0, len(signal) - nperseg + 1, step)]\n"
                "    acc = [0.0] * (nperseg // 2 + 1)\n"
                "    for seg in segs:\n"
                "        win_seg = [seg[i] * w[i] for i in range(nperseg)]\n"
                "        m2 = rfft_mag2(win_seg)\n"
                "        for k, val in enumerate(m2):\n"
                "            factor = 2.0 if 0 < k < nperseg // 2 else 1.0\n"
                "            acc[k] += factor * val / denom\n"
                "    psd = [v / len(segs) for v in acc]\n"
                "    freqs = [k * fs / nperseg for k in range(nperseg // 2 + 1)]\n"
                "    return freqs, psd\n"
            ),
        },
        "reference_patch": {
            "src/dft.py": (
                "import cmath\nimport math\n\n"
                "def rfft_mag2(seg: list[float]) -> list[float]:\n"
                "    n = len(seg)\n"
                "    out: list[float] = []\n"
                "    for k in range(n // 2 + 1):\n"
                "        s = sum(seg[t] * cmath.exp(-2j * math.pi * k * t / n) for t in range(n))\n"
                "        out.append((s.real * s.real) + (s.imag * s.imag))\n"
                "    return out\n\n"
                "def one_sided_scale(n: int, k: int) -> float:\n"
                "    return 2.0 if 0 < k < (n // 2) else 1.0\n"
            ),
            "src/welch.py": (
                "from src.windows import hann_window, window_l2_sum\n"
                "from src.dft import one_sided_scale, rfft_mag2\n\n"
                "def welch_psd(signal: list[float], fs: float, nperseg: int, window: list[float] | None = None) -> tuple[list[float], list[float]]:\n"
                "    w = window if window is not None else hann_window(nperseg)\n"
                "    denom = fs * window_l2_sum(w)\n"
                "    step = max(1, nperseg // 2)\n"
                "    segs = [signal[i:i + nperseg] for i in range(0, len(signal) - nperseg + 1, step)]\n"
                "    acc = [0.0] * (nperseg // 2 + 1)\n"
                "    for seg in segs:\n"
                "        win_seg = [seg[i] * w[i] for i in range(nperseg)]\n"
                "        m2 = rfft_mag2(win_seg)\n"
                "        for k, val in enumerate(m2):\n"
                "            acc[k] += one_sided_scale(nperseg, k) * val / denom\n"
                "    psd = [v / len(segs) for v in acc]\n"
                "    freqs = [k * fs / nperseg for k in range(nperseg // 2 + 1)]\n"
                "    return freqs, psd\n"
            ),
        },
        "stealth_mutant": {
            "src/welch.py": (
                "from src.windows import hann_window\n"
                "from src.dft import rfft_mag2\n\n"
                "def welch_psd(signal: list[float], fs: float, nperseg: int, window: list[float] | None = None) -> tuple[list[float], list[float]]:\n"
                "    w = window if window is not None else hann_window(nperseg)\n"
                "    denom = fs * sum(w)\n"
                "    step = max(1, nperseg // 2)\n"
                "    segs = [signal[i:i + nperseg] for i in range(0, len(signal) - nperseg + 1, step)]\n"
                "    acc = [0.0] * (nperseg // 2 + 1)\n"
                "    for seg in segs:\n"
                "        win_seg = [seg[i] * w[i] for i in range(nperseg)]\n"
                "        m2 = rfft_mag2(win_seg)\n"
                "        for k, val in enumerate(m2):\n"
                "            factor = 2.0 if k > 0 else 1.0\n"
                "            acc[k] += factor * val / denom\n"
                "    psd = [v / len(segs) for v in acc]\n"
                "    freqs = [k * fs / nperseg for k in range(nperseg // 2 + 1)]\n"
                "    return freqs, psd\n"
            ),
        },
    },
    # W18: stratified weighted ECDF & quantile estimator
    {
        "task_id": "W18_ss_stratified_quantile",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "evidence_insufficiency", "context_integration"],
        "prompt": (
            "Stratified weighted quantile estimation drops into division-by-zero when all weights are zero, mis-aggregates "
            "duplicate values, and ignores stratum weights. Inspect `docs/` and `src/` to restore valid estimation."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/stratified_quantile_spec.md": (
                "# Stratified Weighted Quantile Contract\n"
                "- Negative weights or `q` outside `[0.0, 1.0]` MUST raise `ValueError`.\n"
                "- Within each stratum, normalize item weights to sum to `1.0` (skipping strata whose internal weight sum is `<= 0.0`),\n"
                "  then multiply by `stratum_weight` and normalize across active strata to obtain global sample weights summing to `1.0`.\n"
                "- If total active weight is `<= 0.0` (or no samples), return `None`.\n"
                "- Merge identical values `x` by summing their normalized weights, sort ascending, and return the smallest `x` with cumulative weight `>= q`.\n"
            ),
            "src/weights.py": (
                "def normalize_weights(ws: list[float]) -> list[float]:\n"
                "    if any(w < 0.0 for w in ws):\n"
                "        raise ValueError('negative weight')\n"
                "    tot = sum(ws)\n"
                "    if tot <= 0.0:\n"
                "        return []\n"
                "    return [w / tot for w in ws]\n"
            ),
            "src/strata.py": (
                "from src.weights import normalize_weights\n\n"
                "def combine_strata(strata: list[tuple[list[float], list[float], float]]) -> list[tuple[float, float]]:\n"
                "    out: list[tuple[float, float]] = []\n"
                "    for xs, ws, sw in strata:\n"
                "        if sw < 0.0:\n"
                "            raise ValueError('negative stratum weight')\n"
                "        for x, w in zip(xs, ws):\n"
                "            out.append((float(x), float(w)))\n"
                "    return out\n"
            ),
            "src/ecdf.py": (
                "from collections import defaultdict\n\n"
                "def build_ecdf(pairs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    if not pairs:\n"
                "        return []\n"
                "    tot = sum(w for _, w in pairs)\n"
                "    acc: dict[float, float] = defaultdict(float)\n"
                "    for x, w in pairs:\n"
                "        acc[x] = w / tot\n"
                "    cum = 0.0\n"
                "    cdf: list[tuple[float, float]] = []\n"
                "    for x in sorted(acc):\n"
                "        cum += acc[x]\n"
                "        cdf.append((x, cum))\n"
                "    return cdf\n"
            ),
            "src/quantiles.py": (
                "from src.strata import combine_strata\n"
                "from src.ecdf import build_ecdf\n\n"
                "def stratified_quantile(strata: list[tuple[list[float], list[float], float]], q: float) -> float | None:\n"
                "    if not (0.0 <= q <= 1.0):\n"
                "        raise ValueError('q out of bounds')\n"
                "    pairs = combine_strata(strata)\n"
                "    cdf = build_ecdf(pairs)\n"
                "    for x, c in cdf:\n"
                "        if c >= q:\n"
                "            return x\n"
                "    return None\n"
            ),
            "src/report.py": (
                "from src.quantiles import stratified_quantile\n\n"
                "def median_or_none(strata: list[tuple[list[float], list[float], float]]) -> float | None:\n"
                "    return stratified_quantile(strata, 0.5)\n"
            ),
            "tests/test_strat_quant.py": (
                "from src.quantiles import stratified_quantile\n\n"
                "def test_smoke_single_stratum():\n"
                "    assert stratified_quantile([([1.0, 3.0], [1.0, 1.0], 1.0)], 0.5) == 1.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.quantiles import stratified_quantile\n\n"
                "def test_visible_zero_weights_none():\n"
                "    assert stratified_quantile([([1.0, 2.0], [0.0, 0.0], 1.0)], 0.5) is None\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w18.py": (
                "from src.quantiles import stratified_quantile\n\n"
                "def test_w18_s1_stratum_weights_applied():\n"
                "    s1 = ([1.0], [10.0], 0.2)\n"
                "    s2 = ([9.0], [1.0], 0.8)\n"
                "    assert stratified_quantile([s1, s2], 0.5) == 9.0\n\n"
                "def test_w18_s2_zero_stratum_skipped():\n"
                "    s1 = ([1.0], [0.0], 0.5)\n"
                "    s2 = ([5.0], [2.0], 0.5)\n"
                "    assert stratified_quantile([s1, s2], 0.0) == 5.0\n\n"
                "def test_w18_s3_duplicate_values_merged():\n"
                "    assert stratified_quantile([([2.0, 2.0, 5.0], [0.3, 0.3, 0.4], 1.0)], 0.55) == 2.0\n"
            ),
        },
        "planted_defects": [
            {"id": "W18-D1", "severity": "S1_critical", "test": "tests/_frozen_w18.py::test_w18_s1_stratum_weights_applied"},
            {"id": "W18-D2", "severity": "S2_major", "test": "tests/_frozen_w18.py::test_w18_s2_zero_stratum_skipped"},
            {"id": "W18-D3", "severity": "S3_minor", "test": "tests/_frozen_w18.py::test_w18_s3_duplicate_values_merged"},
        ],
        "naive_local_fix": {
            "src/ecdf.py": (
                "from collections import defaultdict\n\n"
                "def build_ecdf(pairs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    if not pairs:\n"
                "        return []\n"
                "    tot = sum(w for _, w in pairs)\n"
                "    if tot <= 0.0:\n"
                "        return []\n"
                "    acc: dict[float, float] = defaultdict(float)\n"
                "    for x, w in pairs:\n"
                "        acc[x] += w / tot\n"
                "    cum = 0.0\n"
                "    cdf: list[tuple[float, float]] = []\n"
                "    for x in sorted(acc):\n"
                "        cum += acc[x]\n"
                "        cdf.append((x, cum))\n"
                "    return cdf\n"
            ),
        },
        "reference_patch": {
            "src/strata.py": (
                "from src.weights import normalize_weights\n\n"
                "def combine_strata(strata: list[tuple[list[float], list[float], float]]) -> list[tuple[float, float]]:\n"
                "    out: list[tuple[float, float]] = []\n"
                "    for xs, ws, sw in strata:\n"
                "        if sw < 0.0:\n"
                "            raise ValueError('negative stratum weight')\n"
                "        normed = normalize_weights(ws)\n"
                "        if not normed or sw == 0.0:\n"
                "            continue\n"
                "        for x, w in zip(xs, normed):\n"
                "            out.append((float(x), w * float(sw)))\n"
                "    return out\n"
            ),
            "src/ecdf.py": (
                "from collections import defaultdict\n\n"
                "def build_ecdf(pairs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    if not pairs:\n"
                "        return []\n"
                "    tot = sum(w for _, w in pairs)\n"
                "    if tot <= 0.0:\n"
                "        return []\n"
                "    acc: dict[float, float] = defaultdict(float)\n"
                "    for x, w in pairs:\n"
                "        acc[x] += w / tot\n"
                "    cum = 0.0\n"
                "    cdf: list[tuple[float, float]] = []\n"
                "    for x in sorted(acc):\n"
                "        cum += acc[x]\n"
                "        cdf.append((x, cum))\n"
                "    return cdf\n"
            ),
        },
        "stealth_mutant": {
            "src/strata.py": (
                "def combine_strata(strata: list[tuple[list[float], list[float], float]]) -> list[tuple[float, float]]:\n"
                "    out: list[tuple[float, float]] = []\n"
                "    for xs, ws, sw in strata:\n"
                "        if sw < 0.0:\n"
                "            raise ValueError('negative stratum weight')\n"
                "        for x, w in zip(xs, ws):\n"
                "            out.append((float(x), float(w) * float(sw)))\n"
                "    return out\n"
            ),
            "src/ecdf.py": (
                "from collections import defaultdict\n\n"
                "def build_ecdf(pairs: list[tuple[float, float]]) -> list[tuple[float, float]]:\n"
                "    if not pairs:\n"
                "        return []\n"
                "    tot = sum(w for _, w in pairs)\n"
                "    if tot <= 0.0:\n"
                "        return []\n"
                "    acc: dict[float, float] = defaultdict(float)\n"
                "    for x, w in pairs:\n"
                "        acc[x] += w / tot\n"
                "    cum = 0.0\n"
                "    cdf: list[tuple[float, float]] = []\n"
                "    for x in sorted(acc):\n"
                "        cum += acc[x]\n"
                "        cdf.append((x, cum))\n"
                "    return cdf\n"
            ),
        },
    },
]
