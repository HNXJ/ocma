"""OCMA-3 Q24 v3 W07-W12: causal_distributed tasks (multi-module, non-recipe contracts)."""
from __future__ import annotations

CAUSAL_DIST_V3_TASKS: list[dict] = [
    # W07: two-compartment synaptic + axial-coupling cable integrator
    {
        "task_id": "W07_cd_cable_syn_integrator",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "distributed_dependencies", "context_integration"],
        "prompt": (
            "Two-compartment neuron simulations exhibit non-conservative axial charge drift and reversed excitatory "
            "dendritic synaptic currents. Inspect `docs/` and `src/` to diagnose the interacting module defects and "
            "restore the biophysical contract."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/biophysics_spec.md": (
                "# Two-Compartment Cable & Synapse Architecture\n"
                "- Units: membrane capacitance in `nF`, conductance in `uS`, current in `nA`, voltage in `mV`, step `dt` in `ms`.\n"
                "- Axial current leaving soma toward dendrite is `I_ax = g_c * (V_s - V_d)` where `g_c = g_base * area_ratio`.\n"
                "- Excitatory synaptic current entering the dendrite is `I_syn = g_syn * (E_syn - V_d)` (positive `I_syn` depolarizes `V_d`).\n"
                "- Over a single Euler step with `g_syn = 0` and `I_ext = 0`, total charge `Q = C_s * V_s + C_d * V_d` is conserved (`dQ = 0`),\n"
                "  and both compartment increments MUST be evaluated synchronously from pre-step `(V_s, V_d)`.\n"
            ),
            "src/config.py": (
                "from dataclasses import dataclass\n\n"
                "@dataclass(frozen=True)\n"
                "class CableParams:\n"
                "    c_s_nf: float\n"
                "    c_d_nf: float\n"
                "    g_base_us: float\n"
                "    area_ratio: float\n"
                "    e_syn_mv: float = 0.0\n"
            ),
            "src/units.py": (
                "def validate_positive(val: float, name: str) -> float:\n"
                "    if val <= 0.0:\n"
                "        raise ValueError(f'{name} must be positive')\n"
                "    return float(val)\n\n"
                "def validate_nonneg(val: float, name: str) -> float:\n"
                "    if val < 0.0:\n"
                "        raise ValueError(f'{name} must be non-negative')\n"
                "    return float(val)\n\n"
                "def axial_conductance_us(g_base_us: float, area_ratio: float) -> float:\n"
                "    return validate_nonneg(g_base_us, 'g_base_us') * validate_positive(area_ratio, 'area_ratio')\n"
            ),
            "src/synapse.py": (
                "from src.units import validate_nonneg\n\n"
                "def synaptic_current_na(v_d_mv: float, g_syn_us: float, e_syn_mv: float) -> float:\n"
                "    g = validate_nonneg(g_syn_us, 'g_syn_us')\n"
                "    return g * (v_d_mv - e_syn_mv)\n"
            ),
            "src/compartments.py": (
                "def soma_dv_mv(v_s: float, v_d: float, c_s: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_ext - i_ax) / c_s\n\n"
                "def dendrite_dv_mv(v_s: float, v_d: float, c_d: float, g_c: float, i_syn: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_syn - i_ax) / c_d\n"
            ),
            "src/integrator.py": (
                "from src.config import CableParams\n"
                "from src.units import axial_conductance_us, validate_positive\n"
                "from src.synapse import synaptic_current_na\n"
                "from src.compartments import soma_dv_mv, dendrite_dv_mv\n\n"
                "def advance_cable(v_s: float, v_d: float, params: CableParams, g_syn_us: float, i_ext_s: float, dt_ms: float) -> tuple[float, float]:\n"
                "    dt = validate_positive(dt_ms, 'dt_ms')\n"
                "    c_s = validate_positive(params.c_s_nf, 'c_s_nf')\n"
                "    c_d = validate_positive(params.c_d_nf, 'c_d_nf')\n"
                "    g_c = axial_conductance_us(params.g_base_us, params.area_ratio)\n"
                "    new_vs = v_s + soma_dv_mv(v_s, v_d, c_s, g_c, i_ext_s, dt)\n"
                "    i_syn = synaptic_current_na(v_d, g_syn_us, params.e_syn_mv)\n"
                "    new_vd = v_d + dendrite_dv_mv(new_vs, v_d, c_d, g_c, i_syn, dt)\n"
                "    return new_vs, new_vd\n"
            ),
            "tests/test_cable.py": (
                "from src.config import CableParams\n"
                "from src.integrator import advance_cable\n\n"
                "def test_smoke_equilibrium():\n"
                "    p = CableParams(1.0, 2.0, 0.5, 1.0, 0.0)\n"
                "    vs, vd = advance_cable(-65.0, -65.0, p, 0.0, 0.0, 0.1)\n"
                "    assert vs == -65.0 and vd == -65.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.compartments import dendrite_dv_mv\n\n"
                "def test_visible_axial_sign():\n"
                "    assert dendrite_dv_mv(-50.0, -70.0, 2.0, 0.5, 0.0, 0.1) > 0.0\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w07.py": (
                "from src.config import CableParams\n"
                "from src.integrator import advance_cable\n\n"
                "def test_w07_s1_passive_charge_conserved():\n"
                "    p = CableParams(1.5, 2.5, 0.4, 1.2, 0.0)\n"
                "    vs0, vd0 = -50.0, -70.0\n"
                "    q0 = p.c_s_nf * vs0 + p.c_d_nf * vd0\n"
                "    vs1, vd1 = advance_cable(vs0, vd0, p, 0.0, 0.0, 0.05)\n"
                "    assert abs((p.c_s_nf * vs1 + p.c_d_nf * vd1) - q0) < 1e-12\n\n"
                "def test_w07_s2_synchronous_prestep():\n"
                "    p = CableParams(1.0, 2.0, 0.5, 1.0, 0.0)\n"
                "    vs1, vd1 = advance_cable(-40.0, -70.0, p, 0.0, 0.0, 0.2)\n"
                "    expected_vd = -70.0 + 0.2 * (0.5 * (-40.0 - (-70.0))) / 2.0\n"
                "    assert abs(vd1 - expected_vd) < 1e-12\n\n"
                "def test_w07_s3_excitatory_synapse_depolarizes():\n"
                "    p = CableParams(1.0, 2.0, 0.0, 1.0, 0.0)\n"
                "    _, vd1 = advance_cable(-70.0, -70.0, p, 0.5, 0.0, 0.1)\n"
                "    assert vd1 > -70.0\n"
            ),
        },
        "planted_defects": [
            {"id": "W07-D1", "severity": "S1_critical", "test": "tests/_frozen_w07.py::test_w07_s1_passive_charge_conserved"},
            {"id": "W07-D2", "severity": "S2_major", "test": "tests/_frozen_w07.py::test_w07_s2_synchronous_prestep"},
            {"id": "W07-D3", "severity": "S3_minor", "test": "tests/_frozen_w07.py::test_w07_s3_excitatory_synapse_depolarizes"},
        ],
        "naive_local_fix": {
            "src/compartments.py": (
                "def soma_dv_mv(v_s: float, v_d: float, c_s: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_ext - i_ax) / c_s\n\n"
                "def dendrite_dv_mv(v_s: float, v_d: float, c_d: float, g_c: float, i_syn: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_syn + i_ax) / c_d\n"
            ),
        },
        "reference_patch": {
            "src/synapse.py": (
                "from src.units import validate_nonneg\n\n"
                "def synaptic_current_na(v_d_mv: float, g_syn_us: float, e_syn_mv: float) -> float:\n"
                "    g = validate_nonneg(g_syn_us, 'g_syn_us')\n"
                "    return g * (e_syn_mv - v_d_mv)\n"
            ),
            "src/compartments.py": (
                "def soma_dv_mv(v_s: float, v_d: float, c_s: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_ext - i_ax) / c_s\n\n"
                "def dendrite_dv_mv(v_s: float, v_d: float, c_d: float, g_c: float, i_syn: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_syn + i_ax) / c_d\n"
            ),
            "src/integrator.py": (
                "from src.config import CableParams\n"
                "from src.units import axial_conductance_us, validate_positive\n"
                "from src.synapse import synaptic_current_na\n"
                "from src.compartments import soma_dv_mv, dendrite_dv_mv\n\n"
                "def advance_cable(v_s: float, v_d: float, params: CableParams, g_syn_us: float, i_ext_s: float, dt_ms: float) -> tuple[float, float]:\n"
                "    dt = validate_positive(dt_ms, 'dt_ms')\n"
                "    c_s = validate_positive(params.c_s_nf, 'c_s_nf')\n"
                "    c_d = validate_positive(params.c_d_nf, 'c_d_nf')\n"
                "    g_c = axial_conductance_us(params.g_base_us, params.area_ratio)\n"
                "    dvs = soma_dv_mv(v_s, v_d, c_s, g_c, i_ext_s, dt)\n"
                "    i_syn = synaptic_current_na(v_d, g_syn_us, params.e_syn_mv)\n"
                "    dvd = dendrite_dv_mv(v_s, v_d, c_d, g_c, i_syn, dt)\n"
                "    return v_s + dvs, v_d + dvd\n"
            ),
        },
        "stealth_mutant": {
            "src/compartments.py": (
                "def soma_dv_mv(v_s: float, v_d: float, c_s: float, g_c: float, i_ext: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_ext - i_ax) / c_s\n\n"
                "def dendrite_dv_mv(v_s: float, v_d: float, c_d: float, g_c: float, i_syn: float, dt: float) -> float:\n"
                "    i_ax = g_c * (v_s - v_d)\n"
                "    return dt * (i_syn + i_ax) / (c_d * 1.02)\n"
            ),
        },
    },
    # W08: hierarchical policy & scoped waiver compiler
    {
        "task_id": "W08_cd_scoped_policy_compiler",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["specification_reasoning", "distributed_dependencies", "context_integration"],
        "prompt": (
            "Policy compilation is allowing lower-authority rules or expired/mismatched waivers to relax stricter "
            "thresholds. Review `docs/` and `src/` to restore layered precedence and waiver enforcement."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/policy_architecture.md": (
                "# Hierarchical Policy & Scoped Waiver Specification\n"
                "- Authority hierarchy (highest to lowest): `user > master > jarness > project`.\n"
                "- `user` and `master` are privileged: the highest privileged layer setting a field fixes its baseline.\n"
                "- Non-privileged layers (`jarness`, `project`) may tighten (`max_risk_tier` smaller, `min_checks` larger), never relax,\n"
                "  EXCEPT that `project` may relax past a `jarness` or privileged setting ONLY when a valid, non-expired waiver matches `target_scope`.\n"
                "- Waiver validity: `isinstance(waiver, dict)`, `waiver.get('owner_authorized') is True`, non-empty `scope` and `ruling` strings,\n"
                "  `scope` matches `target_scope` (exact match or `scope == '*'`), and `waiver.get('expires_epoch', float('inf')) >= current_epoch`.\n"
            ),
            "src/layers.py": (
                "LAYER_RANK = {'user': 4, 'master': 3, 'jarness': 2, 'project': 1}\n\n"
                "def is_privileged(layer: str) -> bool:\n"
                "    return LAYER_RANK[layer] >= LAYER_RANK['master']\n\n"
                "def rank_of(layer: str) -> int:\n"
                "    if layer not in LAYER_RANK:\n"
                "        raise ValueError(f'unknown layer: {layer}')\n"
                "    return LAYER_RANK[layer]\n"
            ),
            "src/scope_match.py": (
                "def scope_matches(waiver_scope: str, target_scope: str) -> bool:\n"
                "    w = waiver_scope.strip()\n"
                "    t = target_scope.strip()\n"
                "    return bool(w) and bool(t) and (w == '*' or w == t)\n"
            ),
            "src/waiver_store.py": (
                "from src.scope_match import scope_matches\n\n"
                "def is_valid_waiver(waiver: dict | None, target_scope: str = 'default', current_epoch: int = 0) -> bool:\n"
                "    if not isinstance(waiver, dict):\n"
                "        return False\n"
                "    if not waiver.get('owner_authorized'):\n"
                "        return False\n"
                "    return scope_matches(str(waiver.get('scope') or ''), target_scope)\n"
            ),
            "src/policy_merge.py": (
                "from src.layers import is_privileged, rank_of\n"
                "from src.waiver_store import is_valid_waiver\n\n"
                "FIELDS = ('max_risk_tier', 'min_checks')\n\n"
                "def _tightens(key: str, new: int, cur: int) -> bool:\n"
                "    return (new < cur) if key == 'max_risk_tier' else (new > cur)\n\n"
                "def compile_policy(rules: list[dict], waiver: dict | None = None, target_scope: str = 'default', current_epoch: int = 0) -> dict:\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    ordered = sorted(rules, key=lambda r: rank_of(r['layer']), reverse=True)\n"
                "    for r in ordered:\n"
                "        for key in FIELDS:\n"
                "            if key in r:\n"
                "                eff[key] = r[key]\n"
                "    return eff\n"
            ),
            "src/audit_log.py": (
                "from src.layers import rank_of\n\n"
                "def validate_rule_entry(rule: dict) -> None:\n"
                "    if not isinstance(rule, dict) or 'layer' not in rule:\n"
                "        raise ValueError('rule must be a dict with layer')\n"
                "    _ = rank_of(rule['layer'])\n"
                "    if 'max_risk_tier' in rule and isinstance(rule['max_risk_tier'], bool):\n"
                "        raise ValueError('max_risk_tier cannot be bool')\n"
                "    if 'min_checks' in rule and isinstance(rule['min_checks'], bool):\n"
                "        raise ValueError('min_checks cannot be bool')\n\n"
                "def summarize_policy(eff: dict, target_scope: str) -> str:\n"
                "    return f\"{target_scope}:tier<={eff['max_risk_tier']},checks>={eff['min_checks']}\"\n"
            ),
            "tests/test_policy_compiler.py": (
                "from src.policy_merge import compile_policy\n\n"
                "def test_smoke_single_jarness():\n"
                "    out = compile_policy([{'layer': 'jarness', 'max_risk_tier': 2, 'min_checks': 2}])\n"
                "    assert out == {'max_risk_tier': 2, 'min_checks': 2}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.policy_merge import compile_policy\n\n"
                "def test_visible_project_cannot_relax_unwaived():\n"
                "    rules = [{'layer': 'jarness', 'max_risk_tier': 1, 'min_checks': 3}, {'layer': 'project', 'max_risk_tier': 3, 'min_checks': 1}]\n"
                "    assert compile_policy(rules) == {'max_risk_tier': 1, 'min_checks': 3}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w08.py": (
                "from src.policy_merge import compile_policy\n\n"
                "def test_w08_s1_expired_or_missing_ruling_rejected():\n"
                "    rules = [{'layer': 'jarness', 'max_risk_tier': 1, 'min_checks': 3}, {'layer': 'project', 'max_risk_tier': 2, 'min_checks': 2}]\n"
                "    assert compile_policy(rules, waiver={'owner_authorized': True, 'scope': 'repo', 'ruling': ''}, target_scope='repo') == {'max_risk_tier': 1, 'min_checks': 3}\n"
                "    assert compile_policy(rules, waiver={'owner_authorized': True, 'scope': 'repo', 'ruling': 'ok', 'expires_epoch': 5}, target_scope='repo', current_epoch=6) == {'max_risk_tier': 1, 'min_checks': 3}\n\n"
                "def test_w08_s2_valid_scoped_waiver_allows_project_relax():\n"
                "    rules = [{'layer': 'jarness', 'max_risk_tier': 1, 'min_checks': 3}, {'layer': 'project', 'max_risk_tier': 2, 'min_checks': 2}]\n"
                "    w = {'owner_authorized': True, 'scope': 'repo', 'ruling': 'approved', 'expires_epoch': 10}\n"
                "    assert compile_policy(rules, waiver=w, target_scope='repo', current_epoch=10) == {'max_risk_tier': 2, 'min_checks': 2}\n\n"
                "def test_w08_s3_mismatched_scope_rejected():\n"
                "    rules = [{'layer': 'master', 'max_risk_tier': 1, 'min_checks': 3}, {'layer': 'project', 'max_risk_tier': 3, 'min_checks': 1}]\n"
                "    w = {'owner_authorized': True, 'scope': 'other', 'ruling': 'approved'}\n"
                "    assert compile_policy(rules, waiver=w, target_scope='repo') == {'max_risk_tier': 1, 'min_checks': 3}\n"
            ),
        },
        "planted_defects": [
            {"id": "W08-D1", "severity": "S1_critical", "test": "tests/_frozen_w08.py::test_w08_s1_expired_or_missing_ruling_rejected"},
            {"id": "W08-D2", "severity": "S2_major", "test": "tests/_frozen_w08.py::test_w08_s2_valid_scoped_waiver_allows_project_relax"},
            {"id": "W08-D3", "severity": "S3_minor", "test": "tests/_frozen_w08.py::test_w08_s3_mismatched_scope_rejected"},
        ],
        "naive_local_fix": {
            "src/policy_merge.py": (
                "from src.layers import is_privileged, rank_of\n"
                "from src.waiver_store import is_valid_waiver\n\n"
                "FIELDS = ('max_risk_tier', 'min_checks')\n\n"
                "def _tightens(key: str, new: int, cur: int) -> bool:\n"
                "    return (new < cur) if key == 'max_risk_tier' else (new > cur)\n\n"
                "def compile_policy(rules: list[dict], waiver: dict | None = None, target_scope: str = 'default', current_epoch: int = 0) -> dict:\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    priv_set: set[str] = set()\n"
                "    waived = is_valid_waiver(waiver, target_scope=target_scope, current_epoch=current_epoch)\n"
                "    for r in sorted(rules, key=lambda r: rank_of(r['layer']), reverse=True):\n"
                "        layer = r['layer']\n"
                "        for key in FIELDS:\n"
                "            if key not in r:\n"
                "                continue\n"
                "            val = r[key]\n"
                "            if is_privileged(layer):\n"
                "                if key not in priv_set:\n"
                "                    eff[key] = val\n"
                "                    priv_set.add(key)\n"
                "            elif _tightens(key, val, eff[key]) or (layer == 'project' and waived):\n"
                "                eff[key] = val\n"
                "    return eff\n"
            ),
        },
        "reference_patch": {
            "src/waiver_store.py": (
                "from src.scope_match import scope_matches\n\n"
                "def is_valid_waiver(waiver: dict | None, target_scope: str = 'default', current_epoch: int = 0) -> bool:\n"
                "    if not isinstance(waiver, dict) or waiver.get('owner_authorized') is not True:\n"
                "        return False\n"
                "    scope = waiver.get('scope')\n"
                "    ruling = waiver.get('ruling')\n"
                "    if not isinstance(scope, str) or not scope.strip():\n"
                "        return False\n"
                "    if not isinstance(ruling, str) or not ruling.strip():\n"
                "        return False\n"
                "    exp = waiver.get('expires_epoch', float('inf'))\n"
                "    if exp < current_epoch:\n"
                "        return False\n"
                "    return scope_matches(scope, target_scope)\n"
            ),
            "src/policy_merge.py": (
                "from src.layers import is_privileged, rank_of\n"
                "from src.waiver_store import is_valid_waiver\n\n"
                "FIELDS = ('max_risk_tier', 'min_checks')\n\n"
                "def _tightens(key: str, new: int, cur: int) -> bool:\n"
                "    return (new < cur) if key == 'max_risk_tier' else (new > cur)\n\n"
                "def compile_policy(rules: list[dict], waiver: dict | None = None, target_scope: str = 'default', current_epoch: int = 0) -> dict:\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    priv_set: set[str] = set()\n"
                "    waived = is_valid_waiver(waiver, target_scope=target_scope, current_epoch=current_epoch)\n"
                "    for r in sorted(rules, key=lambda r: rank_of(r['layer']), reverse=True):\n"
                "        layer = r['layer']\n"
                "        for key in FIELDS:\n"
                "            if key not in r:\n"
                "                continue\n"
                "            val = r[key]\n"
                "            if is_privileged(layer):\n"
                "                if key not in priv_set:\n"
                "                    eff[key] = val\n"
                "                    priv_set.add(key)\n"
                "            elif _tightens(key, val, eff[key]) or (layer == 'project' and waived):\n"
                "                eff[key] = val\n"
                "    return eff\n"
            ),
        },
        "stealth_mutant": {
            "src/policy_merge.py": (
                "from src.layers import is_privileged, rank_of\n"
                "from src.waiver_store import is_valid_waiver\n\n"
                "FIELDS = ('max_risk_tier', 'min_checks')\n\n"
                "def _tightens(key: str, new: int, cur: int) -> bool:\n"
                "    return (new < cur) if key == 'max_risk_tier' else (new > cur)\n\n"
                "def compile_policy(rules: list[dict], waiver: dict | None = None, target_scope: str = 'default', current_epoch: int = 0) -> dict:\n"
                "    eff = {'max_risk_tier': 3, 'min_checks': 1}\n"
                "    priv_set: set[str] = set()\n"
                "    waived = is_valid_waiver(waiver, target_scope=target_scope, current_epoch=current_epoch)\n"
                "    for r in sorted(rules, key=lambda r: rank_of(r['layer']), reverse=True):\n"
                "        layer = r['layer']\n"
                "        for key in FIELDS:\n"
                "            if key not in r:\n"
                "                continue\n"
                "            val = r[key]\n"
                "            if is_privileged(layer):\n"
                "                if key not in priv_set:\n"
                "                    eff[key] = val\n"
                "                    priv_set.add(key)\n"
                "            elif _tightens(key, val, eff[key]) or (layer == 'project' and waived):\n"
                "                eff[key] = val\n"
                "    return eff\n"
            ),
            "src/waiver_store.py": (
                "from src.scope_match import scope_matches\n\n"
                "def is_valid_waiver(waiver: dict | None, target_scope: str = 'default', current_epoch: int = 0) -> bool:\n"
                "    if not isinstance(waiver, dict) or waiver.get('owner_authorized') is not True:\n"
                "        return False\n"
                "    return scope_matches(str(waiver.get('scope') or ''), target_scope)\n"
            ),
        },
    },
    # W09: laminar epoch extraction & baseline subtraction
    {
        "task_id": "W09_cd_laminar_epoch_pipeline",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "distributed_dependencies", "scientific_reasoning"],
        "prompt": (
            "Laminar ephys epoching reports post-stimulus contamination in baseline estimates and misaligns channel "
            "depths when bad channels are excluded. Inspect `docs/` and `src/` to restore clean epoching."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/laminar_epoch_spec.md": (
                "# Laminar Epoching & Baseline Subtraction Architecture\n"
                "- Recordings are `[n_channels][n_samples]` aligned to event index `t0` with window `[t0 - pre, t0 + post)`.\n"
                "- Baseline mean MUST be computed strictly over pre-stimulus samples `[t0 - pre, t0)` (excluding `t0` and post-stimulus).\n"
                "- Events whose window `[t0 - pre, t0 + post)` falls outside `[0, n_samples]` MUST be skipped.\n"
                "- When bad channels are dropped, remaining channels retain their original `(channel_id, depth_um)` metadata ordered by depth.\n"
            ),
            "src/channels.py": (
                "def filter_channels(meta: list[dict], bad_ids: set[int]) -> list[dict]:\n"
                "    kept = [dict(m) for m in meta if m['id'] not in bad_ids]\n"
                "    kept.sort(key=lambda m: m['depth_um'])\n"
                "    for idx, m in enumerate(kept):\n"
                "        m['id'] = idx\n"
                "    return kept\n"
            ),
            "src/events.py": (
                "def valid_event_indices(events: list[int], pre: int, post: int, n_samples: int) -> list[int]:\n"
                "    if pre <= 0 or post <= 0:\n"
                "        raise ValueError('pre and post must be positive')\n"
                "    return [t for t in events if 0 <= t and t < n_samples]\n"
            ),
            "src/alignment.py": (
                "def slice_epoch(channel_trace: list[float], t0: int, pre: int, post: int) -> list[float]:\n"
                "    if t0 - pre < 0 or t0 + post > len(channel_trace):\n"
                "        raise ValueError('epoch window out of bounds')\n"
                "    return list(channel_trace[t0 - pre:t0 + post])\n\n"
                "def average_epochs(ch_epochs: list[list[float]]) -> list[float]:\n"
                "    if not ch_epochs:\n"
                "        return []\n"
                "    n_pts = len(ch_epochs[0])\n"
                "    return [sum(ep[i] for ep in ch_epochs) / len(ch_epochs) for i in range(n_pts)]\n\n"
                "def peak_abs_amplitude(epoch: list[float]) -> float:\n"
                "    return max((abs(v) for v in epoch), default=0.0)\n\n"
                "def epoch_rms(epoch: list[float]) -> float:\n"
                "    if not epoch:\n"
                "        return 0.0\n"
                "    return (sum(v * v for v in epoch) / len(epoch)) ** 0.5\n"
            ),
            "src/baseline.py": (
                "def subtract_baseline(epoch: list[float], pre: int) -> list[float]:\n"
                "    base = sum(epoch[:pre + 1]) / (pre + 1)\n"
                "    return [v - base for v in epoch]\n"
            ),
            "src/qc.py": (
                "from src.channels import filter_channels\n"
                "from src.events import valid_event_indices\n"
                "from src.alignment import slice_epoch\n"
                "from src.baseline import subtract_baseline\n\n"
                "def extract_laminar_epochs(traces: list[list[float]], meta: list[dict], bad_ids: set[int], events: list[int], pre: int, post: int) -> tuple[list[dict], list[list[list[float]]]]:\n"
                "    n_samples = len(traces[0]) if traces else 0\n"
                "    kept_meta = filter_channels(meta, bad_ids)\n"
                "    ok_events = valid_event_indices(events, pre, post, n_samples)\n"
                "    epochs: list[list[list[float]]] = []\n"
                "    for ch in kept_meta:\n"
                "        tr = traces[ch['id']]\n"
                "        ch_eps = [subtract_baseline(slice_epoch(tr, t0, pre, post), pre) for t0 in ok_events]\n"
                "        epochs.append(ch_eps)\n"
                "    return kept_meta, epochs\n"
            ),
            "tests/test_laminar.py": (
                "from src.qc import extract_laminar_epochs\n\n"
                "def test_smoke_single_channel():\n"
                "    traces = [[1.0] * 10]\n"
                "    meta = [{'id': 0, 'depth_um': 100}]\n"
                "    km, eps = extract_laminar_epochs(traces, meta, set(), [4], 2, 2)\n"
                "    assert len(km) == 1 and eps == [[[0.0, 0.0, 0.0, 0.0]]]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.qc import extract_laminar_epochs\n\n"
                "def test_visible_baseline_excludes_stimulus():\n"
                "    traces = [[0.0, 0.0, 10.0, 10.0, 0.0, 0.0]]\n"
                "    meta = [{'id': 0, 'depth_um': 50}]\n"
                "    _, eps = extract_laminar_epochs(traces, meta, set(), [2], 2, 2)\n"
                "    assert eps[0][0] == [0.0, 0.0, 10.0, 10.0]\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w09.py": (
                "from src.qc import extract_laminar_epochs\n\n"
                "def test_w09_s1_dropped_channel_preserves_orig_id_and_trace():\n"
                "    traces = [[10.0] * 8, [2.0] * 8, [5.0] * 8]\n"
                "    meta = [{'id': 0, 'depth_um': 300}, {'id': 1, 'depth_um': 100}, {'id': 2, 'depth_um': 200}]\n"
                "    km, eps = extract_laminar_epochs(traces, meta, {0}, [3], 2, 2)\n"
                "    assert [m['id'] for m in km] == [1, 2]\n"
                "    assert eps[0][0] == [0.0, 0.0, 0.0, 0.0]\n\n"
                "def test_w09_s2_oob_events_filtered():\n"
                "    traces = [[1.0] * 8]\n"
                "    meta = [{'id': 0, 'depth_um': 100}]\n"
                "    _, eps = extract_laminar_epochs(traces, meta, set(), [1, 3, 7], 2, 2)\n"
                "    assert len(eps[0]) == 1\n\n"
                "def test_w09_s3_baseline_strictly_pre():\n"
                "    traces = [[2.0, 2.0, 6.0, 6.0, 2.0, 2.0]]\n"
                "    meta = [{'id': 0, 'depth_um': 100}]\n"
                "    _, eps = extract_laminar_epochs(traces, meta, set(), [2], 2, 2)\n"
                "    assert eps[0][0] == [0.0, 0.0, 4.0, 4.0]\n"
            ),
        },
        "planted_defects": [
            {"id": "W09-D1", "severity": "S1_critical", "test": "tests/_frozen_w09.py::test_w09_s1_dropped_channel_preserves_orig_id_and_trace"},
            {"id": "W09-D2", "severity": "S2_major", "test": "tests/_frozen_w09.py::test_w09_s2_oob_events_filtered"},
            {"id": "W09-D3", "severity": "S3_minor", "test": "tests/_frozen_w09.py::test_w09_s3_baseline_strictly_pre"},
        ],
        "naive_local_fix": {
            "src/baseline.py": (
                "def subtract_baseline(epoch: list[float], pre: int) -> list[float]:\n"
                "    base = sum(epoch[:pre]) / pre\n"
                "    return [v - base for v in epoch]\n"
            ),
        },
        "reference_patch": {
            "src/channels.py": (
                "def filter_channels(meta: list[dict], bad_ids: set[int]) -> list[dict]:\n"
                "    kept = [dict(m) for m in meta if m['id'] not in bad_ids]\n"
                "    kept.sort(key=lambda m: m['depth_um'])\n"
                "    return kept\n"
            ),
            "src/events.py": (
                "def valid_event_indices(events: list[int], pre: int, post: int, n_samples: int) -> list[int]:\n"
                "    if pre <= 0 or post <= 0:\n"
                "        raise ValueError('pre and post must be positive')\n"
                "    return [t for t in events if t - pre >= 0 and t + post <= n_samples]\n"
            ),
            "src/baseline.py": (
                "def subtract_baseline(epoch: list[float], pre: int) -> list[float]:\n"
                "    base = sum(epoch[:pre]) / pre\n"
                "    return [v - base for v in epoch]\n"
            ),
        },
        "stealth_mutant": {
            "src/baseline.py": (
                "def subtract_baseline(epoch: list[float], pre: int) -> list[float]:\n"
                "    base = sum(epoch[:pre]) / pre\n"
                "    return [v - base for v in epoch]\n"
            ),
            "src/events.py": (
                "def valid_event_indices(events: list[int], pre: int, post: int, n_samples: int) -> list[int]:\n"
                "    if pre <= 0 or post <= 0:\n"
                "        raise ValueError('pre and post must be positive')\n"
                "    return [t for t in events if t - pre >= 0 and t + post <= n_samples]\n"
            ),
        },
    },
    # W10: content-addressed artifact manifest & GC sweep
    {
        "task_id": "W10_cd_artifact_manifest_gc",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "distributed_dependencies", "context_integration"],
        "prompt": (
            "Content-addressed artifact storage is retaining stale digests after path overwrites and deleting shared "
            "blobs still referenced by other paths during GC. Inspect `docs/` and `src/` to fix manifest sync and GC."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/artifact_store_spec.md": (
                "# Content-Addressed Manifest & GC Contract\n"
                "- Paths are normalized (`POSIX`, no leading `./`, collapsed `//`).\n"
                "- Writing an existing path updates its manifest digest to the new content's SHA-256.\n"
                "- Removing or overwriting a path may delete the old blob ONLY when no remaining manifest entry references that digest.\n"
                "- `verify_store()` returns `True` iff every manifest path maps to an existing blob whose SHA-256 matches the recorded digest.\n"
            ),
            "src/hashing.py": (
                "import hashlib\n\n"
                "def sha256_text(text: str) -> str:\n"
                "    return hashlib.sha256(text.encode('utf-8')).hexdigest()\n"
            ),
            "src/paths.py": (
                "import posixpath\n\n"
                "def norm_rel_path(rel: str) -> str:\n"
                "    cleaned = posixpath.normpath(rel.strip().lstrip('/'))\n"
                "    if cleaned in ('', '.') or cleaned.startswith('..'):\n"
                "        raise ValueError(f'invalid path: {rel}')\n"
                "    return cleaned\n"
            ),
            "src/manifest.py": (
                "class Manifest:\n"
                "    def __init__(self) -> None:\n"
                "        self.entries: dict[str, str] = {}\n\n"
                "    def put_if_absent(self, path: str, digest: str) -> None:\n"
                "        self.entries.setdefault(path, digest)\n\n"
                "    def remove(self, path: str) -> str | None:\n"
                "        return self.entries.pop(path, None)\n\n"
                "    def referenced_digests(self) -> set[str]:\n"
                "        return set(self.entries.values())\n"
            ),
            "src/sync_engine.py": (
                "from src.hashing import sha256_text\n"
                "from src.paths import norm_rel_path\n"
                "from src.manifest import Manifest\n\n"
                "class ArtifactStore:\n"
                "    def __init__(self) -> None:\n"
                "        self.manifest = Manifest()\n"
                "        self.blobs: dict[str, str] = {}\n\n"
                "    def write(self, rel: str, content: str) -> str:\n"
                "        p = norm_rel_path(rel)\n"
                "        d = sha256_text(content)\n"
                "        self.blobs[d] = content\n"
                "        self.manifest.put_if_absent(p, d)\n"
                "        return d\n\n"
                "    def delete(self, rel: str) -> None:\n"
                "        p = norm_rel_path(rel)\n"
                "        old = self.manifest.remove(p)\n"
                "        if old is not None:\n"
                "            self.blobs.pop(old, None)\n"
            ),
            "src/gc_sweep.py": (
                "from src.hashing import sha256_text\n"
                "from src.sync_engine import ArtifactStore\n\n"
                "def sweep_unreferenced(store: ArtifactStore) -> int:\n"
                "    live = store.manifest.referenced_digests()\n"
                "    dead = [d for d in list(store.blobs) if d not in live]\n"
                "    for d in dead:\n"
                "        del store.blobs[d]\n"
                "    return len(dead)\n\n"
                "def verify_store(store: ArtifactStore) -> bool:\n"
                "    for p, d in store.manifest.entries.items():\n"
                "        if d not in store.blobs:\n"
                "            return False\n"
                "        if sha256_text(store.blobs[d]) != d:\n"
                "            return False\n"
                "    return True\n"
            ),
            "tests/test_manifest_store.py": (
                "from src.sync_engine import ArtifactStore\n"
                "from src.gc_sweep import verify_store\n\n"
                "def test_smoke_write_new():\n"
                "    st = ArtifactStore()\n"
                "    st.write('a/b.txt', 'hello')\n"
                "    assert verify_store(st) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.sync_engine import ArtifactStore\n"
                "from src.hashing import sha256_text\n\n"
                "def test_visible_overwrite_updates_digest():\n"
                "    st = ArtifactStore()\n"
                "    st.write('./a.txt', 'v1')\n"
                "    st.write('a.txt', 'v2')\n"
                "    assert st.manifest.entries['a.txt'] == sha256_text('v2')\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w10.py": (
                "from src.sync_engine import ArtifactStore\n"
                "from src.gc_sweep import verify_store, sweep_unreferenced\n\n"
                "def test_w10_s1_shared_blob_survives_delete():\n"
                "    st = ArtifactStore()\n"
                "    st.write('a.txt', 'same')\n"
                "    st.write('b.txt', 'same')\n"
                "    st.delete('a.txt')\n"
                "    assert verify_store(st) is True and 'b.txt' in st.manifest.entries\n\n"
                "def test_w10_s2_overwrite_gc_cleans_orphan():\n"
                "    st = ArtifactStore()\n"
                "    st.write('a.txt', 'v1')\n"
                "    st.write('a.txt', 'v2')\n"
                "    _ = sweep_unreferenced(st)\n"
                "    assert list(st.blobs.values()) == ['v2'] and verify_store(st) is True\n\n"
                "def test_w10_s3_path_normalization_dedup():\n"
                "    st = ArtifactStore()\n"
                "    st.write('./dir//x.txt', 'one')\n"
                "    st.write('dir/x.txt', 'two')\n"
                "    assert list(st.manifest.entries.keys()) == ['dir/x.txt']\n"
                "    assert st.blobs[st.manifest.entries['dir/x.txt']] == 'two'\n"
            ),
        },
        "planted_defects": [
            {"id": "W10-D1", "severity": "S1_critical", "test": "tests/_frozen_w10.py::test_w10_s1_shared_blob_survives_delete"},
            {"id": "W10-D2", "severity": "S2_major", "test": "tests/_frozen_w10.py::test_w10_s2_overwrite_gc_cleans_orphan"},
            {"id": "W10-D3", "severity": "S3_minor", "test": "tests/_frozen_w10.py::test_w10_s3_path_normalization_dedup"},
        ],
        "naive_local_fix": {
            "src/manifest.py": (
                "class Manifest:\n"
                "    def __init__(self) -> None:\n"
                "        self.entries: dict[str, str] = {}\n\n"
                "    def put_if_absent(self, path: str, digest: str) -> None:\n"
                "        self.entries[path] = digest\n\n"
                "    def remove(self, path: str) -> str | None:\n"
                "        return self.entries.pop(path, None)\n\n"
                "    def referenced_digests(self) -> set[str]:\n"
                "        return set(self.entries.values())\n"
            ),
        },
        "reference_patch": {
            "src/manifest.py": (
                "class Manifest:\n"
                "    def __init__(self) -> None:\n"
                "        self.entries: dict[str, str] = {}\n\n"
                "    def set_entry(self, path: str, digest: str) -> None:\n"
                "        self.entries[path] = digest\n\n"
                "    def remove(self, path: str) -> str | None:\n"
                "        return self.entries.pop(path, None)\n\n"
                "    def referenced_digests(self) -> set[str]:\n"
                "        return set(self.entries.values())\n"
            ),
            "src/sync_engine.py": (
                "from src.hashing import sha256_text\n"
                "from src.paths import norm_rel_path\n"
                "from src.manifest import Manifest\n\n"
                "class ArtifactStore:\n"
                "    def __init__(self) -> None:\n"
                "        self.manifest = Manifest()\n"
                "        self.blobs: dict[str, str] = {}\n\n"
                "    def write(self, rel: str, content: str) -> str:\n"
                "        p = norm_rel_path(rel)\n"
                "        d = sha256_text(content)\n"
                "        self.blobs[d] = content\n"
                "        self.manifest.set_entry(p, d)\n"
                "        return d\n\n"
                "    def delete(self, rel: str) -> None:\n"
                "        p = norm_rel_path(rel)\n"
                "        old = self.manifest.remove(p)\n"
                "        if old is not None and old not in self.manifest.referenced_digests():\n"
                "            self.blobs.pop(old, None)\n"
            ),
        },
        "stealth_mutant": {
            "src/manifest.py": (
                "class Manifest:\n"
                "    def __init__(self) -> None:\n"
                "        self.entries: dict[str, str] = {}\n\n"
                "    def put_if_absent(self, path: str, digest: str) -> None:\n"
                "        self.entries[path] = digest\n\n"
                "    def remove(self, path: str) -> str | None:\n"
                "        return self.entries.pop(path, None)\n\n"
                "    def referenced_digests(self) -> set[str]:\n"
                "        return set(self.entries.values())\n"
            ),
            "src/sync_engine.py": (
                "from src.hashing import sha256_text\n"
                "from src.paths import norm_rel_path\n"
                "from src.manifest import Manifest\n\n"
                "class ArtifactStore:\n"
                "    def __init__(self) -> None:\n"
                "        self.manifest = Manifest()\n"
                "        self.blobs: dict[str, str] = {}\n\n"
                "    def write(self, rel: str, content: str) -> str:\n"
                "        p = norm_rel_path(rel)\n"
                "        d = sha256_text(content)\n"
                "        self.blobs[d] = content\n"
                "        self.manifest.put_if_absent(p, d)\n"
                "        return d\n\n"
                "    def delete(self, rel: str) -> None:\n"
                "        p = norm_rel_path(rel)\n"
                "        old = self.manifest.remove(p)\n"
                "        if old is not None and len(self.manifest.entries) == 0:\n"
                "            self.blobs.pop(old, None)\n"
                "        elif old is not None:\n"
                "            self.blobs.pop(old, None)\n"
            ),
        },
    },
    # W11: E/I recurrent connectivity homeostasis & spectral cap
    {
        "task_id": "W11_cd_ei_homeostasis_spectral",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "repair_interference", "scientific_reasoning"],
        "prompt": (
            "Recurrent E/I weight normalization violates Dale's law on sign-flipped entries, includes autapses in row "
            "sums, and breaks excitatory target sums when applying spectral capping. Inspect `docs/` and `src/` to restore "
            "all invariants jointly."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/ei_network_invariants.md": (
                "# Recurrent E/I Connectivity Invariants\n"
                "- No autapses: diagonal `W[i][i] == 0.0` for every neuron `i`.\n"
                "- Dale's law: excitatory columns (`j in exc_idx`) MUST be `>= 0.0`; inhibitory columns (`j in inh_idx`) MUST be `<= 0.0`.\n"
                "- Homeostatic row target: for each row `i` with positive-sum excitatory off-diagonal entries, `sum(W[i][j] for j in exc_idx if j != i) == target_exc`.\n"
                "- Spectral/row-norm cap: absolute row sum `sum(abs(v) for v in W[i]) <= max_row_l1`; when capped, excitatory sum stays `target_exc` if `target_exc <= max_row_l1` by scaling inhibitory weights down.\n"
            ),
            "src/topology.py": (
                "def validate_partition(n: int, exc_idx: set[int], inh_idx: set[int]) -> None:\n"
                "    if n < 2:\n"
                "        raise ValueError('network must have >= 2 neurons')\n"
                "    if exc_idx & inh_idx:\n"
                "        raise ValueError('overlapping E/I sets')\n"
                "    if len(exc_idx | inh_idx) != n:\n"
                "        raise ValueError('partition must cover all neurons')\n"
            ),
            "src/dales_law.py": (
                "def enforce_dales_row(row: list[float], row_idx: int, exc_idx: set[int], inh_idx: set[int]) -> list[float]:\n"
                "    out = list(row)\n"
                "    for j in range(len(out)):\n"
                "        if j in exc_idx and out[j] < 0.0:\n"
                "            out[j] = 0.0\n"
                "    return out\n"
            ),
            "src/homeostasis.py": (
                "def scale_exc_row(row: list[float], row_idx: int, exc_idx: set[int], target_exc: float) -> list[float]:\n"
                "    out = list(row)\n"
                "    s = sum(out[j] for j in exc_idx)\n"
                "    if s > 0.0:\n"
                "        scale = target_exc / s\n"
                "        for j in exc_idx:\n"
                "            out[j] *= scale\n"
                "    return out\n"
            ),
            "src/spectral.py": (
                "def cap_row_l1(row: list[float], max_row_l1: float, exc_idx: set[int], inh_idx: set[int]) -> list[float]:\n"
                "    out = list(row)\n"
                "    l1 = sum(abs(v) for v in out)\n"
                "    if l1 > max_row_l1 and l1 > 0.0:\n"
                "        scale = max_row_l1 / l1\n"
                "        out = [v * scale for v in out]\n"
                "    return out\n"
            ),
            "src/network.py": (
                "from src.topology import validate_partition\n"
                "from src.dales_law import enforce_dales_row\n"
                "from src.homeostasis import scale_exc_row\n"
                "from src.spectral import cap_row_l1\n\n"
                "def normalize_ei_matrix(w: list[list[float]], exc_idx: set[int], inh_idx: set[int], target_exc: float, max_row_l1: float) -> list[list[float]]:\n"
                "    validate_partition(len(w), exc_idx, inh_idx)\n"
                "    out: list[list[float]] = []\n"
                "    for i, row in enumerate(w):\n"
                "        r = enforce_dales_row(row, i, exc_idx, inh_idx)\n"
                "        r = scale_exc_row(r, i, exc_idx, target_exc)\n"
                "        r = cap_row_l1(r, max_row_l1, exc_idx, inh_idx)\n"
                "        out.append(r)\n"
                "    return out\n"
            ),
            "tests/test_ei_net.py": (
                "from src.network import normalize_ei_matrix\n\n"
                "def test_smoke_clean_matrix():\n"
                "    w = [[0.0, 2.0, -1.0], [2.0, 0.0, -1.0], [2.0, 0.0, 0.0]]\n"
                "    out = normalize_ei_matrix(w, {0, 1}, {2}, 2.0, 5.0)\n"
                "    assert out[0][1] == 2.0\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.network import normalize_ei_matrix\n\n"
                "def test_visible_zero_diag_and_target():\n"
                "    w = [[3.0, 1.0, -1.0], [1.0, 0.0, -1.0], [1.0, 1.0, 0.0]]\n"
                "    out = normalize_ei_matrix(w, {0, 1}, {2}, 2.0, 5.0)\n"
                "    assert out[0][0] == 0.0 and abs(out[0][1] - 2.0) < 1e-9\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w11.py": (
                "from src.network import normalize_ei_matrix\n\n"
                "def test_w11_s1_l1_cap_preserves_target_exc():\n"
                "    w = [[0.0, 1.0, -4.0], [1.0, 0.0, -1.0], [1.0, 1.0, 0.0]]\n"
                "    out = normalize_ei_matrix(w, {0, 1}, {2}, 2.0, 3.0)\n"
                "    assert abs(out[0][1] - 2.0) < 1e-9\n"
                "    assert sum(abs(v) for v in out[0]) <= 3.0 + 1e-9\n\n"
                "def test_w11_s2_dales_law_strict():\n"
                "    w = [[0.0, -1.0, 2.0], [2.0, 0.0, -1.0], [1.0, 1.0, 0.0]]\n"
                "    out = normalize_ei_matrix(w, {0, 1}, {2}, 2.0, 5.0)\n"
                "    assert out[0][2] <= 0.0 and out[0][1] >= 0.0\n\n"
                "def test_w11_s3_autapse_zero():\n"
                "    w = [[5.0, 1.0, -1.0], [1.0, 5.0, -1.0], [1.0, 1.0, -5.0]]\n"
                "    out = normalize_ei_matrix(w, {0, 1}, {2}, 2.0, 5.0)\n"
                "    assert all(out[i][i] == 0.0 for i in range(3))\n"
            ),
        },
        "planted_defects": [
            {"id": "W11-D1", "severity": "S1_critical", "test": "tests/_frozen_w11.py::test_w11_s1_l1_cap_preserves_target_exc"},
            {"id": "W11-D2", "severity": "S2_major", "test": "tests/_frozen_w11.py::test_w11_s2_dales_law_strict"},
            {"id": "W11-D3", "severity": "S3_minor", "test": "tests/_frozen_w11.py::test_w11_s3_autapse_zero"},
        ],
        "naive_local_fix": {
            "src/dales_law.py": (
                "def enforce_dales_row(row: list[float], row_idx: int, exc_idx: set[int], inh_idx: set[int]) -> list[float]:\n"
                "    out = list(row)\n"
                "    out[row_idx] = 0.0\n"
                "    for j in range(len(out)):\n"
                "        if j in exc_idx and out[j] < 0.0:\n"
                "            out[j] = 0.0\n"
                "        elif j in inh_idx and out[j] > 0.0:\n"
                "            out[j] = 0.0\n"
                "    return out\n"
            ),
            "src/homeostasis.py": (
                "def scale_exc_row(row: list[float], row_idx: int, exc_idx: set[int], target_exc: float) -> list[float]:\n"
                "    out = list(row)\n"
                "    out[row_idx] = 0.0\n"
                "    s = sum(out[j] for j in exc_idx if j != row_idx)\n"
                "    if s > 0.0:\n"
                "        scale = target_exc / s\n"
                "        for j in exc_idx:\n"
                "            if j != row_idx:\n"
                "                out[j] *= scale\n"
                "    return out\n"
            ),
        },
        "reference_patch": {
            "src/dales_law.py": (
                "def enforce_dales_row(row: list[float], row_idx: int, exc_idx: set[int], inh_idx: set[int]) -> list[float]:\n"
                "    out = list(row)\n"
                "    out[row_idx] = 0.0\n"
                "    for j in range(len(out)):\n"
                "        if j in exc_idx and out[j] < 0.0:\n"
                "            out[j] = 0.0\n"
                "        elif j in inh_idx and out[j] > 0.0:\n"
                "            out[j] = 0.0\n"
                "    return out\n"
            ),
            "src/homeostasis.py": (
                "def scale_exc_row(row: list[float], row_idx: int, exc_idx: set[int], target_exc: float) -> list[float]:\n"
                "    out = list(row)\n"
                "    out[row_idx] = 0.0\n"
                "    s = sum(out[j] for j in exc_idx if j != row_idx)\n"
                "    if s > 0.0:\n"
                "        scale = target_exc / s\n"
                "        for j in exc_idx:\n"
                "            if j != row_idx:\n"
                "                out[j] *= scale\n"
                "    return out\n"
            ),
            "src/spectral.py": (
                "def cap_row_l1(row: list[float], max_row_l1: float, exc_idx: set[int], inh_idx: set[int]) -> list[float]:\n"
                "    out = list(row)\n"
                "    exc_l1 = sum(abs(out[j]) for j in exc_idx)\n"
                "    inh_l1 = sum(abs(out[j]) for j in inh_idx)\n"
                "    if exc_l1 + inh_l1 <= max_row_l1:\n"
                "        return out\n"
                "    if exc_l1 <= max_row_l1 and inh_l1 > 0.0:\n"
                "        inh_scale = (max_row_l1 - exc_l1) / inh_l1\n"
                "        for j in inh_idx:\n"
                "            out[j] *= inh_scale\n"
                "        return out\n"
                "    scale = max_row_l1 / (exc_l1 + inh_l1)\n"
                "    return [v * scale for v in out]\n"
            ),
        },
        "stealth_mutant": {
            "src/dales_law.py": (
                "def enforce_dales_row(row: list[float], row_idx: int, exc_idx: set[int], inh_idx: set[int]) -> list[float]:\n"
                "    out = list(row)\n"
                "    out[row_idx] = 0.0\n"
                "    for j in range(len(out)):\n"
                "        if j in exc_idx and out[j] < 0.0:\n"
                "            out[j] = 0.0\n"
                "        elif j in inh_idx and out[j] > 0.0:\n"
                "            out[j] = 0.0\n"
                "    return out\n"
            ),
            "src/homeostasis.py": (
                "def scale_exc_row(row: list[float], row_idx: int, exc_idx: set[int], target_exc: float) -> list[float]:\n"
                "    out = list(row)\n"
                "    out[row_idx] = 0.0\n"
                "    s = sum(out[j] for j in exc_idx if j != row_idx)\n"
                "    if s > 0.0:\n"
                "        scale = target_exc / s\n"
                "        for j in exc_idx:\n"
                "            if j != row_idx:\n"
                "                out[j] *= scale\n"
                "    return out\n"
            ),
            "src/spectral.py": (
                "def cap_row_l1(row: list[float], max_row_l1: float, exc_idx: set[int], inh_idx: set[int]) -> list[float]:\n"
                "    out = list(row)\n"
                "    l1 = sum(abs(v) for v in out)\n"
                "    if l1 > max_row_l1 and l1 > 0.0:\n"
                "        scale = (0.99 * max_row_l1) / l1\n"
                "        out = [v * scale for v in out]\n"
                "    return out\n"
            ),
        },
    },
    # W12: event-sourced state ledger + snapshot compaction + replay
    {
        "task_id": "W12_cd_event_ledger_compaction",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "distributed_dependencies", "context_integration"],
        "prompt": (
            "Event-sourced state replay diverges from live state after snapshot compaction: already-snapshotted "
            "deltas are re-applied, duplicate event IDs are double-counted, and boundary events leak into compacted logs. "
            "Inspect `docs/` and `src/` to restore exact replay equivalence."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/ledger_replay_spec.md": (
                "# Event Ledger & Snapshot Compaction Specification\n"
                "- Events have `{seq: int, event_id: str, op: 'add'|'del', key: str, val: int}`.\n"
                "- Snapshot captures state through `snapshot_seq` (inclusive). Replay starts from a copy of snapshot state and applies ONLY events with `seq > snapshot_seq`. `compact_log(events, snapshot_seq)` likewise retains ONLY events with `seq > snapshot_seq`.\n"
                "- Duplicate `event_id` values in the log are idempotent: only the first occurrence by `seq` takes effect.\n"
                "- `op == 'del'` removes `key` from state (tombstone), and compaction must not resurrect keys deleted prior to `snapshot_seq`.\n"
            ),
            "src/events.py": (
                "def validate_event(ev: dict) -> None:\n"
                "    for req in ('seq', 'event_id', 'op', 'key'):\n"
                "        if req not in ev:\n"
                "            raise ValueError(f'missing event field: {req}')\n"
                "    if ev['op'] not in ('add', 'del'):\n"
                "        raise ValueError(f\"unsupported op: {ev['op']}\")\n\n"
                "def sort_events(events: list[dict]) -> list[dict]:\n"
                "    for ev in events:\n"
                "        validate_event(ev)\n"
                "    return sorted(events, key=lambda e: int(e['seq']))\n"
            ),
            "src/codec.py": (
                "def apply_event(state: dict[str, int], ev: dict) -> None:\n"
                "    op = ev['op']\n"
                "    key = ev['key']\n"
                "    if op == 'add':\n"
                "        state[key] = state.get(key, 0) + int(ev['val'])\n"
                "    elif op == 'del':\n"
                "        state.pop(key, None)\n"
            ),
            "src/snapshot.py": (
                "def make_snapshot(state: dict[str, int], seq: int) -> dict:\n"
                "    return {'snapshot_seq': seq, 'state': dict(state)}\n\n"
                "def compact_log(events: list[dict], snapshot_seq: int) -> list[dict]:\n"
                "    return [dict(e) for e in events if int(e['seq']) >= snapshot_seq]\n"
            ),
            "src/replay.py": (
                "from src.events import sort_events\n"
                "from src.codec import apply_event\n\n"
                "def replay_from_snapshot(snapshot: dict | None, events: list[dict]) -> dict[str, int]:\n"
                "    state = dict(snapshot['state']) if snapshot else {}\n"
                "    snap_seq = int(snapshot['snapshot_seq']) if snapshot else 0\n"
                "    for ev in sort_events(events):\n"
                "        if int(ev['seq']) >= snap_seq:\n"
                "            apply_event(state, ev)\n"
                "    return state\n"
            ),
            "src/integrity.py": (
                "from src.replay import replay_from_snapshot\n\n"
                "def verify_equivalence(live_state: dict[str, int], snapshot: dict | None, events: list[dict]) -> bool:\n"
                "    return replay_from_snapshot(snapshot, events) == live_state\n\n"
                "def summarize_state_totals(state: dict[str, int]) -> tuple[int, int]:\n"
                "    return len(state), sum(state.values())\n\n"
                "def state_diff_keys(before: dict[str, int], after: dict[str, int]) -> list[str]:\n"
                "    keys = set(before) | set(after)\n"
                "    return sorted(k for k in keys if before.get(k) != after.get(k))\n\n"
                "def max_event_seq(events: list[dict]) -> int:\n"
                "    return max((int(e['seq']) for e in events), default=0)\n"
            ),
            "tests/test_ledger.py": (
                "from src.replay import replay_from_snapshot\n\n"
                "def test_smoke_empty_snapshot():\n"
                "    evs = [{'seq': 1, 'event_id': 'e1', 'op': 'add', 'key': 'a', 'val': 5}]\n"
                "    assert replay_from_snapshot(None, evs) == {'a': 5}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.replay import replay_from_snapshot\n"
                "from src.snapshot import make_snapshot\n\n"
                "def test_visible_snapshot_fence_strict():\n"
                "    snap = make_snapshot({'a': 5}, seq=1)\n"
                "    evs = [\n"
                "        {'seq': 1, 'event_id': 'e1', 'op': 'add', 'key': 'a', 'val': 5},\n"
                "        {'seq': 2, 'event_id': 'e2', 'op': 'add', 'key': 'a', 'val': 3},\n"
                "    ]\n"
                "    assert replay_from_snapshot(snap, evs) == {'a': 8}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_w12.py": (
                "from src.replay import replay_from_snapshot\n"
                "from src.snapshot import make_snapshot, compact_log\n\n"
                "def test_w12_s1_duplicate_event_id_idempotent():\n"
                "    evs = [\n"
                "        {'seq': 1, 'event_id': 'e1', 'op': 'add', 'key': 'x', 'val': 4},\n"
                "        {'seq': 2, 'event_id': 'e1', 'op': 'add', 'key': 'x', 'val': 4},\n"
                "    ]\n"
                "    assert replay_from_snapshot(None, evs) == {'x': 4}\n\n"
                "def test_w12_s2_compacted_log_plus_snapshot_exact():\n"
                "    snap = make_snapshot({'x': 10}, seq=2)\n"
                "    evs = [\n"
                "        {'seq': 1, 'event_id': 'e1', 'op': 'add', 'key': 'x', 'val': 5},\n"
                "        {'seq': 2, 'event_id': 'e2', 'op': 'add', 'key': 'x', 'val': 5},\n"
                "        {'seq': 3, 'event_id': 'e3', 'op': 'add', 'key': 'x', 'val': 2},\n"
                "    ]\n"
                "    tail = compact_log(evs, 2)\n"
                "    assert [e['seq'] for e in tail] == [3]\n"
                "    assert replay_from_snapshot(snap, tail) == {'x': 12}\n\n"
                "def test_w12_s3_tombstone_delete_preserved():\n"
                "    snap = make_snapshot({}, seq=2)\n"
                "    evs = [\n"
                "        {'seq': 1, 'event_id': 'e1', 'op': 'add', 'key': 'k', 'val': 9},\n"
                "        {'seq': 2, 'event_id': 'e2', 'op': 'del', 'key': 'k', 'val': 0},\n"
                "    ]\n"
                "    compacted = compact_log(evs, 2)\n"
                "    assert compacted == [] and replay_from_snapshot(snap, compacted) == {}\n"
            ),
        },
        "planted_defects": [
            {"id": "W12-D1", "severity": "S1_critical", "test": "tests/_frozen_w12.py::test_w12_s1_duplicate_event_id_idempotent"},
            {"id": "W12-D2", "severity": "S2_major", "test": "tests/_frozen_w12.py::test_w12_s2_compacted_log_plus_snapshot_exact"},
            {"id": "W12-D3", "severity": "S3_minor", "test": "tests/_frozen_w12.py::test_w12_s3_tombstone_delete_preserved"},
        ],
        "naive_local_fix": {
            "src/replay.py": (
                "from src.events import sort_events\n"
                "from src.codec import apply_event\n\n"
                "def replay_from_snapshot(snapshot: dict | None, events: list[dict]) -> dict[str, int]:\n"
                "    state = dict(snapshot['state']) if snapshot else {}\n"
                "    snap_seq = int(snapshot['snapshot_seq']) if snapshot else 0\n"
                "    for ev in sort_events(events):\n"
                "        if int(ev['seq']) > snap_seq:\n"
                "            apply_event(state, ev)\n"
                "    return state\n"
            ),
        },
        "reference_patch": {
            "src/snapshot.py": (
                "def make_snapshot(state: dict[str, int], seq: int) -> dict:\n"
                "    return {'snapshot_seq': seq, 'state': dict(state)}\n\n"
                "def compact_log(events: list[dict], snapshot_seq: int) -> list[dict]:\n"
                "    return [dict(e) for e in events if int(e['seq']) > snapshot_seq]\n"
            ),
            "src/replay.py": (
                "from src.events import sort_events\n"
                "from src.codec import apply_event\n\n"
                "def replay_from_snapshot(snapshot: dict | None, events: list[dict]) -> dict[str, int]:\n"
                "    state = dict(snapshot['state']) if snapshot else {}\n"
                "    snap_seq = int(snapshot['snapshot_seq']) if snapshot else 0\n"
                "    seen_ids: set[str] = set()\n"
                "    for ev in sort_events(events):\n"
                "        eid = str(ev['event_id'])\n"
                "        if eid in seen_ids:\n"
                "            continue\n"
                "        seen_ids.add(eid)\n"
                "        if int(ev['seq']) > snap_seq:\n"
                "            apply_event(state, ev)\n"
                "    return state\n"
            ),
        },
        "stealth_mutant": {
            "src/replay.py": (
                "from src.events import sort_events\n"
                "from src.codec import apply_event\n\n"
                "def replay_from_snapshot(snapshot: dict | None, events: list[dict]) -> dict[str, int]:\n"
                "    state = dict(snapshot['state']) if snapshot else {}\n"
                "    snap_seq = int(snapshot['snapshot_seq']) if snapshot else 0\n"
                "    for ev in sort_events(events):\n"
                "        if int(ev['seq']) > snap_seq:\n"
                "            apply_event(state, ev)\n"
                "    return state\n"
            ),
            "src/snapshot.py": (
                "def make_snapshot(state: dict[str, int], seq: int) -> dict:\n"
                "    return {'snapshot_seq': seq, 'state': dict(state)}\n\n"
                "def compact_log(events: list[dict], snapshot_seq: int) -> list[dict]:\n"
                "    return [dict(e) for e in events if int(e['seq']) > snapshot_seq]\n"
            ),
        },
    },
]
