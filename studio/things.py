"""Everyday objects, and the rule that the one on screen is the one being talked about."""
import math
import re

# What a line has to mention for each object to appear.
WORDS = {
    "alarm_clock": r"alarms?|snooz\w*", "fridge": r"fridges?|freezer", "milk": r"milk|carton", "sandwich": r"sandwich(?:es)?|tuna",
    "crisps": r"crisps|chips|snacks?|salt and vinegar|cheese and onion", "glue_stick": r"glue", "mug": r"mugs?|tea|coffee|cuppa", "kettle": r"kettles?", "toaster": r"toasters?|toast",
    "bread": r"bread|loaf", "bank_card": r"bank card|credit card|debit card|your card|free trial|subscriptions?|refund",
    "tablet": r"tablets?|ipads?", "laptop": r"laptops?|computers?|website|spreadsheets?|online form",
    "phone": r"phones?|apps?|text|texts|message|messages|group chat|photo|online|email|999|landline|call|calls",
    "cash": r"cash|money|quid|pounds?|£\d*|pence|tips?|fined?|pay|pays|paid|paying", "keys": r"keys?", "shopping_bag": r"shopping|carrier bag|bags?(?! of (?:crisps|chips|salt))",
    "letter": r"letters?|envelopes?|delivery card|post|postman|postcode|mail", "bin": r"wheelie bins?|bins?|binned|rubbish", "bus": r"bus|buses", "car": r"cars?|lift home",
    "checkout": r"self-checkout|checkout|till|scales", "banana": r"bananas?", "lemon": r"lemons?", "onion": r"onions?", "trolley": r"trolleys?",
    "basket": r"basket", "price_tag": r"price|discount|half price", "parcel": r"parcels?|package|box|delivery|courier", "clipboard": r"forms?|clipboard|paperwork|protocol",
    "receipt": r"receipts?|bill|tickets?", "bell": r"bells?|doorbell", "clock": r"clock|watch", "warning_cone": r"cones?", "door": r"doors?|knock\w*",
    "umbrella": r"umbrellas?", "vending_machine": r"vending(?: machines?)?", "storm_cloud": r"rain\w*|storm|thunder|clouds?|drenched|soaked",
}
NEW = ("alarm_clock", "fridge", "milk", "sandwich", "crisps", "glue_stick", "mug", "kettle", "toaster", "bread", "bank_card", "phone", "tablet", "laptop", "cash",
       "keys", "shopping_bag", "letter", "bin", "bus", "car")
LARGE = ("fridge", "bin", "door", "vending_machine", "checkout", "trolley", "umbrella", "storm_cloud", "cloud")

# Places that make sense to walk between inside one story.
NEAR = {
    "bedroom": ("kitchen", "laundry", "street"), "kitchen": ("bedroom", "street", "laundry"), "laundry": ("kitchen", "bedroom", "street"),
    "shop": ("street", "parking", "kitchen"), "street": ("kitchen", "shop", "parking", "station", "field"),
    "station": ("street", "shop"), "parking": ("street", "shop"), "field": ("street", "kitchen"),
}
PLACES = (
    ("bedroom", r"bed|bedroom|pillow|duvet|asleep|sleep|woke|wake|alarm|snooze\w*"),
    ("laundry", r"dry cleaner|laundry|laundrette|washing machine"),
    ("field", r"field|farm|garden|park|cow|sheep|hedge|countryside"),
    ("kitchen", r"kitchen|kettle|fridge|freezer|cereal|toast|toaster|sink|cook\w*|onions?|sandwich|milk"),
    ("shop", r"shop|supermarket|till|checkout|self-checkout|aisle|trolley|vending|shop assistant"),
    ("parking", r"car park|parking|warden|parking meter|walk to your car|to the car"),
    ("street", r"road|street|lorry|traffic|pavement|doorstep|front door|neighbours?|postman|courier|bus|bus stop|outside|puddle"),
    ("station", r"train|station|platform|waiting room|office|waiter|restaurant|reception|meeting"),
)
FX = (
    ("fire", r"fire|flames?|burn\w*|smoke|smoking|explod\w*|on fire"),
    ("break", r"broken|broke|break|breaks|smash\w*|crack\w*|shatter\w*|explod\w*|rips? open|falls? apart"),
    ("swarm", r"another|a second|a third|third round|dozens|hundreds|twelve|three bags|two parcels|piles?|keeps? (?:coming|arriving|asking|sending)"),
)


def _find(pattern, said):
    return re.search(rf"(?<![\w-])(?:{pattern})(?![\w-])", said)


def mentioned(line):
    """Objects named in a line, in the order they are said."""
    said = str(line).lower().replace("’", "'")
    hits = [(m.start(), -m.end(), name) for name, pattern in WORDS.items() if (m := _find(pattern, said))]
    return [name for _, _, name in sorted(hits)]


def place_of(line):
    said = str(line).lower()
    hits = [(m.start(), name) for name, pattern in PLACES if (m := _find(pattern, said))]
    return min(hits)[1] if hits else None


def effects(line):
    said = str(line).lower()
    return [name for name, pattern in FX if _find(pattern, said)]


def stage(scenes):
    """Point every scene at the object and place its line is about, carrying both on when it names neither."""
    out, thing, place = [], None, None
    for scene in scenes:
        line, own = scene.get("narration") or "", scene.get("location")
        named = mentioned(line)
        subject = out[0]["props"][0] if out and out[0]["props"] else None
        planned = next(iter(scene.get("props") or []), None) if scene.get("sign") else None
        if planned:  # the story plan has already said what this is about; "share your crisps" must not make crisps the star
            thing = planned
        elif named:  # the star of the story stays on screen whenever it is mentioned
            thing = subject if subject in named else named[0]
        elif subject:
            thing = subject
        elif thing is None:
            thing = next(iter(scene.get("props") or []), None)
        said = None if planned else place_of(line)
        if planned:
            place = own if own in NEAR else place or "kitchen"
        elif said:
            place = said
        elif place is None:
            place = own if own in NEAR else "kitchen"
        elif own in NEAR.get(place, ()):
            place = own
        out.append({**scene, "props": [thing] if thing else [], "location": place})
    # The ending goes back to where it began, so the video loops into itself.
    if len(out) >= 5:
        last = out[-1]
        if not place_of(last.get("narration") or ""):
            last["location"] = out[0]["location"]
        # A whole story in one room gets one believable move just before that.
        if len({s["location"] for s in out}) == 1 and not place_of(out[-2].get("narration") or ""):
            out[-2]["location"] = NEAR[out[0]["location"]][0]
    return out


SIGNS = (("cry", "WON'T STOP CRYING"), ("cold", "HAS A COLD"), ("leaves", "IS GROWING LEAVES"), ("follow", "FOLLOWED YOU HOME"),
         ("suitcase", "HAS MOVED IN"), ("chair", "IS YOUR NEW BOSS"), ("soaked", "IS SOAKED"), ("ticket", "GOT A TICKET"))


def headline(line):
    """The opening words as a sign in the very first frame, for people scrolling with the sound off."""
    # "If you slam the fridge door and it starts crying, ..." -> YOUR FRIDGE / STARTS CRYING
    plan = re.match(r"^(?:what to do )?if you (.+?) and (?:it|it's|it’s) ?(.+?)(?:[,.?!]|$)", str(line).strip(), flags=re.I)
    named = mentioned(plan[1]) if plan else []
    if named:
        result = next((sign for word, sign in SIGNS if word in plan[2].lower()), " ".join(plan[2].split()[:3]).upper())
        said = {"bin": "WHEELIE BIN", "alarm_clock": "ALARM CLOCK", "shopping_bag": "SHOPPING", "mug": "TEA", "milk": "MILK", "vending_machine": "VENDING MACHINE", "door": "FRONT DOOR"}
        name = said.get(named[0], named[0].replace("_", " ").upper())
        return ("YOUR " + name if len(name) < 11 else name) + "\n" + result
    words = re.sub(r"^what to do if\s+(?:the |a |an )?", "", str(line).strip(), flags=re.I).rstrip(".?! ").split()
    out = []
    for w in words:
        if len(" ".join([*out, w])) > 21:
            break
        out.append(w)
    loose = {"asks", "decides", "keeps", "the", "a", "an", "and", "but", "or", "to", "of", "in", "on", "at", "for", "with", "that", "is", "are", "says", "again", "nobody", "who", "your", "it", "there's", "you", "from", "when", "because", "while"}
    while len(out) > 2 and out[-1].lower().replace("’", "'") in loose:
        out.pop()
    if len(" ".join(out)) <= 12 or len(out) < 2:
        return " ".join(out).upper()
    cut = min(range(1, len(out)), key=lambda i: abs(len(" ".join(out[:i])) - len(" ".join(out[i:]))))
    return (" ".join(out[:cut]) + "\n" + " ".join(out[cut:])).upper()


def cues(scenes):
    """When each thing makes its noise: as it first appears, and at the big moment."""
    out, heard = [], set()
    for scene in scenes:
        start, thing = float(scene.get("start_seconds", 0)), next(iter(scene.get("props") or []), None)
        if thing and thing not in heard:
            out.append((start + .12, thing))
            heard.add(thing)
    # What has happened to it makes a noise too, once near the start and once when it gets out of hand.
    voice = {"cry": "cry", "ill": "sneeze", "wet": "drip", "ticket": "ticket", "case": "suitcase", "tie": "type", "sprout": "leaves", "collar": "bark"}
    signed = [s for s in scenes if s.get("sign") in voice]
    for scene in signed[:1] + signed[4:5]:
        out.append((float(scene.get("start_seconds", 0)) + 1.05, voice[scene["sign"]]))
    for scene in scenes:
        place = {"counter": "bell", "crowd": "crowd", "bath": "splash", "line": "leaves", "pot": "thud"}.get(scene.get("staging"))
        if place:
            out.append((float(scene.get("start_seconds", 0)) + .2, place))
    big = max((i for i, s in enumerate(scenes) if effects(s.get("narration") or "")), key=lambda i: (scenes[i].get("scene_type") == "escalation", i), default=None)
    if big is not None:
        moment = scenes[big]["start_seconds"] + scenes[big]["actual_seconds"] * .4
        out += [(moment + (.5 if fx == "swarm" else 0), fx) for fx in effects(scenes[big]["narration"])]
    return sorted(out)


def build(name, api, col, root):
    """Model one object around the origin, standing on z=0. Returns its resting height."""
    import bpy
    import people

    def finish(o, colour, rough, edge=0.):
        o.data.materials.clear()
        o.data.materials.append(people._material(colour, rough))
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        if edge:
            b = o.modifiers.new("Soft edge", "BEVEL")
            b.width, b.segments = edge, 5
            b.harden_normals = False
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(42))
        return o

    def box(at, size, colour, edge=.03, rough=.38, tilt=(0, 0, 0)):
        o = finish(api.box(name, col, root, at, size, "steel", 0), colour, rough, min(edge, min(size) * .45))
        o.rotation_euler = tilt
        return o

    def tube(at, radius, depth, colour, rough=.35, turn=(0, 0, 0), top=None, edge=.012):
        return finish(api.cylinder(name, col, root, at, radius, depth, "steel", 48, turn, top), colour, rough, edge)

    def ring(at, big, small, colour, turn=(0, 0, 0), part=1., rough=.3):
        n, k = 40, 12
        v, f = [], []
        steps = n if part >= 1 else n + 1
        for i in range(steps):
            a = i / n * math.tau * part
            for j in range(k):
                b = j / k * math.tau
                v.append(((big + small * math.cos(b)) * math.cos(a), (big + small * math.cos(b)) * math.sin(a), small * math.sin(b)))
        for i in range(n):
            for j in range(k):
                i2 = (i + 1) % steps
                f.append((i * k + j, i2 * k + j, i2 * k + (j + 1) % k, i * k + (j + 1) % k))
        o = finish(api.mesh(name, col, root, v, f, "steel", at), colour, rough)
        o.rotation_euler = turn
        return o

    def slab(points, y0, y1, colour, edge=.02, rough=.4):
        """A flat outline (x, z) given thickness."""
        n = len(points)
        v = [(x, y0, z) for x, z in points] + [(x, y1, z) for x, z in points]
        f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        return finish(api.mesh(name, col, root, v, f, "steel"), colour, rough, edge)

    flat = (math.pi / 2, 0, 0)
    if name == "alarm_clock":
        tube((0, 0, .36), .3, .2, "e3172b", turn=flat, edge=.04)
        tube((0, -.105, .36), .245, .02, "fff8e8", turn=flat)
        for i in range(12):
            a = i * math.tau / 12
            box((.2 * math.sin(a), -.12, .36 + .2 * math.cos(a)), (.02, .012, .05 if i % 3 == 0 else .03), "2a2233", .004, tilt=(0, a, 0))
        box((-.045, -.128, .41), (.035, .014, .15), "2a2233", .006, tilt=(0, -.7, 0))
        box((.05, -.132, .39), (.025, .014, .19), "e3172b", .006, tilt=(0, .95, 0))
        for x in (-1, 1):
            o = api.dome(name, col, root, (x * .19, 0, .63), .125, .1, "gold")
            finish(o, "ffc61a", .22)
            o.rotation_euler.y = x * .5
            box((x * .19, 0, .06), (.05, .07, .15), "2a2233", .02, tilt=(0, -x * .45, 0))
        box((0, 0, .73), (.05, .05, .14), "2a2233", .015)
        ring((0, 0, .72), .1, .018, "2a2233", flat, .5)
    elif name == "fridge":
        box((0, 0, .98), (.86, .7, 1.9), "8fe0d0", .09, .28)
        box((0, -.37, .66), (.8, .07, 1.2), "a9ebde", .06, .25)
        box((0, -.37, 1.6), (.8, .07, .56), "a9ebde", .06, .25)
        for z, h in ((.98, .42), (1.5, .24)):
            box((-.3, -.45, z), (.05, .06, h), "f4f6f8", .02, .15)
        box((.14, -.415, 1.03), (.2, .012, .24), "fff6d8", .004, .8, (0, .08, 0))
        for x, z, c in ((.14, 1.13, "e3172b"), (.05, 1.62, "ffd21f"), (.24, 1.7, "ff5fa2")):
            tube((x, -.42, z), .035, .03, c, turn=flat, edge=.01)
        for x in (-.3, .3):
            box((x, 0, .02), (.12, .5, .06), "2a2233", .02)
    elif name == "milk":
        box((0, 0, .27), (.32, .32, .54), "fdfdf8", .025, .3)
        box((0, 0, .17), (.326, .326, .2), "2f7fe0", .02, .3)
        slab([(-.16, .53), (.16, .53), (.02, .7), (-.02, .7)], -.155, .155, "fdfdf8", .015, .3)
        box((0, 0, .73), (.035, .31, .09), "2f7fe0", .01, .3)
        tube((.095, -.02, .64), .045, .06, "e3172b", turn=(0, .85, 0))
        o = api.text("milk label", col, root, "MILK", (0, -.168, .38), .13)
        o.data.materials.clear()
        o.data.materials.append(people._material("1d4fa8", .5))
    elif name == "sandwich":
        crust = [(-.34, 0), (.34, 0), (.36, .1), (-.36, .1)]
        for z, colour, grow, wobble in ((0, "d99a4e", 1, 0), (.1, "5fc04a", 1.1, .03), (.15, "ffcf3a", 1.05, 0), (.2, "ff8fa0", 1.06, .02), (.26, "e8412f", .95, 0), (.31, "5fc04a", 1.1, .03), (.36, "d99a4e", 1, 0)):
            thick = .1 if colour == "d99a4e" else .055
            box((0, 0, z + thick / 2), (.66 * grow, .5 * grow, thick), colour, .045 if thick > .06 else .02, .7 if thick > .06 else .4, (wobble, wobble, 0))
        tube((.1, 0, .56), .012, .3, "c98a52", edge=.003)
        tube((.1, 0, .7), .05, .09, "7fbf3f", edge=.03)
    elif name == "crisps":
        box((0, 0, .34), (.46, .2, .56), "e3172b", .095, .22)
        for z in (.05, .64):
            box((0, 0, z), (.47, .04, .07), "b80f22", .012, .3)
        tube((0, -.098, .37), .15, .03, "ffd21f", turn=flat, edge=.012)
        o = api.text("crisps label", col, root, "CRISPS", (0, -.125, .37), .09)
        o.data.materials.clear()
        o.data.materials.append(people._material("b80f22", .5))
        for x, z, a in ((-.42, .03, .3), (.4, .035, -.4), (.33, .03, 1.)):
            tube((x, -.16, z), .085, .02, "ffc94a", .6, (.2, a * .3, a), edge=.006)
    elif name == "glue_stick":
        tube((0, 0, .27), .13, .5, "ffd21f", edge=.02)
        tube((0, 0, .06), .14, .12, "e3172b", edge=.02)
        tube((0, 0, .57), .105, .14, "fffdf5", .25, edge=.03)
        tube((.34, -.04, .13), .14, .26, "e3172b", edge=.03)
        o = api.text("glue label", col, root, "GLUE", (0, -.14, .32), .1)
        o.data.materials.clear()
        o.data.materials.append(people._material("e3172b", .5))
    elif name == "mug":
        tube((0, 0, .22), .2, .42, "ff5fa2", .22, edge=.02)
        tube((0, 0, .425), .175, .02, "6b3a1e", .15)
        ring((.23, 0, .23), .11, .032, "ff5fa2", flat, rough=.22)
    elif name == "kettle":
        tube((0, 0, .03), .25, .06, "2a2233", .4, edge=.02)
        tube((0, 0, .25), .24, .4, "3fc1c9", .2, top=.17, edge=.03)
        tube((0, 0, .465), .165, .04, "2a2233", .3, edge=.015)
        tube((0, 0, .51), .045, .06, "e3172b", .3, edge=.015)
        tube((-.26, 0, .33), .035, .2, "3fc1c9", .2, (0, -.95, 0), top=.055)
        ring((.21, 0, .28), .15, .034, "2a2233", flat, rough=.35)
    elif name == "toaster":
        box((0, 0, .26), (.72, .38, .46), "ff6b4a", .12, .2)
        box((0, 0, .03), (.66, .34, .06), "2a2233", .02)
        for y in (-.08, .08):
            box((0, y, .5), (.5, .07, .02), "2a2233", .008)
            box((0, y, .56), (.4, .05, .26), "d99a4e", .024, .75)
        box((.38, 0, .34), (.05, .1, .05), "2a2233", .015)
        tube((.2, -.2, .16), .045, .04, "fff6e0", turn=flat)
    elif name == "bread":
        box((0, 0, .17), (.72, .36, .32), "d99a4e", .1, .75)
        box((0, 0, .31), (.76, .4, .2), "b8712c", .095, .7)
        for x in (-.22, 0, .22):
            box((x, 0, .405), (.035, .3, .03), "f0c98a", .012, .8, (0, 0, .35))
    elif name == "bank_card":
        tilt = (.16, 0, -.12)
        box((0, 0, .27), (.78, .035, .5), "5b3df5", .016, .25, tilt)
        box((-.2, -.045, .33), (.13, .02, .1), "ffd21f", .008, .2, tilt)
        for i in range(4):
            box((-.23 + i * .155, -.062 + i * .017, .2), (.11, .012, .03), "e9e4ff", .005, .4, tilt)
        for x, c in ((.2, "ff4b3e"), (.27, "ffb01f")):
            tube((x, -.035 - .01 * (x > .22), .11), .055, .016, c, turn=(math.pi / 2 + .16, 0, -.12), edge=.004)
    elif name in ("phone", "tablet", "laptop"):
        import devices
        return devices.build(name, col, root)
    elif name == "cash":
        for i in range(5):
            box((.012 * (i % 2), 0, .05 + i * .075), (.68, .36, .065), ("4fbf67", "63cf79")[i % 2], .012, .6, (0, 0, (i % 3 - 1) * .05))
        box((0, 0, .2), (.13, .375, .39), "fff6e0", .01, .6)
        for i in range(4):
            tube((.47, -.06, .03 + i * .05), .1, .045, "ffc61a", .2, edge=.01)
    elif name == "keys":
        ring((0, 0, .56), .15, .022, "d7dde6", flat, rough=.15)
        for x, a, c in ((-.1, .28, "ffc61a"), (.1, -.25, "cfd8e3")):
            ring((x * 1.2, -.02, .36), .075, .032, c, flat, rough=.2)
            box((x * 1.9, -.02, .15), (.05, .035, .3), c, .01, .2, (0, a, 0))
            for k in (0, .07):
                d = -.12 + k
                box((x * 1.9 + d * math.sin(a) + .04 * math.cos(a), -.02, .15 + d * math.cos(a) - .04 * math.sin(a)), (.06, .035, .035), c, .006, .2, (0, a, 0))
    elif name == "shopping_bag":
        box((0, 0, .32), (.56, .3, .62), "ff9f1c", .03, .5)
        for y in (-.12, .12):
            ring((0, y, .62), .13, .018, "fff6e0", flat, .5)
        box((-.14, 0, .7), (.12, .14, .24), "d99a4e", .04, .7, (0, -.2, 0))
        tube((.13, .02, .69), .07, .2, "5fc04a", edge=.03)
        tube((0, -.152, .32), .12, .012, "fff6e0", turn=flat, edge=.004)
    elif name == "letter":
        tilt = (.14, 0, .08)
        box((0, 0, .27), (.78, .04, .52), "fffaf0", .014, .6, tilt)
        o = slab([(-.38, .52), (.38, .52), (0, .22)], -.055, -.03, "f1e3c8", .006, .6)
        o.rotation_euler = tilt
        tube((0, -.085, .27), .06, .03, "e3172b", turn=(math.pi / 2 + .14, 0, 0), edge=.01)
    elif name == "bin":
        tube((0, 0, .5), .36, .98, "3aa66b", top=.42, edge=.02)
        tube((0, 0, 1.03), .47, .1, "2c8755", edge=.04)
        ring((0, 0, 1.08), .1, .025, "f4f6f8", flat, .5)
        for i in range(12):
            a = i / 12 * math.tau
            box((.4 * math.sin(a), -.4 * math.cos(a), .52), (.035, .03, .78), "2c8755", .01, tilt=(.06 * math.cos(a), .06 * math.sin(a), a))
    elif name in ("bus", "car"):
        tall = name == "bus"
        body, w, h = ("e3172b", 1.0, .62) if tall else ("2f7fe0", .9, .2)
        box((0, 0, .12 + h / 2), (w, .38, h), body, .07, .2)
        if tall:
            for z in (.3, .6):
                for i in range(4):
                    box((-.33 + i * .22, -.19, z), (.17, .03, .15), "bfe9ff", .012, .12)
            box((0, -.195, .45), (.96, .02, .05), "fff6e0", .008)
        else:
            box((-.03, 0, .4), (.5, .34, .24), body, .085, .2)
            for x in (-.15, .09):
                box((x, -.165, .41), (.2, .03, .15), "bfe9ff", .012, .12)
            tube((-.44, -.1, .24), .04, .04, "fff2b0", turn=(0, math.pi / 2, 0))
        for x in (-.28, .28):
            for y in (-.17, .17):
                tube((x, y, .11), .11, .1, "20222c", .7, flat, edge=.02)
                tube((x, y * 1.33, .11), .05, .02, "e8edf2", .3, flat, edge=.004)
    else:
        raise ValueError("Unknown everyday object")
    return 0.
