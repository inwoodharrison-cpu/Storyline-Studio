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

# The house look: glossy clay toys. Smooth egg heads, black button eyes, thick brows,
# bright solid clothes and one signature item each, so everyone reads at a glance.
CAST = {
    "research":   {"shirt": "12a37f", "legs": "24356f", "hair": "4a2a18", "style": "tuft", "skin": "f2b48a", "glasses": True},
    "writer":     {"shirt": "ee3f7a", "legs": "3b2a78", "hair": "231a1a", "style": "bun", "skin": "c4835a"},
    "storyboard": {"shirt": "ffb000", "legs": "1d4fb8", "hair": "a4501c", "style": "curly", "skin": "f5c29c"},
    "reviewer":   {"shirt": "1f7ae0", "legs": "2a2f45", "hair": "241812", "style": "flat", "skin": "8a5436", "glasses": True},
    "renderer":   {"shirt": "ff6a1f", "legs": "1d4fb8", "hair": "ffd21f", "style": "hardhat", "skin": "eaa87e"},
    "scheduler":  {"shirt": "18b4d8", "legs": "5a3b8c", "hair": "d0661f", "style": "bob", "skin": "f7c9a4"},
    "publisher":  {"shirt": "7a48d6", "legs": "20243a", "hair": "e8364f", "style": "beanie", "skin": "a4674a"},
    "analytics":  {"shirt": "e8364f", "legs": "17566b", "hair": "6a4428", "style": "bob", "skin": "efb690", "glasses": True},
    "lead":       {"shirt": "ff5a4f", "legs": "2a3f9e", "hair": "ffcb1f", "style": "bobble", "skin": "f6bd94", "brow": "1d1512", "rollneck": True},
}

# Comedy types for the arguments and the crowds. All invented: they are kinds of comic, never a real person.
TYPES = {
    "grump":    {"shirt": "8a6a45", "legs": "4a4f57", "hair": "6f7f52", "style": "flatcap", "skin": "f0b592", "brow": "c9c5bd", "tash": "d8d4cc"},
    "showman":  {"shirt": "8a35d6", "legs": "3a1670", "hair": "f2f2f5", "style": "quiff", "skin": "d9935f", "brow": "2a1c14", "bow": "ffd21f"},
    "dame":     {"shirt": "ff4fa0", "legs": "17a99a", "hair": "e8541e", "style": "beehive", "skin": "f8c8a6", "brow": "7a2a10", "glasses": True, "beads": "fff6e0"},
    "beanpole": {"shirt": "e0a51b", "legs": "5b4636", "hair": "191316", "style": "mop", "skin": "7c4a2e", "brow": "191316", "glasses": True, "bow": "e3172b"},
}
CAST.update(TYPES)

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


def _material(hexcode, rough=.52):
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
    if "Coat Weight" in p.inputs:
        p.inputs["Coat Weight"].default_value = 0
        p.inputs["Coat Roughness"].default_value = .35
    p.inputs["Specular IOR Level"].default_value = .28
    if "Subsurface Weight" in p.inputs:  # light soaks in a little, like soft clay
        p.inputs["Subsurface Weight"].default_value = .12
        p.inputs["Subsurface Scale"].default_value = .03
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


def _ball(name, col, parent, loc, size, color, rough=.36, segments=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments * 2 // 3, radius=.5)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return _finish(name, bm, col, parent, loc, color, rough)


def _soft(name, col, parent, loc, size, color, rough=.38, round_=.48, taper=1.0):
    """A box with generously rounded edges; taper narrows the bottom."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        if v.co.z < 0:
            v.co.x *= taper
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(size) * round_, segments=8, profile=.5, affect="EDGES")
    return _finish(name, bm, col, parent, loc, color, rough)


def _capsule(bm, start, end, r1, r2):
    """A rounded, tapering sausage between two points."""
    from mathutils import Matrix, Vector
    start, end = Vector(start), Vector(end)
    axis = end - start
    for centre, radius in ((start, r1), (end, r2)):
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=radius, matrix=Matrix.Translation(centre))
    if axis.length > 1e-4:
        turn = Vector((0, 0, 1)).rotation_difference(axis.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r1, radius2=r2, depth=axis.length,
                              matrix=Matrix.Translation((start + end) / 2) @ turn)


def _sculpt(name, col, parent, loc, shapes, color, rough=.52, voxel=.0075, keep=.3, squash=(1, 1, 1)):
    """Fuse simple shapes into one seamless moulded surface, so nothing looks like stacked balls."""
    bm = bmesh.new()
    for shape in shapes:
        _capsule(bm, *shape)
    bmesh.ops.scale(bm, vec=squash, verts=bm.verts)
    o = _finish(name, bm, col, parent, loc, color, rough)
    remesh = o.modifiers.new("fuse", "REMESH")
    remesh.mode, remesh.voxel_size, remesh.use_smooth_shade = "VOXEL", voxel, True
    soften = o.modifiers.new("soften", "SMOOTH")
    soften.factor, soften.iterations = .6, 6
    o.modifiers.new("lighten", "DECIMATE").ratio = keep
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = o.data
    o.modifiers.clear()
    o.data = mesh
    bpy.data.meshes.remove(old)
    mesh.name = name
    if not mesh.materials:
        mesh.materials.append(_material(color, rough))
    for poly in mesh.polygons:
        poly.use_smooth = True
    return o


def build(col, key, variant=None):
    c = CAST[variant or key]
    skin, shirt, hair, legs = c["skin"], c["shirt"], c["hair"], c["legs"]
    n = lambda part: f"{key}_{part}"
    root = _object(f"worker_{key}", None, col, None, (0, 0, 0))
    pelvis = _object(n("pelvis"), None, col, root, (0, 0, .52))
    _sculpt(n("hips"), col, pelvis, (0, 0, 0), [((-.07, 0, .02), (.07, 0, .02), .11, .11)], legs, squash=(1, .82, 1))
    _sculpt(n("torso"), col, pelvis, (0, 0, 0), [
        ((-.02, 0, .175), (.02, 0, .175), .148, .148), ((0, 0, .175), (0, 0, .33), .158, .185), ((-.135, 0, .39), (.135, 0, .39), .1, .1),
        ((0, 0, .33), (0, 0, .46), .17, .085)], shirt, squash=(1, .8, 1))
    _sculpt(n("belt"), col, pelvis, (0, 0, .062), [((-.028, 0, 0), (.028, 0, 0), .142, .142)], "2a2019", .5, squash=(1, .84, .2))
    if c.get("rollneck"):
        for i, (z, r) in enumerate(((.462, .112), (.492, .1))):
            ring = [(r * math.cos(k * math.tau / 24), r * .86 * math.sin(k * math.tau / 24), z) for k in range(25)]
            _sculpt(n(f"roll{i}"), col, pelvis, (0, 0, 0), [(ring[k], ring[k + 1], .03, .03) for k in range(24)], shirt, voxel=.006, keep=.5)
    for x in () if c.get("rollneck") else (-1, 1):  # polo collar
        _sculpt(n("collar"), col, pelvis, (0, 0, 0), [((.012 * x, -.118, .448), (.085 * x, -.095, .472), .02, .026)], shirt, voxel=.005, keep=.4)
    for i, z in enumerate(() if c.get("rollneck") else (.40, .345)):
        _ball(n(f"button{i}"), col, pelvis, (0, -.147 + .002 * i, z), (.022, .012, .022), "fff6e8", segments=16)
    for side, x in (("L", -1), ("R", 1)):
        leg = _object(n(f"leg_{side}"), None, col, pelvis, (.082 * x, 0, -.02))
        knee = _object(n(f"knee_{side}"), None, col, leg, (0, 0, -KNEE))
        _sculpt(n(f"trouser_{side}"), col, leg, (0, 0, 0), [((0, 0, .02), (0, 0, -KNEE), .082, .068)], legs)
        _sculpt(n(f"shin_{side}"), col, knee, (0, 0, 0), [((0, 0, 0), (0, 0, -.19), .069, .058)], legs)
        _sculpt(n(f"shoe_{side}"), col, knee, (0, 0, -SHIN), [((0, .02, .005), (0, -.14, -.005), .075, .07), ((0, .0, .02), (0, .0, .055), .068, .062)], "33241e", .35, squash=(1.08, 1, .82))
        _sculpt(n(f"sole_{side}"), col, knee, (0, -.06, -SHIN - .052), [((0, .07, 0), (0, -.075, 0), .08, .078)], "f4efe4", .6, squash=(1.1, 1, .26))
        arm = _object(n(f"arm_{side}"), None, col, pelvis, (.218 * x, 0, .41))
        arm.rotation_euler.y = -.09 * x
        _sculpt(n(f"sleeve_{side}"), col, arm, (0, 0, 0), [((-.02 * x, 0, -.005), (.008 * x, 0, -UPPER if c.get("rollneck") else -.11), .088, .07 if c.get("rollneck") else .076)], shirt)
        _sculpt(n(f"upper_{side}"), col, arm, (0, 0, 0), [((.006 * x, 0, -.1), (.014 * x, 0, -UPPER), .057, .054)], skin, voxel=.006)
        elbow = _object(n(f"elbow_{side}"), None, col, arm, (.014 * x, 0, -UPPER))
        _sculpt(n(f"forearm_{side}"), col, elbow, (0, 0, 0), [((0, 0, 0), (.003 * x, 0, -.145), .066 if c.get("rollneck") else .054, .056 if c.get("rollneck") else .046)], shirt if c.get("rollneck") else skin, voxel=.005)
        # A real hand: palm, four fingers and a thumb, moulded together.
        h = -LOWER
        fingers = [((dx * x, -.008, h - .03), (dx * 1.12 * x, -.022, h - z), .0215, .02) for dx, z in ((-.041, .085), (-.0135, .1), (.0145, .097), (.041, .078))]
        _sculpt(n(f"hand_{side}"), col, elbow, (.003 * x, 0, 0), [
            ((0, 0, h + .045), (0, -.004, h - .025), .044, .056),
            ((-.046 * x, -.012, h + .012), (-.088 * x, -.044, h - .028), .027, .022), *fingers], skin, voxel=.0045, keep=.45)
    _sculpt(n("neck"), col, root, (0, 0, 0), [((0, 0, .97), (0, 0, 1.09), .062, .058)], skin)
    head = _object(n("head"), None, col, root, (0, 0, 1.27))
    # Tall, friendly head with one long nose: the look everything else is built around.
    _sculpt(n("headshape"), col, head, (0, 0, 0), [
        ((0, 0, -.09), (0, 0, .13), .166, .17)], skin, voxel=.008, keep=.35, squash=(1, .92, 1))
    _sculpt(n("nose"), col, head, (0, 0, 0), [((0, -.142, .03), (0, -.196, -.062), .021, .043)], skin, voxel=.004, keep=.45)
    for side, x in (("L", -1), ("R", 1)):
        _sculpt(n(f"ear_{side}"), col, head, (.158 * x, .012, -.005), [((0, 0, -.022), (.004 * x, 0, .022), .026, .032)], skin, voxel=.004, keep=.4, squash=(.7, .8, 1))
        _ball(n(f"eye_{side}"), col, head, (.062 * x, -.148, .022), (.036, .024, .036), "120d0c", .3)
        _ball(n(f"glint_{side}"), col, head, (.055 * x, -.161, .031), (.007, .004, .007), "ffffff", .1, 10)
        lid = _ball(n(f"lid_{side}"), col, head, (.062 * x, -.142, .072), (.05, .034, .018), skin, segments=16)
        lid["rest_z"] = .072
        brow = _sculpt(n(f"brow_{side}"), col, head, (.068 * x, -.154, .079), [((-.036, 0, 0), (0, -.004, .009), .016, .019), ((0, -.004, .009), (.036, 0, 0), .019, .016)], c.get("brow") or ("241a14" if c["style"] == "hardhat" else hair), .7, voxel=.004, keep=.45)
        brow.rotation_euler.y = .08 * x
    mouth = _ball(n("mouth"), col, head, (0, -.147, -.122), (.05, .02, .011), "7a4636", .6, 20)
    mouth["rest_z"] = -.122
    style = c["style"]
    top = [((0, .012, .12), (0, .012, .135), .163, .158)]
    if style == "tuft":
        _sculpt(n("tuft"), col, head, (0, -.03, .265), [((-.05, 0, 0), (.0, 0, .03), .04, .05), ((0, 0, .03), (.075, -.01, .005), .05, .025)], hair, .75)
    elif style in ("bun", "bob", "curly"):
        lumps = list(top)
        if style == "bun":
            lumps.append(((0, .07, .29), (0, .07, .3), .085, .085))
        elif style == "bob":
            lumps += [((.145 * x, .055, .13), (.155 * x, .045, -.075), .075, .062) for x in (-1, 1)]
            lumps.append(((0, .1, .12), (0, .11, -.06), .12, .09))
        else:
            lumps += [((.14 * math.cos(a), .04 + .12 * math.sin(a), .19), (.145 * math.cos(a), .045 + .125 * math.sin(a), .19), .066, .066) for a in (i * math.tau / 11 for i in range(11))]
        hairpiece = _sculpt(n("hair"), col, head, (0, 0, 0), lumps, hair, .75, voxel=.008)
        # Trim the front so the face stays clear.
        for v in hairpiece.data.vertices:
            if v.co.y < -.07 and v.co.z < .15:
                v.co.y = -.07 + (v.co.y + .07) * .2
    elif style == "flat":
        _sculpt(n("flattop"), col, head, (0, .01, .235), [((x, y, 0), (x, y, .03), .06, .06) for x in (-.085, 0, .085) for y in (-.06, .06)], hair, .75)
    elif style in ("cap", "beanie"):
        _sculpt(n(style), col, head, (0, .008, 0), [((0, 0, .155), (0, 0, .175), .168, .148)], hair, .4)
        if style == "cap":
            _sculpt(n("visor"), col, head, (0, -.165, .155), [((-.06, 0, 0), (.06, 0, 0), .05, .05), ((0, -.04, 0), (0, .02, 0), .06, .06)], hair, .4, squash=(1, 1, .28))
            _ball(n("capbutton"), col, head, (0, .008, .322), (.042, .042, .024), "fff6e8", .4, 12)
        else:
            _sculpt(n("beanie_band"), col, head, (0, .008, .14), [((0, 0, 0), (0, 0, .03), .175, .172)], hair, .8)
            _ball(n("bobble"), col, head, (0, .008, .345), (.09, .09, .09), "fff6e8", .8, 16)
    elif style == "bobble":
        # Sunny's hat: you should know him from the outline alone.
        _sculpt(n("hat"), col, head, (0, .006, 0), [((0, 0, .15), (0, .012, .235), .183, .135)], hair, .75, voxel=.008)
        rib = [(.166 * math.cos(k * math.tau / 26), .158 * math.sin(k * math.tau / 26)) for k in range(26)]
        _sculpt(n("cuff"), col, head, (0, .004, .137), [((a, b, -.034), (a * 1.02, b * 1.02, .036), .0275, .0275) for a, b in rib], hair, .8, voxel=.006, keep=.5)
        fluff = [(math.sqrt(1 - z * z) * math.cos(k * 2.4), math.sqrt(1 - z * z) * math.sin(k * 2.4), z) for k in range(42) for z in (1 - 2 * (k + .5) / 42,)]
        _sculpt(n("pom"), col, head, (0, .02, .455), [((0, 0, 0), (0, 0, .001), .088, .088)] + [((a * .07, b * .07, z * .07), (a * .096, b * .096, z * .096), .023, .018) for a, b, z in fluff], "fffaf0", .9, voxel=.007, keep=.5)
    elif style == "flatcap":
        _sculpt(n("cap"), col, head, (0, 0, 0), [((0, .01, .17), (0, .02, .2), .178, .168), ((-.07, .06, .21), (.07, .06, .21), .13, .13), ((-.07, -.1, .19), (.07, -.1, .19), .08, .08)], hair, .9, squash=(1.08, 1.05, 1))
        _sculpt(n("peak"), col, head, (0, -.2, .15), [((-.075, 0, 0), (.075, 0, 0), .045, .045)], hair, .9, squash=(1, 1.1, .35))
        for x in (-1, 1):
            _sculpt(n("sides"), col, head, (0, 0, 0), [((.15 * x, .05, .07), (.152 * x, .06, .0), .035, .028)], "d8d4cc", .8, voxel=.006)
    elif style == "quiff":
        _sculpt(n("quiff"), col, head, (0, 0, 0), [((0, .05, .14), (0, .04, .17), .165, .15), ((-.09, -.11, .25), (.07, -.13, .3), .06, .085), ((.07, -.13, .3), (.02, -.02, .36), .085, .07), ((-.04, .02, .27), (.05, .06, .28), .1, .1)], hair, .5, voxel=.007, keep=.4)
    elif style == "beehive":
        _sculpt(n("beehive"), col, head, (0, 0, 0), [((0, .05, .14), (0, .05, .19), .175, .17), ((0, .05, .26), (0, .05, .3), .16, .15), ((0, .045, .38), (0, .045, .42), .13, .115), ((0, .04, .48), (0, .04, .5), .09, .07)]
                + [((.15 * x, .06, .1), (.165 * x, .07, -.1), .06, .045) for x in (-1, 1)], hair, .55, voxel=.008, keep=.35)
        for x in (-1, 1):
            _ball(n("earring"), col, head, (.185 * x, -.01, -.085), (.05, .05, .05), "ffd21f", .25, 16)
    elif style == "mop":
        lumps = [((0, .03, .16), (0, .03, .2), .16, .15)]
        for k in range(26):
            z = .08 + .92 * (k + .5) / 26
            a, w = k * 2.4, math.sqrt(max(0, 1 - z * z))
            if w * math.sin(a) < -.55 and z < .45:
                continue
            lumps.append(((.17 * w * math.cos(a), .03 + .17 * w * math.sin(a), .14 + .17 * z), (.215 * w * math.cos(a), .03 + .215 * w * math.sin(a), .14 + .225 * z), .055, .05))
        _sculpt(n("mop"), col, head, (0, 0, 0), lumps, hair, .85, voxel=.008, keep=.35)
    elif style == "hardhat":
        _sculpt(n("hat"), col, head, (0, 0, 0), [((0, 0, .165), (0, 0, .185), .175, .15)], hair, .22)
        _sculpt(n("hatbrim"), col, head, (0, -.012, .15), [((-.01, 0, 0), (.01, 0, 0), .205, .205)], hair, .22, squash=(1, 1, .12))
        _sculpt(n("hatrib"), col, head, (0, 0, .325), [((0, -.11, -.02), (0, 0, .004), .022, .028), ((0, 0, .004), (0, .11, -.02), .028, .022)], hair, .22)
    if c.get("tash"):  # a proper walrus
        _sculpt(n("tash"), col, head, (0, -.168, -.108), [((0, 0, .008), (.055 * x, .004, -.006), .026, .024) for x in (-1, 1)] + [((.055 * x, .004, -.006), (.088 * x, .012, -.04), .024, .013) for x in (-1, 1)], c["tash"], .8, voxel=.0045, keep=.45)
        mouth.scale = (.01, .01, .01)
    if c.get("bow"):
        _sculpt(n("bow"), col, pelvis, (0, -.148, .455), [((.012 * x, 0, 0), (.075 * x, 0, 0), .018, .045) for x in (-1, 1)], c["bow"], .4, voxel=.005, keep=.45, squash=(1, .6, 1))
        _ball(n("knot"), col, pelvis, (0, -.168, .455), (.04, .03, .045), c["bow"], .4, 16)
    if c.get("beads"):
        for k in range(15):
            a = math.pi * (k / 14)
            _ball(n("bead"), col, pelvis, (.125 * math.cos(a), -.085 - .075 * math.sin(a), .465 - .06 * math.sin(a)), (.036, .036, .036), c["beads"], .2, 14)
    if c.get("glasses"):
        import mathutils
        for x in (-1, 1):
            ring = [(.062 * x + .041 * math.cos(i * math.tau / 20), -.176, .022 + .041 * math.sin(i * math.tau / 20)) for i in range(21)]
            _sculpt(n("frame"), col, head, (0, 0, 0), [(ring[i], ring[i + 1], .0065, .0065) for i in range(20)], "1b1d24", .25, voxel=.0028, keep=.5)
        _sculpt(n("bridge"), col, head, (0, 0, 0), [((-.022, -.178, .03), (.022, -.178, .03), .006, .006)], "1b1d24", .25, voxel=.0028, keep=.6)
    return root


def controls(root):
    key = root.name.split("worker_", 1)[1].split(".")[0]
    parts = {o.name.split(".")[0]: o for o in root.children_recursive}
    return {name: parts[f"{key}_{name}"] for name in ("head", "arm_L", "arm_R", "leg_L", "leg_R", "mouth", "lid_L", "lid_R", "brow_L", "brow_R", "elbow_L", "elbow_R", "knee_L", "knee_R")} | {"pelvis": parts[f"{key}_pelvis"]}


def pose(root, t, sec, action, *, jaw, gesture, nod, walking=0.0, record=None, reach=None, hands=None, look=None):
    """One frame of acting: talk, blink, gesture, nod and walk."""
    c = controls(root)
    mouth = c["mouth"]
    # A voice over tells the story, so the face stays deadpan and the brows do the acting.
    mouth.location.z = mouth["rest_z"]
    blink = max(0.0, 1 - abs((sec % 3.1) - 1.7) / .09)
    for side in ("lid_L", "lid_R"):
        c[side].location.z = c[side]["rest_z"] - .045 * blink
        c[side].scale = (1, 1, 1 + 2.4 * blink) if blink > .05 else (.01, .01, .01)
    angry = action in ("react", "sulk")
    lift = .5 + .5 * math.sin(sec * 1.9)
    c["brow_L"].rotation_euler.y = -.08 - (.38 if angry else -.1)
    c["brow_R"].rotation_euler.y = .08 + (.38 if angry else .12 * lift)
    c["brow_R"].location.z = .079 + (0 if angry else .03 * lift * max(gesture, .3))
    c["head"].rotation_euler = (math.radians(5 * nod + (9 if action == "sulk" else 0)), math.radians(3 * math.sin(sec * 1.3)), math.radians(6 * math.sin(sec * .9)))
    if look:
        c["head"].rotation_euler.x += look[0]
        c["head"].rotation_euler.z += look[1]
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
        if hands and hands.get(side) is not None:  # holding something: hands go exactly there
            bpy.context.view_layer.update()
            hand = pelvis.matrix_world.inverted() @ Vector(hands[side]) - arm.location
        shoulder_turn, elbow_turn = two_bone(hand, UPPER, LOWER, (x * .4, 1, -.2))
        arm.rotation_euler, c["elbow_" + side].rotation_euler = shoulder_turn, elbow_turn
    if record is not None:
        for name, o in c.items():
            o.keyframe_insert("rotation_euler", frame=record)
            if name in ("mouth", "pelvis") or name.startswith(("lid", "brow")):
                o.keyframe_insert("location", frame=record)
                o.keyframe_insert("scale", frame=record)
