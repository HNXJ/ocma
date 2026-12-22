"""method/council.js: the agent cap holds, no slot waits for a wave, and results keep the order of the input."""
import json

import pytest

STUB = r"""
const [script, mode, patch] = cliArgs;
const body = files.readFileSync(script, 'utf8').replace('export const meta', 'const meta');
let clock = 0, running = 0, peak = 0;
const starts = {}, waiting = [];
// Simulated time: a call ends when every other live call has asked to wait too, shortest first.
const sleep = (t) => new Promise(done => waiting.push({ at: clock + t, done }));
const tick = () => { if (!waiting.length) return; waiting.sort((a, b) => a.at - b.at); const w = waiting.shift(); clock = w.at; w.done(); };
const pump = setInterval(tick, 0);
const agent = async (prompt, o) => {
  starts[o.label] = clock; running += 1; peak = Math.max(peak, running);
  await sleep(o.label.includes('p1:') || o.label.endsWith(':t1') ? 100 : 10);
  running -= 1;
  if (o.label === 'work:t2') throw new Error('worker lost');
  if (o.label === 'work:t3') return null;
  return o.label.startsWith('work') ? 'report ' + o.label : { units: [{ unit: o.label, scores: {}, evidence: {}, notes: '' }] };
};
const parallel = (fns) => Promise.all(fns.map(f => Promise.resolve().then(f).catch(() => null)));
const config = { id: 'c', prompt: 'p.md', ontology: { version: 'v', glossary: 'g.md', core: 'o.md' }, agreement: { feedback_spread: 0.4 },
  round: { agents_max: 6, model: 'claude-haiku-5-5', effort: 'medium' }, modes: { work: { peer_scorers: 2 } },
  runner: { keys: ['k'], raters_per_unit: 3, rated_tree: ['x/'], excluded: ['y/'] } };
for (const [path, value] of Object.entries(JSON.parse(patch || '{}'))) {
  const keys = path.split('.'), last = keys.pop();
  keys.reduce((d, k) => d[k], config)[last] = value ?? undefined;
}
const args = { config, ocma: '/o', repo: '/r', mode, packets: [[1], [2], [3], [4], [5]],
  tasks: [1, 2, 3, 4].map(i => ({ id: `t${i}`, packet: 'do', clone: '/c' })) };
const F = Object.getPrototypeOf(async function () {}).constructor;
const result = await new F('args', 'log', 'parallel', 'agent', body)(args, () => {}, parallel, agent);
clearInterval(pump);
console.log(JSON.stringify({ result, starts, peak, clock }));
"""


def test_rate_mode_fills_a_free_slot_at_once(run_js):
    out = run_js("council.js", STUB, "rate")
    assert out["peak"] <= 6
    batches = out["result"]["batches"]
    assert [b["units"] for b in batches] == [[1], [2], [3], [4], [5]]
    assert [len(b["first"]) for b in batches] == [len(b["second"]) for b in batches] == [3] * 5
    assert out["starts"]["rate:p5:A"] < 100, "packet 5 waited for the slow packet 1"


def test_work_mode_keeps_order_and_scores_no_missing_report(run_js):
    out = run_js("council.js", STUB, "work")
    results = out["result"]["results"]
    assert [r and r["task"] for r in results] == ["t1", None, "t3", "t4"]
    assert [len(r["scores"]) for r in results if r] == [2, 0, 2]
    assert not any(label.startswith("score:t3") for label in out["starts"])


@pytest.mark.parametrize("agents_max, scorers, peak", [(6, 2, 3), (16, 3, 3), (2, 2, 2), (6, 5, 3)])
def test_work_mode_fills_three_lanes_and_no_more_whatever_the_config_allows(run_js, agents_max, scorers, peak):
    """Workers write and scorers review them, so both count towards the 3-lane cap of formations/ (HN, 2026-12-22)."""
    out = run_js("council.js", STUB, "work", json.dumps({"round.agents_max": agents_max, "modes.work.peer_scorers": scorers}))
    assert out["peak"] == peak
    assert [out["starts"][f"work:t{i}"] for i in range(1, peak + 1)] == [0] * peak
    assert [r and len(r["scores"]) for r in out["result"]["results"]] == [scorers, None, 0, scorers]


def test_rate_mode_may_run_more_than_three(run_js):
    assert run_js("council.js", STUB, "rate")["peak"] == 6


@pytest.mark.parametrize("mode, patch, match", [
    ("work", {"round.agents_max": None}, "round.agents_max"),
    ("rate", {"round.agents_max": 0}, "round.agents_max"),
    ("work", {"modes.work.peer_scorers": None}, "modes.work.peer_scorers"),
    ("work", {"modes.work.peer_scorers": 10}, "modes.work.peer_scorers"),
    ("rate", {"runner.raters_per_unit": 7}, "runner.raters_per_unit"),
    ("rate", {"round.model": "claude-instant-1.2"}, "round.model"),
    ("work", {"round.model": None}, "round.model"),
])
def test_a_config_that_would_run_nobody_or_too_many_or_another_model_is_refused(run_js, mode, patch, match):
    with pytest.raises(AssertionError, match=match):
        run_js("council.js", STUB, mode, json.dumps(patch))


def test_an_unknown_mode_is_refused(run_js):
    with pytest.raises(AssertionError, match="args.mode"):
        run_js("council.js", STUB, "poetry")


# One packet, three raters, each call answered from a table: {label: agent output or null}.
FEEDBACK_STUB = r"""
const [script, agreement, table] = cliArgs;
const body = files.readFileSync(script, 'utf8').replace('export const meta', 'const meta');
const answers = JSON.parse(table), prompts = {}, logs = [];
const agent = async (prompt, o) => { prompts[o.label] = prompt; return answers[o.label] ?? null; };
const parallel = (fns) => Promise.all(fns.map(f => Promise.resolve().then(f).catch(() => null)));
const config = { id: 'c', prompt: 'p.md', ontology: { version: 'v', glossary: 'g.md' }, agreement: JSON.parse(agreement),
  round: { agents_max: 6, model: 'claude-haiku-5-5', effort: 'medium' },
  runner: { keys: ['close', 'edge', 'far', 'mixed', 'none'], raters_per_unit: 3, rated_tree: ['x/'], excluded: ['y/'] } };
const args = { config, ocma: '/o', repo: '/r', mode: 'rate', packets: [[1, 2]] };
const F = Object.getPrototypeOf(async function () {}).constructor;
const result = await new F('args', 'log', 'parallel', 'agent', body)(args, m => logs.push(m), parallel, agent);
console.log(JSON.stringify({ batch: result.batches[0], prompts, logs }));
"""

KEYS = ["close", "edge", "far", "mixed", "none"]
CONTESTED = {"feedback_spread": 0.4, "feedback_scope": "contested"}
FIRST = {  # unit 1: "far" spreads 0.6 and "mixed" is a number for some raters only; "close" and "edge" spread exactly 0.4
    "A": [0.2, 0.6, 0.0, None, None],
    "B": [0.6, 1.0, 0.6, 0.0, None],
    "C": [0.6, 1.0, 0.6, 0.0, None],
}


def _rating(unit, values, tag):
    """One unit as a rater returns it, with a line of evidence that names the round for every non-null score."""
    scores = dict(zip(KEYS, values))
    return {"unit": unit, "scores": scores, "notes": tag,
            "evidence": {k: f"{tag}/{k}.py:1" for k, v in scores.items() if v is not None}}


def _table(second_of=lambda r: [_rating(1, [-1.0] * 5, "second"), _rating(2, [-1.0] * 5, "second")]):
    """Unit 1 is scored as FIRST; all raters agree on unit 2. Rater C writes its unit ids as strings."""
    table = {}
    for r, values in FIRST.items():
        ids = ("1", "2") if r == "C" else (1, 2)
        table[f"rate:p1:{r}"] = {"units": [_rating(ids[0], values, "first"), _rating(ids[1], [1.0] * 5, "first")]}
        second = second_of(r)
        table[f"feedback:p1:{r}"] = None if second is None else {"units": second}
    return table


def _feedback(run_js, table, agreement=CONTESTED):
    return run_js("council.js", FEEDBACK_STUB, json.dumps(agreement), json.dumps(table))


def test_feedback_scope_contested_keeps_first_round_scores_and_evidence_in_every_other_cell(run_js):
    out = _feedback(run_js, _table())
    for (r, values), rater in zip(FIRST.items(), out["batch"]["second"]):
        one, two = rater["units"]
        assert one["scores"] == {**dict(zip(KEYS, values)), "far": -1.0, "mixed": -1.0}, r
        assert one["evidence"]["far"] == "second/far.py:1" and one["evidence"]["mixed"] == "second/mixed.py:1", r
        assert one["evidence"]["close"] == "first/close.py:1" and "none" not in one["evidence"], r
        assert two == out["batch"]["first"]["ABC".index(r)]["units"][1], r


def test_feedback_scope_contested_asks_only_about_the_contested_cells(run_js):
    prompts = _feedback(run_js, _table())["prompts"]
    for r in FIRST:
        assert 'Contested cells, by unit: {"1":["far","mixed"]}' in prompts[f"feedback:p1:{r}"], r
        assert "For every factor where your score differs" not in prompts[f"feedback:p1:{r}"], r


def test_feedback_scope_contested_asks_nobody_when_nothing_is_contested(run_js):
    table = _table()
    for r in FIRST:
        table[f"rate:p1:{r}"] = table["rate:p1:A"]
    out = _feedback(run_js, table)
    assert not any(label.startswith("feedback:") for label in out["prompts"])
    assert out["batch"]["second"] == out["batch"]["first"]


def test_feedback_scope_contested_holds_what_the_second_round_leaves_out(run_js):
    """A unit left out keeps its first-round scores, and the record says so; a second round that fails stays null."""
    out = _feedback(run_js, _table(lambda r: None if r == "B" else [_rating(2, [-1.0] * 5, "second")]))
    first, second = out["batch"]["first"], out["batch"]["second"]
    assert second[1] is None
    for i in (0, 2):
        one, two = second[i]["units"]
        assert one == first[i]["units"][0] | {"notes": "first; no second-round answer for this unit, so its first-round scores stand"}
        assert two == first[i]["units"][1]
    assert any("feedback:p1:A" in m and "unit 1" in m for m in out["logs"]), out["logs"]


def test_feedback_scope_absent_behaves_as_before(run_js):
    table = _table()
    out = _feedback(run_js, table, {"feedback_spread": 0.4})
    assert out["batch"]["second"] == [table[f"feedback:p1:{r}"] for r in FIRST]
    assert all("For every factor where your score differs from another rater's by more than 0.4" in
               out["prompts"][f"feedback:p1:{r}"] for r in FIRST)


@pytest.mark.parametrize("agreement, match", [
    ({"feedback_spread": 0.4, "feedback_scope": "contsted"}, "agreement.feedback_scope"),
    ({"feedback_scope": "contested"}, "agreement.feedback_spread"),
])
def test_feedback_scope_that_cannot_be_applied_is_refused(run_js, agreement, match):
    with pytest.raises(AssertionError, match=match):
        _feedback(run_js, _table(), agreement)
