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
    "feed": ("he holds food out and the thing lunges and gobbles it", r"feed\w*|share\w*|snacks?|treats?|crisps|eats?|eating|eaten|chew\w*|nibbl\w*|licks?|gobbl\w*", "street", [("crunch", .22), ("crunch", .5), ("crunch", .78)]),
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
    "boom": ("the thing goes off like a bomb and bits fly everywhere", r"explod\w*|bang|snap\w*|burst\w*|blows? up|goes off|blew|smash\w*", "kitchen", [("slam", .35), ("break", .4)]),
    "sit": ("the thing is sat in his chair like it owns it", r"sat|sits?|sitting|your chair|its chair|seat|settee|sofa", "station", [("thud", .12), ("squeak", .3)]),
    "push": ("he shoves the thing along with all his weight", r"push\w*|shov\w*|heav\w*|move it|shift it|back to the shop|take it back", "street", [("squeak", .15), ("squeak", .5), ("squeak", .82)]),
    "drop": ("the thing falls out of the sky and hits the floor", r"drop\w*|falls?|fell|lands?|tip\w* over", "street", [("whoosh", .05), ("splash", .4)]),
    "says": ("somebody leans in and says it, with the words in a bubble", r"says?|said|asks?|asked|tells? you|told|shout\w* through|calls? through", "", [("pop", .1)]),
    "wants": ("the thing asks him for something, with the words in a bubble", r"ask(?:s|ed|ing)? (?:you )?for|wants?|wanting|demand\w*|beg(?:s|ging)?\b|order(?:s|ing)", "street", [("voice", .08), ("pop", .14)]),
    "day": ("a page is torn off a giant calendar", r"mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|sundays?|next week|weekend|tomorrow", "", [("paper", .3)]),
    "hug": ("he gives the thing a great big hug", r"hug\w*|cuddl\w*|love\w*|comfort\w*|cheer it up|pat\b|stroke\w*", "bedroom", [("squeak", .25)]),
    "dig": ("the thing is nose down in the garden digging, with soil flying everywhere", r"digs?|digging|dug|holes?|bur(?:y|ies|ied)|flowerbeds?|(?:up|in) (?:the|your) garden", "field", [("leaves", .08), ("thud", .36), ("leaves", .6)]),
    "floor": ("the thing has the whole bed and he is flat out on the floor beside it", r"(?:take|have|on|sleep on) (?:the|your) (?:floor|sofa|settee|edge)|floor", "bedroom", [("thud", .06), ("squeak", .45)]),
    "spill": ("the thing is tipped up and loads of something pours out of it into a heap", r"falls? out|pour\w*|spill\w*|comes? out|full of|tips? out|shak\w* (?:it|out)|cough\w* up", "street", [("whoosh", .06), ("thud", .3), ("pop", .45), ("pop", .58), ("pop", .7)]),
    "wear": ("he plonks something on the thing's head and it loves it", r"wear\w*|puts? (?:a|the|your|his) \w+ on|dress\w*|tries? on", "bedroom", [("boing", .34), ("bell", .5)]),
    "ride": ("the thing is driving down the road and he is running after it", r"driv\w*|steer\w*|rides?|riding|behind the wheel|cycl\w*|pedal\w*", "street", [("bus", .02), ("gasp", .3)]),
    "steal": ("the thing legs it with something under its arm and he chases", r"steal\w*|stole\w*|nick(?:s|ed|ing)?|pinch\w*|(?:runs?|made|makes?) off with|takes? (?:your|his|her|the)|borrow\w*", "street", [("gasp", .05), ("footsteps", .1), ("boing", .5)]),
    "boil": ("the thing overheats, rattling about with steam pouring off it", r"boil\w*|steam\w*|overheat\w*|cook\w*|plugs?|plugged|switch\w* (?:it|itself) on|hot|smok\w*", "kitchen", [("kettle", .05), ("squeak", .55)]),
    "dance": ("a disco floor lights up and they both dance", r"danc\w*|sings?|singing|sang|hum(?:s|ming)?|music|tune|party|celebrat\w*|karaoke|disco", "kitchen", [("boing", .1), ("clap", .35), ("boing", .6), ("clap", .82)]),
    "stare": ("the thing leans right in, nose to nose with him, and stares", r"star(?:es?|ing)|watch\w*|eye contact|glar\w*|judg\w*|looks? at|looking at|nose to nose|in silence", "kitchen", [("squeak", .25), ("squeak", .7)]),
    "note": ("the thing holds up a huge sheet of paper with the words on it", r"notes?|notepad|labels?|reads?|letters?|writes?|wrote|written|lists?|signs?|signed|poster|invoice|reviews?|forms?", "kitchen", [("paper", .06), ("stamp", .4)]),
    "laugh": ("the thing falls about laughing at him", r"laugh\w*|giggl\w*|jokes?|funny|chuckl\w*|smirk\w*", "kitchen", [("laugh", .05), ("laugh", .55)]),
    "smell": ("green stink clouds roll off the thing and he holds his nose", r"smell\w*|stink\w*|stank|whiff\w*|pong\w*|honk\w*|gone off", "kitchen", [("bubbles", .1), ("gasp", .35)]),
    "hearts": ("hearts float up round the thing while he looks on", r"girlfriend|boyfriend|in love|kiss\w*|romantic|date|marri\w*|wedding|fancies|blush\w*|misses you", "street", [("boing", .12), ("bell", .3)]),
    "leave": ("the thing waddles off down the road with its little suitcase and he waves", r"leav(?:e|es|ing)(?! (?:the|your|it|a|an|his|her|them|him|you|one)\b)|moves? out|packs?|packed|goodbye|walks? out|on its way|go away|goes? away|goes? home", "street", [("suitcase", .05), ("footsteps", .2), ("boing", .6)]),
    "door": ("he shuts the door on the thing and it keeps bursting back through", r"lock\w*|shuts?|shutting|clos\w*|opens?|opened|through the door|let (?:it|him|her) in|(?:front|back|fridge) door", "street", [("door", .22), ("slam", .6)]),
    "fix": ("he hammers away at the thing and springs fly off", r"fix\w*|repair\w*|mend\w*|screw\w*|engineer|plumber|electrician|broken|broke|breaks?|hammer\w*", "kitchen", [("slam", .18), ("slam", .42), ("slam", .66), ("boing", .72)]),
    "wait": ("a giant clock spins round while the two of them stand there", r"wait\w*|hours?|ages|all (?:day|night|week|morning|afternoon)|minutes?|o'clock|\d+ ?(?:am|pm)|half past|forever", "station", [("clock", .02), ("bell", .8)]),
    "number": ("the number slams down out of the sky, as big as a house", r"\d+|two|three|four|five|once|twice|double|half|first|second|third", "street", [("whoosh", .06), ("slam", .26)]),
    "show": ("he whips out the thing being talked about and it spins in the light", r"(?!x)x", "", [("pop", .12), ("bell", .2)]),
    "act": ("he acts the words out with his whole body and the thing copies him", r"nod\w*|shrug\w*|wav\w*|smil\w*|act normal|say nothing|panic\w*|calm\w*|apologi\w*|sorry|thank\w*|think\w*|remember|promis\w*|clap\w*|pray\w*|point\w*", "", [("squeak", .12), ("squeak", .55)]),
    "fly": ("the thing floats off up into the sky and he hangs on", r"float\w*|fl(?:y|ies|ew)\b|takes? off|away it goes|gone", "field", [("whoosh", .1), ("gasp", .35)]),
}
KINDS = {k: v[0] for k, v in ACTS.items()}
PAIRS = ("feed", "bark", "flood", "drop", "wants", "spill", "wear", "ride", "steal", "show")  # these can show a second thing as well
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


# Pictures with something big in front of the thing: a close-up of it would only show the back of that.
NO_CLOSE = {"note", "says", "wants", "number", "door", "show", "spill", "ride", "steal", "wait", "queue", "multiply", "hide", "day"}
ROOM = {"grow": 1.3, "throw": 1.55, "drop": 1.45, "fly": 1.15, "queue": 1.3, "hug": 1.2, "says": 1.22, "wants": 1.22, "day": 1.25, "floor": 1.12, "stare": 1.15, "act": 1.2, "show": 1.15, "number": 1.3, "wear": 1.25, "dance": 1.3, "note": 1.2, "multiply": 1.25}  # how far back each picture needs to be on a tall screen


def build(kind, c):
    """(update, cameras), just like steps.build. c may hold a second thing under "other"."""
    update, cams = _build(kind, c)
    back = ROOM.get(kind, 1.24)
    return update, [(tuple(a + (e - a) * back for e, a in zip(eye, aim)), aim, lens, roll) for eye, aim, lens, roll in cams]


# The words he can act out, and the move that does it.
MIME = ((r"nod|agree|yes", "nod"), (r"shrug|no idea|who knows|whatever", "shrug"), (r"wav|hello|goodbye|bye", "wave"), (r"panic|worr|scream", "panic"), (r"sorry|apolog", "bow"), (r"think|wonder|decid|guess", "think"),
        (r"remember|promis|rule|always", "point_up"), (r"never|stop|don't|dont|no\b", "stop"), (r"clap|well done|proud", "clap"), (r"point", "point"), (r"calm|normal|nothing|quiet", "hands_on_hips"),
        (r"tired|bored|yawn", "yawn"), (r"angry|furious|cross", "angry"), (r"sad|upset|miss", "sigh"), (r"pray|please|beg", "beg"), (r"blame|fault|yourself", "facepalm"), (r"laugh", "laugh"), (r"know|trust|listen", "listen"), (r"smil|happy|good", "proud"))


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

    if kind == "boil":
        k = fit(.95, 1.15, .8)
        stand((-.92, .2, 0), 46)
        steam = [ball("steam", "f4f8fb", rng.uniform(.14, .24), .95) for _ in range(18)]
        way = [(rng.random(), rng.uniform(-.4, .4), rng.uniform(.7, 1.3)) for _ in steam]
        bubbles = [ball("splash", "ff7a3c", rng.uniform(.03, .06), .3) for _ in range(8)]

        def update(i, sec, t):
            rattle = .02 + .035 * t
            place(prop, (.35 + rattle * math.sin(sec * 61), -.05, h * k / 2 + abs(rattle * math.sin(sec * 47))), k, (0, rattle * 2 * math.sin(sec * 53), -.15))
            for o, (phase, x, up) in zip(steam, way):
                p = (sec * 1.1 + phase) % 1
                o.location = (.35 + x * (.3 + p), -.05 - .2 * p, h * k * .92 + up * p)
                o.scale = (max(.001, math.sin(math.pi * p) * (.6 + 1.1 * p)),) * 3
            for n, o in enumerate(bubbles):
                p = (sec * 2.2 + n / 8) % 1
                o.location = (.35 + (n % 4 - 1.5) * .28 * (1 + p), -.3, max(.02, h * k * .9 + 1.1 * p - 2.4 * p * p))
            return {"L": (-.8, -.2, 1.62), "R": (-.5, -.15, 1.6)}, (math.radians(-6), 0)
        return update, front

    if kind == "dance":
        k = fit(.8, 1.05, .7)
        for a in range(5):
            for b in range(4):
                box(col, "disco tile", ((a - 2) * .62, (b - 1.5) * .62, .02), (.58, .58, .05), ("ff4b6e", "ffd21f", "36c5f0", "62c96b", "8a6bff")[(a + b * 2) % 5], .02, .25)
        glitter = people._ball("mirror ball", col, None, (0, .3, 2.75), (.5,) * 3, "e9f2ff", .08, 24)
        string = tube(col, "string", .008, "2a2233", .5)
        between(string, (0, .3, 3.0), (0, .3, 6.0))
        movers.append(glitter)
        notes = []
        for n in range(6):
            o = people._sculpt("music note", col, None, (0, 0, -9), [((0, 0, 0), (.04, 0, .01), .05, .045), ((.07, 0, .01), (.07, 0, .24), .012, .012), ((.07, 0, .24), (.15, 0, .17), .016, .012)], ("2a2233", "e3172b", "2f6fe0")[n % 3], .4, voxel=.006)
            notes.append(o)
            movers.append(o)

        def update(i, sec, t):
            step = sec * 7.5
            host.location = (-.55 + .1 * math.sin(step / 2), 0, 0)
            host["base_location"] = tuple(host.location)
            place(prop, (.52 - .1 * math.sin(step / 2), -.05, h * k / 2 + .17 * abs(math.sin(step / 2))), k, (0, .26 * math.sin(step / 2), .45 * math.sin(step / 4)))
            glitter.rotation_euler.z = sec * 2
            for n, o in enumerate(notes):
                p = (sec * .7 + n / 6) % 1
                o.location = ((n % 3 - 1) * .55 + .12 * math.sin(p * 9), -.35, 1.1 + 1.3 * p)
                o.scale = (max(.001, 1.2 * math.sin(math.pi * p)),) * 3
            return None, (0, .3 * math.sin(step / 2))
        return update, [((0, -4.4, 1.35), (0, 0, 1.25), 38, 0), ((1.6, -3.4, .8), (0, 0, 1.15), 36, 5), ((-1.6, -3.4, 1.7), (0, 0, 1.15), 38, -5)]

    if kind == "stare":
        k = fit(.9, 1.35, .7)
        stand((-.62, 0, 0), 62)

        def update(i, sec, t):
            near = .34 * out(t * 1.15)
            place(prop, (.78 - near, -.04, h * k / 2 + max(0, 1.28 - h * k) * .55), k, (0, -.1 - .16 * out(t) + .02 * math.sin(sec * 9), -.75))
            return None, (math.radians(-4 - 8 * t), math.radians(4))
        return update, [((.12, -3.3, 1.35), (.02, 0, 1.2), 42, 0), ((-1.25, -2.5, 1.5), (.1, 0, 1.2), 42, -4), ((1.1, -2.7, 1.35), (-.1, 0, 1.25), 42, 4)]

    if kind == "note":
        k = fit(.8, .95, .6)
        stand((-.82, .1, 0), 30)
        said = re.sub(r"^(?:and|but|then|so|it'll|it|there'll be|there's)\s+", "", str(spec.get("quote") or spec.get("narration") or "").strip(" ,.'\""), flags=re.I)
        words = wrap(" ".join(said.split()[:8]), 13)
        rows = words.count("\n") + 1
        sheet = bpy.data.objects.new("sheet", None)
        col.objects.link(sheet)
        tall = max(1.0, .17 * rows + .45)
        paper = box(col, "paper", (0, 0, 0), (1.05, .02, tall), "fffdf5", .008, .8)
        line = letters(col, words, .17, parent=sheet, wide=.9)
        line.location = (0, -.014, .06)
        seal = people._ball("seal", col, sheet, (.36, -.02, -tall / 2 + .14), (.17, .04, .17), "e3172b", .5, 20)
        paper.parent = sheet
        movers += [sheet, paper, line, seal]

        def update(i, sec, t):
            up = boing(t / .22)
            place(prop, (.34, .22, h * k / 2), k, (0, .05 * math.sin(sec * 6), -.1))
            sheet.location = (.34, -.3, .25 + 1.05 * up + .02 * math.sin(sec * 6))
            sheet.rotation_euler = (-.06, .05 * math.sin(sec * 4.5), -.08)
            seal.scale = (max(.001, boing((t - .36) / .12)) if t > .36 else .001,) * 3
            return None, (math.radians(3), math.radians(-14))
        return update, [((.1, -4.0, 1.4), (.08, 0, 1.2), 40, 0), ((-1.2, -3.2, 1.45), (.15, 0, 1.22), 40, -3), ((1.2, -3.2, 1.35), (.1, 0, 1.22), 40, 3)]

    if kind == "laugh":
        k = fit(.95, 1.2, .7)
        stand((-.9, .1, 0), 52)
        ha = [letters(col, "HA!", size, c) for size, c in ((.34, "e3172b"), (.27, "ffb01f"), (.3, "2f6fe0"), (.24, "62c96b"))]
        movers += ha

        def update(i, sec, t):
            rock = .3 * math.sin(sec * 10)
            place(prop, (.4 + .05 * rock, -.05, h * k / 2 + .1 * abs(math.sin(sec * 10))), k, (-.14, rock, -.15))
            for n, o in enumerate(ha):
                p = (sec * 1.3 + n / 4) % 1
                o.location = (.4 + (n - 1.5) * .38 * (.5 + p), -.35, h * k + .1 + .75 * p)
                o.rotation_euler = (math.pi / 2, .3 * math.sin(n * 2 + sec * 4), 0)
                o.scale = (max(.001, math.sin(math.pi * p) * 1.2),) * 3
            return None, (math.radians(6), 0)
        return update, front

    if kind == "smell":
        k = fit(.95, 1.15, .7)
        stand((-.98, .05, 0), 62)
        cloud = [ball("stink", ("8fd14f", "a6dd6a", "78bd3c")[n % 3], rng.uniform(.13, .25), .9) for n in range(20)]
        way = [(rng.random(), rng.uniform(-.25, .25), rng.uniform(-.25, .45)) for _ in cloud]

        def update(i, sec, t):
            place(prop, (.5, -.05, h * k / 2), k, (0, .05 * math.sin(sec * 5), -.2))
            for o, (phase, y, z) in zip(cloud, way):
                p = (sec * .62 + phase) % 1
                o.location = (.35 - 1.35 * p, y - .25, .75 + z + .35 * p + .1 * math.sin(p * 11 + phase * 9))
                o.scale = (max(.001, 1.25 * math.sin(math.pi * p)),) * 3
            return {"L": (-.82, -.16, 1.44), "R": (-.74, -.28, 1.4)}, (math.radians(-12 - 4 * math.sin(sec * 7)), math.radians(10))
        return update, front

    if kind == "hearts":
        k = fit(.9, 1.15, .7)
        stand((-.95, .15, 0), 40)
        hearts = []
        for n in range(12):
            r = rng.uniform(.06, .12)
            o = people._sculpt("heart", col, None, (0, 0, -9), [((-r * .5, 0, r * .45), (0, 0, -r), r * .62, r * .1), ((r * .5, 0, r * .45), (0, 0, -r), r * .62, r * .1)], ("ff4b6e", "ff7fa8", "e3172b")[n % 3], .25, voxel=.007, squash=(1, .6, 1))
            hearts.append((o, rng.random(), rng.uniform(-.75, .75)))
            movers.append(o)

        def update(i, sec, t):
            place(prop, (.32, -.05, h * k / 2 + .05 * abs(math.sin(sec * 5))), k, (0, .14 * math.sin(sec * 5), .15 * math.sin(sec * 2.5)))
            for o, phase, x in hearts:
                p = (sec * .6 + phase) % 1
                o.location = (.32 + x * (.6 + .4 * p) + .07 * math.sin(p * 10 + phase * 6), -.35, .5 + 1.9 * p)
                o.rotation_euler = (0, .3 * math.sin(p * 8 + phase * 5), 0)
                o.scale = (max(.001, 1.3 * math.sin(math.pi * p)),) * 3
            return None, (math.radians(4), math.radians(8))
        return update, front

    if kind == "leave":
        k = fit(.75, 1.0, .7)
        stand((-.85, -.15, 0), 120)
        case = bpy.data.objects.new("case", None)
        col.objects.link(case)
        for o in (box(col, "case", (0, 0, .2), (.48, .17, .36), "b9743a", .04, .6), box(col, "case strap", (0, 0, .2), (.06, .18, .37), "6b3f1f", .01, .6), box(col, "case handle", (0, 0, .41), (.16, .05, .05), "6b3f1f", .02, .6)):
            o.parent = case
            movers.append(o)
        movers.append(case)

        def update(i, sec, t):
            hop = abs(math.sin(sec * 8.5))
            x, y = -.1 + .95 * t, -.35 + 1.5 * t
            place(prop, (x, y, h * k / 2 + .12 * hop), k, (0, .13 * math.sin(sec * 8.5), .5 + .15 * math.sin(sec * 8.5)))
            case.location = (x + .2 + w * k * .55, y - .25, .12 + .12 * hop)
            case.rotation_euler = (0, .25 * math.sin(sec * 8.5 + .6), .3)
            return None, (0, 0)
        return update, [((.1, -4.2, 1.3), (.05, 0, 1.0), 38, 0), ((-1.5, -3.2, 1.6), (.2, .2, .95), 38, -3), ((1.6, -3.3, .8), (0, .2, .95), 36, 4)]

    if kind == "door":
        k = fit(.8, 1.35, .6)
        stand((-.72, -.55, 0), 78)
        for x in (-.02, 1.16):
            box(col, "door frame", (x, 0, 1.05), (.12, .2, 2.1), "fffdf5", .02, .5)
        box(col, "door frame", (.57, 0, 2.14), (1.3, .2, .14), "fffdf5", .02, .5)
        hinge = bpy.data.objects.new("hinge", None)
        col.objects.link(hinge)
        hinge.location = (1.09, -.04, 0)
        for o in (box(col, "door panel", (-.52, 0, 1.04), (1.02, .07, 2.02), "2f6fe0", .02, .4), *[box(col, "door inset", (-.52, -.03, z), (.68, .04, .7), "2559b8", .02, .4) for z in (.55, 1.5)], people._ball("door knob", col, None, (-.94, -.07, 1.02), (.09,) * 3, "ffc21f", .15, 16)):
            o.parent = hinge
            movers.append(o)
        movers.append(hinge)

        def update(i, sec, t):
            shut = out(t / .24) if t < .24 else 1 if t < .58 else max(0, 1 - (t - .58) / .06)
            hinge.rotation_euler.z = 1.9 * (1 - shut) + (.06 * math.sin(sec * 30) if .3 < t < .58 else 0)
            burst = out((t - .58) / .3) if t > .58 else 0
            place(prop, (.57 - .1 * burst, .55 - 1.0 * burst, h * k / 2 + .12 * abs(math.sin(sec * 8))), k * (1 + .08 * burst), (0, .1 * math.sin(sec * 8), 0))
            push = .3 * shut * (1 - burst)
            return {"L": (-.2 + push, -.6, 1.2), "R": (-.15 + push, -.35, 1.1)} if t < .62 else {"L": (-.75, -.85, 1.6), "R": (-.5, -.6, 1.65)}, (0, 0)
        return update, [((.1, -4.3, 1.25), (.12, 0, 1.1), 38, 0), ((-1.3, -3.6, 1.4), (.25, 0, 1.08), 38, -3), ((1.5, -3.6, 1.3), (.05, 0, 1.08), 38, 3)]

    if kind == "fix":
        k = fit(.95, 1.1, .7)
        stand((-.78, -.1, 0), 66)
        hammer = bpy.data.objects.new("hammer", None)
        col.objects.link(hammer)
        head = tube(col, "hammer head", .07, "aeb9c6", .2)
        between(head, (-.13, 0, .42), (.13, 0, .42))
        stick = tube(col, "hammer stick", .025, "b97f4b", .6)
        between(stick, (0, 0, 0), (0, 0, .42))
        for o in (head, stick):
            o.parent = hammer
        movers += [hammer, head, stick]
        bits = []
        for n in range(12):
            o = people._ball("bolt", col, None, (0, 0, -9), (rng.uniform(.05, .09),) * 3, ("aeb9c6", "ffc21f", "e3172b")[n % 3], .2, 10)
            bits.append((o, rng.uniform(-1.1, 1.3), rng.uniform(1.6, 3.0), rng.uniform(-.6, .1), (.18, .42, .66)[n % 3]))
            movers.append(o)

        def update(i, sec, t):
            hit = max([1 - abs(t - at) / .07 for at in (.18, .42, .66)] + [0])
            hand = (-.3 - .1 * (1 - hit), -.5, .98 + .34 * (1 - hit))
            hammer.location, hammer.rotation_euler = hand, (0, -.25 + 1.75 * hit, 0)
            place(prop, (.48 + .05 * hit, -.05, h * k / 2), k, (0, .16 * hit + .02 * math.sin(sec * 30) * (t > .66), -.2))
            for o, x, up, y, at in bits:
                p = (t - at) * seconds * 1.3
                o.location = (.3 + x * p, -.3 + y * p, max(.04, h * k * .7 + up * p - 3.6 * p * p)) if p > 0 else (0, 0, -9)
            return {"R": hand, "L": (-.2, -.25, .9)}, (math.radians(8), 0)
        return update, front

    if kind == "wait":
        k = fit(.85, 1.1, .7)
        stand((-.72, -.1, 0), 16)
        people._ball("clock back", col, None, (0, .75, 2.05), (1.5, .16, 1.5), "fffdf5", .4, 40)
        bpy.ops.mesh.primitive_torus_add(major_radius=.74, minor_radius=.055, major_segments=56, minor_segments=12, location=(0, .72, 2.05), rotation=(math.pi / 2, 0, 0))
        rim = bpy.context.object
        for home in list(rim.users_collection):
            home.objects.unlink(rim)
        col.objects.link(rim)
        rim.data.materials.append(people._material("e3172b", .3))
        for n in range(12):
            a = n / 12 * math.tau
            people._ball("clock mark", col, None, (.58 * math.sin(a), .68, 2.05 + .58 * math.cos(a)), (.06, .03, .06) if n % 3 else (.1, .03, .1), "2a2233", .4, 12)
        hands = []
        for long_, thick in ((.36, .034), (.52, .024)):
            pin = bpy.data.objects.new("clock pin", None)
            col.objects.link(pin)
            pin.location = (0, .655, 2.05)
            o = tube(col, "clock hand", thick, "2a2233", .4)
            between(o, (0, 0, 0), (0, 0, long_))
            o.parent = pin
            hands.append(pin)
            movers += [pin, o]

        def update(i, sec, t):
            place(prop, (.62, -.1, h * k / 2), k, (0, .05 * math.sin(sec * 9), -.1))
            hands[0].rotation_euler.y, hands[1].rotation_euler.y = sec * 1.6, sec * 9
            return None, (0, 0)
        return update, [((0, -4.5, 1.5), (0, 0, 1.45), 36, 0), ((1.3, -3.8, .8), (0, .2, 1.45), 34, 4), ((-1.3, -3.8, 1.6), (0, .2, 1.4), 36, -4)]

    if kind == "number":
        k = fit(.75, .95, .6)
        stand((-1.0, -.1, 0), 40)
        said = str(spec.get("narration") or "").lower()
        names = {"once": "1", "first": "1", "two": "2", "twice": "2", "double": "x2", "second": "2", "three": "3", "third": "3", "four": "4", "five": "5", "half": "1/2"}
        found = re.search(r"\d+|" + "|".join(rf"\b{x}\b" for x in names), said)
        digit = letters(col, names.get(found[0], found[0]) if found else "1", 1.5, "e3172b", wide=1.5)
        digit.data.extrude, digit.data.bevel_depth, digit.data.bevel_resolution = .14, .03, 4
        movers.append(digit)

        def update(i, sec, t):
            p = min(1, t / .26)
            after = max(0, t - .26) * seconds
            flat_ = .35 * math.exp(-after * 7) * math.cos(after * 20) if t > .26 else 0
            digit.location = (.12, .25, .62 * (1 - flat_) + 3.2 * (1 - p * p))
            digit.rotation_euler = (math.pi / 2, .05 * math.sin(sec * 3), 0)
            base_ = digit.get("fit") or digit.scale.x
            digit["fit"] = base_
            digit.scale = (base_ * (1 + flat_ * .5), base_ * (1 - flat_), base_)
            place(prop, (.95, -.35, h * k / 2 + (.2 * abs(math.sin(after * 9)) * math.exp(-after * 3) if t > .26 else 0)), k, (0, .05 * math.sin(sec * 6), -.3))
            return {"L": (-.85, -.35, 1.6), "R": (-.55, -.3, 1.55)} if t > .24 else None, (math.radians(-12 if t < .26 else 2), 0)
        return update, front

    if kind in ("spill", "wear", "ride", "steal", "show"):
        from mathutils import Vector
        thing = other[0] if other else None
        if kind == "spill":
            k = fit(1.0, 1.15, .8)
            stand((-.98, .1, 0), 50)
            pile = []
            for n in range(16):
                if thing:
                    o, (ow, od, oh), mid = thing if n == 0 else c["copy"](thing), other[1], other[2]
                    size = .36 / max(ow, od, oh)
                else:
                    o, mid, size = ball("bits", ("ffd21f", "ff7a45", "62c96b", "36c5f0")[n % 4], .17), (0, 0, 0), 1
                a = rng.uniform(0, math.tau)
                ring_, tier = (.1 + .1 * (n % 5)) * (1 - .25 * (n // 6)), .12 + .17 * (n // 6)
                pile.append((o, mid, size, (-.12 + ring_ * math.cos(a) * 1.3, -.55 + ring_ * math.sin(a) * .6, tier), rng.uniform(-3, 3), n))
                movers.append(o)

            def update(i, sec, t):
                from mathutils import Euler
                tip = out(t / .2)
                shake = .07 * math.sin(sec * 24) * (t < .85)
                place(prop, (.52, .1, h * k * .5 + .32 * tip), k, (.0, -1.0 * tip + shake, -.1))
                mouth = Vector((.52 - h * k * .42, -.1, .62 + h * k * .2))
                for o, mid, size, at, spin, n in pile:
                    p = (t - .12 - .68 * n / 16) / .17
                    if p <= 0:
                        o.location = (0, 0, -9)
                        continue
                    q = min(1, p)
                    here = mouth.lerp(Vector(at), q)
                    here.z += 1.1 * q * (1 - q) + (.06 * abs(math.sin((p - 1) * 5)) * math.exp(-(p - 1) * 2.5) if p > 1 else 0)
                    o.rotation_euler, o.scale = (.4 * spin * q, spin * q, spin), (size,) * 3
                    o.location = here - Euler(o.rotation_euler).to_matrix() @ (Vector(mid) * size)
                return {"L": (-.85, -.25, 1.6), "R": (-.55, -.15, 1.62)}, (math.radians(10), 0)
            return update, [((-.05, -4.2, 1.35), (-.1, 0, .85), 40, 0), ((-1.5, -3.0, 1.5), (0, 0, .75), 40, -3), ((1.4, -3.1, 1.2), (-.1, 0, .8), 40, 3)]
        if kind == "wear":
            k = fit(.95, 1.1, .7)
            stand((-.85, .05, 0), 58)

            def update(i, sec, t):
                p = min(1, t / .34)
                after = max(0, t - .34) * seconds
                twist = .5 * math.sin(after * 6) if after else 0
                place(prop, (.38, -.05, h * k / 2), k, (0, .1 * math.sin(after * 7), twist - .1))
                top = h * k + .1
                x, z = -.35 + .73 * p, top + .12 + .5 * math.sin(math.pi * p) * (p < 1)
                second((x, -.08, z + .03 * abs(math.sin(after * 7))), .52, (0, .12 * math.sin(after * 7), twist))
                return {"L": (x - .2, -.2, z), "R": (x - .05, -.28, z)} if p < 1 else None, (math.radians(-4), 0)
            return update, front
        if kind == "ride":
            k = fit(.75, .85, .6)
            fx = math.radians(62)
            host.rotation_euler.z = fx
            c["shot"]["stage_walk"] = True
            puffs = [ball("exhaust", "e9e4dc", .16, .95) for _ in range(7)]

            def update(i, sec, t):
                x = -.15 + .5 * t
                walk(x - 1.05, .25, 62)
                bump = .045 * abs(math.sin(sec * 13))
                seat = .42
                if other:
                    ow, od, oh = other[1]
                    s = min(1.25 / ow, .62 / oh)
                    second((x + .25, -.2, oh * s / 2 + bump), 1.25 if ow * .62 > oh * 1.25 else .62, (0, .05 * math.sin(sec * 13), 0))
                    seat = oh * s * .72
                place(prop, (x + .22, -.2, seat + h * k / 2 + bump * 1.5), k, (0, -.1 + .06 * math.sin(sec * 13), -.2))
                for n, o in enumerate(puffs):
                    p = (sec * 1.9 + n / 7) % 1
                    o.location = (x - .45 - .7 * p, -.25, .12 + .3 * p)
                    o.scale = (max(.001, 1.5 * math.sin(math.pi * p)),) * 3
                return {"L": (x - .75, -.1, 1.55), "R": (x - .7, .2, 1.5)}, (0, 0)
            return update, [((.05, -4.4, 1.15), (0, 0, .95), 38, 0), ((1.7, -3.4, .7), (.1, 0, .85), 36, 4), ((-1.5, -3.5, 1.6), (.1, 0, .9), 38, -4)]
        if kind == "steal":
            k = fit(.8, 1.1, .6)
            c["shot"]["stage_walk"] = True

            def update(i, sec, t):
                x = -.05 + .55 * t
                hop = abs(math.sin(sec * 10))
                walk(x - .95, .15, 74)
                place(prop, (x + .28, -.05, h * k / 2 + .14 * hop), k, (0, .2 + .12 * math.sin(sec * 10), .45))
                second((x + .3, -.05 - d * k / 2 - .2, h * k * .42 + .14 * hop), .48, (0, .3 * math.sin(sec * 10 + .7), .2))
                return {"L": (x - .5, -.15, 1.35), "R": (x - .45, .15, 1.3)}, (math.radians(4), 0)
            return update, [((.0, -4.2, 1.15), (0, 0, .98), 38, 0), ((1.7, -3.1, .7), (.1, 0, .9), 36, 4), ((-1.5, -3.3, 1.6), (.1, 0, .95), 38, -4)]
        # show
        k = fit(.6, .8, .5)
        stand((-.5, .05, 0), 12)
        rays = []
        for n in range(12):
            o = people._sculpt("shine", col, None, (0, 0, -9), [((0, 0, .62), (0, 0, .98), .012, .04)], "ffd21f", .5, voxel=.008)
            rays.append(o)
            movers.append(o)

        def update(i, sec, t):
            up = boing(t / .2)
            bob = .03 * math.sin(sec * 5)
            place(prop, (.95, .35, h * k / 2 + .06 * abs(math.sin(sec * 7))), k, (0, .1 * math.sin(sec * 7), -.3))
            second((.16, -.42, .55 + .65 * up + bob), .95 * max(.02, up), (0, .1 * math.sin(sec * 3), .9 * math.sin(sec * 2.2)))
            for n, o in enumerate(rays):
                o.location = (.16, -.1, 1.2 + bob)
                o.rotation_euler = (0, n / 12 * math.tau + sec * .8, 0)
                o.scale = (max(.001, up * (1.05 + .12 * math.sin(sec * 9 + n * 2.1))),) * 3
            return {"L": (-.28, -.42, 1.12 + bob)}, (math.radians(2), math.radians(-14))
        return update, [((.05, -3.9, 1.3), (.02, 0, 1.16), 40, 0), ((1.0, -3.2, 1.0), (.06, 0, 1.12), 40, 4), ((-1.0, -3.2, 1.4), (.06, 0, 1.14), 40, -3)]

    if kind == "act":
        k = fit(.75, 1.0, .6)
        said = str(spec.get("narration") or "").lower()
        spec["move"] = next((m for p, m in MIME if re.search(rf"\b(?:{p})", said)), ("explain", "present", "point", "count", "think", "proud")[int(spec.get("shot", 0)) % 6])
        stand((-.42, 0, 0), 6)

        def update(i, sec, t):
            place(prop, (.62, -.05, h * k / 2 + .09 * abs(math.sin(sec * 6))), k, (.06 * math.sin(sec * 3), .12 * math.sin(sec * 6), -.25 + .2 * math.sin(sec * 3)))
            return None, (0, math.radians(-4))
        return update, [((.05, -3.9, 1.35), (.08, 0, 1.12), 40, 0), ((1.1, -3.1, 1.2), (.05, 0, 1.12), 40, 3), ((-1.0, -3.0, 1.45), (.05, 0, 1.14), 42, -3)]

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
