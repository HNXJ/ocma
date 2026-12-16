"""H6 statistical audit of the OCMA council agreement (jaxfne council), wave 1.

Run: python -B cases/jaxfne/council/stats/h6_audit_bd37.py (this module is imported by it)
CPU only. Writes only into its own directory (h6_results.json, h6_table.txt).

Everything computational comes from the repo's agreement.py, imported by path: alpha, group_alpha, load (which
holds the uncited-null rule via validate.cite_ok), GROUPS. Nothing is copied.
  A. point estimates, full council round 1 and feedback, vs jaxfne receipt agreement.json (positive control, 1e-9)
  B. shuffle null in agreement.main's RNG sequence (random.Random(0); round1 then feedback; H1,H2,H3; 1000 draws):
     k = #{null >= obs}, p = (k+1)/1001, null max; p95 checked against the receipt.
  C. row bootstrap, 2000 resamples of papers, np.random.default_rng(0), percentile 95% CI. One index matrix
     (2000 x n) drawn once per paper set and reused for every group, round and arm (paired).
  D. round 2 (25 rows): point alpha vs the council/r2/RESULT.md values copied into R2_RESULT_MD (3 decimals; the
     file is not read) and r2/new, glm/family_arm.json (1e-9); bootstrap CI for {A,B,C}, {A,B,G} and the paired
     delta {A,B,G}-{A,B,C}.
Exit 3 (stop): before any write if a point estimate, uncited count or paper count (A) or a round-2 point (D) fails
to reproduce; after writing both outputs if a shuffle p95 (B) or the round-2 delta (D) fails.
"""
import json
import random
import sys
from pathlib import Path

import numpy as np

H6 = Path(__file__).resolve().parent
COUNCIL = H6.parent
TOOLS = H6.parents[1] / "tools"
R2 = COUNCIL / "r2"
sys.path.insert(0, str(TOOLS))
import agreement as ag  # noqa: E402

DRAWS = 1000
BOOT = 2000
TOL = 1e-9
MULT = 3
RECEIPT = json.loads((H6 / "receipt_agreement.json").read_text(encoding="utf-8"))
R2_RESULT_MD = {  # council/r2/RESULT.md, 3 decimals
    "ABC": {"H1": 0.896, "H2": 0.887, "H3": 0.726},
    "ABG": {"H1": 0.832, "H2": 0.890, "H3": 0.777},
}
log = []
R2_CITE_HOOK = None  # set by a runner to switch the citation tree before round 2


def out(s=""):
    print(s)
    log.append(s)


def print_citation_source():
    if getattr(ag.cite_ok, "__name__", "") == "cite_ok_git":
        import h6_cite_git as cg  # local import only when git-backed cite_ok is active
        print(f"repo: {cg.REPO} (git {cg._state['commit']})")
    else:
        import validate as va
        print(f"repo: {va.ROOT} (HEAD {va.repo_head(va.ROOT)})")


def load_set(files, keep=None):
    raters, dropped = [], []
    for f in files:
        r, d = ag.load(f, keep)
        raters.append(r)
        dropped.append(d)
    return raters, dropped


def lines_of(raters):
    return sorted(set().union(*raters))


def units_by_paper(raters, lines, keys):
    # same row construction as agreement.group_alpha with no permutation
    return [[[r.get(line, {}).get(k) for r in raters] for k in keys] for line in lines]


def boot_alpha(units, idx):
    res = []
    for row in idx:
        m = []
        for i in row:
            m.extend(units[i])
        res.append(ag.alpha(m))
    return res


def ci(vals):
    v = [x for x in vals if x is not None]
    lo, hi = np.percentile(v, [2.5, 97.5])
    return float(lo), float(hi), len(vals) - len(v)


def main():
    print_citation_source()
    fails = []
    # ---- A. point estimates, full council
    full = {}
    for name, pat in [("round1", "r?.json"), ("feedback", "r?.rev.json")]:
        files = sorted((COUNCIL / "full").glob(pat))
        assert len(files) == 3, (name, [f.name for f in files])
        raters, dropped = load_set(files)
        full[name] = {"raters": raters, "dropped": dropped, "lines": lines_of(raters), "files": [f.name for f in files]}
    out("A. point estimates, full council vs receipt agreement.json")
    out(f"   files round1 {full['round1']['files']} feedback {full['feedback']['files']}")
    for name in full:
        R, L = full[name]["raters"], full[name]["lines"]
        rec = RECEIPT["rounds"][name]
        if len(L) != rec["papers"]:
            fails.append(f"{name} papers {len(L)} != {rec['papers']}")
        if sum(full[name]["dropped"]) != rec["uncited_set_null"]:
            fails.append(f"{name} uncited {sum(full[name]['dropped'])} != {rec['uncited_set_null']}")
        out(f"   {name}: papers {len(L)} (receipt {rec['papers']}), uncited set null {sum(full[name]['dropped'])} "
            f"(receipt {rec['uncited_set_null']}), per rater {full[name]['dropped']}")
    point = {}
    for name in full:
        R, L = full[name]["raters"], full[name]["lines"]
        for g, keys in ag.GROUPS.items():
            obs = ag.group_alpha(R, L, keys)
            want = RECEIPT["rounds"][name][g]["alpha"]
            d = abs(obs - want)
            point[(name, g)] = obs
            out(f"   {name:8s} {g} alpha {obs:.12f} receipt {want:.12f} |diff| {d:.2e}")
            if d > TOL:
                fails.append(f"point {name} {g} |diff| {d:.2e}")
    if fails:
        out("STOP: positive control failed: " + "; ".join(fails))
        return 3

    # ---- B. shuffle null, agreement.main's RNG sequence
    rng = random.Random(0)
    res_full = {}
    out("B. shuffle null (agreement.main RNG sequence, seed 0, 1000 draws)")
    for name in full:
        R, L = full[name]["raters"], full[name]["lines"]
        for g, keys in ag.GROUPS.items():
            obs = point[(name, g)]
            null = []
            for _ in range(DRAWS):
                perm = [rng.sample(range(len(L)), len(L)) for _ in R]
                v = ag.group_alpha(R, L, keys, perm)
                if v is not None:
                    null.append(v)
            null.sort()
            p95 = null[int(0.95 * (len(null) - 1))]
            k = sum(1 for v in null if v >= obs)
            p = (k + 1) / (DRAWS + 1)
            rec = RECEIPT["rounds"][name][g]
            dp = abs(p95 - rec["shuffle_p95"])
            res_full[(name, g)] = {"obs": obs, "p95": p95, "p95_receipt_diff": dp, "k": k, "p": p,
                                   "null_max": null[-1], "n_valid": len(null),
                                   "null_mean": sum(null) / len(null)}
            out(f"   {name:8s} {g} k {k:4d} p {p:.6f} null max {null[-1]:.6f} p95 {p95:.6f} "
                f"(receipt {rec['shuffle_p95']:.6f}, |diff| {dp:.2e}) valid {len(null)}")
            if dp > TOL:
                fails.append(f"p95 {name} {g} |diff| {dp:.2e}")

    # ---- C. full-council bootstrap over papers, one index matrix shared by all groups and rounds
    n_full = len(full["round1"]["lines"])
    assert full["round1"]["lines"] == full["feedback"]["lines"]
    idx_full = np.random.default_rng(0).integers(0, n_full, size=(BOOT, n_full)).tolist()
    res_boot = {}
    out("C. bootstrap over papers, 2000 resamples, default_rng(0), percentile 95% CI")
    for name in full:
        R, L = full[name]["raters"], full[name]["lines"]
        for g, keys in ag.GROUPS.items():
            vals = boot_alpha(units_by_paper(R, L, keys), idx_full)
            lo, hi, nnone = ci(vals)
            res_boot[(name, g)] = {"lo": lo, "hi": hi, "n_none": nnone}
            out(f"   {name:8s} {g} alpha {point[(name, g)]:.4f} CI [{lo:.4f}, {hi:.4f}] undefined resamples {nnone}")

    # ---- D. round 2 and the T-6 arm
    if R2_CITE_HOOK is not None:
        out("   citation tree for round 2: " + str(R2_CITE_HOOK()))
    lines_r2 = json.loads((R2 / "lines.json").read_text(encoding="utf-8"))
    keep = set(lines_r2)
    abc_files = [R2 / "rA.json", R2 / "rB.json", R2 / "rC.json"]
    abg_files = [R2 / "rA.json", R2 / "rB.json", R2 / "glm" / "rG.json"]
    for f in abc_files + abg_files:
        assert f.is_file(), f
    arms = {}
    for tag, files in [("ABC", abc_files), ("ABG", abg_files)]:
        raters, dropped = load_set(files, keep)
        L = lines_of(raters)
        arms[tag] = {"raters": raters, "lines": L, "dropped": dropped}
    assert arms["ABC"]["lines"] == arms["ABG"]["lines"] and len(arms["ABC"]["lines"]) == 25
    L2 = arms["ABC"]["lines"]
    new_ref = json.loads((R2 / "new" / "agreement.json").read_text(encoding="utf-8"))["rounds"]["round1"]
    fam_ref = json.loads((R2 / "glm" / "family_arm.json").read_text(encoding="utf-8"))
    out("D. round 2 (25 rows): point vs RESULT.md (3 dec), r2/new and glm/family_arm.json (1e-9)")
    r2_fails = []
    r2_point = {}
    for tag in ["ABC", "ABG"]:
        R = arms[tag]["raters"]
        out(f"   {tag} uncited set null per rater {arms[tag]['dropped']}")
        for g, keys in ag.GROUPS.items():
            obs = ag.group_alpha(R, L2, keys)
            r2_point[(tag, g)] = obs
            d3 = abs(round(obs, 3) - R2_RESULT_MD[tag][g])
            if tag == "ABC":
                ref = new_ref[g]["alpha"]
            else:
                ref = fam_ref["arm"][g]["alpha"]
            dref = abs(obs - ref)
            out(f"   {tag} {g} alpha {obs:.12f} RESULT.md {R2_RESULT_MD[tag][g]:.3f} |3dec diff| {d3:.1e} "
                f"ref json {ref:.12f} |diff| {dref:.2e}")
            if d3 > 1e-9:
                r2_fails.append(f"RESULT.md {tag} {g} rounds to {round(obs, 3)} not {R2_RESULT_MD[tag][g]}")
            if dref > TOL:
                r2_fails.append(f"r2 json {tag} {g} |diff| {dref:.2e}")
    if r2_fails:
        out("STOP: round-2 reproduction failed: " + "; ".join(r2_fails))
        return 3
    idx_r2 = np.random.default_rng(0).integers(0, len(L2), size=(BOOT, len(L2))).tolist()
    units_r2 = {}
    for tag in ["ABC", "ABG"]:
        units_r2[tag] = {g: units_by_paper(arms[tag]["raters"], L2, keys) for g, keys in ag.GROUPS.items()}
    boot_r2 = {}
    out("   bootstrap round 2 (25 rows, 2000 resamples, default_rng(0))")
    for g in ag.GROUPS:
        va = boot_alpha(units_r2["ABC"][g], idx_r2)
        vb = boot_alpha(units_r2["ABG"][g], idx_r2)
        dl = [b - a for a, b in zip(va, vb) if a is not None and b is not None]
        lo_a, hi_a, na = ci(va)
        lo_b, hi_b, nb = ci(vb)
        dlo, dhi = np.percentile(dl, [2.5, 97.5])
        dpt = r2_point[("ABG", g)] - r2_point[("ABC", g)]
        boot_r2[g] = {"ABC": (lo_a, hi_a, na), "ABG": (lo_b, hi_b, nb), "delta": (float(dlo), float(dhi), len(dl)),
                      "delta_point": dpt}
        out(f"   {g} ABC {r2_point[('ABC', g)]:.4f} CI [{lo_a:.4f}, {hi_a:.4f}] undefined {na} | "
            f"ABG {r2_point[('ABG', g)]:.4f} CI [{lo_b:.4f}, {hi_b:.4f}] undefined {nb} | "
            f"delta {dpt:+.4f} CI [{float(dlo):+.4f}, {float(dhi):+.4f}] (paired, n {len(dl)})")
        ref_delta = fam_ref["delta"][g]
        if abs(dpt - ref_delta) > TOL:
            fails.append(f"r2 delta {g} |diff| vs family_arm.json {abs(dpt - ref_delta):.2e}")

    # ---- E. multiplicity, round 1 (3 groups) and round 1 + feedback (6) for reference
    thr = 0.05 / MULT
    out(f"E. Bonferroni threshold 0.05/{MULT} = {thr:.6f}")
    for (name, g), r in res_full.items():
        if name == "round1":
            out(f"   round1 {g} p {r['p']:.6f} below threshold: {r['p'] < thr}  above p95: {r['obs'] > r['p95']}")

    if fails:
        out("STOP: " + "; ".join(fails))
        status = 3
    else:
        status = 0

    results = {
        "positive_control": {f"{n}/{g}": point[(n, g)] for n, g in point},
        "null": {f"{n}/{g}": v for (n, g), v in res_full.items()},
        "bootstrap_full": {f"{n}/{g}": v for (n, g), v in res_boot.items()},
        "round2_point": {f"{t}/{g}": v for (t, g), v in r2_point.items()},
        "bootstrap_round2": boot_r2,
        "draws": DRAWS, "boot": BOOT, "seed_null": 0, "seed_boot": 0,
    }
    (H6 / "h6_results.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n")
    (H6 / "h6_table.txt").write_text("\n".join(log) + "\n", encoding="utf-8", newline="\n")
    n_point = len(point)
    max_point = max(abs(point[(n, g)] - RECEIPT["rounds"][n][g]["alpha"]) for n, g in point)
    max_p95 = max(r["p95_receipt_diff"] for r in res_full.values())
    # reaching this line means the uncited counts and the round-2 points passed (they return 3 earlier);
    # p95 and delta failures only append to fails, so the summary states them from fails
    delta = "matches" if not any(f.startswith("r2 delta") for f in fails) else "does not match"
    out(f"SUMMARY full: {n_point} point estimates vs agreement.json max|diff| {max_point:.1e}; "
        f"shuffle p95 max|diff| {max_p95:.1e}; uncited 46/16 matched; r2: 6 point estimates match R2_RESULT_MD "
        f"(RESULT.md, 3 dec) and r2 json; delta {delta} family_arm.json; status {status}")
    return status


if __name__ == "__main__":
    sys.exit(main())
