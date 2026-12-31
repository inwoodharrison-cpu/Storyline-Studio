"""Scenes where the thing is treated like something else: washed, walked, put to bed, interviewed.

Each one is a step of a story in chains.py, so what is said is always exactly what is on screen.
"""
import math
from pathlib import Path

KINDS = {
    "line": "it hangs on a washing line in the garden and he pegs it up",
    "bath": "it sits in a bubble bath and he scrubs it",
    "pram": "he pushes it along in a pram",
    "lead": "he walks it on a lead and it hops along",
    "counter": "it sits on a counter while the person behind the counter looks at it",
    "dinner": "it sits across the dinner table from him with its own plate",
    "desk": "it sits behind an office desk like the boss and he stands in front",
    "pot": "it is planted in a big flowerpot and he waters it",
    "parked": "it is parked on the road between cones while a traffic warden writes it a ticket",
    "sick": "it is ill in bed under the covers and he sits beside it",
}
PLACE = {"line": "field", "bath": "laundry", "pram": "street", "lead": "street", "counter": "shop", "dinner": "kitchen",
         "desk": "station", "pot": "field", "parked": "street", "sick": "bedroom"}
SIGNS = ("cry", "ill", "sprout", "collar", "case", "tie", "ticket", "wet")


def _tube(col, name, radius, colour, rough=.5):
    """A unit-long cylinder along Z that can be stretched between two points."""
    import bmesh
    import bpy
    import people
    d = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=radius, radius2=radius, depth=1)
    bm.to_mesh(d)
    bm.free()
    d.polygons.foreach_set("use_smooth", [len(p.vertices) == 4 for p in d.polygons])
    d.materials.append(people._material(colour, rough))
    o = bpy.data.objects.new(name, d)
    col.objects.link(o)
    return o


def _cone(col, name, at, low, high, tall, colour):
    import bmesh
    import bpy
    import people
    d = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=low, radius2=high, depth=tall)
    bm.to_mesh(d)
    bm.free()
    d.polygons.foreach_set("use_smooth", [len(p.vertices) == 4 for p in d.polygons])
    d.materials.append(people._material(colour, .7))
    o = bpy.data.objects.new(name, d)
    col.objects.link(o)
    o.location = at
    edge = o.modifiers.new("Soft edge", "BEVEL")
    edge.width, edge.segments = .025, 4
    return o


def _between(o, a, b):
    from mathutils import Vector
    a, b = Vector(a), Vector(b)
    o.location, o.scale = (a + b) / 2, (1, 1, max(.001, (b - a).length))
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()


def _front(scene, root, tree, x, z):
    """The nearest point of the thing's front at this spot, or None if there is nothing there."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    best = None
    deps = bpy.context.evaluated_depsgraph_get()
    for o in tree:
        if o.type != "MESH":
            continue
        inv = o.matrix_world.inverted()
        hit = o.evaluated_get(deps).ray_cast(inv @ Vector((x, -50, z)), (inv.to_3x3() @ Vector((0, 1, 0))).normalized())
        if hit[0]:
            y = (o.matrix_world @ hit[1]).y
            best = y if best is None else min(best, y)
    return best


def dress(col, scene, prop, tree, size, mid, sign):
    """Two button eyes, and one thing that says what is wrong. The same in every shot, so it reads as a character.

    Called with the thing unscaled at the origin; everything is parented to it."""
    import bpy
    import people
    bpy.context.view_layer.update()
    w, d, h = size
    tree = list(tree)
    s = min(w, h, .9)
    if any(o.name.startswith("screen") for o in tree):
        s *= .65  # a face on a phone sits above the messages, never on top of them
    tree, moving = list(tree), []

    def add(o):
        o.parent = prop
        return o
    # Eyes sit on the real surface: the highest spot that is as far forward as the thing gets.
    gap, found = s * .13, []
    for up in (.24, .12, 0, .34, -.12):
        z = mid[2] + h * up
        spots = [_front(scene, prop, tree, mid[0] + gap * k, z) for k in (-1, 1)]
        if None not in spots and abs(spots[0] - spots[1]) < s * .12:
            found.append((min(spots), z, spots))
    if found:
        nearest = min(f[0] for f in found)
        _, z, spots = next(f for f in found if f[0] <= nearest + d * .12)
    else:
        z, spots = mid[2] + h * .12, [mid[1] - d / 2] * 2
    y = min(spots)
    for k in (-1, 1):
        x = mid[0] + gap * k
        add(people._ball("thing eye", col, None, (x, y - s * .01, z), (s * .1, s * .06, s * .11), "120d0c", .25, 20))
        add(people._ball("thing glint", col, None, (x + s * .018, y - s * .042, z + s * .025), (s * .025,) * 3, "ffffff", .1, 10))
        brow = add(people._sculpt("thing brow", col, None, (x, y - s * .02, z + s * .11), [((-s * .05, 0, 0), (s * .05, 0, 0), s * .016, s * .016)], "1d1512", voxel=max(.003, s * .008)))
        brow.rotation_euler.y = k * (.35 if sign in ("cry", "ill", "wet") else -.12)
    low, side = z - s * .3, mid[0] + s * .3
    if sign in ("cry", "wet"):
        colour = "58b8ff"
        for n in range(4 if sign == "cry" else 7):
            x = mid[0] + (gap * (-1 if n % 2 else 1) if sign == "cry" else (n / 6 - .5) * w * .9)
            o = add(people._sculpt("drop", col, None, (x, y - s * .05, z), [((0, 0, 0), (0, 0, s * .055), s * .03, s * .008)], colour, .08, voxel=max(.003, s * .009)))
            top = z - s * .05 if sign == "cry" else mid[2] - h * .42
            moving.append((o, x, y - s * .05, top, n / (4 if sign == "cry" else 7)))
    elif sign == "ill":
        stick = add(_tube(col, "thermometer", s * .018, "fdfdfd", .2))
        _between(stick, (mid[0], y, low + s * .08), (side, y - s * .16, low + s * .2))
        add(people._ball("bulb", col, None, (mid[0], y - s * .005, low + s * .075), (s * .06,) * 3, "e2433a", .2, 14))
        for angle in (.75, -.75):
            p = add(people._sculpt("plaster", col, None, (mid[0] - s * .27, y - s * .008, z + s * .24), [((-s * .08, 0, 0), (s * .08, 0, 0), s * .026, s * .026)], "f2c39a", .8, voxel=max(.003, s * .008), squash=(1, .4, 1)))
            p.rotation_euler.y = angle
    elif sign == "sprout":
        top = mid[2] + h / 2
        for n, (dx, tall, lean) in enumerate(((0, .34, .1), (-.16, .22, -.7), (.17, .24, .75))):
            stem = add(_tube(col, "stem", s * .015, "3f9d4a"))
            tip = (mid[0] + s * (dx + lean * .16), mid[1], top + s * tall)
            _between(stem, (mid[0] + s * dx * .6, mid[1], top - s * .03), tip)
            for k in (-1, 1):
                leaf = add(people._ball("leaf", col, None, (tip[0] + k * s * .07, tip[1], tip[2]), (s * .16, s * .05, s * .085), "57b84c", .6, 18))
                leaf.rotation_euler.y = -k * .5
    elif sign == "collar":
        for n in range(11):
            x = mid[0] + (n / 10 - .5) * min(w * .94, s * 1.1)
            at = _front(scene, prop, tree, x, low)
            add(people._ball("collar", col, None, (x, (at if at is not None else y) - s * .012, low), (s * .125, s * .05, s * .085), "e2433a", .5, 14))
        add(people._ball("tag", col, None, (mid[0], y - s * .06, low - s * .1), (s * .13, s * .035, s * .13), "ffcb1f", .25, 20))
    elif sign == "tie":
        add(people._sculpt("tie knot", col, None, (mid[0], y - s * .03, low + s * .05), [((-s * .02, 0, 0), (s * .02, 0, 0), s * .04, s * .04)], "e2433a", voxel=max(.003, s * .009)))
        add(people._sculpt("tie", col, None, (mid[0], y - s * .03, low), [((0, 0, 0), (0, 0, -s * .2), s * .025, s * .06), ((0, 0, -s * .2), (0, 0, -s * .27), s * .06, s * .008)], "e2433a", voxel=max(.003, s * .009), squash=(1, .45, 1)))
    elif sign == "ticket":
        from gags import _box
        t = add(_box(col, "ticket", (side, y - s * .02, low + s * .02), (s * .26, s * .02, s * .2), "fff36b", .01))
        t.rotation_euler.y = .2
        for n in range(3):
            r = add(_box(col, "print", (side, y - s * .034, low + s * (.07 - n * .05)), (s * .17, s * .01, s * .018), "223044", .002))
            r.rotation_euler.y = .2
    elif sign == "case":
        from gags import _box
        x, z0 = mid[0] + w / 2 + s * .2, mid[2] - h / 2
        add(_box(col, "suitcase", (x, y + s * .1, z0 + s * .18), (s * .4, s * .18, s * .32), "a65a2e", s * .04))
        for dx in (-.11, .11):
            add(_box(col, "strap", (x + dx * s, y + s * .1, z0 + s * .18), (s * .035, s * .19, s * .33), "5b3018", s * .01))
        add(people._sculpt("case handle", col, None, (x, y + s * .1, z0 + s * .35), [((-s * .06, 0, 0), (-s * .05, 0, s * .04), s * .014, s * .014), ((-s * .05, 0, s * .04), (s * .05, 0, s * .04), s * .014, s * .014), ((s * .05, 0, s * .04), (s * .06, 0, 0), s * .014, s * .014)], "5b3018", voxel=max(.003, s * .006)))

    def animate(sec):
        for o, x, yy, top, phase in moving:
            fall = (sec * .9 + phase) % 1
            o.location = (x, yy - s * .05 * fall, top - fall * h * (.45 if sign == "cry" else .3))
            o.scale = (1 - .4 * fall,) * 3
    animate(0)
    return animate


def build(kind, c):
    """Returns (update, cameras) for one of KINDS. c holds the helpers and objects from gags.apply."""
    import bpy
    import people
    col, host, prop, place, person, box, parts, w, d, h = (c[k] for k in ("col", "host", "prop", "place", "person", "box", "parts", "w", "d", "h"))
    rng, seconds = c["rng"], c["seconds"]

    def fit(wide, tall, deep=9):
        return min(wide / w, tall / h, deep / max(d, .01))

    def turn(angle, at):
        host.location, host.rotation_euler.z = at, math.radians(angle)
        host["base_location"] = tuple(at)

    if kind == "line":
        for x in (-1.45, 1.45):
            _between(_tube(col, "post", .045, "8a5a38", .8), (x, .35, 0), (x, .35, 2.05))
        _between(_tube(col, "rope", .012, "f4efe4", .9), (-1.45, .35, 1.95), (1.45, .35, 1.95))
        k = fit(.95, 1.05)
        for n, (x, colour) in enumerate(((-1.12, "e85a9b"), (1.05, "ffcb1f"), (1.28, "2f8fd1"))):
            people._sculpt("sock", col, None, (x, .35, 1.88), [((0, 0, 0), (0, 0, -.2), .055, .06), ((0, 0, -.2), (.09, 0, -.23), .06, .05)], colour, .8)
        pegs = [people._sculpt("peg", col, None, (0, 0, 0), [((0, 0, -.05), (0, 0, .045), .017, .02)], "e0a860", .7, voxel=.004) for _ in range(2)]
        turn(38, (-.62, -.12, 0))
        reach = min(.38, w * k * .4)

        def update(i, sec, t):
            swing = .07 * math.sin(sec * 2.1)
            place(prop, (.2 + .5 * h * k * math.sin(swing), .35, 1.95 - h * k / 2 * math.cos(swing)), k, (0, swing, 0))
            for n, p in enumerate(pegs):
                p.location = (.2 + (n * 2 - 1) * reach, .33, 1.95)
            return {"L": (.2 - reach - .05, .2, 1.72), "R": (.2 - reach + .1, .16, 1.62)}, (math.radians(-8), math.radians(10))
        return update, [((0, -4.4, 1.2), (.02, .1, 1.18), 38, 0), ((-1.5, -2.6, 1.5), (0, .3, 1.45), 40, -4), ((1.5, -2.9, .7), (.1, .2, 1.35), 40, 4)]
    if kind == "bath":
        people._sculpt("tub", col, None, (.12, 0, .36), [((-.62, 0, 0), (.62, 0, 0), .36, .36)], "ffffff", .15, voxel=.014, squash=(1, 1, .86))
        box(col, "rim", (.12, 0, .62), (2.0, .82, .09), "ffffff", .045, .15)
        for x in (-.55, .8):
            people._ball("tub foot", col, None, (x, -.18, .07), (.15, .15, .16), "ffcb1f", .25, 20)
        for _ in range(46):
            x, y = rng.uniform(-.72, .92), rng.uniform(-.3, .22)
            r = rng.uniform(.1, .24)
            people._ball("bubble", col, None, (x, y, .68 + rng.uniform(0, .05)), (r, r, r), rng.choice(("ffffff", "eaf7ff", "dff1ff")), .12, 16)
        k = fit(.95, .95, .55)
        turn(12, (-.35, .62, 0))
        brush = box(col, "brush", (0, 0, 0), (.2, .09, .07), "ff8a5c", .03)
        z = .66 + h * k * .32

        def update(i, sec, t):
            place(prop, (.22, -.02, z + .015 * math.sin(sec * 2.4)), k, (0, .05 * math.sin(sec * 3), 0))
            sx, sz = .22 - w * k * .3 + .1 * math.sin(sec * 9), min(1.35, z + h * k * .42)
            brush.location = (sx, .02, sz + .05)
            return {"L": (.1 + w * k * .2, .2, min(1.25, z + .1)), "R": (sx, .1, sz + .08)}, (math.radians(16), math.radians(-6))
        return update, [((.1, -3.7, 1.25), (.08, .1, .98), 40, 0), ((1.5, -2.5, 1.6), (.12, .1, .95), 40, 4), ((-1.0, -2.9, .75), (.1, 0, .95), 40, -4)]
    if kind == "pram":
        root = bpy.data.objects.new("pram", None)
        col.objects.link(root)
        made = [people._sculpt("pram body", col, root, (.28, 0, .72), [((-.24, 0, 0), (.26, 0, 0), .24, .24)], "ff5a4f", .45, voxel=.01, squash=(1, 1, .72))]
        box(col, "pram trim", (.29, 0, .86), (.98, .5, .06), "fff6e8", .03).parent = root
        for n in range(4):  # folded hood at the far end
            a = math.radians(12 + 26 * n)
            people._sculpt("hood", col, root, (.56, 0, .84), [((math.sin(a) * .1, -.2, math.cos(a) * .34), (math.sin(a) * .1, .2, math.cos(a) * .34), .085, .085)], "c93f3a", .6, voxel=.01)
        wheels = []
        for x in (-.02, .6):
            for y in (-.24, .24):
                wheel = people._ball("wheel", col, root, (x, y, .2), (.4, .06, .4), "2b2f3a", .5, 28)
                people._ball("hub", col, wheel, (0, 0, 0), (.16, .08, .16), "ffcb1f", .3, 16)
                box(col, "spoke", (0, 0, 0), (.05, .07, .34), "cfd6e2", .01).parent = wheel
                wheels.append(wheel)
        for y in (-.2, .2):
            r = _tube(col, "handle", .018, "cfd6e2", .25)
            r.parent = root
            _between(r, (0, y, .8), (-.36, y, 1.02))
        bar = _tube(col, "bar", .024, "2b2f3a")
        bar.parent = root
        _between(bar, (-.36, -.24, 1.02), (-.36, .24, 1.02))
        k = fit(.6, .8, .42)
        host.rotation_euler.z = math.radians(90)

        def update(i, sec, t):
            x = -.3 + .55 * t
            root.location.x = x
            for wheel in wheels:
                wheel.rotation_euler.y = x / .2
            host.location = (x - .74, 0, 0)
            host["base_location"] = (x - .74, 0, 0)
            place(prop, (x + .22, 0, .84 + h * k * .36 + .012 * math.sin(sec * 7)), k, (0, .04 * math.sin(sec * 7), 0))
            return {"L": (x - .38, .13, 1.03), "R": (x - .38, -.13, 1.03)}, (math.radians(9), 0)
        c["shot"]["stage_walk"] = True
        parts.setdefault("movers", []).append(root)
        parts["movers"] += wheels
        return update, [((.05, -4.3, 1.15), (-.06, 0, .95), 35, 0), ((1.9, -2.9, 1.35), (.1, 0, .98), 37, 3), ((-.3, -3.3, .5), (.05, 0, .95), 37, -4)]
    if kind == "lead":
        k = fit(.95, 1.0, .9)
        rope = _tube(col, "lead", .014, "e2433a", .6)
        host.rotation_euler.z = math.radians(72)

        def update(i, sec, t):
            x = -.72 + .5 * t
            hop = abs(math.sin(sec * 6.5))
            host.location = (x, .1, 0)
            host["base_location"] = (x, .1, 0)
            px, pz = x + .98 + .05 * math.sin(sec * 3), h * k / 2 + .14 * hop
            place(prop, (px, -.12, pz), k, (0, .1 * math.cos(sec * 6.5), -.35))
            hand = (x + .3, -.12, .98)
            _between(rope, hand, (px - w * k * .32, -.14, pz + h * k * .1))
            return {"R": hand}, (math.radians(10), math.radians(6))
        c["shot"]["stage_walk"] = True
        parts.setdefault("movers", []).append(rope)
        return update, [((.12, -4.3, 1.0), (.1, 0, .9), 35, 0), ((1.8, -3.0, .6), (.15, 0, .85), 37, 4), ((-.4, -3.2, 1.7), (.2, 0, .8), 37, -3)]
    if kind == "counter":
        box(col, "counter", (.1, .0, .47), (2.3, .62, .94), "f2f4f8", .04)
        box(col, "counter top", (.1, -.02, .97), (2.42, .74, .08), "2f7bd9", .03, .3)
        people._ball("desk bell", col, None, (-.62, -.12, 1.05), (.17, .17, .13), "ffcb1f", .15, 24)
        people._ball("bell top", col, None, (-.62, -.12, 1.125), (.04, .04, .04), "2b2f3a", .3, 12)
        worker = person(c["spec"].get("who") or rng.choice(["showman", "dame", "beanpole"]), (.02, .66, 0))
        k = fit(.8, .78, .6)
        turn(150, (-.66, -.72, 0))
        top = 1.01

        def update(i, sec, t):
            place(prop, (.52, -.02, top + h * k / 2), k, (0, .02 * math.sin(sec * 3), -.12))
            pat = .05 * max(0, math.sin(sec * 4))
            parts["hands"] = {worker: {"L": (.52 - w * k * .35, .16, top + h * k * .62 + pat), "R": (-.22, .2, 1.05)}}
            return {"R": (-.62, -.18, 1.2)}, (0, math.radians(-14))
        return update, [((.5, -3.9, 1.6), (-.08, .1, 1.22), 35, 0), ((1.2, -2.3, 1.65), (.2, .4, 1.4), 42, 3), ((-.1, -2.6, 1.5), (.35, .2, 1.3), 38, -3)]
    if kind == "dinner":
        people._sculpt("table", col, None, (0, 0, .78), [((-.42, 0, 0), (.42, 0, 0), .42, .42)], "ffffff", .75, voxel=.012, squash=(1, 1, .11))
        for x in (-.5, .5):
            _between(_tube(col, "table leg", .04, "8a5a38", .6), (x, .05, 0), (x, .05, .76))
        for x in (-.42, .42):
            people._ball("plate", col, None, (x, -.02, .85), (.34, .34, .04), "bfe3ff", .15, 28)
            for n, colour in enumerate(("57b84c", "f39321", "e9c79a")):
                people._ball("food", col, None, (x + .07 * math.cos(n * 2.1), -.02 + .07 * math.sin(n * 2.1), .89), (.1, .1, .07), colour, .6, 14)
        people._ball("candle flame", col, None, (0, .12, 1.12), (.04, .04, .08), "ffb52e", .3, 14)
        _between(_tube(col, "candle", .025, "fff6e8", .5), (0, .12, .84), (0, .12, 1.08))
        for x in (-.98, .98):
            box(col, "chair seat", (x, .02, .46), (.5, .5, .07), "e2733f", .03)
            box(col, "chair back", (x + (.23 if x > 0 else -.23), .02, .82), (.06, .48, .7), "e2733f", .03)
            for dx in (-.19, .19):
                for dy in (-.19, .19):
                    _between(_tube(col, "chair leg", .025, "8a5a38", .6), (x + dx, .02 + dy, 0), (x + dx, .02 + dy, .45))
        k = fit(.62, .98, .55)
        turn(76, (-.82, .02, -.06))
        fork = _tube(col, "fork", .01, "cfd6e2", .2)

        def update(i, sec, t):
            place(prop, (.92, .0, .5 + h * k / 2 + .01 * math.sin(sec * 3)), k, (0, 0, -.75))
            lift = .1 * max(0, math.sin(sec * 1.8))
            _between(fork, (-.45, -.14, 1.0 + lift), (-.38, -.12, 1.13 + lift))
            return {"R": (-.46, -.15, .98 + lift), "L": (-.45, .2, .9)}, (math.radians(4), 0)
        parts.setdefault("movers", []).append(fork)
        return update, [((0, -4.0, 1.4), (0, 0, 1.02), 33, 0), ((-1.7, -2.4, 1.55), (.35, 0, 1.05), 36, -3), ((1.7, -2.5, 1.5), (-.35, 0, 1.15), 36, 3)]
    if kind == "desk":
        box(col, "desk", (.22, 0, .4), (1.7, .7, .8), "a65a2e", .04)
        box(col, "desk top", (.22, 0, .83), (1.84, .82, .07), "c98a52", .03, .4)
        box(col, "name plate", (.22, -.38, .91), (.5, .05, .12), "ffcb1f", .015, .25)
        plate = bpy.data.curves.new("name plate words", "FONT")
        plate.body, plate.size, plate.extrude, plate.align_x, plate.align_y = "THE BOSS", .088, .004, "CENTER", "CENTER"
        plate.font = bpy.data.fonts.load(str(Path(__file__).resolve().parents[1] / "assets" / "fonts" / "LilitaOne-Regular.ttf"), check_existing=True)
        plate.materials.append(people._material("2b1a10", .5))
        plate = bpy.data.objects.new("name plate words", plate)
        col.objects.link(plate)
        plate.location, plate.rotation_euler = (.22, -.408, .91), (math.pi / 2, 0, 0)
        for n in range(6):
            box(col, "paper", (-.36 + .004 * n, -.02, .875 + .012 * n), (.26, .34, .008), "ffffff", .002).rotation_euler.z = .06 * n
        people._sculpt("office chair", col, None, (.22, .62, 1.0), [((-.18, 0, -.25), (.18, 0, -.25), .2, .2), ((-.18, 0, .3), (.18, 0, .3), .2, .2)], "2b2f3a", .6, voxel=.016, squash=(1.2, .45, 1.3))
        k = fit(.85, .95, .5)
        turn(152, (-.68, -.74, 0))

        def update(i, sec, t):
            nod = .05 * math.sin(sec * 3.4)
            place(prop, (.22, .34, .87 + h * k / 2), k, (nod, 0, 0))
            return {"L": (-.78, -.88, 1.0), "R": (-.58, -.92, 1.0)}, (0, math.radians(-16))
        return update, [((.55, -3.9, 1.55), (-.08, 0, 1.12), 34, 0), ((.3, -2.4, 1.35), (.2, .2, 1.2), 38, 0), ((-2.0, -2.6, 1.9), (0, 0, 1.1), 35, -3)]
    if kind == "pot":
        _cone(col, "pot", (.42, 0, .29), .3, .42, .56, "d9704a")
        _cone(col, "pot rim", (.42, 0, .57), .47, .47, .13, "e07c55")
        people._ball("soil", col, None, (.42, 0, .62), (.84, .84, .1), "4a2f22", .95, 30)
        can = people._sculpt("watering can", col, None, (0, 0, 0), [((0, 0, -.06), (0, 0, .06), .13, .12), ((.08, 0, -.02), (.32, 0, .14), .03, .028), ((-.12, 0, .1), (-.2, 0, .0), .02, .02), ((-.2, 0, .0), (-.12, 0, -.08), .02, .02)], "2f8fd1", .35, voxel=.009)
        drops = [people._ball("water", col, None, (0, 0, 0), (.035, .035, .06), "58b8ff", .08, 10) for _ in range(8)]
        k = fit(.85, 1.0, .8)
        turn(66, (-.72, -.05, 0))

        def update(i, sec, t):
            grow = k * (.72 + .28 * min(1, t * 1.25))
            place(prop, (.42, 0, .6 + h * grow * .46), grow, (0, .05 * math.sin(sec * 2.6), 0))
            can.location, can.rotation_euler = (-.28, -.2, 1.42), (0, .55 + .06 * math.sin(sec * 3), 0)
            for n, o in enumerate(drops):
                f = (sec * 1.7 + n / 8) % 1
                o.location = (.04 + .16 * f, -.2 + .1 * f, 1.4 - .72 * f * f - .08 * f)
            return {"R": (-.44, -.2, 1.36), "L": (-.32, -.06, 1.3)}, (math.radians(6), 0)
        parts.setdefault("movers", []).extend([can, *drops])
        return update, [((0, -4.0, 1.2), (0, 0, 1.0), 38, 0), ((1.4, -2.7, .7), (.2, 0, 1.02), 40, 4), ((-1.1, -2.7, 1.8), (.2, 0, .95), 40, -3)]
    if kind == "parked":
        k = fit(1.35, 1.35, 1.3)
        for x in (-.55, 1.12):
            people._sculpt("cone", col, None, (x, -.55, .05), [((0, 0, 0), (0, 0, .42), .13, .025)], "ff7a1f", .5, voxel=.009)
            people._sculpt("cone band", col, None, (x, -.55, .05), [((0, 0, .17), (0, 0, .24), .098, .078)], "ffffff", .5, voxel=.007)
            box(col, "cone foot", (x, -.55, .025), (.36, .36, .05), "2b2f3a", .02)
        warden = person("beanpole", (.98, -.62, 0), math.radians(-52), 1.05)
        pad = box(col, "pad", (.66, -.92, 1.1), (.2, .03, .26), "fff36b", .01)
        pad.rotation_euler = (-.5, 0, -.9)
        turn(48, (-.86, -.42, 0))

        def update(i, sec, t):
            place(prop, (.12, .42, h * k / 2), k, (0, 0, -.2))
            write = .03 * math.sin(sec * 14)
            parts["hands"] = {warden: {"R": (.66 + write, -.96, 1.16), "L": (.72, -.86, 1.02)}}
            up = .06 * math.sin(sec * 5)
            return {"L": (-.52, -.5, 1.3 + up), "R": (-.74, -.86, 1.3 - up)}, (math.radians(-4), 0)
        return update, [((.05, -4.5, 1.25), (.08, 0, 1.02), 34, 0), ((1.9, -2.7, 1.5), (.35, 0, 1.15), 38, 3), ((-1.6, -3.0, .6), (.2, 0, 1.05), 35, -4)]
    # sick: tucked up on its own, with him at the bedside
    box(col, "bed base", (.35, .2, .22), (1.25, 2.1, .36), "8a5a38", .06)
    box(col, "mattress", (.35, .2, .46), (1.18, 2.0, .2), "f7f3ea", .09)
    box(col, "headboard", (.35, 1.24, .75), (1.3, .1, 1.2), "8a5a38", .06)
    people._sculpt("pillow", col, None, (.35, .85, .66), [((-.24, 0, 0), (.24, 0, 0), .2, .2)], "ffffff", .85, voxel=.014, squash=(1.15, 1, .6))
    k = fit(.8, .95, .5)
    box(col, "duvet", (.35, -.18, .68), (1.27, 1.28, .34), "3f7fe6", .13, .85)
    box(col, "duvet fold", (.35, .42, .74), (1.29, .2, .3), "eaf2ff", .11, .85)
    bottle = people._sculpt("hot water bottle", col, None, (.62, -.25, .9), [((0, 0, 0), (0, .2, 0), .12, .11), ((0, .3, 0), (0, .36, 0), .035, .04)], "e2433a", .55, squash=(1, 1, .5))
    turn(58, (-.62, -.05, 0))

    def update(i, sec, t):
        breathe = .012 * math.sin(sec * 2.2)
        place(prop, (.35, .52, .72 + h * k * .42 + breathe), k, (math.radians(-22), .03 * math.sin(sec * 1.3), 0))
        return {"R": (.1, .02, .95), "L": (-.05, .26, .92)}, (math.radians(16), 0)
    return update, [((-.05, -3.5, 1.9), (.06, .15, 1.0), 34, 0), ((1.5, -2.2, 1.7), (.1, .3, 1.0), 38, 3), ((-.2, -2.0, 1.6), (.3, .4, 1.05), 38, -3)]
