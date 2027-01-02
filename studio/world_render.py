"""Free-only, exact-frame 3D world renderer. Never falls back to fake timing."""
from __future__ import annotations

import copy
import hashlib
import time
from contextlib import contextmanager
import importlib.util
import json
import math
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "video-maker"
CAST_DIR = ROOT / "game-ui" / "src" / "cast-glb"
SHARED_STUDIO = ROOT / "game-ui" / "src" / "factory-world.glb"
CAST = {
    "ears": ("big-ears", "adult"),
    "ginger": ("ginger-man", "tall"),
    "wide": ("wide-head", "kid"),
    "pine": ("pineapple-man", "adult"),
    "grandad": ("tiny-grandad", "kid"),
}

def use_packaged_node():
    """Put the free packaged Node.js on PATH when the PC has none installed."""
    if shutil.which("node"):
        return
    spec = importlib.util.find_spec("nodejs_wheel")
    if not spec or not spec.origin:
        return
    folder = Path(spec.origin).parent
    if os.name != "nt":
        folder = folder / "bin"
    os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", ""), str(folder)])

def browser_path():
    def usable(path):
        if not path or not Path(path).is_file(): return False
        try:
            return subprocess.run([str(path),"--version"],timeout=5,capture_output=True).returncode==0
        except (OSError,subprocess.SubprocessError):
            return False
    configured = os.environ.get("STORYLINE_CHROMIUM")
    if configured:
        return configured if usable(configured) else None
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        path = shutil.which(name)
        if usable(path): return path
    default_cache = (Path(os.environ.get("LOCALAPPDATA",str(Path.home()/"AppData/Local")))/"ms-playwright"
                     if os.name=="nt" else Path.home()/"Library/Caches/ms-playwright"
                     if sys.platform=="darwin" else Path.home()/".cache/ms-playwright")
    config_cache=os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    cache = KIT/"node_modules/playwright-core/.local-browsers" if config_cache=="0" else Path(config_cache or default_cache)
    for pattern in ("chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell",
                    "chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe",
                    "chromium_headless_shell-*/chrome-headless-shell-mac*/chrome-headless-shell"):
        for path in sorted(cache.glob(pattern),reverse=True):
            if usable(path): return str(path)
    try:
        result = subprocess.run(["node", "-e", "console.log(require('playwright').chromium.executablePath())"], cwd=KIT, timeout=5, check=True, capture_output=True, text=True)
        path = result.stdout.strip()
        return path if usable(path) else None
    except (OSError, subprocess.SubprocessError):
        return None

def available():
    use_packaged_node()
    return bool(
        all(shutil.which(x) for x in ("node", "ffmpeg", "ffprobe"))
        and all(importlib.util.find_spec(x) for x in ("edge_tts", "numpy", "scipy"))
        and (KIT / "node_modules/playwright/package.json").is_file()
        and (KIT / "node_modules/three/package.json").is_file()
        and (KIT / "tools/render.mjs").is_file()
        and all((CAST_DIR / (model + ".glb")).is_file() for model, _ in CAST.values())
        and browser_path()
    )

def normalized_plan(plan):
    p = copy.deepcopy(plan)
    if not isinstance(p, dict) or not isinstance(p.get("lines"), list) or not p["lines"]:
        raise ValueError("World Story requires authored lines and shots.")
    if not isinstance(p.get("places"), dict) or not p["places"]:
        raise ValueError("World Story requires authored places.")
    if any(not isinstance(l,dict) or not isinstance(l.get("say"),str) or not l["say"].strip() or not l.get("shots") for l in p["lines"]):
        raise ValueError("Every line needs narration and at least one shot.")
    if any(not isinstance(l.get("pause",0.15),(int,float)) or not 0<=l.get("pause",0.15)<=2 for l in p["lines"]):
        raise ValueError("Pause outside supported range.")
    if p.get("narrator","narrator") not in {*CAST, "narrator"}:
        raise ValueError("Unknown narrator.")
    from studio.world_story import cast_plan
    p["cast"] = cast_plan(p.get("cast"))
    for line in p["lines"]:
        line.pop("chorus", None)
    p["music"] = "none"
    p["voice"] = {"provider": "free", "free": "en-GB-RyanNeural", "rate": "-3%", "pause": 0.15}
    return p

def _paused(pause):
    if pause is not None and Path(pause).exists():
        raise RuntimeError("World Story render paused")

class StageError(RuntimeError):
    def __init__(self,stage,returncode,log):
        self.stage,self.returncode=stage,returncode
        super().__init__(f"World Story {stage} failed: "+log)


def widen_camera(story, issues, receipt):
    """Only widen camera frames for fixable geometry QA; never edit story content."""
    flat=[shot for line in story["lines"] for shot in line["shots"]]
    by_index={q["i"]:q for q in receipt.get("shots",[]) if isinstance(q,dict) and "i" in q}
    selected=set()
    for issue in issues:
        kind=str(issue.get("kind",""))
        if not (kind.startswith(("face low in frame","face out of frame","top of head cut","only "))):
            continue
        row=by_index.get(issue.get("shot"),{})
        idx=row.get("source")
        if type(idx) is int and 0<=idx<len(flat) and row.get("cam") not in ("insert","sign","top","aerial"):
            selected.add(idx)
    changes=[]
    for idx in sorted(selected):
        shot=flat[idx]; old=shot.get("frame",1.0)
        if not isinstance(old,(int,float)) or not math.isfinite(old) or not .65<=old<=1.65:continue
        new=min(1.65,round(old+.35,3))
        if new>old:
            shot["frame"]=new
            changes.append({"source":idx,"from":old,"to":new})
    return changes


def _run(cmd, env, pause, progress=None, stage="render", timeout=3600):
    _paused(pause)
    proc = subprocess.Popen(cmd, cwd=KIT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1, start_new_session=os.name != "nt")
    records = queue.Queue()
    def consume():
        assert proc.stdout is not None
        for line in proc.stdout:
            records.put(line.rstrip())
        records.put(None)
    reader=threading.Thread(target=consume,daemon=True)
    reader.start()
    import time
    deadline=time.monotonic()+timeout
    log=[]
    try:
        while True:
            _paused(pause)
            if time.monotonic()>=deadline:
                raise RuntimeError(f"World Story {stage} timed out")
            try:
                line=records.get(timeout=.2)
            except queue.Empty:
                continue
            if line is None:
                break
            log.append(line)
            if progress and (line.startswith("FRAME ") or line.startswith("RESUME ")):
                _,done,total=line.split()
                progress(stage,int(done),int(total),None)
        if proc.wait(timeout=5) != 0:
            raise StageError(stage,proc.returncode,"\n".join(log[-15:]))
        return "\n".join(log)
    finally:
        if proc.poll() is None:
            if os.name=="nt":
                subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],capture_output=True)
                if proc.poll() is None:proc.kill()
            else:
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        reader.join(timeout=2)
        if proc.stdout is not None:proc.stdout.close()

@contextmanager
def checkpoint_dir(base,story,preview):
    fingerprint=hashlib.sha256(json.dumps({"story":story,"preview":preview},sort_keys=True,allow_nan=False).encode()).hexdigest()[:20]
    work=Path(base)/(".world-work-"+fingerprint)
    work.mkdir(parents=True,exist_ok=True)
    clock=time.monotonic()
    try:yield work
    except BaseException:
        marker=work/"elapsed.json"
        try:previous=float(json.loads(marker.read_text()).get("seconds",0))
        except (ValueError,OSError,TypeError):previous=0.
        marker.write_text(json.dumps({"seconds":max(0,previous)+max(0,time.monotonic()-clock)}))
        raise  # retain approved attempt's valid cache for pause/retry
    else:shutil.rmtree(work,ignore_errors=True)  # only our own completed generated cache

def render_world(plan: dict, path: Path, *, preview: bool, progress=None, pause=None):
    """Return only a complete, decoded, mastered file and evidence receipt."""
    if not available():
        raise RuntimeError("World Story renderer dependencies, browser or exact cast unavailable")
    story=normalized_plan(plan)
    from studio.world_story import shared_set
    if shared_set(story) and not SHARED_STUDIO.is_file():
        raise RuntimeError("Shared walkable studio model missing; install the updated worker assets.")
    started=time.monotonic()
    path=Path(path).resolve()
    if path.is_dir() or path.suffix.lower()!=".mp4": path=path/"episode.mp4"
    path.parent.mkdir(parents=True,exist_ok=True)
    env={**os.environ,"STORYLINE_CHROMIUM":browser_path(),"STORYLINE_PYTHON":sys.executable}
    def step(stage, done=0,total=1,picture_path=None):
        if progress: progress(stage,done,total,picture_path)
    with checkpoint_dir(path.parent,story,preview) as tmp:
        try:prior_seconds=float(json.loads((tmp/"elapsed.json").read_text()).get("seconds",0))
        except (ValueError,OSError,TypeError):prior_seconds=0.
        (tmp/"story.json").write_text(json.dumps(story,allow_nan=False),encoding="utf-8")
        def relay(stage,done,total,picture=None):
            if stage=="picture" and done>0:
                frame=tmp/"out"/".frames"/f"f_{done-1:05d}.jpg"
                picture=frame if frame.is_file() else None
            step(stage,done,total,picture)
        run=lambda args,stage,timeout=3600: _run(args,env,pause,relay if progress else None,stage,timeout)
        step("check")
        run(["node","tools/check.mjs",str(tmp)],"check",30)
        step("voice")
        run(["node","tools/voice.mjs",str(tmp)],"voice",600)
        voice=json.loads((tmp/"voice/words.json").read_text())
        if voice.get("provider")!="free" or not voice.get("words") or not 0<float(voice["duration"])<=180:
            raise RuntimeError("Actual free narration and word boundaries required")
        # QA may recover at most twice by widening authored camera frames.
        # A picture is not rendered until the unchanged timeline passes QA.
        adjustments=[]; original_timeline=None
        for attempt in range(3):
            step("contact-sheet",attempt,3)
            run(["node","tools/render.mjs",str(tmp),"sheet"],"contact-sheet",600)
            sheet=tmp/"out/sheet.jpg"
            if not sheet.is_file() or not sheet.stat().st_size:
                raise RuntimeError("Contact sheet missing")
            step("contact-sheet",attempt+1,3,sheet)
            step("qa",attempt,3)
            qa_path=tmp/"out/qa.json";qa_path.unlink(missing_ok=True)
            try:
                run(["node","tools/render.mjs",str(tmp),"qa","--res=270"],"qa",1800)
            except StageError as error:
                if error.returncode!=2 or not qa_path.is_file():raise
            qa=json.loads(qa_path.read_text())
            receipt=json.loads((tmp/"out/plan.json").read_text())
            timeline=(receipt.get("duration"),receipt.get("shots"))
            if original_timeline is None:original_timeline=timeline
            elif timeline!=original_timeline:raise RuntimeError("Camera recovery changed approved timeline")
            if not qa:break
            edits=widen_camera(story,qa,receipt) if attempt<2 else []
            if not edits:raise RuntimeError(f"World Story QA failed: {len(qa)} framing issues")
            adjustments.extend({"attempt":attempt+1,**e} for e in edits)
            (tmp/"story.json").write_text(json.dumps(story,allow_nan=False),encoding="utf-8")
        step("qa",attempt+1,3)
        duration=float(receipt["duration"])
        fps=30
        frame_count=math.ceil(duration*fps)
        width=360 if preview else 1080
        step("picture",0,frame_count)
        run(["node","tools/render.mjs",str(tmp),"video",f"--res={width}",f"--fps={fps}","--workers=1"],"picture")
        step("master")
        output=tmp/"final.mp4"
        # The engine emits only explicit, in-shot action bonks. The mixer
        # enforces this at the audio boundary and never includes music.
        picture_receipt=json.loads((tmp/"out/plan.json").read_text())
        if picture_receipt.get("duration")!=receipt.get("duration") or picture_receipt.get("shots")!=receipt.get("shots"):
            raise RuntimeError("Render plan changed after QA")
        run([sys.executable,"tools/mix.py",str(tmp)],"mix",120)
        report=run([sys.executable,"tools/master_dialogue.py",str(tmp/"out/picture.mp4"),str(tmp/"out/mix.wav"),str(output)],"master",600)
        loudness=json.loads(report.splitlines()[-1])
        probe=subprocess.run(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",str(output)],
                             check=True,capture_output=True,text=True,timeout=120)
        streams=json.loads(probe.stdout)["streams"]
        video=next((s for s in streams if s.get("codec_type")=="video"),{})
        if (video.get("width"),video.get("height"),int(video.get("nb_read_frames",0)))!=(width,width*16//9,frame_count):
            raise RuntimeError("Final decode disagrees with exact frame/resolution contract")
        if not any(s.get("codec_type")=="audio" for s in streams):
            raise RuntimeError("Final output missing narration")
        _paused(pause)
        from studio.reference import ffprobe
        meta={"media":ffprobe(output),"quality":"preview" if preview else "full","voice_provider":"world_edge",
              "renderer":{"name":"world-story","version":3,"render_elapsed_seconds":round(max(0,prior_seconds)+time.monotonic()-started,2),"frame_count":frame_count,"fps":fps,
                          "shots":len(picture_receipt["shots"]),
                          "shot_timing":[{"idx":q["i"],"source":q.get("source",q["i"]),"line":q["line"],"start":q["start"],"end":q["end"]}
                                         for q in picture_receipt["shots"][:60]],
                          "action_sound_cues":picture_receipt.get("cues",[])[:60],"qa":{"status":"passed","issues":0,"sampling_seconds":.1,"attempts":attempt+1,"camera_adjustments":adjustments},
                          "voice":{"provider":"edge","word_boundaries":len(voice["words"]),"timing":"provider-aligned"},
                          "loudness":loudness,"music":False,"cut_sounds":False,"cast":list(CAST)}}
        meta["renderer"]["wardrobe"]={k:v.get("outfit",0) for k,v in story["cast"].items()}
        if shared_set(story):meta["renderer"]["shared_studio_sha256"]=hashlib.sha256(SHARED_STUDIO.read_bytes()).hexdigest()
        output.replace(path)
        step("complete",1,1,None)
        return path,meta
