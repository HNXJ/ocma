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
// repair and its re-check are added to the record. An answer that would break the record is asked for once more, then
// the run fails. One runner usually means one model family; use reviewers from other
// families for a consequential decision (formations/ocma-research/README.md, Step 6).
const TRACKS = ['science', 'literature', 'mathcode']
const KINDS = ['definition', 'rule', 'logic', 'objective']
const { ocma, repo, work, track, objective, author } = args
for (const k of ['ocma', 'repo', 'work', 'objective', 'author']) if (typeof args[k] !== 'string' || !args[k].trim()) throw new Error(`args.${k} must be a non-empty string`)
if (!TRACKS.includes(track)) throw new Error(`args.track must be one of ${TRACKS.join(', ')}`)
if (!Array.isArray(args.rules) || !args.rules.length) throw new Error('args.rules must be a list naming at least one rule source')
const panel = args.reviewers ?? 3
if (!Number.isInteger(panel) || panel < 1) throw new Error(`args.reviewers must be a whole number from 1, got ${panel}`)
const names = Array.from({ length: panel }, (_, i) => `r${i + 1}`)
if ([...names, 'defender', 'judge'].includes(author.trim().toLowerCase())) throw new Error(`args.author ${author} is the name of an agent in this review`)

const text = { type: 'string', minLength: 1 }
const obj = (properties, required = Object.keys(properties)) => ({ type: 'object', properties, required })
const list = (items) => ({ type: 'array', items })
const SCORE = {
  axes: { type: 'array', items: { type: 'number', minimum: 0, maximum: 20 }, minItems: 5, maxItems: 5 },
  reasons: { type: 'object', additionalProperties: list(text) },
}
const ATTACK = obj({ kind: { enum: KINDS }, rule: text, locator: text, claim: text })
const opts = (label, phase, schema, model) => ({ label, phase, schema, ...(model ? { model } : {}) })

// What would break the record, by stage. tools/review_record.py states the same rules and is the authority.
const blank = s => !String(s ?? '').trim()
const scoreFaults = (f, citable, owed) => {
  const given = i => f.reasons[i] || []
  const all = Object.values(f.reasons).flat()
  const charged = f.axes.flatMap((x, i) => x < 20 ? given(i + 1) : [])
  return [
    ...(f.axes.length === 5 && f.axes.every(x => x >= 0 && x <= 20) ? [] : ['axes must be five scores, 0-20']),
    ...Object.keys(f.reasons).filter(k => !/^[1-5]$/.test(k)).map(k => `there is no axis ${k}`),
    ...f.axes.flatMap((x, i) => x < 20 && !given(i + 1).length ? [`axis ${i + 1} loses points with no reason`] : []),
    ...all.filter(g => !/^limit: \S/.test(g) && !citable.includes(g)).map(g => `reason "${g}" is neither "limit: ..." nor an attack that may be charged`),
    ...owed.filter(id => !charged.includes(id)).map(id => `no axis loses points for ${id}, which was upheld`),
  ]
}
const isLocator = s => {
  const m = /^[^\s:][^:]*:([1-9][0-9]*)(?:-([1-9][0-9]*))?$/.exec(s)
  return !!m && Number(m[2] || m[1]) >= Number(m[1])
}
const attackFaults = f => [
  ...f.attacks.flatMap((a, i) => [
    ...(KINDS.includes(a.kind) ? [] : [`attack ${i + 1}: kind must be one of ${KINDS.join(', ')}`]),
    ...(blank(a.rule) || blank(a.claim) ? [`attack ${i + 1}: rule or claim is empty`] : []),
    ...(isLocator(a.locator) ? [] : [`attack ${i + 1}: locator must be path:line or path:first-last`]),
  ]),
  ...scoreFaults(f, f.attacks.map((_, i) => `#${i + 1}`), []),
]
const answerFaults = (answers, asked, mustCite) => asked.flatMap(({ id }) => {
  const mine = answers.filter(x => x.id === id)
  return mine.length !== 1 ? [`${id} needs exactly one answer, not ${mine.length}`] : mustCite(mine[0]) && blank(mine[0].evidence) ? [`${id}: no evidence`] : []
})
const ask = async (prompt, o, check) => {
  const faults = f => { try { return check(f) } catch (e) { return [`the answer does not follow its schema (${e.message})`] } }
  let out = await agent(prompt, o)
  const bad = out ? faults(out) : []
  if (!bad.length) return out
  log(`${o.label}, asked again: ${bad.join('; ')}`)
  out = await agent(`${prompt}\n\nYour last answer cannot be used: ${bad.join('; ')}. Answer again in full, changing only what these faults require.`, o)
  return out && !faults(out).length ? out : null
}

const context = `The work: ${work}, in ${repo}. Its objective: ${objective}
Read ${ocma}/method/ontology_core.md ("Violations, attack, and defence") and ${ocma}/method/review_rubric.md (track: ${track}), then these rule sources: ${args.rules.join(', ')}.
This is ongoing work, and these are its objectives and the rules it is held to. You gain nothing by passing it, failing it, agreeing, or raising more points. Edit nothing.`
const scoring = 'Score the five axes of the track, 0-20 each; 100 in total means no violation and no limit worth naming. For every axis below 20 list its reasons under the axis number'

const first = await parallel(names.map(n => () => ask(
  `${context}\nYou are reviewer ${n}, working alone. Attack the work: given these rules, where is it wrong? For each violation name the kind, the rule broken, the locator (path:line) and what is wrong. An objection that breaks no rule is a preference; leave it out. If you find no violation, return none: that is a complete review. ${scoring}: "#1", "#2", ... for your own attacks in the order you list them, or "limit: <what it does not reach>".`,
  opts(`attack:${n}`, 'Attack', obj({ attacks: list(ATTACK), ...SCORE }), args.model), attackFaults)))
const lost = names.filter((_, i) => !first[i])
if (lost.length) throw new Error(`no usable review from ${lost.join(', ')}; the panel is incomplete`)

const attacks = first.flatMap((f, i) => f.attacks.map(a => ({ ...a, by: names[i] }))).map((a, i) => ({ ...a, id: `A${i + 1}` }))
const blind = names.map((n, i) => {
  const own = attacks.filter(a => a.by === n)
  const reasons = Object.fromEntries(Object.entries(first[i].reasons).map(([k, v]) => [k, v.map(g => g.startsWith('#') ? own[Number(g.slice(1)) - 1].id : g)]))
  return { by: n, axes: first[i].axes, reasons }
})
const record = { work, track, objective, author, attacks, reviews: blind, blind }
log(`${attacks.length} attacks from ${names.length} reviewers`)
if (!attacks.length) return record

const defended = await ask(
  `${context}\nYou defend the work. Answer every attack below once: "concede" when it is right, naming the smallest repair as evidence, or "rebut" with evidence (path:line, or a command and its output). Do not concede to be agreeable, and do not narrow a claim to escape without saying so.\n${JSON.stringify(attacks)}`,
  opts('defend', 'Defend', obj({ defences: list(obj({ id: text, response: { enum: ['concede', 'rebut'] }, evidence: text })) }), args.model),
  d => answerFaults(d.defences, attacks, x => x.response !== 'concede'))
if (!defended) throw new Error('no usable defence; the attacks stay unanswered')
for (const a of attacks) {
  const d = defended.defences.find(x => x.id === a.id)
  a.defence = { by: 'defender', response: d.response, evidence: d.evidence }
}

const contested = attacks.filter(a => a.defence.response === 'rebut')
if (contested.length) {
  const ruled = await ask(
    `${context}\nYou wrote neither the work nor any attack or defence. Rule once on each contested attack from the evidence itself, not from who argues better: "upheld", "dismissed", or "open" when the evidence at hand cannot settle it. Cite what decided it.\n${JSON.stringify(contested)}`,
    opts('rule', 'Rule', obj({ rulings: list(obj({ id: text, outcome: { enum: ['upheld', 'dismissed', 'open'] }, evidence: text })) }), args.judgeModel || args.model),
    r => answerFaults(r.rulings, contested, () => true))
  if (!ruled) throw new Error('no ruling that can be used; contested attacks stay open')
  for (const a of contested) {
    const r = ruled.rulings.find(x => x.id === a.id)
    a.ruling = { by: 'judge', outcome: r.outcome, evidence: r.evidence }
  }
}

const outcome = a => a.defence.response === 'concede' ? 'upheld' : a.ruling.outcome
const upheld = attacks.filter(a => outcome(a) === 'upheld').map(a => a.id)
const citable = attacks.filter(a => outcome(a) !== 'dismissed').map(a => a.id)
// A first score that already charges every upheld attack and no dismissed one stands.
const final = await parallel(names.map((n, i) => () => !scoreFaults(blind[i], citable, upheld).length ? blind[i] : ask(
  `${context}\nYou are reviewer ${n}. All attacks, with their defences and rulings:\n${JSON.stringify(attacks)}\nYour first scores: ${JSON.stringify(blind[i])}. ${scoring}: attack ids, or "limit: <what it does not reach>". Charge every upheld attack (${upheld.join(', ') || 'none'}) to the axis it bears on, and nothing to a dismissed one. Otherwise change a score only where a defence or ruling gives you a reason, never to match the others.`,
  opts(`score:${n}`, 'Score', obj(SCORE), args.model), f => scoreFaults(f, citable, upheld))))
const silent = names.filter((_, i) => !final[i])
if (silent.length) throw new Error(`no usable final score from ${silent.join(', ')}; the panel is incomplete`)
record.reviews = names.map((n, i) => ({ by: n, axes: final[i].axes, reasons: final[i].reasons }))
return record
