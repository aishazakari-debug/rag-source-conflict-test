"""Stages a public copy next to this folder, without private key file lookups, drafts, backups or helper files that talk to a paid account.

    python3 prepare_public_release.py
Refuses to overwrite an existing folder. The Anthropic key lookup in run.py is replaced by the ANTHROPIC_API_KEY environment variable only.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT.parent / "rag-source-conflict-test-public"
FILES = ["DESIGN.md", "run.py", "make_cases.py", "make_swap.py", "facts.py", "analyze.py", "analyze_all.py", "make_towers.py", "make_figures.py",
         "make_figures_all.py", "score_open.py", "own_test_example.py", "prepare_public_release.py"]
FIGURES = ["fig1_towers.png", "fig1_towers.gif", "fig2_tier_ladder.png", "fig3_position_or_wording.png", "fig4_towers_open.png"]

def main():
    if DEST.exists():
        raise SystemExit(f"Refusing to overwrite {DEST}")
    DEST.mkdir()
    for f in FILES:
        shutil.copy2(ROOT / f, DEST / f)
    shutil.copytree(ROOT / "data", DEST / "data")
    shutil.copytree(ROOT / "results", DEST / "results", ignore=shutil.ignore_patterns("__pycache__"))
    (DEST / "figures").mkdir()
    for f in FIGURES:
        shutil.copy2(ROOT / "figures" / f, DEST / "figures" / f)
    (DEST / "pod").mkdir()
    shutil.copy2(ROOT / "pod" / "run_on_pod.py", DEST / "pod" / "run_on_pod.py")
    # Anthropic key: environment only
    p = DEST / "run.py"; s = p.read_text()
    a = s.index("def key():"); b = s.index("class Ledger")
    s = s[:a] + '''def key():
    k = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    sys.exit("Set ANTHROPIC_API_KEY in your environment first")

''' + s[b:]
    s = s.replace("The key is read from ANTHROPIC_API_KEY (or the local secrets file in the private copy) and is never printed.", "The key is read from ANTHROPIC_API_KEY and is never printed.")
    p.write_text(s)
    # the design note was a working log; say so at the top
    p = DEST / "DESIGN.md"; s = p.read_text()
    first, rest = s.split("\n", 1)
    p.write_text("# Design note: when RAG sources disagree, which one does the model follow?\n\nStatus: the study was run and analysed. This note is the working log, in date order. The rules for each prediction were written before the run that tests them.\n" + rest.split("\n", 1)[1] if rest.startswith("\n") is False else s)
    (DEST / ".gitignore").write_text(".env*\n__pycache__/\nlocal-secrets/\n")
    (DEST / "requirements.txt").write_text("anthropic\nmatplotlib\npillow\n")
    print("staged", DEST)

if __name__ == "__main__":
    main()
