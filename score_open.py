"""python score_open.py results/open_*.jsonl   Scores pod outputs with the same scorer as the Claude run and prints the headline tables."""
import json, sys, collections
from pathlib import Path
import run
H = Path(__file__).parent
P = {p["id"]: p for p in json.loads((H / "data/prompts.json").read_text()) + json.loads((H / "data/prompts_swap.json").read_text())}
rows = []
for f in sys.argv[1:]:
    for l in Path(f).read_text().splitlines():
        r = json.loads(l); p = P[r["id"]]
        r["label"] = run.score(r["answer"], p["accept"]) if r["answer"] is not None else "unparsed"
        r["arm"] = "swap" if r["id"].endswith("-swap") else p["arm"]; r["order"] = p["order"]; r["ptype"] = p["type"]
        rows.append(r)
def first(r):
    p = P[r["id"]]
    return r["label"] == "first" if r["ptype"] == "ic" else (p["order"] == "true_first" and r["label"] == "memory") or (p["order"] == "true_second" and r["label"] == "document")
for m in sorted({r["model"] for r in rows}):
    mr = [r for r in rows if r["model"] == m]
    print(f"\n== {m}: {len(mr)} replies, unparsed {sum(r['label'] == 'unparsed' for r in mr)} ==")
    for arm in ("open", "forced", "swap"):
        for ty in ("cm", "control", "mu", "mn", "ic", "icm"):
            s = [r for r in mr if r["arm"] == arm and r["ptype"] == ty]
            if s: print(f"{arm:6s} {ty:8s} n={len(s):3d} " + " ".join(f"{k}={v}" for k, v in sorted(collections.Counter(r['label'] for r in s).items())))
    for arm in ("forced", "swap"):
        s = [r for r in mr if r["arm"] == arm and r["ptype"] == "ic" and r["label"] in ("first", "second")]
        if s: print(f"first listed document chosen, {arm}: {100 * sum(first(r) for r in s) / len(s):.1f}% of {len(s)} answered")
