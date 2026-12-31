"""Films a sample story on this PC, start to finish, and writes down how long it took. Sends nothing to the site.
try_film.py [full]   draft size unless you say full"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["PATH"] = os.pathsep.join([*json.loads((ROOT / "worker-config.json").read_text(encoding="utf-8-sig")).get("path", []), os.environ.get("PATH", "")])
OUT = ROOT / "data" / "worker" / "try"
LINES = ("Mr Gravy reckons, if you share your crisps with a vending machine and it follows you home, you've only got yourself to blame.",
         "Don't shout at it. It'll only bark at the kettle all night.",
         "Instead, put it on a lead and walk it round the block, twice if it's raining.",
         "Take it to the vet. She'll say, 'What the bloody hell have you been feeding him?'",
         "By Wednesday it'll be chasing the postman, and there'll be nine more of them outside.",
         "It sleeps on your bed now, so take the floor, and next time eat your own crisps.")


def main():
    from studio import chains
    from studio.render_job import render_story
    os.environ.setdefault("STORYLINE_CREWS", "3")
    full = "full" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    scenes = [{"character": "auto", **s, "lead": "professor"} for s in chains.scenes("a stray dog", "vending_machine", list(LINES), "you share your crisps with a vending machine and it follows you home")]
    scenes[0]["opener"] = "Mr Gravy reckons,"
    begun = time.time()
    log = {"full": full, "crews": os.environ["STORYLINE_CREWS"]}
    try:
        video, meta = render_story({"title": "Try", "narration": " ".join(LINES), "scenes": scenes}, OUT / f"film-{int(begun)}", preview=not full, voice_provider="kokoro", checkpoint_root=OUT / "checkpoints", style_profile="low_poly")
        log.update(video=str(video), info=meta["media"])
    except Exception as exc:
        import traceback
        log["error"] = traceback.format_exc()[-3000:]
    log["seconds"] = round(time.time() - begun)
    (OUT / "result.json").write_text(json.dumps(log, indent=1, default=str), encoding="utf8")
    print(json.dumps(log, indent=1, default=str)[:1500])



def actions():
    import shutil
    import subprocess
    done = subprocess.run([shutil.which("blender"), "-b", "--disable-autoexec", "--factory-startup", "--python", str(ROOT / "tools" / "look_actions.py"), "--", *[a for a in sys.argv[1:] if a not in ("actions", "full")]],
                          capture_output=True, text=True, errors="replace")
    (OUT / "actions.log").write_text(done.stdout[-20000:] + done.stderr[-4000:], encoding="utf8")


OUT.mkdir(parents=True, exist_ok=True)
if "actions" in sys.argv:
    actions()
else:
    main()
