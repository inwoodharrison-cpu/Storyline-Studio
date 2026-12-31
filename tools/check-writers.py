"""Let the writers' room on this PC write a few scripts to a log. Sends nothing to the site.  check-writers.py [how many]"""
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio import ideas
from studio.ollama_edit import ask

LOG = ROOT / "data" / "worker" / "writers-check.log"
LOG.write_text("", encoding="utf8")


def note(text):
    print(text, flush=True)
    with LOG.open("a", encoding="utf8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {text}\n")


ideas.note = note
used = []
for n in range(int(sys.argv[1]) if len(sys.argv) > 1 else 5):
    note(f"=== {n + 1}")
    try:
        idea = ideas.best_idea(ask, used, rng=random.Random(time.time()))
        if idea:
            title, scenes = ideas.write(ask, idea)
            used.append(title)
            note("FINAL " + title + "\n" + "\n".join(f"   {s['staging']:8} {s['location']:8} {s['view']:6} {s['who']:9} {s['narration']}" for s in scenes))
    except Exception as exc:
        note(f"FAILED {exc}")
note("DONE")
