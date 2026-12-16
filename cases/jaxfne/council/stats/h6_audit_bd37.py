"""H6 audit with citations resolved against git objects (no checkout).

Full council (sections A-C): jaxfne bd37c52a, the commit cases/jaxfne/README.md names as the rated tree.
Round 2 (section D): jaxfne 880bf114, the tree council/r2/RESULT.md names for its citation validation.
Run: python -B cases/jaxfne/council/stats/h6_audit_bd37.py (post hoc statistics added 2026-11-22 for the OCMA-1 paper)
Imports h6_audit (which imports the repo's agreement.py by path), installs the git-backed cite_ok, then runs
h6_audit.main(). Exit 3 = a stop trigger fired (positive control or round-2 reproduction).
"""
import sys
from pathlib import Path

H6 = Path(__file__).resolve().parent
sys.path.insert(0, str(H6))
import h6_audit as H  # noqa: E402  (inserts the repo tools dir on sys.path; imports agreement)
import h6_cite_git as cg  # noqa: E402
import validate  # noqa: E402

commit, n_paths = cg.install(H.ag, validate, "bd37c52a")
print(f"citation tree, full council: repo {cg.REPO} git {commit}, {n_paths} tree paths (no checkout)")
H.R2_CITE_HOOK = lambda: "git " + "%s, %d tree paths" % cg.use("880bf114")
sys.exit(H.main())
