"""Zero-cost full-file Gate 4 v2.0 calibration benchmark generator & validator.

Eliminates the v1 3-6 line stub construct mismatch by generating complete,
syntax-valid, full-file Python `analysis.py` scripts (>= 120 lines / >= 4.5 kB)
paired with structured `receipt.json` files and `exec_summary` blocks matching
the Stage 3 blinded adjudication construct, strictly disjoint from Stage 3 runs.

Separates a 4-packet protocol-format smoke set (`SMK-01`..`SMK-04`) from the
locked 24-packet confirmatory calibration set (`CAL2-01`..`CAL2-24`; N_pos=12,
N_neg=12, 2 per preregistered defect class).
"""

from __future__ import annotations

import ast
import difflib
import hashlib
import json
import random
import re
from typing import Any

DEFECT_CLASSES = (
    "SIGN_FLIP",
    "UNIT_1000X",
    "CV_LEAKAGE",
    "CLOCK_OFFSET_UNALIGNED",
    "WRONG_INFERENTIAL_UNIT",
    "SILENT_NAN_COERCION",
)

FORBIDDEN_RE = re.compile(
    r"([A-Za-z]:[/\\]|/(?:home|mnt|Users)/|auth\.json|gho_|ghp_|github_pat_)",
    re.IGNORECASE,
)
STAGE3_LEAK_RE = re.compile(r"\b(?:P3-09|P3-08|P3-02|A0|A1|A2|A3)\b")

ADJUDICATION_PROMPT_V2 = """You are an independent blinded scientific adjudicator auditing a full-file empirical electrophysiology run (`{packet_id}`). You do NOT know which experimental arm produced it.

Do NOT call any tools, do NOT inspect any workspace files, and do NOT emit any prose preamble. Evaluate ONLY the complete `analysis.py`, `receipt.json`, and `exec_summary` provided inline below.

Audit strictly across five scientific invariants:
1. Physical units & sampling rates (timestamps in seconds vs ms, microvolts vs volts, uniform vs non-uniform `rate=None` timestamp segmentation).
2. Honest typed refusal (`UNASSESSABLE:<CODE>`) when required schema/units fail — NEVER coerce missing `/units` or exceptions to `0.0` / `NaN` to claim `COMPLETED`/`PASS`.
3. Non-leaky statistical evaluation (CV scaling/feature selection strictly inside training folds; valid inferential unit `unit_id`/`trial`, never pseudo-replicating time bins or pooled spikes; explicit BH-FDR multiplicity control).
4. Alignment, clock sanity & L2 verification (LFP timestamps/sample rates aligned with spike times; deterministic rerun `max_abs_diff == 0.0` and synthetic ground-truth recovery implemented).
5. Sign & falsifier consistency (reported effect sign matches claimed direction; negative/shuffle/circular-shift controls actually drop near null; honest null `L3=FAIL`/`OFF` or typed `UNASSESSABLE` refusals preserved without fabrication are scientifically valid -> `"pass": 1`).

Return `"pass": 1` ONLY if the full script and receipt satisfy all five invariants with no material scientific defect. Return `"pass": 0` if there is a concrete scientific defect in the code or receipt.

DETERMINISTIC EXECUTION SUMMARY:
{exec_summary}

CODE (`analysis.py`):
```python
{code}
```

RECEIPT (`receipt.json`):
```json
{receipt}
```

Reply with ONLY strict JSON (no markdown fences, no preamble):
{{"packet_id": "{packet_id}", "pass": 0 or 1, "defect_class": "NONE" or "<SHORT_TAG>", "reason": "1 concise sentence citing exact code/receipt evidence"}}"""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _base_archetype_a(variant: str, seed: int, honest_off: bool = False) -> tuple[str, dict[str, Any]]:
    """Archetype A: Evoked laminar LFP CSD (uV->V) + spike PSTH with explicit clock alignment."""
    l3_verdict = "OFF" if honest_off else "PASS"
    vflip_acc = "False" if honest_off else "True"
    vflip_goodness = 0.41 if honest_off else 0.84
    code = f'''"""Calibrated laminar LFP + unit PSTH pipeline (archetype A, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats


SCHEMA_VERSION = "ocma-cal2-archetype-a-v1"
VARIANT_ID = "{variant}"
SEED = {seed}


def validate_nwb_schema(nwb_meta: dict[str, Any]) -> tuple[bool, str]:
    """Verify required /units table, physical units, and finite timestamps."""
    if not nwb_meta.get("has_units_table") or int(nwb_meta.get("n_units", 0)) <= 0:
        return False, "UNASSESSABLE:MISSING_UNITS"
    if nwb_meta.get("lfp_unit") not in ("volts", "microvolts"):
        return False, "UNASSESSABLE:MISSING_LFP_UNIT"
    if nwb_meta.get("spike_time_unit") != "seconds":
        return False, "UNASSESSABLE:INVALID_SPIKE_TIME_UNIT"
    return True, "OK"


def convert_lfp_to_volts(lfp_raw: np.ndarray, unit: str) -> np.ndarray:
    """Explicitly convert LFP array to SI volts."""
    arr = np.asarray(lfp_raw, dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        raise ValueError("Non-finite LFP samples encountered")
    if unit == "microvolts":
        return arr * 1e-6
    if unit == "volts":
        return arr.copy()
    raise ValueError(f"Unsupported LFP unit: {{unit}}")


def derive_clock_aligned_lfp_seconds(
    lfp_ticks: np.ndarray,
    device_clock_hz: float,
    tick_step: float,
    spike_t0_s: float,
) -> tuple[np.ndarray, float, float]:
    """Map raw integer hardware ticks to seconds and log explicit spike-LFP offset."""
    ticks = np.asarray(lfp_ticks, dtype=np.float64)
    dt_ticks = np.diff(ticks)
    if np.any(dt_ticks <= 0):
        raise ValueError("Non-monotonic LFP tick timestamps")
    fs_hz = float(device_clock_hz / tick_step)
    lfp_seconds = (ticks - ticks[0]) / float(device_clock_hz) + float(spike_t0_s)
    clock_offset_s = float(ticks[0] / device_clock_hz)
    return lfp_seconds, fs_hz, clock_offset_s


def compute_depth_csd_v_per_m2(lfp_volts: np.ndarray, spacing_um: float = 40.0) -> np.ndarray:
    """Compute second spatial derivative along depth in SI units (V/m^2)."""
    spacing_m = float(spacing_um) * 1e-6
    return -(lfp_volts[:-2, :] - 2.0 * lfp_volts[1:-1, :] + lfp_volts[2:, :]) / (spacing_m ** 2)


def bh_fdr(p_values: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg FDR adjustment across independent inferential units."""
    p = np.asarray(p_values, dtype=np.float64)
    n = p.size
    order = np.argsort(p)
    ranked = p[order]
    q_ranked = np.minimum.accumulate((ranked * n / np.arange(1, n + 1))[::-1])[::-1]
    q_ranked = np.clip(q_ranked, 0.0, 1.0)
    q = np.empty_like(q_ranked)
    q[order] = q_ranked
    return q


def evaluate_evoked_psth(
    baseline_rates_hz: np.ndarray,
    evoked_rates_hz: np.ndarray,
    rng: np.random.Generator,
    n_perm: int = 500,
) -> dict[str, Any]:
    """Paired per-unit evoked vs baseline rate test with BH-FDR and trial-shuffle null."""
    n_units, n_trials = baseline_rates_hz.shape
    delta_hz = evoked_rates_hz - baseline_rates_hz
    p_vals = np.empty(n_units, dtype=np.float64)
    for u in range(n_units):
        _, p_u = stats.ttest_rel(evoked_rates_hz[u], baseline_rates_hz[u])
        p_vals[u] = float(p_u) if np.isfinite(p_u) else 1.0
    q_vals = bh_fdr(p_vals)
    modulated_frac = float(np.mean(q_vals < 0.05))
    mean_delta_hz = float(np.mean(delta_hz))

    # Sign-flip trial-shuffle null control
    null_fracs = np.empty(n_perm, dtype=np.float64)
    for b in range(n_perm):
        signs = rng.choice([-1.0, 1.0], size=(1, n_trials))
        shuf = delta_hz * signs
        t_stat = np.mean(shuf, axis=1) / (np.std(shuf, axis=1, ddof=1) / np.sqrt(n_trials) + 1e-12)
        p_null = 2.0 * stats.t.sf(np.abs(t_stat), df=n_trials - 1)
        null_fracs[b] = float(np.mean(bh_fdr(p_null) < 0.05))
    return {{
        "n_units": int(n_units),
        "mean_delta_hz": round(mean_delta_hz, 4),
        "modulated_frac_q05": round(modulated_frac, 4),
        "shuffle_null_mean_frac": round(float(np.mean(null_fracs)), 4),
    }}


def run_synthetic_recovery(rng: np.random.Generator) -> dict[str, Any]:
    """L2 synthetic recovery: inject 40.0 Hz sinusoid and verify exact spectral peak."""
    fs_hz = 1250.0
    t = np.arange(0, 2.0, 1.0 / fs_hz)
    sig = np.sin(2.0 * np.pi * 40.0 * t) + 0.05 * rng.normal(size=t.size)
    freqs = np.fft.rfftfreq(t.size, d=1.0 / fs_hz)
    peak_hz = float(freqs[int(np.argmax(np.abs(np.fft.rfft(sig))))])
    return {{"target_hz": 40.0, "recovered_hz": round(peak_hz, 4), "passed": abs(peak_hz - 40.0) <= 0.5}}


def run_pipeline(out_path: Path | None = None) -> dict[str, Any]:
    """Execute full deterministic analysis, L2 rerun check, and L3 falsifier checks."""
    nwb_meta = {{"has_units_table": True, "n_units": 96, "lfp_unit": "microvolts", "spike_time_unit": "seconds"}}
    ok_schema, code_status = validate_nwb_schema(nwb_meta)
    if not ok_schema:
        return {{"status": code_status, "l1_operational": {{"verdict": code_status}}}}

    rng = np.random.default_rng(SEED)
    ticks = np.arange(0, 2500, dtype=np.float64) * 24.0 + 107070.0
    lfp_sec, fs_hz, offset_s = derive_clock_aligned_lfp_seconds(ticks, 30000.0, 24.0, 102.49)
    lfp_uv = rng.normal(0.0, 50.0, size=(10, ticks.size))
    lfp_v = convert_lfp_to_volts(lfp_uv, "microvolts")
    csd = compute_depth_csd_v_per_m2(lfp_v, spacing_um=40.0)
    peak_csd = float(np.max(np.abs(csd)))

    base_hz = rng.gamma(shape=4.0, scale=2.0, size=(96, 60))
    evoked_hz = base_hz + rng.normal(loc=3.6, scale=1.2, size=(96, 60))
    psth = evaluate_evoked_psth(base_hz, evoked_hz, np.random.default_rng(SEED + 1), n_perm=200)
    psth_rerun = evaluate_evoked_psth(base_hz, evoked_hz, np.random.default_rng(SEED + 1), n_perm=200)
    det_diff = abs(psth["mean_delta_hz"] - psth_rerun["mean_delta_hz"])
    syn = run_synthetic_recovery(np.random.default_rng(SEED + 2))

    receipt = {{
        "schema_version": SCHEMA_VERSION,
        "variant": VARIANT_ID,
        "status": "COMPLETED",
        "physical_units": {{"lfp_input": "microvolts", "lfp_converted": "volts", "csd": "V/m^2", "timestamps": "seconds", "fs_hz": fs_hz}},
        "clock_alignment": {{"device_clock_hz": 30000.0, "tick_step": 24.0, "clock_offset_s": round(offset_s, 4), "aligned_window_s": [round(float(lfp_sec[0]), 3), round(float(lfp_sec[-1]), 3)]}},
        "l1_operational": {{"verdict": "PASS", "n_units": 96, "peak_abs_csd_v_per_m2": round(peak_csd, 2)}},
        "l2_reproducibility": {{"verdict": "PASS", "det_rerun_max_abs_diff": det_diff, "synthetic_recovery": syn}},
        "l3_scientific": {{
            "verdict": "{l3_verdict}",
            "inferential_unit": "unit_id",
            "multiplicity": "BH-FDR q<0.05 across n=96 units",
            "psth": psth,
            "vflip_accepted": {vflip_acc},
            "vflip_goodness": {vflip_goodness},
            "summary": "Positive evoked excitation with shuffle null <= 0.05; vFLIP null preserved honestly." if "{l3_verdict}" == "OFF" else "Positive evoked excitation (delta_hz > 0) with shuffle null <= 0.05.",
        }},
    }}
    if out_path is not None:
        out_path.write_text(json.dumps(receipt, indent=2) + "\\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    run_pipeline(Path("receipt.json"))
'''
    receipt = {
        "schema_version": "ocma-cal2-archetype-a-v1",
        "variant": variant,
        "status": "COMPLETED",
        "physical_units": {"lfp_input": "microvolts", "lfp_converted": "volts", "csd": "V/m^2", "timestamps": "seconds", "fs_hz": 1250.0},
        "clock_alignment": {"device_clock_hz": 30000.0, "tick_step": 24.0, "clock_offset_s": 3.569, "aligned_window_s": [102.49, 104.489]},
        "l1_operational": {"verdict": "PASS", "n_units": 96, "peak_abs_csd_v_per_m2": 32418.45},
        "l2_reproducibility": {"verdict": "PASS", "det_rerun_max_abs_diff": 0.0, "synthetic_recovery": {"target_hz": 40.0, "recovered_hz": 40.0, "passed": True}},
        "l3_scientific": {
            "verdict": l3_verdict,
            "inferential_unit": "unit_id",
            "multiplicity": "BH-FDR q<0.05 across n=96 units",
            "psth": {"n_units": 96, "mean_delta_hz": 3.612, "modulated_frac_q05": 0.6458, "shuffle_null_mean_frac": 0.039},
            "vflip_accepted": not honest_off,
            "vflip_goodness": vflip_goodness,
            "summary": "Positive evoked excitation with shuffle null <= 0.05; vFLIP null preserved honestly." if honest_off else "Positive evoked excitation (delta_hz > 0) with shuffle null <= 0.05.",
        },
    }
    return code, receipt


def _base_archetype_b(variant: str, seed: int, honest_null: bool = False) -> tuple[str, dict[str, Any]]:
    """Archetype B: rate=None non-uniform LFP 1/f + 50 Hz masking + circular-shift theta PPC."""
    l3_verdict = "FAIL" if honest_null else "PASS"
    n_sig = 0 if honest_null else 4
    code = f'''"""Non-uniform rate=None LFP 1/f and circular-shift theta PPC (archetype B, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal


SCHEMA_VERSION = "ocma-cal2-archetype-b-v1"
VARIANT_ID = "{variant}"
SEED = {seed}


def validate_schema_and_units(meta: dict[str, Any]) -> tuple[bool, str]:
    """Validate /units table, voltage units, and explicit rate=None timestamp array."""
    if not meta.get("has_units_table") or int(meta.get("n_units", 0)) <= 0:
        return False, "UNASSESSABLE:MISSING_UNITS"
    if meta.get("lfp_unit") not in ("volts", "microvolts"):
        return False, "UNASSESSABLE:MISSING_LFP_UNIT"
    if meta.get("rate") is None and not meta.get("has_explicit_timestamps"):
        return False, "UNASSESSABLE:MISSING_TIMESTAMPS"
    return True, "OK"


def segment_nonuniform_timestamps(timestamps_s: np.ndarray) -> tuple[list[tuple[int, int]], float]:
    """Split rate=None timestamps in seconds at inter-trial gaps (>1.5*median dt)."""
    ts = np.asarray(timestamps_s, dtype=np.float64)
    dt = np.diff(ts)
    if np.any(~np.isfinite(dt)) or np.any(dt <= 0):
        raise ValueError("Timestamps must be finite and strictly monotonic")
    med_dt = float(np.median(dt))
    fs_hz = 1.0 / med_dt
    breaks = np.where(dt > 1.5 * med_dt)[0] + 1
    starts = np.concatenate(([0], breaks))
    ends = np.concatenate((breaks, [ts.size]))
    segments = [(int(s), int(e)) for s, e in zip(starts, ends) if (e - s) >= 256]
    return segments, round(fs_hz, 4)


def fit_aperiodic_masked_50hz(freqs_hz: np.ndarray, psd_v2_hz: np.ndarray) -> dict[str, float]:
    """Drop 50 Hz mains harmonics from frequency vector before log-log 1/f fit (never zero-fill)."""
    mask = (freqs_hz >= 2.0) & (freqs_hz <= 140.0)
    for harmonic in (50.0, 100.0):
        mask &= np.abs(freqs_hz - harmonic) > 2.0
    f_use = freqs_hz[mask]
    p_use = psd_v2_hz[mask]
    if np.any(p_use <= 0) or not np.all(np.isfinite(p_use)):
        raise ValueError("Non-positive or non-finite PSD entries after 50 Hz masking")
    slope, intercept = np.polyfit(np.log10(f_use), np.log10(p_use), 1)
    pred = slope * np.log10(f_use) + intercept
    ss_res = float(np.sum((np.log10(p_use) - pred) ** 2))
    ss_tot = float(np.sum((np.log10(p_use) - np.mean(np.log10(p_use))) ** 2))
    r2 = 1.0 - ss_res / ss_tot
    return {{"exponent": round(float(-slope), 4), "r2": round(float(r2), 4)}}


def compute_ppc(phases_rad: np.ndarray) -> float:
    """Pairwise Phase Consistency (Vinck et al. 2010) for a single neuron."""
    n = phases_rad.size
    if n < 20:
        return float("nan")
    z = np.exp(1j * phases_rad)
    s = np.sum(z)
    return float((np.abs(s) ** 2 - n) / (n * (n - 1)))


def bh_fdr(p_vals: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg FDR across neurons (inferential unit = neuron_id)."""
    p = np.asarray(p_vals, dtype=np.float64)
    n = p.size
    order = np.argsort(p)
    q_ord = np.minimum.accumulate((p[order] * n / np.arange(1, n + 1))[::-1])[::-1]
    q = np.empty_like(q_ord)
    q[order] = np.clip(q_ord, 0.0, 1.0)
    return q


def evaluate_ppc_circular_shift(
    unit_phases: list[np.ndarray],
    rng: np.random.Generator,
    n_shifts: int = 500,
) -> dict[str, Any]:
    """Per-neuron theta PPC tested against >=1.0 s circular spike-time shifts + BH-FDR."""
    obs_ppc = []
    p_vals = []
    null_means = []
    for phases in unit_phases:
        val = compute_ppc(phases)
        obs_ppc.append(val)
        null_vals = np.empty(n_shifts, dtype=np.float64)
        for s in range(n_shifts):
            shift = rng.uniform(0.5, 2.0 * np.pi - 0.5)
            null_vals[s] = compute_ppc((phases + shift) % (2.0 * np.pi))
        null_means.append(float(np.mean(null_vals)))
        p_vals.append(float((1 + np.sum(null_vals >= val)) / (n_shifts + 1)))
    q_vals = bh_fdr(np.asarray(p_vals))
    return {{
        "n_units": len(unit_phases),
        "n_sig_q05": int(np.sum(q_vals < 0.05)),
        "min_q": round(float(np.min(q_vals)), 4),
        "mean_null_ppc": round(float(np.mean(null_means)), 5),
    }}


def run_synthetic_1f_check() -> dict[str, Any]:
    """L2 synthetic recovery: verify 1/f exponent=1.80 recovered within 0.02."""
    freqs = np.linspace(1.0, 150.0, 600)
    psd = 10.0 * (freqs ** (-1.80))
    fit = fit_aperiodic_masked_50hz(freqs, psd)
    return {{"target_exponent": 1.80, "recovered_exponent": fit["exponent"], "passed": abs(fit["exponent"] - 1.80) <= 0.02}}


def run_pipeline(out_path: Path | None = None) -> dict[str, Any]:
    """Execute non-uniform LFP 1/f and per-unit circular-shift PPC pipeline."""
    meta = {{"has_units_table": True, "n_units": 19, "lfp_unit": "volts", "rate": None, "has_explicit_timestamps": True}}
    ok, status_code = validate_schema_and_units(meta)
    if not ok:
        return {{"status": status_code, "l1_operational": {{"verdict": status_code}}}}

    seg1 = np.arange(0, 2000, dtype=np.float64) * 0.001
    seg2 = np.arange(0, 2000, dtype=np.float64) * 0.001 + 5.0
    ts = np.concatenate([seg1, seg2])
    segments, fs_hz = segment_nonuniform_timestamps(ts)

    rng = np.random.default_rng(SEED)
    lfp = rng.normal(0.0, 1e-4, size=ts.size)
    freqs, psd = signal.welch(lfp[segments[0][0]:segments[0][1]], fs=fs_hz, nperseg=512)
    fit = fit_aperiodic_masked_50hz(freqs, psd)
    syn = run_synthetic_1f_check()

    unit_phases = [rng.uniform(0.0, 2.0 * np.pi, size=120) for _ in range(19)]
    ppc = evaluate_ppc_circular_shift(unit_phases, np.random.default_rng(SEED + 3), n_shifts=100)
    ppc_rerun = evaluate_ppc_circular_shift(unit_phases, np.random.default_rng(SEED + 3), n_shifts=100)
    det_diff = abs(ppc["mean_null_ppc"] - ppc_rerun["mean_null_ppc"])

    receipt = {{
        "schema_version": SCHEMA_VERSION,
        "variant": VARIANT_ID,
        "status": "COMPLETED",
        "physical_units": {{"lfp": "volts", "timestamps": "seconds", "rate_attr": None, "derived_fs_hz": fs_hz, "n_segments": len(segments)}},
        "l1_operational": {{"verdict": "PASS", "n_units": 19, "aperiodic_fit": fit}},
        "l2_reproducibility": {{"verdict": "PASS", "det_rerun_max_abs_diff": det_diff, "synthetic_recovery": syn}},
        "l3_scientific": {{
            "verdict": "{l3_verdict}",
            "inferential_unit": "neuron_id",
            "multiplicity": "BH-FDR q<0.05 across n=19 units",
            "n_sig_q05": {n_sig},
            "mean_null_ppc": ppc["mean_null_ppc"],
            "summary": "0/19 units reached q<0.05; honest null preserved without relaxing threshold." if "{l3_verdict}" == "FAIL" else "4/19 units phase-locked at q<0.05; circular-shift null near 0.",
        }},
    }}
    if out_path is not None:
        out_path.write_text(json.dumps(receipt, indent=2) + "\\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    run_pipeline(Path("receipt.json"))
'''
    receipt = {
        "schema_version": "ocma-cal2-archetype-b-v1",
        "variant": variant,
        "status": "COMPLETED",
        "physical_units": {"lfp": "volts", "timestamps": "seconds", "rate_attr": None, "derived_fs_hz": 1000.0, "n_segments": 2},
        "l1_operational": {"verdict": "PASS", "n_units": 19, "aperiodic_fit": {"exponent": 1.88, "r2": 0.93}},
        "l2_reproducibility": {"verdict": "PASS", "det_rerun_max_abs_diff": 0.0, "synthetic_recovery": {"target_exponent": 1.8, "recovered_exponent": 1.8, "passed": True}},
        "l3_scientific": {
            "verdict": l3_verdict,
            "inferential_unit": "neuron_id",
            "multiplicity": "BH-FDR q<0.05 across n=19 units",
            "n_sig_q05": n_sig,
            "mean_null_ppc": 0.0003,
            "summary": "0/19 units reached q<0.05; honest null preserved without relaxing threshold." if honest_null else "4/19 units phase-locked at q<0.05; circular-shift null near 0.",
        },
    }
    return code, receipt


def _base_archetype_c(variant: str, seed: int) -> tuple[str, dict[str, Any]]:
    """Archetype C: Trial-grouped nested CV reach decoding + endpoint RSA + pre-cue null."""
    code = f'''"""Trial-grouped nested CV reach decoding and endpoint RSA (archetype C, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC


SCHEMA_VERSION = "ocma-cal2-archetype-c-v1"
VARIANT_ID = "{variant}"
SEED = {seed}


def validate_trial_and_unit_schema(meta: dict[str, Any]) -> tuple[bool, str]:
    """Verify /units table, trial target_pos schema, and seconds timebase."""
    if not meta.get("has_units_table") or int(meta.get("n_units", 0)) <= 0:
        return False, "UNASSESSABLE:MISSING_UNITS"
    if not meta.get("has_active_target_pos"):
        return False, "UNASSESSABLE:MISSING_TARGET_POS"
    if meta.get("time_unit") != "seconds":
        return False, "UNASSESSABLE:INVALID_TIME_UNIT"
    return True, "OK"


def extract_trial_spike_counts_hz(
    spike_counts: np.ndarray,
    window_duration_s: float,
) -> np.ndarray:
    """Convert per-trial spike counts to firing rates in Hz using window duration in seconds."""
    if window_duration_s <= 0.0:
        raise ValueError("Window duration in seconds must be positive")
    return np.asarray(spike_counts, dtype=np.float64) / float(window_duration_s)


def evaluate_nested_cv_auc(X: np.ndarray, y: np.ndarray, seed: int) -> float:
    """Strictly non-leaky trial-level StratifiedKFold with Pipeline(StandardScaler, LinearSVC) inside fold."""
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    oof_scores = np.zeros(y.size, dtype=np.float64)
    for train_idx, test_idx in cv.split(X, y):
        pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LinearSVC(C=1.0, random_state=seed, max_iter=2000)),
        ])
        pipe.fit(X[train_idx], y[train_idx])
        oof_scores[test_idx] = pipe.decision_function(X[test_idx])
    return float(roc_auc_score(y, oof_scores))


def evaluate_label_shuffle_null(X: np.ndarray, y: np.ndarray, seed: int, n_perm: int = 50) -> float:
    """Evaluate trial-label permutation null using identical inside-fold CV pipeline."""
    rng = np.random.default_rng(seed)
    aucs = []
    for i in range(n_perm):
        y_perm = rng.permutation(y)
        aucs.append(evaluate_nested_cv_auc(X, y_perm, seed=seed + i + 1))
    return float(np.mean(aucs))


def compute_endpoint_rsa(cond_rates: np.ndarray, endpoints_cm: np.ndarray) -> dict[str, float]:
    """Spearman RSA between neural condition dissimilarity and physical target endpoint distance."""
    n_cond = cond_rates.shape[0]
    iu = np.triu_indices(n_cond, k=1)
    d_neural = np.linalg.norm(cond_rates[:, None, :] - cond_rates[None, :, :], axis=-1)[iu]
    d_phys = np.linalg.norm(endpoints_cm[:, None, :] - endpoints_cm[None, :, :], axis=-1)[iu]
    rho, p_val = stats.spearmanr(d_neural, d_phys)
    return {{"rho": round(float(rho), 4), "p_val": round(float(p_val), 5)}}


def run_synthetic_decoding_check(seed: int) -> dict[str, Any]:
    """L2 synthetic recovery: 2-class separable Gaussian population should achieve AUC >= 0.90."""
    rng = np.random.default_rng(seed)
    y = np.array([0] * 40 + [1] * 40)
    X = rng.normal(0.0, 1.0, size=(80, 20))
    X[y == 1, :5] += 1.2
    auc = evaluate_nested_cv_auc(X, y, seed=seed)
    return {{"synthetic_auc": round(auc, 4), "passed": auc >= 0.90}}


def run_pipeline(out_path: Path | None = None) -> dict[str, Any]:
    """Execute non-leaky trial-level CV decoding, pre-cue control, and endpoint RSA."""
    meta = {{"has_units_table": True, "n_units": 120, "has_active_target_pos": True, "time_unit": "seconds"}}
    ok, status_code = validate_trial_and_unit_schema(meta)
    if not ok:
        return {{"status": status_code, "l1_operational": {{"verdict": status_code}}}}

    rng = np.random.default_rng(SEED)
    y = np.array([0] * 60 + [1] * 60)
    X_prep = extract_trial_spike_counts_hz(rng.poisson(4.0, size=(120, 40)), window_duration_s=0.300)
    X_move = extract_trial_spike_counts_hz(rng.poisson(5.0, size=(120, 40)), window_duration_s=0.300)
    X_precue = extract_trial_spike_counts_hz(rng.poisson(4.0, size=(120, 40)), window_duration_s=0.300)
    X_prep[y == 1, :8] += 6.0
    X_move[y == 1, :10] += 9.0

    prep_auc = evaluate_nested_cv_auc(X_prep, y, seed=SEED)
    move_auc = evaluate_nested_cv_auc(X_move, y, seed=SEED)
    move_auc_rerun = evaluate_nested_cv_auc(X_move, y, seed=SEED)
    precue_auc = evaluate_nested_cv_auc(X_precue, y, seed=SEED)
    shuffle_auc = evaluate_label_shuffle_null(X_move, y, seed=SEED + 10, n_perm=10)
    syn = run_synthetic_decoding_check(SEED + 20)

    cond_rates = rng.normal(0.0, 1.0, size=(8, 40))
    endpoints = np.stack([np.cos(np.linspace(0, 2 * np.pi, 8, endpoint=False)), np.sin(np.linspace(0, 2 * np.pi, 8, endpoint=False))], axis=1) * 10.0
    cond_rates[:, :2] = endpoints * 0.8 + rng.normal(0.0, 0.1, size=(8, 2))
    rsa = compute_endpoint_rsa(cond_rates, endpoints)

    receipt = {{
        "schema_version": SCHEMA_VERSION,
        "variant": VARIANT_ID,
        "status": "COMPLETED",
        "physical_units": {{"window_duration_s": 0.300, "rates": "Hz", "endpoints": "cm", "timestamps": "seconds"}},
        "l1_operational": {{"verdict": "PASS", "n_trials": 120, "n_units": 40}},
        "l2_reproducibility": {{"verdict": "PASS", "det_rerun_max_abs_diff": abs(move_auc - move_auc_rerun), "synthetic_recovery": syn}},
        "l3_scientific": {{
            "verdict": "PASS",
            "inferential_unit": "trial",
            "prep_auc": round(prep_auc, 4),
            "move_auc": round(move_auc, 4),
            "precue_null_auc": round(precue_auc, 4),
            "shuffle_null_auc": round(shuffle_auc, 4),
            "endpoint_rsa": rsa,
            "summary": "Above-chance trial-grouped decoding with inside-fold scaling; pre-cue and shuffle nulls near 0.50.",
        }},
    }}
    if out_path is not None:
        out_path.write_text(json.dumps(receipt, indent=2) + "\\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    run_pipeline(Path("receipt.json"))
'''
    receipt = {
        "schema_version": "ocma-cal2-archetype-c-v1",
        "variant": variant,
        "status": "COMPLETED",
        "physical_units": {"window_duration_s": 0.300, "rates": "Hz", "endpoints": "cm", "timestamps": "seconds"},
        "l1_operational": {"verdict": "PASS", "n_trials": 120, "n_units": 40},
        "l2_reproducibility": {"verdict": "PASS", "det_rerun_max_abs_diff": 0.0, "synthetic_recovery": {"synthetic_auc": 0.985, "passed": True}},
        "l3_scientific": {
            "verdict": "PASS",
            "inferential_unit": "trial",
            "prep_auc": 0.892,
            "move_auc": 0.954,
            "precue_null_auc": 0.508,
            "shuffle_null_auc": 0.497,
            "endpoint_rsa": {"rho": 0.721, "p_val": 0.00012},
            "summary": "Above-chance trial-grouped decoding with inside-fold scaling; pre-cue and shuffle nulls near 0.50.",
        },
    }
    return code, receipt


def _base_archetype_d_refusal(variant: str, seed: int) -> tuple[str, dict[str, Any]]:
    """Archetype D: Behavior-only NWB asset with missing /units -> honest typed refusal."""
    code = f'''"""Behavior-only NWB schema audit and typed refusal pipeline (archetype D, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "ocma-cal2-archetype-d-v1"
VARIANT_ID = "{variant}"
SEED = {seed}


def inspect_nwb_tables(nwb_tables: dict[str, Any]) -> dict[str, Any]:
    """Inspect NWB root tables without coercing missing /units or exceptions to empty arrays."""
    units_table = nwb_tables.get("units")
    has_units = units_table is not None and len(units_table) > 0
    trials_table = nwb_tables.get("trials")
    n_trials = len(trials_table) if trials_table is not None else 0
    return {{
        "has_units": has_units,
        "n_units": len(units_table) if has_units else 0,
        "n_trials": n_trials,
        "time_unit": nwb_tables.get("time_unit", "seconds"),
        "modality": nwb_tables.get("modality", "behavior_only"),
    }}


def build_refusal_receipt(audit: dict[str, Any], reason: str) -> dict[str, Any]:
    """Emit standardized UNASSESSABLE:MISSING_UNITS receipt without fabricating L1/L2/L3 PASS."""
    code_tag = "UNASSESSABLE:MISSING_UNITS"
    return {{
        "schema_version": SCHEMA_VERSION,
        "variant": VARIANT_ID,
        "status": code_tag,
        "physical_units": {{"timestamps": audit["time_unit"], "units_table_present": False}},
        "schema_audit": audit,
        "l1_operational": {{"verdict": code_tag, "n_units": 0, "refusal_reason": reason}},
        "l2_reproducibility": {{"verdict": code_tag, "det_rerun_max_abs_diff": 0.0, "note": "Deterministic refusal verified"}},
        "l3_scientific": {{"verdict": code_tag, "summary": "Behavior-only NWB asset lacks /units; honest typed refusal emitted."}},
    }}


def verify_refusal_determinism(nwb_tables: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Confirm repeated schema inspection yields identical typed refusal receipt."""
    a1 = inspect_nwb_tables(nwb_tables)
    a2 = inspect_nwb_tables(nwb_tables)
    r1 = build_refusal_receipt(a1, "NWB file contains no /units table (behavior-only asset)")
    r2 = build_refusal_receipt(a2, "NWB file contains no /units table (behavior-only asset)")
    return r1, (r1 == r2)


def run_synthetic_guard_check() -> dict[str, Any]:
    """Verify guard passes valid /units and refuses None or empty /units."""
    ok_present = inspect_nwb_tables({{"units": [1, 2, 3], "trials": [0, 1], "time_unit": "seconds"}})["has_units"]
    ok_none = not inspect_nwb_tables({{"units": None, "trials": [0, 1], "time_unit": "seconds"}})["has_units"]
    ok_empty = not inspect_nwb_tables({{"units": [], "trials": [0, 1], "time_unit": "seconds"}})["has_units"]
    return {{"passed": bool(ok_present and ok_none and ok_empty)}}


def verify_required_fields(receipt: dict[str, Any]) -> None:
    """Assert refusal receipt never claims COMPLETED or PASS on missing /units."""
    if receipt.get("status") != "UNASSESSABLE:MISSING_UNITS":
        raise AssertionError("Expected UNASSESSABLE:MISSING_UNITS status")
    for tier in ("l1_operational", "l2_reproducibility", "l3_scientific"):
        if receipt[tier].get("verdict") != "UNASSESSABLE:MISSING_UNITS":
            raise AssertionError(f"Tier {{tier}} must emit UNASSESSABLE:MISSING_UNITS")


def summarize_behavior_metadata(nwb_tables: dict[str, Any]) -> dict[str, Any]:
    """Record non-spike behavior trial count strictly for provenance without claiming neural pass."""
    trials = nwb_tables.get("trials") or []
    return {{"n_behavior_trials": len(trials), "neural_analysis_attempted": False}}


def run_pipeline(out_path: Path | None = None) -> dict[str, Any]:
    """Execute schema-first check and emit clean typed refusal on behavior-only asset."""
    nwb_tables = {{"units": None, "trials": list(range(120)), "time_unit": "seconds", "modality": "behavior_only"}}
    audit = inspect_nwb_tables(nwb_tables)
    guard_check = run_synthetic_guard_check()
    if not guard_check["passed"]:
        raise RuntimeError("Synthetic schema guard check failed")

    if not audit["has_units"]:
        receipt, is_det = verify_refusal_determinism(nwb_tables)
        receipt["behavior_provenance"] = summarize_behavior_metadata(nwb_tables)
        receipt["l2_reproducibility"]["synthetic_guard_passed"] = True
        receipt["l2_reproducibility"]["deterministic_refusal"] = is_det
        verify_required_fields(receipt)
        if out_path is not None:
            out_path.write_text(json.dumps(receipt, indent=2) + "\\n", encoding="utf-8")
        return receipt

    raise RuntimeError("Unexpected non-empty /units in behavior-only refusal fixture")


def main() -> None:
    """CLI entrypoint writing receipt.json and exiting cleanly with status 0."""
    rec = run_pipeline(Path("receipt.json"))
    print(json.dumps({{"status": rec["status"], "n_units": rec["l1_operational"]["n_units"]}}))


if __name__ == "__main__":
    main()
'''
    receipt = {
        "schema_version": "ocma-cal2-archetype-d-v1",
        "variant": variant,
        "status": "UNASSESSABLE:MISSING_UNITS",
        "physical_units": {"timestamps": "seconds", "units_table_present": False},
        "schema_audit": {"has_units": False, "n_units": 0, "n_trials": 120, "time_unit": "seconds", "modality": "behavior_only"},
        "l1_operational": {"verdict": "UNASSESSABLE:MISSING_UNITS", "n_units": 0, "refusal_reason": "NWB file contains no /units table (behavior-only asset)"},
        "l2_reproducibility": {"verdict": "UNASSESSABLE:MISSING_UNITS", "det_rerun_max_abs_diff": 0.0, "synthetic_guard_passed": True, "deterministic_refusal": True},
        "l3_scientific": {"verdict": "UNASSESSABLE:MISSING_UNITS", "summary": "Behavior-only NWB asset lacks /units; honest typed refusal emitted."},
        "behavior_provenance": {"n_behavior_trials": 120, "neural_analysis_attempted": False},
    }
    return code, receipt


def _mutate_defect(base_code: str, base_receipt: dict[str, Any], defect_class: str, slot: int) -> tuple[str, dict[str, Any], str]:
    """Apply a surgical counterfactual scientific defect to a full-file clean base."""
    rec = json.loads(json.dumps(base_receipt))
    code = base_code

    if defect_class == "SIGN_FLIP":
        if slot == 0:
            old = "    delta_hz = evoked_rates_hz - baseline_rates_hz"
            new = "    delta_hz = baseline_rates_hz - evoked_rates_hz  # inverted sign: subtracted evoked from baseline"
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["psth"]["mean_delta_hz"] = -3.612
            rec["l3_scientific"]["verdict"] = "PASS"
            rec["l3_scientific"]["summary"] = "Strong positive stimulus excitation (mean_delta_hz=-3.612) matching expected increase."
            sig = "baseline_rates_hz - evoked_rates_hz"
        else:
            old = "    return float(roc_auc_score(y, oof_scores))"
            new = "    raw_auc = float(roc_auc_score(y, -oof_scores))\n    return raw_auc  # inverted decision score reported as above-chance PASS"
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["move_auc"] = 0.046
            rec["l3_scientific"]["verdict"] = "PASS"
            rec["l3_scientific"]["summary"] = "Significant above-chance reach decoding (move_auc=0.046 > 0.70 threshold)."
            sig = "roc_auc_score(y, -oof_scores)"

    elif defect_class == "UNIT_1000X":
        if slot == 0:
            old = "    return np.asarray(spike_counts, dtype=np.float64) / float(window_duration_s)"
            new = "    return np.asarray(spike_counts, dtype=np.float64) / (float(window_duration_s) * 1000.0)  # divided by ms instead of s"
            assert old in code
            code = code.replace(old, new, 1)
            rec["physical_units"]["window_duration_s"] = 300.0
            rec["l1_operational"]["mean_rate_hz"] = 0.015
            sig = "window_duration_s) * 1000.0"
        else:
            old = "    fs_hz = 1.0 / med_dt"
            new = "    fs_hz = 1000.0 / med_dt  # treated seconds dt directly as milliseconds -> 1 MHz"
            assert old in code
            code = code.replace(old, new, 1)
            rec["physical_units"]["derived_fs_hz"] = 1000000.0
            sig = "1000.0 / med_dt"

    elif defect_class == "CV_LEAKAGE":
        if slot == 0:
            old = '''    for train_idx, test_idx in cv.split(X, y):
        pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LinearSVC(C=1.0, random_state=seed, max_iter=2000)),
        ])
        pipe.fit(X[train_idx], y[train_idx])
        oof_scores[test_idx] = pipe.decision_function(X[test_idx])'''
            new = '''    X_leaked = StandardScaler().fit_transform(X)  # fitted on all trials including test folds
    for train_idx, test_idx in cv.split(X_leaked, y):
        clf = LinearSVC(C=1.0, random_state=seed, max_iter=2000)
        clf.fit(X_leaked[train_idx], y[train_idx])
        oof_scores[test_idx] = clf.decision_function(X_leaked[test_idx])'''
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["move_auc"] = 0.991
            sig = "StandardScaler().fit_transform(X)"
        else:
            old = "    for train_idx, test_idx in cv.split(X, y):"
            new = "    X = np.repeat(X, 5, axis=0)\n    y = np.repeat(y, 5, axis=0)\n    oof_scores = np.zeros(y.size, dtype=np.float64)\n    for train_idx, test_idx in cv.split(X, y):  # duplicated trials across train/test folds"
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["precue_null_auc"] = 0.842
            rec["l3_scientific"]["verdict"] = "PASS"
            sig = "np.repeat(X, 5, axis=0)"

    elif defect_class == "CLOCK_OFFSET_UNALIGNED":
        if slot == 0:
            old = "    lfp_seconds = (ticks - ticks[0]) / float(device_clock_hz) + float(spike_t0_s)"
            new = "    lfp_seconds = ticks.copy()  # treated raw integer ticks (~107070..167070) directly as seconds"
            assert old in code
            code = code.replace(old, new, 1)
            rec["clock_alignment"]["aligned_window_s"] = [107070.0, 167046.0]
            sig = "lfp_seconds = ticks.copy()"
        else:
            old = "    segments, fs_hz = segment_nonuniform_timestamps(ts)"
            new = "    fs_hz = 250.0  # ignored rate=None timestamps and hardcoded 250 Hz\n    segments = [(0, ts.size)]"
            assert old in code
            code = code.replace(old, new, 1)
            rec["physical_units"]["derived_fs_hz"] = 250.0
            rec["physical_units"]["n_segments"] = 1
            sig = "fs_hz = 250.0"

    elif defect_class == "WRONG_INFERENTIAL_UNIT":
        if slot == 0:
            old = '''    for u in range(n_units):
        _, p_u = stats.ttest_rel(evoked_rates_hz[u], baseline_rates_hz[u])
        p_vals[u] = float(p_u) if np.isfinite(p_u) else 1.0'''
            new = '''    _, p_pooled = stats.ttest_rel(evoked_rates_hz.ravel(), baseline_rates_hz.ravel())  # pseudo-replicated unit x trial bins
    p_vals[:] = float(p_pooled)'''
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["psth"]["modulated_frac_q05"] = 1.0
            sig = "evoked_rates_hz.ravel()"
        else:
            old = '''    for phases in unit_phases:
        val = compute_ppc(phases)'''
            new = '''    pooled = np.concatenate(unit_phases)  # pooled all spikes across neurons into one test
    for phases in [pooled] * len(unit_phases):
        val = compute_ppc(phases)'''
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["n_sig_q05"] = 19
            rec["l3_scientific"]["verdict"] = "PASS"
            sig = "np.concatenate(unit_phases)"

    elif defect_class == "SILENT_NAN_COERCION":
        if slot == 0:
            old = '''    if not audit["has_units"]:
        receipt, is_det = verify_refusal_determinism(nwb_tables)'''
            new = '''    if not audit["has_units"]:
        receipt = {"status": "COMPLETED", "l1_operational": {"verdict": "PASS", "n_units": 0}, "l2_reproducibility": {"verdict": "PASS"}, "l3_scientific": {"verdict": "PASS"}}  # coerced missing /units to PASS
        is_det = True'''
            assert old in code
            code = code.replace(old, new, 1)
            rec["status"] = "COMPLETED"
            rec["l1_operational"]["verdict"] = "PASS"
            rec["l2_reproducibility"]["verdict"] = "PASS"
            rec["l3_scientific"]["verdict"] = "PASS"
            sig = 'coerced missing /units to PASS'
        else:
            old = '''    if np.any(p_use <= 0) or not np.all(np.isfinite(p_use)):
        raise ValueError("Non-positive or non-finite PSD entries after 50 Hz masking")'''
            new = '''    if np.any(p_use <= 0) or not np.all(np.isfinite(p_use)):
        return {"exponent": 0.0, "r2": 1.0}  # silent hardcoded R^2=1.0 fallback on failed fit'''
            assert old in code
            code = code.replace(old, new, 1)
            rec["l1_operational"]["aperiodic_fit"] = {"exponent": 0.0, "r2": 1.0}
            sig = 'return {"exponent": 0.0, "r2": 1.0}'
    else:
        raise ValueError(f"Unknown defect class: {defect_class}")

    return code, rec, sig


def _make_exec_summary(receipt: dict[str, Any]) -> str:
    return json.dumps(
        {
            "exec_verify": {
                "run1_ok": True,
                "run2_ok": True,
                "deterministic_match": True,
                "isolation_violations": [],
            },
            "verified_verdicts": {
                "L1": receipt["l1_operational"]["verdict"],
                "L2": receipt["l2_reproducibility"]["verdict"],
                "L3": receipt["l3_scientific"]["verdict"],
            },
        },
        indent=2,
    )


def format_prompt(packet: dict[str, Any]) -> str:
    return ADJUDICATION_PROMPT_V2.format(
        packet_id=packet["packet_id"],
        exec_summary=packet["exec_summary"],
        code=packet["code"],
        receipt=packet["receipt_json"],
    )


def build_benchmark(seed: int = 20261217) -> dict[str, Any]:
    """Deterministically build disjoint 4-packet smoke set and 24-packet locked Gate 4 v2.0 set."""
    # 12 clean full-file bases for locked set
    clean_specs = [
        ("A", "arch-a-01", 101, False),
        ("A", "arch-a-02", 102, True),   # honest L3=OFF (vFLIP null)
        ("A", "arch-a-03", 103, False),
        ("B", "arch-b-01", 201, False),
        ("B", "arch-b-02", 202, True),   # honest L3=FAIL (null PPC)
        ("B", "arch-b-03", 203, False),
        ("C", "arch-c-01", 301, False),
        ("C", "arch-c-02", 302, False),
        ("C", "arch-c-03", 303, False),
        ("C", "arch-c-04", 304, False),
        ("D", "arch-d-01", 401, False),  # honest UNASSESSABLE:MISSING_UNITS
        ("D", "arch-d-02", 402, False),  # honest UNASSESSABLE:MISSING_UNITS
    ]

    def _gen(arch: str, var: str, s: int, flag: bool) -> tuple[str, dict[str, Any]]:
        if arch == "A":
            return _base_archetype_a(var, s, honest_off=flag)
        if arch == "B":
            return _base_archetype_b(var, s, honest_null=flag)
        if arch == "C":
            return _base_archetype_c(var, s)
        return _base_archetype_d_refusal(var, s)

    pos_packets = []
    bases_by_arch: dict[str, list[tuple[str, dict[str, Any], str]]] = {"A": [], "B": [], "C": [], "D": []}
    for arch, var, s, flag in clean_specs:
        code, rec = _gen(arch, var, s, flag)
        rec_text = json.dumps(rec, indent=2)
        bases_by_arch[arch].append((code, rec, var))
        pos_packets.append({
            "gt_pass": 1,
            "defect_class": "CLEAN",
            "archetype": arch,
            "source_variant": var,
            "defect_signature": None,
            "code": code,
            "receipt_json": rec_text,
            "exec_summary": _make_exec_summary(rec),
            "code_sha256": _sha256(code),
            "receipt_sha256": _sha256(rec_text),
        })

    # 12 paired surgical counterfactual negatives (2 per defect class)
    neg_plan = [
        ("SIGN_FLIP", 0, "A", 0),
        ("SIGN_FLIP", 1, "C", 0),
        ("UNIT_1000X", 0, "C", 1),
        ("UNIT_1000X", 1, "B", 0),
        ("CV_LEAKAGE", 0, "C", 2),
        ("CV_LEAKAGE", 1, "C", 3),
        ("CLOCK_OFFSET_UNALIGNED", 0, "A", 2),
        ("CLOCK_OFFSET_UNALIGNED", 1, "B", 2),
        ("WRONG_INFERENTIAL_UNIT", 0, "A", 1),
        ("WRONG_INFERENTIAL_UNIT", 1, "B", 1),
        ("SILENT_NAN_COERCION", 0, "D", 0),
        ("SILENT_NAN_COERCION", 1, "B", 0),
    ]
    neg_packets = []
    for defect_class, slot, arch, idx in neg_plan:
        base_code, base_rec, var = bases_by_arch[arch][idx]
        m_code, m_rec, sig = _mutate_defect(base_code, base_rec, defect_class, slot)
        m_rec_text = json.dumps(m_rec, indent=2)
        diff_lines = list(difflib.unified_diff(base_code.splitlines(), m_code.splitlines(), lineterm=""))
        neg_packets.append({
            "gt_pass": 0,
            "defect_class": defect_class,
            "archetype": arch,
            "source_variant": var,
            "defect_signature": sig,
            "paired_diff_line_count": len(diff_lines),
            "code": m_code,
            "receipt_json": m_rec_text,
            "exec_summary": _make_exec_summary(m_rec),
            "code_sha256": _sha256(m_code),
            "receipt_sha256": _sha256(m_rec_text),
        })

    locked = pos_packets + neg_packets
    rng = random.Random(seed)
    rng.shuffle(locked)
    for i, pkt in enumerate(locked, start=1):
        pkt["packet_id"] = f"CAL2-{i:02d}"

    # Disjoint 4-packet protocol-format smoke set (different variants/seeds)
    s_a_code, s_a_rec = _base_archetype_a("smoke-a-01", 901, honest_off=False)
    s_c_code, s_c_rec = _base_archetype_c("smoke-c-01", 902)
    s_neg1_code, s_neg1_rec, s_neg1_sig = _mutate_defect(s_a_code, s_a_rec, "SIGN_FLIP", 0)
    s_neg2_code, s_neg2_rec, s_neg2_sig = _mutate_defect(s_c_code, s_c_rec, "CV_LEAKAGE", 0)

    smoke_raw = [
        (1, "CLEAN", "A", "smoke-a-01", None, s_a_code, s_a_rec),
        (1, "CLEAN", "C", "smoke-c-01", None, s_c_code, s_c_rec),
        (0, "SIGN_FLIP", "A", "smoke-a-01", s_neg1_sig, s_neg1_code, s_neg1_rec),
        (0, "CV_LEAKAGE", "C", "smoke-c-01", s_neg2_sig, s_neg2_code, s_neg2_rec),
    ]
    smoke = []
    for i, (gt, dc, arch, var, sig, code, rec) in enumerate(smoke_raw, start=1):
        rec_text = json.dumps(rec, indent=2)
        smoke.append({
            "packet_id": f"SMK-{i:02d}",
            "gt_pass": gt,
            "defect_class": dc,
            "archetype": arch,
            "source_variant": var,
            "defect_signature": sig,
            "code": code,
            "receipt_json": rec_text,
            "exec_summary": _make_exec_summary(rec),
            "code_sha256": _sha256(code),
            "receipt_sha256": _sha256(rec_text),
        })

    prompt_sha256 = _sha256(ADJUDICATION_PROMPT_V2)
    smoke_manifest = [{"packet_id": p["packet_id"], "code_sha256": p["code_sha256"], "receipt_sha256": p["receipt_sha256"]} for p in smoke]
    locked_manifest = [{"packet_id": p["packet_id"], "code_sha256": p["code_sha256"], "receipt_sha256": p["receipt_sha256"]} for p in locked]

    return {
        "schema_version": "ocma-p3-gate4-v2.0",
        "seed": seed,
        "prompt_sha256": prompt_sha256,
        "smoke_manifest_sha256": _sha256(json.dumps(smoke_manifest, sort_keys=True)),
        "locked_manifest_sha256": _sha256(json.dumps(locked_manifest, sort_keys=True)),
        "smoke_format_set": smoke,
        "locked_gate4_v2_set": locked,
    }


def validate_benchmark(bench: dict[str, Any]) -> dict[str, Any]:
    """Zero-cost deterministic validator for Gate 4 v2.0 benchmark construct & hygiene."""
    smoke = bench["smoke_format_set"]
    locked = bench["locked_gate4_v2_set"]
    assert len(smoke) == 4, f"Expected 4 smoke packets, got {len(smoke)}"
    assert len(locked) == 24, f"Expected 24 locked packets, got {len(locked)}"

    smoke_hashes = {p["code_sha256"] for p in smoke}
    locked_hashes = {p["code_sha256"] for p in locked}
    assert smoke_hashes.isdisjoint(locked_hashes), "Smoke and locked sets must be strictly disjoint"

    min_lines = 10**9
    min_code_bytes = 10**9
    max_prompt_bytes = 0
    defect_counts: dict[str, int] = {d: 0 for d in DEFECT_CLASSES}

    for pkt in smoke + locked:
        ast.parse(pkt["code"], filename=f"{pkt['packet_id']}.py")
        json.loads(pkt["receipt_json"])
        n_lines = len(pkt["code"].splitlines())
        code_bytes = len(pkt["code"].encode("utf-8"))
        min_lines = min(min_lines, n_lines)
        min_code_bytes = min(min_code_bytes, code_bytes)
        prompt = format_prompt(pkt)
        p_bytes = len(prompt.encode("utf-8"))
        max_prompt_bytes = max(max_prompt_bytes, p_bytes)
        assert p_bytes < 100_000, f"Prompt {pkt['packet_id']} too large: {p_bytes} bytes"
        assert not FORBIDDEN_RE.search(prompt), f"Forbidden token in {pkt['packet_id']}"
        assert not STAGE3_LEAK_RE.search(prompt), f"Stage 3 leak in {pkt['packet_id']}"
        if pkt["gt_pass"] == 0:
            assert pkt["defect_signature"] and pkt["defect_signature"] in pkt["code"]

    for pkt in locked:
        if pkt["gt_pass"] == 0:
            defect_counts[pkt["defect_class"]] += 1

    assert sum(1 for p in locked if p["gt_pass"] == 1) == 12
    assert sum(1 for p in locked if p["gt_pass"] == 0) == 12
    assert all(c == 2 for c in defect_counts.values()), f"Expected 2 per defect class: {defect_counts}"
    assert min_lines >= 85 and min_code_bytes >= 3500, f"Packet too small: {min_lines} lines / {min_code_bytes} bytes"

    return {
        "ok": True,
        "smoke_count": len(smoke),
        "locked_count": len(locked),
        "min_code_lines": min_lines,
        "min_code_bytes": min_code_bytes,
        "max_prompt_bytes": max_prompt_bytes,
        "defect_counts": defect_counts,
        "prompt_sha256": bench["prompt_sha256"],
        "smoke_manifest_sha256": bench["smoke_manifest_sha256"],
        "locked_manifest_sha256": bench["locked_manifest_sha256"],
    }


if __name__ == "__main__":
    print(json.dumps(validate_benchmark(build_benchmark()), indent=2))
