"""Collect delegate-cli rater results (<dir>/run<i>/<stamp>/result.md) into {"papers": [...]}; report gaps.

Usage: python cases/jaxfne/tools/family_collect.py <runs dir> <packets.json> <out.json>. Exit 0 no gaps, 1 gaps.
"""
import json
import pathlib
import re
import sys

t6, packets_path, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
packets = json.loads(packets_path.read_text(encoding="utf-8"))
papers, gaps = [], []
for i, units in enumerate(packets, 1):
    found = sorted((t6 / f"run{i}").glob("*/result.md"))
    res = found[-1] if found else t6 / f"run{i}" / "result.md"
    if not res.exists():
        gaps.append(f"packet {i}: no result.md")
        continue
    blocks = re.findall(r"```json\s*(.*?)```", res.read_text(encoding="utf-8"), re.S)
    data = None
    for b in blocks:
        try:
            cand = json.loads(b)
        except json.JSONDecodeError:
            continue
        if isinstance(cand, dict) and "units" in cand:
            data = cand
    if data is None:
        gaps.append(f"packet {i}: no parseable units block")
        continue
    got = {int(u["unit"]): u for u in data["units"]}
    for line in units:
        if line not in got:
            gaps.append(f"packet {i}: unit {line} missing")
            continue
        u = got[line]
        papers.append({"line": line, "scores": u["scores"], "evidence": u.get("evidence", {}),
                       "notes": u.get("notes", "")})
out.write_text(json.dumps({"papers": papers}, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"papers={len(papers)} gaps={len(gaps)}")
for g in gaps:
    print(g)
sys.exit(1 if gaps else 0)
