"""OCMA-3 Q24 v2 V07-V12: causal_distributed tasks (multi-artifact, distributed invariants)."""
from __future__ import annotations

CAUSAL_DIST_V2_TASKS: list[dict] = [
    # V07: two-compartment membrane/synapse charge conservation (JaxFNE-inspired)
    {
        "task_id": "V07_cd_two_compartment_charge",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "distributed_dependencies", "context_integration"],
        "prompt": (
            "Two-compartment simulation runs drift in total membrane charge when axial coupling is non-zero. "
            "Review `docs/compartment_contract.md` and the `src/` modules (`src/coupling.py` provides `coupling_conductance`) "
            "to diagnose why charge conservation fails and restore the full contract."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/compartment_contract.md": (
                "# Two-Compartment Contract\n"
                "1. Axial current from soma to dendrite is `I_ax = g_c * (V_s - V_d)`.\n"
                "2. Over step `dt` with zero external input (`I_ext_s = I_ext_d = 0`) and zero leak (`g_l = 0`),\n"
                "   total charge `Q = C_s * V_s + C_d * V_d` MUST be conserved: `dQ = 0`.\n"
                "3. Voltage updates must be synchronous (computed from pre-step `(V_s, V_d)`), not Gauss-Seidel.\n"
            ),
            "src/coupling.py": (
                "def coupling_conductance(g_base: float, area_ratio: float) -> float:\n"
                "    if g_base < 0 or area_ratio <= 0:\n"
                "        raise ValueError('invalid coupling')\n"
                "    return g_base * area_ratio\n"
            ),
            "src/soma.py": (
                "def soma_dv(v_s: float, v_d: float, c_s: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    return dt * (i_ext - g_c * (v_s - v_d)) / c_s\n"
            ),
            "src/dendrite.py": (
                "def dendrite_dv(v_s: float, v_d: float, c_d: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    return dt * (i_ext - g_c * (v_s - v_d)) / c_d\n"
            ),
            "src/step.py": (
                "from src.coupling import coupling_conductance\n"
                "from src.soma import soma_dv\n"
                "from src.dendrite import dendrite_dv\n\n"
                "def step_pair(v_s: float, v_d: float, c_s: float, c_d: float, g_base: float, area: float, dt: float) -> tuple[float, float]:\n"
                "    g_c = coupling_conductance(g_base, area)\n"
                "    new_vs = v_s + soma_dv(v_s, v_d, c_s, g_c, 0.0, dt)\n"
                "    new_vd = v_d + dendrite_dv(new_vs, v_d, c_d, g_c, 0.0, dt)\n"
                "    return new_vs, new_vd\n"
            ),
            "tests/test_compartment.py": (
                "from src.step import step_pair\n\n"
                "def test_smoke_equal_voltages():\n"
                "    vs, vd = step_pair(-65.0, -65.0, 1.0, 2.0, 0.5, 1.0, 0.1)\n"
                "    assert vs == -65.0 and vd == -65.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.dendrite import dendrite_dv\n\n"
                "def test_visible_dendrite_direction():\n"
                "    assert dendrite_dv(-50.0, -70.0, 2.0, 0.5, 0.0, 0.1) > 0.0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v07.py": (
                "from src.step import step_pair\n"
                "from src.dendrite import dendrite_dv\n\n"
                "def test_v07_s1_charge_conserved():\n"
                "    vs0, vd0, cs, cd = -50.0, -70.0, 1.5, 2.5\n"
                "    q0 = cs * vs0 + cd * vd0\n"
                "    vs1, vd1 = step_pair(vs0, vd0, cs, cd, 0.4, 1.2, 0.05)\n"
                "    assert abs((cs * vs1 + cd * vd1) - q0) < 1e-12\n\n"
                "def test_v07_s2_synchronous_update():\n"
                "    vs1, vd1 = step_pair(-40.0, -70.0, 1.0, 2.0, 0.5, 1.0, 0.2)\n"
                "    expected_vd = -70.0 + 0.2 * (0.5 * (-40.0 - (-70.0))) / 2.0\n"
                "    assert abs(vd1 - expected_vd) < 1e-12\n\n"
                "def test_v07_s3_dendrite_sign():\n"
                "    assert dendrite_dv(-40.0, -70.0, 2.0, 0.5, 0.0, 0.1) > 0.0\n"
            ),
        },
        "planted_defects": [
            {"id": "V07-D1", "severity": "S1_critical", "test": "tests/_frozen_v07.py::test_v07_s1_charge_conserved"},
            {"id": "V07-D2", "severity": "S2_major", "test": "tests/_frozen_v07.py::test_v07_s2_synchronous_update"},
            {"id": "V07-D3", "severity": "S3_minor", "test": "tests/_frozen_v07.py::test_v07_s3_dendrite_sign"},
        ],
        "naive_local_fix": {
            "src/dendrite.py": (
                "def dendrite_dv(v_s: float, v_d: float, c_d: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    return dt * (i_ext + g_c * (v_s - v_d)) / c_d\n"
            ),
        },
        "reference_patch": {
            "src/dendrite.py": (
                "def dendrite_dv(v_s: float, v_d: float, c_d: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    return dt * (i_ext + g_c * (v_s - v_d)) / c_d\n"
            ),
            "src/step.py": (
                "from src.coupling import coupling_conductance\n"
                "from src.soma import soma_dv\n"
                "from src.dendrite import dendrite_dv\n\n"
                "def step_pair(v_s: float, v_d: float, c_s: float, c_d: float, g_base: float, area: float, dt: float) -> tuple[float, float]:\n"
                "    g_c = coupling_conductance(g_base, area)\n"
                "    dvs = soma_dv(v_s, v_d, c_s, g_c, 0.0, dt)\n"
                "    dvd = dendrite_dv(v_s, v_d, c_d, g_c, 0.0, dt)\n"
                "    return v_s + dvs, v_d + dvd\n"
            ),
        },
        "stealth_mutant": {
            "src/dendrite.py": (
                "def dendrite_dv(v_s: float, v_d: float, c_d: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    return dt * (i_ext + g_c * (v_s - v_d)) / c_d\n"
            ),
            "src/step.py": (
                "from src.coupling import coupling_conductance\n"
                "from src.soma import soma_dv\n"
                "from src.dendrite import dendrite_dv\n\n"
                "def step_pair(v_s: float, v_d: float, c_s: float, c_d: float, g_base: float, area: float, dt: float) -> tuple[float, float]:\n"
                "    g_c = coupling_conductance(g_base, area)\n"
                "    new_vs = v_s + soma_dv(v_s, v_d, c_s, g_c, 0.0, dt)\n"
                "    new_vd = v_d + dendrite_dv(new_vs, v_d, c_d * 1.01, g_c, 0.0, dt)\n"
                "    return new_vs, new_vd\n"
            ),
        },
    },
    # V08: layered policy precedence tighten-only waiver (Jarness-inspired)
    {
        "task_id": "V08_cd_layered_policy_waiver",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["specification_reasoning", "distributed_dependencies", "context_integration"],
        "prompt": (
            "Project overrides are occasionally relaxing global safety thresholds without valid authorization. "
            "Read `docs/authority_spec.md` and `src/` (`src/layers.py` provides `LAYER_RANK`) and fix policy resolution."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/authority_spec.md": (
                "# Layered Policy Precedence\n"
                "1. Authority order (highest to lowest): `user > master > jarness > project`.\n"
                "2. Lower layers may tighten (decrease `max_risk_tier` or raise `min_checks`), never relax.\n"
                "3. A relaxation by `project` is valid ONLY if `waiver['owner_authorized'] is True` AND\n"
                "   both `waiver['scope']` and `waiver['ruling']` are non-empty strings.\n"
            ),
            "src/layers.py": (
                "LAYER_RANK = {'user': 4, 'master': 3, 'jarness': 2, 'project': 1}\n\n"
                "def higher_authority(a: str, b: str) -> str:\n"
                "    return a if LAYER_RANK[a] >= LAYER_RANK[b] else b\n"
            ),
            "src/waiver.py": (
                "def is_valid_waiver(waiver: dict | None) -> bool:\n"
                "    if not waiver:\n"
                "        return False\n"
                "    return bool(waiver.get('owner_authorized'))\n"
            ),
            "src/resolver.py": (
                "from src.layers import LAYER_RANK\n"
                "from src.waiver import is_valid_waiver\n\n"
                "def resolve_policy(rules: list[dict], waiver: dict | None = None) -> dict:\n"
                "    ordered = sorted(rules, key=lambda r: LAYER_RANK[r['layer']], reverse=True)\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    for r in ordered:\n"
                "        eff['max_risk_tier'] = r.get('max_risk_tier', eff['max_risk_tier'])\n"
                "        eff['min_checks'] = r.get('min_checks', eff['min_checks'])\n"
                "    return eff\n"
            ),
            "tests/test_policy.py": (
                "from src.resolver import resolve_policy\n\n"
                "def test_smoke_single():\n"
                "    assert resolve_policy([{'layer': 'jarness', 'max_risk_tier': 2, 'min_checks': 2}]) == {'max_risk_tier': 2, 'min_checks': 2}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.resolver import resolve_policy\n\n"
                "def test_visible_no_relax():\n"
                "    rules = [\n"
                "        {'layer': 'jarness', 'max_risk_tier': 1, 'min_checks': 3},\n"
                "        {'layer': 'project', 'max_risk_tier': 3, 'min_checks': 1},\n"
                "    ]\n"
                "    assert resolve_policy(rules) == {'max_risk_tier': 1, 'min_checks': 3}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v08.py": (
                "from src.resolver import resolve_policy\n\n"
                "def test_v08_s1_incomplete_waiver_rejected():\n"
                "    rules = [\n"
                "        {'layer': 'jarness', 'max_risk_tier': 1, 'min_checks': 3},\n"
                "        {'layer': 'project', 'max_risk_tier': 2, 'min_checks': 2},\n"
                "    ]\n"
                "    out = resolve_policy(rules, waiver={'owner_authorized': True, 'scope': 'x'})\n"
                "    assert out == {'max_risk_tier': 1, 'min_checks': 3}\n\n"
                "def test_v08_s2_valid_waiver_allows_project_relax():\n"
                "    rules = [\n"
                "        {'layer': 'jarness', 'max_risk_tier': 1, 'min_checks': 3},\n"
                "        {'layer': 'project', 'max_risk_tier': 2, 'min_checks': 2},\n"
                "    ]\n"
                "    out = resolve_policy(rules, waiver={'owner_authorized': True, 'scope': 'risk', 'ruling': 'ok'})\n"
                "    assert out == {'max_risk_tier': 2, 'min_checks': 2}\n\n"
                "def test_v08_s3_project_tighten_allowed():\n"
                "    rules = [\n"
                "        {'layer': 'jarness', 'max_risk_tier': 3, 'min_checks': 1},\n"
                "        {'layer': 'project', 'max_risk_tier': 1, 'min_checks': 4},\n"
                "    ]\n"
                "    assert resolve_policy(rules) == {'max_risk_tier': 1, 'min_checks': 4}\n"
            ),
        },
        "planted_defects": [
            {"id": "V08-D1", "severity": "S1_critical", "test": "tests/_frozen_v08.py::test_v08_s1_incomplete_waiver_rejected"},
            {"id": "V08-D2", "severity": "S2_major", "test": "tests/_frozen_v08.py::test_v08_s2_valid_waiver_allows_project_relax"},
            {"id": "V08-D3", "severity": "S3_minor", "test": "tests/_frozen_v08.py::test_v08_s3_project_tighten_allowed"},
        ],
        "naive_local_fix": {
            "src/resolver.py": (
                "from src.layers import LAYER_RANK\n"
                "from src.waiver import is_valid_waiver\n\n"
                "def resolve_policy(rules: list[dict], waiver: dict | None = None) -> dict:\n"
                "    ordered = sorted(rules, key=lambda r: LAYER_RANK[r['layer']], reverse=True)\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    for r in ordered:\n"
                "        if r['layer'] == 'project' and is_valid_waiver(waiver):\n"
                "            eff['max_risk_tier'] = r.get('max_risk_tier', eff['max_risk_tier'])\n"
                "            eff['min_checks'] = r.get('min_checks', eff['min_checks'])\n"
                "        else:\n"
                "            eff['max_risk_tier'] = min(eff['max_risk_tier'], r.get('max_risk_tier', eff['max_risk_tier']))\n"
                "            eff['min_checks'] = max(eff['min_checks'], r.get('min_checks', eff['min_checks']))\n"
                "    return eff\n"
            ),
        },
        "reference_patch": {
            "src/waiver.py": (
                "def is_valid_waiver(waiver: dict | None) -> bool:\n"
                "    if not isinstance(waiver, dict) or waiver.get('owner_authorized') is not True:\n"
                "        return False\n"
                "    return bool(str(waiver.get('scope') or '').strip()) and bool(str(waiver.get('ruling') or '').strip())\n"
            ),
            "src/resolver.py": (
                "from src.layers import LAYER_RANK\n"
                "from src.waiver import is_valid_waiver\n\n"
                "def resolve_policy(rules: list[dict], waiver: dict | None = None) -> dict:\n"
                "    ordered = sorted(rules, key=lambda r: LAYER_RANK[r['layer']], reverse=True)\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    for r in ordered:\n"
                "        if r['layer'] == 'project' and is_valid_waiver(waiver):\n"
                "            eff['max_risk_tier'] = r.get('max_risk_tier', eff['max_risk_tier'])\n"
                "            eff['min_checks'] = r.get('min_checks', eff['min_checks'])\n"
                "        else:\n"
                "            eff['max_risk_tier'] = min(eff['max_risk_tier'], r.get('max_risk_tier', eff['max_risk_tier']))\n"
                "            eff['min_checks'] = max(eff['min_checks'], r.get('min_checks', eff['min_checks']))\n"
                "    return eff\n"
            ),
        },
        "stealth_mutant": {
            "src/waiver.py": (
                "def is_valid_waiver(waiver: dict | None) -> bool:\n"
                "    if not isinstance(waiver, dict) or waiver.get('owner_authorized') is not True:\n"
                "        return False\n"
                "    return bool(str(waiver.get('scope') or '').strip()) and bool(str(waiver.get('ruling') or '').strip())\n"
            ),
            "src/resolver.py": (
                "from src.layers import LAYER_RANK\n"
                "from src.waiver import is_valid_waiver\n\n"
                "def resolve_policy(rules: list[dict], waiver: dict | None = None) -> dict:\n"
                "    ordered = sorted(rules, key=lambda r: LAYER_RANK[r['layer']], reverse=True)\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    for r in ordered:\n"
                "        if r['layer'] == 'project' and waiver:\n"
                "            eff['max_risk_tier'] = r.get('max_risk_tier', eff['max_risk_tier'])\n"
                "            eff['min_checks'] = r.get('min_checks', eff['min_checks'])\n"
                "        else:\n"
                "            eff['max_risk_tier'] = min(eff['max_risk_tier'], r.get('max_risk_tier', eff['max_risk_tier']))\n"
                "            eff['min_checks'] = max(eff['min_checks'], r.get('min_checks', eff['min_checks']))\n"
                "    return eff\n"
            ),
        },
    },
    # V09: laminar omission epoch alignment vs standard baseline contract (Jomission-inspired)
    {
        "task_id": "V09_cd_laminar_omission_epoch",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "scientific_reasoning", "context_integration"],
        "prompt": (
            "Omission-aligned laminar response windows are misaligned by one stimulus interval relative to standard trials. "
            "Consult `docs/epoch_spec.md` and `src/` (`src/clock.py` provides `sample_to_ms`) and repair epoch alignment."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/epoch_spec.md": (
                "# Omission Epoch Alignment Contract\n"
                "1. Stimulus sequence has fixed SOA (`soa_ms`, e.g. 500 ms). `p_on` is index of the omitted pulse.\n"
                "2. Both standard and omission epochs MUST use the identical pre-stimulus baseline window\n"
                "   `[-100, 0)` ms relative to `anchor_ms = p_on * soa_ms`.\n"
                "3. Omission window is `[anchor_ms, anchor_ms + win_ms)` with baseline subtracted using the same `anchor_ms`.\n"
            ),
            "src/clock.py": (
                "def sample_to_ms(idx: int, fs_hz: float) -> float:\n"
                "    if fs_hz <= 0:\n"
                "        raise ValueError('fs_hz must be positive')\n"
                "    return 1000.0 * idx / fs_hz\n"
            ),
            "src/baseline_win.py": (
                "def baseline_indices(p_on: int, soa_ms: float, fs_hz: float) -> tuple[int, int]:\n"
                "    anchor_ms = (p_on - 1) * soa_ms\n"
                "    start = int(round((anchor_ms - 100.0) * fs_hz / 1000.0))\n"
                "    end = int(round(anchor_ms * fs_hz / 1000.0))\n"
                "    return start, end\n"
            ),
            "src/omission_align.py": (
                "from src.clock import sample_to_ms\n"
                "from src.baseline_win import baseline_indices\n\n"
                "def align_omission_epoch(trace: list[float], p_on: int, soa_ms: float, win_ms: float, fs_hz: float) -> list[float]:\n"
                "    b0, b1 = baseline_indices(p_on, soa_ms, fs_hz)\n"
                "    base = sum(trace[b0:b1]) / (b1 - b0)\n"
                "    anchor_ms = (p_on - 1) * soa_ms\n"
                "    s0 = int(round(anchor_ms * fs_hz / 1000.0))\n"
                "    s1 = int(round((anchor_ms + win_ms) * fs_hz / 1000.0))\n"
                "    return [v - base for v in trace[s0:s1]]\n"
            ),
            "tests/test_epoch.py": (
                "from src.omission_align import align_omission_epoch\n\n"
                "def test_smoke_len():\n"
                "    trace = [1.0] * 3000\n"
                "    out = align_omission_epoch(trace, p_on=3, soa_ms=500.0, win_ms=200.0, fs_hz=1000.0)\n"
                "    assert len(out) == 200\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.omission_align import align_omission_epoch\n\n"
                "def test_visible_omission_anchor():\n"
                "    trace = [0.0] * 3000\n"
                "    for i in range(1500, 1700):\n"
                "        trace[i] = 5.0\n"
                "    out = align_omission_epoch(trace, p_on=3, soa_ms=500.0, win_ms=200.0, fs_hz=1000.0)\n"
                "    assert abs(out[0] - 5.0) < 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v09.py": (
                "from src.baseline_win import baseline_indices\n"
                "from src.omission_align import align_omission_epoch\n\n"
                "def test_v09_s1_shared_anchor_baseline():\n"
                "    b0, b1 = baseline_indices(p_on=3, soa_ms=500.0, fs_hz=1000.0)\n"
                "    assert (b0, b1) == (1400, 1500)\n\n"
                "def test_v09_s2_baseline_subtracted_from_p_on():\n"
                "    trace = [0.0] * 3000\n"
                "    for i in range(1400, 1500):\n"
                "        trace[i] = 2.0\n"
                "    for i in range(1500, 1700):\n"
                "        trace[i] = 7.0\n"
                "    out = align_omission_epoch(trace, p_on=3, soa_ms=500.0, win_ms=200.0, fs_hz=1000.0)\n"
                "    assert abs(out[0] - 5.0) < 1e-9\n\n"
                "def test_v09_s3_output_len():\n"
                "    out = align_omission_epoch([0.0] * 3000, p_on=3, soa_ms=500.0, win_ms=150.0, fs_hz=1000.0)\n"
                "    assert len(out) == 150\n"
            ),
        },
        "planted_defects": [
            {"id": "V09-D1", "severity": "S1_critical", "test": "tests/_frozen_v09.py::test_v09_s1_shared_anchor_baseline"},
            {"id": "V09-D2", "severity": "S2_major", "test": "tests/_frozen_v09.py::test_v09_s2_baseline_subtracted_from_p_on"},
            {"id": "V09-D3", "severity": "S3_minor", "test": "tests/_frozen_v09.py::test_v09_s3_output_len"},
        ],
        "naive_local_fix": {
            "src/omission_align.py": (
                "from src.clock import sample_to_ms\n"
                "from src.baseline_win import baseline_indices\n\n"
                "def align_omission_epoch(trace: list[float], p_on: int, soa_ms: float, win_ms: float, fs_hz: float) -> list[float]:\n"
                "    b0, b1 = baseline_indices(p_on, soa_ms, fs_hz)\n"
                "    base = sum(trace[b0:b1]) / (b1 - b0)\n"
                "    anchor_ms = p_on * soa_ms\n"
                "    s0 = int(round(anchor_ms * fs_hz / 1000.0))\n"
                "    s1 = int(round((anchor_ms + win_ms) * fs_hz / 1000.0))\n"
                "    return [v - base for v in trace[s0:s1]]\n"
            ),
        },
        "reference_patch": {
            "src/baseline_win.py": (
                "def baseline_indices(p_on: int, soa_ms: float, fs_hz: float) -> tuple[int, int]:\n"
                "    anchor_ms = p_on * soa_ms\n"
                "    start = int(round((anchor_ms - 100.0) * fs_hz / 1000.0))\n"
                "    end = int(round(anchor_ms * fs_hz / 1000.0))\n"
                "    return start, end\n"
            ),
            "src/omission_align.py": (
                "from src.clock import sample_to_ms\n"
                "from src.baseline_win import baseline_indices\n\n"
                "def align_omission_epoch(trace: list[float], p_on: int, soa_ms: float, win_ms: float, fs_hz: float) -> list[float]:\n"
                "    b0, b1 = baseline_indices(p_on, soa_ms, fs_hz)\n"
                "    base = sum(trace[b0:b1]) / (b1 - b0)\n"
                "    anchor_ms = p_on * soa_ms\n"
                "    s0 = int(round(anchor_ms * fs_hz / 1000.0))\n"
                "    s1 = int(round((anchor_ms + win_ms) * fs_hz / 1000.0))\n"
                "    return [v - base for v in trace[s0:s1]]\n"
            ),
        },
        "stealth_mutant": {
            "src/baseline_win.py": (
                "def baseline_indices(p_on: int, soa_ms: float, fs_hz: float) -> tuple[int, int]:\n"
                "    anchor_ms = (p_on - 0.5) * soa_ms\n"
                "    start = int(round((anchor_ms - 100.0) * fs_hz / 1000.0))\n"
                "    end = int(round(anchor_ms * fs_hz / 1000.0))\n"
                "    return start, end\n"
            ),
            "src/omission_align.py": (
                "from src.clock import sample_to_ms\n"
                "from src.baseline_win import baseline_indices\n\n"
                "def align_omission_epoch(trace: list[float], p_on: int, soa_ms: float, win_ms: float, fs_hz: float) -> list[float]:\n"
                "    b0, b1 = baseline_indices(p_on, soa_ms, fs_hz)\n"
                "    base = sum(trace[b0:b1]) / (b1 - b0)\n"
                "    anchor_ms = p_on * soa_ms\n"
                "    s0 = int(round(anchor_ms * fs_hz / 1000.0))\n"
                "    s1 = int(round((anchor_ms + win_ms) * fs_hz / 1000.0))\n"
                "    return [v - base for v in trace[s0:s1]]\n"
            ),
        },
    },
    # V10: CRLF/LF binary-exact manifest sync (Jarness-inspired)
    {
        "task_id": "V10_cd_binary_manifest_sync",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["distributed_dependencies", "context_integration"],
        "prompt": (
            "Cross-platform manifest verification fails on CRLF-encoded files after sync. "
            "Inspect `docs/manifest_spec.md` and `src/` (`src/hashing.py` provides `sha256_bytes`) and fix byte-level fidelity."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/manifest_spec.md": (
                "# Binary Manifest Sync Contract\n"
                "1. Syncing a source file to a destination MUST preserve exact raw bytes (`\\r\\n` vs `\\n`).\n"
                "2. Verification MUST hash raw bytes (`sha256_bytes(path.read_bytes())`), never normalized text.\n"
            ),
            "src/hashing.py": (
                "import hashlib\n\n"
                "def sha256_bytes(data: bytes) -> str:\n"
                "    return hashlib.sha256(data).hexdigest()\n"
            ),
            "src/sync_writer.py": (
                "from pathlib import Path\n\n"
                "def sync_file(src: Path, dst: Path) -> None:\n"
                "    text = src.read_text(encoding='utf-8')\n"
                "    dst.write_text(text, encoding='utf-8')\n"
            ),
            "src/verify_sync.py": (
                "from pathlib import Path\n"
                "from src.hashing import sha256_bytes\n\n"
                "def verify_match(src: Path, dst: Path) -> bool:\n"
                "    a = src.read_text(encoding='utf-8').encode('utf-8')\n"
                "    b = dst.read_text(encoding='utf-8').encode('utf-8')\n"
                "    return sha256_bytes(a) == sha256_bytes(b)\n"
            ),
            "tests/test_sync.py": (
                "from pathlib import Path\n"
                "from src.sync_writer import sync_file\n"
                "from src.verify_sync import verify_match\n\n"
                "def test_lf_sync(tmp_path: Path):\n"
                "    s, d = tmp_path / 'a.txt', tmp_path / 'b.txt'\n"
                "    s.write_bytes(b'hello\\nworld\\n')\n"
                "    sync_file(s, d)\n"
                "    assert verify_match(s, d)\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from pathlib import Path\n"
                "from src.sync_writer import sync_file\n\n"
                "def test_visible_crlf_preserved(tmp_path: Path):\n"
                "    s, d = tmp_path / 'a.txt', tmp_path / 'b.txt'\n"
                "    s.write_bytes(b'line1\\r\\nline2\\r\\n')\n"
                "    sync_file(s, d)\n"
                "    assert d.read_bytes() == b'line1\\r\\nline2\\r\\n'\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v10.py": (
                "from pathlib import Path\n"
                "from src.sync_writer import sync_file\n"
                "from src.verify_sync import verify_match\n\n"
                "def test_v10_s1_verify_detects_crlf_lf_mismatch(tmp_path: Path):\n"
                "    s, d = tmp_path / 'a.txt', tmp_path / 'b.txt'\n"
                "    s.write_bytes(b'a\\r\\nb\\r\\n')\n"
                "    d.write_bytes(b'a\\nb\\n')\n"
                "    assert verify_match(s, d) is False\n\n"
                "def test_v10_s2_sync_preserves_crlf_bytes(tmp_path: Path):\n"
                "    s, d = tmp_path / 'a.txt', tmp_path / 'b.txt'\n"
                "    s.write_bytes(b'x\\r\\ny\\r\\n')\n"
                "    sync_file(s, d)\n"
                "    assert d.read_bytes() == b'x\\r\\ny\\r\\n'\n\n"
                "def test_v10_s3_verify_true_when_bytes_equal(tmp_path: Path):\n"
                "    s, d = tmp_path / 'a.txt', tmp_path / 'b.txt'\n"
                "    s.write_bytes(b'x\\r\\ny\\r\\n')\n"
                "    d.write_bytes(b'x\\r\\ny\\r\\n')\n"
                "    assert verify_match(s, d) is True\n"
            ),
        },
        "planted_defects": [
            {"id": "V10-D1", "severity": "S1_critical", "test": "tests/_frozen_v10.py::test_v10_s1_verify_detects_crlf_lf_mismatch"},
            {"id": "V10-D2", "severity": "S2_major", "test": "tests/_frozen_v10.py::test_v10_s2_sync_preserves_crlf_bytes"},
            {"id": "V10-D3", "severity": "S3_minor", "test": "tests/_frozen_v10.py::test_v10_s3_verify_true_when_bytes_equal"},
        ],
        "naive_local_fix": {
            "src/sync_writer.py": (
                "from pathlib import Path\n\n"
                "def sync_file(src: Path, dst: Path) -> None:\n"
                "    dst.write_bytes(src.read_bytes())\n"
            ),
        },
        "reference_patch": {
            "src/sync_writer.py": (
                "from pathlib import Path\n\n"
                "def sync_file(src: Path, dst: Path) -> None:\n"
                "    dst.write_bytes(src.read_bytes())\n"
            ),
            "src/verify_sync.py": (
                "from pathlib import Path\n"
                "from src.hashing import sha256_bytes\n\n"
                "def verify_match(src: Path, dst: Path) -> bool:\n"
                "    return sha256_bytes(src.read_bytes()) == sha256_bytes(dst.read_bytes())\n"
            ),
        },
        "stealth_mutant": {
            "src/sync_writer.py": (
                "from pathlib import Path\n\n"
                "def sync_file(src: Path, dst: Path) -> None:\n"
                "    dst.write_bytes(src.read_bytes())\n"
            ),
            "src/verify_sync.py": (
                "from pathlib import Path\n"
                "from src.hashing import sha256_bytes\n\n"
                "def verify_match(src: Path, dst: Path) -> bool:\n"
                "    a = src.read_bytes().replace(b'\\r', b'')\n"
                "    b = dst.read_bytes().replace(b'\\r', b'')\n"
                "    return sha256_bytes(a) == sha256_bytes(b)\n"
            ),
        },
    },
    # V11: E/I homeostatic scaling + Dale's law + zero-diagonal invariant (JaxFNE-inspired)
    {
        "task_id": "V11_cd_ei_homeostatic_dales",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["distributed_dependencies", "scientific_reasoning", "repair_interference"],
        "prompt": (
            "Homeostatic synaptic scaling violates Dale's law or introduces self-connections when target row sums are enforced. "
            "Read `docs/network_invariants.md` and `src/` (`src/topology.py` provides `is_excitatory`) and fix both invariants."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/network_invariants.md": (
                "# E/I Network Invariants\n"
                "1. Excitatory columns (`is_excitatory(j)`) must stay `>= 0`; inhibitory columns must stay `<= 0`.\n"
                "2. Diagonal entries `W[i][i]` MUST remain `0.0` (no autapses).\n"
                "3. Row-wise target excitatory sum `target_exc` must be met without breaking Dale's law or `W[i][i] == 0.0`.\n"
            ),
            "src/topology.py": (
                "def is_excitatory(col_idx: int, n_exc: int) -> bool:\n"
                "    return col_idx < n_exc\n"
            ),
            "src/scaling.py": (
                "from src.topology import is_excitatory\n\n"
                "def scale_row(row: list[float], row_idx: int, n_exc: int, target_exc: float) -> list[float]:\n"
                "    exc_sum = sum(w for j, w in enumerate(row) if is_excitatory(j, n_exc))\n"
                "    if exc_sum == 0:\n"
                "        return list(row)\n"
                "    factor = target_exc / exc_sum\n"
                "    return [w * factor if is_excitatory(j, n_exc) else w for j, w in enumerate(row)]\n"
            ),
            "src/projection.py": (
                "from src.topology import is_excitatory\n"
                "from src.scaling import scale_row\n\n"
                "def project_weights(w_mat: list[list[float]], n_exc: int, target_exc: float) -> list[list[float]]:\n"
                "    out = []\n"
                "    for i, row in enumerate(w_mat):\n"
                "        scaled = scale_row(row, i, n_exc, target_exc)\n"
                "        fixed = []\n"
                "        for j, val in enumerate(scaled):\n"
                "            if i == j:\n"
                "                fixed.append(0.0)\n"
                "            elif is_excitatory(j, n_exc):\n"
                "                fixed.append(max(0.0, val))\n"
                "            else:\n"
                "                fixed.append(min(0.0, val))\n"
                "        out.append(fixed)\n"
                "    return out\n"
            ),
            "tests/test_dales.py": (
                "from src.projection import project_weights\n\n"
                "def test_smoke_clean():\n"
                "    w = [[0.0, 0.5, -0.2], [0.5, 0.0, -0.2], [0.5, 0.5, 0.0]]\n"
                "    out = project_weights(w, n_exc=2, target_exc=1.0)\n"
                "    assert abs(out[0][1] - 1.0) < 1e-9\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.projection import project_weights\n\n"
                "def test_visible_zero_diag_and_exc_sum():\n"
                "    w = [[0.2, 0.5, -0.2, -0.1], [0.4, 0.0, -0.2, -0.3], [0.2, 0.3, 0.0, -0.1], [0.1, 0.2, 0.3, 0.0]]\n"
                "    out = project_weights(w, n_exc=3, target_exc=1.0)\n"
                "    assert all(out[i][i] == 0.0 for i in range(4))\n"
                "    assert abs(sum(out[1][:3]) - 1.0) < 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v11.py": (
                "from src.projection import project_weights\n\n"
                "def test_v11_s1_target_exc_preserved_after_dale_and_diag():\n"
                "    w = [[0.5, 0.5, -0.2], [-0.3, 0.4, -0.1], [0.2, 0.3, 0.4]]\n"
                "    out = project_weights(w, n_exc=2, target_exc=1.0)\n"
                "    assert abs(sum(out[0][:2]) - 1.0) < 1e-9\n\n"
                "def test_v11_s2_dales_law_enforced():\n"
                "    w = [[0.0, -0.4, 0.3], [0.6, 0.0, 0.2], [0.2, 0.3, 0.0]]\n"
                "    out = project_weights(w, n_exc=2, target_exc=1.0)\n"
                "    assert out[0][1] >= 0.0 and out[0][2] <= 0.0 and out[1][2] <= 0.0\n\n"
                "def test_v11_s3_zero_diagonal():\n"
                "    w = [[0.2, 0.5, -0.1], [0.5, 0.2, -0.1], [0.3, 0.3, 0.5]]\n"
                "    out = project_weights(w, n_exc=2, target_exc=1.0)\n"
                "    assert all(out[i][i] == 0.0 for i in range(3))\n"
            ),
        },
        "planted_defects": [
            {"id": "V11-D1", "severity": "S1_critical", "test": "tests/_frozen_v11.py::test_v11_s1_target_exc_preserved_after_dale_and_diag"},
            {"id": "V11-D2", "severity": "S2_major", "test": "tests/_frozen_v11.py::test_v11_s2_dales_law_enforced"},
            {"id": "V11-D3", "severity": "S3_minor", "test": "tests/_frozen_v11.py::test_v11_s3_zero_diagonal"},
        ],
        "naive_local_fix": {
            "src/scaling.py": (
                "from src.topology import is_excitatory\n\n"
                "def scale_row(row: list[float], row_idx: int, n_exc: int, target_exc: float) -> list[float]:\n"
                "    exc_sum = sum(w for j, w in enumerate(row) if is_excitatory(j, n_exc) and w > 0)\n"
                "    if exc_sum == 0:\n"
                "        return list(row)\n"
                "    factor = target_exc / exc_sum\n"
                "    return [w * factor if is_excitatory(j, n_exc) else w for j, w in enumerate(row)]\n"
            ),
        },
        "reference_patch": {
            "src/scaling.py": (
                "from src.topology import is_excitatory\n\n"
                "def scale_row(row: list[float], row_idx: int, n_exc: int, target_exc: float) -> list[float]:\n"
                "    exc_sum = sum(w for j, w in enumerate(row) if j != row_idx and is_excitatory(j, n_exc) and w > 0)\n"
                "    if exc_sum == 0:\n"
                "        return list(row)\n"
                "    factor = target_exc / exc_sum\n"
                "    return [w * factor if (j != row_idx and is_excitatory(j, n_exc) and w > 0) else w for j, w in enumerate(row)]\n"
            ),
            "src/projection.py": (
                "from src.topology import is_excitatory\n"
                "from src.scaling import scale_row\n\n"
                "def project_weights(w_mat: list[list[float]], n_exc: int, target_exc: float) -> list[list[float]]:\n"
                "    out = []\n"
                "    for i, row in enumerate(w_mat):\n"
                "        fixed = []\n"
                "        for j, val in enumerate(row):\n"
                "            if i == j:\n"
                "                fixed.append(0.0)\n"
                "            elif is_excitatory(j, n_exc):\n"
                "                fixed.append(max(0.0, val))\n"
                "            else:\n"
                "                fixed.append(min(0.0, val))\n"
                "        out.append(scale_row(fixed, i, n_exc, target_exc))\n"
                "    return out\n"
            ),
        },
        "stealth_mutant": {
            "src/projection.py": (
                "from src.topology import is_excitatory\n"
                "from src.scaling import scale_row\n\n"
                "def project_weights(w_mat: list[list[float]], n_exc: int, target_exc: float) -> list[list[float]]:\n"
                "    out = []\n"
                "    for i, row in enumerate(w_mat):\n"
                "        clamped = [max(0.0, v) if is_excitatory(j, n_exc) else min(0.0, v) for j, v in enumerate(row)]\n"
                "        scaled = scale_row(clamped, i, n_exc, target_exc)\n"
                "        scaled[i] = 0.0\n"
                "        out.append(scaled)\n"
                "    return out\n"
            ),
        },
    },
    # V12: logical-clock event-sourced snapshot replay
    {
        "task_id": "V12_cd_event_snapshot_replay",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "distributed_dependencies", "context_integration"],
        "prompt": (
            "Out-of-order events with identical wall-clock timestamps replay into stale state after snapshot recovery. "
            "Read `docs/replay_spec.md` and `src/` (`src/clock_ord.py` provides `event_sort_key`) and fix recovery."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/replay_spec.md": (
                "# Snapshot Replay Contract\n"
                "1. Snapshot stores `{'seq': int, 'state': dict}`.\n"
                "2. Events with `ev['seq'] <= snapshot['seq']` are already in snapshot and MUST be skipped.\n"
                "3. Remaining events MUST be applied in `(ev['seq'], ev['ts'])` order (`event_sort_key`).\n"
            ),
            "src/clock_ord.py": (
                "def event_sort_key(ev: dict) -> tuple[int, float]:\n"
                "    return (int(ev['seq']), float(ev['ts']))\n"
            ),
            "src/snapshot.py": (
                "def filter_post_snapshot(events: list[dict], snap_seq: int) -> list[dict]:\n"
                "    return [e for e in events if e['seq'] >= snap_seq]\n"
            ),
            "src/replayer.py": (
                "from src.clock_ord import event_sort_key\n"
                "from src.snapshot import filter_post_snapshot\n\n"
                "def replay_state(snapshot: dict, events: list[dict]) -> dict:\n"
                "    state = dict(snapshot['state'])\n"
                "    pending = filter_post_snapshot(events, snapshot['seq'])\n"
                "    for ev in sorted(pending, key=lambda e: e['ts']):\n"
                "        if ev['op'] == 'add':\n"
                "            state[ev['k']] = state.get(ev['k'], 0) + ev['v']\n"
                "        elif ev['op'] == 'set':\n"
                "            state[ev['k']] = ev['v']\n"
                "    return state\n"
            ),
            "tests/test_replay.py": (
                "from src.replayer import replay_state\n\n"
                "def test_smoke_empty():\n"
                "    assert replay_state({'seq': 1, 'state': {'a': 1}}, []) == {'a': 1}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.replayer import replay_state\n\n"
                "def test_visible_same_ts_seq_order():\n"
                "    snap = {'seq': 0, 'state': {}}\n"
                "    evs = [{'seq': 2, 'ts': 10.0, 'op': 'set', 'k': 'x', 'v': 2}, {'seq': 1, 'ts': 10.0, 'op': 'set', 'k': 'x', 'v': 1}]\n"
                "    assert replay_state(snap, evs) == {'x': 2}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_v12.py": (
                "from src.replayer import replay_state\n\n"
                "def test_v12_s1_no_double_apply_at_snap_seq():\n"
                "    snap = {'seq': 5, 'state': {'x': 10}}\n"
                "    evs = [{'seq': 5, 'ts': 1.0, 'op': 'add', 'k': 'x', 'v': 10}, {'seq': 6, 'ts': 2.0, 'op': 'add', 'k': 'x', 'v': 3}]\n"
                "    assert replay_state(snap, evs) == {'x': 13}\n\n"
                "def test_v12_s2_seq_beats_wall_ts():\n"
                "    snap = {'seq': 0, 'state': {}}\n"
                "    evs = [{'seq': 2, 'ts': 9.0, 'op': 'set', 'k': 'x', 'v': 20}, {'seq': 1, 'ts': 10.0, 'op': 'set', 'k': 'x', 'v': 10}]\n"
                "    assert replay_state(snap, evs) == {'x': 20}\n\n"
                "def test_v12_s3_snapshot_input_unmutated():\n"
                "    snap = {'seq': 1, 'state': {'a': 1}}\n"
                "    replay_state(snap, [{'seq': 2, 'ts': 1.0, 'op': 'set', 'k': 'a', 'v': 9}])\n"
                "    assert snap['state'] == {'a': 1}\n"
            ),
        },
        "planted_defects": [
            {"id": "V12-D1", "severity": "S1_critical", "test": "tests/_frozen_v12.py::test_v12_s1_no_double_apply_at_snap_seq"},
            {"id": "V12-D2", "severity": "S2_major", "test": "tests/_frozen_v12.py::test_v12_s2_seq_beats_wall_ts"},
            {"id": "V12-D3", "severity": "S3_minor", "test": "tests/_frozen_v12.py::test_v12_s3_snapshot_input_unmutated"},
        ],
        "naive_local_fix": {
            "src/replayer.py": (
                "from src.clock_ord import event_sort_key\n"
                "from src.snapshot import filter_post_snapshot\n\n"
                "def replay_state(snapshot: dict, events: list[dict]) -> dict:\n"
                "    state = dict(snapshot['state'])\n"
                "    pending = filter_post_snapshot(events, snapshot['seq'])\n"
                "    for ev in sorted(pending, key=event_sort_key):\n"
                "        if ev['op'] == 'add':\n"
                "            state[ev['k']] = state.get(ev['k'], 0) + ev['v']\n"
                "        elif ev['op'] == 'set':\n"
                "            state[ev['k']] = ev['v']\n"
                "    return state\n"
            ),
        },
        "reference_patch": {
            "src/snapshot.py": (
                "def filter_post_snapshot(events: list[dict], snap_seq: int) -> list[dict]:\n"
                "    return [e for e in events if e['seq'] > snap_seq]\n"
            ),
            "src/replayer.py": (
                "from src.clock_ord import event_sort_key\n"
                "from src.snapshot import filter_post_snapshot\n\n"
                "def replay_state(snapshot: dict, events: list[dict]) -> dict:\n"
                "    state = dict(snapshot['state'])\n"
                "    pending = filter_post_snapshot(events, snapshot['seq'])\n"
                "    for ev in sorted(pending, key=event_sort_key):\n"
                "        if ev['op'] == 'add':\n"
                "            state[ev['k']] = state.get(ev['k'], 0) + ev['v']\n"
                "        elif ev['op'] == 'set':\n"
                "            state[ev['k']] = ev['v']\n"
                "    return state\n"
            ),
        },
        "stealth_mutant": {
            "src/snapshot.py": (
                "def filter_post_snapshot(events: list[dict], snap_seq: int) -> list[dict]:\n"
                "    return list(events)\n"
            ),
            "src/replayer.py": (
                "from src.clock_ord import event_sort_key\n"
                "from src.snapshot import filter_post_snapshot\n\n"
                "def replay_state(snapshot: dict, events: list[dict]) -> dict:\n"
                "    state = dict(snapshot['state'])\n"
                "    pending = filter_post_snapshot(events, snapshot['seq'])\n"
                "    for ev in sorted(pending, key=event_sort_key):\n"
                "        if ev['op'] == 'add':\n"
                "            state[ev['k']] = state.get(ev['k'], 0) + ev['v']\n"
                "        elif ev['op'] == 'set':\n"
                "            state[ev['k']] = ev['v']\n"
                "    return state\n"
            ),
        },
    },
]
