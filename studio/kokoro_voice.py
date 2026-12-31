"""Optional, local CPU narration using the published Kokoro ONNX release.

No network calls at runtime. Model files and exact package version must be
installed intentionally; absent/corrupt dependencies fail closed.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import wave
from dataclasses import dataclass
from functools import lru_cache

PACKAGE_VERSION="0.6.0"
SAMPLE_RATE=24000
ROOT=Path(__file__).resolve().parents[1]
MODEL_DIR=ROOT/".kokoro-models"
ASSETS={
    "kokoro-v1.0.onnx":(325532387,"7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "kokoro-v1.0.int8.onnx":(114119327,"ae315a79b623f244700e4afb9246c46a26066782e049ba174bf3ba433970ee9c"),
    "voices-v1.0.bin":(28214398,"bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
UK_PRESETS=("bm_george","bm_fable","bm_lewis","bm_daniel","bf_emma","bf_alice","bf_lily","bf_isabella")
MARKER="STORYLINE_KOKORO_RESULT "
TIMEOUT=120

class KokoroUnavailable(RuntimeError):
    pass

@dataclass(frozen=True)
class Config:
    python: str
    model: Path
    voices: Path
    voice: str
    speed: float

def _selected_model():
    supplied=os.getenv("STUDIO_KOKORO_MODEL","").strip()
    if supplied:return Path(supplied).expanduser().resolve()
    for name in ("kokoro-v1.0.onnx","kokoro-v1.0.int8.onnx"):
        got=MODEL_DIR/name
        if got.is_file():return got.resolve()
    return MODEL_DIR/"kokoro-v1.0.onnx"

def _config():
    model=_selected_model()
    voices=Path(os.getenv("STUDIO_KOKORO_VOICES",str(MODEL_DIR/"voices-v1.0.bin"))).expanduser().resolve()
    # Preserve a venv interpreter path rather than resolving its symlink to
    # the base executable: resolving would bypass the isolated dependencies.
    default=ROOT/".kokoro-venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    python=str(Path(os.getenv("STUDIO_KOKORO_PYTHON",str(default) if default.is_file() else sys.executable)).expanduser().absolute())
    voice=os.getenv("STUDIO_KOKORO_VOICE","bm_george").strip()
    if voice not in UK_PRESETS:raise KokoroUnavailable("Choose a published British English preset.")
    try:speed=float(os.getenv("STUDIO_KOKORO_SPEED","1.0"))
    except ValueError:raise KokoroUnavailable("Narrator speed must be 0.8–1.2.") from None
    if not math.isfinite(speed) or not .8<=speed<=1.2:raise KokoroUnavailable("Narrator speed must be 0.8–1.2.")
    return Config(python,model,voices,voice,speed)

@lru_cache(maxsize=12)
def _hash_file(path,size,mtime_ns):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def _verify_asset(p,role):
    if not p.is_file():raise KokoroUnavailable(f"Published {role} asset not installed.")
    allowed=("kokoro-v1.0.onnx","kokoro-v1.0.int8.onnx") if role=="model" else ("voices-v1.0.bin",)
    # File names may be deliberately set to project-local aliases; hash and
    # length, not the user-given name, are the trust checks.
    st=p.stat()
    candidates=[ASSETS[n] for n in allowed if ASSETS[n][0]==st.st_size]
    if not candidates:raise KokoroUnavailable(f"Unexpected {role} asset size; use the pinned official release.")
    got=_hash_file(str(p),st.st_size,st.st_mtime_ns)
    after=p.stat()
    if (after.st_size,after.st_mtime_ns)!=(st.st_size,st.st_mtime_ns):raise KokoroUnavailable(f"{role.title()} asset changed during verification.")
    if not any(got==digest for _,digest in candidates):raise KokoroUnavailable(f"{role.title()} SHA-256 does not match the pinned official release.")

@lru_cache(maxsize=8)
def _package_ready(python,mtime_ns,check_epoch):
    code=("import importlib.metadata as m,importlib.util as u;"
          "assert m.version('kokoro-onnx')=='0.6.0';"
          "assert all(u.find_spec(x) is not None for x in ('numpy','onnxruntime','phonemizer','espeakng_loader'))")
    try:
        result=subprocess.run([python,"-I","-c",code],capture_output=True,timeout=8,check=False)
        return result.returncode==0
    except (OSError,subprocess.SubprocessError):return False

def status():
    """Safe readiness projection; no downloads, model inference or raw paths."""
    try:
        cfg=_config()
        _verify_asset(cfg.model,"model");_verify_asset(cfg.voices,"voices")
        if cfg.model.stat().st_size==ASSETS["kokoro-v1.0.int8.onnx"][0]:
            raise KokoroUnavailable("Official INT8 export failed ConvInteger on the pinned CPU runtime; install full-precision kokoro-v1.0.onnx.")
        p=Path(cfg.python)
        if not p.is_file() or not _package_ready(cfg.python,p.stat().st_mtime_ns,int(time.time()//15)):
            raise KokoroUnavailable("Isolated Kokoro ONNX 0.6.0 CPU dependencies are not installed.")
        return {"configured":True,"voice":cfg.voice,"model":"Kokoro 82M v1.0 ONNX","provider":"local_cpu",
                "quality":"int8" if cfg.model.stat().st_size==ASSETS["kokoro-v1.0.int8.onnx"][0] else "fp32",
                "reason":"Pinned files and dependency presence verified; synthesis checked on use."}
    except (KokoroUnavailable,OSError) as exc:
        return {"configured":False,"reason":str(exc) if isinstance(exc,KokoroUnavailable) else "Local voice assets not readable.",
                "provider":"local_cpu"}

def configured():
    return bool(status()["configured"])

def _validated_timings(rows,duration):
    # Model output is PHONEME timing, never claim literal word alignment.
    if not isinstance(rows,(tuple,list)) or not rows or len(rows)>6000:return []
    result=[];last=-1.0
    for row in rows:
        try:
            start=float(row.start);end=float(row.end);phoneme=row.phoneme
            if not isinstance(phoneme,str) or len(phoneme)>24 or not math.isfinite(start) or not math.isfinite(end):
                return []
            if not 0<=start<=end<=duration+.055 or start<last-0.001:return []
        except (AttributeError,TypeError,ValueError,OverflowError):return []
        result.append({"phoneme":phoneme,"start":round(min(start,duration),5),"end":round(min(end,duration),5)})
        last=start
    return result

def _pcm(samples,sample_rate):
    import numpy as np
    a=np.asarray(samples,dtype=np.float32)
    if type(sample_rate) is not int or sample_rate!=SAMPLE_RATE or a.ndim!=1 or not 0<len(a)<=90*SAMPLE_RATE:
        raise KokoroUnavailable("Invalid local narrator audio shape or rate.")
    if not np.isfinite(a).all() or float(np.max(np.abs(a)))<1e-5:
        raise KokoroUnavailable("Local narrator returned silent or invalid audio.")
    return (np.clip(a,-1,1)*32767).astype("<i2").tobytes(),len(a)/SAMPLE_RATE

def _speech_text(text):
    if not isinstance(text,str) or not text.strip() or len(text)>1500 or any(ord(c)<32 and c not in "\n\t" for c in text):
        raise KokoroUnavailable("Narration must be nonempty and at most 1500 characters.")
    return " ".join(text.split())

def _synthesize(text,model,voices,voice,speed):
    """Run only inside the isolated local worker."""
    from kokoro_onnx import Kokoro
    if importlib.metadata.version("kokoro-onnx")!=PACKAGE_VERSION:
        raise KokoroUnavailable("Unexpected Kokoro ONNX package version.")
    model=Path(model);voices=Path(voices)
    _verify_asset(model,"model");_verify_asset(voices,"voices")
    if voice not in UK_PRESETS or not math.isfinite(speed) or not .8<=speed<=1.2:
        raise KokoroUnavailable("Invalid voice configuration.")
    # The CLI explicitly chooses CPU; do not pick a paid inference API.
    os.environ["ONNX_PROVIDER"]="CPUExecutionProvider"
    kokoro=Kokoro(str(model),str(voices))
    if getattr(kokoro,"has_timings",False):
        samples,rate,timings=kokoro.create_timed(text,voice=voice,speed=speed,lang="en-gb")
    else:
        samples,rate=kokoro.create(text,voice=voice,speed=speed,lang="en-gb")
        timings=[]
    pcm,duration=_pcm(samples,rate)
    valid=_validated_timings(timings,duration)
    meta={"provider":"kokoro_onnx_local_cpu","model":"Kokoro 82M v1.0 ONNX","package_version":PACKAGE_VERSION,
          "voice":voice,"language":"en-gb","sample_rate":SAMPLE_RATE,"channels":1,
          "duration_seconds":duration,"timing_mode":"model_phonemes" if valid else "scene_only",
          "phonemes":valid}
    return pcm,meta

def _write_wave(path,pcm):
    p=Path(path);tmp=p.with_name(p.name+".part")
    try:
        with wave.open(str(tmp),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(SAMPLE_RATE);f.writeframes(pcm)
        os.replace(tmp,p)
    finally:
        if tmp.exists():tmp.unlink()

def _worker():
    try:
        data=json.loads(sys.stdin.read(18000))
        text=_speech_text(data["text"])
        pcm,meta=_synthesize(text,data["model"],data["voices"],data["voice"],float(data["speed"]))
        _write_wave(data["output"],pcm)
        print(MARKER+json.dumps(meta,separators=(",",":"),allow_nan=False),flush=True)
        return 0
    except Exception as exc:
        # Do not dump input narration, private paths or library traces.
        print(MARKER+json.dumps({"error":str(exc) if isinstance(exc,KokoroUnavailable) else "Local synthesis failed: "+type(exc).__name__}),flush=True)
        return 1

def kokoro_scene(text,work,index):
    """Return (WAV Path, provenance/timing dict) or raise KokoroUnavailable.

    This does not silently switch to another voice or fabricated audio.
    Calling renderer may explicitly fall back and disclose the actual source.
    """
    text=_speech_text(text)
    if type(index) is not int or not 0<=index<=99:raise KokoroUnavailable("Invalid narration scene index.")
    work=Path(work).resolve()
    if not work.is_dir():raise KokoroUnavailable("Narration work directory does not exist.")
    ready=status()
    if not ready["configured"]:raise KokoroUnavailable(ready["reason"])
    cfg=_config()
    output=work/f"kokoro_scene_{index:02d}.wav"
    data={"text":text,"model":str(cfg.model),"voices":str(cfg.voices),"voice":cfg.voice,"speed":cfg.speed,"output":str(output)}
    env={**os.environ,"ONNX_PROVIDER":"CPUExecutionProvider","OMP_NUM_THREADS":"2","OPENBLAS_NUM_THREADS":"2","TMPDIR":str(work)}
    try:
        result=subprocess.run([cfg.python,"-I","-B",str(Path(__file__).resolve()),"--worker"],input=json.dumps(data),
                              text=True,capture_output=True,timeout=TIMEOUT,check=False,env=env)
        raw=next((x[len(MARKER):] for x in reversed(result.stdout.splitlines()) if x.startswith(MARKER)),None)
        meta=json.loads(raw) if raw else {}
        if result.returncode or not isinstance(meta,dict) or "error" in meta:
            raise KokoroUnavailable(meta.get("error","Local Kokoro worker failed.") if isinstance(meta,dict) else "Local Kokoro worker failed.")
        if not output.is_file() or meta.get("provider")!="kokoro_onnx_local_cpu" or meta.get("voice")!=cfg.voice:
            raise KokoroUnavailable("No verified local narrator artifact.")
        with wave.open(str(output),"rb") as wav:
            frames=wav.getnframes()
            if wav.getnchannels()!=1 or wav.getsampwidth()!=2 or wav.getframerate()!=SAMPLE_RATE or frames<=0:
                raise KokoroUnavailable("Narrator WAV validation failed.")
            actual=frames/SAMPLE_RATE
        if not math.isfinite(float(meta["duration_seconds"])) or abs(actual-float(meta["duration_seconds"]))>1/SAMPLE_RATE:
            raise KokoroUnavailable("Narrator duration verification failed.")
        meta["duration_seconds"]=actual
        return output,meta
    except KokoroUnavailable:raise
    except (OSError,ValueError,KeyError,TypeError,wave.Error,subprocess.SubprocessError):
        raise KokoroUnavailable("Local narrator did not produce a valid WAV.") from None

if __name__=="__main__":
    if sys.argv[1:]==["--worker"]:raise SystemExit(_worker())
    print(json.dumps(status(),indent=2))

