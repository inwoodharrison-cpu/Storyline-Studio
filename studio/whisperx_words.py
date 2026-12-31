"""Local English WhisperX word alignment for Studio's *original known scripts*.

Uses WhisperX's phoneme/CTC alignment only: no ASR rewrite, speaker ID, paid APIs
or remote inference. Missing files or deficient alignment return an explicit
estimated-caption fallback. The existing renderer supplies estimated timings
only when this module returns no aligned words.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
import wave
from functools import lru_cache

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_MODELS=ROOT/"data/whisperx-models"
WAV2VEC="wav2vec2_fairseq_base_ls960_asr_ls960.pth"
VERSION="3.8.6"
PROVIDER="whisperx_wav2vec2_forced_alignment"
MODEL_PINS={
  "torch/"+WAV2VEC:"488fd4f16de84438ffc945334278c1b9fb9b7159a806c1080b16111a958c945d",
  "nltk/tokenizers/punkt_tab/english/collocations.tab":"8e2da1225e4dd2cc9dba261ee231ccb134859e21b46006e7f472c5ee269af0cf",
  "nltk/tokenizers/punkt_tab/english/sent_starters.txt":"f3f8535483e1dba487241b764945168123bca3209a9645e59acd1225dc76edac",
  "nltk/tokenizers/punkt_tab/english/abbrev_types.txt":"92a3e070f43d9b4c5534758ca40ad7343b04e7e29bfe0c2eb658a39445a4f779",
  "nltk/tokenizers/punkt_tab/english/ortho_context.tab":"4bbcca25ed3d3f06c02402abf8419b9f033b8adc06e7b482eca4e45f81a5dc4c",
}
MARKER="STORYLINE_WHISPERX_JSON "
class WhisperXUnavailable(RuntimeError):pass

def _paths():
    default=ROOT/".whisperx-venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    # Keep the venv launcher path; resolving its symlink would bypass the venv.
    python=str(Path(os.getenv("STUDIO_WHISPERX_PYTHON",str(default))).expanduser().absolute())
    models=Path(os.getenv("STUDIO_WHISPERX_MODELS",str(DEFAULT_MODELS))).expanduser().resolve()
    return python,models

@lru_cache(maxsize=24)
def _digest(src,size,mtime,ctime):
    h=hashlib.sha256()
    with open(src,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def _verify(models):
    for name,pin in MODEL_PINS.items():
        p=models/name
        if not p.is_file():raise WhisperXUnavailable("Local WhisperX alignment assets are not installed.")
        st=p.stat()
        actual=_digest(str(p),st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        if actual!=pin or p.stat().st_mtime_ns!=st.st_mtime_ns:
            raise WhisperXUnavailable("Local WhisperX asset hash mismatch.")

@lru_cache(maxsize=8)
def _packages_present(python,mtime):
    code="import importlib.metadata as m; assert m.version('whisperx')=='3.8.6'; assert m.version('torch').startswith('2.8.0'); assert m.version('torchaudio').startswith('2.8.0')"
    try:return subprocess.run([python,"-I","-B","-c",code],capture_output=True,timeout=8).returncode==0
    except (OSError,subprocess.SubprocessError):return False

def status():
    """Credential-free readiness; real alignment checked on use."""
    try:
        python,models=_paths()
        _verify(models)
        p=Path(python)
        if not p.is_file() or not _packages_present(python,p.stat().st_mtime_ns):
            raise WhisperXUnavailable("Pinned CPU WhisperX environment not installed.")
        return {"configured":True,"provider":PROVIDER,"model":"WAV2VEC2_ASR_BASE_960H","version":VERSION,"language":"en","reason":"Pinned local alignment assets verified; results checked on use."}
    except (OSError,WhisperXUnavailable) as e:
        return {"configured":False,"provider":PROVIDER,"reason":str(e) if isinstance(e,WhisperXUnavailable) else "Local WhisperX assets are unreadable."}

def _clean(text):
    if not isinstance(text,str) or not text.strip() or len(text)>1500:raise WhisperXUnavailable("Expected a nonempty original narration script.")
    text=" ".join(text.replace("’","'").replace("‘","'").split())
    # Digits/standalone symbols get wildcard alignment in this model; cannot
    # honestly claim their spoken word boundaries. Write their spoken words.
    if any(c.isdigit() for c in text) or not re.fullmatch(r"[A-Za-z\s.,!?;:'\"()\-–—]+",text):
        raise WhisperXUnavailable("For measured English timing, spell numbers and unsupported symbols as spoken words.")
    return text

def _key(word):
    return "".join(ch for ch in unicodedata.normalize("NFKC",word).lower() if ch.isalpha())

def _check_alignment(words,text,duration):
    """Strict all-or-nothing timing: no fabricated/interpolated caption rows."""
    expected=[(w,_key(w)) for w in text.split() if _key(w)]
    if not isinstance(words,list) or not expected or len(words)!=len(expected):raise WhisperXUnavailable("Incomplete word alignment; use estimated captions.")
    result=[];last=0.;scores=[]
    for x,(original,key) in zip(words,expected):
        if not isinstance(x,dict) or not isinstance(x.get("word"),str) or _key(x["word"])!=key:
            raise WhisperXUnavailable("Aligned transcript differs from the original script.")
        try:
            start,end,score=(float(x[k]) for k in ("start","end","score"))
        except (KeyError,ValueError,TypeError,OverflowError):
            raise WhisperXUnavailable("Missing real model word timestamps or confidence.") from None
        if not all(math.isfinite(v) for v in (start,end,score)) or start<last-.002 or not 0<=start<end<=duration+.012 or end-start<.015 or not .15<=score<=1.0:
            raise WhisperXUnavailable("Unreliable or invalid model word timestamps.")
        start=max(start,last);end=min(end,duration)
        if end<=start:raise WhisperXUnavailable("Word interval collapsed at audio boundary.")
        last=end;scores.append(score)
        result.append({"word":original,"start":round(start,4),"end":round(end,4),"score":round(score,4)})
    average=sum(scores)/len(scores)
    if average<.50:raise WhisperXUnavailable("WhisperX alignment confidence too low; use estimated captions.")
    return result,{"words":len(result),"coverage":1.0,"mean_score":round(average,4),"min_score":round(min(scores),4)}

def _duration(path):
    try:
        with wave.open(str(path),"rb") as f:
            n,rate=f.getnframes(),f.getframerate()
            if f.getnchannels()!=1 or f.getsampwidth()!=2 or rate not in (16000,24000,44100,48000) or not 0<n<=rate*30:
                raise WhisperXUnavailable("Alignment expects a mono PCM narration WAV of at most thirty seconds.")
            return n/rate
    except (wave.Error,OSError,EOFError) as e:
        raise WhisperXUnavailable("Invalid narration WAV.") from e

def _worker():
    """Run heavy alignment only in the isolated CPU environment."""
    try:
        request=json.loads(sys.stdin.read(20000))
        text=_clean(request["text"]);path=Path(request["wav"]).resolve();duration=_duration(path)
        models=Path(request["models"]).resolve()
        _verify(models)
        import torch, torchaudio, nltk
        from whisperx.alignment import align,load_align_model
        # Disable any automatic model/tokenizer fetching. Only exact verified
        # local files are supplied, with NLTK restricted to the local directory.
        def deny(*a,**k):raise WhisperXUnavailable("Automatic model downloads are disabled during narration alignment.")
        torch.hub.download_url_to_file=deny
        nltk.download=deny
        nltk.data.path=[str(models/"nltk")]
        nltk.data.find("tokenizers/punkt_tab/english/")
        torch.set_num_threads(2)
        # Read the original known WAV directly and resample locally.
        import numpy as np
        with wave.open(str(path),"rb") as f:
            rate=f.getframerate();waveform=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(np.float32)/32768
        audio=torch.from_numpy(waveform)
        if rate!=16000:audio=torchaudio.functional.resample(audio,rate,16000)
        if float(audio.abs().max())<.001:raise WhisperXUnavailable("No speech in narration WAV.")
        actual=audio.numel()/16000
        model,metadata=load_align_model("en","cpu",model_name="WAV2VEC2_ASR_BASE_960H",model_dir=str(models/"torch"),model_cache_only=True)
        result=align([{"text":text,"start":0.0,"end":actual}],model,metadata,audio,"cpu",interpolate_method="ignore",return_char_alignments=False,print_progress=False)
        words,quality=_check_alignment(result.get("word_segments"),text,min(duration,actual))
        print(MARKER+json.dumps({"mode":"whisperx_forced_alignment","provider":PROVIDER,"model":"WAV2VEC2_ASR_BASE_960H","version":VERSION,"words":words,"quality":quality},allow_nan=False),flush=True)
        return 0
    except Exception as e:
        print(MARKER+json.dumps({"mode":"estimated","words":[],"reason":str(e) if isinstance(e,WhisperXUnavailable) else "Local alignment failed: "+type(e).__name__}),flush=True)
        return 1

def align_scene(text,wav_path):
    """Return validated per-word offsets or explicit estimated fallback.

    Offsets are seconds relative to this exact scene's isolated narration WAV.
    This is real model-derived forced alignment, not a guarantee of perfect timing.
    Renderer can set its existing `scene["word_timing"]` from returned words
    only when mode is whisperx_forced_alignment; otherwise retain estimated captions.
    """
    try:
        text=_clean(text);src=Path(wav_path).resolve();duration=_duration(src)
        ready=status()
        if not ready["configured"]:raise WhisperXUnavailable(ready["reason"])
        python,models=_paths()
        env={"PATH":os.defpath,"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","HF_HUB_DISABLE_TELEMETRY":"1","OMP_NUM_THREADS":"2","OPENBLAS_NUM_THREADS":"2","NLTK_DATA":str(models/"nltk"),"TORCH_HOME":str(models/"torch-home"),"HF_HOME":str(models/"hf")}
        if os.name=="nt":
            win=os.getenv("SystemRoot") or os.getenv("WINDIR")
            if not win:raise WhisperXUnavailable("Windows SystemRoot is missing.")
            env.update({"SystemRoot":win,"WINDIR":win,"PATH":str(Path(win)/"System32")})
        proc=subprocess.run([python,"-I","-B",str(Path(__file__).resolve()),"--worker"],input=json.dumps({"text":text,"wav":str(src),"models":str(models)}),text=True,capture_output=True,env=env,timeout=120,check=False)
        raw=next((line[len(MARKER):] for line in reversed(proc.stdout.splitlines()) if line.startswith(MARKER)),None)
        result=json.loads(raw) if raw else {}
        if proc.returncode or result.get("mode")!="whisperx_forced_alignment":
            raise WhisperXUnavailable(result.get("reason","Local WhisperX alignment failed."))
        words,quality=_check_alignment(result.get("words"),text,duration)
        return {**result,"words":words,"quality":quality}
    except (WhisperXUnavailable,OSError,subprocess.SubprocessError,ValueError) as e:
        return {"mode":"estimated","words":[],"reason":str(e) if isinstance(e,WhisperXUnavailable) else "Local alignment unavailable."}

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--worker":sys.exit(_worker())
    raise SystemExit("Use align_scene(text, narration_wav) from the Studio renderer.")
