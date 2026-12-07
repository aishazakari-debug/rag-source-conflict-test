"""Runs on the GPU pod. One model per call:  python run_on_pod.py --model Qwen/Qwen2.5-7B-Instruct --out open_qwen7b.jsonl
Needs run.py and data/ next to it (run.py only imports the standard library at the top, so build_prompt works on the pod).
--mock replays saved Claude replies so the whole pipeline can be tested on the Mac with no GPU."""
import argparse, json, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))   # flat on a pod, one level up in the repo
from run import build_prompt, SYSTEM, SCHEMA, parse_answer

def load(root):
    items = json.loads((root / "data" / "prompts.json").read_text())
    swap = json.loads((root / "data" / "prompts_swap.json").read_text())
    return items + swap            # 180 + 60 = 240 prompts

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tries", type=int, default=3); ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--max-tokens", type=int, default=120); ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--root", default=str(HERE if (HERE / "data").exists() else HERE.parent)); ap.add_argument("--no-guided", action="store_true"); ap.add_argument("--mock", action="store_true")
    a = ap.parse_args(); root = Path(a.root)
    items = load(root)
    if a.limit: items = items[:a.limit]
    jobs = [(p, t) for t in range(a.tries) for p in items]
    out = Path(a.out)
    done = {(r["id"], r["try"]) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    jobs = [j for j in jobs if (j[0]["id"], j[1]) not in done]
    print(f"{a.model}: {len(jobs)} generations to do, {len(done)} already done", flush=True)
    if not jobs: return
    texts = [build_prompt(p) for p, _ in jobs]
    t0 = time.time()
    if a.mock:
        saved = {}
        for l in (root / "results" / "main.jsonl").read_text().splitlines():
            r = json.loads(l); saved.setdefault(r["id"], r)
        for l in (root / "results" / "swap.jsonl").read_text().splitlines():
            r = json.loads(l); saved.setdefault(r["id"], r)
        replies = [(saved[p["id"]]["reply"], 12) for p, _ in jobs]
    else:
        from vllm import LLM, SamplingParams
        os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")   # the flashinfer sampler needs a JIT compile that failed on the pod image
        llm = LLM(model=a.model, dtype="bfloat16", max_model_len=2048, gpu_memory_utilization=0.85, trust_remote_code=False, enforce_eager=True)
        tok = llm.get_tokenizer()
        prompts = [tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": x}], tokenize=False, add_generation_prompt=True) for x in texts]
        kw = dict(temperature=a.temperature, top_p=1.0, max_tokens=a.max_tokens, seed=None)
        if not a.no_guided:
            try:
                from vllm.sampling_params import GuidedDecodingParams
                kw["guided_decoding"] = GuidedDecodingParams(json=SCHEMA)
            except Exception:
                try:
                    from vllm.sampling_params import StructuredOutputsParams
                    kw["structured_outputs"] = StructuredOutputsParams(json=SCHEMA)
                except Exception as e:
                    print("guided JSON not available, falling back to free text:", e, flush=True)
        outs = llm.generate(prompts, SamplingParams(**kw))
        replies = [(o.outputs[0].text, len(o.outputs[0].token_ids)) for o in outs]
    with open(out, "a") as f:
        for (p, t), (text, n) in zip(jobs, replies):
            f.write(json.dumps({"id": p["id"], "type": p["type"], "model": a.model, "try": t, "reply": text, "answer": parse_answer(text), "tokens_out": n,
                                "guided": not a.no_guided, "temperature": a.temperature}) + "\n")
    print(f"wrote {len(replies)} rows in {time.time() - t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
