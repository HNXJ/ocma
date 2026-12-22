// Workflow script for an external agent-runner runtime providing globals:
// args, log, parallel, and agent (not standalone Node.js).
export const meta = {
  name: 'ocma-council',
  description: 'OCMA team run from a subject config: rate (council scores units, one feedback round) or work (swarm of workers, each result peer-scored on W8)',
  phases: [{ title: 'Rate', model: 'haiku' }, { title: 'Feedback', model: 'haiku' }, { title: 'Work', model: 'haiku' }, { title: 'Score', model: 'haiku' }],
}
// args: { config: <configs/ocma-<subject>.json object>, ocma: <ocma root path>, repo: <local subject tree>,
//         mode: 'rate' | 'work',
//         packets: [[unit, ...], ...]          (rate; the keeper builds them from modes.rate.inventory, runner.units_per_packet)
//         tasks: [{ id, packet, clone }] }     (work; packet text; clone = the worker's own `_temp_` clone)
// Rate mode only reads: at most round.agents_max agents run at once. In work mode agents write and review, so the 3-lane cap
// of formations/ holds as well (HN, 2026-12-22). The next packet, worker or scorer starts as soon as a place is free.
// Rate mode needs the optional `runner` block (keys, raters_per_unit, rated_tree, excluded; tools/check_config.py).
const C = args.config
const OCMA = args.ocma
const REPO = args.repo
const count = (name, n, top = Infinity) => {
  if (!Number.isInteger(n) || n < 1 || n > top) throw new Error(`${name} must be a whole number from 1${top < Infinity ? ` to ${top}` : ''}, got ${n}`)
  return n
}
const MAX = count('round.agents_max', C.round.agents_max)
const MODEL = (/^claude-(haiku|sonnet|opus|fable)-\d/.exec(C.round.model) || [])[1]
if (!MODEL) throw new Error(`round.model ${C.round.model} is not a pinned id of a model family this script can run`)
log(`pinned model ${C.round.model}, run as the runner's current ${MODEL}`)
const EFFORT = C.round.effort
if (!OCMA || !REPO) throw new Error('args.ocma and args.repo are required')
const scoreSchema = (keys) => {
  const props = {}
  for (const k of keys) props[k] = { type: ['number', 'null'] }
  return {
    type: 'object',
    properties: { units: { type: 'array', items: { type: 'object', properties: {
      unit: { type: ['integer', 'string'] },
      scores: { type: 'object', properties: props, required: keys },
      evidence: { type: 'object', additionalProperties: { type: 'string' } },
      notes: { type: 'string' },
    }, required: ['unit', 'scores', 'evidence', 'notes'] } } },
    required: ['units'],
  }
}
// Run fn over items, at most n at a time. Results keep the order of the items; one that throws gives null.
const pool = async (items, n, fn) => {
  const out = Array(items.length).fill(null)
  let next = 0
  await parallel(Array.from({ length: Math.min(n, items.length) }, () => async () => {
    while (next < items.length) {
      const i = next++
      try { out[i] = await fn(items[i], i) } catch (e) { log(`item ${i + 1}/${items.length} failed: ${e.message}`) }
    }
  }))
  return out
}
// lane(fn) runs fn as soon as fewer than n others run, first come first served.
const lanes = (n) => {
  const waiting = []
  let free = n
  return async (fn) => {
    if (free > 0) free--
    else await new Promise(go => waiting.push(go))
    try { return await fn() } finally {
      const go = waiting.shift()
      if (go) go()
      else free++
    }
  }
}
const opts = (label, phase, schema) => ({ label, phase, model: MODEL, effort: EFFORT, ...(schema ? { schema } : {}) })

if (args.mode === 'rate') {
  const R = C.runner
  if (!R) throw new Error(`${C.id} has no runner block; rate mode needs one`)
  if (!C.prompt) throw new Error(`${C.id} has no frozen prompt; rate mode needs one`)
  const raters = Array.from({ length: count('runner.raters_per_unit', R.raters_per_unit, MAX) }, (_, i) => String.fromCharCode(65 + i))
  const schema = scoreSchema(R.keys)
  // agreement.feedback_scope 'contested': the second round may move contested cells only (method/ontology_core.md).
  const SCOPE = C.agreement.feedback_scope
  const SPREAD = C.agreement.feedback_spread
  if (SCOPE !== undefined && SCOPE !== 'contested') throw new Error(`agreement.feedback_scope must be 'contested' or absent, got ${SCOPE}`)
  if (SCOPE && !(typeof SPREAD === 'number' && SPREAD >= 0)) throw new Error(`agreement.feedback_spread must be a number from 0, got ${SPREAD}`)
  // {unit: [key, ...]}: first-round scores more than SPREAD apart, or a number from some raters and null from others.
  const contestedCells = (first) => {
    const rows = {}, cells = {}
    for (const rater of first) for (const u of rater ? rater.units : []) (rows[u.unit] ||= []).push(u.scores)
    for (const [unit, given] of Object.entries(rows)) {
      const keys = R.keys.filter(k => {
        const nums = given.map(s => s[k]).filter(v => v != null)
        return nums.length > 0 && (nums.length < given.length || Math.max(...nums) - Math.min(...nums) > SPREAD + 1e-9)
      })
      if (keys.length) cells[unit] = keys
    }
    return cells
  }
  // The first-round output, with score and evidence taken from the second round in the asked cells only.
  const hold = (mine, again, asked, label) => ({ units: mine.units.map(u => {
    const keys = asked[u.unit]
    if (!keys) return u
    const v = again.units.find(x => String(x.unit) === String(u.unit))
    if (!v) {
      log(`${label} did not return contested unit ${u.unit}; its first-round scores stand`)
      return { ...u, notes: [u.notes, 'no second-round answer for this unit, so its first-round scores stand'].filter(Boolean).join('; ') }
    }
    const scores = { ...u.scores }, evidence = { ...u.evidence }
    for (const k of keys) {
      scores[k] = v.scores[k]
      evidence[k] = v.evidence[k]
    }
    return { unit: u.unit, scores, evidence, notes: v.notes }
  }) })
  const base = (r, units) => `You are ${C.id} ${C.ontology.version} rater ${r}. Read ${OCMA}/${C.prompt} and the glossary ${OCMA}/${C.ontology.glossary} first and follow them exactly; where the prompt names another glossary path, use this one. Assigned units: ${units.join(', ')}. Search only ${R.rated_tree.join(', ')} under ${REPO}; never cite ${R.excluded.join(', ')} or anything under ${OCMA}. Score every factor key per unit; evidence: one string per non-zero factor with path:line citations relative to ${REPO} plus a few words. Work independently; edit nothing.`
  log(`${args.packets.length} packets x ${raters.length} raters, at most ${MAX} agents at once`)
  const out = await pool(args.packets, Math.floor(MAX / raters.length), async (units, pi) => {
    const first = await parallel(raters.map(r => () => agent(base(r, units), opts(`rate:p${pi + 1}:${r}`, 'Rate', schema))))
    const cells = SCOPE ? contestedCells(first) : {}
    const second = await parallel(raters.map((r, i) => async () => {
      if (!first[i]) return null
      const asked = Object.fromEntries(first[i].units.filter(u => cells[u.unit]).map(u => [u.unit, cells[u.unit]]))
      if (SCOPE && !Object.keys(asked).length) return first[i]
      const others = raters.map((o, j) => j === i || !first[j] ? null : `Rater ${o}: ${JSON.stringify(first[j])}`).filter(Boolean).join('\n\n')
      const task = SCOPE
        ? `Contested cells, by unit: ${JSON.stringify(asked)} (first-round scores more than ${SPREAD} apart, or a number from some raters and null from others). For these cells only, re-open the cited evidence (yours and theirs), then revise or keep; in notes list each as "key: kept|revised because <path:line>". Every other cell keeps your first-round score, whatever you return.`
        : `For every factor where your score differs from another rater's by more than ${SPREAD}, re-open the cited evidence (yours and theirs), then revise or keep; in notes list each as "key: kept|revised because <path:line>".`
      const label = `feedback:p${pi + 1}:${r}`
      const again = await agent(base(r, units) + `\n\nFEEDBACK ROUND. Your first-round output: ${JSON.stringify(first[i])}\n\nOther raters:\n${others}\n\n${task} Return full final scores.`,
        opts(label, 'Feedback', schema))
      return SCOPE && again ? hold(first[i], again, asked, label) : again
    }))
    return { units, first, second }
  })
  return { mode: 'rate', config: C.id, version: C.ontology.version, batches: out }
}

if (args.mode === 'work') {
  const S = count('modes.work.peer_scorers', C.modes.work.peer_scorers, MAX)
  const W8 = ['Acceptance met', 'Scope kept', 'Evidence cited', 'Test red first', 'No invented values', 'Gate rerun', 'Clean diff', 'Report calibrated']
  const schema = scoreSchema(W8)
  const cap = Math.min(MAX, 3)
  const lane = lanes(cap)
  log(`${args.tasks.length} tasks, ${S} scorers each, at most ${cap} agents at once`)
  const out = await pool(args.tasks, cap, async (t) => {
    const report = await lane(() => agent(`You are a ${C.id} worker. Work only in ${t.clone}; never touch ${REPO}; do not commit, push, branch or stash. Packet:\n${t.packet}\n\nEnd with a report: RESULT / CHANGES (paths) / COMMANDS with summary lines / OPEN, claims marked observed or inferred.`,
      opts(`work:${t.id}`, 'Work')))
    if (!report) return { task: t.id, report, scores: [] }
    const scores = await parallel(Array.from({ length: S }, (_, k) => () =>
      lane(() => agent(`You are ${C.id} scorer ${k + 1} for task ${t.id}. Read ${OCMA}/method/work_ontology.md and ${OCMA}/${C.ontology.core}; score each W8 factor on their scale, citing path:line or a command and its output for every non-zero score. Packet:\n${t.packet}\n\nWorker report:\n${report}\n\nInspect the diff with git -C ${t.clone} diff and the cited files; re-run the acceptance command only if it takes under 2 minutes, else score "Gate rerun" null. Edit nothing. Return one unit with unit = "${t.id}".`,
        opts(`score:${t.id}:${k + 1}`, 'Score', schema)))))
    return { task: t.id, report, scores }
  })
  return { mode: 'work', config: C.id, results: out }
}

throw new Error(`args.mode must be 'rate' or 'work', got ${args.mode}`)
