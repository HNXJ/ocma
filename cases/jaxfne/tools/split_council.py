"""Split a council workflow result ({"first": [rater...], "second": [rater...]}) into one file per rater and round.

Usage: python cases/jaxfne/tools/split_council.py <workflow output> <out dir>
Reads raters that return {"papers": [...]}; a method/council.js result holds "units" and goes to collect_round.py.
Writes <out dir>/r<k>.json (round 1) and r<k>.rev.json (feedback round), k = A, B, C, ...
Exit 0 written with no gaps, 1 written although a batch, or a rater in a batch or a round, is missing, 2 unreadable input or
no rater at all, with nothing written.
"""
import json
import sys
from pathlib import Path


def main(src, out):
    try:
        text = Path(src).read_text(encoding="utf-8")
        data = json.loads(text[text.find("{"):])
    except (OSError, ValueError) as e:
        print(f"unreadable {src}: {e}")
        return 2
    data = data.get("result", data) if isinstance(data, dict) else None
    full = isinstance(data, dict) and isinstance(data.get("batches"), list)
    batches = data["batches"] if full else [data if isinstance(data, dict) else {}]
    if not batches or not all(b is None or (isinstance(b, dict) and isinstance(b.get("first"), list)
                                            and isinstance(b.get("second", []), list)) for b in batches):
        print("no batch, or one without a 'first' list and a 'second' list")
        return 2
    raters = max((len(b["first"]) for b in batches if b), default=0)
    if not raters:
        print("no rater in any batch")
        return 2
    files, gaps = {}, 0
    for b in batches:  # each rater's papers across the batches, one record list per round
        if b is None:
            print("a batch is null")
            gaps += 1
            continue
        for tag, key in (("", "first"), (".rev", "second")):
            if len(b.get(key, [])) != raters:
                print(f"batch {b.get('lines')} {key}: {len(b.get(key, []))} of {raters} raters")
                gaps += 1
            for i, rater in enumerate(b.get(key, [])):
                if rater is None:
                    print(f"{key}[{i}] is null" if not full else f"batch {b.get('lines')} {key}[{i}] is null")
                    gaps += 1
                elif not isinstance(rater, dict) or not isinstance(rater.get("papers"), list):
                    print(f"{key}[{i}] has no 'papers' list; a method/council.js result goes to collect_round.py")
                    return 2
                else:
                    kept = files.setdefault(f"r{chr(65 + i)}{tag}.json", {**({} if full else rater), "papers": []})
                    kept["papers"] += rater["papers"]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, rater in files.items():
        (out / name).write_text(json.dumps(rater, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(files)} files to {out}")
    return 1 if gaps else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
