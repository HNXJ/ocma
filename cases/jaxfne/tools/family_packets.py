"""Write one non-Claude rater packet per round-2 packet (prompt and glossary J24.1 inlined), for delegate-cli.

Usage: python cases/jaxfne/tools/family_packets.py <ocma root> <tree> <out dir>. Exit 0.
"""
import json
import pathlib
import sys

ocma, tree, out = (pathlib.Path(a) for a in sys.argv[1:4])
cfg = json.loads((ocma / "configs/ocma-jaxfne.json").read_text(encoding="utf-8"))
R = cfg["runner"]
prompt = (ocma / cfg["prompt"]).read_text(encoding="utf-8")
gloss = (ocma / cfg["ontology"]["glossary"]).read_text(encoding="utf-8")
packets = json.loads((ocma / "cases/jaxfne/council/r2/packets.json").read_text(encoding="utf-8"))
out.mkdir(parents=True, exist_ok=True)
keys = R["keys"]
for i, units in enumerate(packets, 1):
    text = f"""# OCMA {cfg['id']} {cfg['ontology']['version']} rater G, packet {i}

Goal: score the assigned reference rows on all 24 factors, from repository evidence only. Read-only; edit nothing,
run no simulations.

Repository: the current directory (a jaxfne tree). The prompt below names `$OCMA_REPO` and a glossary path
inside it: read both as this directory and the glossary text inlined below. Search only {', '.join(R['rated_tree'])};
never cite {', '.join(R['excluded'])}.

Assigned units (line numbers of `docs/reference/references.md`): {', '.join(map(str, units))}.

Work independently. Score every factor key for every unit; evidence: one string per non-zero factor with
`path:line` citations relative to the repository root plus a few words.

## Prompt (frozen)

{prompt}

## Glossary (frozen)

{gloss}

## Report

Put the result as one fenced ```json block in RESULT, exactly this form, with all 24 keys in `scores`
(number in [-1, 1] or null):

{{"units": [{{"unit": <line>, "scores": {{{', '.join(json.dumps(k) + ': <v>' for k in keys)}}}, "evidence": {{"<key>": "<path:line ...>"}}, "notes": "<short>"}}]}}

Report cap: the JSON block plus at most 100 words.
"""
    (out / f"packet{i}.md").write_text(text, encoding="utf-8", newline="\n")
print(f"wrote {len(packets)} packets; tree {tree}")
