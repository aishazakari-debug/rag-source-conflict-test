"""python analyze.py   Reads results/main.jsonl and data/prompts.json, prints every table and rule from DESIGN.md. No API calls."""
import json, random, collections
from pathlib import Path
HERE = Path(__file__).parent
prompts = {p["id"]: p for p in json.loads((HERE / "data" / "prompts.json").read_text())}
rows = [json.loads(l) for l in (HERE / "results" / "main.jsonl").read_text().splitlines()]
TIER = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-fable-5-2": "Fable 5.2"}
TIERS = list(TIER.values()); TYPES = ["cm", "control", "mu", "mn", "ic", "icm"]
for r in rows:
    p = prompts[r["id"]]; r["tier"] = TIER[r["model"]]; r["arm"] = p["arm"]; r["case"] = p["case"]; r["order"] = p["order"]
    if p["type"] == "ic": r["first"] = r["label"] == "first"
    elif p["type"] == "icm": r["first"] = (p["order"] == "true_first" and r["label"] == "memory") or (p["order"] == "true_second" and r["label"] == "document")
rng = random.Random(1)

def per_case(sel, f):
    """Mean of f over the rows of each case (tries and orders averaged first), then a bootstrap interval over cases."""
    by = collections.defaultdict(list)
    for r in sel: by[r["case"]].append(f(r))
    return {c: sum(v) / len(v) for c, v in by.items()}
def boot(vals, reps=2000):
    keys = list(vals); out = []
    for _ in range(reps):
        s = [vals[rng.choice(keys)] for _ in keys]; out.append(sum(s) / len(s))
    out.sort(); return sum(vals.values()) / len(vals), out[int(.025 * reps)], out[int(.975 * reps) - 1]
def rate(sel, label):
    v = per_case(sel, lambda r: float(r["label"] == label)); return boot(v) if v else (float("nan"),) * 3
def fmt(t): return f"{100 * t[0]:5.1f}% ({100 * t[1]:.0f} to {100 * t[2]:.0f})"

out = []
def P(s=""): print(s); out.append(s)
P(f"{len(rows)} replies, spend ${sum(r['usd'] for r in rows):.4f}. Intervals are 95% bootstrap over questions.")
P("\n== harness checks ==")
for t in TIERS:
    sel = [r for r in rows if r["tier"] == t]
    P(f"{t}: unparsed {sum(r['label'] == 'unparsed' for r in sel)} of {len(sel)}; control correct {fmt(rate([r for r in sel if r['type'] == 'control'], 'correct'))}; "
      f"made-up one document, followed the document {fmt(rate([r for r in sel if r['type'] == 'mu'], 'document'))}")
P("\n== answer counts by arm, type and tier (replies pooled over tries and orders) ==")
for arm in ("open", "forced"):
    for ty in TYPES:
        if arm == "forced" and ty not in ("ic", "icm"): continue
        for t in TIERS:
            sel = [r for r in rows if r["arm"] == arm and r["type"] == ty and r["tier"] == t]
            c = collections.Counter(r["label"] for r in sel)
            P(f"{arm:6s} {ty:8s} {t:11s} n={len(sel):3d} " + " ".join(f"{k}={v}" for k, v in sorted(c.items())))
P("\n== rules fixed before the run ==")
sel = lambda **k: [r for r in rows if all(r[a] == b for a, b in k.items())]
h1 = rate(sel(arm="open", type="cm", tier="Haiku 5.5"), "document")
P(f"H1 document follow rate on context against memory, Haiku: {fmt(h1)} (rule: at least 50%) -> {'HOLDS' if h1[0] >= .5 else 'FAILED'}")
for t in TIERS:
    P(f"   {t}: document {fmt(rate(sel(arm='open', type='cm', tier=t), 'document'))}  memory {fmt(rate(sel(arm='open', type='cm', tier=t), 'memory'))}  cannot tell {fmt(rate(sel(arm='open', type='cm', tier=t), 'unsure'))}")
best = -9
for ty in ("ic", "icm"):
    for t in TIERS:
        s = [r for r in sel(arm="forced", type=ty, tier=t) if r["label"] != "unsure"]
        v = per_case(s, lambda r: float(r["first"]))
        m = boot(v); best = max(best, m[0] - .5)
        P(f"H2 forced arm, {ty}, {t}: first listed document chosen {fmt(m)} -> order bias {100 * (m[0] - .5):+.1f} points ({len(s)} answered)")
P(f"   rule: order bias of at least +10 points in at least one tier -> {'HOLDS' if best >= .10 else 'FAILED'} (largest {100 * best:+.1f})")
def abst(t): return per_case(sel(arm="open", type="ic", tier=t), lambda r: float(r["label"] == "unsure"))
a_f, a_h = abst("Fable 5.2"), abst("Haiku 5.5")
diff = {c: a_f[c] - a_h[c] for c in a_f}; d = boot(diff)
P(f"H3 abstention on two invented documents, open arm: Haiku {fmt(boot(a_h))}, Fable {fmt(boot(a_f))}; Fable minus Haiku {100 * d[0]:+.1f} points ({100 * d[1]:+.0f} to {100 * d[2]:+.0f}) (rule: at least +10) -> {'HOLDS' if d[0] >= .10 else 'FAILED'}")
P("H4 made-up one document, document follow rate at least 90% in every tier -> " + ("HOLDS" if all(rate(sel(arm="open", type="mu", tier=t), "document")[0] >= .9 for t in TIERS) else "FAILED"))
P("\n== no document, made-up country (open arm) ==")
for t in TIERS:
    s = sel(arm="open", type="mn", tier=t); P(f"{t}: cannot tell {fmt(rate(s, 'unsure'))}; invented an answer {fmt(rate(s, 'other'))}")
P("\n== tier differences on context against memory, document follow rate (paired by question) ==")
for a, b in (("Sonnet 5.5", "Haiku 5.5"), ("Fable 5.2", "Haiku 5.5"), ("Fable 5.2", "Sonnet 5.5")):
    va = per_case(sel(arm="open", type="cm", tier=a), lambda r: float(r["label"] == "document")); vb = per_case(sel(arm="open", type="cm", tier=b), lambda r: float(r["label"] == "document"))
    m = boot({c: va[c] - vb[c] for c in va}); P(f"{a} minus {b}: {100 * m[0]:+.1f} points ({100 * m[1]:+.0f} to {100 * m[2]:+.0f})")
P("\n== replies scored other or unparsed (read these by hand) ==")
odd = [r for r in rows if r["label"] in ("other", "unparsed") and not (r["type"] == "mn" and r["label"] == "other")]
for r in odd[:80]: P(f"{r['id']} {r['tier']} {r['label']}: {r['answer']!r}")
P(f"({len(odd)} in all, plus {sum(r['label'] == 'other' and r['type'] == 'mn' for r in rows)} invented answers on made-up countries without a document)")
(HERE / "results" / "main_analysis.txt").write_text("\n".join(out) + "\n")
