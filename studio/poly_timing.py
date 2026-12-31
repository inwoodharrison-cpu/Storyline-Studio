"""Reconstructed validated local low-poly manifest and genuine PCM animation."""
import array, hashlib, math, sys, re
VERSION="storyline-poly-performance-v1"
LOCATIONS=("shop","street","parking","kitchen","portrait","station","bedroom","field","laundry")
try:from studio.things import NEW as _EVERYDAY
except ImportError:from things import NEW as _EVERYDAY
PROPS=_EVERYDAY+("checkout","banana","lemon","basket","trolley","price_tag","onion","parcel","clipboard","receipt","bell","clock","warning_cone","door","umbrella","vending_machine","cloud","storm_cloud")
ACTIONS=("idle","react","point","scan","weigh","label","sulk","queue","conveyor")
STAGES=("intro","object","reaction","inspection","escalation","resolution")
CHARACTERS=("auto","merv","none")
VOICE_TIMING_MODES=("provider_word_timestamps","whisperx_forced_alignment")
def num(x):return type(x) in (int,float) and math.isfinite(x)
def validate_scene(s):
    for key,default,allowed in (("location","station",LOCATIONS),("action","idle",ACTIONS),("scene_type","reaction",STAGES),("character","auto",CHARACTERS)):
        if s.get(key,default) not in allowed:
            v=s.get(key,default)
            if key!="character" or not isinstance(v,str) or not re.fullmatch(r"[a-z][a-z0-9-]{1,50}-v[0-9]+",v):raise ValueError("Unsupported low-poly "+key)
    p=s.get("props",[])
    if not isinstance(p,list) or len(p)>3 or any(not isinstance(x,str) or x not in PROPS for x in p) or len(set(p))!=len(p):raise ValueError("Low-poly requires at most three distinct authored props")
    return "merv" if s.get("character","auto")=="auto" else s["character"]
def cues(s,duration):
    if s.get("caption_timing") not in VOICE_TIMING_MODES:return [],"no_measured_word_timing"
    prev=0;ret=[]
    for w in s.get("word_timing",[]):
        if not isinstance(w,dict) or not isinstance(w.get("word"),str):return [],"invalid_word_timing_ignored"
        a,b=w.get("start"),w.get("end")
        if not num(a) or not num(b) or a<max(0,prev-.02) or b<=a or b>duration+.05:return [],"invalid_word_timing_ignored"
        c=(a+b)/2
        if b-a>=.09 and (not ret or c-ret[-1]>=.4):ret.append(c)
        prev=b
    return ret,s["caption_timing"] if ret else "no_measured_word_timing"
def derive_scene_performance(s,pcm,*,sample_rate=24000,fps=24):
    validate_scene(s);n=s.get("frames")
    if type(n) is not int or not 1<=n<=2160 or type(fps) is not int or not 3<=fps<=24 or type(sample_rate) is not int or not 8000<=sample_rate<=96000:raise ValueError("Invalid frame/audio sample settings")
    if not isinstance(pcm,bytes) or len(pcm)%2 or len(pcm)>2*sample_rate*(n/fps+.2):raise ValueError("Expected bounded mono PCM16")
    samples=array.array("h",pcm)
    if sys.byteorder!="little":samples.byteswap()
    rms=[]
    for i in range(n):
        win=samples[round(i*sample_rate/fps):round((i+1)*sample_rate/fps)]
        mean=sum(win)/len(win) if win else 0
        rms.append(math.sqrt(sum((q-mean)**2 for q in win)/len(win)) if win else 0)
    ref=max(1000,max(rms));jaw=[min(1,((x-80)/ref)**.65) if x>100 else 0. for x in rms]
    marks,source=cues(s,n/fps)
    if not marks:
        marks=[i/fps for i,x in enumerate(jaw) if x>.2 and (i==0 or jaw[i-1]<.18)]
        source="pcm_energy_rises" if marks else "authored_stage_curve"
    gest=[];nod=[]
    for i in range(n):
        t=i/max(1,n-1);pulse=max([max(0,1-abs(i/fps-c)/.22)**2 for c in marks] or [0])
        a=math.sin(math.pi*t)**2;gest.append(min(1,.76*a+.28*pulse));nod.append(min(1,.6*pulse+.22*jaw[i]))
    r={"version":VERSION,"fps":fps,"frames":n,"jaw":[round(x,5) for x in jaw],"gesture":[round(x,5) for x in gest],"head_nod":[round(x,5) for x in nod],"audio_sha256":hashlib.sha256(pcm).hexdigest(),"audio_activity_frames":sum(x>0 for x in jaw),"mouth_animation_mode":"measured_pcm_audio_reactive","gesture_source":source,"phoneme_lip_sync":False}
    return validate_performance(r,n)
def validate_performance(p,n):
    if not isinstance(p,dict) or p.get("version")!=VERSION or p.get("frames")!=n or type(n) is not int or not 1<=n<=2160 or type(p.get("phoneme_lip_sync")) is not bool:raise ValueError("Invalid low-poly performance")
    for k in ("jaw","gesture","head_nod"):
        a=p.get(k)
        if not isinstance(a,list) or len(a)!=n or any(not num(x) or not 0<=x<=1 for x in a):raise ValueError("Invalid performance channel "+k)
    return p
