"""Every few words get their own picture, showing exactly what is being said while it is being said.

A line of script is split where a person would breathe or start a new thought. Each piece names a picture from
gags/steps/acts, what is in it and where it is. When the film is made each piece becomes its own little scene,
cut on the word it starts with, with its own sound at the moment the thing happens.
"""
import re

from studio import acts
from studio.gags import CREW, CUES, GUESTS, STAGINGS, steps
from studio.things import NEAR, WORDS

SHORTEST, LONGEST = 3, 9  # words
SPLIT = re.compile(r"[,.;:?!]['\"’”]?$")
JOIN = ("and", "but", "then", "so", "until", "because", "while", "before", "when", "with", "round", "to", "for", "in", "on", "at", "or")
SOUNDS = {"counter": [("bell", .08)], "crowd": [("crowd", .02)], "bath": [("splash", .06), ("bubbles", .45)], "line": [("leaves", .1)], "pot": [("thud", .08), ("drip", .5)],
          "pram": [("squeak", .1), ("squeak", .55)], "lead": [("footsteps", .02), ("boing", .5)], "dinner": [("spoon", .15), ("spoon", .6)], "desk": [("type", .15)], "parked": [("stamp", .35), ("ticket", .55)],
          "sick": [("sneeze", .3)], "carry": [("footsteps", .02)], "giant": [("thud", .06)], "legs": [("footsteps", .02)], "swarm": [("swarm", .04)], "help": [("squeak", .2), ("squeak", .6)], "pile": [("boing", .1)],
          "bed": [("squeak", .1)], "hold": [("boing", .1)], **acts.SOUNDS}
VOICE = {"cry": "cry", "ill": "sneeze", "wet": "drip", "ticket": "ticket", "case": "suitcase", "tie": "type", "sprout": "leaves", "collar": "bark"}
DAYS = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
QUOTE = re.compile(r"(?<![A-Za-z])['‘\"“]([^'‘’\"“”]*(?:[’'][a-z][^'‘’\"“”]*)*)['’\"”](?![a-z])")


# Somewhere named in the words is where it happens: "dig up the garden" is never filmed in the street.
WHERE = (("field", r"gardens?|lawn|parks?|grass|fields?|flowerbeds?|hedge|picnic|allotment"), ("shop", r"shops?|supermarket|till|checkout|aisle|corner shop|market"), ("bedroom", r"beds?|bedrooms?|pillows?|duvet|spare room|asleep|sleeps?|tuck\w*"),
         ("kitchen", r"kitchens?|kettle|sink|cupboards?|breakfast|dinner|tea time|plates?|worktop|microwave|toast"), ("laundry", r"laundry|launderette|washing machine|bath|bathroom|shower"),
         ("station", r"work|office|school|station|library|hospital|surgery|vet|reception|waiting room|meeting|council|platform"), ("street", r"street|road|pavement|outside|doorstep|front door|drive|driveway|postman|neighbours?|bus stop|town|traffic"))
WEAK = ("day", "wait", "number")  # only when nothing else is happening


def somewhere(text):
    low = text.lower()
    found = [(m.start(), k) for k, p in WHERE if k in NEAR and (m := re.search(rf"\b(?:{p})\b", low))]
    return min(found)[1] if found else None


def unseen(line, main):
    """The bits of a line with nothing in them to film: no action and no object. What somebody says in quotes is always shown."""
    words, out, quote = line.split(), [], QUOTE.search(line)
    for a, b in pieces(line):
        said = " ".join(words[a:b])
        if b - a < 3 or quote and line.index(quote[0]) < len(" ".join(words[:b])) and line.index(quote[0]) + len(quote[0]) > len(" ".join(words[:a])):
            continue
        if not _hits(said) and not [t for t in _things(said) if t != main]:
            out.append(said.strip(" ,.;"))
    return out


def pieces(line):
    """[[first word, last word + 1]] covering the whole line, three to nine words each."""
    words = line.split()
    cuts, start, inside = [], 0, set()
    if (q := QUOTE.search(line)) and len(q[1].split()) > 1:
        first = len(line[:q.start()].split())
        inside = set(range(first, first + len(q[0].split())))
    for i, w in enumerate(words):
        if i + 1 in inside:
            if i not in inside and i + 1 - start >= 4:  # the words before a quote get their own picture; a short 'he'll say' shares it
                cuts.append(i + 1)
                start = i + 1
            continue
        left, run = len(words) - i - 1, i + 1 - start
        if left and run >= SHORTEST and left >= SHORTEST and (SPLIT.search(w) or (run >= 4 and words[i + 1].lower().strip("'\"") in ("and", "but", "then", "until", "because", "while", "so")) or run >= LONGEST):
            if run >= LONGEST and not SPLIT.search(w):  # too long: break before the nearest little word instead
                back = next((j for j in range(i, start + SHORTEST - 1, -1) if words[j].lower() in JOIN), None)
                if back:
                    cuts.append(back)
                    start = back
                    continue
            cuts.append(i + 1)
            start = i + 1
    edges = [0, *cuts, len(words)]
    return [[a, b] for a, b in zip(edges, edges[1:]) if b > a]


def _hits(text):
    """Pictures these words ask for, the most particular first."""
    low = text.lower().replace("’", "'")
    found = [(m.start(), n, k) for n, (k, v) in enumerate(acts.ACTS.items()) if k != "says" and (m := re.search(rf"\b(?:{v[1]})\b", low))]
    found += [(m.start(), 50 + n, k) for n, (k, p) in enumerate(CUES) if (m := re.search(rf"\b(?:{p})\b", low))]
    for k, p in (("bath", r"baths?|scrub\w*"), ("pram", r"pram|pushchair"), ("lead", r"lead|leash|walkies|walk it"), ("line", r"peg\w*|washing line|on the line"), ("pot", r"pot|water it"),
                 ("dinner", r"table|dinner|soup|supper|plate"), ("desk", r"desk|office|meeting|boss"), ("sick", r"hot water bottle|temperature|poorly|tuck\w*|blankets?"), ("parked", r"warden|double yellow|parking"),
                 ("counter", r"counter|reception\w*|chemist|vet|doctor'?s?|surgery|council|dry cleaner'?s?|garden centre")):
        if m := re.search(rf"\b(?:{p})\b", low):
            found.append((m.start(), -10, k))
    # Something being done beats somewhere it is done; a day only counts when nothing else happens.
    return [k for _, _, k in sorted(found, key=lambda f: (f[2] in WEAK, f[2] == "number", f[1] >= 50, f[0]))]


def _things(text):
    low = text.lower()
    found = [(re.search(rf"\b(?:{p})\b", low), k) for k, p in WORDS.items()]
    return [k for _, k in sorted((m.start(), k) for m, k in found if m)]


FIXED = {"sick", "floor", "dig", "pot", "line", "bath", "desk", "queue", "boil"}  # these only make sense where they are


def plan(scene, used=()):
    """The pictures for one line when nobody has chosen them: whatever the words themselves ask for."""
    line, main = scene.get("narration") or "", next(iter(scene.get("props") or []), None)
    words = line.split()
    if not words or not main:
        return []
    out, taken, signed = [], list(used)[-2:], False
    quote = QUOTE.search(line)
    starts = {"cry": "cry", "ill": "cold", "sprout": "leaves", "collar": "follow", "case": "suitcase|moves in", "tie": "chair", "wet": "soaked", "ticket": "ticket"}.get(scene.get("sign"), "")
    spans, here = pieces(line), scene.get("location")
    for n, (a, b) in enumerate(spans):
        said = " ".join(words[a:b])
        want = _hits(said)
        beat = {"from": a}
        said_out = quote and quote[1].split() and quote[1].split()[0].strip(",.?!") in [w.strip("'\"‘’“”,.?!") for w in words[a:b]] and line.index(quote[0]) >= len(" ".join(words[:a])) - 1
        day = re.search(rf"\b({DAYS})\b", said.lower())
        if said_out:
            pick, beat["quote"] = "says", quote[1][:60]
        else:
            order = [k for k in want if k not in taken] + ([scene["staging"]] if scene.get("staging") in STAGINGS and scene["staging"] not in taken else [])
            seen = [t for t in _things(said) if t != main]
            order = [k for k in want if k not in taken]  # never what the whole line is about when these few words say something else
            if want and not order and not seen and out and out[-1]["staging"] in want:
                continue  # still the same thing happening, so the picture carries on
            if seen and "show" not in taken and order and order[0] in WEAK:
                order = []  # a real object beats a clock on the wall
            pick = next(iter(order), None) or ("show" if seen and "show" not in taken else None) or ("act" if "act" not in taken or want else "show" if seen else "act")
        if pick == "day":
            beat["quote"] = day[1].capitalize() if day else "Weekend"
        beat["staging"] = pick
        others = [t for t in _things(said) if t != main]
        if pick == "ride" and not others:
            others = ["car"] if main != "car" else ["bike"]
        if pick in acts.PAIRS and others:
            beat["with"] = others[0]
        place = {**steps.PLACE, **acts.PLACE}.get(pick)
        if pick in FIXED and place in NEAR:
            here = place
        else:
            here = somewhere(said) or (place if place in NEAR else None) or here
        if here:
            beat["location"] = here
        if scene.get("sign") and scene.get("first") and not signed:  # before it happens it is only an ordinary thing
            signed = bool(re.search(rf"\b(?:{starts})", said.lower()))
            if not signed:
                beat["plain"] = True
        taken = (taken + [pick])[-2:]
        out.append(beat)
    return out


def clean(rows, line):
    """Only pictures that can be filmed, in order, on real words of this line."""
    words, out, last = len(str(line).split()), [], -1
    for r in rows if isinstance(rows, list) else []:
        at = r.get("from") if isinstance(r, dict) else None
        if type(at) is not int or not last < at < words or r.get("staging") not in STAGINGS or (out and at - last < 2):
            continue
        b = {"from": at if out else 0, "staging": r["staging"]}
        for key, options in (("with", WORDS), ("location", NEAR), ("who", {*GUESTS, *CREW})):
            if isinstance(r.get(key), str) and r[key] in options:
                b[key] = r[key]
        if isinstance(r.get("quote"), str) and r["quote"].strip():
            b["quote"] = " ".join(r["quote"].split())[:60]
        for key in ("plain", "face"):
            if r.get(key) is True:
                b[key] = True
        out.append(b)
        last = b["from"]
    return out[:8]


def fill(scenes):
    """Every line with its pictures, worked out from the words where the storyboard artist has not chosen."""
    used, out = [], []
    for i, s in enumerate(scenes):
        rows = clean(s.get("beats"), s.get("narration") or "")
        shift = len(str(s["opener"]).split()) if s.get("opener") and rows and not s.get("opener_in_beats") else 0
        if shift:  # the opening line goes in front once the pictures are already chosen
            rows = [{**b, "from": b["from"] + shift if n else 0} for n, b in enumerate(rows)]
        own = {b["from"]: b for b in plan({**s, "first": i == 0}, used)}
        # Older scripts had nothing better than him holding it. If the words name something, that is shown instead.
        rows = [{**own[b["from"]], **{k: b[k] for k in ("plain",) if k in b}} if b["staging"] == "hold" and b["from"] in own else b for b in rows] or list(own.values())
        used += [b["staging"] for b in rows]
        out.append({**s, "beats": rows})
    return out


def expand(scenes, fps):
    """The film's real scenes: one per picture. Call once the voice is recorded and every line has its frames."""
    out = []
    for n, s in enumerate(fill(scenes)):
        rows, words, times = s.pop("beats"), s.get("narration", "").split(), s["words"]
        marks = [0]
        for b in rows[1:]:
            at = max(0, times[min(b["from"], len(times) - 1)][1] - 1) if times else 0  # a breath before the word, so the picture is there when it is heard
            marks.append(at)
        least = round(fps * .7)
        kept = []
        for b, at in zip(rows, marks):  # no picture is too quick to see
            if kept and (at - kept[-1][1] < least or s["frames"] - at < least):
                continue
            kept.append((b, at))
        if not kept:
            out.append({**s, "line": n, "sounds": []})
            continue
        for k, (b, at) in enumerate(kept):
            end = kept[k + 1][1] if k + 1 < len(kept) else s["frames"]
            until = kept[k + 1][0]["from"] if k + 1 < len(kept) else len(words)
            main = next(iter(s.get("props") or []), None)
            r = {**s, "line": n, "staging": b["staging"], "frames": end - at, "actual_seconds": (end - at) / fps, "start_seconds": s["start_seconds"] + at / fps,
                 "props": [p for p in (main, b.get("with")) if p and p != (main if p is not main else None)][:2], "narration": " ".join(words[b["from"]:until]),
                 "words": [[w, max(0, x - at), max(1, min(end, y) - at)] for w, x, y in times[b["from"]:until]], "beat": k}
            r["speech_seconds"] = min(r["actual_seconds"], max(0, s["speech_seconds"] - at / fps))
            for key in ("who", "quote", "face"):
                if b.get(key):
                    r[key] = b[key]
            if b.get("location") and b["location"] != s["location"]:
                r["location"] = r["place"] = b["location"]
                r.pop("set", None)
            if b.get("plain"):
                r.pop("sign", None)
            if k:
                r.pop("move", None)
            r["sounds"] = [(r["start_seconds"] + f * r["actual_seconds"], VOICE.get(s.get("sign"), "boing") if name == "voice" else name) for name, f in SOUNDS.get(b["staging"], [])]
            for key in ("word_timing", "mouth_cues"):
                r.pop(key, None)
            out.append(r)
    return out


def where(shots, maps):
    """What is on screen, line by line, a few times a second, from the map of every picture."""
    out = {}
    for n in dict.fromkeys(s["line"] for s in shots):
        mine = [(s, m) for s, m in zip(shots, maps) if s["line"] == n]
        total, rows, at = sum(s["frames"] for s, _ in mine), [], 0
        edges = []
        for s, m in mine:
            edges.append((at, at + s["frames"], m))
            at += s["frames"]
        for f in range(3, total + 3, 6):
            a, _, m = next((e for e in edges if e[0] <= f < e[1]), edges[-1])
            rows.append(m[min(len(m) - 1, max(0, (f - a - 3 + 3) // 6))] if m else [])
        out[n] = rows
    return [out[n] for n in sorted(out)]
