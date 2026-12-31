"""Edit supplied original Pocket Marius voice without tempo or pitch changes.
Phrase-cut timestamps chosen from measured PCM activity and retained alignment anchors.
A quiet original procedural appliance Foley is mixed separately. No music.
"""
import numpy as np, wave, math, json, hashlib
from pathlib import Path
D=Path(__file__).resolve().parent;P=D/'Pocket-Marius-Narrator.wav'
if not P.is_file():P=D.parent/'base/assets/voice-auditions/Pocket-Marius-Narrator.wav'
with wave.open(str(P),'rb') as w:
  assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,24000)
  pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32768
r=24000;duration=183/24;N=round(duration*r);out=np.zeros(N)
# Four whole clauses. Retain natural speech, remove only silent space between clauses.
parts=[
    {'phrase':'The toaster has issued a parking ticket.','source':[.42,2.42],'target':0.,'caption':[.10,1.94]},
    {'phrase':'Apparently, breakfast was in a loading bay.','source':[3.30,5.30],'target':2.,'caption':[2.10,3.96]},
    {'phrase':'He appealed the fine.','source':[5.90,6.99],'target':4.,'caption':[4.05,5.24]},
    {'phrase':'It asked for two forms of bread.','source':[8.24,9.86],'target':5.625,'caption':[5.77,7.53]}]
for p in parts:
 a,b=(round(q*r) for q in p['source']);q=pcm[a:b].copy();n=round(.012*r)
 q[:n]*=np.linspace(0,1,n);q[-n:]*=np.linspace(1,0,n)
 at=round(p['target']*r);out[at:at+len(q)]+=q
# Set narration peak safely; audio remains original voice sample.
peak=np.max(np.abs(out));out*=min(.80/peak,1.32)
t=np.arange(N)/r;rng=np.random.default_rng(13)
noise=rng.uniform(-1,1,N)
def env(a,b,fade=.025):return np.clip(np.minimum((t-a)/fade,(b-t)/fade),0,1)
printer=(.018*np.sin(2*np.pi*223*t)+.008*np.sin(2*np.pi*446*t)+noise*.025*(.4+.6*np.abs(np.sin(2*np.pi*13*t))))*env(.38,1.52,.08)
stamp=noise*.065*env(4.56,4.70,.02)+np.sin(2*np.pi*63*t)*.03*env(4.56,4.72,.018)
pop=(noise*.08+np.sin(2*np.pi*94*t)*.035)*env(6.43,6.53,.014)
bell=np.sin(2*np.pi*860*t)*.03*env(6.49,6.62,.02)
out+=printer+stamp+pop+bell+noise*.0015*env(0,duration,.05)
m=np.clip(out,-.94,.94)
with wave.open(str(D/'edited-narration-foley.wav'),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(r);w.writeframes((m*32767).astype('<i2').tobytes())
def rms(a,b): return round(20*math.log10(max(1e-8,np.sqrt(np.mean(pcm[round(a*r):round(b*r)]**2)))),1)
rec={'source_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'source_duration':len(pcm)/r,'output_duration':duration,'edited_phrases':parts,'voice':'retained original Pocket Marius stock audition (CC BY 4.0 model, donated CC0 stock voice)','provenance':'Original audio edited at clause boundaries; silence measured in PCM. No new model generation, no phoneme alignment or lip-sync claim. Captions manually clause-timed.','source_pause_rms_db':[(a,b,rms(a,b)) for a,b in [(2.18,3.22),(5.34,5.86),(7.03,8.18)]],'foley':'new procedural non-musical printer, stamp, spring/pop and quiet tick','music':False,'pitch_speed_change':False}
(D/'audio-receipt.json').write_text(json.dumps(rec,indent=2))
