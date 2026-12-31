"""Original dialogue-free mechanical Foley. No music, voice clone or external sample."""
import math, wave, random, array
from pathlib import Path
D=Path(__file__).resolve().parent;rate=48000;N=rate*3
random.seed(48)
samples=array.array('h')
def env(t,a,b,fade=.04):
    return max(0.,min(1.,(t-a)/fade,(b-t)/fade))
for i in range(N):
    t=i/rate
    # faint parking-garage ventilation, low and continuous
    n=random.uniform(-1,1);hum=.003*math.sin(2*math.pi*49*t)+.0025*math.sin(2*math.pi*98*t)
    # brief card reader chirp is a non-musical UI sound.
    p=t-.13;beep=.085*math.sin(2*math.pi*930*p)*env(t,.13,.20,.014)
    # feed motor and repetitive carriage/thermal printer rustle
    motor=.025*(math.sin(2*math.pi*213*t)+.35*math.sin(2*math.pi*426*t))*env(t,.34,1.48,.045)
    harmonic=.012*math.sin(2*math.pi*81*t)*env(t,.34,1.48,.06)
    pulse=(.4+.6*abs(math.sin(2*math.pi*10.5*t)))
    rustle=n*.065*pulse*env(t,.34,1.49,.07)
    paper=n*.026*env(t,1.40,1.70,.075)
    stop=n*.05*env(t,1.49,1.55,.012)
    y=(hum+beep+motor+harmonic+rustle+paper+stop)*env(t,0.,3,.04)
    samples.append(int(max(-1,min(1,y))*32767))
with wave.open(str(D/'parking-foley.wav'),'wb') as f:
    f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(samples.tobytes())
