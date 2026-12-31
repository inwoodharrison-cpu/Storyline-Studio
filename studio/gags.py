"""How each line is staged: the host grabs, hugs, carries or faces the thing, never just stands by it.

Learned from the owner's reference: every line is a new picture with one clear, impossible idea in it.
"""
import math
import re

try:
    from studio import moves, steps
except ImportError:  # inside Blender the studio folder itself is on the path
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
    return {k: row[k] for k, options in (("staging", STAGINGS), ("view", VIEWS), ("who", {*GUESTS, *CREW}), ("sign", steps.SIGNS), ("move", moves.ACTING)) if isinstance(row.get(k), str) and row[k] in options}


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
ORDER = ("hold", "help", "carry", "crowd", "giant", "swarm", "legs", "pile", "bed")
CUES = (
    ("bed", r"bed|asleep|sleeps?|tuck\w*|pillow|duvet"),
    ("legs", r"legs|walks?|ran|runs?|running|chase|escaped?|left the house|follow\w*"),
    ("swarm", r"hundreds|dozens|forty|fifty|twenty|everywhere|another \w+ arrives|family of|more of them"),
    ("giant", r"parked|giant|enormous|bigger|as big as|size of|grown|grows"),
    ("crowd", r"everyone|everybody|queue|crowd|neighbours|strangers|watching|staring|regulars"),
    ("help", r"driver|manager|police|officer|postman|warden|boss|someone|ask \w+|tell \w+|complaint|complains?"),
    ("carry", r"carry|drag|lift|take it|bring it|move it|push"),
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
    for _, other in shot["props"][1:]:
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
    (w, d, h), mid = _size(prop)
    dressed = steps.dress(col, scene, prop, _tree(prop), (w, d, h), mid, spec["sign"]) if spec.get("sign") in steps.SIGNS else None
    parts = {"host": host, "extras": []}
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
        k = min(.72 / w, .66 / h, .5 / max(d, .01)) * (1.45 if h > 1.3 * w and h > 1.2 else 1)
        half = min(.33, w * k / 2 + .015)
    if kind == "hold":
        def update(i, sec, t):
            z = .93 + .02 * math.sin(sec * 3.1) + .05 * max(0, math.sin(sec * 1.5)) ** 6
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
        _box(col, "duvet", (0, -.4, .73), (1.9, 1.6, .42), "3f7fe6", .14, .85)
        _box(col, "duvet fold", (0, .4, .82), (1.92, .2, .3), "eaf2ff", .12, .85)

        def update(i, sec, t):
            place(prop, (.45, 1.12 - h * k / 2, .92 - d * k / 2), k, (math.radians(-90), 0, 0))
            return None, (0, math.radians(-30 if t > .35 else 0))
        cams = [((0, -1.5, 4.1), (0, .3, .7), 40, 0), ((.1, -2.6, 2.3), (0, .55, .85), 45, 0), ((-.3, -.6, 3.4), (0, .55, .8), 42, 6)]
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

    def thing(side):
        """Right in on the thing it is all about."""
        big = max(prop.dimensions) or .5
        at = prop.matrix_world.translation
        away = Vector(cams[0][0]) - at
        away.z = max(.12, away.z * .5)
        away = away.normalized() * max(.95, big * 1.75)
        away.rotate(Euler((0, 0, math.radians(26 * side))))
        return tuple(at + away), tuple(at), 48, 4 * side

    # Cut like the owner's reference: about once a second, jumping between the whole picture and something close.
    size = max(prop.dimensions)
    close = kind not in ("swarm", "giant", "pile") and .12 < size < 1.7
    steady = [("cam", 0), ("thing", 1), ("cam", 1), ("face", 0), ("cam", 2), ("thing", -1)] if close else [("cam", 0), ("face", 0), ("cam", 1), ("cam", 2)]
    order = [("face", 0), *steady] if not int(spec.get("shot", 0)) else steady
    count = max(2, round(seconds / 1.02))
    beat = seconds / count

    def cut(sec):
        n = min(count - 1, int(sec / beat))
        if n == count - 1 and count > 2:
            what, k = "cam", 0  # every line ends on the whole picture
        else:
            what, k = order[n % len(order)]
        into = sec - n * beat
        bpy.context.view_layer.update()
        eye, aim, lens, roll = face() if what == "face" else thing(k) if what == "thing" else cams[k % len(cams)]
        # Every shot is already moving: a small push in that starts fast.
        push = 1 - .07 * (1 - (1 - min(1, into / beat)) ** 2)
        return tuple(a + (e - a) * push for e, a in zip(eye, aim)), aim, lens, roll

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
            people.pose(p, .5, sec + n * 1.7, "react" if kind == "help" else "idle", move=None if parts["hands"].get(p) or kind == "help" else CROWD[(n + int(spec.get("shot", 0))) % len(CROWD)], jaw=0, gesture=.2, nod=0, record=record, hands=parts["hands"].get(p))
    run(0)
    shot["gag"] = {"movers": parts.get("movers", []), "run": run, "extras": extras, "cut": cut, "kind": kind}
    shot["studio"] = True
