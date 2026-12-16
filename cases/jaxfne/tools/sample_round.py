"""Pick a deterministic stride sample of in-scope rows and pack it for a council.js rate round.

Usage: python cases/jaxfne/tools/sample_round.py <round dir> [--n 25] [--per 5]
Reads data/scope.json "in"; row i of the sample is in[floor((i + 0.5) * N / n)], i = 0..n-1 (no seed).
Writes <round dir>/lines.json (the sampled lines) and <round dir>/packets.json (lists of --per lines).
Exit 0 written, 2 when n exceeds the in-scope count or scope.json is missing.
"""
import argparse
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def sample(rows, n):
    return [rows[int((i + 0.5) * len(rows) / n)] for i in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--per", type=int, default=5)
    a = ap.parse_args()
    try:
        rows = json.loads((DATA / "scope.json").read_text(encoding="utf-8"))["in"]
    except OSError:
        print("data/scope.json missing")
        return 2
    if not 1 <= a.n <= len(rows):
        print(f"n {a.n} outside 1..{len(rows)}")
        return 2
    lines = sample(rows, a.n)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "lines.json").write_text(json.dumps(lines) + "\n", encoding="utf-8")
    packets = [lines[i:i + a.per] for i in range(0, len(lines), a.per)]
    (out / "packets.json").write_text(json.dumps(packets) + "\n", encoding="utf-8")
    print(f"{len(lines)} of {len(rows)} in-scope rows in {len(packets)} packets: {lines}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
