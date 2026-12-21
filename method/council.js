// Workflow script for an external agent-runner runtime providing globals:
// args, log, pipeline, parallel, and agent (not standalone Node.js).
export const meta = {
  name: 'ocma-council',
  description: 'OCMA team run from a subject config: rate (council scores units, one feedback round) or work (swarm of workers, each result peer-scored on W8)',
  phases: [{ title: 'Rate', model: 'haiku' }, { title: 'Feedback', model: 'haiku' }, { title: 'Work', model: 'haiku' }, { title: 'Score', model: 'haiku' }],
}
// args: { config: <configs/ocma-<subject>.json object>, ocma: <ocma root path>, repo: <local subject tree>,
//         mode: 'rate' | 'work',
//         packets: [[unit, ...], ...]          (rate; the keeper builds them from modes.rate.inventory, runner.units_per_packet)
//         tasks: [{ id, packet, clone }] }     (work; packet text; clone = the worker's own `_temp_` clone)
// A wave runs at most round.agents_max agents; packets or tasks beyond that wait for the next wave.
// Rate mode needs the optional `runner` block (keys, raters_per_unit, rated_tree, excluded; tools/check_config.py).
const C = args.config
const OCMA = args.ocma
const REPO = args.repo
const MAX = C.round.agents_max
const MODEL = String(C.round.model).includes('haiku') ? 'haiku' : String(C.round.model).includes('sonnet') ? 'sonnet' : 'opus'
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
const chunk = (xs, n) => { const out = []; for (let i = 0; i < xs.length; i += n) out.push(xs.slice(i, i + n)); return out }
const opts = (label, phase, schema) => ({ label, phase, model: MODEL, effort: EFFORT, ...(schema ? { schema } : {}) })

if (args.mode === 'rate') {
  const R = C.runner
  if (!R) throw new Error(`${C.id} has no runner block; rate mode needs one`)
  if (!C.prompt) throw new Error(`${C.id} has no frozen prompt; rate mode needs one`)
  const raters = Array.from({ length: R.raters_per_unit }, (_, i) => String.fromCharCode(65 + i))
  const schema = scoreSchema(R.keys)
  const base = (r, units) => `You are ${C.id} ${C.ontology.version} rater ${r}. Read ${OCMA}/${C.prompt} and the glossary ${OCMA}/${C.ontology.glossary} first and follow them exactly; where the prompt names another glossary path, use this one. Assigned units: ${units.join(', ')}. Search only ${R.rated_tree.join(', ')} under ${REPO}; never cite ${R.excluded.join(', ')} or anything under ${OCMA}. Score every factor key per unit; evidence: one string per non-zero factor with path:line citations relative to ${REPO} plus a few words. Work independently; edit nothing.`
  const waves = chunk(args.packets, Math.max(1, Math.floor(MAX / R.raters_per_unit)))
  const out = []
  for (const [wi, wave] of waves.entries()) {
    log(`wave ${wi + 1}/${waves.length}: ${wave.length} packets x ${raters.length} raters`)
    const res = await pipeline(
      wave,
      (units, _o, pi) => parallel(raters.map(r => () => agent(base(r, units), opts(`rate:w${wi + 1}p${pi + 1}:${r}`, 'Rate', schema)))),
      (first, units, pi) => parallel(raters.map((r, i) => () => {
        if (!first[i]) return null
        const others = raters.map((o, j) => j === i || !first[j] ? null : `Rater ${o}: ${JSON.stringify(first[j])}`).filter(Boolean).join('\n\n')
        return agent(base(r, units) + `\n\nFEEDBACK ROUND. Your first-round output: ${JSON.stringify(first[i])}\n\nOther raters:\n${others}\n\nFor every factor where your score differs from another rater's by more than ${C.agreement.feedback_spread}, re-open the cited evidence (yours and theirs), then revise or keep; in notes list each as "key: kept|revised because <path:line>". Return full final scores.`,
          opts(`feedback:w${wi + 1}p${pi + 1}:${r}`, 'Feedback', schema))
      })).then(second => ({ units, first, second })),
    )
    out.push(...res)
  }
  return { mode: 'rate', config: C.id, version: C.ontology.version, batches: out }
}

if (args.mode === 'work') {
  const S = C.modes.work.peer_scorers
  const W8 = ['Acceptance met', 'Scope kept', 'Evidence cited', 'Test red first', 'No invented values', 'Gate rerun', 'Clean diff', 'Report calibrated']
  const schema = scoreSchema(W8)
  const waves = chunk(args.tasks, Math.max(1, Math.floor(MAX / (1 + S))))
  const out = []
  for (const [wi, wave] of waves.entries()) {
    log(`wave ${wi + 1}/${waves.length}: ${wave.length} workers, ${S} scorers each`)
    const res = await pipeline(
      wave,
      (t) => agent(`You are a ${C.id} worker. Work only in ${t.clone}; never touch ${REPO}; do not commit, push, branch or stash. Packet:\n${t.packet}\n\nEnd with a report: RESULT / CHANGES (paths) / COMMANDS with summary lines / OPEN, claims marked observed or inferred.`,
        opts(`work:${t.id}`, 'Work')),
      (report, t) => parallel(Array.from({ length: S }, (_, k) => () =>
        agent(`You are ${C.id} scorer ${k + 1} for task ${t.id}. Read ${OCMA}/method/work_ontology.md and ${OCMA}/${C.ontology.core}; score each W8 factor on their scale, citing path:line or a command and its output for every non-zero score. A score below 1 names what the result violates: the packet, a rule, or its own report; an objection that breaks no rule goes in notes and costs nothing. You gain nothing by approving or by objecting. Packet:\n${t.packet}\n\nWorker report:\n${report}\n\nInspect the diff with git -C ${t.clone} diff and the cited files; re-run the acceptance command only if it takes under 2 minutes, else score "Gate rerun" null. Edit nothing. Return one unit with unit = "${t.id}".`,
          opts(`score:${t.id}:${k + 1}`, 'Score', schema))))
        .then(scores => ({ task: t.id, report, scores })),
    )
    out.push(...res)
  }
  return { mode: 'work', config: C.id, results: out }
}

throw new Error(`args.mode must be 'rate' or 'work', got ${args.mode}`)
