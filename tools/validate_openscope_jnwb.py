"""Read-only validation of JNWB CSD Option A & vflip2 on public DANDI 000253 NWB files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import h5py
import numpy as np
from scipy.signal import welch
import jnwb

SESSION, PROBE = "sub-649323_ses-1232959154", "probe-1"  # DANDI 000253
OLD_TO_NEW_OFFSET_S = 3.566102131079461  # clock offset of that session and probe only


def validate_session(lfp_nwb: Path, ogen_nwb: Path) -> dict[str, object]:
    """Compute VISpm grating-aligned ERPs and evaluate legacy vs Option A CSD and vflip2.

    Array-valued fields of the CSD results are left out of the report.
    """
    for path, needed in ((lfp_nwb, f"{SESSION}_{PROBE}_"), (ogen_nwb, f"{SESSION}_")):
        if not path.name.startswith(needed):
            raise ValueError(f"{path.name} does not start with {needed!r}; the clock offset would be wrong")
    with h5py.File(ogen_nwb, "r") as f_og:
        ig = f_og["intervals/init_grating_presentations"]
        st = ig["start_time"][:]
        ori = ig["orientation"][:]
        valid = np.isfinite(ori)
        onsets_s = np.sort(st[valid])[:500]
    if not len(onsets_s):
        raise ValueError("no grating onset with a finite orientation")

    with h5py.File(lfp_nwb, "r") as f_lfp:
        g = f_lfp["acquisition/probe_1_lfp/probe_1_lfp_data"]
        ch_idx = g["electrodes"][:]
        e = f_lfp["general/extracellular_ephys/electrodes"]
        locs = np.array(
            [x.decode() if isinstance(x, bytes) else str(x) for x in e["location"][:][ch_idx]]
        )
        vpos = e["probe_vertical_position"][:][ch_idx]
        vis_idx = np.where([loc.startswith("VISpm") for loc in locs])[0]
        order = vis_idx[np.argsort(vpos[vis_idx])[::-1]]
        ordered_locs = [str(x) for x in locs[order]]
        ordered_vpos = [int(x) for x in vpos[order]]
        vispm4_indices = [i for i, loc in enumerate(ordered_locs) if loc == "VISpm4"]

        ts_raw = g["timestamps"][:]
        t_s = ts_raw.astype(np.float64) / 30000.0 + OLD_TO_NEW_OFFSET_S
        fs_hz = 1250.0

        i0 = int(np.searchsorted(t_s, onsets_s[0] - 0.5))
        i1 = int(np.searchsorted(t_s, onsets_s[-1] + 0.5))
        data_uv = g["data"][i0:i1, :][:, order].astype(np.float64) * 1e6
        t_win = t_s[i0:i1]

    pre_n = int(round(0.200 * fs_hz))
    post_n = int(round(0.300 * fs_hz))
    times_ms = (np.arange(-pre_n, post_n + 1) / fs_hz) * 1000.0

    epochs = []
    for onset in onsets_s:
        c = int(np.searchsorted(t_win, onset))
        if c - pre_n >= 0 and c + post_n + 1 <= len(t_win):
            ep = data_uv[c - pre_n : c + post_n + 1, :].T
            bl = ep[:, times_ms < 0.0].mean(axis=1, keepdims=True)
            epochs.append(ep - bl)
    if not epochs:
        raise ValueError("no onset has a full epoch inside the LFP recording")
    epochs_arr = np.stack(epochs, axis=0)
    erp = epochs_arr.mean(axis=0)

    csd_legacy = jnwb.evoked_csd_sink(
        erp, times_ms, pitch_um=40.0, edge_policy="repeat", baseline_mode="pooled", onset_earliest_ms=25.0
    )
    csd_opt_a = jnwb.evoked_csd_sink(
        erp, times_ms, pitch_um=40.0, edge_policy="interior", baseline_mode="per_contact", onset_earliest_ms=10.0
    )

    freqs, psd = welch(data_uv.T, fs=fs_hz, nperseg=1250, noverlap=625, axis=-1)
    f_mask = (freqs >= 1.0) & (freqs <= 150.0)
    vf_res = jnwb.vflip2(psd[:, f_mask], freqs_hz=freqs[f_mask], contact_spacing_um=40.0)

    def _clean(d: dict) -> dict:
        out: dict[str, object] = {}
        for k, v in d.items():
            if isinstance(v, (np.floating, float)):
                out[k] = float(v)
            elif isinstance(v, (np.integer, int)):
                out[k] = int(v)
            elif isinstance(v, (np.bool_, bool)):
                out[k] = bool(v)
            elif isinstance(v, (str, type(None))):
                out[k] = v
        return out

    return {
        "jnwb_version": jnwb.__version__,
        "session": f"{SESSION}_{PROBE}",
        "n_vispm_channels": len(order),
        "pitch_um": 40.0,
        "ordered_locs": ordered_locs,
        "ordered_vpos_um": ordered_vpos,
        "vispm4_indices": vispm4_indices,
        "vispm4_depth_um": [i * 40.0 for i in vispm4_indices],
        "n_epochs": int(epochs_arr.shape[0]),
        "erp_peak_abs_uV": float(np.max(np.abs(erp))),
        "csd_legacy": _clean(csd_legacy),
        "csd_opt_a": _clean(csd_opt_a),
        "vflip2": {
            "accepted": bool(vf_res.accepted),
            "omega": None if vf_res.omega is None else float(vf_res.omega),
            "goodness": None if vf_res.goodness is None else float(vf_res.goodness),
            "orientation": vf_res.orientation,
            "low_peak_channel": vf_res.low_peak_channel,
            "high_peak_channel": vf_res.high_peak_channel,
            "crossover_channel": vf_res.crossover_channel,
            "crossover_depth_um": (
                None if vf_res.crossover_channel is None else float(vf_res.crossover_channel * 40.0)
            ),
            "omega_cut": None if vf_res.omega_cut is None else float(vf_res.omega_cut),
            "motif_quality": vf_res.motif_quality,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lfp-nwb", type=Path, required=True, help="Path to probe-1 ecephys NWB file")
    parser.add_argument("--ogen-nwb", type=Path, required=True, help="Path to ogen/behavior NWB file")
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="the archived result is evidence/ocma1_cross_project/openscope_jnwb_validation_2026-12-09.json",
    )
    args = parser.parse_args()
    result = validate_session(args.lfp_nwb, args.ogen_nwb)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"WROTE {args.output}")


if __name__ == "__main__":
    main()
