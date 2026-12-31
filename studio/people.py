"""The studio's own characters: used on the factory floor and in the videos.

Hierarchy (kept so the web pages can animate it): worker_<key> > <key>_pelvis >
arms/legs, worker_<key> > <key>_head > face. Built facing -Y, about 1.45 units tall.
"""
import math
try:
    import bmesh
    import bpy
except ImportError:  # the web server only needs the names
    bmesh = bpy = None

CAST = {
    "research":   {"shirt": "4f9d8b", "hair": "4a2e1f", "style": "crop", "skin": "f0b790", "glasses": True},
    "writer":     {"shirt": "c2506b", "hair": "1f1a1a", "style": "bun", "skin": "c98a62"},
    "storyboard": {"shirt": "e0a12e", "hair": "8a4a22", "style": "curly", "skin": "f3c4a0"},
    "reviewer":   {"shirt": "4a78b8", "hair": "2a1d17", "style": "crop", "skin": "8d5a3b", "glasses": True},
    "renderer":   {"shirt": "e0662e", "hair": "23262b", "style": "cap", "skin": "e8ac83"},
    "scheduler":  {"shirt": "d9b23a", "hair": "b0652a", "style": "bob", "skin": "f6cbab"},
    "publisher":  {"shirt": "7b5cc4", "hair": "15110f", "style": "curly", "skin": "a86f4a"},
    "analytics":  {"shirt": "3f9aa6", "hair": "6b4a30", "style": "bob", "skin": "efbc96", "glasses": True},
    "lead":       {"shirt": "e8612c", "hair": "4a2e1f", "style": "crop", "skin": "f0b790"},
}


NAMES = {"lead": "Sunny", "research": "Robin", "writer": "Wren", "storyboard": "Sketch", "reviewer": "Quinn",
         "renderer": "Ray", "scheduler": "Skye", "publisher": "Piper", "analytics": "Nova"}


UPPER, LOWER = .19, .195
KNEE, SHIN = .22, .23


def two_bone(target, upper, lower, pole):
    """Rotations that put the end of a two-part limb (resting along -Z) on target."""
    from mathutils import Vector
    reach = max(abs(upper - lower) + .01, min(target.length, upper + lower - .002))
    aim = target.normalized()
    lift = math.acos(max(-1, min(1, (upper * upper + reach * reach - lower * lower) / (2 * upper * reach))))
    side = aim.cross(Vector(pole))
    if side.length < 1e-4:
        side = aim.orthogonal()
    from mathutils import Matrix
    first = Matrix.Rotation(lift, 3, side.normalized()) @ aim
    second = (aim * reach - first * upper).normalized()
    down = Vector((0, 0, -1))
    a = down.rotation_difference(first)
    b = a.inverted() @ down.rotation_difference(second)
    return a.to_euler(), b.to_euler()


def _material(hexcode, rough=.6):
    name = f"Crew.{hexcode}.{rough}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    rgb = [int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in rgb]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    return m


def _object(name, data, col, parent, loc):
    o = bpy.data.objects.new(name, data)
    col.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def _finish(name, bm, col, parent, loc, color, rough):
    d = bpy.data.meshes.new(name)
    bm.to_mesh(d)
    bm.free()
    for poly in d.polygons:
        poly.use_smooth = True
    d.materials.append(_material(color, rough))
    return _object(name, d, col, parent, loc)


def _ball(name, col, parent, loc, size, color, rough=.6, segments=20):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments * 2 // 3, radius=.5)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return _finish(name, bm, col, parent, loc, color, rough)


def _soft(name, col, parent, loc, size, color, rough=.65, round_=.42, taper=1.0):
    """A box with generously rounded edges; taper narrows the bottom."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        if v.co.z < 0:
            v.co.x *= taper
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(size) * round_, segments=4, profile=.5, affect="EDGES")
    return _finish(name, bm, col, parent, loc, color, rough)


def build(col, key, variant=None):
    c = CAST[variant or key]
    skin, shirt, hair = c["skin"], c["shirt"], c["hair"]
    n = lambda part: f"{key}_{part}"
    root = _object(f"worker_{key}", None, col, None, (0, 0, 0))
    pelvis = _object(n("pelvis"), None, col, root, (0, 0, .52))
    _soft(n("hips"), col, pelvis, (0, 0, .03), (.30, .2, .17), "2c3350")
    _soft(n("torso"), col, pelvis, (0, 0, .28), (.39, .25, .42), shirt, taper=.8)
    _soft(n("belt"), col, pelvis, (0, 0, .09), (.31, .21, .05), "1b1d24", .4)
    _ball(n("collar"), col, pelvis, (0, -.01, .485), (.19, .17, .07), "f2efe8")
    for side, x in (("L", -1), ("R", 1)):
        leg = _object(n(f"leg_{side}"), None, col, pelvis, (.085 * x, 0, -.02))
        knee = _object(n(f"knee_{side}"), None, col, leg, (0, 0, -KNEE))
        _soft(n(f"trouser_{side}"), col, leg, (0, 0, -.11), (.13, .15, .26), "2c3350", taper=.9)
        _soft(n(f"shin_{side}"), col, knee, (0, 0, -.1), (.118, .135, .25), "2c3350", taper=.85)
        _soft(n(f"shoe_{side}"), col, knee, (0, -.04, -SHIN), (.15, .25, .11), "f2efe8", .45)
        _soft(n(f"sole_{side}"), col, knee, (0, -.04, -SHIN - .045), (.155, .255, .035), "1b1d24", .5)
        arm = _object(n(f"arm_{side}"), None, col, pelvis, (.215 * x, 0, .41))
        arm.rotation_euler.y = -.09 * x
        _ball(n(f"shoulder_{side}"), col, arm, (0, 0, -.02), (.15, .15, .15), shirt)
        _soft(n(f"sleeve_{side}"), col, arm, (.012 * x, 0, -.11), (.105, .12, .23), shirt)
        elbow = _object(n(f"elbow_{side}"), None, col, arm, (.014 * x, 0, -UPPER))
        _soft(n(f"forearm_{side}"), col, elbow, (.002 * x, 0, -.08), (.078, .085, .17), skin)
        _ball(n(f"hand_{side}"), col, elbow, (.004 * x, -.005, -LOWER), (.1, .085, .12), skin)
        _ball(n(f"thumb_{side}"), col, elbow, (-.039 * x, -.03, -LOWER + .02), (.042, .042, .065), skin, segments=10)
    _soft(n("neck"), col, root, (0, 0, 1.02), (.11, .11, .14), skin)
    head = _object(n("head"), None, col, root, (0, 0, 1.22))
    _ball(n("headshape"), col, head, (0, 0, 0), (.36, .34, .38), skin, .55, 28)
    for side, x in (("L", -1), ("R", 1)):
        _ball(n(f"ear_{side}"), col, head, (.178 * x, .01, -.01), (.055, .045, .085), skin, segments=12)
        _ball(n(f"eyewhite_{side}"), col, head, (.068 * x, -.152, .02), (.082, .04, .092), "ffffff", .25)
        _ball(n(f"eye_{side}"), col, head, (.064 * x, -.171, .016), (.045, .018, .052), "2b2018", .2)
        _ball(n(f"glint_{side}"), col, head, (.055 * x, -.181, .032), (.014, .006, .015), "ffffff", .1, 8)
        lid = _ball(n(f"lid_{side}"), col, head, (.068 * x, -.153, .062), (.09, .047, .03), skin, segments=12)
        lid["rest_z"] = .062
        brow = _soft(n(f"brow_{side}"), col, head, (.07 * x, -.165, .092), (.078, .022, .022), hair)
        brow.rotation_euler.y = .08 * x
        _ball(n(f"cheek_{side}"), col, head, (.105 * x, -.138, -.052), (.06, .02, .045), "e58b7e", .7, 10)
    _ball(n("nose"), col, head, (0, -.172, -.028), (.05, .055, .058), skin, segments=14)
    mouth = _ball(n("mouth"), col, head, (0, -.158, -.093), (.095, .03, .028), "6e2430", .5, 14)
    _ball(n("lip"), col, head, (0, -.156, -.112), (.085, .032, .02), "c4685f", .45, 12)
    mouth["rest_z"] = -.093
    style = c["style"]
    _ball(n("crop"), col, head, (0, .028, .075), (.385, .36, .29), hair, .75, 24)
    _ball(n("fringe"), col, head, (-.045, -.11, .15), (.24, .12, .085), hair, .75)
    if style == "bun":
        _ball(n("bun"), col, head, (0, .09, .24), (.16, .16, .15), hair, .75)
    elif style == "bob":
        for x in (-1, 1):
            _soft(n(f"bob{x}"), col, head, (.165 * x, .05, -.045), (.085, .22, .24), hair, .75)
        _soft(n("bob_back"), col, head, (0, .14, -.04), (.34, .11, .25), hair, .75)
    elif style == "curly":
        for i in range(12):
            a = i * math.tau / 12
            _ball(n(f"curl{i}"), col, head, (.15 * math.cos(a), .045 + .13 * math.sin(a), .16 + .03 * math.sin(3 * a)), (.13, .13, .12), hair, .8, 12)
    elif style == "cap":
        _ball(n("cap"), col, head, (0, .01, .125), (.39, .37, .19), shirt)
        _soft(n("visor"), col, head, (0, -.19, .125), (.24, .16, .028), shirt)
    if c.get("glasses"):
        for x in (-1, 1):
            cx = .068 * x
            for dx, dz, w, h in ((0, .052, .11, .012), (0, -.052, .11, .012), (.052, 0, .012, .11), (-.052, 0, .012, .11)):
                _soft(n("frame"), col, head, (cx + dx, -.19, .016 + dz), (w, .012, h), "1b1d24", .3)
        _soft(n("bridge"), col, head, (0, -.19, .03), (.035, .012, .012), "1b1d24", .3)
    return root


def controls(root):
    key = root.name.split("worker_", 1)[1].split(".")[0]
    parts = {o.name.split(".")[0]: o for o in root.children_recursive}
    return {name: parts[f"{key}_{name}"] for name in ("head", "arm_L", "arm_R", "leg_L", "leg_R", "mouth", "lid_L", "lid_R", "brow_L", "brow_R", "elbow_L", "elbow_R", "knee_L", "knee_R")} | {"pelvis": parts[f"{key}_pelvis"]}


def pose(root, t, sec, action, *, jaw, gesture, nod, walking=0.0, record=None, reach=None):
    """One frame of acting: talk, blink, gesture, nod and walk."""
    c = controls(root)
    mouth = c["mouth"]
    mouth.scale.z = 1 + 2.6 * jaw
    mouth.location.z = mouth["rest_z"] - .016 * jaw
    blink = max(0.0, 1 - abs((sec % 3.1) - 1.7) / .09)
    for side in ("lid_L", "lid_R"):
        c[side].location.z = c[side]["rest_z"] - .045 * blink
        c[side].scale.z = 1 + 2.4 * blink
    angry = action in ("react", "sulk")
    c["brow_L"].rotation_euler.y = -.08 - (.35 if angry else 0)
    c["brow_R"].rotation_euler.y = .08 + (.35 if angry else 0)
    c["head"].rotation_euler = (math.radians(5 * nod + (9 if action == "sulk" else 0)), math.radians(3 * math.sin(sec * 1.3)), math.radians(6 * math.sin(sec * .9)))
    from mathutils import Vector
    pelvis = c["pelvis"]
    bounce = .018 * abs(math.sin(sec * 9)) * walking
    crouch = .045 * math.sin(math.pi * min(1, t / .25)) if action == "react" else 0
    drop = crouch + .006 * (1 + math.sin(sec * 2.6)) - bounce
    pelvis.location.z = .52 - drop
    # Legs: the feet are targets, so they stay planted while the body moves.
    for side, phase in (("L", 0.0), ("R", math.pi)):
        step = sec * 9 + phase
        foot = Vector((0, -.14 * math.sin(step) * walking, -(KNEE + SHIN) + .004 + drop + .09 * max(0, math.cos(step)) * walking))
        hip, knee = two_bone(foot, KNEE, SHIN, (0, -1, 0))
        c["leg_" + side].rotation_euler, c["knee_" + side].rotation_euler = hip, knee
    # Arms: hands are targets too, and reach for the prop when pointing or scanning.
    pointing = action in ("point", "scan", "weigh", "label", "conveyor")
    for side, x in (("L", -1), ("R", 1)):
        arm = c["arm_" + side]
        swing = .13 * math.sin(sec * 9) * walking * x
        hand = Vector((.07 * x, swing - .03, -.37))
        if angry:
            hand = hand.lerp(Vector((.19 * x, -.14, .05 + .05 * math.sin(sec * 8 + x))), gesture)
        elif pointing and side == "R":
            aim = Vector((.12, -.3, -.08))
            if reach is not None:
                shoulder = root.location + (pelvis.location + arm.location) * root.scale.x
                aim = (Vector(reach) - shoulder).normalized() * (UPPER + LOWER) * .97
            hand = hand.lerp(aim, min(1, .45 + gesture * .7))
        else:
            hand = hand.lerp(Vector((.1 * x, -.22, -.16 + .03 * math.sin(sec * 3 + x))), gesture * (1 if side == "R" else .6))
        shoulder_turn, elbow_turn = two_bone(hand, UPPER, LOWER, (x * .4, 1, -.2))
        arm.rotation_euler, c["elbow_" + side].rotation_euler = shoulder_turn, elbow_turn
    if record is not None:
        for name, o in c.items():
            o.keyframe_insert("rotation_euler", frame=record)
            if name in ("mouth", "pelvis") or name.startswith("lid"):
                o.keyframe_insert("location", frame=record)
                o.keyframe_insert("scale", frame=record)
