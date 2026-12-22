# `ocma-research-literature` — Literature Review and Synthesis Track

**Status:** Track of [`ocma-research`](../ocma-research/README.md) v3, new in v3. `prospective / empirically unvalidated`; no prospective evaluation yet.

**Scope.** Work that reviews, integrates, and interprets published research: narrative and systematic reviews, meta-analyses, meta-studies (e.g., of methods, reporting, or reproducibility across a field), and theory integration. The study runs no experiment of its own and collects no new data: its evidence is the published record, and its contribution is a verified synthesis and a calibrated interpretation: the pattern a chosen set of studies shares, digested so that a reader learns something no single study says. A list of reports, one after another, is not a review. A re-analysis of shared raw data runs in [`ocma-research-science`](../ocma-research-science/README.md). Steps 5–10 follow the [shared loop](../ocma-research/README.md#shared-10-step-loop).

Let $Q$ denote the review question, $\Pi$ the protocol, and $L$ the candidate sources.

1. **Inputs.** Assemble $(Q, \Pi, L)$: the question and its scope; the protocol (sources, search strings, date limits, inclusion and exclusion criteria, extraction schema, risk-of-bias or quality tool, synthesis plan); and the databases, preprint servers, and prior reviews to search.
2. **Retrieval & provenance gate.** Every record carries a stable identifier (DOI, PMID, or arXiv id with version), the search date and query that found it, and its status (preprint or peer-reviewed). Deduplicate, run a retraction and erratum check, and obtain the full text. A record whose full text cannot be read is `UNASSESSABLE:NO_FULL_TEXT`, never summarized from its abstract without saying so.
3. **Protocol freeze & state initialization.** Fix $\Pi$ (timestamped commit or registration) before screening; any later change is a logged amendment with its reason. Form
   $$S_0 = (Q, \Pi, L, X, H)$$
   with extraction schema $X$ and candidate synthesis claims $H$. In place of a data split, fix the held-out checks now: a random subset for independent duplicate screening and extraction, the sensitivity analyses, and known-relevant seed papers the search must retrieve. Reserve budget per the shared Step 3.
4. **Tiered verification.** Produce the synthesis $R_t = f(S_t)$ and verify:
   - **L1:** every statement traces to a source locator (identifier plus page, figure, or table); quotations match verbatim; every reference resolves to a real record that says what it is cited for; the extraction table is complete.
   - **L2:** duplicate screening and extraction on the held-out subset by a human or an agent from a different model family (agents of one family are not independent; any LLM screening is validated against human labels), with agreement reported (Cohen's $\kappa$ for categorical fields, ICC or absolute agreement for numeric ones) and each disagreement resolved with a reason; effect sizes recomputed from reported statistics and pooled estimates recomputed by a second implementation; retrieval of the seed papers (a sanity check, not a recall estimate, since the reviewer chose the seeds). `L2-ORACLE`: reproducing a published synthesis's pooled estimate from its included studies.
   - **L3:** conclusions survive the preregistered sensitivity analyses (leave-one-out, risk-of-bias exclusion, alternative inclusion criteria or models); heterogeneity and small-study or publication-bias diagnostics where the number of studies permits; each conclusion carries a GRADE-style certainty grade (high, moderate, low, very low), downgraded for risk of bias, inconsistency, indirectness, imprecision, and publication bias.

   Several results from one cohort, lab, or dataset are not independent evidence; model or aggregate the dependence.

**Interpretation.** Main keeps three layers apart and labels them: what the studies report, what the synthesis shows, and the interpretation. It gives competing interpretations and the evidence that would separate them; a proposed experiment is handed to a future `science` study, not claimed.

**Packaging (Step 5).** Main: plain-prose synthesis and interpretation with certainty grades. Supplement: study-flow diagram (records found, screened, included, with exclusion reasons), extraction, risk-of-bias, and certainty tables. Appendix: search strings, protocol amendments, receipts.

**What reviewers attack (Step 6; rubric Track B).** The score's weight sits elsewhere than in `science`: on relevance, integration, organization, and message.

- **Relevance and importance:** the question does not matter to the field, or the review does not say why it does.
- **Selection:** key work is missing (search completeness), or studies were chosen for their answer (selection bias).
- **Integration:** studies are reported one by one; the shared pattern, the disagreements, and their likely causes are not drawn out.
- **Organization and message:** the reader cannot say in one sentence what the review shows; the order follows the search, not the argument.
- **Accuracy and reach:** a citation does not say what it is cited for; an interpretation outruns the evidence.
- **Novelty claimed:** the review says its synthesis is new, and an earlier one already gives it. A modest contribution, plainly stated, is a limit and not a violation.

The author defends the choices with the protocol $\Pi$ and with source locators.

**Basis.** `OCMA-P1` (`paper/ocma-p1/README.md`; *Scientific Reports* 2026) evaluated ontology-constrained LLM scoring of 31 published predictive-processing papers (`paper/main.md`). Citations that do not resolve or do not support the cited claim are a widely reported failure of LLM-written text, not yet measured in OCMA; hence the L1 resolution check.
