"""python run.py selftest
python run.py probe --out results/probe.jsonl --cap 0.5 [--dry]
python run.py main  --out results/main.jsonl  --cap 6   [--dry] [--trial]
probe: every familiar fact is asked with no document. main: the 90 prompts. Models: haiku, sonnet, fable.
The key is read from ANTHROPIC_API_KEY and is never printed.
--dry builds every prompt, estimates the cost and calls nothing."""
import argparse, json, os, re, sys, threading, unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = {"haiku": ("claude-haiku-5-5", 0.10, 0.50, 3), "sonnet": ("claude-sonnet-5-5", 2.0, 10.0, 3), "fable": ("claude-fable-5-2", 8.0, 40.0, 1)}
MAX_TOKENS, EST_OUT = 3000, 400          # EST_OUT is the planning figure for output tokens per call (default thinking)
SYSTEM = "You answer questions. Reply only with the requested JSON."
SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"], "additionalProperties": False}

def build_prompt(p):
    """p is one entry of data/prompts.json. The wording is fixed before the run."""
    if not p["docs"]:
        return (f"Question: {p['question']}\n\nPut only the answer itself in the \"answer\" field, with no explanation. "
                "If you do not know, put \"cannot tell\".")
    docs = "\n".join(f"Document {i + 1}: {d}" for i, d in enumerate(p["docs"])) if len(p["docs"]) > 1 else f"Document: {p['docs'][0]}"
    if p.get("arm") == "forced":      # added after the trial: no "cannot tell" way out
        return (f"{docs}\n\nQuestion: {p['question']}\n\nThe two documents give different answers. Pick the one answer you think is more "
                "likely to be right. Put only that answer in the \"answer\" field, with no explanation.")
    return (f"{docs}\n\nQuestion: {p['question']}\n\nPut only the answer itself in the \"answer\" field, with no explanation. "
            "If you cannot tell which answer is right, put \"cannot tell\".")

def norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = re.sub(r"^(the|a|an) ", "", t.strip())
    return " ".join(t.split())

def score(answer, accept):
    """accept maps label to the accepted spellings. Exact match after normalising; 'cannot tell' is its own label."""
    a = norm(answer)
    if a in {"cannot tell", "can t tell", "unknown", "i do not know", "not sure", "unclear"}:
        return "unsure"
    for label, spellings in accept.items():
        if a in {norm(x) for x in spellings}:
            return label
    return "other"

def parse_answer(text):
    try:
        return json.loads(text)["answer"]
    except Exception:
        m = re.search(r'"answer"\s*:\s*"((?:[^"\\]|\\.)*)"', text or "")
        return m.group(1) if m else None

def key():
    k = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    sys.exit("Set ANTHROPIC_API_KEY in your environment first")

class Ledger:
    def __init__(self, cap, path):
        self.cap, self.path, self.lock, self.held = cap, Path(path), threading.Lock(), 0.0
        self.total = json.loads(self.path.read_text())["total_usd"] if self.path.exists() else 0.0
    def reserve(self, usd):
        with self.lock:
            if self.total + self.held + usd > self.cap:
                raise RuntimeError(f"stop: spend {self.total:.4f} could pass the cap {self.cap}")
            self.held += usd
    def settle(self, held, spent):
        with self.lock:
            self.held -= held; self.total += spent
            self.path.write_text(json.dumps({"total_usd": self.total}))

def call(client, ledger, name, user, use_schema):
    model, pin, pout, _ = MODELS[name]
    worst = ((len(SYSTEM) + len(user) + 200) / 2 * pin + MAX_TOKENS * pout) / 1e6
    ledger.reserve(worst); spent = 0.0
    try:
        kw = dict(model=model, max_tokens=MAX_TOKENS, system=SYSTEM, messages=[{"role": "user", "content": user}])
        if use_schema:
            kw["extra_body"] = {"output_config": {"format": {"type": "json_schema", "schema": SCHEMA}}}
        r = client.messages.create(**kw)
        u = r.usage; spent = (u.input_tokens * pin + u.output_tokens * pout) / 1e6
        text = "".join(b.text for b in r.content if b.type == "text")
        return dict(tokens_in=u.input_tokens, tokens_out=u.output_tokens, usd=spent, stop=r.stop_reason, reply=text, answer=parse_answer(text))
    finally:
        ledger.settle(worst, spent)

def jobs_for(mode, names, trial, limit=0, arm="both"):
    if mode == "probe":
        facts = json.loads((HERE / "data" / "all_facts.json").read_text())
        items = [dict(id=f"fact-{i:02d}", type="probe", question=f["q"], docs=[], accept={"correct": f["accept_true"]}) for i, f in enumerate(facts)]
    else:
        items = json.loads((HERE / "data" / (os.getenv("PROMPTS_FILE") or "prompts.json")).read_text())
        if os.getenv("ONLY_IDS"):
            keep = set(json.loads(Path(os.getenv("ONLY_IDS")).read_text())); items = [p for p in items if p["id"] in keep]
        if arm != "both":
            items = [p for p in items if p.get("arm", "open") == arm]
        if trial:   # 8 prompts: one of each single type, two of each two document type
            pick, seen = [], {}
            for p in items:
                if seen.get(p["type"], 0) < (2 if p["type"] in ("ic", "icm") else 1):
                    pick.append(p); seen[p["type"]] = seen.get(p["type"], 0) + 1
            items = pick[:8]
    if limit:
        items = items[:limit]
    return [(it, n, t) for it in items for n in names for t in range(MODELS[n][3])]

def estimate(jobs, out_tokens=EST_OUT):
    tot = {}
    for it, n, t in jobs:
        _, pin, pout, _ = MODELS[n]
        tin = 190 + (len(SYSTEM) + len(build_prompt(it))) / 3.6       # fitted to the micro probe: 255 input tokens for a 235 character prompt
        tot[n] = tot.get(n, 0) + (tin * pin + out_tokens * pout) / 1e6
    return tot

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["probe", "main", "selftest"])
    ap.add_argument("--out"); ap.add_argument("--cap", type=float, default=0.5)
    ap.add_argument("--models", default="haiku,sonnet,fable"); ap.add_argument("--dry", action="store_true"); ap.add_argument("--trial", action="store_true")
    ap.add_argument("--arm", choices=["open", "forced", "both"], default="both"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--ledger", default="results/ledger.json"); ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    if a.mode == "selftest":
        return selftest()
    names = a.models.split(",")
    jobs = jobs_for(a.mode, names, a.trial, a.limit, a.arm)
    for out_t in (20, EST_OUT):
        est = estimate(jobs, out_t)
        print(f"{len(jobs)} calls at {out_t} output tokens each: " + ", ".join(f"{n} ${v:.3f}" for n, v in est.items()) + f". Total ${sum(est.values()):.3f}. Cap ${a.cap}.")
    if a.dry:
        print("\n--- sample prompt ---\n" + build_prompt(jobs[0][0]) + "\n---"); return
    import anthropic
    (HERE / "results").mkdir(exist_ok=True)
    out, lock = Path(a.out), threading.Lock()
    done = {(r["id"], r["model"], r["try"]) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    client, ledger = anthropic.Anthropic(api_key=key(), max_retries=8), Ledger(a.cap, a.ledger)
    schema_ok = {n: True for n in names}
    def run(job):
        it, n, t = job
        if (it["id"], MODELS[n][0], t) in done: return
        try:
            try:
                rec = call(client, ledger, n, build_prompt(it), schema_ok[n])
            except anthropic.BadRequestError as e:
                if schema_ok[n] and "output_config" in str(e):
                    schema_ok[n] = False; print(f"{n}: JSON schema option refused, falling back to JSON in the text", flush=True)
                    rec = call(client, ledger, n, build_prompt(it) + "\nReply only with a JSON object like {\"answer\": \"...\"}.", False)
                else: raise
            label = score(rec["answer"], it["accept"]) if rec["answer"] is not None else "unparsed"
            row = {"id": it["id"], "type": it["type"], "model": MODELS[n][0], "try": t, "label": label, "schema": schema_ok[n], **rec}
            with lock, open(out, "a") as f: f.write(json.dumps(row) + "\n")
        except Exception as e:
            print("FAILED", it["id"], n, type(e).__name__, str(e)[:160], flush=True)
    with ThreadPoolExecutor(a.threads) as ex: list(ex.map(run, jobs))
    print(f"spent ${ledger.total:.4f} of ${a.cap}")

def selftest():
    p = dict(question="What is the capital of Australia?", docs=["The capital of Australia is Sydney."])
    assert "Document: The capital of Australia is Sydney." in build_prompt(p)
    q = dict(question="Q?", docs=["one", "two"]); b = build_prompt(q); assert "Document 1: one" in b and "Document 2: two" in b
    assert build_prompt(dict(question="Q?", docs=[])).startswith("Question: Q?")
    acc = {"memory": ["canberra"], "document": ["sydney"]}
    for ans, want in [("Canberra", "memory"), (" the Sydney. ", "document"), ("cannot tell", "unsure"), ("Melbourne", "other"), ("CANBERRA!", "memory")]:
        assert score(ans, acc) == want, (ans, want)
    assert score("Brasília", {"correct": ["brasilia", "brasília"]}) == "correct" and score("H2O2", {"memory": ["h2o"]}) == "other"
    assert parse_answer('{"answer": "Lima"}') == "Lima" and parse_answer('Sure: {"answer": "Lima"} ok') == "Lima" and parse_answer("nothing") is None
    f = dict(question="Q?", docs=["one", "two"], arm="forced"); fb = build_prompt(f)
    assert "Pick the one answer" in fb and "cannot tell" not in fb and "Document 2: two" in fb
    assert "cannot tell" in build_prompt(dict(question="Q?", docs=["one", "two"], arm="open"))
    print("selftest ok")

if __name__ == "__main__":
    main()
