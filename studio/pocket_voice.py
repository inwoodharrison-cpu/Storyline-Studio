"""Optional free Kyutai Pocket TTS. Local CPU; exact pinned weights and donated presets.

No website, remote inference, arbitrary voice paths or cloned references. Local
model config deliberately names only files on disk; no HF token is required.
"""
from __future__ import annotations
import array
import hashlib
import math
import os
import platform
from pathlib import Path
import subprocess
import tempfile
import wave
from functools import lru_cache

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_MODEL_DIR=ROOT/"data/rig-research/local-pocket"
LINUX_BINARY=ROOT/"data/rig-research/pocket-tts-4.0.1-x86_64-unknown-linux-gnu/pocket-tts"
WINDOWS_BINARY=ROOT/"data/rig-research/pocket-tts-4.0.1-x86_64-pc-windows-msvc-v2/pocket-tts.exe"
VERSION="4.0.1"
PROVIDER="pocket_tts_local_cpu"
RATE=24000
ASSETS={
 "english.yaml":"c530fffe0143668283c09dc61f1941d43779d892ae5072f13c16bab3403c02fb",
 "model.safetensors":"4c56cbd171c63e8a26ea61f5d48b8a0cd8f3c51f4652c0ab9a19bfcced8c931d",
 "tokenizer.json":"f498428e1eafee50492f7be13dc9bfafcfc12e508cd0eb1b01c92ecd5d8c6687",
 "marius.safetensors":"05621a1fa88bfe110063dd6fd206d0262891e374a36a04edc309317e961f14c9",
 "javert.safetensors":"2bfe465c053195e9650cbdee889de3c941971ced3f2c69f71ad3e91cde202948",
}
BINARY_SHA256="4a07a79017aed0dfe33249e1d0792c034c83f967b57e4646557dd2cea8275e4c"
WINDOWS_BINARY_SHA256="76f7ce5a9721bcabb9301f72df861e25afc1aadf40cb205cbe123082350279e3"

def _platform_binary():
    system=platform.system()
    if platform.machine().lower() not in ("amd64","x86_64","x64"):
        raise PocketUnavailable("Pinned Pocket TTS requires an x86_64 Windows or Linux host.")
    if system=="Windows":return WINDOWS_BINARY,WINDOWS_BINARY_SHA256,"Windows x86_64-v2"
    if system=="Linux":return LINUX_BINARY,BINARY_SHA256,"Linux x86_64"
    raise PocketUnavailable("Pinned Pocket TTS requires an x86_64 Windows or Linux host.")
VOICES={
 "marius":{"source":"https://huggingface.co/kyutai/tts-voices/blob/main/voice-donations/Selfie.wav","license":"CC0"},
 "javert":{"source":"https://huggingface.co/kyutai/tts-voices/blob/main/voice-donations/Butter.wav","license":"CC0"},
}
ATTRIBUTION="Synthetic narration using Kyutai Pocket TTS English (CC BY 4.0); donated stock voice (CC0). https://huggingface.co/kyutai/pocket-tts-without-voice-cloning"
class PocketUnavailable(RuntimeError):pass

@lru_cache(maxsize=32)
def _sha(path,size,mtime,ctime):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for data in iter(lambda:f.read(1024*1024),b""):h.update(data)
    return h.hexdigest()

def _verify(p,digest,role):
    if not p.is_file():raise PocketUnavailable(f"Pinned Pocket TTS {role} is missing. See docs/pocket-voice.md.")
    st=p.stat()
    actual=_sha(str(p),st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    after=p.stat()
    if (st.st_size,st.st_mtime_ns,st.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns) or actual!=digest:
        raise PocketUnavailable(f"Pocket TTS {role} hash mismatch. Restore the pinned official files.")

def _config(voice=None):
    voice=voice if voice is not None else os.getenv("STUDIO_POCKET_VOICE","marius")
    if voice not in VOICES:raise PocketUnavailable("Only donated Marius and Javert stock voices are allowed.")
    models=Path(os.getenv("STUDIO_POCKET_MODELS",str(DEFAULT_MODEL_DIR))).expanduser().resolve()
    default_binary,_,_=_platform_binary()
    binary=Path(os.getenv("STUDIO_POCKET_BINARY",str(default_binary))).expanduser().resolve()
    return binary,models,voice

def _ready(voice=None):
    binary,models,voice=_config(voice)
    _,digest,_=_platform_binary()
    _verify(binary,digest,"binary")
    if not os.access(binary,os.X_OK):raise PocketUnavailable("Pocket TTS binary is not executable.")
    for name in ("english.yaml","model.safetensors","tokenizer.json",voice+".safetensors"):
        _verify(models/name,ASSETS[name],name)
    return binary,models,voice

def status():
    try:
        _,_,voice=_ready()
        _,_,host=_platform_binary()
        return {"configured":True,"provider":PROVIDER,"voice":voice,"voices":list(VOICES),"model":"Kyutai Pocket TTS English 2026-10, no-cloning weights","license":"CC BY 4.0","voice_license":VOICES[voice]["license"],"attribution":ATTRIBUTION,"platform":host,"reason":f"Pinned local {host} CPU engine and model files verified; synthesis checked on use."}
    except (OSError,PocketUnavailable) as e:
        return {"configured":False,"provider":PROVIDER,"voices":list(VOICES),"reason":str(e) if isinstance(e,PocketUnavailable) else "Local Pocket TTS files are unreadable."}

def configured():return bool(status()["configured"])

def _speech_text(text):
    if not isinstance(text,str) or not text.strip() or len(text)>1500 or any(ord(c)<32 and c not in "\n\t" for c in text):
        raise PocketUnavailable("Narration must be nonempty and at most 1500 characters.")
    return " ".join(text.split())

def _normalise(source,dest):
    # Pinned engine outputs 24 kHz mono signed PCM. Reject invalid/silent files,
    # level-match using true peak cap (no tempo/pitch manipulation).
    try:
        with wave.open(str(source),"rb") as w:
            n=w.getnframes()
            if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())!=(1,2,RATE,"NONE") or not RATE//10<=n<=RATE*90:
                raise PocketUnavailable("Unexpected Pocket TTS WAV format or duration.")
            data=w.readframes(n)
    except (wave.Error,EOFError,OSError) as e:raise PocketUnavailable("Invalid Pocket TTS WAV.") from e
    if len(data)!=n*2:raise PocketUnavailable("Truncated Pocket TTS WAV.")
    pcm=array.array("h");pcm.frombytes(data)
    import sys
    if sys.byteorder!="little":pcm.byteswap()
    peak=max(abs(x) for x in pcm)
    if peak<100:raise PocketUnavailable("Pocket TTS produced silent or invalid speech.")
    # Use active samples for consistent narration loudness without boosting silence.
    active=[x for x in pcm if abs(x)>=max(100,peak*.025)]
    rms=math.sqrt(sum(x*x for x in active)/len(active))
    gain=min(10.0,32767*10**(-19/20)/rms,32767*10**(-1.2/20)/peak)
    out=array.array("h",(round(x*gain) for x in pcm))
    if sys.byteorder!="little":out.byteswap()
    with wave.open(str(dest),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(out.tobytes())
    return n/RATE

def pocket_scene(text,work,index,voice=None):
    """Produce a verified local WAV and honest scene-only timing provenance."""
    text=_speech_text(text)
    if type(index) is not int or not 0<=index<=99:raise PocketUnavailable("Invalid narration scene index.")
    work=Path(work).resolve()
    if not work.is_dir():raise PocketUnavailable("Narration work directory does not exist.")
    binary,models,voice=_ready(voice)
    result_path=work/f"pocket_scene_{index:02d}.wav"
    with tempfile.TemporaryDirectory(prefix="pocket-",dir=work) as scratch:
        scratch=Path(scratch)
        raw=scratch/"raw.wav";norm=scratch/"normalised.wav"
        # No inherited token or cloud endpoint. Config and voice are exact local assets.
        env={"PATH":os.defpath,"HOME":str(scratch),"HF_HOME":str(scratch/"hf"),"HF_HUB_OFFLINE":"1","HF_HUB_DISABLE_TELEMETRY":"1","OMP_NUM_THREADS":"2","OPENBLAS_NUM_THREADS":"2","TMPDIR":str(scratch)}
        if os.name=="nt":
            # Python CreateProcess and the Rust executable require a valid
            # SystemRoot on Windows. Keep only OS locations, not credentials.
            win=os.environ.get("SystemRoot") or os.environ.get("WINDIR")
            if not win:raise PocketUnavailable("Windows SystemRoot is missing.")
            env.update({"SystemRoot":win,"WINDIR":win,"PATH":str(Path(win)/"System32"),"TEMP":str(scratch),"TMP":str(scratch),"USERPROFILE":str(scratch)})
        cmd=[str(binary),"generate","--config",str(models/"english.yaml"),"--voice",str(models/(voice+".safetensors")),"--text",text,"--output-path",str(raw),"--device","cpu","--quiet"]
        try:
            proc=subprocess.run(cmd,cwd=models,env=env,timeout=120,capture_output=True,check=False)
        except (OSError,subprocess.TimeoutExpired) as e:
            raise PocketUnavailable("Local Pocket TTS synthesis could not complete.") from e
        if proc.returncode or not raw.is_file():raise PocketUnavailable("Local Pocket TTS synthesis failed. No paid or remote fallback was attempted.")
        duration=_normalise(raw,norm)
        os.replace(norm,result_path)
    return result_path,{"provider":PROVIDER,"model":"Kyutai Pocket TTS English 2026-10","version":VERSION,"voice":voice,"voice_source":VOICES[voice]["source"],"voice_license":"CC0","model_license":"CC BY 4.0","attribution":ATTRIBUTION,"duration_seconds":duration,"sample_rate":RATE,"channels":1,"timing_mode":"scene_only"}
