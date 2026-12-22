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
    assert out["peak"] <= 6
    assert [r and r["task"] for r in results] == ["t1", None, "t3", "t4"]
    assert [len(r["scores"]) for r in results if r] == [2, 0, 2]
    assert not any(label.startswith("score:t3") for label in out["starts"])


def test_work_mode_uses_every_slot_the_cap_allows(run_js):
    """A task runs its worker and then its scorers, never both, so 6 agents and 2 scorers make 3 lanes, not 2."""
    out = run_js("council.js", STUB, "work")
    assert [out["starts"][f"work:t{i}"] for i in (1, 2, 3)] == [0, 0, 0]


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
