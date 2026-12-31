"""Original music bed and scene sounds, so there is nothing to license.

assets/sfx holds effects rendered with Earshot (MIT; what it renders is free for any use). A thing
without a file there falls back to the simple sounds built below.
"""
import array, math, random, wave
from functools import lru_cache
from pathlib import Path

SFX = Path(__file__).resolve().parents[1] / "assets" / "sfx"
SAME = {"receipt": "cash", "price_tag": "cash", "bank_card": "checkout", "car": "bus", "crisps": "paper", "shopping_bag": "paper", "letter": "paper", "parcel": "paper", "clipboard": "paper",
        "milk": "mug", "vending_machine": "toaster", "cloud": "storm_cloud"}


@lru_cache(maxsize=64)
def recorded(name, rate):
    """The library sound as samples, or None."""
    path = SFX / f"{SAME.get(name, name)}.wav"
    if not path.is_file():
        return None
    with wave.open(str(path), "rb") as f:
        if f.getframerate() != rate or f.getnchannels() != 1 or f.getsampwidth() != 2:
            return None
        found = array.array("h")
        found.frombytes(f.readframes(f.getnframes()))
    return [v * .8 for v in found]

# Each tune: bass notes, seconds per step, and the little answer on top. One per video, picked by its story.
TUNES = (
    ((48, 55, 52, 55, 53, 60, 57, 55), .30, (24, None)),
    ((45, 45, 52, 50, 48, 48, 55, 52), .26, (None, 24, 27, None)),
    ((50, 57, 54, 57, 55, 62, 57, 54), .34, (24, 28)),
    ((43, 50, 47, 50, 48, 55, 52, 50), .28, (None, 31, None, 28)),
    ((52, 47, 52, 55, 57, 55, 52, 50), .24, (24, None, None, 31)),
    ((41, 48, 45, 48, 46, 53, 50, 48), .32, (28, None, 24, None)),
)


def _hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def _add(mix, start, samples):
    for i, value in enumerate(samples):
        j = start + i
        if 0 <= j < len(mix):
            mix[j] += value


def bed(length, rate, seed=0):
    notes, seconds, top = TUNES[seed % len(TUNES)]
    mix = [0.0] * length
    step = int(rate * seconds)
    for k, start in enumerate(range(0, length, step)):
        note, lift = notes[k % len(notes)], top[k % len(top)]
        freqs = [(_hz(note), 1800)] + ([(_hz(note + lift), 700)] if lift else [])
        for hz, level in freqs:
            _add(mix, start, (level * math.exp(-9 * i / rate) * math.sin(2 * math.pi * hz * i / rate) for i in range(step)))
    return mix


def _tone(rate, seconds, parts, fade, shape=None):
    """Ringing notes [(hz, level)], dying away at the given speed."""
    n = int(rate * seconds)
    return [math.exp(-fade * i / rate) * (shape(i / rate) if shape else 1) * sum(v * math.sin(2 * math.pi * hz * i / rate) for hz, v in parts) for i in range(n)]


def _noise(rate, seconds, level, fade, soft=.5, shape=None, seed=3):
    rng, last, out = random.Random(seed), 0.0, []
    for i in range(int(rate * seconds)):
        last += soft * (rng.uniform(-1, 1) - last)
        out.append(level * last * math.exp(-fade * i / rate) * (shape(i / rate) if shape else 1))
    return out


def _join(rate, *parts):
    """[(start seconds, samples)] laid over each other."""
    out = [0.0] * max(int(at * rate) + len(x) for at, x in parts)
    for at, x in parts:
        _add(out, int(at * rate), x)
    return out


def effect(name, rate):
    """The noise a thing makes: from the library, or built from tones and hiss."""
    if (found := recorded(name, rate)) is not None:
        return found
    r = rate
    if name == "alarm_clock":
        return _tone(r, .75, [(1900, 2600), (2350, 2200)], 1.2, lambda t: 1 if int(t * 26) % 2 else .15)
    if name == "door":
        knock = _join(r, (0, _tone(r, .12, [(150, 7500), (230, 3500)], 40)), (0, _noise(r, .04, 5000, 90)))
        return _join(r, (0, knock), (.17, knock), (.34, knock))
    if name == "bell":
        return _tone(r, .9, [(1570, 3200), (3140, 1500), (4210, 700)], 5)
    if name == "phone":
        buzz = _tone(r, .2, [(165, 3600), (330, 2300), (495, 1300)], 1)
        return _join(r, (0, buzz), (.28, buzz))
    if name in ("cash", "receipt", "price_tag"):
        return _join(r, (0, _noise(r, .07, 6500, 40, .8)), (.09, _tone(r, .6, [(2093, 2600), (2637, 2300)], 7)))
    if name in ("checkout", "bank_card"):
        return _tone(r, .16, [(1245, 4200)], 4)
    if name in ("bus", "car"):
        horn = _tone(r, .16, [(392, 2600), (494, 2600), (784, 900)], 2)
        return _join(r, (0, horn), (.21, horn))
    if name == "bin":
        return _join(r, (0, _tone(r, .5, [(410, 3600), (633, 2600), (1130, 1700)], 11)), (0, _noise(r, .08, 4500, 50)))
    if name == "fridge":
        return _join(r, (0, _tone(r, .16, [(95, 8000)], 24)), (.03, _tone(r, .8, [(100, 1500), (200, 700)], 2.5)))
    if name in ("crisps", "shopping_bag", "letter", "parcel", "clipboard"):
        return _noise(r, .38, 6000, 5, .9, lambda t: 1 if int(t * 45) % 3 else .2)
    if name in ("milk", "mug", "umbrella"):
        glug = [3800 * math.sin(math.pi * i / (r * .1)) * math.sin(2 * math.pi * (260 + 2600 * i / r) * i / r) for i in range(int(r * .1))]
        return _join(r, (0, glug), (.14, glug), (.27, glug))
    if name == "keys":
        ting = _tone(r, .14, [(3300, 1700), (4700, 1300)], 26)
        return _join(r, *[(k * .075, ting) for k in range(5)])
    if name in ("toaster", "vending_machine"):
        return _join(r, (0, _tone(r, .09, [(180, 7000)], 35)), (.03, _tone(r, .3, [(880, 2300)], 14)))
    if name in ("clock",):
        tick = _tone(r, .04, [(2100, 4200)], 90)
        return _join(r, (0, tick), (.35, tick), (.7, tick))
    if name in ("storm_cloud", "cloud"):
        return _noise(r, 1.1, 5200, 1.6, .16)
    if name == "break":
        rng = random.Random(5)
        return _join(r, (0, _noise(r, .16, 11000, 22, .9)), *[(.02 + rng.random() * .4, _tone(r, .18, [(rng.uniform(1800, 5200), 1900)], 24)) for _ in range(12)])
    if name == "fire":
        return _noise(r, 1.0, 8000, 2.4, .1, lambda t: .6 + .4 * math.sin(t * 60) * math.sin(t * 23))
    if name == "crunch":
        bite = _noise(r, .09, 9000, 26, .85, lambda t: 1 if int(t * 90) % 2 else .3)
        return _join(r, (0, bite), (.1, [v * .7 for v in bite]), (.19, [v * .5 for v in bite]))
    if name == "swarm":
        return _join(r, *[(k * .085, [v * .6 for v in pop(r)]) for k in range(12)])
    if name == "slam":
        return _join(r, (0, _tone(r, .3, [(72, 11000), (110, 4500)], 13)), (0, _noise(r, .05, 6000, 60)))
    return pop(r)


def whoosh(rate):
    rng, last, n = random.Random(7), 0.0, int(rate * 0.22)
    out = []
    for i in range(n):
        last += 0.18 * (rng.uniform(-1, 1) - last)
        out.append(5200 * last * math.sin(math.pi * i / n) ** 2)
    return out


def pop(rate):
    n = int(rate * 0.16)
    return [6000 * math.exp(-22 * i / rate) * math.sin(2 * math.pi * (320 + 900 * i / n) * i / rate) for i in range(n)]


def mix(voice, scene_starts, rate, seed=0, cues=(), sweeps=None):
    """voice is 16-bit mono PCM; returns the same length with music and effects underneath.
    cues are [(seconds, effect name)]; sweeps are the moments the camera whips somewhere new."""
    speech = array.array("h")
    speech.frombytes(voice)
    track = bed(len(speech), rate, seed)
    noises = [0.0] * len(speech)
    for at, name in cues:
        _add(noises, max(0, int(at * rate)), effect(name, rate))
    swish = whoosh(rate)
    for start in scene_starts[1:] if sweeps is None else sweeps:
        _add(track, int(start * rate) - len(swish) // 2, swish)
    if len(scene_starts) > 1:
        _add(track, int(scene_starts[-1] * rate), pop(rate))
    window, level, out = rate // 20, 1.0, array.array("h")
    for a in range(0, len(speech), window):
        part = speech[a:a + window]
        # Duck the music while someone is talking.
        level += ((0.35 if max(map(abs, part), default=0) > 700 else 1.0) - level) * 0.5
        out.extend(max(-32768, min(32767, int(v + track[a + i] * level + noises[a + i] * (.4 + .45 * level)))) for i, v in enumerate(part))
    return out.tobytes()
