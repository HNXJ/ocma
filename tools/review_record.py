"""Check an attack-and-defence review record (method/ontology_core.md, "Violations, attack, and defence").

Usage: python tools/review_record.py <record.json> [--root DIR]
Prints a JSON summary. Exit codes: 0 the record is sound, 1 it has a problem (one line each), 2 unreadable or
usage error. A sound record is not an accepted work: `closed` says whether every attack is settled and every upheld
one repaired. With --root, every attack locator (path:line or path:first-last) must resolve under DIR.

Record: {work, track, objective, author, attacks, reviews, blind?, planted?}
  attack: {id, by, kind, rule, locator, claim, defence?: {by, response, evidence},
           ruling?: {by, outcome, evidence}, repair?: {evidence, recheck: {by, outcome, evidence}}}
  review: {by, axes: [5 scores, 0-20], reasons: {"<axis 1-5>": [<attack id> | "limit: <text>"]}}
  blind:  the reviews as first given, before any defence or ruling; required once any attack is ruled
  planted: {<defect id>: <id of the attack that found it> | null}, for defects planted in the work and for hazards listed
           beforehand that the work left unhandled; a hazard the work handled is not entered
Whoever defended an attack gives no review, and does not re-check its repair.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

TRACKS = ("science", "literature", "mathcode")
KINDS = ("definition", "rule", "logic", "objective")
RESPONSES = ("concede", "rebut")
OUTCOMES = ("upheld", "dismissed", "open")
RECHECKS = ("fixed", "not_fixed")
LOCATOR = re.compile(r"(?P<path>[^\s:][^:]*):(?P<first>[1-9][0-9]*)(?:-(?P<last>[1-9][0-9]*))?")


def _blank(text: object) -> bool:
    return not str(text or "").strip()


def _who(name: object) -> str:
    """A name as compared: case and surrounding space do not make a second person."""
    return str(name or "").strip().casefold()


def _model_family(item: dict) -> str | None:
    """Normalized optional model_family declaration, or None when absent/null/invalid."""
    fam = item.get("model_family")
    return fam.strip().casefold() if isinstance(fam, str) and fam.strip() else None


def _model_family_problem(item: dict, label: str) -> str | None:
    if "model_family" in item and item["model_family"] is not None:
        fam = item["model_family"]
        if not isinstance(fam, str) or not fam.strip():
            return f"{label}: model_family {fam!r} must be a non-empty string"
    return None


def state(attack: dict) -> str:
    """upheld, dismissed or open. An attack nobody answers is conceded; a rebuttal stands only if ruled."""
    if (attack.get("defence") or {}).get("response") != "rebut":
        return "upheld"
    return (attack.get("ruling") or {}).get("outcome", "open")


def _fixed(attack: dict) -> bool:
    return ((attack.get("repair") or {}).get("recheck") or {}).get("outcome") == "fixed"


def _line_count(path: Path) -> int:
    with path.open("rb") as f:
        return sum(1 for _ in f)


def _locator_problem(locator: str, root: Path | None, lines: dict[Path, int]) -> str | None:
    """`lines` caches line counts, so a file is read once however many attacks point into it."""
    m = LOCATOR.fullmatch(str(locator))
    first, last = (int(m["first"]), int(m["last"] or m["first"])) if m else (0, 0)
    if not 1 <= first <= last:
        return f"locator {locator!r} is not path:line or path:first-last"
    if root is None:
        return None
    path = (root / m["path"]).resolve()
    if path not in lines:
        lines[path] = _line_count(path) if path.is_relative_to(root.resolve()) and path.is_file() else 0
    return None if last <= lines[path] else f"locator {locator!r} does not resolve"


def _attack_problems(a: dict, author: str, root: Path | None, lines: dict[Path, int]) -> list[str]:
    out, name = [], a.get("id")
    if a.get("kind") not in KINDS:
        out.append(f"{name}: kind {a.get('kind')!r} is not one of {KINDS}")
    out += [f"{name}: names no {k}" for k in ("rule", "locator", "claim", "by") if _blank(a.get(k))]
    if _who(a.get("by")) == _who(author):
        out.append(f"{name}: attacked by the author")
    if bad_fam := _model_family_problem(a, str(name)):
        out.append(bad_fam)
    if a.get("locator") and (bad := _locator_problem(a["locator"], root, lines)):
        out.append(f"{name}: {bad}")
    defence, ruling, repair = a.get("defence"), a.get("ruling"), a.get("repair")
    if defence:
        if _blank(defence.get("by")):
            out.append(f"{name}: names no defender")
        if defence.get("response") not in RESPONSES:
            out.append(f"{name}: response {defence.get('response')!r} is not one of {RESPONSES}")
        elif defence["response"] == "rebut":
            if _blank(defence.get("evidence")):
                out.append(f"{name}: rebuttal cites no evidence")
            if not ruling:
                out.append(f"{name}: contested but not ruled")
    if ruling:
        if (defence or {}).get("response") != "rebut":
            out.append(f"{name}: ruled but not contested")
        if ruling.get("outcome") not in OUTCOMES:
            out.append(f"{name}: ruling {ruling.get('outcome')!r} is not one of {OUTCOMES}")
        if _blank(ruling.get("by")) or _who(ruling["by"]) in map(_who, (author, a.get("by"), (defence or {}).get("by"))):
            out.append(f"{name}: ruled by {ruling.get('by')!r}, who is unnamed or a party to it")
        if _blank(ruling.get("evidence")):
            out.append(f"{name}: ruling cites no evidence")
    if repair:
        recheck = repair.get("recheck")
        if _blank(repair.get("evidence")):
            out.append(f"{name}: repair cites no evidence")
        if not recheck:
            out.append(f"{name}: repaired but not re-checked")
        else:
            if recheck.get("outcome") not in RECHECKS:
                out.append(f"{name}: re-check {recheck.get('outcome')!r} is not one of {RECHECKS}")
            if _blank(recheck.get("by")) or _who(recheck["by"]) == _who(author):
                out.append(f"{name}: re-checked by the author or by nobody named")
            elif _who(recheck["by"]) == _who((defence or {}).get("by")):
                out.append(f"{name}: re-checked by the defender, who answered for the repair")
            if _blank(recheck.get("evidence")):
                out.append(f"{name}: re-check cites no evidence")
    return out


def _review_problems(r: dict, author: str, defenders: set[str], states: dict[str, str], owed: tuple = ()) -> list[str]:
    """`owed`: upheld attacks not yet repaired, which every review must charge to an axis that loses points."""
    out, name, axes = [], r.get("by"), r.get("axes")
    if _blank(name) or _who(name) == _who(author):
        out.append("reviewed by the author or by nobody named")
    elif _who(name) in defenders:
        out.append(f"reviewed by {name!r}, who defended the work")
    if bad_fam := _model_family_problem(r, str(name)):
        out.append(bad_fam)
    if not (isinstance(axes, list) and len(axes) == 5
            and all(type(x) in (int, float) and 0 <= x <= 20 for x in axes)):
        return out + [f"{name}: axes must be five scores, 0-20"]
    reasons = r.get("reasons") or {}
    out += [f"{name}: reasons name axis {k!r}" for k in reasons if k not in tuple("12345")]
    for i, score in enumerate(axes, 1):
        given = reasons.get(str(i)) or []
        if score < 20 and not given:
            out.append(f"{name}: axis {i} loses {20 - score} with no reason")
        for g in given:
            if g in states:
                if states[g] == "dismissed":
                    out.append(f"{name}: axis {i} charges {g}, which was dismissed")
            elif re.fullmatch(r"A\d+", str(g)):
                out.append(f"{name}: axis {i} charges {g}, which is not in the record")
            elif not re.match(r"limit: \S", str(g)):
                out.append(f"{name}: axis {i} reason {g!r} is neither an attack id nor a limit")
    charged = {str(g) for i, score in enumerate(axes, 1) if score < 20 for g in reasons.get(str(i)) or []}
    return out + [f"{name}: charges nothing to {i}, which is upheld and not repaired" for i in owed if i not in charged]


def problems(rec: dict, root: Path | None = None) -> list[str]:
    out = [f"{k} is missing" for k in ("work", "objective", "author") if not rec.get(k)]
    if rec.get("track") not in TRACKS:
        out.append(f"track {rec.get('track')!r} is not one of {TRACKS}")
    author, attacks, reviews = rec.get("author"), rec.get("attacks"), rec.get("reviews")
    if not isinstance(attacks, list) or not isinstance(reviews, list) or not reviews:
        return out + ["attacks must be a list and reviews a non-empty list"]
    ids = [a.get("id") for a in attacks]
    out += [f"attack id {i!r} is not A<number>" for i in ids if not re.fullmatch(r"A\d+", str(i))]
    out += [f"attack id {i} is used twice" for i, n in Counter(ids).items() if n > 1]
    lines: dict[Path, int] = {}
    for a in attacks:
        out += _attack_problems(a, author, root, lines)
    states = {a.get("id"): state(a) for a in attacks}
    owed = tuple(a.get("id") for a in attacks if state(a) == "upheld" and not _fixed(a))
    defenders = {_who((a.get("defence") or {}).get("by")) for a in attacks}
    for r in reviews:
        out += _review_problems(r, author, defenders, states, owed)
    if any(a.get("ruling") for a in attacks) and not rec.get("blind"):
        out.append("attacks were ruled but the record has no blind scores")
    for r in rec.get("blind") or []:  # scored before the rulings, so no attack was dismissed yet
        out += [f"blind: {p}" for p in _review_problems(r, author, defenders, dict.fromkeys(states, "open"))]
    for panel in (reviews, rec.get("blind") or []):
        out += [f"{n} reviews twice" for n, k in Counter(_who(r.get("by")) for r in panel).items() if k > 1]
    declared_families: dict[str, str] = {}
    for group in (attacks, reviews, rec.get("blind") or []):
        for entry in group:
            person, fam = _who(entry.get("by")), _model_family(entry)
            if person and fam is not None:
                if person in declared_families and declared_families[person] != fam:
                    out.append(
                        f"{entry.get('by')!r}: conflicting model_family values {declared_families[person]!r} and {fam!r}"
                    )
                else:
                    declared_families[person] = fam
    out += [f"planted {d} names {a}, which is not in the record"
            for d, a in (rec.get("planted") or {}).items() if a is not None and a not in states]
    return out


def summary(rec: dict) -> dict:
    """Counts for a sound record. false_attack_rate = dismissed / (upheld + dismissed); None if none is settled.
    A planted defect is missed if no attack found it or the attack that did was dismissed."""
    states = [state(a) for a in rec["attacks"]]
    dropped = {None} | {a["id"] for a, s in zip(rec["attacks"], states) if s == "dismissed"}
    upheld, dismissed, unsettled = (states.count(o) for o in OUTCOMES)
    outstanding = sum(s == "upheld" and not _fixed(a) for s, a in zip(states, rec["attacks"]))
    settled = upheld + dismissed
    planted = rec.get("planted") or {}
    groups = (rec["attacks"], rec["reviews"], rec.get("blind") or ())
    participants = {_who(item.get("by")) for g in groups for item in g if not _blank(item.get("by"))}
    families = sorted({fam for g in groups for item in g if (fam := _model_family(item)) is not None})
    return {
        "work": rec["work"], "track": rec["track"], "attacks": len(states),
        "upheld": upheld, "dismissed": dismissed, "open": unsettled, "outstanding": outstanding,
        "false_attack_rate": round(dismissed / settled, 4) if settled else None,
        "planted": len(planted), "planted_missed": sorted(d for d, a in planted.items() if a in dropped),
        "scores": {r["by"]: sum(r["axes"]) for r in rec["reviews"]},
        "blind_scores": {r["by"]: sum(r["axes"]) for r in rec.get("blind") or []},
        "families": families,
        "single_family_warning": len(participants) > 1 and len(families) < 2,
        "closed": not unsettled and not outstanding,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check an attack-and-defence review record.")
    ap.add_argument("record", type=Path)
    ap.add_argument("--root", type=Path)
    try:
        args = ap.parse_args(argv)
        rec = json.loads(args.record.read_text(encoding="utf-8"))
        if not isinstance(rec, dict):
            raise ValueError("the record must be a JSON object")
        found = problems(rec, args.root)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    except (OSError, ValueError, AttributeError, TypeError) as e:
        print(f"unreadable: {e}", file=sys.stderr)
        return 2
    if found:
        print("\n".join(found))
        return 1
    print(json.dumps(summary(rec), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
