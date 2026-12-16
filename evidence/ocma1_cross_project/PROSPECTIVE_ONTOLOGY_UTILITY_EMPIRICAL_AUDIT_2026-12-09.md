# Prospective Executable Ontology Utility: Unseen Natural-Work Audit (`2026-12-09`)

**Scope:** Evaluates whether `tools/ontology_graph.py` improved actual scientific decisions, defect detection, or error prevention on **unseen** consumer scientific work (`JaxFNE` Cycle 3 @ `0b5a5556`, `JNWB@d6c98b01`, `Jomission@df7acd8f`), contrasting descriptive projection against demonstrated prospective utility (`PROSPECTIVE_ONTOLOGY_EVALUATION_2026-12-09.md`).

## 1. Live Unseen Test: `JaxFNE` Cycle 3 (`scripts/check_manuscript_claims.py --check-ontology-graph`)

- **Projected graph (`jaxfne@dev@0b5a5556`):** `209` propositions (`34` `CL-*` from `publication_claim_ledger.json`, `48` `AT-*` from `atlas_coverage.json`, `127` `REPL:*` from `replications.json`), `336` relations (`146 Supports`, `146 Qualifies`, `44 Contradicts`, `0 DependsOn`).
- **Observed status counts:** `60 VERIFIED`, `8 INVALIDATED_BY_CONTRADICTION`, `86 STALE_VERSION`, `55 UNQUALIFIED` (`ok: true`, `structural_valid: true`, `semantic_truth_certified: false`).
- **Wall-clock & authoring cost:** `5.28 s` (`user 4.85 s`, `sys 0.35 s`) vs. `0.07 s` (`--strict`) and `0.05 s` (`--emit-v2-view`) — **`75–105×` slower** than existing ledger checks and `>500×` slower than `ocma/tools/ontology_graph.py` alone (`0.707–9.931 ms`/graph), dominated by `12` `git diff --name-only <sha>..HEAD` subprocesses spanning `241–3,068` paths. Authoring cost: `+426 LOC` (`+350` projector, `+76` tests).

### 1.1 Defect Detection vs. Descriptive Projection (`[obs]`)

| Finding Class | Observed Result in `JaxFNE@0b5a5556` | Classification |
|---|---|---|
| **Cycle 3 code/math defects** | **0** caught before human/AI reviewers (`Claude` caught import-time spy binding & $Q$ formula; `Neon` caught `AppliedCalibration.transform.units` drop & `--check-ontology-graph` fallthrough; `Pro` caught projector dropping all `127` `REPL:*` links). | **Zero prospective catch** |
| **`86 STALE_VERSION` (`REPL:*`)** | **`48/86` (`55.8%`)** are `core_checks` (`8` suites) already live-verified in `broad` (`9,055 passed` at `561d4ef5`), where `replications.json` lacked a rebuild from `1a231f5e`. **`38/86` (`44.2%`)** are paper `PASS` criteria whose `jaxfne/` modules drifted since `lane.sha` (`2026-10-06..2026-11-25`) — surfaced via blind `watched_paths=[]` SHA mismatch, not semantic impact tracing. | **55.8% false positive for code staleness; 44.2% true lag (`Valid(c, v_hist)` vs `Applicable(c, v_curr)`)** |
| **`41 UNQUALIFIED` (`REPL:*`)** | **`36/41` (`87.8%`)** were `verdict == "fail"` (`Contradicts` edges) whose contradiction status was silently dropped by `tools/ontology_graph.py:406` (`any_other_version` omitted `"Contradicts"`). **`5/41` (`12.2%`)** (`caminos`) had stale pre-move file paths silently returning `[]` in `check_manuscript_claims.py:322,453,542`. | **Silent contradiction loss (fixed in OCMA `tools/ontology_graph.py`) & silent missing-file drop** |
| **`34 CL-*` & `48 AT-*`** | `0/34` `CL-*` and `10/48` `AT-*` had `watched_paths`; `current_versions` was never compared against `HEAD`, leaving all `6` `CL-*` rows with `at_head: false` (`CL-09,18,20,22,24,26`) trivially `VERIFIED` / `UNQUALIFIED`. | **False negatives (unchecked against `HEAD`)** |

## 2. Downstream Adoption Check (`JNWB@d6c98b01` & `Jomission@df7acd8f`)

- **`HNXJ/jnwb@dev@d6c98b01` (`v0.2.20` PyPI released):** `11,931 passed`; integrated `Omission` `SpikeTrainsCSR` (`2.08×` faster / `4.0×` smaller) and `compute_tfr` HDF5 sink (`-70.4%` peak RAM). **Zero** `tools/ontology_graph.py` usage; `XFER-13` (`DANDI:000253/001838`) remains `L1_PROPOSED` (`0.2.21`).
- **`HNXJ/jomission@dev@df7acd8f`:** Executed Fixation Stage 1 learning forensics (`seed_used=2025`, `490.86 s` GPU, `max_spike_diff=0`). **Zero** `tools/ontology_graph.py` usage; relies on `manifests/sealed_artifacts.json` and `verify_fixation_v1.py`.

## 3. Conclusion

On unseen consumer work, automated claim-graph projection acted as a **descriptive structural audit** (`Valid(c, v_historical)` vs. `Applicable(c, v_current)`) rather than a prospective bug detector, and exposed a real contradiction-preservation bug in `tools/ontology_graph.py:406` (now repaired with red-first tests). Per owner directive (`2026-12-09`), ontology expansion remains frozen in maintenance mode; prospective causal evaluation (`MSEC-Eval-1`) remains held under `OCMA-2`.
