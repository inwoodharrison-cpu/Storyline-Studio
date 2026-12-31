"""Try real notes on a sample script with the writer on this PC. Changes nothing on the site."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.ollama_edit import model, revise

LINES = ("What to do if your fridge has grown legs and left.", "Don't chase it, a fridge can smell panic.", "Don't put up posters or strangers bring three fridges.",
         "Instead, leave the back door open tonight.", "It'll be home by midnight with two smaller fridges.", "Buy more milk and never ask the fridge about it.")
SCENES = [{"title": f"Line {i}", "narration": n, "location": "kitchen", "props": ["fridge"], "staging": s} for i, (n, s) in enumerate(zip(LINES, ("hold", "carry", "crowd", "legs", "swarm", "giant")))]
NOTES = [(1, "film this one from above"), (2, "make the other person the woman with the big ginger hair"), (4, "make this line funnier"), (5, "the ending doesn't make sense, say something else"), (3, "shorter"),
         (4, "this should happen in the street"), (0, "too far away, get right up close to his face")]
out = [f"Model {model()}"]
for number, text in NOTES:
    _, new = revise("The fridge left", SCENES, [{"scene": number, "text": text}])
    changed = {k: v for k, v in new[number].items() if v != SCENES[number].get(k)}
    others = all(new[i] == SCENES[i] for i in range(6) if i != number)
    out.append(f"{text} -> {changed} | other lines untouched: {others}")
    print(out[-1], flush=True)
(ROOT / "data" / "worker" / "editor-check.log").write_text("\n".join(out), encoding="utf8")
