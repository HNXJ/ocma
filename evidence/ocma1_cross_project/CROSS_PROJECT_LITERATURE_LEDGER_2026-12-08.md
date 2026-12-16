# Cross-Project Scientific Literature Ledger (`2026-12-08`)

**Purpose:** Maintain verified scholarly provenance (`paper/references.bib`) across `Jomission` and `JaxFNE` without altering the preserved `OCMA-1` manuscript checkpoint (`paper/ocma1_integrated/` at `9218c1a8`, `paper/ocma1/` at `c6b2645c...`).

| BibTeX Key | DOI | Consumer Repository | Scientific Role | Explicit Epistemic Boundary |
|---|---|---|---|---|
| `chen2023macaque` | `10.1016/j.cell.2023.06.009` | `Jomission`, `JaxFNE` | Macaque spatial transcriptomics (`143` regions, `18` canonical + `4` `CONFLICT_7A` areas, `n=1` `monkey_f001` `S/M/D`, `CC BY 4.0`) | Constrains laminar cell-type composition (`XFER-09`); `constrains_synaptic_weights=False`, `constrains_compartment_targeting=False`, `constrains_dipole_geometry=False`; multi-animal `OPEN-84` login-gated |
| `pronneke2015vip` | `10.1093/cercor/bhv202` | `JaxFNE` | Layer-specific VIP interneuron characterization (`G-0` Paper) | Mouse barrel cortex reference; does not license macaque laminar equivalence |
| `brigande2026macaquegaba` | `10.1523/JNEUROSCI.0192-26.2026` | `Jomission` (`Fixation Boat v1`) | Caution against treating calcium-binding proteins as universal GABAergic classifiers in macaque cortex | Qualifies transcriptomic/histochemical class-to-synapse mapping; motivates conservative truth-gate boundaries |
| `fremaux2016threefactor` | `10.3389/fncir.2015.00085` | `Jomission` (`Fixation Boat v1`) | Three-factor eligibility-trace plasticity theory underlying Theorem 6 lag-survival matching ($\tau_e^* = 0.351\text{ s}$) | Zero-simulation closed-loop theory & pre-execution protocol only; `seed 2026` held |
| `amatrudo2012pyramidal` | `10.1523/JNEUROSCI.2581-12.2012` | `Jomission` (`LANSA v2`) | Macaque V1 vs. PFC pyramidal morphometry and excitability differences | Motivates `H_CL1_T4` dipole/compartmental asymmetry hypothesis (`Paper 2`); not a Stage 2B simulation result |
| `gilman2017pyramidal` | `10.1093/cercor/bhw062` | `Jomission` (`LANSA v2`) | Comparative pyramidal structural features across mouse and rhesus monkey | Grounds species-specific dendritic morphology priors for `H_CL1_T4` (`OPEN-81..85` held) |
| `linden2011lfp` | `10.1016/j.neuron.2011.11.006` | `Jomission` (`LANSA v2`) | Forward-LFP spatial reach and dendritic dipole geometry | Theoretical basis for `T4-B_1d_dipole_grid` ($z_{\mathrm{snk}}$, $\gamma_{S\to D}$); finite grid search, not a general theorem |
| `pettersen2008lfp` | `10.1529/biophysj.107.111179` | `Jomission` (`LANSA v2`) | Extracellular low-pass filtering and transmembrane current dipole scaling | Grounds forward-LFP frequency/geometry assumptions; empirical `H_CL1_T4` sims held |
| `bollimunta2008alpha` | `10.1523/JNEUROSCI.2699-08.2008` | `Jomission` (`LANSA v2`) | Laminar alpha CSD mechanisms in awake-behaving macaques | Empirical macaque laminar CSD comparator for `H_CL1_T4` (`Paper 2`) |
| `kajikawa2011lfp` | `10.1016/j.neuron.2011.09.029` | `Jomission` (`LANSA v2`) | Spatial spread vs. locality of cortical LFP | Constrains interpretation of `D0` LFP correlation ($r_{\alpha\beta}$) across distant laminar sources |
