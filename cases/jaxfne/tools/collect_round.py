"""Turn a council.js rate result into the rater files the case tools read.

Usage: python cases/jaxfne/tools/collect_round.py <workflow result JSON> <round dir>
Input (bare, or wrapped as {"result": ...} in a Workflow task output): {"mode": "rate", "batches": [{"units": [...], "first": [rater, ...], "second": [rater, ...]}]}, each rater
{"units": [{"unit", "scores", "evidence", "notes"}]} or null. Writes <round dir>/r<k>.json (round 1) and
r<k>.rev.json (feedback), k = A, B, C by rater position, as {"papers": [{"line", "scores", "evidence", "notes"}]}.
A rater unit outside its batch's units, or a batch unit a rater left out, is printed and counted.
Exit 0 written with no gaps, 1 written with gaps, 2 unreadable input.
"""
import json
import sys
from pathlib import Path


def main(src, out):
    text = Path(src).read_text(encoding="utf-8")
    try:
        res = json.loads(text[text.find("{"):])
    except ValueError as e:
        print(f"unreadable: {e}")
        return 2
    if "result" in res and "mode" not in res:  # the Workflow task output wraps the script's return value
        res = res["result"]
    if res.get("mode") != "rate" or not res.get("batches"):
        print("not a rate result with batches")
        return 2
    files, gaps = {}, 0
    for b in res["batches"]:
        if b is None:  # council.js gives null for a packet that failed
            print("a batch is null")
            gaps += 1
            continue
        want = {int(u) for u in b["units"]}
        for rnd, suffix in (("first", ".json"), ("second", ".rev.json")):
            for i, rater in enumerate(b.get(rnd) or []):
                name = f"r{chr(65 + i)}{suffix}"
                papers = files.setdefault(name, [])
                got = set()
                for u in (rater or {}).get("units", []):
                    line = int(u["unit"])
                    if line not in want:
                        print(f"{name}: unit {line} not in batch {sorted(want)}")
                        gaps += 1
                        continue
                    got.add(line)
                    papers.append({"line": line, "scores": u["scores"], "evidence": u.get("evidence", {}),
                                   "notes": u.get("notes", "")})
                for line in sorted(want - got):
                    print(f"{name}: missing unit {line}")
                    gaps += 1
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, papers in sorted(files.items()):
        papers.sort(key=lambda p: p["line"])
        (out / name).write_text(json.dumps({"papers": papers}, indent=1, ensure_ascii=False) + "\n",
                                encoding="utf-8")
        print(f"{name}: {len(papers)} papers")
    print(f"gaps {gaps}")
    return 1 if gaps else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
