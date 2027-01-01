"""How each line is staged: the host grabs, hugs, carries or faces the thing, never just stands by it.

Learned from the owner's reference: every line is a new picture with one clear, impossible idea in it.
"""
import math
import re

try:
    from studio import acts, cutting, devices, moves, steps
except ImportError:  # inside Blender the studio folder itself is on the path
    import acts
    import cutting
    import devices
    import moves
    import steps

# What the storyboard artist can choose from, in words the writer model understands.
STAGINGS = {
    "hold": "he holds the thing up in both hands, close to us",
    "carry": "he struggles past, carrying the huge thing in his arms",
    "giant": "the thing is as big as a house and he looks up at it",
    "legs": "the thing has grown legs and walks past him",
    "help": "he and another person both grab the thing and argue over it",
    "crowd": "he holds the thing while a crowd stares",
    "swarm": "dozens of the thing cover the floor and the ceiling",
    "bed": "the thing is tucked up in bed next to him",
    "pile": "a heap of people with the thing on top",
}
# Where the main camera stands, and who the second person is.
VIEWS = {"front": "From the front", "left": "From the left", "right": "From the right", "above": "From above", "low": "From low down", "close": "Close up", "wide": "Further back"}
GUESTS = {"grump": ("The grump", "an old man in a flat cap with a big white moustache"), "showman": ("The showman", "a loud man with a silver quiff and a gold bow tie"),
          "dame": ("The dame", "a woman with a tall ginger beehive, glasses and pearls"), "beanpole": ("The beanpole", "a very tall thin man with curly black hair, glasses and a red bow tie")}

CROWD = ("look_around", "whisper", "arms_crossed", "phone_call", "shake_head", "point", "scratch_head", "laugh")  # what people in the background get up to
CREW = ("lead", "research", "writer", "storyboard", "reviewer", "renderer", "scheduler", "publisher", "analytics")  # the studio's own cast


def keep(row):
    """The parts of a storyboard line that only this module understands."""
    screen = devices.clean(row.get("screen"))
    first = {"opener": row["opener"][:32]} if isinstance(row.get("opener"), str) and str(row.get("narration") or "").startswith(row["opener"][:32]) else {}
    from studio import beats
    shown = beats.clean(row.get("beats"), row.get("narration"))
    return {**({"screen": screen} if screen else {}), **({"beats": shown} if shown else {}), **first, **{k: row[k] for k, options in (("staging", STAGINGS), ("view", VIEWS), ("who", {*GUESTS, *CREW}), ("sign", steps.SIGNS), ("move", moves.ACTING)) if isinstance(row.get(k), str) and row[k] in options}}


def look_from(cams, view):
    """Move the main camera, or all of them for a size change, to where the owner or storyboard asked."""
    if view not in VIEWS or view == "front":
        return cams
    out = []
    for n, (eye, aim, lens, roll) in enumerate(cams):
        x, y, z = (e - a for e, a in zip(eye, aim))
        if view in ("close", "wide"):
            k = .68 if view == "close" else 1.3
            eye = tuple(a + v * k for a, v in zip(aim, (x, y, z)))
        elif n == 0:
            flat = math.hypot(x, y)
            if view in ("left", "right"):
                a = math.radians(-42 if view == "left" else 42)
                eye = (aim[0] + flat * math.sin(a), aim[1] - flat * math.cos(a), eye[2])
            elif view == "above":
                eye = (aim[0] + x * .6, aim[1] + y * .62, aim[2] + flat * .72)
            else:
                eye = (aim[0] + x * .8, aim[1] + y * .85, .22)
        out.append((eye, aim, lens, roll))
    return out


STAGINGS.update(steps.KINDS)
STAGINGS.update(acts.KINDS)
ORDER = ("hold", "help", "carry", "crowd", "giant", "swarm", "legs", "pile", "bed")
CUES = (
    ("bed", r"bed|asleep|sleeps?|tuck\w*|pillow|duvet"),
    ("legs", r"legs|walks?|ran|runs?|running|chase|escaped?|left the house|follow\w*"),
    ("swarm", r"hundreds|dozens|forty|fifty|twenty|everywhere|another \w+ arrives|family of|more of them"),
    ("giant", r"parked|giant|enormous|bigger|as big as|size of|grown|grows"),
    ("crowd", r"everyone|everybody|queue|crowd|neighbours|strangers|watching|staring|regulars"),
    ("help", r"driver|manager|police|officer|postman|warden|boss|someone|ask \w+|tell \w+|complaint|complains?"),
    ("carry", r"carry|drag|lift\w*|pull\w*|hold\w* (?:it|him|her) up|brought|(?:get|take|bring) (?:it|him|her)\b|move it|push"),
    ("pile", r"pile|heap|on top of|fight"),
)
PLAIN = ("carry", "pile")  # clean coloured backdrop, like a toy photo
SHADES = ("4fb0ea", "f0ab14", "4cc292", "ff8a78", "8f76ea", "f7a94a")


def choose(scenes):
    """One staging per line, never the same twice until all are used."""
    used, out = [], []
    for i, scene in enumerate(scenes):
        line = str(scene.get("narration") or "").lower()
        wanted = [scene.get("staging")] + [n for n, p in CUES if re.search(rf"\b(?:{p})\b", line)] + list(ORDER[i % len(ORDER):] + ORDER)
        if i == len(scenes) - 1:
            wanted = ["hold"] + wanted if "hold" not in used[1:] else wanted
        pick = next((w for w in wanted if w in STAGINGS and w not in used), "hold")
        if not scene.get("props"):
            pick = None
        used.append(pick)
        clean = {k: v for k, v in scene.items() if k != "staging"}
        out.append({**clean, "staging": pick} if pick else clean)
    return out


def _tree(o):
    yield o
    for child in o.children:
        yield from _tree(child)


def _size(root):
    """Width, depth, height and centre of a prop, measured unscaled at the origin."""
    import bpy
    from mathutils import Vector
    root.location, root.rotation_euler, root.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in _tree(root) if o.type == "MESH" for c in o.bound_box]
    low = [min(p[k] for p in points) for k in range(3)]
    high = [max(p[k] for p in points) for k in range(3)]
    return [high[k] - low[k] for k in range(3)], [(high[k] + low[k]) / 2 for k in range(3)]


def _copy(col, root, parent=None):
    n = root.copy()
    col.objects.link(n)
    n.parent = parent
    for child in root.children:
        _copy(col, child, n)
    return n


def _box(col, name, at, size, colour, edge=.06, rough=.7):
    import bmesh
    import bpy
    import people
    d = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(d)
    bm.free()
    o = bpy.data.objects.new(name, d)
    col.objects.link(o)
    o.location = at
    d.materials.append(people._material(colour, rough))
    if edge:
        b = o.modifiers.new("Soft edge", "BEVEL")
        b.width, b.segments = min(edge, min(size) * .45), 5
    d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    d.set_sharp_from_angle(angle=math.radians(50))
    return o


def _backdrop(col, shade):
    """A seamless coloured sweep instead of a set."""
    import bpy
    import people
    v, f, n = [], [], 14
    outline = [(-6, 0), (2.2, 0)] + [(2.2 + 1.2 * math.sin(a), 1.2 - 1.2 * math.cos(a)) for a in (k / n * math.pi / 2 for k in range(1, n + 1))] + [(3.4, 9)]
    for x in (-9, 9):
        v += [(x, y, z) for y, z in outline]
    m = len(outline)
    f = [(k, k + 1, m + k + 1, m + k) for k in range(m - 1)]
    d = bpy.data.meshes.new("backdrop")
    d.from_pydata(v, [], f)
    d.materials.append(people._material(shade, .9))
    d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    o = bpy.data.objects.new("backdrop", d)
    col.objects.link(o)


def _face(angle):
    """The direction someone looks once turned by this angle (they are built facing -Y)."""
    return math.sin(angle), -math.cos(angle)


def apply(shot, kind):
    """Arrange the scene and return nothing; shot gets a per-frame update and its cameras."""
    import bpy
    import people
    import random
    from mathutils import Vector
    col, scene, spec = shot["collection"], shot["scene"], shot["spec"]
    host, prop = shot["actor"], shot["props"][0][1]
    second = shot["props"][1][1] if len(shot["props"]) > 1 and kind in acts.PAIRS else None
    for _, other in shot["props"][2 if second else 1:]:
        for part in list(_tree(other)):
            col.objects.unlink(part)
    shot["props"] = shot["props"][:1]
    for o in list(col.objects):
        if o.name.split(".")[1:2] in (["display stand"], ["surface"], ["plinth"]):
            col.objects.unlink(o)
    rng = random.Random(int(spec.get("shot", 0)) * 7 + len(spec.get("narration", "")))
    if kind in PLAIN:
        for o in shot.get("set_objects", ()):
            if o.name in col.objects and o.type == "MESH":
                col.objects.unlink(o)
        _backdrop(col, SHADES[(int(spec.get("shot", 0)) + len(spec.get("narration", ""))) % len(SHADES)])
    if kind in ("bed", "sick", "floor") and spec.get("location") == "bedroom":  # this picture brings its own bed
        for o in shot.get("set_objects", ()):
            if o.name in col.objects and o.type == "MESH" and abs(o.location.x) < 1.9 and .9 < o.location.y < 2.8 and .1 < o.location.z < 1.3:
                col.objects.unlink(o)
    (w, d, h), mid = _size(prop)
    dressed = steps.dress(col, scene, prop, _tree(prop), (w, d, h), mid, spec["sign"]) if spec.get("sign") in steps.SIGNS else None
    parts = {"host": host, "extras": []}
    beside = (second, *_size(second)) if second else None
    fps = max(1, scene.render.fps)
    seconds = spec["frames"] / fps

    def place(o, at, k, turn=(0, 0, 0)):
        """Put the middle of the prop somewhere, at a given scale."""
        from mathutils import Euler
        o.scale = (k,) * 3
        o.rotation_euler = turn
        o.location = Vector(at) - Euler(turn).to_matrix() @ (Vector(mid) * k)

    def person(name, at, turn=0., scale=1.12):
        p = people.build(col, name)
        p.location, p.rotation_euler.z, p.scale = at, turn, (scale,) * 3
        p["base_location"] = tuple(at)
        parts["extras"].append(p)
        if name == "beanpole":
            p.scale = (scale * .94, scale * .94, scale * 1.14)
        return p

    def others(count):
        """A few different people, copied to make a crowd."""
        names = ["grump", "showman", "dame", "beanpole"]
        rng.shuffle(names)
        names = [*spec.get("crew", [])[:2], *names]  # the characters you approved come first
        if spec.get("who") in names:  # the one asked for stands at the front
            names.remove(spec["who"])
            names.insert(0, spec["who"])
        originals = [person(n, (0, 0, 0)) for n in names[:min(count, 4)]]
        made = list(originals)
        while len(made) < count:
            made.append(_copy(col, originals[len(made) % len(originals)]))
        return made
    big_side = max(w, h * .9)
    host.location, host.rotation_euler = (0, 0, 0), (0, 0, 0)
    cams = []
    if kind in ("hold", "crowd", "bed", "swarm"):
        k = min(.72 / w, .66 / h, .5 / max(d, .01)) * (1.3 if h > 1.3 * w and h > 1.2 else 1)
        half = min(.33, w * k / 2 + .015)
    if kind == "hold":
        def update(i, sec, t):
            z = min(.93, 1.27 - h * k / 2) + .02 * math.sin(sec * 3.1) + .05 * max(0, math.sin(sec * 1.5)) ** 6
            place(prop, (0, -.4, z), k, (0, .05 * math.sin(sec * 2.3), 0))
            return {"L": (-half, -.38, z - .02), "R": (half, -.38, z - .02)}, (math.radians(7), 0)
        cams = [((.12, -3.0, 1.32), (0, -.1, 1.17), 50, 0), ((.8, -2.2, 1.35), (.0, -.25, 1.08), 42, 4), ((-.5, -2.5, .8), (0, -.1, 1.16), 45, -3)]
    elif kind == "carry":
        k = min(1.15 / big_side, 1.0 / h, 1.0 / max(d, .01)) if h <= 1.6 else 1.05 / h * 1.15
        turn = math.radians(68)
        fx, fy = _face(turn)
        host.rotation_euler.z = turn
        walking = True

        def update(i, sec, t):
            x = -.42 + .6 * t
            host.location.x = x
            host["base_location"] = (x, 0, 0)
            z = .92 + .03 * abs(math.sin(sec * 9))
            c = (x + fx * .5, fy * .5 - .05, z)
            place(prop, c, k, (.08 * math.sin(sec * 9), -.1, .15))
            side = (math.cos(turn), math.sin(turn))
            return {"L": (x + fx * .36 - side[0] * .2, fy * .36 - side[1] * .2, z - .1), "R": (x + fx * .36 + side[0] * .2, fy * .36 + side[1] * .2, z - .1)}, (math.radians(4), 0)
        shot["stage_walk"] = walking
        cams = [((.1, -4.4, 1.05), (.12, 0, .95), 48, 0), ((1.7, -3.1, 1.3), (.15, 0, 1.02), 45, 3), ((-.5, -3.7, .45), (.15, 0, 1.0), 40, -4)]
    elif kind == "giant":
        k = min(2.9 / h, 2.7 / w)
        host.location = (-.62, -.75, 0)
        host.scale = (.8,) * 3
        host.rotation_euler.z = math.radians(38)
        host["base_location"] = tuple(host.location)

        def update(i, sec, t):
            wobble = .02 * math.sin(sec * 2.2)
            place(prop, (.45, .95, h * k / 2 + .02), k * (1 + .03 * t), (0, wobble, -.25))
            return None, (math.radians(-24), math.radians(-8))
        cams = [((-.7, -4.4, .5), (.08, 0, 1.28), 32, 0), ((-1.9, -2.4, .35), (.1, .4, 1.35), 28, 5), ((1.2, -4.6, 1.9), (.0, 0, 1.2), 33, -3)]
    elif kind == "legs":
        k = min(1.25 / h, 1.6 / w)
        lift = .5
        host.location, host.rotation_euler.z = (-.72, .55, 0), math.radians(35)
        host["base_location"] = tuple(host.location)
        skin, shoe = people.CAST[spec.get("lead") or "lead"]["skin"], "33241e"
        limbs = []
        leg = people._sculpt("prop leg", col, None, (0, 0, 0), [((0, 0, .05), (0, 0, -lift + .1), .06, .045)], skin)
        foot = people._sculpt("prop shoe", col, leg, (0, 0, -lift + .06), [((0, 0, 0), (.11, 0, -.012), .055, .05)], shoe, .4, squash=(1, 1.05, .8))
        rows, across = 2, max(3, min(6, int(w * k / .2)))
        for a in range(across):
            for b in range(rows):
                o = leg if not limbs else _copy(col, leg)
                limbs.append((o, (a / (across - 1) - .5) * w * k * .78, (b - .5) * min(.5, d * k * .7), a * 2.1 + b * math.pi))

        parts["movers"] = [o for o, *_ in limbs]

        def update(i, sec, t):
            x = -.4 + .85 * t
            place(prop, (x, -.55, lift + h * k / 2 + .025 * abs(math.sin(sec * 10))), k, (0, .05 * math.sin(sec * 10), 0))
            for o, dx, dy, phase in limbs:
                o.location = (x + dx, -.55 + dy, lift)
                o.rotation_euler = (0, .5 * math.sin(sec * 10 + phase), 0)
            return None, (0, math.radians(20 * (t - .5)))
        cams = [((.1, -4.8, .95), (0, -.2, .98), 42, 0), ((.5, -3.1, .25), (.05, -.5, .78), 30, 0), ((1.6, -4.0, 1.5), (0, -.3, .95), 42, 4)]
    elif kind == "help":
        k = min(.78 / w, .72 / h) * (1.35 if h > 1.3 * w and h > 1.2 else 1)
        other = person(spec.get("who") if spec.get("who") in {*GUESTS, *CREW} else rng.choice(list(GUESTS)), (.6, 0, 0), math.radians(-62))
        host.location, host.rotation_euler.z = (-.6, 0, 0), math.radians(62)
        host["base_location"] = tuple(host.location)
        reach = max(.12, min(.3, w * k / 2 - .02))
        deep = min(.13, d * k / 2 + .02)

        def update(i, sec, t):
            tug = .05 * math.sin(sec * 5.5)
            z = .98
            place(prop, (tug, -.14, z), k, (0, tug * .8, 0))
            parts["hands"] = {other: {"L": (reach + tug, -.14 + deep, z - .03), "R": (reach + tug, -.14 - deep, z - .03)}}
            return {"L": (-reach + tug, -.14 - deep, z - .03), "R": (-reach + tug, -.14 + deep, z - .03)}, (0, 0)
        cams = [((0, -4.3, 1.25), (0, 0, 1.08), 44, 0), ((1.35, -2.1, 1.5), (-.3, 0, 1.2), 45, 3), ((-1.35, -2.1, 1.35), (.3, 0, 1.2), 45, -3)]
    elif kind == "crowd":
        host.location = (0, -.35, 0)
        host["base_location"] = tuple(host.location)
        spots = [(-.62, .3), (.62, .3), (-1.15, .55), (1.15, .55), (-.32, .85), (.34, .85), (-.95, 1.15), (.95, 1.15)]
        for p, (x, y) in zip(others(len(spots)), spots):
            p.location, p.rotation_euler.z = (x, y, 0), math.atan2(-x, 2.2) * .9 + rng.uniform(-.15, .15)
            p["base_location"] = tuple(p.location)

        def update(i, sec, t):
            z = .95 + .015 * math.sin(sec * 3)
            place(prop, (0, -.75, z), k)
            return {"L": (-half, -.73, z), "R": (half, -.73, z)}, (0, 0)
        cams = [((.1, -4.0, 1.55), (0, 0, 1.12), 44, 0), ((-.9, -2.6, 1.15), (.1, 0, 1.2), 38, 4), ((.2, -2.2, 2.5), (0, .1, 1.0), 35, 0)]
    elif kind == "swarm":
        s = min(.42 / w, .4 / h)
        spots = []
        while len(spots) < 34:
            x, y = rng.uniform(-1.7, 1.7), rng.uniform(-1.3, 1.5)
            if abs(x) < .42 and y < .5:
                continue
            spots.append((x, y, h * s / 2 + (.36 if len(spots) > 22 else 0), rng.uniform(-3, 3), rng.uniform(0, 5)))
        copies = parts["movers"] = [_copy(col, prop) for _ in spots]

        def update(i, sec, t):
            for o, (x, y, z, turn, phase) in zip(copies, spots):
                place(o, (x, y, z + .05 * max(0, math.sin(sec * 5 + phase))), s, (.08 * math.sin(sec * 4 + phase), 0, turn))
            z = 1.0 + .02 * math.sin(sec * 3)
            place(prop, (0, -.4, z), k)
            return {"L": (-half, -.38, z), "R": (half, -.38, z)}, (0, math.radians(18 * math.sin(sec * 2.2)))
        cams = [((0, -3.9, 1.9), (0, 0, .85), 40, 0), ((.5, -2.7, .4), (0, -.1, .95), 32, -4), ((-.3, -2.2, 3.1), (0, .1, .6), 32, 0)]
    elif kind == "pile":
        bodies = others(9)
        for n, p in enumerate(bodies):
            ring, a = (0, n * math.tau / 5) if n < 5 else (1, n * math.tau / 4 + .5)
            r = .62 if ring == 0 else .3
            p.location = (r * math.cos(a), r * math.sin(a) * .8 + .2, .2 + .3 * ring)
            p.rotation_euler = (math.radians(-88 if n % 2 else 88), rng.uniform(-.4, .4), a + rng.uniform(-.5, .5))
        parts["still"] = set(bodies)
        k = min(.8 / w, .75 / h)
        host.location = (0, .2, .72)
        host["base_location"] = tuple(host.location)

        def update(i, sec, t):
            z = .72 + 1.0 + .03 * math.sin(sec * 3)
            place(prop, (0, -.2, z), k)
            hx = min(.32, w * k / 2 + .015)
            for n, p in enumerate(bodies):
                people.controls(p)["leg_L"].rotation_euler.x = .5 * math.sin(sec * 6 + n)
            return {"L": (-hx, -.18, z - .03), "R": (hx, -.18, z - .03)}, (0, 0)
        cams = [((0, -5.2, 1.5), (0, 0, 1.18), 42, 0), ((1.4, -3.4, .7), (0, 0, 1.25), 35, 4), ((-.5, -2.7, 2.3), (0, 0, 1.75), 42, 0)]
    elif kind in steps.KINDS:
        update, cams = steps.build(kind, {"col": col, "host": host, "prop": prop, "place": place, "person": person, "box": _box, "parts": parts,
                                          "w": w, "d": d, "h": h, "rng": rng, "seconds": seconds, "spec": spec, "shot": shot})
    elif kind in acts.ACTS:
        update, cams = acts.build(kind, {"col": col, "host": host, "prop": prop, "place": place, "person": person, "box": _box, "parts": parts, "copy": lambda o: _copy(col, o), "other": beside,
                                         "w": w, "d": d, "h": h, "rng": rng, "seconds": seconds, "spec": spec, "shot": shot})
        if second:
            parts["movers"].append(second)
    else:  # bed: him and it, tucked up together, seen from above
        lift = .5
        _box(col, "bed base", (0, .1, .2), (1.9, 2.5, .34), "8a5a38", .06)
        _box(col, "mattress", (0, .1, .42), (1.8, 2.4, .2), "f7f3ea", .09)
        for x in (-.44, .44):
            _box(col, "pillow", (x, .86, .58), (.7, .46, .17), "ffffff", .08)
        host.rotation_euler = (math.radians(-90), 0, 0)
        host.location = (-.42, -.68, lift + .16)
        host["base_location"] = tuple(host.location)
        k = min(.72 / w, 1.15 / h)
        quilt = _box(col, "duvet", (0, -.4, .73), (1.9, 1.6, .42), "ffc83d", .14, .85)
        fold = _box(col, "duvet fold", (0, .4, .82), (1.92, .2, .3), "fffdf5", .12, .85)
        spots = [people._ball("duvet spot", col, quilt, (x, y, .205), (.2, .2, .03), "ff7a45", .8, 20) for x in (-.66, -.22, .22, .66) for y in (-.55, -.12, .31)]
        snores = [acts.letters(col, "Z", size, c) for size, c in ((.34, "fffdf5"), (.28, "9fd0ff"), (.24, "fffdf5"), (.3, "9fd0ff"))]
        parts["movers"] = [quilt, fold, *snores]

        def update(i, sec, t):
            breath = math.sin(sec * 3.4)
            quilt.scale, quilt.location.z = (1, 1, 1 + .13 * breath), .73 + .025 * breath
            place(prop, (.45, 1.12 - h * k / 2, .92 - d * k / 2 + .03 * breath), k, (math.radians(-90), .05 * breath, 0))
            for n, o in enumerate(snores):
                p = (sec * .55 + n / 4) % 1
                o.location = ((.5 if n % 2 else -.4) + .12 * math.sin(p * 7), .75 + .25 * p, 1.1 + 1.25 * p)
                o.rotation_euler = (math.radians(65), .35 * math.sin(p * 6), 0)
                o.scale = (max(.001, .5 + .9 * p) * (1 if p < .85 else max(.001, (1 - p) / .15)),) * 3
            return None, (0, math.radians(-30 if t > .35 else 0))
        cams = [((.05, -1.2, 4.3), (.03, .5, .8), 40, 0), ((.85, -.9, 4.0), (.05, .55, .8), 40, 5), ((-.8, -.8, 4.0), (.05, .55, .8), 40, -5)]
    host.rotation_euler = tuple(host.rotation_euler)
    turn_rest = tuple(host.rotation_euler)
    prop["base_location"] = tuple(prop.location)

    cams = look_from(cams, spec.get("view"))

    from mathutils import Euler, Vector

    def face():
        """Right in on the host's deadpan face, wherever he is standing."""
        head = people.controls(host)["head"].matrix_world
        eye, aim = head @ Vector((.04, -1.32, .03)), head @ Vector((0, -.12, .0))
        return tuple(eye), tuple(aim), 62, 0

    readable = any(p in devices.DEVICES for p in spec.get("props") or [])

    def thing(side):
        """Right in on the thing it is all about. A screen is shown nearly square on, so its words can be read."""
        big = max(prop.dimensions) or .5
        at = prop.matrix_world.translation + Vector((0, 0, 0))
        away = Vector(cams[0][0]) - at
        away.z = max(.12, away.z * .5)
        away = away.normalized() * max(.95, big * 1.75)
        if readable:
            facing = prop.matrix_world.to_3x3() @ Vector((0, -1, 0))
            at = prop.matrix_world @ Vector(mid)
            tall = h * prop.matrix_world.to_scale().z
            away = facing.normalized() * max(.8, tall * 1.78)
            away.rotate(Euler((0, 0, math.radians(7 * side))))
            at = at - prop.matrix_world.to_3x3() @ Vector((0, 0, h * .14))  # the phone sits high, so the caption goes under its messages and not over them
            return tuple(at + away), tuple(at), 48, 0
        away.rotate(Euler((0, 0, math.radians(26 * side))))
        return tuple(at + away), tuple(at), 48, 3 * side

    size = max(prop.dimensions)
    close = readable or kind not in ("swarm", "giant", "pile") and .12 < size < 1.7
    close = close and kind not in acts.NO_CLOSE
    n0 = int(spec.get("shot", 0))
    guests = [p for p in parts["extras"] if p not in parts.get("still", ())][:1]
    order = [("cam", 0), *([("thing", 1)] if close else []), ("face", 0), ("cam", 1), *([("detail", 0)] if close else []), *([("guest", 0)] if guests else []), ("high", 0), ("cam", 2), *([("thing", -1)] if close else [])]
    # Lines do not all open on the same picture.
    order = order if not n0 else order[n0 % 3:] + order[:n0 % 3]
    if "beat" in spec:  # one picture for a few words: show what happens first, then get closer
        order = [*([("face", 0)] if spec.get("face") else []), ("cam", n0 % 3 if n0 and kind not in ("says", "wants") else 0), *([("thing", 1)] if close else []), ("cam", (n0 + 1) % 3), *([("guest", 0)] if guests else [])]

    def guest():
        head = people.controls(guests[0])["head"].matrix_world
        eye, aim = head @ Vector((-.05, -1.45, .02)), head @ Vector((0, -.12, .0))
        return tuple(eye), tuple(aim), 60, 0

    def detail():
        """As close as it gets: the face of the thing, or the words on its screen."""
        at = prop.matrix_world @ Vector((mid[0], mid[1] - d / 2, mid[2] + h * (-.05 if readable else .2)))
        facing = (prop.matrix_world.to_3x3() @ Vector((.12, -1, .06))).normalized()
        return tuple(at + facing * max(.6, max(w, h) * prop.matrix_world.to_scale().z * (1.44 if readable else .8))), tuple(at), 50, 0

    def high():
        eye, aim = Vector(cams[0][0]), Vector(cams[0][1])
        return tuple(raised(eye, aim, .78)), cams[0][1], cams[0][2] * .92, 0
    edit = {}

    from life import HOST, Life
    life = Life(col, prop, host, (w, d, h), mid, parts, spec, kind, seconds, readable)
    parts["movers"] = [*parts.get("movers", []), *life.movers]
    if not spec.get("move") and kind in HOST:
        spec["move"] = HOST[kind]
    picture = update

    def update(i, sec, t):
        host["base_location"] = life.rest
        got = picture(i, sec, t)
        x, y, z = host["base_location"]
        if abs(z) < .02:  # standing up, so he can jump
            host["base_location"] = (x, y, z + life.hop(sec))
        life.frame(sec, t)
        return got

    own = {o.name for o in [*_tree(prop), *_tree(host), *[q for p in [*parts["extras"], *parts.get("movers", [])] for q in _tree(p)]]}

    way_round = {}

    def raised(eye, aim, up):
        flat = Vector((eye.x - aim.x, eye.y - aim.y, 0))
        return aim + Vector((flat.x * math.cos(up), flat.y * math.cos(up), max(eye.z - aim.z, flat.length * math.sin(up))))

    def air(o):
        return o.hide_render or bool(re.search(r"^Type|haze|mote|dust|glow|rain|spark", o.name, re.I))

    def look_for_a_way(f):
        """If furniture or a wall is in the way, how to get round it: over the top, or else in front of it. Slow, so asked once a shot."""
        eye, aim, deps = Vector(f[0]), Vector(f[1]), bpy.context.evaluated_depsgraph_get()

        def reach(to):
            way, start, left = (to - aim).normalized(), aim.copy(), (to - aim).length
            for _ in range(40):
                hit, spot, _, _, o, _ = scene.ray_cast(deps, start, way, distance=left)
                if not hit:
                    return None
                if o.name not in own and not air(o) and min(o.dimensions) > .004:
                    return (spot - aim).length
                left -= (spot - start).length + .01
                start = spot + way * .01
                if left < .02:
                    return None
            return None
        blocked = reach(eye)
        if blocked is None:
            return None
        for up in (.25, .45, .65):
            if reach(raised(eye, aim, up)) is None:
                return "over", up
        return "nearer", max(.55, blocked - .12)

    def clear(f, key):
        if key not in way_round:
            way_round[key] = look_for_a_way(f)
        if way_round[key] is None:
            return f
        how, much = way_round[key]
        eye, aim, lens, roll = Vector(f[0]), Vector(f[1]), f[2], f[3]
        if how == "over":
            return tuple(raised(eye, aim, much)), f[1], lens, roll
        far = (eye - aim).length
        return tuple(aim + (eye - aim).normalized() * min(far, much)), f[1], lens * min(1, max(.5, much / far)), roll

    def framing(what, k, back=1.):
        bpy.context.view_layer.update()
        f = {"face": face, "guest": guest, "detail": detail, "high": high}[what]() if what in ("face", "guest", "detail", "high") else thing(k) if what == "thing" else cams[k % len(cams)]
        if back != 1:
            f = (tuple(m + (e - m) * back for e, m in zip(f[0], f[1])), *f[1:])
        return clear(f, (what, k, back))

    whose = {**{o.name: "prop" for o in _tree(prop)}, **{o.name: "host" for o in _tree(host)}, **{o.name: "guest" for p in parts["extras"] for o in _tree(p)}}
    for p in parts.get("movers", []):
        for o in _tree(p):
            whose.setdefault(o.name, "more")

    def sight(f):
        """What is really on screen from here: how much of the picture is the thing, the host or somebody else, and how much is something right up against the lens."""
        eye, aim, tall = Vector(f[0]), Vector(f[1]), 16 / f[2]
        deps, turn = bpy.context.evaluated_depsgraph_get(), (aim - eye).to_track_quat("-Z", "Y")
        far, got = (aim - eye).length, {"prop": 0, "host": 0, "guest": 0, "more": 0, "near": 0, "cut": 0, "half": 0}
        for row in range(11):
            for column in range(7):
                way = turn @ Vector(((column / 3 - 1) * tall * .5625 * .93, (row / 5 - 1) * tall * .93, -1)).normalized()
                start = eye
                for _ in range(6):  # straight through haze, sparks and captions
                    hit, spot, _, _, o, _ = scene.ray_cast(deps, start, way, distance=30)
                    if not hit or not air(o):
                        break
                    start = spot + way * .01
                if hit:
                    name = whose.get(o.name)
                    got["near"] += name not in ("host", "guest") and (spot - eye).length < far * .4
                    if name:
                        got[name] += 1
                        got["cut"] += name == "prop" and column in (0, 6)
                        got["half"] += name == "host" and column in (0, 6)
        return {k: v / 77 for k, v in got.items()}

    def worth(what, f):
        """0 to 1: does this picture show what it is meant to? A blank wall of colour or a hidden face is worth nothing."""
        got = sight(f)
        if got["near"] > .3 or got["prop"] > .78:
            return 0.
        if what in ("face", "guest"):
            other = got["prop"] + got["host" if what == "guest" else "guest"]
            return min(1, got["guest" if what == "guest" else "host"] / .4) * max(0, 1 - other * 3)
        people_in = got["host"] + got["guest"]
        if what in ("thing", "detail"):
            if got["more"] > .25:
                return 0.
            return min(1, got["prop"] / .15)
        shown = got["prop"] + got["more"] / 2
        whole = .72 if got["cut"] > got["prop"] * .22 or got["half"] > got["host"] * .55 else 1  # somebody is half out of the picture
        return whole * min(1, shown / .05) * (.6 + .4 * min(1, people_in / .04)) * (1 if shown + people_in > .1 else .5)

    def tested(shots):
        """Watch every shot at its start, middle and end before it is filmed. One that loses sight of things steps back, or is swapped."""
        frames, was = max(1, spec["frames"] - 1), parts.get("hands")
        rest = [(o, o.location.copy(), o.rotation_euler.copy(), o.scale.copy()) for o in scene.objects]
        out = []

        def mark(what, a, b):
            low = 1.
            for sec in (a + .04, (a + b) / 2, b - .04):
                update(min(frames, max(0, round(sec * fps))), sec, min(1, sec * fps / frames))
                low = min(low, worth(what[0], framing(*what)))
                if not low:
                    break
            return low
        for a, b, what in shots:
            again = out and out[-1][2][:2] == what[:2]  # the shot before was swapped for this one
            best = (0 if again else mark(what, a, b), what)
            others = [(*what, back) for back in (1.3, 1.7)] if what[0] not in ("face", "guest") else []
            others = [] if again else others
            others += [o for o in [("cam", 0), ("cam", 1), ("cam", 2), ("cam", 0, 1.35), ("cam", 1, 1.35), ("cam", 0, 1.8), ("high", 0)] if o != what and not (out and out[-1][2][:2] == o[:2])]
            for other in others:
                if best[0] >= .75:
                    break
                got = mark(other, a, b)
                if got > best[0] + .05:
                    best = (got, other)
            out.append((a, b, best[1]))
            edit.setdefault("worth", []).append(round(best[0], 2))
        for o, at, turn, size_ in rest:
            o.location, o.rotation_euler, o.scale = at, turn, size_
        parts["hands"] = was
        bpy.context.view_layer.update()
        return out

    def plan_edit():
        """Decided once the words are known: where the joins fall, what each picture is, and how one becomes the next."""
        at = [0., *cutting.lengths(spec.get("words"), seconds, fps, not n0), seconds]
        shots, left = [], list(order)
        for a, b in zip(at, at[1:]):
            if not shots:
                what = left.pop(0)
            else:
                if not left:
                    left = [o for o in order if o != shots[-1][2]]
                before = framing(*shots[-1][2])
                # The next picture in line that really is a change from this one.
                fresh = next((o for o in left if cutting.joins([before, framing(*o)]) == ["cut"]), left[0])
                what = left.pop(left.index(fresh))
            shots.append((a, b, what))
        shots = tested(shots)
        edit["shots"], edit["joins"] = shots, cutting.joins([framing(*w) for _, _, w in shots])
        if not n0:  # how far back the opening flight can start without a wall in the way
            near = framing(*shots[0][2])
            edit["far"] = next((f for f in (3., 2.4, 1.9, 1.5, 1.25) if look_for_a_way(cutting.flight(near, 0, 1, f)) is None), 1.15)

    def cuts():
        """The first frame after every hard cut."""
        if not edit:
            plan_edit()
        return [round(s[0] * fps) for s, j in zip(edit["shots"][1:], edit["joins"]) if j == "cut"]

    def drift(f, a, b, sec):
        near, (x, z) = cutting.push(sec, a, b), life.shake(sec)
        return (tuple(m + (e - m) * near + s for e, m, s in zip(f[0], f[1], (x, 0, z))), tuple(m + s * .6 for m, s in zip(f[1], (x, 0, z))), *f[2:])

    def cut(sec):
        if not edit:
            plan_edit()
        shots, how = edit["shots"], edit["joins"]
        n = next((i for i, x in enumerate(shots) if sec < x[1] - 1e-4), len(shots) - 1)
        a, b, what = shots[n]
        if not n0 and not n:
            return cutting.flight(framing(*what), sec, b, edit["far"])
        now, half = drift(framing(*what), a, b, sec), cutting.GLIDE / 2
        if n and how[n - 1] == "glide" and sec < a + half:
            x, y, before = shots[n - 1]
            now = cutting.between(drift(framing(*before), x, y, sec), now, (sec - a + half) / cutting.GLIDE)
        elif n < len(how) and how[n] == "glide" and sec > b - half:
            x, y, after = shots[n + 1]
            now = cutting.between(now, drift(framing(*after), x, y, sec), (sec - b + half) / cutting.GLIDE)
        return now

    def run(i):
        sec, t = i / fps, i / max(1, spec["frames"] - 1)
        parts["hands"] = {}
        hands, look = update(i, sec, t)
        if dressed:
            dressed(sec)
        host.rotation_euler = turn_rest
        return hands, look, sec, t

    def extras(sec, record=None):
        for n, p in enumerate(parts["extras"]):
            if p in parts.get("still", ()):
                continue
            people.pose(p, .5, sec + n * 1.7, "react" if kind == "help" else "idle", move=None if parts["hands"].get(p) or kind == "help" or p in parts.get("walkers", ()) else CROWD[(n + int(spec.get("shot", 0))) % len(CROWD)], jaw=0, gesture=.2, nod=0, walking=1. if p in parts.get("walkers", ()) else 0., record=record, hands=parts["hands"].get(p))
    run(0)
    shot["gag"] = {"movers": parts.get("movers", []), "run": run, "extras": extras, "cut": cut, "cuts": cuts, "edit": edit, "kind": kind, "people": parts["extras"][:3]}
    shot["studio"] = True
