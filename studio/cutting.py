"""How shots are joined, measured from the five videos the owner picked as the editing style.

1. The film opens on one unbroken flight: from high and far away, down to whoever it is about, three to four seconds, no cut.
2. From then on, plain hard cuts every one to two seconds. No flashes, no wipes, no blur, no whip pans.
3. A cut lands on the edge of a word, best of all where the voice breathes, never on a clock and never evenly spaced.
4. Every cut shows something new: another subject, another size, at least 30 degrees round. If it would not, the camera glides there instead.
5. The camera never stands still. Nearly every picture is a slow push in, a little quicker at first and then settling.
6. Swing between extremes: the whole scene, then a face; a crowd, then one detail.
"""
import math

HOLD = (.95, 1.5, 2.5)  # shortest, usual and longest seconds for one picture
OPENING = (2.6, 3.4, 4.1)  # the same, for the flight that starts the film
GLIDE = .62  # seconds for the camera to travel to a framing too alike to cut to
PUSH = .075  # how much closer the camera gets each second


def smoother(t):
    t = min(1., max(0., t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def breaths(words, seconds, fps):
    """[(second, how good a place to cut it is)] at the end of every word."""
    out = []
    for (word, _, end), after in zip(words, [*words[1:], None]):
        at = end / fps
        if .5 < at < seconds - .5:
            gap = (after[1] - end) / fps if after else 0
            out.append((at, (1. if word[-1:] in ".?!" else .7 if word[-1:] in ",;:" else 0) + min(.6, gap * 3)))
    return out


def lengths(words, seconds, fps, first=False):
    """Where the joins fall inside one line of the script."""
    low, ideal, high = HOLD
    places, out, last = breaths(words or [], seconds, fps), [], 0.
    if first and seconds > OPENING[0] + low:
        options = [(at, good) for at, good in places if OPENING[0] <= at <= min(OPENING[2], seconds - low)]
        last = max(options, key=lambda o: o[1] * .6 - abs(o[0] - OPENING[1]))[0] if options else min(OPENING[1], seconds - low)
        out.append(round(last * fps) / fps)
        rest = [(at - last, good) for at, good in places if at > last]
        return out + [round((last + x) * fps) / fps for x in _spread(rest, seconds - last, fps)]
    return _spread(places, seconds, fps)


def _spread(places, seconds, fps):
    low, ideal, high = HOLD
    if seconds < low * 2:
        return []
    count, out, last = max(2, round(seconds / ideal)), [], 0.
    while count > 1 and seconds / count < low:
        count -= 1
    share = [1.14 if n % 2 else .92 for n in range(count)]  # never even
    total, run = sum(share), 0.
    for n in range(count - 1):
        run += share[n]
        want = seconds * run / total
        options = [(at, good) for at, good in places if at - last >= low and seconds - at >= low * (count - 1 - n) and at - last <= high]
        at = max(options, key=lambda o: o[1] * .45 - abs(o[0] - want))[0] if options else want
        if at - last < low * .9 or seconds - at < low * .9:
            continue
        out.append(round(at * fps) / fps)
        last = at
    return out


def apart(a, b):
    """(degrees between two framings, how different their sizes are)."""
    def look(c):
        v = [x - y for x, y in zip(c[1], c[0])]
        n = math.sqrt(sum(x * x for x in v)) or 1
        return [x / n for x in v], n
    (da, na), (db, nb) = look(a), look(b)
    turn = math.degrees(math.acos(max(-1, min(1, sum(x * y for x, y in zip(da, db))))))
    size = (a[2] / na) / (b[2] / nb)
    return turn, max(size, 1 / size)


def joins(framings):
    """'cut' or 'glide' for every join, given (eye, aim, lens, roll) for each picture in turn."""
    out = []
    for a, b in zip(framings, framings[1:]):
        turn, size = apart(a, b)
        out.append("cut" if turn >= 30 or size >= 1.5 else "glide")
    return out


def push(sec, start, end):
    """How close the camera has come since this picture began: quick off the mark, then settling."""
    long = max(.4, end - start)
    u = min(1., max(0., (sec - start) / long))
    return 1 - min(.16, PUSH * long) * (1 - (1 - u) ** 1.7)


def between(a, b, t):
    """Travel from one framing to another round what they look at, never straight through it."""
    k = smoother(t)
    aim = [x + (y - x) * k for x, y in zip(a[1], b[1])]

    def ball(c):
        x, y, z = (e - m for e, m in zip(c[0], c[1]))
        flat = math.hypot(x, y)
        return math.atan2(x, -y), math.atan2(z, flat), math.sqrt(x * x + y * y + z * z)
    (la, ta, ra), (lb, tb, rb) = ball(a), ball(b)
    d = (lb - la + math.pi) % math.tau - math.pi
    lon, lat, r = la + d * k, ta + (tb - ta) * k, math.exp(math.log(ra) + (math.log(rb) - math.log(ra)) * k)
    eye = (aim[0] + r * math.cos(lat) * math.sin(lon), aim[1] - r * math.cos(lat) * math.cos(lon), aim[2] + r * math.sin(lat))
    return eye, tuple(aim), a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k


def flight(near, sec, end, far=2.6, up=.5):
    """The opening: from high and far away, down to the first real picture, arriving gently."""
    eye, aim, lens, roll = near
    x, y, z = (e - a for e, a in zip(eye, aim))
    flat = math.hypot(x, y) or 1e-6
    lon, lat, r = math.atan2(x, -y), math.atan2(z, flat), math.sqrt(x * x + y * y + z * z)
    lat = min(1.1, lat + up)
    start = ((aim[0] + r * far * math.cos(lat) * math.sin(lon), aim[1] - r * far * math.cos(lat) * math.cos(lon), aim[2] + r * far * math.sin(lat)), aim, lens, 0)
    u = min(1., max(0., sec / end))
    k = 1 - (1 - u) ** 2.4
    # between() eases both ends; here only the landing is soft, so undo its easing by feeding it where we want to be.
    low, high = 0., 1.
    for _ in range(24):
        m = (low + high) / 2
        low, high = (m, high) if smoother(m) < k else (low, m)
    return between(start, near, (low + high) / 2)
