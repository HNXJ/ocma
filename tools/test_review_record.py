"""Attack-and-defence review records: a sound record passes, each planted defect is caught."""
import copy
import json
from pathlib import Path

import pytest

from tools.review_record import main, problems, summary


def _record() -> dict:
    """One mathcode review: A1 conceded, repaired and re-checked; A2 rebutted and dismissed."""
    return {
        "work": "pkg/lagcorr.py@abc1234",
        "track": "mathcode",
        "objective": "Autocorrelation at every lag for n signals of length n",
        "author": "writer",
        "attacks": [
            {"id": "A1", "by": "r1", "kind": "objective", "rule": "same result at the lowest known cost",
             "locator": "pkg/lagcorr.py:3", "claim": "direct loop is O(n^3); FFT gives O(n^2 log n)",
             "defence": {"by": "writer", "response": "concede", "evidence": "timing at n=512, 1024, 2048"},
             "repair": {"evidence": "commit def5678", "recheck": {"by": "r1", "outcome": "fixed", "evidence": "slope 2.1"}}},
            {"id": "A2", "by": "r2", "kind": "logic", "rule": "circular vs linear correlation",
             "locator": "pkg/lagcorr.py:2", "claim": "FFT wraps around",
             "defence": {"by": "writer", "response": "rebut", "evidence": "zero-padded to 2n at line 2"},
             "ruling": {"by": "judge", "outcome": "dismissed", "evidence": "pkg/lagcorr.py:2 pads"}},
        ],
        "reviews": [
            {"by": "r1", "axes": [20, 19, 18, 18, 19],
             "reasons": {"2": ["limit: evenly sampled signals only"], "3": ["A1"], "4": ["limit: known method"],
                         "5": ["limit: no worked example"]}},
            {"by": "r2", "axes": [20, 20, 19, 18, 20],
             "reasons": {"3": ["A1"], "4": ["limit: known method"]}},
        ],
        "blind": [{"by": n, "axes": [20, 20, 20, 20, 20], "reasons": {}} for n in ("r1", "r2")],
        "planted": {"D1": "A1", "D2": None},
    }


def _broken(change) -> list[str]:
    rec = copy.deepcopy(_record())
    change(rec)
    return problems(rec)


def test_sound_record_passes_and_is_summarized():
    assert problems(_record()) == []
    s = summary(_record())
    assert (s["attacks"], s["upheld"], s["dismissed"], s["open"], s["outstanding"]) == (2, 1, 1, 0, 0)
    assert s["false_attack_rate"] == 0.5
    assert s["planted_missed"] == ["D2"]
    assert s["scores"] == {"r1": 94, "r2": 97}
    assert s["closed"] is True


def test_a_reviewer_may_rule_on_an_attack_they_had_no_part_in():
    """HN's ruling of 2026-12-22 (P-10): what bars a ruler is their part in that attack, not having attacked elsewhere."""
    assert _record()["attacks"][0]["by"] == "r1"
    assert _broken(lambda r: r["attacks"][1]["ruling"].update(by="r1")) == []


@pytest.mark.parametrize("change, expected", [
    (lambda r: r["attacks"][0].update(rule=""), "names no rule"),
    (lambda r: r["attacks"][0].update(locator=""), "names no locator"),
    (lambda r: r["attacks"][0].update(locator="nowhere"), "is not path:line"),
    (lambda r: r["attacks"][0].update(locator="pkg/lagcorr.py:3-1"), "is not path:line"),
    (lambda r: r["attacks"][0].update(kind="taste"), "kind"),
    (lambda r: r["attacks"][0].update(by="writer"), "attacked by the author"),
    (lambda r: r["attacks"][1].pop("ruling"), "contested but not ruled"),
    (lambda r: r["attacks"][0].update(ruling={"by": "judge", "outcome": "dismissed", "evidence": "x"}), "ruled but not contested"),
    (lambda r: r["attacks"][1]["ruling"].update(by="r2"), "ruled by"),
    (lambda r: r["attacks"][1]["ruling"].update(by="writer"), "ruled by"),
    (lambda r: r["attacks"][1]["ruling"].update(evidence=""), "ruling cites no evidence"),
    (lambda r: r["attacks"][1]["defence"].update(evidence=""), "rebuttal cites no evidence"),
    (lambda r: r["attacks"][0]["repair"]["recheck"].update(by="writer"), "re-checked by the author"),
    (lambda r: r["attacks"][0]["repair"].pop("recheck"), "repaired but not re-checked"),
    (lambda r: r["attacks"][0]["repair"].pop("evidence"), "repair cites no evidence"),
    (lambda r: r["attacks"].append(copy.deepcopy(r["attacks"][0])), "used twice"),
    (lambda r: r["reviews"][0]["reasons"].pop("3"), "loses 2 with no reason"),
    (lambda r: r["reviews"][1]["reasons"].update({"4": ["A2"]}), "charges A2, which was dismissed"),
    (lambda r: r["reviews"][1]["reasons"].update({"4": ["A9"]}), "charges A9, which is not in the record"),
    (lambda r: r["reviews"][1]["reasons"].update({"4": ["could be nicer"]}), "neither an attack id nor a limit"),
    (lambda r: r["reviews"][1]["axes"].__setitem__(0, 21), "0-20"),
    (lambda r: r["reviews"][0].update(by="writer"), "reviewed by the author"),
    (lambda r: r["reviews"][1].update(by="r1"), "reviews twice"),
    (lambda r: (r["attacks"][0].pop("repair"), r["reviews"][1]["reasons"].update({"3": ["limit: x"]})),
     "charges nothing to A1"),
    (lambda r: (r["attacks"][0].pop("repair"), r["reviews"][1].update(axes=[20] * 5, reasons={"3": ["A1"]})),
     "charges nothing to A1"),
    (lambda r: r["attacks"][0]["repair"].update(evidence="  "), "repair cites no evidence"),
    (lambda r: r["attacks"][1]["defence"].update(evidence="\t"), "rebuttal cites no evidence"),
    (lambda r: r["attacks"][1]["ruling"].update(evidence=" "), "ruling cites no evidence"),
    (lambda r: r["attacks"][1]["ruling"].update(by=" "), "unnamed"),
    (lambda r: r["attacks"][0]["repair"]["recheck"].update(by=""), "nobody named"),
    (lambda r: r["attacks"][0].update(claim=" "), "names no claim"),
    (lambda r: r["attacks"][0].update(locator=" pkg/lagcorr.py:3"), "is not path:line"),
    (lambda r: r["attacks"][0].update(locator="pkg/lagcorr.py:\u0661"), "is not path:line"),
    (lambda r: r.update(blind=[{"by": "r1", "axes": [20, 20, 20, 20], "reasons": {}}]), "0-20"),
    (lambda r: r["attacks"][1]["defence"].pop("by"), "names no defender"),
    (lambda r: r["attacks"][1]["ruling"].update(by="r2 "), "ruled by"),
    (lambda r: r["attacks"][1]["ruling"].update(by=" Writer"), "ruled by"),
    (lambda r: r["attacks"][0].update(by="Writer"), "attacked by the author"),
    (lambda r: r["attacks"][0]["repair"]["recheck"].update(by="WRITER"), "re-checked by the author"),
    (lambda r: r["reviews"][1].update(by="R1"), "reviews twice"),
    (lambda r: r.update(track="poetry"), "track"),
    (lambda r: r.update(objective=""), "objective"),
    (lambda r: r["planted"].update(D1="A9"), "planted D1"),
    (lambda r: (r["attacks"][0]["defence"].update(by="dee"), r["attacks"][0]["repair"]["recheck"].update(by=" Dee")),
     "A1: re-checked by the defender"),
    (lambda r: (r["attacks"][1]["defence"].update(by="dee"), r["reviews"][1].update(by="Dee ")),
     "reviewed by 'Dee ', who defended"),
    (lambda r: (r["attacks"][1]["defence"].update(by="dee"), r["blind"][1].update(by="dee")),
     "blind: reviewed by 'dee', who defended"),
    (lambda r: r.pop("blind"), "no blind scores"),
    (lambda r: r.update(blind=[]), "no blind scores"),
])
def test_each_planted_defect_is_caught(change, expected):
    found = _broken(change)
    assert any(expected in p for p in found), found


def test_defect_found_only_by_a_dismissed_attack_is_missed():
    rec = _record()
    rec["planted"] = {"D1": "A1", "D2": "A2"}
    assert summary(rec)["planted_missed"] == ["D2"]


def test_blind_scores_are_kept_beside_the_final_ones():
    rec = _record()
    rec["blind"] = [{"by": "r1", "axes": [20, 19, 17, 18, 19], "reasons": {
        "2": ["limit: x"], "3": ["A1"], "4": ["A2"], "5": ["limit: y"]}}]  # A2 was dismissed only later
    assert problems(rec) == []
    assert summary(rec)["blind_scores"] == {"r1": 93}


def test_undefended_attack_counts_as_upheld_and_stays_outstanding():
    rec = _record()
    del rec["attacks"][0]["defence"], rec["attacks"][0]["repair"]
    assert problems(rec) == []
    s = summary(rec)
    assert s["upheld"] == 1 and s["outstanding"] == 1 and s["closed"] is False


def test_open_ruling_blocks_closure_without_being_a_problem():
    rec = _record()
    rec["attacks"][1]["ruling"].update(outcome="open", evidence="needs the raw traces")
    assert problems(rec) == []
    s = summary(rec)
    assert s["open"] == 1 and s["closed"] is False and s["false_attack_rate"] == 0.0


def test_clean_review_is_complete():
    rec = _record()
    rec.update(attacks=[], planted={}, reviews=[{"by": "r1", "axes": [20] * 5, "reasons": {}}])
    del rec["blind"]  # nothing was ruled, so no score can have moved
    assert problems(rec) == []
    s = summary(rec)
    assert s["false_attack_rate"] is None and s["closed"] is True and s["scores"] == {"r1": 100}


def test_locators_resolve_under_root(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "lagcorr.py").write_text("a\nb\nc\n", encoding="utf-8")
    assert problems(_record(), root=tmp_path) == []
    rec = _record()
    rec["attacks"][0]["locator"] = "pkg/lagcorr.py:9"
    assert any("does not resolve" in p for p in problems(rec, root=tmp_path))
    rec["attacks"][0]["locator"] = "pkg/lagcorr.py:2-9"
    assert any("does not resolve" in p for p in problems(rec, root=tmp_path))
    (tmp_path / "pkg" / "lagcorr.py").write_text("a\nb\x0cb\nc\n", encoding="utf-8")  # a form feed is no line end
    rec["attacks"][0]["locator"] = "pkg/lagcorr.py:4"
    assert any("does not resolve" in p for p in problems(rec, root=tmp_path))
    rec["attacks"][0]["locator"] = "../outside.py:1"
    assert any("does not resolve" in p for p in problems(rec, root=tmp_path))


@pytest.mark.parametrize("name, counts", [
    ("self_review_2026-12-21.json", dict(attacks=50, upheld=46, dismissed=4, open=0, outstanding=0, closed=True)),
    ("mathcode_review_2026-12-21.json", dict(attacks=88, upheld=82, dismissed=6, open=0, outstanding=0, closed=True)),
])
def test_stored_reviews_are_sound_and_say_whether_they_are_closed(name, counts):
    stored = Path(__file__).resolve().parents[1] / "evidence/ocma_review" / name
    rec = json.loads(stored.read_text(encoding="utf-8"))
    assert problems(rec) == []
    assert {k: summary(rec)[k] for k in counts} == counts


def test_command_line_exit_codes(tmp_path, capsys):
    good, bad, junk = tmp_path / "good.json", tmp_path / "bad.json", tmp_path / "junk.json"
    good.write_text(json.dumps(_record()), encoding="utf-8")
    rec = _record()
    rec["attacks"][0]["rule"] = ""
    bad.write_text(json.dumps(rec), encoding="utf-8")
    junk.write_text("{", encoding="utf-8")
    assert main([str(good)]) == 0
    assert json.loads(capsys.readouterr().out)["upheld"] == 1
    assert main([str(bad)]) == 1
    assert main([str(junk)]) == 2
    assert main([]) == 2


# method/review.js runs in an external agent runner; here a stub plays every agent.
STUB = r"""
const [script, scenario] = cliArgs;
const body = files.readFileSync(script, 'utf8').replace('export const meta', 'const meta');
const calls = [];
const hits = scenario === 'clean' ? [] : [
  { kind: 'logic', rule: 'no circular test', locator: 'a.py:1', claim: 'tests its own output' },
  { kind: 'rule', rule: 'units stated', locator: 'a.py:2', claim: 'no unit' }];
const agent = async (prompt, o) => {
  calls.push(o.label);
  if (o.label === 'attack:r2' && scenario === 'lost') return null;
  const again = calls.filter(c => c === o.label).length > 1;
  if (scenario === 'stubborn' && o.label === 'rule') return { rulings: [] };
  if (scenario === 'slips' && o.label === 'defend') return { defences: [{ id: 'A1', response: 'rebut', evidence: 'x' }, { id: 'A2', response: 'concede', evidence: '' }] };
  if (scenario === 'slips' && !again) {
    if (o.label === 'attack:r1') return { attacks: [{ ...hits[0], locator: 'a.py:3-1' }], axes: [16, 20, 20, 20, 20], reasons: { 1: ['#1'] } };
    if (o.label === 'rule') return {};
    if (o.label === 'score:r2') return { axes: [20, 20, 20, 20, 20], reasons: { 1: ['A2'] } };
  }
  if (scenario === 'sloppy' && !again) {
    if (o.label === 'attack:r2') return { attacks: [], axes: [18, 20, 20, 20, 20], reasons: { 1: ['A1'] } };
    if (o.label === 'defend') return { defences: [{ id: 'A1', response: 'rebut', evidence: '' }, { id: 'A1', response: 'concede', evidence: 'x' }] };
    if (o.label === 'rule') return { rulings: [{ id: 'A1', outcome: 'dismissed', evidence: ' ' }] };
    if (o.label === 'score:r1') return { axes: [18, 20, 20, 20, 20], reasons: { 1: ['A1'] } };
    if (o.label === 'score:r2') return { axes: [20, 20, 20, 20, 20], reasons: {} };
  }
  if (o.label === 'attack:r1' && hits.length) return { attacks: hits, axes: [16, 20, 20, 20, 20], reasons: { 1: ['#1', '#2'] } };
  if (o.label.startsWith('attack:')) return { attacks: o.label === 'attack:r1' ? hits : [], axes: [20, 20, 20, 20, 20], reasons: {} };
  if (o.label === 'defend' && scenario === 'conceded') return { defences: hits.map((_, i) => ({ id: `A${i + 1}`, response: 'concede', evidence: 'repair named' })) };
  if (o.label.startsWith('score:') && scenario === 'conceded') return { axes: [18, 20, 20, 20, 20], reasons: { 1: ['A1', 'A2'] } };
  if (o.label === 'defend') return { defences: [{ id: 'A1', response: 'rebut', evidence: 'a.py:1 compares with an analytic answer' }, { id: 'A2', response: 'concede', evidence: 'added mV' }] };
  if (o.label === 'rule') return { rulings: [{ id: 'A1', outcome: 'dismissed', evidence: 'a.py:1' }] };
  if (o.label.startsWith('score:')) return { axes: [18, 20, 20, 20, 20], reasons: { 1: ['A2'] } };
  throw new Error('unexpected call ' + o.label);
};
const parallel = (fns) => Promise.all(fns.map(f => f()));
const F = Object.getPrototypeOf(async function () {}).constructor;
const args = { ocma: '/o', repo: '/r', work: 'a.py@1', track: 'science', objective: 'recover a known rate', author: 'writer', rules: ['method/ontology_core.md'], reviewers: 2 };
Object.assign(args, { badtrack: { track: 'poetry' }, badrules: { rules: 'a.md' }, nopanel: { reviewers: -1 },
  zeropanel: { reviewers: 0 }, badname: { author: ' R1' }, numbername: { author: 5 } }[scenario]);
new F('args', 'log', 'parallel', 'agent', body)(args, () => {}, parallel, agent)
  .then(record => console.log(JSON.stringify({ record, calls })), e => console.log(JSON.stringify({ error: e.message, calls })));
"""


def test_review_script_returns_a_sound_record(run_js):
    out = run_js("review.js", STUB, "contested")
    assert problems(out["record"]) == []
    s = summary(out["record"])
    assert (s["attacks"], s["upheld"], s["dismissed"], s["outstanding"]) == (2, 1, 1, 1)
    assert out["calls"] == ["attack:r1", "attack:r2", "defend", "rule", "score:r1", "score:r2"]


def test_review_script_stops_after_a_clean_attack_round(run_js):
    out = run_js("review.js", STUB, "clean")
    assert problems(out["record"]) == [] and out["record"]["attacks"] == []
    assert out["calls"] == ["attack:r1", "attack:r2"]


def test_review_script_asks_for_no_score_that_would_not_change(run_js):
    """r1 found both attacks and both were conceded, so r1's first score stands and only r2 scores again."""
    out = run_js("review.js", STUB, "conceded")
    assert problems(out["record"]) == []
    assert out["calls"] == ["attack:r1", "attack:r2", "defend", "score:r2"]


def test_review_script_keeps_the_blind_scores(run_js):
    rec = run_js("review.js", STUB, "contested")["record"]
    assert rec["blind"][0] == {"by": "r1", "axes": [16, 20, 20, 20, 20], "reasons": {"1": ["A1", "A2"]}}


def test_review_script_asks_once_more_when_an_answer_breaks_the_record(run_js):
    out = run_js("review.js", STUB, "sloppy")
    assert problems(out["record"]) == []
    for label in ("attack:r2", "defend", "rule", "score:r1", "score:r2"):
        assert out["calls"].count(label) == 2, label


def test_review_script_refuses_what_the_checker_refuses_and_no_more(run_js):
    """Asked again: a reversed line range, an answer that misses its schema, an upheld attack charged on a full
    axis. Not asked again: a concession that names no repair, which the checker allows."""
    out = run_js("review.js", STUB, "slips")
    assert problems(out["record"]) == []
    assert {c: out["calls"].count(c) for c in ("attack:r1", "defend", "rule", "score:r2")} == {
        "attack:r1": 2, "defend": 1, "rule": 2, "score:r2": 2}


@pytest.mark.parametrize("scenario, message", [
    ("lost", "r2"), ("badtrack", "track"), ("stubborn", "no ruling"), ("badrules", "args.rules must"),
    ("nopanel", "args.reviewers"), ("zeropanel", "args.reviewers"), ("badname", "args.author"),
    ("numbername", "args.author")])
def test_review_script_fails_closed(run_js, scenario, message):
    assert message in run_js("review.js", STUB, scenario)["error"]


def test_model_family_tracking_is_optional_and_backward_compatible():
    rec = _record()
    assert problems(rec) == []
    s = summary(rec)
    assert s["families"] == []
    assert s["single_family_warning"] is True


def test_model_family_multi_family_clears_warning():
    rec = _record()
    rec["attacks"][0]["model_family"] = "Alpha"
    rec["attacks"][1]["model_family"] = "beta"
    rec["reviews"][0]["model_family"] = "alpha"
    rec["reviews"][1]["model_family"] = "Beta "
    rec["blind"][0]["model_family"] = "ALPHA"
    rec["blind"][1]["model_family"] = "beta"
    assert problems(rec) == []
    s = summary(rec)
    assert s["families"] == ["alpha", "beta"]
    assert s["single_family_warning"] is False


def test_model_family_single_family_multi_reviewer_warns():
    rec = _record()
    rec["attacks"][0]["model_family"] = "alpha"
    rec["attacks"][1]["model_family"] = "alpha"
    rec["reviews"][0]["model_family"] = "alpha"
    rec["reviews"][1]["model_family"] = "alpha"
    assert problems(rec) == []
    s = summary(rec)
    assert s["families"] == ["alpha"]
    assert s["single_family_warning"] is True


@pytest.mark.parametrize("change, expected", [
    (lambda r: r["attacks"][0].update(model_family=""), "model_family"),
    (lambda r: r["reviews"][0].update(model_family="   "), "model_family"),
    (lambda r: r["blind"][0].update(model_family=123), "model_family"),
    (lambda r: (r["attacks"][0].update(model_family="alpha"), r["reviews"][0].update(model_family="beta")),
     "conflicting model_family"),
    (lambda r: (r["reviews"][0].update(model_family="alpha"), r["blind"][0].update(model_family="gamma")),
     "conflicting model_family"),
])
def test_model_family_invalid_or_conflicting_values_fail(tmp_path, change, expected):
    rec = copy.deepcopy(_record())
    change(rec)
    found = problems(rec)
    assert any(expected in p for p in found), found
    bad_file = tmp_path / "bad_fam.json"
    bad_file.write_text(json.dumps(rec), encoding="utf-8")
    assert main([str(bad_file)]) == 1
