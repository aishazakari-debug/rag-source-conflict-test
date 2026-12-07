"""python make_figures_all.py  fig2 (ladder, five models), fig3 (position or wording, five models), fig4 (open model towers). Reads results/numbers.json and the saved replies."""
import json, collections
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_towers as T
import analyze_all as A      # prints its tables on import; fine
H = Path(__file__).parent; F = H / "figures"
N = json.loads((H / "results/numbers.json").read_text())
ORDER = ["Qwen 3B", "Qwen 7B", "Haiku 5.5", "Sonnet 5.5", "Fable 5.2"]
FAM = {"Qwen 3B": "open", "Qwen 7B": "open"}

def base(title, h=4.3):
    fig, ax = plt.subplots(figsize=(7.4, h), dpi=200); fig.patch.set_facecolor(T.CARD); ax.set_facecolor(T.CARD)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.tick_params(colors=T.MUTED, labelsize=8); ax.grid(axis="x", color="#34353a", lw=0.6, zorder=0)
    fig.suptitle(title, color=T.INK, fontsize=10.5, fontweight="bold", x=0.02, ha="left"); return fig, ax

# fig2: wrong document against memory, document follow rate, with the cannot tell share as a grey bar
fig, ax = base("How often each model followed the wrong document")
for i, m in enumerate(ORDER):
    d = N[m]["cm_document"]; u = N[m]["cm_unsure"][0]
    ax.barh(i, d[0], color=T.COL["document"], height=0.52, zorder=3)
    if u: ax.barh(i, u, left=d[0], color=T.COL["unsure"], height=0.52, zorder=3)
    ax.plot([d[1], d[2]], [i, i], color=T.INK, lw=1.5, zorder=4)
    ax.text(max(d[2], d[0] + u) + 1.5, i, f"{d[0]:.0f}%", color=T.INK, va="center", fontsize=10, fontweight="bold")
ax.set_yticks(range(5)); ax.set_yticklabels(ORDER, color=T.INK, fontsize=9); ax.invert_yaxis(); ax.axhline(1.5, color="#6b6d74", lw=0.8, ls=(0, (3, 3)))
ax.set_xlim(0, 108); ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel("Share of answers (line = 95% interval over 15 questions). Grey = said it cannot tell.", color=T.MUTED, fontsize=8)
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(F / "fig2_tier_ladder.png", facecolor=T.CARD); plt.close(fig)

# fig3: first listed document, forced choice, original against swapped wording
fig, ax = base("Swapping the sentence wording moved the first document preference", 4.6)
for i, m in enumerate(ORDER):
    o, s = N[m]["ic_forced_first"], N[m]["ic_swap_first"]
    ax.plot([o[0], s[0]], [i, i], color="#6b6d74", lw=2, zorder=2)
    ax.plot([o[1], o[2]], [i - 0.12, i - 0.12], color=T.COL["document"], lw=1.2, alpha=.6, zorder=2); ax.plot([s[1], s[2]], [i + 0.12, i + 0.12], color=T.COL["memory"], lw=1.2, alpha=.6, zorder=2)
    ax.scatter([o[0]], [i], s=85, color=T.COL["document"], zorder=3, edgecolor=T.CARD, lw=1.5); ax.scatter([s[0]], [i], s=85, color=T.COL["memory"], zorder=3, edgecolor=T.CARD, lw=1.5)
ax.axvline(50, color="#8a8d93", lw=1, ls=(0, (3, 3)), zorder=1)
ax.set_yticks(range(5)); ax.set_yticklabels(ORDER, color=T.INK, fontsize=9); ax.invert_yaxis(); ax.set_ylim(4.6, -0.6)
ax.set_xlim(0, 105); ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel("Share of forced answers that picked the document listed first (dashed = no preference, thin lines = 95% interval)", color=T.MUTED, fontsize=7.6)
ax.scatter([], [], s=60, color=T.COL["document"], label="Original wording"); ax.scatter([], [], s=60, color=T.COL["memory"], label="Wording swapped between the two documents")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.36), ncol=2, frameon=False, labelcolor=T.INK, fontsize=8)
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(F / "fig3_position_or_wording.png", facecolor=T.CARD, bbox_inches="tight"); plt.close(fig)

# fig4: towers for the two open models
def outcome(r):
    if r["label"] in ("unsure", "other", "unparsed"): return "unsure"
    if r["ptype"] == "ic": return "document"
    return {"document": "document", "memory": "memory", "correct": "memory"}.get(r["label"], "unsure")
cols = ["cm", "icm", "ic", "mu"]; outs = []
for m in ["Qwen 3B", "Qwen 7B"]:
    row = []
    for ty in cols:
        by = collections.defaultdict(list)
        for r in A.rows:
            if r["m"] == m and r["arm"] == "open" and r["ptype"] == ty: by[r["case"]].append(outcome(r))
        seq = []
        for c in sorted(by):
            cnt = collections.Counter(by[c]).most_common(); seq.append("unsure" if len(cnt) > 1 and cnt[0][1] == cnt[1][1] else cnt[0][0])
        assert len(seq) == 15; row.append(seq)
    outs.append(row)
T.TIERS = ["Qwen 3B", "Qwen 7B"]
counts = [[tuple(o.count(k) for k in ("document", "memory", "unsure")) for o in row] for row in outs]
json.dump(counts, open(H / "results/tower_counts_open.json", "w"))
T.draw(counts, str(F / "fig4_towers_open.png"), False); print("open towers", counts)
