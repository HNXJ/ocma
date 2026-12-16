# Jomission -> OCMA Transfer: Fixation Mechanistic Dissection (`seed 2025`) & Frozen LANSA v2 OCMA Deep Peer Review

**Date:** 2026-12-09 · **Source:** `HNXJ/jomission@dev` (`<S1> = f99dbb2295a26e792ef9416d260dfea30460cf83`, `<S2> = a1b72a9d7fab3c3f7543b766a7eca4832cd803db`) · **Verification:** `58 passed in 20.74s` (`pytest -q`), `PROJECT_CHECK_PASS` (`--offline --no-tests`), `VERIFY_FIXATION_V1_PASS`, fresh Fixation critic `7f900759` (`VERDICT: ACCEPT`) · **Holds Preserved:** `seed 2026` locked, Stage 1 negative qualification (`c8df690`) preserved without threshold relaxation, frozen LANSA `main.pdf` (`41d535be...`) & `supplement.pdf` (`8babc06f...`) preserved byte-identical, `H_CL1_T4` held (`OPEN-82`), `main@ba541d0` untouched.

---

## 1. Sealed Artifact Blobs (`manifests/sealed_artifacts.json`)

| Path | Git Blob SHA-1 | Sealed In |
|---|---|---|
| `results/fixation_boat/stage1_mechanistic_dissection_2025.json` | `8bff624bce47aecf44c7f455621ccb3d26e79fc9` | `f99dbb2` |

---

## 2. Fixation Stage 1 Mechanistic Dissection (`seed 2025` ONLY)

1. **Deterministic Replay & Trajectory Audit:**
   - Replay of `S3_rpe_centered`, `S4_rpe_homeostatic`, and `S5_fast_stdp_20ms` (`120` eps, `eta=4.50`, `k_v=1.2`) matched `stage1_dev_qualification_2025.json` within `< 1e-6`, with bit-identical `JitLifRunner` (`max_spike_diff = 0`, `425/425` spikes).
   - Existing Stage 1 trajectories show identical quadrant asymmetry (`++/+-/-+/--` sustained fixation: `0.33/1.00/0.00/0.00` for `S4`, `0.33/0.50/0.00/0.00` for `S3`).
2. **Why `S4` Beats `S3` Despite `3.13x` Lower Restoring Gain (`0.6259` vs. `1.9617`):**
   - **Spiking-Jacobian Geometry:** `S3` develops `2.76x` larger rotational curl (`|omega_rot| = 1.081` vs. `0.391` for `S4`), `k_iso = 2.122` (vs. `1.042`), `30.8%` actuator clipping (`0.3078` vs. `0.0078`), `30.9%` motor firing `> 100 Hz` (`0.3089` vs. `0.000`), and `18.75%` weight pinning at `3.0` (`zeta_eff = 0.596` vs. `0.944`).
   - **`2x2` Causal Counterfactual:** Scaling `S3` down to `S4`'s gain (`S3_scaled_to_S4_kp`) does **not** rescue behavior (`acq=0.20, sust=0.20, occ=0.042`). Symmetrizing off-diagonal weights at either gain (`S3_symmetrized_same_kp`, `S4_symmetrized_same_kp`) lifts **both** to `acq=1.00, sust=1.00` (`occ=0.306, 0.281`), proving `S4`'s advantage comes from homeostatic suppression of off-diagonal curl and saturation rather than lower restoring gain.
3. **Learned Control vs. Externally Supplied Decoder Damping (`k_v = 1.2`):**
   - **Eval-time `k_v` ablation (`0.0, 0.3, 0.6, 1.2`):** At `k_v = 0.0` (pure plant `beta=0.5, k=0.0`), `P1`, `S4_raw`, and `S3_raw` all collapse to `sust=0.00` (`occ=0.083, 0.012, 0.012`).
   - **Strict zero-`k_v` training & eval:** `S4_pos_only_kv0` learns weak restoring gain (`kp=0.2247`, `sust=0.35`, `occ=0.045`), whereas `S4_neural_vel_kv0` (given neural velocity inputs) learns destabilizing positive velocity feedback (`kd=-0.3438`, `acq=0.00, sust=0.00`). Thus, three-factor spiking plasticity learns restoring position gain within an engineered `-k_v v_t` decoder rather than autonomous velocity-damped stabilization.
4. **JaxFNE Coordination via `jchat`:**
   - Sent technical note (`id: 2aec1765a23344c08b43bac231632f9c`, `delivered_to: ["jaxfne"]`, `ref: git:HNXJ/jomission@c8df690`) reporting `_model_simulate.py:3811-3816` eager fallback (`42.79 s/150-int ep` vs `~1.55 s/500-int ep` JIT, ~92x/interval speedup) and `t_last -= n_steps` shift (`max_spike_diff=0`).

---

## 3. Frozen LANSA v2 OCMA Actor–Critic Deep Peer Review (`OPEN-81`)

- **Frozen Artifacts (byte-identical):** `paper/jomission_lansa_v2/main.pdf` (13 pp., `41d535be717f2a4db975c8115b0257b6c31243fa2df3aaf9d9e970fca5c6467a`), `supplement.pdf` (3 pp., `8babc06f73afda144a296442430832bbc0b12997f75172f17a64381c380a8c93`).
- **Dossier:** `docs/laminar_motif/LANSA_V2_OCMA_PEER_REVIEW_DOSSIER_2026-12-09.md` preserves both orthogonal referee reports verbatim:
  - **Referee 1 (`86c9cf5c`, Math & Biophysics):** **`83/100 MINOR_REVISION`** — caught `supplement.tex:60` missing quadratic $e\xi^2$ term, `main.tex:159` blending $r_0 \in \{0.08, 0.10, 0.12\}$~mm, $\ell_c^*$ 2-point secant disclosure, unreferenced SVD/DPI vs referenced network LFP, and unstated $g_{\mathrm{eff},0}=10\text{ nS}$ in `P-SST-1`.
  - **Referee 2 (`efb88b63`, Neuroscience & Stats):** **`83/100 MAJOR_REVISION`** — caught Fig. 3 (`fig_v2_cl1_t3_communication_and_residuals.png`) A–D panel/caption/text misalignment (`main.tex:84,86,91,96`), Fig. 2A `50–150 Hz` vs text `40–100 Hz` gamma conflict, `432` vs `324` ANOVA cell count, $n=8$ OLS power (~30%) + missing `V3/PMD` exclusion rationale, and `[OWNER_METADATA_PENDING]`.
- **Unresolved Scientific Boundaries Preserved:** Isotropic $\sigma=0.30\text{ S/m}$, uniform synaptic delay (`OPEN-80`), `n=1` laminar Stereo-seq (`V4` `0.4068`), `n=8` OLS power, and nonlinear Paper-2 `H_CL1_T4` refitting.

---

## 4. Cumulative RTX A4000 GPU & Review Cost Accounting

| Stage | GPU Wall-Clock | Outcome / Notes |
|---|---:|---|
| Stage 0 Eager Calibration (`seed 2025`) | `1,126.9 s` (`18.8 min`) | `g_d*=2.0` (`R1–R4` PASS), `42.79 s/150-int ep` eager |
| Stage 1a JIT Undamped Diagnostic (`k_v=0.0`) | `783.0 s` (`13.1 min`) | Diagnosed missing `-k_v v_t` (`S4` `acq=0.10, sust=0.00`) |
| Stage 1b JIT Qualification (`k_v=1.2`) | `854.14 s` (`14.2 min`) | `S4` `sust=0.40, occ=0.111, cap=0.066 < 0.15`; `seed 2026` locked |
| Stage 1 Mechanistic Dissection (`seed 2025`) | `1,887.57 s` (`31.5 min`) | `S3_sym`/`S4_sym` `1.00/1.00`; `k_v=0.0` collapses `P1/S4/S3` |
| **Total Fixation GPU Time** | **`4,651.6 s` (`77.5 min`)** | Plus 3 independent read-only `research` critic/referee runs (`86c9cf5c`, `efb88b63`, `7f900759`) |
