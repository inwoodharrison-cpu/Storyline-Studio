"""Adapted from MIT kit mix.py: original soft cartoon bonk and voice only."""
import json, math, pathlib, subprocess, sys, wave
import numpy as np

SR=44100

def mix(directory):
    d=pathlib.Path(directory);out=d/"out"
    story=json.loads((d/"story.json").read_text())
    plan=json.loads((out/"plan.json").read_text())
    if story.get("music")!="none": raise ValueError("Music is not permitted")
    duration=float(plan["duration"]);n=math.ceil(duration*SR)
    pcm=subprocess.run(["ffmpeg","-v","error","-i",str(d/"voice/voice.wav"),"-f","s16le","-ac","1","-ar",str(SR),"-"],check=True,capture_output=True).stdout
    voice=np.frombuffer(pcm,dtype="<i2").astype(np.float32)/32768
    v=np.pad(voice,(0,max(0,n-len(voice))))[:n]
    effects=np.zeros(n,np.float32)
    shots=plan.get("shots",[])
    for cue in plan.get("cues",[]):
        idx=cue.get("shot")
        at=cue.get("t")
        if (cue.get("kind")!="shake" or type(idx) is not int or not 0<=idx<len(shots)
            or not isinstance(at,(int,float)) or not math.isfinite(at)):
            raise ValueError("Unapproved audio cue")
        sh=shots[idx]
        if sh.get("cam") in ("insert","sign") or not .14999<=at-sh["start"]<=1.50001 or at+.25>sh["end"]+1e-6:
            raise ValueError("Sound is not an in-shot action cue")
        t=np.arange(int(.25*SR))/SR
        # Original kit's soft cartoon bonk, not a recording or a sharp crack.
        x=np.sin(2*np.pi*(320-500*t)*t)*np.exp(-t*14)*.35
        a=int(.004*SR);r=int(.025*SR)
        x[:a]*=np.linspace(0,1,a);x[-r:]*=np.linspace(1,0,r)**2
        start=int(at*SR);end=min(n,start+len(x));effects[start:end]+=x[:end-start]
    mixed=np.tanh((v+effects*.55)*1.1)/1.1
    raw=out/"_mix_raw.wav"
    with wave.open(str(raw),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR)
        w.writeframes((np.clip(mixed,-1,1)*32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg","-y","-v","error","-i",str(raw),"-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar",str(SR),"-ac","2",str(out/"mix.wav")],check=True)
    raw.unlink()

if __name__=="__main__":mix(sys.argv[1])
