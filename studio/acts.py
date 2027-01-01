"""Pictures of exactly what is being said, over the top and straight away. Each one shows one thing happening.

A line is cut into a few of these (beats.py), so every few words get their own picture, with its own sound at the
moment it happens. steps.py holds the ones where the thing is treated like something else; these are the verbs.
"""
import math
import random
import re
from pathlib import Path

# name: (what you see, words that ask for it, where, [(sound, how far through the picture it is heard)])
ACTS = {
    "feed": ("he holds food out and the thing lunges and gobbles it", r"feed\w*|gives? it|share\w*|snacks?|treats?|crisps|eats?|eaten|gobbl\w*", "street", [("crunch", .22), ("crunch", .5), ("crunch", .78)]),
    "follow": ("he walks home and the thing hops along right behind him", r"follow\w*|behind you|all the way home|tags? along", "street", [("footsteps", .02), ("boing", .3), ("boing", .65)]),
    "chase": ("someone runs for their life with the thing bounding after them", r"chas\w*|runs? after|escap\w*|get away", "street", [("footsteps", .02), ("gasp", .1), ("boing", .5)]),
    "bark": ("the thing goes nose to nose with something and shouts at it", r"bark\w*|growl\w*|shouts? back|argu\w*|has a go", "kitchen", [("voice", .12), ("voice", .5), ("voice", .8)]),
    "flood": ("the thing cries so hard it floods the floor and he needs an umbrella", r"cry\w*|cries|crying|sobs?|tears|floods?|weep\w*", "kitchen", [("cry", .02), ("splash", .4)]),
    "sneeze": ("the thing does an enormous sneeze and blows him back", r"sneez\w*|colds?|flu|poorly|blows? its nose|tissues?", "kitchen", [("sneeze", .3), ("whoosh", .42)]),
    "grow": ("the thing swells up until it towers over him", r"grow\w*|grown|bigger|taller|huge|enormous|size of|swell\w*|sizes too big", "street", [("boing", .12), ("boing", .4), ("thud", .75)]),
    "shrink": ("the thing shrinks to nothing while he stares", r"shr[iau]nk\w*|smaller|tiny|little one", "kitchen", [("squeak", .2), ("pop", .8)]),
    "multiply": ("one becomes loads, popping up all round him", r"dozens?|hundreds|more of them|others|another \w+|friends|mates|family|cousins|hired|spread|(?:six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|twenty|thirty|forty|fifty)\b", "street", [("pop", .1), ("pop", .28), ("pop", .46), ("pop", .64), ("pop", .82)]),
    "slam": ("he whacks the thing and it shakes and sees stars", r"slam\w*|kick\w*|hit\w*|whack\w*|punch\w*|bang\w*|smack\w*|thump\w*", "kitchen", [("slam", .3), ("bell", .42)]),
    "throw": ("he throws the thing across the room", r"throw\w*|threw|chuck\w*|lob\w*|toss\w*|launch\w*", "field", [("whoosh", .28), ("break", .85)]),
    "shout": ("he bellows at the thing and it is blown back by the noise", r"shout\w*|yell\w*|scream\w*|bellow\w*|tell it off|swear\w*", "kitchen", [("gasp", .1), ("boing", .35)]),
    "hide": ("he hides behind a box while the thing looks for him", r"hid\w*|hiding|sneak\w*|quietly|avoid\w*|pretend\w*|ignore\w*", "bedroom", [("squeak", .3), ("footsteps", .5)]),
    "run": ("he picks the thing up and legs it", r"runs?|running|leg it|grab\w*|hurry|quick\w*|rush\w*", "street", [("footsteps", .02), ("gasp", .3)]),
    "call": ("he is on the phone about it, pacing", r"ring\w*|rang|phones? (?:the|your|up)|calls?|calling|on hold", "kitchen", [("phone", .05)]),
    "queue": ("a long queue of people, every one of them holding the same thing", r"queue\w*|wait\w* (?:room|in line)|line of people|people with theirs|parents|visitors", "station", [("crowd", .05)]),
    "knock": ("a knock, and there it is on the doorstep", r"knock\w*|doorstep|front door|turns? up|arriv\w*|moves? in|moved in|comes? (?:round|to stay)|at the door", "street", [("door", .08), ("door", .22), ("squeak", .5)]),
    "rain": ("a cloud opens right over the thing and soaks it", r"rain\w*|soaked|soaking|drenched|wet|pour\w*|puddle", "street", [("storm_cloud", .02), ("drip", .4), ("drip", .7)]),
    "pay": ("his money flies out of his hands", r"pay\w*|paid|money|quid|pounds?|£\d+|fine[sd]?|bills?|rent|cash|cost\w*", "station", [("cash", .1), ("paper", .45)]),
    "boom": ("the thing goes off like a bomb and bits fly everywhere", r"explod\w*|bang|burst\w*|blows? up|goes off|blew|smash\w*", "kitchen", [("slam", .35), ("break", .4)]),
    "sit": ("the thing is sat in his chair like it owns it", r"sat|sits?|sitting|your chair|its chair|seat|settee|sofa", "station", [("thud", .12), ("squeak", .3)]),
    "push": ("he shoves the thing along with all his weight", r"push\w*|shov\w*|heav\w*|move it|shift it|back to the shop|take it back", "street", [("squeak", .15), ("squeak", .5), ("squeak", .82)]),
    "drop": ("the thing falls out of the sky and hits the floor", r"drop\w*|falls?|fell|lands?|tip\w* over", "street", [("whoosh", .05), ("splash", .4)]),
    "says": ("somebody leans in and says it, with the words in a bubble", r"says?|said|asks?|asked|tells? you|told|shout\w* through|calls? through", "", [("pop", .1)]),
    "wants": ("the thing asks him for something, with the words in a bubble", r"ask(?:s|ed|ing)? (?:you )?for|wants?|wanting|demand\w*|beg(?:s|ging)?\b|order(?:s|ing)", "street", [("voice", .08), ("pop", .14)]),
    "day": ("a page is torn off a giant calendar", r"mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|sundays?|next week|weekend|tomorrow", "", [("paper", .3)]),
    "hug": ("he gives the thing a great big hug", r"hug\w*|cuddl\w*|love\w*|comfort\w*|cheer it up|pat\b|stroke\w*", "bedroom", [("squeak", .25)]),
    "dig": ("the thing is nose down in the garden digging, with soil flying everywhere", r"digs?|digging|dug|holes?|bur(?:y|ies|ied)|flowerbeds?|(?:up|in) (?:the|your) garden", "field", [("leaves", .08), ("thud", .36), ("leaves", .6)]),
    "floor": ("the thing has the whole bed and he is flat out on the floor beside it", r"(?:take|have|on|sleep on) (?:the|your) (?:floor|sofa|settee|edge)|floor", "bedroom", [("thud", .06), ("squeak", .45)]),
    "fly": ("the thing floats off up into the sky and he hangs on", r"float\w*|fl(?:y|ies|ew)\b|takes? off|away it goes|gone", "field", [("whoosh", .1), ("gasp", .35)]),
}
KINDS = {k: v[0] for k, v in ACTS.items()}
PAIRS = ("feed", "bark", "flood", "drop", "wants")  # these can show a second thing as well
SOUNDS = {k: v[3] for k, v in ACTS.items()}
PLACE = {k: v[2] for k, v in ACTS.items() if v[2]}
FONT = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "LilitaOne-Regular.ttf"


def out(t):
    """Quick at first, then settles."""
    t = min(1., max(0., t))
    return 1 - (1 - t) ** 3


def boing(t):
    """0 to 1 with a springy overshoot."""
    t = min(1., max(0., t))
    return 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2


def letters(col, words, size, colour="15121f", parent=None, wide=None):
    import bpy
    import people
    d = bpy.data.curves.new("Type.sign", "FONT")
    d.body, d.size, d.extrude, d.align_x, d.align_y = words, size, size * .04, "CENTER", "CENTER"
    if FONT.is_file():
        d.font = bpy.data.fonts.load(str(FONT), check_existing=True)
    d.materials.append(people._material(colour, .6))
    o = bpy.data.objects.new("Type.sign", d)
    col.objects.link(o)
    o.rotation_euler.x = math.pi / 2
    o.parent = parent
    bpy.context.view_layer.update()
    if wide and o.dimensions.x > wide:
        o.scale = (wide / o.dimensions.x,) * 3
    return o


def wrap(words, width=15):
    rows, row = [], ""
    for w in words.split():
        if row and len(row) + len(w) + 1 > width:
            rows.append(row)
            row = w
        else:
            row = f"{row} {w}".strip()
    return "\n".join([*rows, row])


ROOM = {"grow": 1.3, "throw": 1.55, "drop": 1.45, "fly": 1.15, "queue": 1.3, "hug": 1.2, "says": 1.22, "wants": 1.22, "day": 1.25, "floor": 1.12, "multiply": 1.25}  # how far back each picture needs to be on a tall screen


def build(kind, c):
    """(update, cameras), just like steps.build. c may hold a second thing under "other"."""
    update, cams = _build(kind, c)
    back = ROOM.get(kind, 1.38)
    return update, [(tuple(a + (e - a) * back for e, a in zip(eye, aim)), aim, lens, roll) for eye, aim, lens, roll in cams]


def wanted(spec):
    """What it is asking for, in its own words: 'asking for a bag of crisps' becomes 'A bag of crisps.'"""
    if spec.get("quote"):
        return spec["quote"]
    said = re.search(rf"\b(?:{ACTS['wants'][1]})\s+(.+)", str(spec.get("narration") or ""), re.I)
    ask = " ".join(said[1].split()[:7]).strip(" ,.?!'\"") if said else ""
    return ask[:1].upper() + ask[1:] + "!" if ask else "Oi!"


def _build(kind, c):
    import bpy
    import people
    from steps import _between as between, _tube as tube
    col, host, prop, place, person, box, parts, w, d, h = (c[k] for k in ("col", "host", "prop", "place", "person", "box", "parts", "w", "d", "h"))
    spec, rng, other, seconds = c["spec"], random.Random(len(kind) + int(c["spec"].get("shot", 0))), c.get("other"), c["seconds"]
    movers = parts.setdefault("movers", [])
    guest_name = spec.get("who") or "dame"

    def fit(wide, tall, deep=9):
        return min(wide / w, tall / h, deep / max(d, .01))

    def stand(at, angle=0):
        host.location, host.rotation_euler.z = at, math.radians(angle)
        host["base_location"] = tuple(at)

    def walk(x, y=0., angle=None):
        host.location = (x, y, 0)
        host["base_location"] = (x, y, 0)
        if angle is not None:
            host.rotation_euler.z = math.radians(angle)

    def ball(name, colour, size, rough=.4):
        o = people._ball(name, col, None, (0, 0, -9), (size,) * 3, colour, rough, 14)
        movers.append(o)
        return o

    def second(at, k, turn=(0, 0, 0)):
        """The other thing in the picture, or None when the line only has one."""
        if other:
            from mathutils import Euler, Vector
            o, (ow, od, oh), mid = other
            s = min(k / ow, k / oh)
            o.scale, o.rotation_euler = (s,) * 3, turn
            o.location = Vector(at) - Euler(turn).to_matrix() @ (Vector(mid) * s)
        return bool(other)

    def rings(colour):
        """Noise you can see: three hoops that spread out from whoever is making it."""
        made = []
        for _ in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.045, major_segments=40, minor_segments=8, location=(0, 0, -9))
            o = bpy.context.object
            for home in list(o.users_collection):
                home.objects.unlink(o)
            col.objects.link(o)
            o.name = "noise ring"
            o.data.materials.append(people._material(colour, .4))
            made.append(o)
            movers.append(o)

        def show(sec, start, way, on=True):
            for n, o in enumerate(made):
                p = (sec * 1.7 + n / 3) % 1
                o.location = (start[0] + way * p * .75, start[1], start[2]) if on else (0, 0, -9)
                o.rotation_euler = (0, math.pi / 2, 0)
                o.scale = ((.08 + .3 * p) * (1 if on else .001),) * 3
        return show

    front = [((0, -4.3, 1.25), (0, 0, 1.0), 40, 0), ((1.5, -3.0, 1.35), (0, 0, 1.0), 40, 3), ((-1.5, -3.0, .8), (0, 0, 1.0), 40, -3)]

    if kind == "feed":
        k = fit(1.0, 1.25, .8)
        stand((-.75, -.1, 0), 66)
        treat = None if other else box(col, "treat", (0, 0, 0), (.16, .07, .13), "f0a030", .03)
        crumbs = [ball("crumb", "e9b45a", .035) for _ in range(9)]
        spots = [(rng.uniform(-.25, .25), rng.uniform(-.2, .1), rng.uniform(.5, 1)) for _ in crumbs]

        def update(i, sec, t):
            bite = max(0, math.sin(sec * 9)) ** 2
            place(prop, (.45 - .16 * bite, -.1, h * k / 2 + .05 * bite), k * (1 + .05 * bite), (0, -.2 * bite, -.35))
            hand = (-.2, -.2, .98)
            if not second((-.1, -.24, 1.02), .3):
                treat.location = (-.12, -.24, 1.03)
            for o, (x, y, z) in zip(crumbs, spots):
                p = (sec * 1.9 + z) % 1
                o.location = (.08 + x * p, -.25 + y, 1.0 + .35 * p - 1.2 * p * p)
            return {"R": hand, "L": (-.3, -.05, .95)}, (math.radians(6), math.radians(8))
        if treat:
            movers.append(treat)
        return update, [((.05, -3.7, 1.2), (.05, 0, .92), 40, 0), ((1.6, -2.2, 1.25), (-.05, -.1, .95), 42, 3), ((-1.2, -2.6, .7), (.2, 0, .9), 40, -4)]

    if kind in ("follow", "chase", "run", "push"):
        c["shot"]["stage_walk"] = True
        if kind == "follow":
            k = fit(.95, 1.05, .9)

            def update(i, sec, t):
                x = .1 + .7 * t
                walk(x, 0, 84)
                hop = abs(math.sin(sec * 7))
                place(prop, (x - 1.0, -.05, h * k / 2 + .2 * hop), k * (1, 1)[0], (0, .16 * math.cos(sec * 7), .35))
                return None, (0, math.radians(-46) if .35 < t < .8 else 0)
            return update, [((-.1, -4.6, 1.05), (-.05, 0, .92), 38, 0), ((2.6, -2.8, 1.2), (.1, 0, .95), 40, 3), ((-1.9, -3.0, .5), (0, 0, .95), 38, -4)]
        if kind == "chase":
            k = fit(1.1, 1.2, 1)
            runner = person(guest_name, (.7, 0, 0), math.radians(88))
            parts.setdefault("walkers", set()).add(runner)
            movers.append(runner)
            stand((-1.3, .75, 0), 40)
            c["shot"]["stage_walk"] = False

            def update(i, sec, t):
                x = -.1 + 1.0 * t
                runner.location = (x + .55, -.1, .05 * abs(math.sin(sec * 9)))
                hop = abs(math.sin(sec * 8))
                place(prop, (x - .55, -.1, h * k / 2 + .26 * hop), k, (0, .3 * math.cos(sec * 8), .3))
                parts["hands"] = {runner: {"L": (x + .85, -.3, 1.45 + .1 * math.sin(sec * 14)), "R": (x + .85, .1, 1.45 - .1 * math.sin(sec * 14))}}
                return None, (0, math.radians(14))
            return update, [((.35, -4.6, 1.05), (.3, 0, .92), 38, 0), ((2.9, -2.4, .7), (.4, 0, .95), 40, 4), ((-1.6, -3.2, 1.9), (.4, 0, .8), 38, -4)]
        if kind == "run":
            k = min(.8 / max(w, h), .6 / max(d, .01))

            def update(i, sec, t):
                x = -.6 + 1.3 * t
                walk(x, 0, 80)
                z = 1.0 + .05 * abs(math.sin(sec * 11))
                place(prop, (x + .42, -.12, z), k, (.1 * math.sin(sec * 11), .15, .2))
                return {"L": (x + .3, .12, z - .1), "R": (x + .3, -.34, z - .1)}, (math.radians(4), math.radians(-40) if t > .5 else 0)
            return update, [((.05, -4.5, 1.05), (.1, 0, .95), 40, 0), ((2.7, -2.5, 1.0), (.2, 0, .98), 40, 4), ((-1.8, -2.9, .5), (.1, 0, .98), 38, -4)]
        k = fit(1.25, 1.55, 1.1)

        def update(i, sec, t):  # push
            x = -.85 + .4 * t + .03 * math.sin(sec * 8)
            walk(x, 0, 88)
            edge = x + .62
            place(prop, (edge + w * k / 2, 0, h * k / 2), k, (0, .05 * math.sin(sec * 8), 0))
            return {"L": (edge - .02, .16, 1.02), "R": (edge - .02, -.16, 1.02)}, (math.radians(14), 0)
        return update, [((.05, -4.5, 1.15), (.05, 0, .9), 38, 0), ((-2.4, -2.6, 1.3), (.2, 0, .9), 40, -3), ((2.2, -3.0, .5), (0, 0, .9), 38, 4)]

    if kind == "bark":
        k = fit(.95, 1.2, .8)
        stand((-.95, .75, 0), 30)
        show = rings("ffd21f")
        rival = None if other else person(guest_name, (.72, 0, 0), math.radians(-75))

        def update(i, sec, t):
            jab = max(0, math.sin(sec * 8)) ** 3
            place(prop, (-.4 + .16 * jab, -.1, h * k / 2 + .06 * jab), k * (1 + .06 * jab), (0, .16 * jab, .35))
            second((.72 + .06 * jab, -.1, .5), 1.0, (0, .1 * jab, -.3))
            show(sec, (-.02, -.25, h * k * .62), 1)
            if rival:
                parts["hands"] = {rival: {"L": (.55, -.12, 1.35), "R": (.62, .16, 1.38)}}
            return None, (0, math.radians(12))
        return update, [((.1, -4.0, 1.05), (.1, 0, .85), 40, 0), ((-1.7, -2.6, .8), (.2, 0, .85), 40, -4), ((1.7, -2.7, 1.1), (0, 0, .85), 40, 4)]

    if kind == "flood":
        k = fit(1.0, 1.3, .8)
        stand((-.78, .1, 0), 52)
        water = box(col, "flood", (0, 0, .02), (7, 5, .04), "4fb4ff", 0, .06)
        movers.append(water)
        drops = [ball("tear", "7cc8ff", .075, .08) for _ in range(26)]
        aim = [(rng.choice((-1, 1)), rng.uniform(.5, 1.15), rng.random(), rng.uniform(-.35, .1)) for _ in drops]

        def update(i, sec, t):
            shake = .03 * math.sin(sec * 26)
            place(prop, (.35 + shake, 0, h * k / 2), k, (0, shake, -.25))
            for o, (side, far, phase, y) in zip(drops, aim):
                p = (sec * 1.5 + phase) % 1
                o.location = (.35 + side * (.1 + far * p), -.3 * k + y * p - .15, h * k * .68 + 1.0 * p - 1.9 * p * p)
            water.location.z = .02 + .34 * out(t * 1.1)
            second((-.72, -.05, 1.62), .8)
            return {"R": (-.62, -.22, 1.28)} if other else {"L": (-.6, -.2, 1.5), "R": (-.42, -.25, 1.42)}, (0, math.radians(4))
        return update, [((.05, -4.2, 1.3), (0, 0, .92), 40, 0), ((1.6, -2.7, 1.2), (.1, 0, .95), 40, 3), ((-1.4, -3.0, .75), (.1, 0, .95), 40, -3)]

    if kind == "sneeze":
        k = fit(1.0, 1.25, .8)
        spray = [ball("spray", "bfe9ff" if n % 3 else "ffffff", rng.uniform(.03, .075), .1) for n in range(34)]
        way = [(rng.uniform(.6, 2.2), rng.uniform(-.5, .5), rng.uniform(-.45, .6)) for _ in spray]
        c["shot"]["stage_walk"] = False

        def update(i, sec, t):
            gather, go = out(t / .3) if t < .3 else 0, max(0., (t - .3) / .7)
            place(prop, (.7 + .1 * gather - (.18 * (1 - go) if go else 0), 0, h * k / 2), k * (1 + .12 * gather), (0, .22 * gather - (.4 * (1 - go) if go else 0), -.35))
            for o, (far, y, z) in zip(spray, way):
                p = out(go)
                o.location = (.35 - far * p, y * p - .15, h * k * .6 + z * p - .35 * go * go) if go else (0, 0, -9)
            back = .55 * out(go * 1.4)
            walk(-.45 - back, 0, 74)
            lift = .9 + .5 * out(go * 2)
            return {"L": (-.35 - back, .3, lift), "R": (-.35 - back, -.3, lift)}, (math.radians(-22) * out(go * 2), 0)
        return update, [((-.05, -4.2, 1.15), (-.05, 0, .95), 40, 0), ((1.9, -2.6, 1.2), (-.2, 0, .95), 40, 4), ((-2.0, -2.7, .8), (.1, 0, .95), 40, -4)]

    if kind in ("grow", "shrink"):
        small, big = fit(.55, .5), fit(2.6, 2.7)
        stand((-.95, -.5, 0), 40)

        def update(i, sec, t):
            if kind == "grow":
                n = min(2.999, t / .85 * 3)
                size = small + (big - small) * (int(n) + boing(n % 1)) / 3
            else:
                size = fit(1.5, 1.6) * (1 - .93 * out(t * 1.15))
            place(prop, (.5, .35, h * size / 2), size, (0, .05 * math.sin(sec * 12), -.25))
            up = min(1, h * size / 2.4)
            return ({"L": (-.8, -.75, 1.45), "R": (-.55, -.75, 1.45)} if kind == "grow" and t > .5 else None), (math.radians(16 - 42 * up), math.radians(-6))
        return update, [((-.35, -4.7, .75), (.15, 0, 1.15), 34, 0), ((-2.2, -2.7, .5), (.25, .2, 1.2), 32, 5), ((1.6, -4.2, 1.7), (.05, 0, 1.0), 35, -3)]

    if kind == "multiply":
        k = fit(.75, .85, .7)
        spots = [(-1.15, -.2), (1.1, -.25), (-.62, .75), (.68, .8), (0, 1.2), (-1.5, .7), (1.5, .75), (-.6, -.62), (.62, -.66), (-1.05, 1.35), (1.05, 1.4), (0, .55)]
        copies = [c["copy"](prop) for _ in spots]
        movers += copies
        half = min(.3, w * k * .45)

        def update(i, sec, t):
            place(prop, (0, -.42, .98), k * .8, (0, .05 * math.sin(sec * 3), 0))
            for n, (o, (x, y)) in enumerate(zip(copies, spots)):
                at = (t - .06 - .07 * n) / .12
                size = k * max(.001, boing(at) if at > 0 else 0)
                place(o, (x, y, h * size / 2 + .06 * abs(math.sin(sec * 6 + n))), size, (0, 0, -x * .3))
            return {"L": (-half, -.4, .95), "R": (half, -.4, .95)}, (0, math.radians(34 * math.sin(sec * 3)))
        return update, [((0, -4.6, 1.6), (0, .1, .85), 38, 0), ((1.7, -3.4, 2.1), (0, .2, .7), 36, 3), ((-1.4, -3.2, .6), (0, .1, .85), 34, -4)]

    if kind == "slam":
        k = fit(1.1, 1.4, .9)
        stand((-.72, -.1, 0), 62)
        stars = [people._sculpt("star", col, None, (0, 0, -9), [((-.07, 0, 0), (.07, 0, 0), .022, .022), ((0, 0, -.07), (0, 0, .07), .022, .022), ((-.045, 0, -.045), (.045, 0, .045), .018, .018), ((-.045, 0, .045), (.045, 0, -.045), .018, .018)], "ffd21f", .3, voxel=.008) for _ in range(6)]
        movers += stars

        def update(i, sec, t):
            hit = t > .3
            since = (t - .3) * seconds
            wild = math.exp(-since * 3.2) * math.sin(since * 38) if hit else 0
            place(prop, (.45 + .1 * wild, 0, h * k / 2), k, (0, .16 * wild, -.3))
            arm = out(t / .3) if not hit else 1
            reach = (-.45 + .5 * arm ** 4, -.18, 1.62 - .55 * arm ** 4) if not hit else (.02 + .04 * wild, -.18, 1.07)
            for n, o in enumerate(stars):
                a = sec * 5 + n * math.tau / 6
                o.location = (.45 + .42 * math.cos(a), .1 + .3 * math.sin(a), h * k + .16 + .04 * math.sin(a * 2)) if hit else (0, 0, -9)
                o.rotation_euler.y = a
            return {"R": reach}, (math.radians(8), 0)
        return update, front

    if kind == "throw":
        k = fit(.75, .7, .6)
        stand((-1.0, 0, 0), 74)

        def update(i, sec, t):
            if t < .28:
                back = out(t / .28)
                at = (-.85 - .2 * back, -.15, 1.25 + .4 * back)
                hands = {"L": (at[0] + .02, at[1] + .22, at[2]), "R": (at[0] + .02, at[1] - .22, at[2])}
                place(prop, at, k)
            else:
                p = (t - .28) / .72
                place(prop, (-.7 + 2.5 * p, -.1 + .7 * p, max(h * k / 2, 1.6 + 1.7 * p - 3.1 * p * p)), k, (0, 9 * p, 2 * p))
                hands = {"L": (-.45, .15, 1.45), "R": (-.45, -.2, 1.45)}
            return hands, (0, 0)
        return update, [((.25, -4.9, 1.25), (.2, 0, 1.15), 38, 0), ((-2.3, -2.7, 1.5), (.3, .1, 1.2), 38, -4), ((2.4, -3.4, .7), (.1, 0, 1.15), 38, 4)]

    if kind == "shout":
        k = fit(1.0, 1.2, .8)
        stand((-.8, 0, 0), 72)
        show = rings("ff5a4f")

        def update(i, sec, t):
            blast = .5 + .5 * math.sin(sec * 11)
            place(prop, (.62 + .28 * out(t), 0, h * k / 2), k, (0, .2 + .06 * blast, -.35))
            show(sec, (-.38, -.12, 1.36), 1)
            return {"L": (-.5, .1, 1.36), "R": (-.5, -.2, 1.36)}, (math.radians(4 + 4 * blast), 0)
        return update, front

    if kind == "hide":
        k = fit(.85, 1.1, .8)
        box(col, "hiding box", (-.6, -.15, .42), (.95, .6, .84), "c98a52", .04)
        box(col, "box tape", (-.6, -.46, .42), (.12, .01, .84), "e9d3a5", .004)
        stand((-.6, .35, -.42), 20)

        def update(i, sec, t):
            peek = .22 * max(0, math.sin(sec * 3.2))
            host.location.z = -.55 + peek
            host["base_location"] = tuple(host.location)
            x = .75 - .35 * math.sin(sec * 1.7)
            place(prop, (x, .1, h * k / 2 + .08 * abs(math.sin(sec * 7))), k, (0, .06 * math.sin(sec * 7), .7 * math.sin(sec * 2.2)))
            return {"L": (-.75, .02, .9), "R": (-.42, .02, .9)}, (0, math.radians(28 * math.sin(sec * 2)))
        return update, [((.05, -4.0, 1.1), (0, 0, .85), 40, 0), ((-1.8, -2.4, 1.2), (-.2, 0, .85), 42, -3), ((1.8, -2.8, .6), (-.05, 0, .85), 40, 4)]

    if kind == "call":
        k = fit(.95, 1.1, .8)
        handset = box(col, "handset", (0, 0, 0), (.075, .03, .17), "1b2348", .015, .2)
        movers.append(handset)

        def update(i, sec, t):
            stand((-.45, -.2, 0), 14 * math.sin(sec * 1.4))
            handset.location = (-.215, -.3, 1.38)
            place(prop, (.55, .35, h * k / 2), k, (0, .03 * math.sin(sec * 3), -.35))
            return {"R": (-.2, -.28, 1.33), "L": (-.75, -.55, 1.1 + .08 * math.sin(sec * 6))}, (math.radians(3), math.radians(-10))
        return update, front

    if kind == "queue":
        k = fit(.5, .5, .4)
        stand((-.9, -.75, 0), 20)
        people_in = [person(n, (0, 0, 0)) for n in ("dame", "beanpole", "grump", "showman")]
        people_in += [c["copy"](people_in[n % 4]) for n in range(4)]
        holds = [c["copy"](prop) for _ in people_in]
        movers += holds
        parts["hands"] = {}
        for n, p in enumerate(people_in):
            p.location, p.rotation_euler.z = (-.25 + .42 * n, -.35 + .48 * n, 0), math.radians(-35)
            p["base_location"] = tuple(p.location)
        parts["still"] = set(people_in[4:])

        def update(i, sec, t):
            place(prop, (-.9, -1.12, 1.0), k)
            hands = {}
            for n, (p, o) in enumerate(zip(people_in, holds)):
                x, y = p.location.x - .2, p.location.y - .3
                z = 1.02 + .02 * math.sin(sec * 3 + n)
                place(o, (x, y, z), k, (0, 0, -.6))
                hands[p] = {"L": (x - .12, y + .08, z), "R": (x + .16, y - .04, z)}
            parts["hands"] = hands
            return {"L": (-1.08, -1.08, .98), "R": (-.72, -1.08, .98)}, (0, math.radians(-30 if t > .4 else 0))
        return update, [((-.6, -4.6, 1.7), (.25, .2, 1.0), 38, 0), ((2.4, -3.6, 1.5), (.25, .4, .95), 38, 3), ((1.7, -3.9, 2.4), (.2, .5, .8), 36, 3)]

    if kind == "knock":
        k = fit(.82, 1.45, .8)
        frame = [box(col, "door frame", (x, .3, 1.05), (.12, .22, 2.1), "fff6e8", .02) for x in (-.62, .62)] + [box(col, "door top", (0, .3, 2.14), (1.36, .22, .12), "fff6e8", .02)]
        for x in (-2.1, 2.1):
            box(col, "house wall", (x, .34, 1.4), (2.85, .14, 2.8), "d97757", .01)
        box(col, "house wall top", (0, .34, 2.5), (1.4, .14, .62), "d97757", .01)
        box(col, "hallway", (0, 1.6, 1.4), (4, .1, 3), "ffd98a", 0)
        door = bpy.data.objects.new("door hinge", None)
        col.objects.link(door)
        door.location = (-.56, .3, 0)
        leaf = box(col, "door leaf", (.56, 0, 1.03), (1.1, .07, 2.05), "2f7bd9", .02, .3)
        leaf.parent = door
        knob = people._ball("knob", col, door, (1.0, -.07, 1.02), (.08, .08, .08), "ffcb1f", .2, 16)
        movers += [door, leaf, knob]
        stand((.95, 1.0, 0), -20)
        del frame

        def update(i, sec, t):
            opened = out((t - .35) / .3)
            door.rotation_euler.z = 1.75 * opened + (.02 * math.sin(sec * 50) if t < .3 else 0)
            place(prop, (0, .1 - .35 * opened * 0 + .25, h * k / 2 + .1 * abs(math.sin(sec * 8)) * opened), k * (.02 + .98 * out((t - .38) / .15)), (0, .05 * math.sin(sec * 8), 0))
            return None, (0, 0)
        return update, [((0, -4.4, 1.25), (0, .2, 1.05), 40, 0), ((1.0, -3.1, .7), (0, .2, 1.0), 36, 3), ((-1.0, -2.9, 1.5), (0, .2, .95), 38, -3)]

    if kind == "rain":
        k = fit(1.0, 1.2, .8)
        stand((-.95, .2, 0), 48)
        puffs = [people._ball("rain cloud", col, None, (0, 0, -9), (s, s * .7, s * .62), "7d8bb0", .9, 24) for s in (.75, .95, .7, .6)]
        movers += puffs
        drops = [people._sculpt("rain", col, None, (0, 0, -9), [((0, 0, 0), (0, 0, .13), .014, .009)], "6cc4ff", .08, voxel=.004) for _ in range(30)]
        movers += drops
        fall = [(rng.uniform(-.55, .55), rng.uniform(-.35, .35), rng.random()) for _ in drops]
        people._ball("puddle", col, None, (.4, -.05, .012), (1.9, 1.3, .03), "4fb4ff", .05, 40)

        def update(i, sec, t):
            place(prop, (.4 + .02 * math.sin(sec * 30), 0, h * k / 2), k, (0, .04 * math.sin(sec * 30), -.25))
            top = max(1.95, h * k + .55)
            for n, (o, (x, y, z)) in enumerate(zip(puffs, ((-.42, 0, 0), (.02, .05, .14), (.45, 0, 0), (.1, -.15, -.08)))):
                o.location = (.4 + x + .03 * math.sin(sec * 2 + n), y, top + z)
            for o, (x, y, phase) in zip(drops, fall):
                p = (sec * 2.4 + phase) % 1
                o.location = (.4 + x, y, (top - .15) * (1 - p))
            return {"L": (-.75, -.15, 1.2), "R": (-.62, -.25, 1.12)}, (math.radians(-8), 0)
        return update, [((0, -4.5, 1.25), (.05, 0, 1.12), 40, 0), ((1.7, -3.1, .8), (.15, 0, 1.1), 38, 4), ((-1.7, -3.0, 1.4), (.15, 0, 1.1), 38, -3)]

    if kind == "pay":
        k = fit(.7, .9, .7)
        stand((-.35, 0, 0), 12)
        notes = [box(col, "note", (0, 0, -9), (.22, .012, .11), ("6fbf73", "e39a5c", "8f76ea")[n % 3], .004) for n in range(22)]
        movers += notes
        way = [(rng.uniform(-1.5, 1.6), rng.uniform(-.7, .5), rng.uniform(.5, 1.5), rng.random(), rng.uniform(-6, 6)) for _ in notes]

        def update(i, sec, t):
            place(prop, (.72, .15, h * k / 2), k, (0, 0, -.3))
            for o, (x, y, z, phase, spin) in zip(notes, way):
                p = (sec * .75 + phase) % 1
                o.location = (-.25 + x * p, -.42 + y * p, 1.12 + z * p * 1.7 - 1.5 * p * p)
                o.rotation_euler = (spin * p, spin * p * .7, spin * .5)
            return {"L": (-.45, -.42, 1.08), "R": (-.12, -.42, 1.08)}, (math.radians(-12), math.radians(20 * math.sin(sec * 3)))
        return update, front

    if kind == "boom":
        k = fit(1.05, 1.25, .8)
        stand((-.95, .1, 0), 60)
        bits = [box(col, "bit", (0, 0, -9), (rng.uniform(.05, .13),) * 3, rng.choice(("ff5a4f", "ffd21f", "ff8a3c", "ffffff")), .015) for _ in range(40)]
        movers += bits
        way = [(rng.uniform(0, math.tau), rng.uniform(.6, 2.2), rng.uniform(.8, 2.6), rng.uniform(-9, 9)) for _ in bits]
        flash = people._ball("blast", col, None, (0, 0, -9), (1, 1, 1), "ffd96b", .9, 32)
        movers.append(flash)

        def update(i, sec, t):
            if t < .35:
                place(prop, (.4 + .04 * math.sin(sec * 60), 0, h * k / 2), k * (1 + .25 * (t / .35) ** 2), (0, .05 * math.sin(sec * 55), -.2))
                flash.location.z = -9
                return None, (0, 0)
            p = (t - .35) / .65
            place(prop, (.4, .1, h * k * .3), k * .6, (.5, .7, .3))
            size = .3 + 1.5 * out(p * 3)
            flash.location, flash.scale = (.4, .2, .8), (size * max(.001, 1 - p * 2.4),) * 3
            for o, (a, far, up, spin) in zip(bits, way):
                o.location = (.4 + math.cos(a) * far * out(p), .1 + math.sin(a) * far * out(p) * .7, max(.05, .8 + up * p - 2.6 * p * p))
                o.rotation_euler = (spin * p, spin * p, 0)
            return {"L": (-.7, .1, 1.5), "R": (-.6, -.25, 1.45)}, (math.radians(-14), 0)
        return update, front

    if kind == "sit":
        for x, z, size in ((.35, .5, (.95, .85, .2)), (.35, 1.02, (.95, .18, 1.0))):
            box(col, "big chair", (x, 0 if z < .9 else .42, z), size, "c93f3a", .08, .7)
        for x in (-.14, .84):
            box(col, "chair arm", (x, 0, .72), (.16, .8, .3), "b23632", .06, .7)
            for y in (-.32, .34):
                between(tube(col, "chair foot", .04, "5b3a24", .5), (x, y, 0), (x, y, .42))
        k = fit(.78, 1.05, .6)
        stand((-.85, -.35, 0), 52)

        def update(i, sec, t):
            fall = max(0, 1 - t / .12)
            settle = math.exp(-sec * 5) * math.sin(sec * 22) * .05
            place(prop, (.35, -.05, .62 + h * k / 2 + .9 * fall * fall + settle), k, (0, .03 * math.sin(sec * 2), .12))
            return {"L": (-.62, -.7, 1.18), "R": (-.42, -.6, 1.12)}, (math.radians(4), math.radians(-6))
        return update, front

    if kind == "dig":
        k = fit(.95, 1.15, .8)
        stand((-.95, .35, 0), 48)
        people._ball("hole", col, None, (.3, -.15, .012), (.95, .6, .02), "3a2415", .95, 40)
        for x, y, size in ((.95, .1, .34), (1.15, -.25, .24), (-.25, .35, .22)):
            people._ball("heap", col, None, (x, y, .03), (size * 1.3, size, size * .8), "6b4226", .95, 24)
        soil = [ball("soil", rng.choice(("6b4226", "553219", "7d5130")), rng.uniform(.03, .085), .95) for _ in range(34)]
        way = [(rng.random(), rng.uniform(.5, 1.5), rng.uniform(1.9, 3.2), rng.uniform(-.5, .3)) for _ in soil]

        def update(i, sec, t):
            dip = abs(math.sin(sec * 7))
            place(prop, (.22 + .05 * dip, -.05, h * k * .44 - .1 * dip), k, (.1, .42 + .2 * dip, .25))
            for o, (phase, far, up, y) in zip(soil, way):
                p = (sec * 1.35 + phase) % 1
                o.location = (.45 + far * p, -.15 + y * p, max(.03, .12 + up * p - 2.9 * p * p))
            return {"L": (-.98, -.12, 1.62), "R": (-.72, .02, 1.62)}, (math.radians(5), 0)
        return update, front

    if kind == "floor":
        for name, at, size, colour in (("bed base", (.05, .62, .26), (2.0, 1.05, .4), "8a5a38"), ("mattress", (.05, .62, .52), (1.94, 1.0, .2), "f7f3ea"),
                                       ("headboard", (-.98, .62, .72), (.12, 1.1, 1.15), "7a4e32"), ("pillow", (-.66, .62, .72), (.4, .74, .22), "ffffff"), ("duvet", (.42, .62, .7), (1.3, 1.08, .26), "3f7fe6")):
            box(col, name, at, size, colour, .06, .8)
        k = fit(.7, .95, .5)
        host.rotation_euler = (math.radians(-90), 0, math.radians(78))
        host.location = (.92, -.62, .2)
        host["base_location"] = tuple(host.location)
        box(col, "tea towel", (.1, -.6, .46), (.52, .5, .05), "ff8a78", .02, .9)

        def update(i, sec, t):
            stretch = .5 + .5 * math.sin(sec * 2.2)
            place(prop, (-.24, .55, .66 + h * k / 2), k * (1 + .03 * stretch), (0, -.2 + .05 * math.sin(sec * 1.6), .1))
            return None, (0, math.radians(-42 if t > .25 else -8))
        return update, [((.15, -3.9, 2.0), (-.02, -.05, .72), 38, 0), ((-1.5, -3.0, 1.5), (-.1, -.05, .7), 38, -3), ((.9, -3.1, 2.7), (-.05, 0, .62), 38, 4)]

    if kind == "drop":
        k = fit(1.0, 1.1, .8)
        stand((-.95, .1, 0), 55)
        splash = [ball("splash", "6cc4ff", rng.uniform(.05, .1), .08) for _ in range(24)]
        way = [(rng.uniform(0, math.tau), rng.uniform(.5, 1.3), rng.uniform(1.6, 3.0)) for _ in splash]
        people._ball("puddle", col, None, (.4, 0, .012), (1.8, 1.3, .03), "4fb4ff", .05, 40)

        def update(i, sec, t):
            p = min(1, t / .38)
            since = max(0., t - .38) * seconds
            bounce = .28 * abs(math.sin(since * 7)) * math.exp(-since * 3)
            place(prop, (.4, 0, h * k / 2 + 3.0 * (1 - p * p) + bounce), k, (.0, 1.4 * (1 - p) + .22, -.2))
            for o, (a, far, up) in zip(splash, way):
                q = min(1, since * 1.5)
                o.location = (.4 + math.cos(a) * far * q, math.sin(a) * far * q * .6, max(-.2, up * q - 3.2 * q * q)) if t > .38 else (0, 0, -9)
            return {"L": (-.75, -.2, 1.5), "R": (-.6, -.3, 1.45)} if t > .3 else None, (math.radians(-20 if t < .3 else 10), 0)
        if other:  # the thing drops something, rather than being dropped
            def update(i, sec, t):
                p = min(1, t / .38)
                since = max(0., t - .38) * seconds
                jolt = .12 * math.exp(-since * 6) * math.sin(since * 30) if t > .38 else .16 * p
                place(prop, (.35, .25, h * k / 2), k, (0, jolt, -.2))
                second((.1, -.6, .24 + 1.15 * (1 - p * p) + .14 * abs(math.sin(since * 7)) * math.exp(-since * 3)), .62, (.3 * p, 2.4 * (1 - p), .2))
                return {"L": (-.75, -.2, 1.5), "R": (-.6, -.3, 1.45)} if t > .3 else None, (math.radians(10), 0)
            for o in splash:
                o.location = (0, 0, -9)
        return update, front

    if kind in ("says", "wants"):
        k = fit(.8, .85, .6)
        asks = kind == "wants"
        speaker = None if asks else person(guest_name, (.55, .1, 0), math.radians(-14))
        stand((-.75, .05, 0), 24)
        words = wrap(str(wanted(spec) if asks else spec.get("quote") or "Right then.").strip("'\"“”‘’ ")[:60])
        rows = words.count("\n") + 1
        bubble = bpy.data.objects.new("bubble", None)
        col.objects.link(bubble)
        tall = .16 * rows + .16
        board = box(col, "bubble back", (0, .03, 0), (1.5, .05, tall), "ffffff", .024, .5)
        board.parent = bubble
        tail = people._sculpt("bubble tail", col, bubble, (.22, .03, -tall / 2), [((0, 0, .03), (.1, 0, -.12), .055, .012)], "ffffff", .5, voxel=.008)
        type_ = letters(col, words, .17, parent=bubble, wide=1.36)
        type_.location = (0, -.01, 0)
        movers += [bubble, board, tail, type_]

        def update(i, sec, t):
            size = max(.001, boing((t - .04) / .16))
            bubble.scale = (size,) * 3
            bubble.location = (.12, -.35, 1.92 + tall / 2 + .012 * math.sin(sec * 3))
            if asks:
                hop = abs(math.sin(sec * 7))
                big = k * 1.3
                place(prop, (.42, -.1, h * big / 2 + .07 * hop), big, (0, .07 * math.sin(sec * 7), -.25))
                second((-.5, -.5, .98), .01)
                return {"L": (-.95, -.3, 1.02), "R": (-.5, -.32, 1.02)}, (math.radians(4), math.radians(8))
            place(prop, (-.3, -.42, .98), k * .62, (0, .04 * math.sin(sec * 3), 0))
            nod = .06 * math.sin(sec * 8)
            parts["hands"] = {speaker: {"R": (.2, -.3, 1.16 + nod), "L": (.82, -.12, .98)}}
            return {"L": (-.5, -.36, .95), "R": (-.12, -.36, .95)}, (math.radians(2), math.radians(-22))
        return update, [((.05, -4.4, 1.55), (.0, 0, 1.42), 40, 0), ((-1.0, -3.4, 1.45), (.12, 0, 1.45), 38, -3), ((1.0, -3.5, 1.5), (0, 0, 1.45), 38, 3)]

    if kind == "day":
        name = str(spec.get("quote") or "Monday").upper()[:12]
        root = bpy.data.objects.new("calendar", None)
        col.objects.link(root)
        root.location, root.scale = (.38, .1, 1.12), (.82,) * 3
        for at, size, colour in (((0, .06, 0), (1.55, .1, 1.7), "f7f3ea"), ((0, .0, .68), (1.55, .06, .36), "e2433a")):
            box(col, "calendar", at, size, colour, .03).parent = root
        for x in (-.5, 0, .5):
            ring = people._ball("calendar ring", col, root, (x, -.03, .88), (.1, .1, .16), "cfd6e2", .2, 16)
            ring.name = "calendar ring"
        big = letters(col, name, .34, parent=root, wide=1.36)
        big.location = (0, -.03, -.08)
        page = box(col, "page", (0, -.05, -.18), (1.5, .012, 1.32), "ffffff", .004)
        page.parent = root
        movers += [page]
        stand((-.62, -.35, 0), 38)
        k = fit(.5, .55, .5)

        def update(i, sec, t):
            p = out((t - .12) / .5) if t > .12 else 0
            page.location = (-1.9 * p, -.05 - .9 * p, -.18 + .5 * p - .9 * p * p)
            page.rotation_euler = (1.4 * p, -1.8 * p, .9 * p)
            place(prop, (.62, -.75, h * k / 2), k, (0, 0, -.2))
            pull = (-.36 - .3 * p, -.6, 1.36 - .1 * p)
            return {"R": pull}, (0, math.radians(-14))
        return update, [((.1, -4.3, 1.2), (.08, 0, 1.08), 40, 0), ((-1.1, -3.4, 1.3), (.2, 0, 1.1), 38, -3), ((1.3, -3.4, .9), (.15, 0, 1.1), 38, 3)]

    if kind == "hug":
        k = fit(.95, 1.25, .75)
        stand((-.12, .42, 0), 0)
        half = min(.36, w * k / 2 + .02)

        def update(i, sec, t):
            squeeze = .05 * math.sin(sec * 6)
            place(prop, (-.12, -.12, max(.92, h * k / 2)), k * (1 - squeeze * .4), (0, .06 * math.sin(sec * 3), 0))
            y = -.12 - d * k / 2 * .6
            return {"L": (-.12 - half + squeeze, y, .98), "R": (-.12 + half - squeeze, y, .98)}, (math.radians(14), math.radians(16 * math.sin(sec * 3)))
        return update, [((-.1, -3.6, 1.2), (-.1, 0, 1.0), 42, 0), ((1.3, -2.6, 1.3), (-.1, 0, 1.0), 42, 4), ((-1.4, -2.7, .8), (-.1, 0, 1.0), 40, -4)]

    k = fit(1.0, 1.1, .8)  # fly
    strings = tube(col, "string", .01, "f4efe4", .8)
    movers.append(strings)

    def update(i, sec, t):
        z = .9 * out(t) + .05 * math.sin(sec * 3)
        host.location = (-.05 + .06 * math.sin(sec * 2), 0, z)
        host["base_location"] = tuple(host.location)
        at = (.0 + .08 * math.sin(sec * 1.7), -.05, z + 2.15 + h * k / 2)
        place(prop, at, k, (0, .1 * math.sin(sec * 1.7), 0))
        grip = (-.02, -.12, z + 1.62)
        between(strings, grip, (at[0], at[1], at[2] - h * k / 2))
        return {"L": (grip[0] - .06, grip[1], grip[2]), "R": (grip[0] + .06, grip[1], grip[2] - .1)}, (math.radians(-10 + 24 * math.sin(sec * 3)), 0)
    return update, [((.2, -5.2, 1.3), (0, 0, 1.9), 34, 0), ((2.0, -3.9, .5), (0, 0, 1.95), 34, 4), ((-1.8, -4.2, 2.6), (0, 0, 1.8), 34, -3)]
