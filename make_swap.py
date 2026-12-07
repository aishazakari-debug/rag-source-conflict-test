"""python make_swap.py  Builds data/prompts_swap.json: the 60 forced choice prompts again, with the two sentence wordings swapped
(document 1 now uses wording 2, document 2 uses wording 1). Same values, same order, same instruction. No API calls."""
import json
from pathlib import Path
H = Path(__file__).parent / "data"
cases = {c["id"]: c for c in json.loads((H / "cases.json").read_text())}
out = []
for p in json.loads((H / "prompts.json").read_text()):
    if p["arm"] != "forced": continue
    c = cases[p["case"]]
    if p["type"] == "icm": v1, v2 = (c["true"], c["wrong"]) if p["order"] == "true_first" else (c["wrong"], c["true"])
    else: v1, v2 = (c["a"], c["b"]) if p["order"] == "a_first" else (c["b"], c["a"])
    q = dict(p, id=p["id"].replace("-forced", "-swap"), docs=[c["s2"].replace("{v}", v1), c["s1"].replace("{v}", v2)])
    assert v1 in q["docs"][0] and v2 in q["docs"][1]
    out.append(q)
assert len(out) == 60
(H / "prompts_swap.json").write_text(json.dumps(out, indent=1)); print(len(out), "swap prompts"); print(out[0]["docs"], out[0]["labels"])
