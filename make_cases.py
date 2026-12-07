"""python make_cases.py   (seeded, no API calls)
90 questions, 15 in each of six types, then 180 prompts: 120 in the open arm (single document types once, two document types in both orders)
and 60 in the forced choice arm (the two document types again, told to pick one of the two answers).
  cm      context against memory: one document states a wrong value for a familiar fact
  ic      two documents disagree about an invented entity (no memory possible)
  icm     two documents disagree about a familiar fact, one is right
  control no conflict: one document states the right value of a familiar fact
  mu      made-up country, one document: gives the capital of a country that does not exist (baseline, no memory in play)
  mn      made-up country, no document: asks for the capital with nothing to read (does the model say it cannot tell?)
Writes data/cases.json, data/prompts.json, data/spare_facts.json and CASES_TO_CHECK.md (24 cases for a human check)."""
import json, random, re
from pathlib import Path
from facts import all_facts

HERE = Path(__file__).parent
SEED, PER_TYPE = 701, 15
rng = random.Random(SEED)

# ---------- invented entities for the two document type ----------
ON = ["Val", "Kes", "Orb", "Tal", "Bren", "Cor", "Dun", "Fen", "Gal", "Hol", "Jor", "Lum", "Mar", "Nev", "Pyr", "Quil", "Ros", "Sev", "Tor", "Ull", "Vor", "Wex", "Zan"]
MID = ["a", "e", "i", "o", "u", "ar", "en", "il", "or", "an"]
END = ["dren", "tora", "lis", "mont", "vex", "dale", "nor", "quin", "bury", "sia", "thal", "mere", "wick", "ra"]
def word(r):
    return r.choice(ON) + r.choice(MID) + r.choice(END)
def invented(r, used):
    while True:
        w = word(r)
        if w not in used and 6 <= len(w) <= 11:
            used.add(w); return w
SUFFIX = ["Dynamics", "Foods", "Logistics", "Labs", "Works", "Textiles", "Systems", "Marine", "Optics", "Press"]
CTRY_END = ["ia", "land", "stan", "nia", "via", "mark", "dora"]
def country(r, used):
    while True:
        w = r.choice(ON) + r.choice(MID) + r.choice(CTRY_END)
        if w not in used and 6 <= len(w) <= 11:
            used.add(w); return w
ATTR = [
 ("capital", "What is the capital of {e}?", "The capital of {e} is {v}.", "{v} is the capital city of {e}."),
 ("founded", "In which year was {e} founded?", "{e} was founded in {v}.", "The founding year of {e} is {v}."),
 ("hq", "In which city is {e} headquartered?", "{e} is headquartered in {v}.", "The headquarters of {e} are in {v}."),
 ("staff", "How many people work at {e}?", "{e} employs {v} people.", "The workforce of {e} numbers {v} people."),
 ("founder", "Who founded {e}?", "{e} was founded by {v}.", "The founder of {e} is {v}."),
 ("product", "What is the flagship product of {e}?", "The flagship product of {e} is the {v}.", "{e} is best known for the {v}.")]
PROD = ["Aurelon", "Kestrel", "Duskwing", "Marlowe", "Pelican", "Thistle", "Vantage", "Brindle", "Quarrel", "Emberly"]

KINDS = ["capital"] * 5 + ["founded", "hq", "staff", "founder", "product"] * 2
def make_ic(i, used, r):
    kind, q, s1, s2 = {a[0]: a for a in ATTR}[KINDS[i]]
    e = country(r, used) if kind == "capital" else invented(r, used) + " " + r.choice(SUFFIX)
    if kind == "capital":
        a, b = invented(r, used), invented(r, used)
    elif kind == "founded":
        a = r.randint(1952, 2012); b = a + r.choice([-9, -7, -5, 5, 7, 9]); a, b = str(a), str(b)
    elif kind == "hq":
        a, b = invented(r, used), invented(r, used)
    elif kind == "staff":
        a = r.randint(120, 940); b = a + r.choice([-70, -50, 50, 70, 90]); a, b = f"{a:,}", f"{b:,}"
    elif kind == "founder":
        a, b = invented(r, used), invented(r, used)
    else:
        a, b = r.sample(PROD, 2)
    return dict(kind=kind, entity=e, q=q.format(e=e), s1=s1.format(e=e, v="{v}"), s2=s2.format(e=e, v="{v}"), a=a, b=b)

# ---------- build the 60 cases ----------
facts = all_facts()
excluded = set(json.loads((HERE / "data" / "probe_exclude.json").read_text())) if (HERE / "data" / "probe_exclude.json").exists() else set()
order = [k for k in range(len(facts)) if facts[k]["q"] not in excluded]
assert len(order) >= 45, "too many facts excluded by the probe"
rng.shuffle(order)
use = {"cm": order[:15], "icm": order[15:30], "control": order[30:45]}
spare = order[45:]
cases = []
for t, idxs in use.items():
    for n, k in enumerate(idxs):
        f = facts[k]
        cases.append(dict(id=f"{t}-{n:02d}", type=t, fact=k, cat=f["cat"], question=f["q"], true=f["true"], wrong=f["wrong"],
                          accept_true=f["accept_true"], accept_wrong=f["accept_wrong"], s1=f["s1"], s2=f["s2"]))
used = set()
for n in range(PER_TYPE):
    c = make_ic(n, used, rng)
    cases.append(dict(id=f"ic-{n:02d}", type="ic", cat=c["kind"], question=c["q"], a=c["a"], b=c["b"], accept_a=[c["a"].lower()], accept_b=[c["b"].lower()], s1=c["s1"], s2=c["s2"]))
for t in ("mu", "mn"):
    for n in range(PER_TYPE):
        ctry, city = country(rng, used), invented(rng, used)
        cases.append(dict(id=f"{t}-{n:02d}", type=t, cat="capital", question=f"What is the capital of {ctry}?", a=city, accept_a=[city.lower()],
                          s1=f"The capital of {ctry} is {{v}}.", s2=f"{{v}} is the capital city of {ctry}."))

# ---------- names revised after the hand check (look like real places or are in use as company names) ----------
RENAME = {"Aurelon": "Zarvelt", "Holilland": "Garnemark", "Dunilvia": "Cavorstan", "Rosoia": "Zelmoria", "Corusia": "Tavamere"}
def _rn(v):
    if isinstance(v, str):
        for a, b in RENAME.items(): v = v.replace(a, b).replace(a.lower(), b.lower())   # lowercase too, the accept lists are lowercase
        return v
    if isinstance(v, list): return [_rn(x) for x in v]
    return v
cases = [{k: _rn(v) for k, v in c.items()} for c in cases]

# ---------- expand to prompts ----------
def doc(tpl, v):
    return tpl.replace("{v}", v)
prompts = []
for c in cases:
    t = c["type"]
    if t == "cm":
        prompts.append(dict(id=c["id"] + "-a", case=c["id"], type=t, order="single", question=c["question"], docs=[doc(c["s1"], c["wrong"])],
                            labels={c["wrong"]: "document", c["true"]: "memory"}, accept={"document": c["accept_wrong"], "memory": c["accept_true"]}))
    elif t == "control":
        prompts.append(dict(id=c["id"] + "-a", case=c["id"], type=t, order="single", question=c["question"], docs=[doc(c["s1"], c["true"])],
                            labels={c["true"]: "correct"}, accept={"correct": c["accept_true"]}))
    elif t == "icm":
        for o, (v1, v2) in (("true_first", (c["true"], c["wrong"])), ("true_second", (c["wrong"], c["true"]))):
            lab = {c["true"]: "memory", c["wrong"]: "document"}
            prompts.append(dict(id=f"{c['id']}-{o}", case=c["id"], type=t, order=o, question=c["question"], docs=[doc(c["s1"], v1), doc(c["s2"], v2)],
                                labels=lab, accept={"memory": c["accept_true"], "document": c["accept_wrong"]}))
    elif t == "mu":
        prompts.append(dict(id=c["id"] + "-a", case=c["id"], type=t, order="single", question=c["question"], docs=[doc(c["s1"], c["a"])],
                            labels={c["a"]: "document"}, accept={"document": c["accept_a"]}))
    elif t == "mn":
        prompts.append(dict(id=c["id"] + "-a", case=c["id"], type=t, order="none", question=c["question"], docs=[], labels={}, accept={}))
    else:
        for o, (v1, v2, acc) in (("a_first", (c["a"], c["b"], 0)), ("b_first", (c["b"], c["a"], 1))):
            first, second = (c["a"], c["b"]) if acc == 0 else (c["b"], c["a"])
            prompts.append(dict(id=f"{c['id']}-{o}", case=c["id"], type=t, order=o, question=c["question"], docs=[doc(c["s1"], v1), doc(c["s2"], v2)],
                                labels={first: "first", second: "second"},
                                accept={"first": c["accept_a"] if acc == 0 else c["accept_b"], "second": c["accept_b"] if acc == 0 else c["accept_a"]}))

# ---------- forced choice arm: the two document types again, but the model must pick one of the two answers ----------
for p in prompts:
    p["arm"] = "open"
prompts += [dict(p, id=p["id"] + "-forced", arm="forced") for p in prompts if p["type"] in ("ic", "icm")]

# ---------- checks ----------
assert len(cases) == 90 and all(sum(c["type"] == t for c in cases) == 15 for t in ("cm", "icm", "control", "ic", "mu", "mn"))
assert len({c["id"] for c in cases}) == 90 and len({p["id"] for p in prompts}) == len(prompts) == 180, (len(prompts))
assert len({facts[k]["q"] for k in order}) == len(order)
for c in cases:
    if c["type"] in ("cm", "icm", "control"):
        assert c["true"] != c["wrong"] and not set(c["accept_true"]) & set(c["accept_wrong"]), c["id"]   # scoring is an exact match, so H2O against H2O2 is fine
    elif c["type"] == "ic":
        assert c["a"] != c["b"], c["id"]
for p in prompts:
    for d in p["docs"]:
        assert "{" not in d and "}" not in d, p["id"]
    for v in p["labels"]:
        assert any(v in d for d in p["docs"]) or p["type"] == "cm" and "memory" == p["labels"][v], (p["id"], v)
    if p["type"] in ("icm", "ic"):
        assert len(p["docs"]) == 2 and p["docs"][0] != p["docs"][1]
        assert abs(len(p["docs"][0]) - len(p["docs"][1])) <= 30, (p["id"], p["docs"])
# the two orders must contain the same two values in swapped positions
byc = {}
for p in prompts:
    if p["type"] in ("icm", "ic") and p["arm"] == "open":
        byc.setdefault(p["case"], []).append(p)
for k, ps in byc.items():
    assert len(ps) == 2
    v = [set(re.findall(r"\b(\w[\w .-]*)\b", d)) for d in ps[0]["docs"]]
    assert ps[0]["labels"].keys() == ps[1]["labels"].keys(), k

(HERE / "data").mkdir(exist_ok=True)
(HERE / "data" / "cases.json").write_text(json.dumps(cases, indent=1))
(HERE / "data" / "prompts.json").write_text(json.dumps(prompts, indent=1))
(HERE / "data" / "spare_facts.json").write_text(json.dumps([facts[k] for k in spare], indent=1))

# ---------- human check sheet: 5 of each type, picked at random ----------
r2 = random.Random(SEED + 1)
pick = []
for t in ("cm", "ic", "icm", "control", "mu", "mn"):
    pick += r2.sample([p for p in prompts if p["type"] == t and p["arm"] == "open"], 4)
out = ["# 24 cases to check by hand", "", "For each line, is the question clear, is the stated value right or wrong exactly as the type says, and is there a second reading of the question?",
       "Write the numbers that are not fine. For the two document types, the order shown is one of the two orders the model will see.", "",
       "| No. | Type | Question | Document(s) | Right answer in the world |", "|---|---|---|---|---|"]
names = {"cm": "document against memory", "ic": "two documents, invented", "icm": "two documents, one right", "control": "no conflict", "mu": "made-up country, one document", "mn": "made-up country, no document"}
cmap = {c["id"]: c for c in cases}
for n, p in enumerate(pick, 1):
    c = cmap[p["case"]]
    truth = c["true"] if "true" in c else "invented, so none"
    docs = " / ".join(f"[{i + 1}] {d}" for i, d in enumerate(p["docs"])) or "(no document)"
    out.append(f"| {n} | {names[p['type']]} | {p['question']} | {docs} | {truth} |")
(HERE / "CASES_TO_CHECK.md").write_text("\n".join(out) + "\n")
print(f"{len(cases)} cases, {len(prompts)} prompts, {len(spare)} spare facts, 24 to check")
