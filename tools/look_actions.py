"""Draws two moments of every action in studio/acts.py, small, so each can be looked at. Run inside Blender by try_film.py."""
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "studio"), str(ROOT)]
OUT = ROOT / "data" / "worker" / "try" / "actions"
OUT.mkdir(parents=True, exist_ok=True)
import acts  # noqa: E402
import bpy  # noqa: E402
import poly_scene as ps  # noqa: E402
from poly_timing import derive_scene_performance  # noqa: E402

THINGS = {"feed": ("vending_machine", None, "crisps"), "follow": ("bin", "collar", None), "chase": ("bin", "collar", None), "bark": ("vending_machine", "collar", "mug"), "flood": ("fridge", "cry", None),
          "sneeze": ("toaster", "ill", None), "grow": ("mug", "sprout", None), "says": ("bin", "collar", None), "rain": ("toaster", "wet", None), "knock": ("parcel", "case", None), "sit": ("sandwich", "tie", None),
          "queue": ("fridge", "cry", None), "pay": ("car", "ticket", None), "slam": ("fridge", None, None), "hug": ("bus", "collar", None), "push": ("fridge", "ill", None)}
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for kind in only or acts.ACTS:
    begun = time.time()
    try:
        thing, sign, other = THINGS.get(kind, ("toaster", "cry", None))
        place = acts.PLACE.get(kind, "kitchen")
        spec = {"title": kind, "narration": "By Wednesday it will have six friends round.", "scene_type": "object", "props": [thing] + ([other] if other else []), "location": place, "place": place, "action": "react",
                "character": "auto", "lead": "professor", "who": "dame", "staging": kind, "shot": 1, "beat": 0, "frames": 40, "words": [["Wednesday", 4, 30]],
                "quote": "What have you been feeding him?" if kind == "says" else "Wednesday", **({"sign": sign} if sign else {})}
        spec["performance"] = derive_scene_performance(spec, b"\0\0" * 40000, sample_rate=24000, fps=24)
        shot = ps.setup(spec, 360, 640, 4, "1", 24, "1")
        for f in range(40):
            ps.pose_frame(shot, f, record_keys=True)
        for f in (12, 28):
            ps.pose_frame(shot, f)
            shot["scene"].render.filepath = str(OUT / f"{kind}-{f}.png")
            bpy.ops.render.render(write_still=True)
        print("ACTION", kind, round(time.time() - begun, 1), flush=True)
    except Exception:
        (OUT / f"{kind}.txt").write_text(traceback.format_exc(), encoding="utf8")
        print("ACTION FAILED", kind, flush=True)
