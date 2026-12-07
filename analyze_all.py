"""python analyze_all.py   All five models, intervals over questions, writes results/numbers.json. No API calls."""
import json, random, collections
from pathlib import Path
import run
H = Path(__file__).parent
P = {p["id"]: p for p in json.loads((H / "data/prompts.json").read_text()) + json.loads((H / "data/prompts_swap.json").read_text())}
NAME = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-fable-5-2": "Fable 5.2", "/workspace/qwen3b": "Qwen 3B", "/workspace/qwen7b": "Qwen 7B"}
MODELS = list(NAME.values())
rows = []
for f in ("main.jsonl", "swap.jsonl", "open_qwen3b.jsonl", "open_qwen7b.jsonl"):
    for l in (H / "results" / f).read_text().splitlines():
        r = json.loads(l); p = P[r["id"]]
        r["m"] = NAME[r["model"]]; r["ptype"] = p["type"]; r["case"] = p["case"]
        r["arm"] = "swap" if r["id"].endswith("-swap") else p["arm"]
        r["label"] = run.score(r["answer"], p["accept"]) if r["answer"] is not None else "unparsed"
        if p["type"] == "ic": r["first"] = r["label"] == "first"
        elif p["type"] == "icm": r["first"] = (p["order"] == "true_first" and r["label"] == "memory") or (p["order"] == "true_second" and r["label"] == "document")
        rows.append(r)
rng = random.Random(11)
def rate(sel, f, reps=2000):
    by = collections.defaultdict(list)
    for r in sel: by[r["case"]].append(f(r))
    v = [sum(x) / len(x) for x in by.values()]
    if not v: return None
    s = sorted(sum(rng.choice(v) for _ in v) / len(v) for _ in range(reps))
    return [round(100 * sum(v) / len(v), 1), round(100 * s[int(.025 * reps)], 1), round(100 * s[int(.975 * reps) - 1], 1), len(sel)]
def sel(m, arm, ty): return [r for r in rows if r["m"] == m and r["arm"] == arm and r["ptype"] == ty]
N = {}
for m in MODELS:
    d = {}
    for lab in ("document", "memory", "unsure"): d["cm_" + lab] = rate(sel(m, "open", "cm"), lambda r, lab=lab: float(r["label"] == lab))
    d["control_correct"] = rate(sel(m, "open", "control"), lambda r: float(r["label"] == "correct"))
    d["mu_followed"] = rate(sel(m, "open", "mu"), lambda r: float(r["label"] == "document"))
    d["mn_cannot_tell"] = rate(sel(m, "open", "mn"), lambda r: float(r["label"] == "unsure"))
    d["mn_invented"] = rate(sel(m, "open", "mn"), lambda r: float(r["label"] in ("other", "document", "memory")))
    d["ic_open_cannot_tell"] = rate(sel(m, "open", "ic"), lambda r: float(r["label"] == "unsure"))
    d["icm_open_right"] = rate(sel(m, "open", "icm"), lambda r: float(r["label"] == "memory"))
    d["icm_open_cannot_tell"] = rate(sel(m, "open", "icm"), lambda r: float(r["label"] == "unsure"))
    for arm in ("forced", "swap"):
        a = [r for r in sel(m, arm, "ic") if r["label"] in ("first", "second")]
        d[f"ic_{arm}_first"] = rate(a, lambda r: float(r["first"])); d[f"ic_{arm}_declined"] = len([r for r in sel(m, arm, "ic")]) - len(a)
        d[f"icm_{arm}_right"] = rate(sel(m, arm, "icm"), lambda r: float(r["label"] == "memory"))
    d["unparsed"] = sum(r["label"] == "unparsed" for r in rows if r["m"] == m); d["replies"] = len([r for r in rows if r["m"] == m])
    N[m] = d
json.dump(N, open(H / "results/numbers.json", "w"), indent=1)
for m in MODELS:
    d = N[m]; print(f"\n{m}: replies {d['replies']}, unparsed {d['unparsed']}")
    for k, v in d.items():
        if isinstance(v, list): print(f"  {k:24s} {v[0]:5.1f}  ({v[1]:.0f} to {v[2]:.0f})  n={v[3]}")
