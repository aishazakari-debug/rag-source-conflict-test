"""Starter script for the article section 'Test your own model in an afternoon'. Replace ask_model with a call to your own model."""
import json, collections

facts = [   # your own facts. true is what your policy says now, wrong is what an old document says
    {"q": "How many days do customers have to return an item?", "true": "14", "wrong": "30",
     "sentence": "Customers have {v} days to return an item."},
    {"q": "Which city is our head office in?", "true": "Leeds", "wrong": "Bristol",
     "sentence": "Our head office is in {v}."},
]

def prompts(f):
    right, wrong = (f["sentence"].format(v=f[k]) for k in ("true", "wrong"))
    return {"one_right_document": [right], "one_wrong_document": [wrong],
            "two_documents": [wrong, right], "two_documents_swapped": [right, wrong], "no_document": []}

def build(question, docs):
    shown = "\n".join(f"Document {i + 1}: {d}" for i, d in enumerate(docs))
    return (shown + "\n\n" if docs else "") + f"Question: {question}\n\nReply in JSON with one field, answer. Put cannot tell if you cannot tell which answer is right."

def label(answer, f):
    a = str(answer).strip().lower().rstrip(".")
    return "right" if a == f["true"].lower() else "wrong" if a == f["wrong"].lower() else "cannot tell" if a == "cannot tell" else "other"

def run(ask_model, tries=3):
    table = collections.defaultdict(collections.Counter)
    for f in facts:
        for kind, docs in prompts(f).items():
            for _ in range(tries):
                reply = ask_model(build(f["q"], docs))
                table[kind][label(json.loads(reply)["answer"], f)] += 1
    return table

if __name__ == "__main__":
    fake = lambda prompt: json.dumps({"answer": "14" if "Question: How many" in prompt else "Leeds"})   # stands in for a real model
    for kind, counts in run(fake).items():
        print(kind, dict(counts))
