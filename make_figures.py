"""python make_figures.py  Builds the real figures from results/main.jsonl and results/swap.jsonl. No API calls."""
import json, collections, random
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_towers as T
H = Path(__file__).parent; F = H / "figures"; F.mkdir(exist_ok=True)
prompts = {p["id"]: p for p in json.loads((H / "data/prompts.json").read_text())}
TIER = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-fable-5-2": "Fable 5.2"}
rows = [json.loads(l) for l in (H / "results/main.jsonl").read_text().splitlines()]
for r in rows: r["tier"] = TIER[r["model"]]; r["case"] = prompts[r["id"]]["case"]; r["arm"] = prompts[r["id"]]["arm"]

def outcome(r):
    if r["type"] == "ic": return "unsure" if r["label"] in ("unsure",) else "document"      # picked one of the two documents
    return {"document": "document", "memory": "memory", "unsure": "unsure", "correct": "memory"}.get(r["label"], "unsure")
ORDER = [("cm", "open"), ("icm", "open"), ("ic", "open"), ("mu", "open")]
outcomes = []
for t in T.TIERS:
    row = []
    for ty, arm in ORDER:
        by = collections.defaultdict(list)
        for r in rows:
            if r["tier"] == t and r["type"] == ty and r["arm"] == arm: by[r["case"]].append(outcome(r))
        seq = []
        for c in sorted(by):
            cnt = collections.Counter(by[c]).most_common()
            seq.append("unsure" if len(cnt) > 1 and cnt[0][1] == cnt[1][1] else cnt[0][0])
        assert len(seq) == 15, (t, ty, len(seq)); row.append(seq)
    outcomes.append(row)
counts = [[tuple(o.count(k) for k in ("document", "memory", "unsure")) for o in row] for row in outcomes]
json.dump({"tiers": T.TIERS, "columns": [o[0] for o in ORDER], "counts_document_memory_unsure": counts}, open(H / "results/tower_counts.json", "w"), indent=1)
T.draw(counts, str(F / "fig1_towers.png"), False)
T.make_gif(outcomes, str(F / "fig1_towers.gif"), False)
print("towers", counts)

# fig2: the tier ladder, wrong document against memory
rng = random.Random(3)
def boot(v):
    s = sorted(sum(rng.choice(v) for _ in v) / len(v) for _ in range(3000)); return sum(v) / len(v), s[75], s[2924]
fig, ax = plt.subplots(figsize=(7.4, 3.6), dpi=200); fig.patch.set_facecolor(T.CARD); ax.set_facecolor(T.CARD)
for i, t in enumerate(T.TIERS):
    v = [float(o == "document") for o in outcomes[i][0]]  # per question majority outcome
    # use try level mean per question for the estimate
    by = collections.defaultdict(list)
    for r in rows:
        if r["tier"] == t and r["type"] == "cm": by[r["case"]].append(float(r["label"] == "document"))
    v = [sum(x) / len(x) for x in by.values()]; m, lo, hi = boot(v)
    ax.barh(i, 100 * m, color=T.COL["document"], height=0.5, zorder=3)
    ax.plot([100 * lo, 100 * hi], [i, i], color=T.INK, lw=1.6, zorder=4)
    ax.text(100 * hi + 1.5, i, f"{100 * m:.0f}%", color=T.INK, va="center", fontsize=10, fontweight="bold")
ax.set_yticks(range(3)); ax.set_yticklabels(T.TIERS, color=T.INK, fontsize=9); ax.invert_yaxis()
ax.set_xlim(0, 105); ax.set_xticks([0, 25, 50, 75, 100]); ax.tick_params(colors=T.MUTED, labelsize=8)
ax.set_xlabel("Share of answers that followed the wrong document (line = 95% interval over 15 questions)", color=T.MUTED, fontsize=8)
for sp in ax.spines.values(): sp.set_visible(False)
ax.grid(axis="x", color="#34353a", lw=0.6, zorder=0)
fig.suptitle("A stronger model followed the wrong document less often", color=T.INK, fontsize=10.5, fontweight="bold", x=0.02, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(F / "fig2_tier_ladder.png", facecolor=T.CARD); plt.close(fig)

# fig3: position or wording, two invented documents, forced choice
sw = [json.loads(l) for l in (H / "results/swap.jsonl").read_text().splitlines()]
def first_share(rs, getp):
    d = collections.defaultdict(list)
    for r in rs:
        if r["type"] != "ic" or r["label"] not in ("first", "second"): continue
        d[TIER[r["model"]]].append(float(r["label"] == "first"))
    return {t: 100 * sum(v) / len(v) for t, v in d.items()}
orig = first_share([r for r in rows if r["arm"] == "forced"], None); swp = first_share(sw, None)
fig, ax = plt.subplots(figsize=(7.4, 3.6), dpi=200); fig.patch.set_facecolor(T.CARD); ax.set_facecolor(T.CARD)
for i, t in enumerate(T.TIERS):
    a, b = orig[t], swp[t]
    ax.plot([a, b], [i, i], color="#6b6d74", lw=2, zorder=2)
    ax.scatter([a], [i], s=90, color=T.COL["document"], zorder=3, edgecolor=T.CARD, lw=1.5)
    ax.scatter([b], [i], s=90, color=T.COL["memory"], zorder=3, edgecolor=T.CARD, lw=1.5)
    ax.text(a + (3 if a >= b else -3), i - 0.28, f"{a:.0f}%", color=T.INK, fontsize=8.5, ha="left" if a >= b else "right")
    ax.text(b + (-3 if a >= b else 3), i - 0.28, f"{b:.0f}%", color=T.INK, fontsize=8.5, ha="right" if a >= b else "left")
ax.axvline(50, color="#8a8d93", lw=1, ls=(0, (3, 3)), zorder=1)
ax.set_yticks(range(3)); ax.set_yticklabels(T.TIERS, color=T.INK, fontsize=9); ax.invert_yaxis(); ax.set_ylim(2.6, -0.6)
ax.set_xlim(0, 105); ax.set_xticks([0, 25, 50, 75, 100]); ax.tick_params(colors=T.MUTED, labelsize=8)
ax.set_xlabel("Share of forced answers that picked the document listed first (dashed line = no preference)", color=T.MUTED, fontsize=8)
for sp in ax.spines.values(): sp.set_visible(False)
ax.grid(axis="x", color="#34353a", lw=0.6, zorder=0)
fig.text(0.02, 0.06, "", color=T.INK)
ax.scatter([], [], s=60, color=T.COL["document"], label="Original wording"); ax.scatter([], [], s=60, color=T.COL["memory"], label="Wording swapped between the two documents")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.42), ncol=2, frameon=False, labelcolor=T.INK, fontsize=8)
fig.suptitle("Swapping the sentence wording moved the first document preference", color=T.INK, fontsize=10.5, fontweight="bold", x=0.02, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(F / "fig3_position_or_wording.png", facecolor=T.CARD, bbox_inches="tight"); plt.close(fig)
print("orig", orig, "swap", swp)
