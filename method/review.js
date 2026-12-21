// Workflow script for an external agent-runner runtime providing globals:
// args, log, parallel, and agent (not standalone Node.js).
export const meta = {
  name: 'ocma-review',
  description: 'OCMA attack-and-defence review of one paper, package, project or part of one: reviewers attack, one agent defends, a third party rules, reviewers score',
  phases: [{ title: 'Attack' }, { title: 'Defend' }, { title: 'Rule' }, { title: 'Score' }],
}
// args: { ocma: <ocma root path>, repo: <local tree holding the work>, work: '<path or project>@<revision>',
//         track: 'science' | 'literature' | 'mathcode', objective: <what the work sets out to do>, author: <name>,
//         rules: [<path under ocma or repo>, ...]   (the ontology: definitions, instructions, goals, protocols),
//         reviewers: 3, model: <optional>, judgeModel: <optional> }
// Returns one record for tools/review_record.py. It repairs nothing: upheld attacks go back to the author, and each
// repair and its re-check are added to the record. One runner usually means one model family; use reviewers from other
// families for a consequential decision (formations/ocma-research/README.md, Step 6).
const TRACKS = ['science', 'literature', 'mathcode']
const { ocma, repo, work, track, objective, author } = args
for (const k of ['ocma', 'repo', 'work', 'objective', 'author']) if (!args[k]) throw new Error(`args.${k} is required`)
if (!TRACKS.includes(track)) throw new Error(`args.track must be one of ${TRACKS.join(', ')}`)
if (!args.rules || !args.rules.length) throw new Error('args.rules must name at least one rule source')
const names = Array.from({ length: args.reviewers || 3 }, (_, i) => `r${i + 1}`)

const text = { type: 'string' }
const obj = (properties, required = Object.keys(properties)) => ({ type: 'object', properties, required })
const list = (items) => ({ type: 'array', items })
const SCORE = {
  axes: { type: 'array', items: { type: 'number', minimum: 0, maximum: 20 }, minItems: 5, maxItems: 5 },
  reasons: { type: 'object', additionalProperties: list(text) },
}
const ATTACK = obj({ kind: { enum: ['ontology', 'rule', 'logic', 'objective'] }, rule: text, locator: text, claim: text })
const opts = (label, phase, schema, model) => ({ label, phase, schema, ...(model ? { model } : {}) })

const context = `The work: ${work}, in ${repo}. Its objective: ${objective}
Read ${ocma}/method/ontology_core.md ("Violations, attack, and defence") and ${ocma}/method/review_rubric.md (track: ${track}), then these rule sources: ${args.rules.join(', ')}.
This is ongoing work, and these are its objectives and the rules it is held to. You gain nothing by passing it, failing it, agreeing, or raising more points. Edit nothing.`
const scoring = 'Score the five axes of the track, 0-20 each; 100 in total means no violation and no limit worth naming. For every axis below 20 list its reasons under the axis number: attack ids, or "limit: <what it does not reach>".'

const first = await parallel(names.map(n => () => agent(
  `${context}\nYou are reviewer ${n}, working alone. Attack the work: given these rules, where is it wrong? For each violation name the kind, the rule broken, the locator (path:line) and what is wrong. An objection that breaks no rule is a preference; leave it out. If you find no violation, return none: that is a complete review. ${scoring} You cannot know attack ids yet, so give limits only.`,
  opts(`attack:${n}`, 'Attack', obj({ attacks: list(ATTACK), ...SCORE }), args.model))))
const lost = names.filter((_, i) => !first[i])
if (lost.length) throw new Error(`no review from ${lost.join(', ')}; the panel is incomplete`)

const attacks = first.flatMap((f, i) => f.attacks.map(a => ({ ...a, by: names[i] }))).map((a, i) => ({ ...a, id: `A${i + 1}` }))
const record = { work, track, objective, author, attacks, reviews: names.map((n, i) => ({ by: n, axes: first[i].axes, reasons: first[i].reasons })) }
log(`${attacks.length} attacks from ${names.length} reviewers`)
if (!attacks.length) return record

const defended = await agent(
  `${context}\nYou defend the work. Answer every attack below: "concede" when it is right, naming the smallest repair, or "rebut" with evidence (path:line, or a command and its output). Do not concede to be agreeable, and do not narrow a claim to escape without saying so.\n${JSON.stringify(attacks)}`,
  opts('defend', 'Defend', obj({ defences: list(obj({ id: text, response: { enum: ['concede', 'rebut'] }, evidence: text })) }), args.model))
if (!defended) throw new Error('no defence returned; the attacks stay unanswered')
for (const a of attacks) {
  const d = defended.defences.find(x => x.id === a.id)
  if (d) a.defence = { by: 'defender', response: d.response, evidence: d.evidence }
}

const contested = attacks.filter(a => a.defence && a.defence.response === 'rebut')
if (contested.length) {
  const ruled = await agent(
    `${context}\nYou wrote neither the work nor any attack or defence. Rule on each contested attack from the evidence itself, not from who argues better: "upheld", "dismissed", or "open" when the evidence at hand cannot settle it. Cite what decided it.\n${JSON.stringify(contested)}`,
    opts('rule', 'Rule', obj({ rulings: list(obj({ id: text, outcome: { enum: ['upheld', 'dismissed', 'open'] }, evidence: text })) }), args.judgeModel || args.model))
  if (!ruled) throw new Error('no ruling returned; contested attacks stay open')
  for (const a of contested) {
    const r = ruled.rulings.find(x => x.id === a.id)
    a.ruling = r ? { by: 'judge', outcome: r.outcome, evidence: r.evidence } : { by: 'judge', outcome: 'open', evidence: 'no ruling returned' }
  }
}

const final = await parallel(names.map((n, i) => () => agent(
  `${context}\nYou are reviewer ${n}. All attacks, with their defences and rulings:\n${JSON.stringify(attacks)}\nYour first scores: ${JSON.stringify(first[i].axes)}. ${scoring} Charge nothing to a dismissed attack. Change a score only where a defence or ruling gives you a reason, never to match the others.`,
  opts(`score:${n}`, 'Score', obj(SCORE), args.model))))
const silent = names.filter((_, i) => !final[i])
if (silent.length) throw new Error(`no final score from ${silent.join(', ')}; the panel is incomplete`)
record.reviews = names.map((n, i) => ({ by: n, axes: final[i].axes, reasons: final[i].reasons }))
return record
