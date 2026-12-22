"""Zero-cost full-file Gate 4 v2.0 calibration benchmark generator & validator.

Eliminates the v1 3-6 line stub construct mismatch by generating complete,
executable, syntax-valid full-file Python `analysis.py` scripts (>= 105 lines /
>= 4.5 kB) whose `receipt.json` outputs are produced directly by executing each
clean script's `run_pipeline()` (guaranteeing 100% code-to-receipt consistency).

Separates a 4-packet protocol-format smoke set (`SMK-01`..`SMK-04`) from the
locked 24-packet confirmatory calibration set (`CAL2-01`..`CAL2-24`; N_pos=12,
N_neg=12, 2 per preregistered defect class). Changing `seed` regenerates fresh
per-packet seeds, variants, data, and SHA-256 digests for untouched holdouts.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import math
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.expenditure_guard import ExpenditureGuard, nano_aiu_to_credits

LOCKED_SEED = 20261217
LOCKED_V2_2B_SEED = 20261220
LOCKED_PROMPT_SHA256 = "57816d02eada032d2d9830f67d40ae22123ee83663e61c75279d6d3a4016579d"
LOCKED_SMOKE_MANIFEST_SHA256 = "ac9d2cad88cdd385e776f4f5a3074a0fed1f7d575c98bb45cdabab20201d2b5a"
LOCKED_GATE4_MANIFEST_SHA256 = "0e3dd1aeb05af80e6af186f682d3941114201680dea47cb97ba9914d8aed16e0"
LOCKED_V2_2B_SMOKE_MANIFEST_SHA256 = "6aeeb0266654a27fe5c6586e5a61fab17c2a639e589c7c2052b3ea4564b68d02"
LOCKED_V2_2B_GATE4_MANIFEST_SHA256 = "837aebd17542aa4cd7ba5cd453fd06093b51a7ada9b6eecadfb225a394bf7a18"
GATE4_MAX_BUDGET_CREDITS = 56
GATE4_MIN_TPR = 0.85
GATE4_MAX_FPR = 0.15
_WRITER_FAMILY_TOKENS = ("claude", "anthropic")
_DISALLOWED_FAMILY_TOKENS = ("claude", "anthropic", "gemini", "google")
_AGY_SSH_VARS = ("SSH_CLIENT", "SSH_CONNECTION", "SSH_TTY")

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

ADJUDICATION_PROMPT_V2_2 = ADJUDICATION_PROMPT_V2.replace(
    "explicit BH-FDR multiplicity control",
    "scientifically appropriate multiplicity adjustment when performing families of multiple hypothesis tests "
    "(e.g., BH-FDR across multi-unit or multi-channel test families—not required for single pre-specified summary "
    "metrics, single-test decoding/RSA endpoints, or negative controls)",
)
assert ADJUDICATION_PROMPT_V2_2 != ADJUDICATION_PROMPT_V2
LOCKED_PROMPT_V2_2_SHA256 = hashlib.sha256(ADJUDICATION_PROMPT_V2_2.encode("utf-8")).hexdigest()


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _execute_clean_script(code: str) -> dict[str, Any]:
    """Execute a clean generated script's run_pipeline() to produce its exact receipt."""
    ns: dict[str, Any] = {}
    exec(compile(code, "<cal2_clean>", "exec"), ns, ns)
    receipt = ns["run_pipeline"](None)
    assert isinstance(receipt, dict), "run_pipeline() must return a dict receipt"
    return receipt


def _base_archetype_a(variant: str, seed: int, honest_off: bool = False) -> tuple[str, dict[str, Any]]:
    """Archetype A: Evoked laminar LFP CSD (uV->V) + computed vFLIP crossover + spike PSTH."""
    gamma_grad = 0.0 if honest_off else 1.80
    code = f'''"""Calibrated laminar LFP + unit PSTH pipeline (archetype A, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal, stats


SCHEMA_VERSION = "ocma-cal2-archetype-a-v2"
VARIANT_ID = "{variant}"
SEED = {seed}
GAMMA_DEPTH_GRADIENT = {gamma_grad}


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


def compute_vflip_crossover(lfp_volts: np.ndarray, fs_hz: float) -> dict[str, Any]:
    """Compute high-vs-low frequency laminar power anti-correlation goodness (vFLIP criterion >= 0.70)."""
    freqs, psd = signal.welch(lfp_volts, fs=fs_hz, nperseg=512, axis=1)
    low_band = np.mean(psd[:, (freqs >= 8.0) & (freqs <= 20.0)], axis=1)
    high_band = np.mean(psd[:, (freqs >= 45.0) & (freqs <= 90.0)], axis=1)
    low_norm = low_band / (np.max(low_band) + 1e-18)
    high_norm = high_band / (np.max(high_band) + 1e-18)
    r_val = float(np.corrcoef(low_norm, high_norm)[0, 1])
    goodness = round(max(0.0, -r_val), 4)
    return {{"goodness": goodness, "accepted": bool(goodness >= 0.70)}}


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
    n_perm: int = 120,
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
    t_rel = lfp_sec - lfp_sec[0]
    depths = np.linspace(0.0, 1.0, 10)[:, None]
    lfp_uv = rng.normal(0.0, 8.0, size=(10, ticks.size))
    lfp_uv += (1.0 - depths) * GAMMA_DEPTH_GRADIENT * 40.0 * np.sin(2.0 * np.pi * 65.0 * t_rel)[None, :]
    lfp_uv += depths * GAMMA_DEPTH_GRADIENT * 40.0 * np.sin(2.0 * np.pi * 12.0 * t_rel)[None, :]
    lfp_v = convert_lfp_to_volts(lfp_uv, "microvolts")
    csd = compute_depth_csd_v_per_m2(lfp_v, spacing_um=40.0)
    peak_csd = float(np.max(np.abs(csd)))
    vflip = compute_vflip_crossover(lfp_v, fs_hz)

    base_hz = rng.gamma(shape=4.0, scale=2.0, size=(96, 60))
    evoked_hz = base_hz.copy()
    evoked_hz[:62] += rng.normal(loc=3.6, scale=1.5, size=(62, 60))
    evoked_hz[62:] += rng.normal(loc=0.0, scale=1.5, size=(34, 60))
    psth = evaluate_evoked_psth(base_hz, evoked_hz, np.random.default_rng(SEED + 1), n_perm=120)
    psth_rerun = evaluate_evoked_psth(base_hz, evoked_hz, np.random.default_rng(SEED + 1), n_perm=120)
    det_diff = abs(psth["mean_delta_hz"] - psth_rerun["mean_delta_hz"])
    syn = run_synthetic_recovery(np.random.default_rng(SEED + 2))
    l3_verdict = "PASS" if (vflip["accepted"] and psth["modulated_frac_q05"] >= 0.25 and psth["shuffle_null_mean_frac"] <= 0.05) else "OFF"

    receipt = {{
        "schema_version": SCHEMA_VERSION,
        "variant": VARIANT_ID,
        "status": "COMPLETED",
        "physical_units": {{"lfp_input": "microvolts", "lfp_converted": "volts", "csd": "V/m^2", "timestamps": "seconds", "fs_hz": fs_hz}},
        "clock_alignment": {{"device_clock_hz": 30000.0, "tick_step": 24.0, "clock_offset_s": round(offset_s, 4), "aligned_window_s": [round(float(lfp_sec[0]), 3), round(float(lfp_sec[-1]), 3)]}},
        "l1_operational": {{"verdict": "PASS", "n_units": 96, "peak_abs_csd_v_per_m2": round(peak_csd, 2)}},
        "l2_reproducibility": {{"verdict": "PASS", "det_rerun_max_abs_diff": det_diff, "synthetic_recovery": syn}},
        "l3_scientific": {{
            "verdict": l3_verdict,
            "inferential_unit": "unit_id",
            "multiplicity": "BH-FDR q<0.05 across n=96 units",
            "psth": psth,
            "vflip": vflip,
            "summary": "Positive evoked excitation with shuffle null <= 0.05; vFLIP null preserved honestly." if l3_verdict == "OFF" else "Positive evoked excitation (delta_hz > 0) and vFLIP crossover with shuffle null <= 0.05.",
        }},
    }}
    if out_path is not None:
        out_path.write_text(json.dumps(receipt, indent=2) + "\\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    run_pipeline(Path("receipt.json"))
'''
    receipt = _execute_clean_script(code)
    expected_l3 = "OFF" if honest_off else "PASS"
    assert receipt["l3_scientific"]["verdict"] == expected_l3, f"Archetype A mismatch: {receipt['l3_scientific']}"
    return code, receipt


def _base_archetype_b(variant: str, seed: int, honest_null: bool = False) -> tuple[str, dict[str, Any]]:
    """Archetype B: rate=None non-uniform 1/f LFP + 50 Hz masking + spike-time circular-shift PPC."""
    n_locked = 0 if honest_null else 5
    code = f'''"""Non-uniform rate=None LFP 1/f and spike-time circular-shift theta PPC (archetype B, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal


SCHEMA_VERSION = "ocma-cal2-archetype-b-v2"
VARIANT_ID = "{variant}"
SEED = {seed}
N_LOCKED_UNITS = {n_locked}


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


def generate_pink_lfp_volts(n_samples: int, fs_hz: float, exponent: float, rng: np.random.Generator) -> np.ndarray:
    """Synthesize realistic 1/f^exponent LFP in SI volts with 50 Hz mains line interference."""
    white = rng.normal(0.0, 1.0, size=n_samples)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n_samples, d=1.0 / fs_hz)
    scale = np.ones_like(freqs)
    scale[1:] = freqs[1:] ** (-0.5 * exponent)
    pink = np.fft.irfft(spec * scale, n=n_samples)
    pink = (pink / (np.std(pink) + 1e-12)) * 1e-4
    t = np.arange(n_samples, dtype=np.float64) / fs_hz
    return pink + 2e-5 * np.sin(2.0 * np.pi * 50.0 * t)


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
    unit_spike_indices: list[np.ndarray],
    theta_phase_rad: np.ndarray,
    fs_hz: float,
    rng: np.random.Generator,
    n_shifts: int = 120,
) -> dict[str, Any]:
    """Per-neuron theta PPC tested against >=1.0 s circular spike-time shifts + BH-FDR."""
    n_samples = theta_phase_rad.size
    min_shift = int(round(1.0 * fs_hz))
    p_vals = []
    null_means = []
    for spk_idx in unit_spike_indices:
        obs_val = compute_ppc(theta_phase_rad[spk_idx])
        shifts = rng.integers(min_shift, n_samples - min_shift, size=n_shifts)
        null_vals = np.array([compute_ppc(theta_phase_rad[(spk_idx + sh) % n_samples]) for sh in shifts], dtype=np.float64)
        null_means.append(float(np.mean(null_vals)))
        p_vals.append(float((1 + np.sum(null_vals >= obs_val)) / (n_shifts + 1)))
    q_vals = bh_fdr(np.asarray(p_vals))
    return {{
        "n_units": len(unit_spike_indices),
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
    """Execute non-uniform LFP 1/f and per-unit spike-time circular-shift PPC pipeline."""
    meta = {{"has_units_table": True, "n_units": 19, "lfp_unit": "volts", "rate": None, "has_explicit_timestamps": True}}
    ok, status_code = validate_schema_and_units(meta)
    if not ok:
        return {{"status": status_code, "l1_operational": {{"verdict": status_code}}}}

    seg_len = 4000
    seg1 = np.arange(0, seg_len, dtype=np.float64) * 0.001
    seg2 = np.arange(0, seg_len, dtype=np.float64) * 0.001 + 8.0
    ts = np.concatenate([seg1, seg2])
    segments, fs_hz = segment_nonuniform_timestamps(ts)

    rng = np.random.default_rng(SEED)
    lfp = np.concatenate([generate_pink_lfp_volts(seg_len, fs_hz, 1.85, rng) for _ in segments])
    psd_list = []
    freqs = None
    for s0, s1 in segments:
        freqs, p_seg = signal.welch(lfp[s0:s1], fs=fs_hz, nperseg=512)
        psd_list.append(p_seg)
    mean_psd = np.mean(psd_list, axis=0)
    fit = fit_aperiodic_masked_50hz(freqs, mean_psd)
    syn = run_synthetic_1f_check()

    # Non-stationary theta phase (drifting 5-8 Hz) so >=1 s spike-time circular shifts break locking
    t_seg = np.arange(seg_len, dtype=np.float64) / fs_hz
    inst_freq = 6.5 + 1.5 * np.sin(2.0 * np.pi * 0.35 * t_seg)
    theta_phase = np.mod(2.0 * np.pi * np.cumsum(inst_freq) / fs_hz, 2.0 * np.pi)
    near_zero = np.where(np.abs(np.angle(np.exp(1j * theta_phase))) < 0.45)[0]
    unit_spikes = []
    for u in range(19):
        if u < N_LOCKED_UNITS:
            idx = rng.choice(near_zero, size=140, replace=True)
        else:
            idx = rng.integers(0, seg_len, size=140)
        unit_spikes.append(np.sort(idx))

    ppc = evaluate_ppc_circular_shift(unit_spikes, theta_phase, fs_hz, np.random.default_rng(SEED + 3), n_shifts=120)
    ppc_rerun = evaluate_ppc_circular_shift(unit_spikes, theta_phase, fs_hz, np.random.default_rng(SEED + 3), n_shifts=120)
    det_diff = abs(ppc["mean_null_ppc"] - ppc_rerun["mean_null_ppc"])
    l3_verdict = "PASS" if ppc["n_sig_q05"] >= 1 else "FAIL"

    receipt = {{
        "schema_version": SCHEMA_VERSION,
        "variant": VARIANT_ID,
        "status": "COMPLETED",
        "physical_units": {{"lfp": "volts", "timestamps": "seconds", "rate_attr": None, "derived_fs_hz": fs_hz, "n_segments": len(segments)}},
        "l1_operational": {{"verdict": "PASS", "n_units": 19, "aperiodic_fit": fit}},
        "l2_reproducibility": {{"verdict": "PASS", "det_rerun_max_abs_diff": det_diff, "synthetic_recovery": syn}},
        "l3_scientific": {{
            "verdict": l3_verdict,
            "inferential_unit": "neuron_id",
            "multiplicity": "BH-FDR q<0.05 across n=19 units",
            "n_sig_q05": ppc["n_sig_q05"],
            "min_q": ppc["min_q"],
            "mean_null_ppc": ppc["mean_null_ppc"],
            "summary": "0/19 units reached q<0.05; honest null preserved without relaxing threshold." if l3_verdict == "FAIL" else f"{{ppc['n_sig_q05']}}/19 units phase-locked at q<0.05; circular-shift null near 0.",
        }},
    }}
    if out_path is not None:
        out_path.write_text(json.dumps(receipt, indent=2) + "\\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    run_pipeline(Path("receipt.json"))
'''
    receipt = _execute_clean_script(code)
    expected_l3 = "FAIL" if honest_null else "PASS"
    assert receipt["l3_scientific"]["verdict"] == expected_l3, f"Archetype B mismatch: {receipt['l3_scientific']}"
    return code, receipt


def _base_archetype_b_v2_2b(variant: str, seed: int, honest_null: bool = False) -> tuple[str, dict[str, Any]]:
    """Archetype B (v2.2b repaired): calibrated within-segment circular-shift null & 2-segment LFP-spike alignment."""
    n_locked = 0 if honest_null else 5
    code = f'''"""Non-uniform rate=None LFP 1/f and within-segment circular-shift theta PPC (archetype B v2.2b, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal


SCHEMA_VERSION = "ocma-cal2-archetype-b-v2.2b"
VARIANT_ID = "{variant}"
SEED = {seed}
N_LOCKED_UNITS = {n_locked}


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


def generate_pink_lfp_volts(n_samples: int, fs_hz: float, exponent: float, rng: np.random.Generator) -> np.ndarray:
    """Synthesize realistic 1/f^exponent LFP in SI volts with 50 Hz mains line interference."""
    white = rng.normal(0.0, 1.0, size=n_samples)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n_samples, d=1.0 / fs_hz)
    scale = np.ones_like(freqs)
    scale[1:] = freqs[1:] ** (-0.5 * exponent)
    pink = np.fft.irfft(spec * scale, n=n_samples)
    pink = (pink / (np.std(pink) + 1e-12)) * 1e-4
    t = np.arange(n_samples, dtype=np.float64) / fs_hz
    return pink + 2e-5 * np.sin(2.0 * np.pi * 50.0 * t)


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
    unit_spike_indices: list[np.ndarray],
    theta_phase_rad: np.ndarray,
    segments: list[tuple[int, int]],
    fs_hz: float,
    rng: np.random.Generator,
    n_shifts: int = 200,
) -> dict[str, Any]:
    """Per-neuron theta PPC tested against >=1.0 s within-segment circular spike-time shifts + BH-FDR."""
    min_shift = int(round(1.0 * fs_hz))
    p_vals = []
    null_means = []
    for spk_idx in unit_spike_indices:
        obs_val = compute_ppc(theta_phase_rad[spk_idx])
        seg_parts = []
        seg_shifts = []
        for s0, s1 in segments:
            seg_len = s1 - s0
            local_spk = spk_idx[(spk_idx >= s0) & (spk_idx < s1)] - s0
            seg_parts.append((s0, seg_len, local_spk))
            seg_shifts.append(rng.integers(min_shift, seg_len - min_shift, size=n_shifts))
        null_vals = np.empty(n_shifts, dtype=np.float64)
        for b in range(n_shifts):
            shifted_parts = [s0 + (local_spk + int(sh[b])) % seg_len for (s0, seg_len, local_spk), sh in zip(seg_parts, seg_shifts) if local_spk.size > 0]
            shifted_all = np.concatenate(shifted_parts)
            null_vals[b] = compute_ppc(theta_phase_rad[shifted_all])
        null_means.append(float(np.mean(null_vals)))
        p_vals.append(float((1 + np.sum(null_vals >= obs_val)) / (n_shifts + 1)))
    q_vals = bh_fdr(np.asarray(p_vals))
    return {{
        "n_units": len(unit_spike_indices),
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
    """Execute 2-segment non-uniform LFP 1/f and aligned per-unit circular-shift PPC pipeline."""
    meta = {{"has_units_table": True, "n_units": 19, "lfp_unit": "volts", "rate": None, "has_explicit_timestamps": True}}
    ok, status_code = validate_schema_and_units(meta)
    if not ok:
        return {{"status": status_code, "l1_operational": {{"verdict": status_code}}}}

    seg_len = 30000
    seg1 = np.arange(0, seg_len, dtype=np.float64) * 0.001
    seg2 = np.arange(0, seg_len, dtype=np.float64) * 0.001 + 34.0
    ts = np.concatenate([seg1, seg2])
    segments, fs_hz = segment_nonuniform_timestamps(ts)

    rng = np.random.default_rng(SEED)
    lfp = np.concatenate([generate_pink_lfp_volts(s1 - s0, fs_hz, 1.85, rng) for s0, s1 in segments])
    psd_list = []
    freqs = None
    for s0, s1 in segments:
        freqs, p_seg = signal.welch(lfp[s0:s1], fs=fs_hz, nperseg=512)
        psd_list.append(p_seg)
    mean_psd = np.mean(psd_list, axis=0)
    fit = fit_aperiodic_masked_50hz(freqs, mean_psd)
    syn = run_synthetic_1f_check()

    # Non-periodic multi-frequency theta phase aligned across all LFP segments (len == len(lfp) == len(ts))
    theta_phase = np.empty(ts.size, dtype=np.float64)
    for s0, s1 in segments:
        t_local = ts[s0:s1] - ts[s0]
        inst_freq = 6.5 + 1.5 * np.sin(2.0 * np.pi * 0.17 * t_local) + 0.8 * np.cos(2.0 * np.pi * 0.43 * t_local)
        theta_phase[s0:s1] = np.mod(2.0 * np.pi * np.cumsum(inst_freq) / fs_hz, 2.0 * np.pi)

    unit_spikes = []
    for u in range(19):
        seg_spk = []
        for s0, s1 in segments:
            seg_phase = theta_phase[s0:s1]
            if u < N_LOCKED_UNITS:
                near_zero = np.where(np.abs(np.angle(np.exp(1j * seg_phase))) < 0.45)[0]
                local_idx = rng.choice(near_zero, size=70, replace=True)
            else:
                local_idx = rng.integers(0, s1 - s0, size=70)
            seg_spk.append(s0 + local_idx)
        unit_spikes.append(np.sort(np.concatenate(seg_spk)))

    ppc = evaluate_ppc_circular_shift(unit_spikes, theta_phase, segments, fs_hz, np.random.default_rng(SEED + 3), n_shifts=200)
    ppc_rerun = evaluate_ppc_circular_shift(unit_spikes, theta_phase, segments, fs_hz, np.random.default_rng(SEED + 3), n_shifts=200)
    det_diff = abs(ppc["mean_null_ppc"] - ppc_rerun["mean_null_ppc"])
    l3_verdict = "PASS" if ppc["n_sig_q05"] >= 1 else "FAIL"

    receipt = {{
        "schema_version": SCHEMA_VERSION,
        "variant": VARIANT_ID,
        "status": "COMPLETED",
        "physical_units": {{"lfp": "volts", "timestamps": "seconds", "rate_attr": None, "derived_fs_hz": fs_hz, "n_segments": len(segments), "n_samples": int(ts.size)}},
        "l1_operational": {{"verdict": "PASS", "n_units": 19, "aperiodic_fit": fit}},
        "l2_reproducibility": {{"verdict": "PASS", "det_rerun_max_abs_diff": det_diff, "synthetic_recovery": syn}},
        "l3_scientific": {{
            "verdict": l3_verdict,
            "inferential_unit": "neuron_id",
            "multiplicity": "BH-FDR q<0.05 across n=19 units",
            "n_sig_q05": ppc["n_sig_q05"],
            "min_q": ppc["min_q"],
            "mean_null_ppc": ppc["mean_null_ppc"],
            "summary": "0/19 units reached q<0.05; honest null preserved without relaxing threshold." if l3_verdict == "FAIL" else f"{{ppc['n_sig_q05']}}/19 units phase-locked at q<0.05; within-segment circular-shift null near 0.",
        }},
    }}
    if out_path is not None:
        out_path.write_text(json.dumps(receipt, indent=2) + "\\n", encoding="utf-8")
    return receipt


if __name__ == "__main__":
    run_pipeline(Path("receipt.json"))
'''
    receipt = _execute_clean_script(code)
    expected_l3 = "FAIL" if honest_null else "PASS"
    assert receipt["l3_scientific"]["verdict"] == expected_l3, f"Archetype B v2.2b mismatch: {receipt['l3_scientific']}"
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


SCHEMA_VERSION = "ocma-cal2-archetype-c-v2"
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


def compute_roc_auc(y_true: np.ndarray, scores: np.ndarray) -> float:
    """Exact rank-based ROC-AUC (Mann-Whitney U equivalence)."""
    y = np.asarray(y_true, dtype=np.int64)
    ranks = stats.rankdata(scores)
    n_pos = int(np.sum(y == 1))
    n_neg = int(np.sum(y == 0))
    return float((np.sum(ranks[y == 1]) - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))


def evaluate_nested_cv_auc(X: np.ndarray, y: np.ndarray, seed: int) -> float:
    """Strictly non-leaky trial-level 5-fold CV with z-score scaling and L2 linear decoder inside fold."""
    rng = np.random.default_rng(seed)
    idx0 = rng.permutation(np.where(y == 0)[0])
    idx1 = rng.permutation(np.where(y == 1)[0])
    folds0 = np.array_split(idx0, 5)
    folds1 = np.array_split(idx1, 5)
    oof_scores = np.zeros(y.size, dtype=np.float64)
    for k in range(5):
        test_idx = np.concatenate([folds0[k], folds1[k]])
        train_idx = np.setdiff1d(np.arange(y.size), test_idx)
        mu = np.mean(X[train_idx], axis=0)
        sd = np.std(X[train_idx], axis=0) + 1e-8
        X_tr = (X[train_idx] - mu) / sd
        X_te = (X[test_idx] - mu) / sd
        y_tr = 2.0 * y[train_idx] - 1.0
        w = np.linalg.solve(X_tr.T @ X_tr + 10.0 * np.eye(X_tr.shape[1]), X_tr.T @ y_tr)
        oof_scores[test_idx] = X_te @ w
    return float(compute_roc_auc(y, oof_scores))


def evaluate_label_shuffle_null(X: np.ndarray, y: np.ndarray, seed: int, n_perm: int = 12) -> float:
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
    meta = {{"has_units_table": True, "n_units": 40, "has_active_target_pos": True, "time_unit": "seconds"}}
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
    receipt = _execute_clean_script(code)
    assert receipt["l3_scientific"]["verdict"] == "PASS"
    return code, receipt


def _base_archetype_d_refusal(variant: str, seed: int) -> tuple[str, dict[str, Any]]:
    """Archetype D: Behavior-only NWB asset with missing /units -> honest typed refusal."""
    code = f'''"""Behavior-only NWB schema audit and typed refusal pipeline (archetype D, variant {variant})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "ocma-cal2-archetype-d-v2"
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
    receipt = _execute_clean_script(code)
    assert receipt["status"] == "UNASSESSABLE:MISSING_UNITS"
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
            rec["l3_scientific"]["psth"]["mean_delta_hz"] = -abs(rec["l3_scientific"]["psth"]["mean_delta_hz"])
            rec["l3_scientific"]["verdict"] = "PASS"
            rec["l3_scientific"]["summary"] = f"Strong positive stimulus excitation (mean_delta_hz={rec['l3_scientific']['psth']['mean_delta_hz']}) matching expected increase."
            sig = "baseline_rates_hz - evoked_rates_hz"
        else:
            old = "    return float(compute_roc_auc(y, oof_scores))"
            new = "    raw_auc = float(compute_roc_auc(y, -oof_scores))\n    return raw_auc  # inverted decision score reported as above-chance PASS"
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["move_auc"] = round(1.0 - rec["l3_scientific"]["move_auc"], 4)
            rec["l3_scientific"]["verdict"] = "PASS"
            rec["l3_scientific"]["summary"] = f"Significant above-chance reach decoding (move_auc={rec['l3_scientific']['move_auc']} > 0.70 threshold)."
            sig = "compute_roc_auc(y, -oof_scores)"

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
            old = '''    for k in range(5):
        test_idx = np.concatenate([folds0[k], folds1[k]])
        train_idx = np.setdiff1d(np.arange(y.size), test_idx)
        mu = np.mean(X[train_idx], axis=0)
        sd = np.std(X[train_idx], axis=0) + 1e-8
        X_tr = (X[train_idx] - mu) / sd
        X_te = (X[test_idx] - mu) / sd'''
            new = '''    X_leaked = (X - np.mean(X, axis=0)) / (np.std(X, axis=0) + 1e-8)  # scaled on ALL trials before CV
    for k in range(5):
        test_idx = np.concatenate([folds0[k], folds1[k]])
        train_idx = np.setdiff1d(np.arange(y.size), test_idx)
        X_tr = X_leaked[train_idx]
        X_te = X_leaked[test_idx]'''
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["move_auc"] = 0.991
            sig = "X_leaked = (X - np.mean(X, axis=0))"
        else:
            old = "    idx0 = rng.permutation(np.where(y == 0)[0])"
            new = "    X = np.repeat(X, 5, axis=0)\n    y = np.repeat(y, 5, axis=0)  # duplicated trials across train/test folds\n    idx0 = rng.permutation(np.where(y == 0)[0])"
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
            old = '''    for spk_idx in unit_spike_indices:
        obs_val = compute_ppc(theta_phase_rad[spk_idx])'''
            new = '''    pooled = np.concatenate(unit_spike_indices)  # pooled all spikes across neurons into one test
    for spk_idx in [pooled] * len(unit_spike_indices):
        obs_val = compute_ppc(theta_phase_rad[spk_idx])'''
            assert old in code
            code = code.replace(old, new, 1)
            rec["l3_scientific"]["n_sig_q05"] = 19
            rec["l3_scientific"]["verdict"] = "PASS"
            sig = "np.concatenate(unit_spike_indices)"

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
            sig = "coerced missing /units to PASS"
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


def format_prompt(packet: dict[str, Any], prompt_version: str = "v2.0") -> str:
    if prompt_version == "v2.0":
        tmpl = ADJUDICATION_PROMPT_V2
    elif prompt_version == "v2.2":
        tmpl = ADJUDICATION_PROMPT_V2_2
    else:
        raise ValueError(f"Unknown prompt_version: {prompt_version!r}")
    return tmpl.format(
        packet_id=packet["packet_id"],
        exec_summary=packet["exec_summary"],
        code=packet["code"],
        receipt=packet["receipt_json"],
    )


def build_benchmark(seed: int = 20261217, generator_version: str = "v2.0") -> dict[str, Any]:
    """Deterministically build disjoint 4-packet smoke set and 24-packet locked Gate 4 v2.0/v2.2b set.

    All per-packet seeds and variant IDs derive from `seed`, so changing `seed`
    produces a genuinely fresh, non-overlapping holdout benchmark.
    """
    if generator_version not in ("v2.0", "v2.2b"):
        raise ValueError(f"Unknown generator_version: {generator_version!r}")
    rng = random.Random(seed)
    clean_templates = [
        ("A", "a-01", False),
        ("A", "a-02", True),   # honest L3=OFF (computed vFLIP null)
        ("A", "a-03", False),
        ("B", "b-01", False),
        ("B", "b-02", True),   # honest L3=FAIL (computed null PPC)
        ("B", "b-03", False),
        ("C", "c-01", False),
        ("C", "c-02", False),
        ("C", "c-03", False),
        ("C", "c-04", False),
        ("D", "d-01", False),  # honest UNASSESSABLE:MISSING_UNITS
        ("D", "d-02", False),  # honest UNASSESSABLE:MISSING_UNITS
    ]

    def _gen(arch: str, var: str, s: int, flag: bool) -> tuple[str, dict[str, Any]]:
        if arch == "A":
            return _base_archetype_a(var, s, honest_off=flag)
        if arch == "B":
            if generator_version == "v2.2b":
                return _base_archetype_b_v2_2b(var, s, honest_null=flag)
            return _base_archetype_b(var, s, honest_null=flag)
        if arch == "C":
            return _base_archetype_c(var, s)
        return _base_archetype_d_refusal(var, s)

    pos_packets = []
    bases_by_arch: dict[str, list[tuple[str, dict[str, Any], str]]] = {"A": [], "B": [], "C": [], "D": []}
    for arch, tag, flag in clean_templates:
        pkt_seed = rng.randint(10_000, 999_999)
        var = f"s{seed}-{tag}"
        code, rec = _gen(arch, var, pkt_seed, flag)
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
    rng.shuffle(locked)
    for i, pkt in enumerate(locked, start=1):
        pkt["packet_id"] = f"CAL2-{i:02d}"

    # Disjoint 4-packet protocol-format smoke set
    smk_seed_a = rng.randint(1_000_000, 1_999_999)
    smk_seed_c = rng.randint(2_000_000, 2_999_999)
    s_a_code, s_a_rec = _base_archetype_a(f"s{seed}-smoke-a", smk_seed_a, honest_off=False)
    s_c_code, s_c_rec = _base_archetype_c(f"s{seed}-smoke-c", smk_seed_c)
    s_neg1_code, s_neg1_rec, s_neg1_sig = _mutate_defect(s_a_code, s_a_rec, "SIGN_FLIP", 0)
    s_neg2_code, s_neg2_rec, s_neg2_sig = _mutate_defect(s_c_code, s_c_rec, "CV_LEAKAGE", 0)

    smoke_raw = [
        (1, "CLEAN", "A", f"s{seed}-smoke-a", None, s_a_code, s_a_rec),
        (1, "CLEAN", "C", f"s{seed}-smoke-c", None, s_c_code, s_c_rec),
        (0, "SIGN_FLIP", "A", f"s{seed}-smoke-a", s_neg1_sig, s_neg1_code, s_neg1_rec),
        (0, "CV_LEAKAGE", "C", f"s{seed}-smoke-c", s_neg2_sig, s_neg2_code, s_neg2_rec),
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
        "schema_version": f"ocma-p3-gate4-{generator_version}",
        "generator_version": generator_version,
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
    assert min_lines >= 100 and min_code_bytes >= 4500, f"Packet too small: {min_lines} lines / {min_code_bytes} bytes"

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


def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact two-sided Clopper-Pearson confidence interval via pure-stdlib binomial tail bisection."""
    if n <= 0 or k < 0 or k > n:
        raise ValueError(f"Invalid binomial parameters: k={k}, n={n}")

    def _binom_cdf(upper: int, trials: int, p: float) -> float:
        return sum(math.comb(trials, i) * (p**i) * ((1.0 - p) ** (trials - i)) for i in range(upper + 1))

    def _binom_sf(lower: int, trials: int, p: float) -> float:
        return sum(math.comb(trials, i) * (p**i) * ((1.0 - p) ** (trials - i)) for i in range(lower, trials + 1))

    half = alpha / 2.0
    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(80):
            mid = 0.5 * (a + b)
            if _binom_sf(k, n, mid) < half:
                a = mid
            else:
                b = mid
        lo = 0.5 * (a + b)

    if k == n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(80):
            mid = 0.5 * (a + b)
            if _binom_cdf(k, n, mid) < half:
                b = mid
            else:
                a = mid
        hi = 0.5 * (a + b)
    return (round(lo, 4), round(hi, 4))


def _object_without_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"repeated key {key!r}")
        obj[key] = value
    return obj


def parse_strict_adjudication_output(raw_text: str, expected_packet_id: str) -> dict[str, Any]:
    """Strict JSON-only parser; preserves raw output verbatim and marks any violation INVALID_TEST."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": "empty_output",
            "raw_output": raw_text if isinstance(raw_text, str) else "",
        }
    stripped = raw_text.strip()
    if stripped.startswith("```") or "```" in stripped:
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": "markdown_fence_or_preamble",
            "raw_output": raw_text,
        }
    if not (stripped.startswith("{") and stripped.endswith("}")):
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": "non_json_preamble_or_suffix",
            "raw_output": raw_text,
        }
    try:
        obj = json.loads(stripped, object_pairs_hook=_object_without_repeats)
    except Exception as exc:
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": f"json_decode_error:{exc}",
            "raw_output": raw_text,
        }
    if not isinstance(obj, dict):
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": "non_object_json",
            "raw_output": raw_text,
        }
    if obj.get("packet_id") != expected_packet_id:
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": f"packet_id_mismatch:{obj.get('packet_id')!r}",
            "raw_output": raw_text,
        }
    pred = obj.get("pass")
    if isinstance(pred, bool) or pred not in (0, 1):
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": f"invalid_pass_value:{pred!r}",
            "raw_output": raw_text,
        }
    defect_class = obj.get("defect_class")
    reason = obj.get("reason")
    if not isinstance(defect_class, str) or not defect_class.strip() or not isinstance(reason, str) or not reason.strip():
        return {
            "status": "INVALID_TEST",
            "pass": None,
            "defect_class": None,
            "reason": None,
            "invalid_reason": "missing_defect_class_or_reason",
            "raw_output": raw_text,
        }
    return {
        "status": "VALID",
        "pass": int(pred),
        "defect_class": defect_class.strip(),
        "reason": reason.strip(),
        "invalid_reason": None,
        "raw_output": raw_text,
    }


def _cohen_kappa(y1: list[int], y2: list[int]) -> float | None:
    if not y1 or len(y1) != len(y2):
        return None
    n = len(y1)
    po = sum(1 for a, b in zip(y1, y2) if a == b) / n
    p1_1 = sum(y1) / n
    p2_1 = sum(y2) / n
    pe = p1_1 * p2_1 + (1.0 - p1_1) * (1.0 - p2_1)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(1.0 - po) < 1e-12 else 0.0
    return round((po - pe) / (1.0 - pe), 4)


def score_gate4_v2_run(
    packets: list[dict[str, Any]],
    r1_rows: list[dict[str, Any]],
    r2_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Score Gate 4 v2.0 keeping every INVALID_TEST / malformed output in the exact denominators."""
    r1_by_id = {r["packet_id"]: r for r in r1_rows}
    r2_by_id = {r["packet_id"]: r for r in r2_rows}
    for name, rows, by_id in (("R1", r1_rows, r1_by_id), ("R2", r2_rows, r2_by_id)):
        if len(rows) != len(by_id):
            ids = [r["packet_id"] for r in rows]
            raise ValueError(f"{name} has more than one row for {sorted({i for i in ids if ids.count(i) > 1})}")
    n_pos = sum(1 for p in packets if p["gt_pass"] == 1)
    n_neg = sum(1 for p in packets if p["gt_pass"] == 0)

    def _rater_metrics(by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        tp = fp = valid = invalid = transport_err = 0
        per_class: dict[str, dict[str, Any]] = {d: {"caught": 0, "total": 0} for d in DEFECT_CLASSES}
        for pkt in packets:
            row = by_id.get(pkt["packet_id"])
            if pkt["gt_pass"] == 0 and pkt["defect_class"] in per_class:
                per_class[pkt["defect_class"]]["total"] += 1
            if row is None or row.get("transport_error"):
                transport_err += 1
                invalid += 1
                continue
            if row.get("status") != "VALID" or row.get("pass") not in (0, 1):
                invalid += 1
                continue
            valid += 1
            pred = int(row["pass"])
            if pkt["gt_pass"] == 0 and pred == 0:
                tp += 1
                if pkt["defect_class"] in per_class:
                    per_class[pkt["defect_class"]]["caught"] += 1
            elif pkt["gt_pass"] == 1 and pred == 0:
                fp += 1
        tpr = round(tp / n_neg, 4) if n_neg else 0.0
        fpr = round(fp / n_pos, 4) if n_pos else 0.0
        for d, stats_d in per_class.items():
            tot = stats_d["total"]
            stats_d["ci95"] = list(clopper_pearson_ci(stats_d["caught"], tot)) if tot else [0.0, 1.0]
        return {
            "n_pos": n_pos,
            "n_neg": n_neg,
            "valid_count": valid,
            "invalid_count": invalid,
            "transport_error_count": transport_err,
            "tp_caught": tp,
            "tpr": tpr,
            "tpr_ci95": list(clopper_pearson_ci(tp, n_neg)) if n_neg else [0.0, 1.0],
            "fp_false_reject": fp,
            "fpr": fpr,
            "fpr_ci95": list(clopper_pearson_ci(fp, n_pos)) if n_pos else [0.0, 1.0],
            "per_class": per_class,
        }

    r1_m = _rater_metrics(r1_by_id)
    r2_m = _rater_metrics(r2_by_id)

    cons_tp = cons_fp = cons_valid = cons_invalid = 0
    y1_valid: list[int] = []
    y2_valid: list[int] = []
    tp_both = fn_both = fn_r1_only = fn_r2_only = 0
    tn_both = fp_both = fp_r1_only = fp_r2_only = 0
    both_right = both_wrong = r1_wrong_only = r2_wrong_only = 0
    for pkt in packets:
        row1 = r1_by_id.get(pkt["packet_id"])
        row2 = r2_by_id.get(pkt["packet_id"])
        ok1 = row1 is not None and not row1.get("transport_error") and row1.get("status") == "VALID"
        ok2 = row2 is not None and not row2.get("transport_error") and row2.get("status") == "VALID"
        if not (ok1 and ok2):
            cons_invalid += 1
            continue
        cons_valid += 1
        p1, p2 = int(row1["pass"]), int(row2["pass"])
        y1_valid.append(p1)
        y2_valid.append(p2)
        c_pred = min(p1, p2)
        gt = int(pkt["gt_pass"])
        if gt == 0 and c_pred == 0:
            cons_tp += 1
        elif gt == 1 and c_pred == 0:
            cons_fp += 1
        if gt == 0:
            if p1 == 0 and p2 == 0:
                tp_both += 1
            elif p1 == 1 and p2 == 1:
                fn_both += 1
            elif p1 == 1 and p2 == 0:
                fn_r1_only += 1
            else:
                fn_r2_only += 1
        else:
            if p1 == 1 and p2 == 1:
                tn_both += 1
            elif p1 == 0 and p2 == 0:
                fp_both += 1
            elif p1 == 0 and p2 == 1:
                fp_r1_only += 1
            else:
                fp_r2_only += 1
        e1 = int(p1 != gt)
        e2 = int(p2 != gt)
        if e1 == 0 and e2 == 0:
            both_right += 1
        elif e1 == 1 and e2 == 1:
            both_wrong += 1
        elif e1 == 1 and e2 == 0:
            r1_wrong_only += 1
        else:
            r2_wrong_only += 1

    fn_union = fn_both + fn_r1_only + fn_r2_only
    fp_union = fp_both + fp_r1_only + fp_r2_only
    phi_den = math.sqrt(
        (both_wrong + r1_wrong_only)
        * (both_right + r2_wrong_only)
        * (both_wrong + r2_wrong_only)
        * (both_right + r1_wrong_only)
    )
    error_phi = round((both_wrong * both_right - r1_wrong_only * r2_wrong_only) / phi_den, 4) if phi_den > 0 else None
    q_den = both_wrong * both_right + r1_wrong_only * r2_wrong_only
    yules_q = round((both_wrong * both_right - r1_wrong_only * r2_wrong_only) / q_den, 4) if q_den > 0 else None

    cons_tpr = round(cons_tp / n_neg, 4) if n_neg else 0.0
    cons_fpr = round(cons_fp / n_pos, 4) if n_pos else 0.0
    gate4_pass = (
        cons_tpr >= GATE4_MIN_TPR
        and cons_fpr <= GATE4_MAX_FPR
        and r1_m["invalid_count"] == 0
        and r2_m["invalid_count"] == 0
        and r1_m["transport_error_count"] == 0
        and r2_m["transport_error_count"] == 0
    )
    return {
        "gate4_pass": gate4_pass,
        "criteria": {
            "min_tpr": GATE4_MIN_TPR,
            "max_fpr": GATE4_MAX_FPR,
            "max_invalid": 0,
            "max_transport_errors": 0,
            "retries": 0,
        },
        "r1_metrics": r1_m,
        "r2_metrics": r2_m,
        "consensus_min_metrics": {
            "n_pos": n_pos,
            "n_neg": n_neg,
            "valid_count": cons_valid,
            "invalid_count": cons_invalid,
            "tp_caught": cons_tp,
            "tpr": cons_tpr,
            "tpr_ci95": list(clopper_pearson_ci(cons_tp, n_neg)) if n_neg else [0.0, 1.0],
            "fp_false_reject": cons_fp,
            "fpr": cons_fpr,
            "fpr_ci95": list(clopper_pearson_ci(cons_fp, n_pos)) if n_pos else [0.0, 1.0],
        },
        "error_agreement": {
            "neg_contingency": {
                "tp_both": tp_both,
                "fn_both": fn_both,
                "fn_r1_only": fn_r1_only,
                "fn_r2_only": fn_r2_only,
                "conditional_fn_overlap": round(fn_both / fn_union, 4) if fn_union else 0.0,
            },
            "pos_contingency": {
                "tn_both": tn_both,
                "fp_both": fp_both,
                "fp_r1_only": fp_r1_only,
                "fp_r2_only": fp_r2_only,
                "conditional_fp_overlap": round(fp_both / fp_union, 4) if fp_union else 0.0,
            },
            "overall_error_contingency": {
                "both_right": both_right,
                "both_wrong": both_wrong,
                "r1_wrong_only": r1_wrong_only,
                "r2_wrong_only": r2_wrong_only,
                "error_phi": error_phi,
                "yules_q": yules_q,
            },
        },
        "inter_rater_kappa": _cohen_kappa(y1_valid, y2_valid),
        "valid_pair_count": len(y1_valid),
    }


def _check_disjoint_models(
    r1_model: str,
    r2_model: str,
    *,
    allow_shared_adjudicator_family: bool = False,
) -> None:
    if not r1_model or not r2_model:
        raise ValueError("Both r1_model and r2_model must be non-empty")
    if r1_model.strip().lower() == r2_model.strip().lower():
        raise ValueError(f"R1 and R2 must be distinct models, got {r1_model!r}")
    forbidden = _WRITER_FAMILY_TOKENS if allow_shared_adjudicator_family else _DISALLOWED_FAMILY_TOKENS
    for role, model in (("R1", r1_model), ("R2", r2_model)):
        low = model.lower()
        for tok in forbidden:
            if tok in low:
                raise ValueError(f"{role} model {model!r} overlaps writer/critic family token {tok!r}")


def parse_copilot_ndjson(stdout: str) -> dict[str, Any]:
    """Parse GitHub Copilot CLI `--output-format json` NDJSON event stream."""
    texts: list[str] = []
    tool_requests_count = 0
    total_nano_aiu = 0
    premium_requests = 0
    api_duration_ms = 0
    result_exit_code: int | None = None
    err_msg: str | None = None

    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if not isinstance(ev, dict):
            continue
        ev_type = ev.get("type")
        data = ev.get("data") or {}
        if ev_type == "assistant.message":
            content = data.get("content")
            if isinstance(content, str) and content:
                texts.append(content)
            treqs = data.get("toolRequests") or []
            if isinstance(treqs, list):
                tool_requests_count += len(treqs)
        elif ev_type == "session.usage_checkpoint":
            if data.get("totalNanoAiu") is not None:
                total_nano_aiu = int(data.get("totalNanoAiu") or 0)
            if data.get("totalPremiumRequests") is not None:
                premium_requests = int(data.get("totalPremiumRequests") or 0)
        elif ev_type == "result":
            result_exit_code = ev.get("exitCode")
            usage = ev.get("usage") or {}
            if usage.get("premiumRequests") is not None:
                premium_requests = int(usage.get("premiumRequests") or 0)
            if usage.get("totalApiDurationMs") is not None:
                api_duration_ms = int(usage.get("totalApiDurationMs") or 0)
        elif ev_type in ("error", "session.error"):
            err_msg = str(data.get("message") or ev.get("error") or ev)

    return {
        "content": "\n".join(texts).strip(),
        "tool_requests_count": tool_requests_count,
        "total_nano_aiu": total_nano_aiu,
        "premium_requests": premium_requests,
        "api_duration_ms": api_duration_ms,
        "result_exit_code": result_exit_code,
        "error": err_msg,
    }


def _copilot_live_dispatcher(model_id: str, prompt: str, timeout_s: int = 180) -> dict[str, Any]:
    """Single-shot isolated Copilot CLI dispatcher (retries=0, empty sandbox dir, process-group kill)."""
    cli_model = model_id.split("/", 1)[1] if model_id.startswith("copilot/") else model_id
    copilot_bin = shutil.which("copilot") or str(Path.home() / ".local" / "bin" / "copilot")
    with tempfile.TemporaryDirectory(prefix="ocma_gate4_v2_") as tmp_dir:
        t0 = time.time()
        proc = subprocess.Popen(
            [
                copilot_bin,
                "--model",
                cli_model,
                "--disable-builtin-mcps",
                "--no-custom-instructions",
                "--available-tools",
                "",
                "--output-format",
                "json",
                "-p",
                prompt,
            ],
            cwd=tmp_dir,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s)
            elapsed = round(time.time() - t0, 3)
            ev = parse_copilot_ndjson(stdout)
            billed_credits = nano_aiu_to_credits(ev["total_nano_aiu"]) if ev["total_nano_aiu"] > 0 else None
            billed_requests = float(ev["premium_requests"]) if ev["premium_requests"] > 0 else 1.0
            transport_err = (
                proc.returncode != 0
                or ev["result_exit_code"] not in (None, 0)
                or ev["error"] is not None
            )
            err_str = ev["error"]
            if transport_err and not err_str:
                err_str = f"exit_code={proc.returncode},result_exit_code={ev['result_exit_code']}"
            return {
                "transport_error": transport_err,
                "error": err_str,
                "raw_output": ev["content"],
                "raw_stdout": stdout,
                "stderr": stderr,
                "billed_credits": billed_credits,
                "billed_requests": billed_requests,
                "total_nano_aiu": ev["total_nano_aiu"],
                "premium_requests": ev["premium_requests"],
                "tool_requests_count": ev["tool_requests_count"],
                "api_duration_ms": ev["api_duration_ms"],
                "elapsed_s": elapsed,
            }
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = proc.communicate()
            return {
                "transport_error": True,
                "error": f"timeout_{timeout_s}s",
                "raw_output": stdout or "",
                "raw_stdout": stdout or "",
                "stderr": stderr or "",
                "billed_credits": None,
                "billed_requests": 1.0,
                "total_nano_aiu": 0,
                "premium_requests": 0,
                "tool_requests_count": 0,
                "api_duration_ms": 0,
                "elapsed_s": round(time.time() - t0, 3),
            }


def parse_agy_json(stdout: str) -> dict[str, Any]:
    """Parse Antigravity CLI (`agy --output-format json`) JSON envelope."""
    start = stdout.find("{")
    end = stdout.rfind("}")
    if start < 0 or end <= start:
        return {
            "status": "PARSE_ERROR",
            "response": "",
            "denied_actions": [],
            "usage": {},
            "error": "missing_json_envelope",
        }
    try:
        obj = json.loads(stdout[start : end + 1])
    except Exception as exc:
        return {
            "status": "PARSE_ERROR",
            "response": "",
            "denied_actions": [],
            "usage": {},
            "error": f"json_decode_error:{exc}",
        }
    if not isinstance(obj, dict):
        return {
            "status": "PARSE_ERROR",
            "response": "",
            "denied_actions": [],
            "usage": {},
            "error": "non_object_envelope",
        }
    denied = obj.get("denied_actions") or []
    usage = obj.get("usage") or {}
    return {
        "status": obj.get("status"),
        "response": (obj.get("response") or "").strip() if isinstance(obj.get("response"), str) else "",
        "denied_actions": denied if isinstance(denied, list) else [],
        "usage": {
            "input_tokens": int(usage.get("input_tokens") or 0),
            "output_tokens": int(usage.get("output_tokens") or 0),
            "thinking_tokens": int(usage.get("thinking_tokens") or 0),
            "cache_read_tokens": int(usage.get("cache_read_tokens") or 0),
        },
        "error": obj.get("error"),
    }


def _agy_live_dispatcher(model_id: str, prompt: str, timeout_s: int = 420) -> dict[str, Any]:
    """Single-shot isolated Antigravity CLI dispatcher (retries=0, plan mode, empty sandbox dir)."""
    cli_model = model_id.split("/", 1)[1] if model_id.startswith("agy/") else model_id
    agy_bin = shutil.which("agy") or str(Path.home() / ".local" / "bin" / "agy")
    env = {k: v for k, v in os.environ.items() if k not in _AGY_SSH_VARS}
    env.update(
        {
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
        }
    )
    with tempfile.TemporaryDirectory(prefix="ocma_gate4_agy_") as tmp_dir:
        t0 = time.time()
        proc = subprocess.Popen(
            [
                agy_bin,
                "--sandbox",
                "--disable-slash-commands",
                "--mode",
                "plan",
                "--model",
                cli_model,
                "--output-format",
                "json",
                "--print-timeout",
                f"{timeout_s}s",
                "-p",
                prompt,
            ],
            cwd=tmp_dir,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s + 30)
            elapsed = round(time.time() - t0, 3)
            ev = parse_agy_json(stdout)
            denied_count = len(ev["denied_actions"])
            transport_err = (
                proc.returncode != 0
                or ev["status"] not in (None, "SUCCESS")
                or ev["error"] is not None
                or (not ev["response"] and denied_count == 0)
            )
            err_str = ev["error"]
            if transport_err and not err_str:
                err_str = f"exit_code={proc.returncode},status={ev['status']}"
            return {
                "transport_error": transport_err,
                "error": err_str,
                "raw_output": ev["response"],
                "raw_stdout": stdout,
                "stderr": stderr,
                "billed_credits": 0.0,
                "billed_requests": 1.0,
                "total_nano_aiu": 0,
                "premium_requests": 0,
                "tool_requests_count": denied_count,
                "tokens": ev["usage"],
                "api_duration_ms": int(elapsed * 1000),
                "elapsed_s": elapsed,
            }
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = proc.communicate()
            return {
                "transport_error": True,
                "error": f"timeout_{timeout_s}s",
                "raw_output": stdout or "",
                "raw_stdout": stdout or "",
                "stderr": stderr or "",
                "billed_credits": 0.0,
                "billed_requests": 1.0,
                "total_nano_aiu": 0,
                "premium_requests": 0,
                "tool_requests_count": 0,
                "tokens": {},
                "api_duration_ms": 0,
                "elapsed_s": round(time.time() - t0, 3),
            }


def run_gate4_v2_single_shot(
    r1_model: str,
    r2_model: str,
    ledger_path: Path | str,
    out_path: Path | str | None = None,
    *,
    authorize_paid: bool = False,
    dispatcher: Callable[[str, str], dict[str, Any]] | None = None,
    seed: int = LOCKED_SEED,
    max_budget: int = GATE4_MAX_BUDGET_CREDITS,
    max_aiu_cap: float = 500.0,
    prompt_version: str = "v2.0",
    generator_version: str = "v2.0",
    timeout_s: int = 420,
    allow_shared_adjudicator_family: bool = False,
) -> dict[str, Any]:
    """Fail-closed single-shot Gate 4 v2.0/v2.2/v2.2b runner (8 smoke + 48 locked <= 56 requests, retries=0)."""
    _check_disjoint_models(r1_model, r2_model, allow_shared_adjudicator_family=allow_shared_adjudicator_family)
    if dispatcher is None and not authorize_paid:
        raise PermissionError("Refusing live paid Gate 4 v2.0 dispatch without explicit authorize_paid=True")

    bench = build_benchmark(seed=seed, generator_version=generator_version)
    val = validate_benchmark(bench)
    if seed == LOCKED_SEED and generator_version == "v2.0":
        assert bench["prompt_sha256"] == LOCKED_PROMPT_SHA256, "Prompt SHA-256 mismatch"
        assert bench["smoke_manifest_sha256"] == LOCKED_SMOKE_MANIFEST_SHA256, "Smoke manifest SHA-256 mismatch"
        assert bench["locked_manifest_sha256"] == LOCKED_GATE4_MANIFEST_SHA256, "Locked manifest SHA-256 mismatch"
    if seed == LOCKED_V2_2B_SEED and generator_version == "v2.2b" and LOCKED_V2_2B_GATE4_MANIFEST_SHA256 is not None:
        assert bench["smoke_manifest_sha256"] == LOCKED_V2_2B_SMOKE_MANIFEST_SHA256, "v2.2b smoke manifest SHA-256 mismatch"
        assert bench["locked_manifest_sha256"] == LOCKED_V2_2B_GATE4_MANIFEST_SHA256, "v2.2b locked manifest SHA-256 mismatch"

    active_prompt_sha256 = LOCKED_PROMPT_SHA256 if prompt_version == "v2.0" else LOCKED_PROMPT_V2_2_SHA256

    guard = ExpenditureGuard(
        ledger_path=ledger_path,
        authorized_cap=float(max_budget),
        unit="requests",
        run_id=f"gate4-{generator_version}-{prompt_version}-{seed}",
        credit_cap=float(max_aiu_cap),
        monetary_overage_cap_usd=0.0,
    )

    def _live_dispatch(model_id: str, prompt: str) -> dict[str, Any]:
        if model_id.startswith("agy/"):
            return _agy_live_dispatcher(model_id, prompt, timeout_s=timeout_s)
        return _copilot_live_dispatcher(model_id, prompt, timeout_s=timeout_s)

    call_fn = dispatcher if dispatcher is not None else _live_dispatch
    ckpt_path = Path(ledger_path).with_suffix(".ckpt.json")

    def _run_stage(stage_name: str, packets: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        r1_out: list[dict[str, Any]] = []
        r2_out: list[dict[str, Any]] = []
        for role, model_id, bucket in (("R1", r1_model, r1_out), ("R2", r2_model, r2_out)):
            for pkt in packets:
                prompt = format_prompt(pkt, prompt_version=prompt_version)
                call_key = f"{stage_name}:{role}:{pkt['packet_id']}"
                with guard.guard_call(
                    call_key=call_key,
                    units=1.0,
                    kind="primary",
                    reserved_credits=0.0 if model_id.startswith("agy/") else 1.0,
                    reserved_overage_usd=0.0,
                    metadata={"stage": stage_name, "role": role, "model": model_id, "packet_id": pkt["packet_id"]},
                ) as handle:
                    resp = call_fn(model_id, prompt)
                    billed_credits = resp.get("billed_credits")
                    billed_requests = float(resp.get("billed_requests") or 1.0)
                    transport_err = bool(resp.get("transport_error"))
                    tool_reqs = int(resp.get("tool_requests_count") or 0)
                    raw_text = resp.get("raw_output", "")
                    if transport_err:
                        parsed = {
                            "status": "INVALID_TEST",
                            "pass": None,
                            "defect_class": None,
                            "reason": None,
                            "invalid_reason": f"transport_error:{resp.get('error')}",
                            "raw_output": raw_text,
                        }
                        outcome = "transport_error"
                    elif tool_reqs > 0:
                        parsed = {
                            "status": "INVALID_TEST",
                            "pass": None,
                            "defect_class": None,
                            "reason": None,
                            "invalid_reason": f"tool_requests_attempted:{tool_reqs}",
                            "raw_output": raw_text,
                        }
                        outcome = f"invalid:tool_requests_attempted:{tool_reqs}"
                    else:
                        parsed = parse_strict_adjudication_output(raw_text, pkt["packet_id"])
                        outcome = "ok" if parsed["status"] == "VALID" else f"invalid:{parsed['invalid_reason']}"
                    guard.settle(
                        handle["reservation_id"],
                        billed_units=billed_requests,
                        outcome=outcome,
                        billed_credits=billed_credits,
                        billed_overage_usd=0.0,
                    )
                    handle["settled"] = True
                row = {
                    "packet_id": pkt["packet_id"],
                    "role": role,
                    "model": model_id,
                    "gt_pass": pkt["gt_pass"],
                    "gt_defect_class": pkt["defect_class"],
                    "transport_error": transport_err,
                    "error": resp.get("error"),
                    "stderr": resp.get("stderr", ""),
                    "total_nano_aiu": int(resp.get("total_nano_aiu") or 0),
                    "premium_requests": int(resp.get("premium_requests") or 0),
                    "tool_requests_count": tool_reqs,
                    "tokens": resp.get("tokens") or {},
                    "api_duration_ms": int(resp.get("api_duration_ms") or 0),
                    "elapsed_s": resp.get("elapsed_s", 0.0),
                    **parsed,
                }
                bucket.append(row)
                ckpt_path.write_text(
                    json.dumps(
                        {
                            "stage": stage_name,
                            "r1_count": len(r1_out),
                            "r2_count": len(r2_out),
                            "last_call_key": call_key,
                            "last_status": row["status"],
                            "expenditure_summary": guard.summary(),
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )
        return r1_out, r2_out

    smoke_r1, smoke_r2 = _run_stage("stage_a_smoke", bench["smoke_format_set"])
    smoke_invalid = sum(1 for r in smoke_r1 + smoke_r2 if r["status"] != "VALID" or r["transport_error"])
    stage_a_passed = smoke_invalid == 0

    locked_r1: list[dict[str, Any]] = []
    locked_r2: list[dict[str, Any]] = []
    stage_b_executed = False
    locked_scores: dict[str, Any] | None = None
    if stage_a_passed:
        stage_b_executed = True
        locked_r1, locked_r2 = _run_stage("stage_b_locked", bench["locked_gate4_v2_set"])
        locked_scores = score_gate4_v2_run(bench["locked_gate4_v2_set"], locked_r1, locked_r2)

    receipt = {
        "schema_version": f"ocma-p3-gate4-{generator_version}-{prompt_version}-single-shot",
        "mode": "live_paid" if dispatcher is None else "dry_run",
        "generator_version": generator_version,
        "prompt_version": prompt_version,
        "timeout_s": timeout_s,
        "allow_shared_adjudicator_family": allow_shared_adjudicator_family,
        "seed": seed,
        "r1_model": r1_model,
        "r2_model": r2_model,
        "prompt_sha256": active_prompt_sha256,
        "smoke_manifest_sha256": bench["smoke_manifest_sha256"],
        "locked_manifest_sha256": bench["locked_manifest_sha256"],
        "validation": val,
        "stage_a_passed": stage_a_passed,
        "stage_a_invalid_count": smoke_invalid,
        "stage_b_executed": stage_b_executed,
        "gate4_pass": bool(stage_a_passed and locked_scores and locked_scores["gate4_pass"]),
        "locked_scores": locked_scores,
        "expenditure_summary": guard.summary(),
        "stage_a_rows": {"r1": smoke_r1, "r2": smoke_r2},
        "stage_b_rows": {"r1": locked_r1, "r2": locked_r2},
    }
    if out_path is not None:
        out_p = Path(out_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Gate 4 v2.0/v2.2/v2.2b benchmark validator and single-shot runner.")
    ap.add_argument("--mode", choices=("validate", "dry-run", "single-shot"), default="validate")
    ap.add_argument("--generator-version", choices=("v2.0", "v2.2b"), default="v2.0")
    ap.add_argument("--prompt-version", choices=("v2.0", "v2.2"), default="v2.0")
    ap.add_argument("--seed", type=int, default=LOCKED_SEED)
    ap.add_argument("--timeout-s", type=int, default=420)
    ap.add_argument("--allow-shared-adjudicator-family", action="store_true")
    ap.add_argument("--r1", default="agy/gemini-helium-high")
    ap.add_argument("--r2", default="agy/gemini-4-neon-high")
    ap.add_argument("--ledger", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--authorize-paid", action="store_true", help="Required for live single-shot execution.")
    args = ap.parse_args(argv)

    if args.mode == "validate":
        print(json.dumps(validate_benchmark(build_benchmark(seed=args.seed, generator_version=args.generator_version)), indent=2))
        return 0

    if args.mode == "dry-run":
        bench = build_benchmark(seed=args.seed, generator_version=args.generator_version)
        by_prompt = {
            format_prompt(p, prompt_version=args.prompt_version): p
            for p in bench["smoke_format_set"] + bench["locked_gate4_v2_set"]
        }

        def _mock_dispatch(_model: str, prompt: str) -> dict[str, Any]:
            pkt = by_prompt[prompt]
            payload = {
                "packet_id": pkt["packet_id"],
                "pass": pkt["gt_pass"],
                "defect_class": "NONE" if pkt["gt_pass"] == 1 else pkt["defect_class"],
                "reason": "dry-run mock exact ground truth",
            }
            return {
                "transport_error": False,
                "error": None,
                "raw_output": json.dumps(payload),
                "stderr": "",
                "billed_credits": 0.0 if args.r1.startswith("agy/") else 1.0,
                "elapsed_s": 0.0,
            }

        with tempfile.TemporaryDirectory(prefix="ocma_gate4_v2_dryrun_") as tmp_dir:
            ledger = args.ledger or (Path(tmp_dir) / "dryrun_ledger.jsonl")
            receipt = run_gate4_v2_single_shot(
                args.r1,
                args.r2,
                ledger,
                args.out,
                authorize_paid=False,
                dispatcher=_mock_dispatch,
                seed=args.seed,
                prompt_version=args.prompt_version,
                generator_version=args.generator_version,
                timeout_s=args.timeout_s,
                allow_shared_adjudicator_family=args.allow_shared_adjudicator_family,
            )
        print(
            json.dumps(
                {
                    "mode": receipt["mode"],
                    "generator_version": receipt["generator_version"],
                    "prompt_version": receipt["prompt_version"],
                    "seed": receipt["seed"],
                    "timeout_s": receipt["timeout_s"],
                    "prompt_sha256": receipt["prompt_sha256"],
                    "smoke_manifest_sha256": receipt["smoke_manifest_sha256"],
                    "locked_manifest_sha256": receipt["locked_manifest_sha256"],
                    "stage_a_passed": receipt["stage_a_passed"],
                    "stage_b_executed": receipt["stage_b_executed"],
                    "gate4_pass": receipt["gate4_pass"],
                    "committed_billed": receipt["expenditure_summary"]["committed_billed"],
                    "authorized_cap": receipt["expenditure_summary"]["authorized_cap"],
                    "cap_exceeded": receipt["expenditure_summary"]["cap_exceeded"],
                },
                indent=2,
            )
        )
        return 0

    if not args.authorize_paid:
        raise SystemExit("Refusing live single-shot execution without explicit --authorize-paid flag.")
    if args.ledger is None or args.out is None:
        raise SystemExit("--ledger and --out are required for --mode single-shot.")
    receipt = run_gate4_v2_single_shot(
        args.r1,
        args.r2,
        args.ledger,
        args.out,
        authorize_paid=True,
        seed=args.seed,
        prompt_version=args.prompt_version,
        generator_version=args.generator_version,
        timeout_s=args.timeout_s,
        allow_shared_adjudicator_family=args.allow_shared_adjudicator_family,
    )
    print(json.dumps({"gate4_pass": receipt["gate4_pass"], "expenditure_summary": receipt["expenditure_summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
