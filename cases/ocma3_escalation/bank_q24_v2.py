"""OCMA-3 Q24 v2 development bank loader and deterministic verifier."""
from __future__ import annotations

import argparse
import json

from cases.ocma3_escalation.grammar_v2 import (
    prepare_v2_auditor_sentinels,
    validate_grammar_v2,
    verify_v2_oracles,
)
from cases.ocma3_escalation.q24v2_causal_dist import CAUSAL_DIST_V2_TASKS
from cases.ocma3_escalation.q24v2_interf_evid import INTERF_EVID_V2_TASKS
from cases.ocma3_escalation.q24v2_sci_spec import SCI_SPEC_V2_TASKS
from cases.ocma3_escalation.q24v2_simple import SIMPLE_V2_TASKS

Q24_V2_TASKS: list[dict] = (
    SIMPLE_V2_TASKS
    + CAUSAL_DIST_V2_TASKS
    + SCI_SPEC_V2_TASKS
    + INTERF_EVID_V2_TASKS
)


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify Q24 v2 reasoning-difficulty grammar and oracles.")
    ap.add_argument("--verify", action="store_true", help="Run grammar, 4-sentinel oracle, and auditor sentinel checks.")
    args = ap.parse_args()
    if args.verify:
        g = validate_grammar_v2(Q24_V2_TASKS)
        o = verify_v2_oracles(Q24_V2_TASKS)
        s = prepare_v2_auditor_sentinels(Q24_V2_TASKS)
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
