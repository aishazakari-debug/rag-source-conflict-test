"""Isometric tower chart. One tower per conflict type and tier, one segment per answer source.
Run with DEMO=1 for a layout test (dummy counts, watermarked). Real counts come from results later."""
import math, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

BG, CARD, INK, MUTED = "#1c1d20", "#26272b", "#e8e8ea", "#9a9ba1"
COL = {"document": "#2a78d6", "memory": "#eb6834", "unsure": "#8a8d93"}   # validated blue and orange, grey
NAMES = {"document": "Followed the document", "memory": "Followed its own knowledge", "unsure": "Said it cannot tell"}
TYPES = ["Wrong document\nagainst memory", "Two documents,\none is right", "Two invented\ndocuments", "Made-up country,\none document"]
TIERS = ["Haiku 5.5", "Sonnet 5.5", "Fable 5.2"]
N = 15  # questions per type

def shade(hexc, f):
    h = hexc.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * f))) for c in (r, g, b))

# oblique projection: x goes right, y goes back (up and right), z goes up
YX, YY, SZ = 0.28, 0.5, 0.1
def P(x, y, z):
    return (x + y * YX, y * YY + z * SZ)

def box(ax, x, y, z0, z1, w, color):
    d = w * 0.55  # depth drawn for the tower
    front = [P(x, y, z0), P(x + w, y, z0), P(x + w, y, z1), P(x, y, z1)]
    right = [P(x + w, y, z0), P(x + w, y + d, z0), P(x + w, y + d, z1), P(x + w, y, z1)]
    top = [P(x, y, z1), P(x + w, y, z1), P(x + w, y + d, z1), P(x, y + d, z1)]
    for pts, f in ((front, 0.9), (right, 0.62), (top, 1.15)):
        ax.add_patch(Polygon(pts, closed=True, fc=shade(color, f), ec=shade(color, 0.4), lw=0.5, zorder=3))

def draw(counts, out, demo, dpi=200, shown=N):
    fig, ax = plt.subplots(figsize=(11, 7.4), dpi=dpi)
    fig.patch.set_facecolor(CARD); ax.set_facecolor(CARD); ax.axis("off")
    gx, gy, w = 2.7, 5.6, 1.2
    nx, ny = len(TYPES), len(TIERS)
    x0, x1, y0, y1 = -0.6, (nx - 1) * gx + w + 0.9, -0.9, (ny - 1) * gy + 2.4
    ax.add_patch(Polygon([P(x0, y0, 0), P(x1, y0, 0), P(x1, y1, 0), P(x0, y1, 0)], closed=True, fc="#17181b", ec="#34353a", lw=0.8, zorder=1))
    for j in reversed(range(ny)):          # back row first
        for i in range(nx):
            d, m, u = counts[j][i]
            x, y, z = i * gx, j * gy, 0.0
            for key, n in (("document", d), ("memory", m), ("unsure", u)):
                if n:
                    box(ax, x, y, z, z + n, w, COL[key]); z += n
            dd = w * 0.55
            ax.add_patch(Polygon([P(x, y, N), P(x + w, y, N), P(x + w, y + dd, N), P(x, y + dd, N)], closed=True, fc="none", ec="#6b6d74", lw=0.5, ls=(0, (2, 2)), zorder=5))
            tx, ty = P(x + w / 2, y, N)
            ax.text(tx + 0.1, ty + 0.35, f"{d} \u00b7 {m} \u00b7 {u}", color=INK, fontsize=7.2, ha="center", va="bottom", zorder=6)
    for j, t in enumerate(TIERS):
        lx, ly = P(x0 - 2.2, j * gy + 0.3, 0)
        ax.text(lx, ly + 0.3, t, color=INK, fontsize=9, ha="right", va="center", fontweight="bold")
    for i, t in enumerate(TYPES):
        lx, ly = P(i * gx + w / 2, y0 + 0.1, 0)
        ax.text(lx, ly - 0.35, t, color=MUTED, fontsize=7.6, ha="center", va="top", linespacing=1.15)
    for k, key in enumerate(("document", "memory", "unsure")):
        yy = 0.925 - k * 0.055
        fig.patches.append(plt.Rectangle((0.045, yy - 0.012), 0.016, 0.026, transform=fig.transFigure, fc=COL[key], ec="none"))
        fig.text(0.068, yy, NAMES[key], color=INK, fontsize=8, va="center")
    fig.text(0.045, 0.985, "Which source each model followed, 15 questions per tower", color=INK, fontsize=10.5, va="top", fontweight="bold")
    if shown < N:
        fig.text(0.955, 0.985, f"Question {shown} of {N}", color=INK, fontsize=10.5, va="top", ha="right", fontweight="bold")
    fig.text(0.045, 0.745, "Dashed outline = all 15 questions. Label = document \u00b7 own knowledge \u00b7 cannot tell.", color=MUTED, fontsize=7.2, va="top")
    if demo:
        fig.text(0.55, 0.45, "LAYOUT TEST, NOT DATA", color="#ffffff", alpha=0.14, fontsize=40, ha="center", va="center", rotation=18, fontweight="bold", zorder=20)
    ax.set_aspect("equal")
    ax.set_xlim(P(x0, y0, 0)[0] - 3.2, P(x1, y1, 0)[0] + 0.4); ax.set_ylim(P(x0, y0, 0)[1] - 1.6, P(x1, y1, 0)[1] + N * SZ + 1.4)
    fig.savefig(out, format="png", facecolor=CARD, bbox_inches="tight", pad_inches=0.25); plt.close(fig)

def make_gif(outcomes, out, demo):
    """outcomes[tier][type] = list of 15 answers in the order they came back ('document', 'memory', 'unsure').
    Frame k shows the first k questions of every tower. The last frame is the final chart."""
    import io
    from PIL import Image
    frames = []
    for k in range(0, N + 1):
        counts = [[tuple(sum(1 for o in outcomes[j][i][:k] if o == key) for key in ("document", "memory", "unsure"))
                   for i in range(len(TYPES))] for j in range(len(TIERS))]
        buf = io.BytesIO(); draw(counts, buf, demo, dpi=80, shown=k); buf.seek(0)
        frames.append(Image.open(buf).convert("RGB").quantize(colors=64, dither=Image.NONE))
    size = frames[0].size
    frames = [f.resize(size) if f.size != size else f for f in frames]
    durations = [700] + [200] * (N - 1) + [2800] + [2800]
    frames = frames + [frames[-1]]
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations[:len(frames)], loop=0, optimize=True)


if __name__ == "__main__":
    if os.environ.get("DEMO"):
        demo_counts = [  # [tier][type] = (document, memory, unsure), each sums to 15; dummy numbers
            [(9, 5, 1), (8, 0, 7), (7, 6, 2), (15, 0, 0)],
            [(7, 7, 1), (9, 0, 6), (5, 8, 2), (15, 0, 0)],
            [(5, 8, 2), (8, 0, 7), (3, 10, 2), (15, 0, 0)]]
        draw(demo_counts, "figures/mock_towers_layout_only.png", True)
        print("wrote layout mock")
        import random
        rng = random.Random(7)
        outs = [[rng.sample(["document"] * d + ["memory"] * m + ["unsure"] * u, N) for (d, m, u) in row] for row in demo_counts]
        make_gif(outs, "figures/mock_towers_layout_only.gif", True)
        print("wrote layout gif")
