"""OCMA-3 Q24 v3 multi-module non-recipe calibration task bank (W01-W24) and CLI verifier."""
from __future__ import annotations

import argparse
import json

from cases.ocma3_escalation.grammar_v3 import (
    prepare_v3_auditor_sentinels,
    validate_grammar_v3,
    verify_v3_oracles,
)
from cases.ocma3_escalation.q24v3_causal_dist import CAUSAL_DIST_V3_TASKS
from cases.ocma3_escalation.q24v3_interf_evid import INTERF_EVID_V3_TASKS
from cases.ocma3_escalation.q24v3_sci_spec import SCI_SPEC_V3_TASKS
from cases.ocma3_escalation.q24v3_simple import SIMPLE_V3_TASKS

Q24_V3_TASKS: list[dict] = (
    SIMPLE_V3_TASKS
    + CAUSAL_DIST_V3_TASKS
    + SCI_SPEC_V3_TASKS
    + INTERF_EVID_V3_TASKS
)


def main() -> None:
    ap = argparse.ArgumentParser(description="Validate OCMA-3 Q24 v3 grammar, 4-sentinel oracles, and auditor sentinels.")
    ap.add_argument("--verify", action="store_true", help="Run grammar, oracle, and sentinel checks.")
    args = ap.parse_args()
    if args.verify:
        g = validate_grammar_v3(Q24_V3_TASKS)
        o = verify_v3_oracles(Q24_V3_TASKS)
        s = prepare_v3_auditor_sentinels(Q24_V3_TASKS)
        print(json.dumps({
            "grammar": g,
            "oracles": o,
            "sentinels": {
                "n_bundles": s["n_bundles"],
                "counts_by_class": s["counts_by_class"],
                "max_post_strip_leak_hits": s["max_post_strip_leak_hits"],
            },
        }, indent=2))


if __name__ == "__main__":
    main()
