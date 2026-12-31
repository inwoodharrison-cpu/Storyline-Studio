"""Original music bed and scene sounds made in code, so there is nothing to license."""
import array, math, random

NOTES = (48, 55, 52, 55, 53, 60, 57, 55)  # a light walking bass in C


def _hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def _add(mix, start, samples):
    for i, value in enumerate(samples):
        j = start + i
        if 0 <= j < len(mix):
            mix[j] += value


def bed(length, rate):
    mix = [0.0] * length
    step = int(rate * 0.30)
    for k, start in enumerate(range(0, length, step)):
        note = NOTES[k % len(NOTES)]
        freqs = [(_hz(note), 1800)] + ([(_hz(note + 24), 700)] if k % 2 else [])
        for hz, level in freqs:
            _add(mix, start, (level * math.exp(-9 * i / rate) * math.sin(2 * math.pi * hz * i / rate) for i in range(step)))
    return mix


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


def mix(voice, scene_starts, rate):
    """voice is 16-bit mono PCM; returns the same length with music and effects underneath."""
    speech = array.array("h")
    speech.frombytes(voice)
    track = bed(len(speech), rate)
    swish = whoosh(rate)
    for start in scene_starts[1:]:
        _add(track, int(start * rate) - len(swish) // 2, swish)
    if len(scene_starts) > 1:
        _add(track, int(scene_starts[-1] * rate), pop(rate))
    window, level, out = rate // 20, 1.0, array.array("h")
    for a in range(0, len(speech), window):
        part = speech[a:a + window]
        # Duck the music while someone is talking.
        level += ((0.35 if max(map(abs, part), default=0) > 700 else 1.0) - level) * 0.5
        out.extend(max(-32768, min(32767, int(v + track[a + i] * level))) for i, v in enumerate(part))
    return out.tobytes()
