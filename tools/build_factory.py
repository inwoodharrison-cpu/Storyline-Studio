"""Build the factory floor in Blender: python tools/build_factory.py (needs bpy) or blender -b -P.

Positions are written in the web page's coordinates (x right, y up, z towards viewer).
Procedural image textures, displaced brickwork, fractal trees, alpha-masked mesh
fencing and baked ambient occlusion are all made here.
"""
import math, os, random, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

# FLOOR=studio builds the floor upstairs: the same building, size, light and materials, with a room per agent.
FLOOR = os.getenv("FLOOR", "factory")
OUT = Path(__file__).resolve().parents[1] / "game-ui" / "src" / {"studio": "studio-floor.glb", "lift": "lift.glb", "outside": "outside.glb", "tower": "tower.glb"}.get(FLOOR, "factory-world.glb")
GAP, COUNT = 5.2, 8
END = GAP * (COUNT - 1)
rng = random.Random(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def B(p):  # page coordinates -> Blender
    return Vector((p[0], -p[2], p[1]))


def noise(size, cells, seed):
    g = np.random.default_rng(seed).random((cells + 1, cells + 1))
    g[-1], g[:, -1] = g[0], g[:, 0]
    t = np.linspace(0, cells, size, endpoint=False)
    i, f = t.astype(int), t % 1
    f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f
    b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f
    return a * (1 - f[:, None]) + b * f[:, None]


def image(name, rgb, alpha=None):
    size = rgb.shape[0]
    img = bpy.data.images.new(name, size, size, alpha=alpha is not None)
    data = np.ones((size, size, 4), dtype=np.float32)
    data[..., :3] = np.clip(rgb, 0, 1)
    if alpha is not None:
        data[..., 3] = alpha
    img.pixels.foreach_set(data.ravel())
    img.pack()
    return img


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


THEME = os.getenv("THEME", "neon")
PREVIEW = os.getenv("PREVIEW", "")
TEX = Path(__file__).resolve().parents[1] / "assets" / "polyhaven" / "tex"
PALETTES = {
    "daylight": {},
    "neon": {"white": "59627a", "blue": "3b4767", "yellow": "ff9a1f", "wood": "6b5a52", "teal": "12b8c9", "steel": "59667a"},
    "lab": {"blue": "d9dee3", "yellow": "ff6a2b", "red": "ff6a2b", "teal": "2c3a47", "white": "f4f6f7", "darksteel": "49545f", "green": "4c9c5c"},
}


def scanned(name, m):
    """Swap in photo-scanned CC0 textures (Poly Haven) when they have been downloaded."""
    name = "wood" if FLOOR == "studio" and name == "floor" else name
    if not (TEX / f"{name}_diff.jpg").is_file():
        return
    tree = m.node_tree
    p = tree.nodes["Principled BSDF"]
    for suffix, socket in (("diff", "Base Color"), ("rough", "Roughness"), ("nor_gl", "Normal")):
        img = bpy.data.images.load(str(TEX / f"{name}_{suffix}.jpg"))
        img.scale(512, 512)
        img.file_format = "JPEG"
        img.pack()
        if suffix != "diff":
            img.colorspace_settings.name = "Non-Color"
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = img
        out = node.outputs["Color"]
        if suffix == "nor_gl":
            normal = tree.nodes.new("ShaderNodeNormalMap")
            tree.links.new(out, normal.inputs["Color"])
            out = normal.outputs["Normal"]
        tree.links.new(out, p.inputs[socket])


def linear(v):
    return tuple(((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92 for c in v)


MATS = {}


def mat(name, color="ffffff", rough=.6, metal=0., tex=None, emit=0., alpha=False):
    if name in MATS:
        return MATS[name]
    color = PALETTES[THEME].get(name, color)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    c = (*linear(hexrgb(color)), 1)
    p.inputs["Base Color"].default_value = c
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = c
        p.inputs["Emission Strength"].default_value = emit
    if tex:
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = tex
        m.node_tree.links.new(node.outputs["Color"], p.inputs["Base Color"])
        if alpha:
            m.node_tree.links.new(node.outputs["Alpha"], p.inputs["Alpha"])
    MATS[name] = m
    return m


# Procedural textures
S = 256
yy, xx = np.mgrid[0:S, 0:S]
conc = hexrgb("8f98a0")[None, None] * (.86 + .28 * (noise(S, 8, 1) * .6 + noise(S, 64, 2) * .4))[..., None]
conc[(xx < 2) | (yy < 2)] *= .72
brick_row = yy // 32
mortar = ((yy % 32) < 3) | (((xx + (brick_row % 2) * 32) % 64) < 3)
brick = hexrgb("a9533c")[None, None] * (.8 + .4 * noise(S, 16, 3))[..., None]
brick[mortar] = hexrgb("c9bfae")
plate = hexrgb("8b949c")[None, None] * (.9 + .2 * noise(S, 32, 4))[..., None]
plate[(((xx + yy) % 32) < 5) & (((xx // 32 + yy // 32) % 2) == 0)] *= 1.3
wood = hexrgb("b0855a")[None, None] * (.82 + .3 * noise(S, 4, 5) + .08 * np.sin(yy / 3 + 9 * noise(S, 8, 6)))[..., None]
hazard = np.where((((xx + yy) // 32) % 2)[..., None] == 0, hexrgb("f5b800"), hexrgb("20252b"))
wire = ((((xx + yy) % 32) < 4) | (((xx - yy) % 32) < 4)).astype(np.float32)

mat("floor", rough=.35, tex=image("concrete", wood if FLOOR == "studio" else conc))
mat("brick", rough=.85, tex=image("brick", brick))
mat("plate", rough=.4, metal=.6, tex=image("plate", plate))
mat("wood", rough=.6, tex=image("wood", wood))
mat("hazard", rough=.5, tex=image("hazard", hazard))
mat("fence", rough=.5, metal=.7, tex=image("wire", np.full((S, S, 3), .55), wire), alpha=True)
for _name in ("floor", "brick", "plate", "wood"):
    scanned(_name, MATS[_name])
mat("steel", "6f7f8f", .35, .8)
mat("darksteel", "26313d", .45, .7)
mat("white", "e8ecea", .5)
mat("yellow", "f5b800", .38, .2)
mat("blue", "2f63c9", .38, .25)
mat("red", "d2463a", .4, .2)
mat("teal", "1f9d93", .4, .2)
mat("green", "3c8f4f", .7)
mat("leaf2", "62ad55", .7)
mat("trunk", "6b4a30", .9)
if FLOOR == "outside":
    mat("leaf3", "86b93f", .75); mat("leaf4", "2f7a4d", .75); mat("stone", "9a948c", .85); mat("paving", "cfc6b8", .9)
mat("black", "14171b", .5)
mat("glass", {"neon": "1d2a55", "lab": "eef7ff"}.get(THEME, "bfe6ff"), .1, 0, emit=1.5)
mat("glow_pink", "ff4fa3", .3, 0, emit=3)
mat("lamp", "fff0c8", .4, 0, emit=4)
mat("glow_cyan", "5fe0ff", .3, 0, emit=2.5)
mat("glow_green", "7cf29a", .3, 0, emit=2.5)


def link(name, verts, faces, m, uvs=None):
    d = bpy.data.meshes.new(name)
    d.from_pydata([B(v) for v in verts], [], faces)
    d.update()
    d.materials.append(MATS[m])
    layer = d.uv_layers.new(name="UVMap")
    for poly in d.polygons:
        n = poly.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = d.vertices[d.loops[li].vertex_index].co
            u, v = [co[i] for i in range(3) if i != axis]
            layer.data[li].uv = (u / 2, v / 2)
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    return o


def box(p, size, m, bevel=.03):
    x, y, z = p
    w, h, d = (s / 2 for s in size)
    v = [(x - w, y - h, z + d), (x + w, y - h, z + d), (x + w, y - h, z - d), (x - w, y - h, z - d),
         (x - w, y + h, z + d), (x + w, y + h, z + d), (x + w, y + h, z - d), (x - w, y + h, z - d)]
    o = link("box", v, [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m)
    if bevel and min(size) > .08:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = min(bevel, min(size) * .2), 2
    return o


def tube(a, b, r, m, n=10, r2=None):
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    r2 = r if r2 is None else r2
    v = [tuple(c + (side * math.cos(i * math.tau / n) + other * math.sin(i * math.tau / n)) * rad)
         for c, rad in ((a, r), (b, r2)) for i in range(n)]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return link("tube", v, f, m)


def ball(p, r, m, squash=1.0):
    phi = (1 + 5 ** .5) / 2
    base = [(-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0), (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi), (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    k = r / (1 + phi * phi) ** .5
    return link("ball", [(p[0] + x * k, p[1] + y * k * squash, p[2] + z * k) for x, y, z in base], f, m)


def grid(x0, x1, nx, a0, a1, na, fn, m):
    v = [fn(x0 + (x1 - x0) * i / nx, a0 + (a1 - a0) * j / na) for j in range(na + 1) for i in range(nx + 1)]
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(na) for i in range(nx)]
    return link("grid", v, f, m)


def shell():
    # Floor, walkway and displaced brick back wall
    grid(-9, END + 9, 190, 7, -6.4, 44, lambda x, z: (x, 0, z), "floor")
    if FLOOR == "factory":
        grid(-9, END + 9, 190, 3.35, 3.05, 1, lambda x, z: (x, .012, z), "hazard")
        grid(-9, END + 9, 190, .0, -.28, 1, lambda x, z: (x, .012, z), "hazard")


    def wall(x, y):
        row = int(y / .25)
        joint = (y % .25) < .03 or ((x + (row % 2) * .25) % .5) < .03
        return (x, y, -6.4 + (0 if joint else .045) + rng.uniform(-.006, .006))


    grid(-9, END + 9, 360, 0, 1.7, 18, wall, {"daylight": "brick", "neon": "plate", "lab": "white"}[THEME])
    if THEME == "neon":
        for y, m in ((1.75, "glow_pink"), (6.0, "glow_cyan")):
            tube((-9, y, -6.2), (END + 9, y, -6.2), .045, m, 6)
        for z in (-.34, 3.0):
            tube((-9, .05, z), (END + 9, .05, z), .025, "glow_cyan", 6)
    grid(-9, END + 9, 60, 1.7, 6.6, 8, lambda x, y: (x, y, -6.4), "darksteel" if THEME == "neon" else "white")
    # Tall windows, girders, trusses, ducts and hanging lamps
    for i in range(-1, COUNT + 1):
        cx = i * GAP + GAP / 2
        box((cx, 3.95, -6.36), (2.9, 3.3, .04), "glass", 0)
        for dx in (-1.47, -.49, .49, 1.47):
            box((cx + dx, 3.95, -6.3), (.07, 3.36, .07), "darksteel", 0)
        for y in (2.3, 3.4, 4.5, 5.6):
            box((cx, y, -6.3), (3.0, .07, .07), "darksteel", 0)
    for i in range(-2, COUNT + 1):
        x = i * GAP + GAP * .08 + 2.45
        box((x, 3.3, -6.15), (.26, 6.6, .26), "blue")
        box((x, 6.55, -1.6), (.14, .22, 9.4), "blue")
        for k in range(7):
            z = -5.9 + k * 1.3
            tube((x, 6.45, z), (x, 5.95, z + .65), .035, "blue", 6)
            tube((x, 5.95, z + .65), (x, 6.45, z + 1.3), .035, "blue", 6)
        box((x, 5.92, -1.6), (.1, .1, 9.1), "blue", 0)
    tube((-9, 5.6, -5.7), (END + 9, 5.6, -5.7), .28, "steel", 14)
    tube((-9, 2.05, -6.15), (END + 9, 2.05, -6.15), .07, "yellow")
    tube((-9, 1.85, -6.18), (END + 9, 1.85, -6.18), .045, "red")
    for i in range(COUNT):
        x = i * GAP
        for dx in (-1.1, 1.3):
            tube((x + dx, 6.5, -1.7), (x + dx, 4.75, -1.7), .015, "black", 6)
            tube((x + dx, 4.75, -1.7), (x + dx, 4.45, -1.7), .09, "teal", 16, .36)
            ball((x + dx, 4.44, -1.7), .12, "lamp", .5)




def conveyor():
    # Conveyor: frame, rollers, legs and motor housings (the moving belt is drawn by the page)
    for z in (.34, 1.46):
        box((END / 2, .86, z), (END + 4.6, .2, .09), "yellow")
    for i in range(int((END + 4.4) / .34)):
        x = -2.2 + i * .34
        tube((x, .9, .36), (x, .9, 1.44), .065, "steel", 8)
    x = -2.0
    while x < END + 2.2:
        for z in (.4, 1.4):
            box((x, .42, z), (.1, .84, .1), "darksteel")
            box((x, .03, z), (.26, .06, .26), "darksteel")
        box((x, .3, .9), (.06, .06, 1.0), "darksteel", 0)
        x += 1.73
    for i in range(COUNT):
        box((i * GAP + 1.9, .62, 1.62), (.55, .36, .3), "blue")
        ball((i * GAP + 2.05, .68, 1.8), .05, "glow_green")


def desk(x):
    box((x, 1.05, -.95), (2.05, .11, .82), "wood")
    for dx in (-.93, .93):
        box((x + dx, .5, -.95), (.09, 1.0, .72), "darksteel")
    box((x - .55, 1.14, -.8), (.55, .05, .2), "black")
    box((x + .45, 1.45, -1.12), (.95, .6, .06), "black")
    box((x + .45, 1.16, -1.12), (.09, .14, .09), "steel")
    ball((x + .8, 1.2, -.75), .08, "red")


def tree(p, v, r, depth):
    a = Vector(p)
    b = a + Vector(v)
    tube(a, b, r, "trunk", 7, r * .72)
    if depth:
        length = Vector(v).length * .72
        for j in range(3):
            ang = j * math.tau / 3 + rng.uniform(-.4, .4) + depth
            d = (Vector(v).normalized() + Vector((math.cos(ang) * .75, rng.uniform(0, .3), math.sin(ang) * .75))).normalized() * length
            tree(tuple(b), tuple(d), r * .62, depth - 1)
    else:
        ball(tuple(b), rng.uniform(.14, .2), rng.choice(("green", "leaf2")), .8)


def planter(x, z):
    box((x, .28, z), (.8, .56, .8), "teal")
    box((x, .57, z), (.68, .03, .68), "black", 0)
    tree((x, .55, z), (0, .62, 0), .085, 3)


def shelf(x, z):
    for dx in (-.85, .85):
        box((x + dx, 1.3, z), (.08, 2.6, .55), "blue")
    for k, y in enumerate((.35, 1.05, 1.75, 2.45)):
        box((x, y, z), (1.8, .06, .55), "steel")
        u = -.78
        while u < .72 and k < 3:
            w = rng.uniform(.09, .2)
            h = rng.uniform(.3, .55)
            box((x + u + w / 2, y + h / 2 + .03, z), (w, h, .38), rng.choice(("red", "teal", "yellow", "white", "blue")), .015)
            u += w + .015


def crates(x, z):
    for dx, y, s in ((0, .3, .6), (.66, .25, .5), (.2, .84, .46)):
        box((x + dx, y, z), (s, s, s), "wood", .02)
        box((x + dx, y, z + s / 2), (s * .96, .06, .02), "darksteel", 0)


def arm(x, z, m="yellow"):
    tube((x, 0, z), (x, .35, z), .34, "darksteel", 14, .26)
    joints = [(x, .45, z), (x + .15, 1.7, z), (x + .95, 2.25, z + .35), (x + 1.25, 1.6, z + .55)]
    for a, b in zip(joints, joints[1:]):
        tube(a, b, .13, m, 10, .1)
        ball(a, .2, "darksteel")
    ball(joints[-1], .15, "darksteel")
    for d in (-.09, .09):
        tube(joints[-1], (joints[-1][0] + d, joints[-1][1] - .32, joints[-1][2]), .03, "steel", 6)


def line():
    conveyor()
    for i in range(COUNT):
        x = i * GAP
        desk(x)
        grid(x - 1.9, x + 1.9, 16, -.3, -3.5, 14, lambda a, b: (a, .016, b), "plate")
        if i == 0:  # research: book stacks and a listening dish
            shelf(x - 1.35, -4.6); shelf(x + .6, -4.6)
            tube((x + 2.0, 0, -3.7), (x + 2.0, 2.2, -3.7), .07, "steel")
            tube((x + 2.0, 2.2, -3.7), (x + 1.8, 2.45, -3.35), .08, "white", 18, .6)
            ball((x + 1.68, 2.6, -3.15), .08, "glow_cyan")
        elif i == 1:  # script: giant typewriter
            box((x, .5, -4.3), (2.5, 1.0, 1.4), "red", .12)
            for r in range(3):
                for k in range(11):
                    tube((x - 1.0 + k * .2, 1.0 + r * .1, -3.65 - r * .24), (x - 1.0 + k * .2, 1.12 + r * .1, -3.65 - r * .24), .07, "white", 10)
            tube((x - 1.35, 1.55, -4.55), (x + 1.35, 1.55, -4.55), .19, "black", 14)
            box((x, 2.3, -4.62), (1.5, 1.45, .03), "white", 0)
            for k in range(8):
                box((x - .08 * (k % 2), 2.88 - k * .15, -4.59), (1.15 - .16 * (k % 3), .045, .01), "darksteel", 0)
        elif i == 2:  # storyboard: pin wall of frames
            box((x, 2.1, -4.7), (3.3, 2.3, .12), "wood")
            for r in range(2):
                for k in range(3):
                    cx, cy = x - 1.05 + k * 1.05, 2.6 - r * 1.05
                    box((cx, cy, -4.6), (.85, .8, .04), "white", 0)
                    box((cx, cy + .08, -4.57), (.72, .5, .02), ("blue", "teal", "red", "yellow", "green", "blue")[r * 3 + k], 0)
                    ball((cx, cy + .42, -4.54), .05, "red")
            for dx in (-1.5, 1.5):
                box((x + dx, .5, -4.7), (.12, 1.0, .12), "darksteel")
        elif i == 3:  # quality check: scanner arch over the belt
            for z in (.12, 1.68):
                box((x + .9, 1.3, z), (.2, 2.6, .2), "white", .08)
            box((x + .9, 2.65, .9), (.3, .3, 1.8), "white", .1)
            box((x + .9, 2.48, .9), (.08, .05, 1.35), "glow_green", 0)
            for y in (1.3, 1.7, 2.1):
                ball((x + .9, y, 1.82), .06, "glow_green")
            arm(x - 1.6, -3.9, "teal")
        elif i == 4:  # filming: set, camera and softboxes
            box((x, 1.65, -5.0), (3.4, 3.1, .1), "green", 0)
            box((x, .03, -4.2), (3.4, .05, 1.7), "green", 0)
            for dx, side in ((-1.85, 1), (1.85, -1)):
                tube((x + dx, 0, -3.6), (x + dx, 2.5, -3.6), .04, "black")
                box((x + dx + side * .08, 2.65, -3.65), (.8, .6, .16), "black")
                box((x + dx + side * .08, 2.65, -3.55), (.68, .48, .03), "lamp", 0)
            for dx in (-.35, .35, 0):
                tube((x + 1.25 + dx, 0, -2.6 + (.3 if dx == 0 else -.1)), (x + 1.25, 1.35, -2.75), .035, "black", 6)
            box((x + 1.25, 1.55, -2.75), (.42, .42, .7), "darksteel", .08)
            tube((x + 1.25, 1.55, -3.1), (x + 1.25, 1.55, -3.4), .13, "black", 16, .17)
            for dz in (-.1, -.5):
                tube((x + 1.04, 1.95, -2.75 + dz), (x + 1.46, 1.95, -2.75 + dz), .2, "steel", 18)
        elif i == 5:  # your approval: giant stamp press (the video screen is added by the page)
            for dx in (-1.4, -.2):
                box((x + dx, 1.5, -4.4), (.22, 3.0, .3), "darksteel")
            box((x - .8, 3.05, -4.4), (1.6, .35, .55), "yellow", .1)
            tube((x - .8, 2.9, -4.4), (x - .8, 1.9, -4.4), .14, "steel", 14)
            box((x - .8, 1.75, -4.4), (.9, .32, .7), "red", .08)
            box((x - .8, .55, -4.4), (1.2, 1.1, .8), "blue", .08)
        elif i == 6:  # publish: broadcast mast and parcel chute
            for dx, dz in ((-.45, -.45), (.45, -.45), (0, .35)):
                tube((x + dx, 0, -4.6 + dz), (x, 4.2, -4.6), .05, "red", 8)
            for y, w in ((1.2, .62), (2.3, .4), (3.3, .22)):
                tube((x - w / 2, y, -4.6), (x + w / 2, y, -4.6), .04, "white", 6)
            ball((x, 4.3, -4.6), .16, "glow_cyan")
            for k, r in enumerate((.45, .75)):
                for n in range(20):
                    a0, a1 = -1.0 + n * .1, -1.0 + (n + .7) * .1
                    tube((x + math.cos(a0) * r, 4.3 + math.sin(a0) * r, -4.6), (x + math.cos(a1) * r, 4.3 + math.sin(a1) * r, -4.6), .025, "glow_cyan", 5)
            crates(x + 1.2, -3.7)
        else:  # results: a wall chart (bars are decorative machinery, not figures)
            box((x, 2.1, -4.7), (3.2, 2.4, .14), "darksteel")
            tube((x - 1.3, 1.3, -4.58), (x - 1.3, 3.1, -4.58), .025, "white", 6)
            tube((x - 1.3, 1.3, -4.58), (x + 1.35, 1.3, -4.58), .025, "white", 6)
            for k in range(5):
                box((x - .9 + k * .5, 1.65, -4.57), (.3, .7, .05), ("teal", "blue", "yellow", "red", "green")[k], 0)
            crates(x + 1.4, -3.4)

    # Between stations: planters, mesh fencing, crates and a second robot arm
    for i in range(-1, COUNT):
        gx = i * GAP + GAP / 2
        if i % 2:
            planter(gx, -5.4)
        else:
            crates(gx - .35, -5.4)
        grid(gx - .06, gx + .06, 1, 0, 1.6, 1, lambda x, y: (x, y, -3.4), "darksteel")
        link("fence", [(gx, .15, -3.4), (gx, .15, -.6), (gx, 1.55, -.6), (gx, 1.55, -3.4)], [(0, 1, 2, 3)], "fence")
        for z in (-3.4, -.6):
            box((gx, .8, z), (.09, 1.6, .09), "yellow")
        box((gx, 1.6, -2.0), (.07, .07, 2.9), "yellow", 0)
        planter(gx, 4.6) if i % 2 == 0 else None


def sofa(x, z, m):
    box((x, .34, z), (1.7, .34, .8), m, .1)
    box((x, .74, z - .36), (1.7, .7, .24), m, .1)
    for dx in (-.85, .85):
        box((x + dx, .5, z), (.24, .56, .84), m, .1)
    for dx, c in ((-.45, "yellow"), (.5, "teal")):
        box((x + dx, .68, z - .12), (.4, .36, .16), c, .07)


def lamp_stand(x, z):
    tube((x, 0, z), (x, .06, z), .24, "darksteel", 16)
    tube((x, .05, z), (x, 1.75, z), .025, "steel", 8)
    tube((x, 1.7, z), (x, 2.05, z), .3, "yellow", 18, .18)
    ball((x, 1.72, z), .11, "lamp", .6)


def plinth(x, z, h, m="white"):
    box((x, h / 2, z), (.7, h, .7), m, .05)


ROOM = ("37d6ff", "ff3d9a", "ffc24b", "b085ff", "ff7a45", "7cf29a", "5f9bff", "48e0c2")


def arcade(x, i):
    """A pair of arches between two rooms, with plants trailing off the top."""
    m = ("wood", "white", "teal", "red")[i % 4]
    for z in (-3.6, -2.05, -.5):
        box((x, .1, z), (.42, .2, .42), "darksteel", .04)
        tube((x, .2, z), (x, 1.55, z), .13, m, 18, .11)
        box((x, 1.6, z), (.34, .14, .34), "white", .04)
    for a, b in ((-3.6, -2.05), (-2.05, -.5)):
        mid, r, n = (a + b) / 2, (b - a) / 2 - .06, 14
        rim = [(mid + math.cos(math.pi * k / n) * r, 1.66 + math.sin(math.pi * k / n) * r * .8) for k in range(n + 1)]
        for k in range(n):
            (z0, y0), (z1, y1) = rim[k], rim[k + 1]
            link("arch", [(x + s, y, z) for s in (-.11, .11) for y, z in ((y0, z0), (y1, z1), (2.5, z1), (2.5, z0))],
                 [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1)], m)
    box((x, 2.56, -2.05), (.4, .13, 3.5), "white", .04)
    for k in range(16):
        z = -3.6 + k * .21 + rng.uniform(-.05, .05)
        ball((x + rng.uniform(-.12, .12), 2.68, z), rng.uniform(.09, .15), rng.choice(("green", "leaf2")), .8)
        if k % 2:
            for q in range(rng.randint(2, 5)):
                ball((x + rng.choice((-1, 1)) * .2, 2.55 - q * .13, z), .055, rng.choice(("green", "leaf2")), .9)


def curtain_wall(x, c):
    """Slim coloured fins and a glowing cornice, so every room's window wall is its own."""
    for k in range(5):
        box((x - 1.8 + k * .9, 3.95, -6.16), (.06, 3.5, .16), c, .01)
    box((x, 5.75, -6.1), (3.9, .1, .22), c, .02)


def rooms():
    for i, c in enumerate(ROOM):
        mat(f"rug{i}", c, .9)
        x = i * GAP
        desk(x)
        grid(x - 1.95, x + 1.95, 16, 1.7, -3.6, 18, lambda a, b: (a, .014, b), "darksteel")
        grid(x - 1.85, x + 1.85, 16, 1.6, -3.5, 18, lambda a, b: (a, .02, b), f"rug{i}")
        L, R = x - 1.45, x + 1.5
        curtain_wall(x, f"rug{i}")
        if i == 0:  # research lab: books, a telescope at the window and a globe
            shelf(L + .1, -4.7)
            for a in range(3):
                t = a * math.tau / 3
                tube((R + math.cos(t) * .5, 0, -4.2 + math.sin(t) * .5), (R, 1.35, -4.2), .04, "wood", 8)
            tube((R - .5, 1.15, -3.9), (R + .55, 1.95, -4.6), .13, "white", 18, .19)
            tube((R - .68, 1.02, -3.78), (R - .5, 1.15, -3.9), .08, "black", 14)
            tube((R + .5, 1.91, -4.56), (R + .6, 1.99, -4.63), .21, "glow_cyan", 18)
            ball((x - .72, 1.36, -1.0), .2, "blue")
        elif i == 1:  # writers' room: sofa, reading lamp, books and thrown-away drafts
            sofa(R - .1, -4.2, "red")
            lamp_stand(x + .35, -4.7)
            shelf(L, -4.8)
            for k in range(9):
                ball((x - 1.5 + rng.random() * 3, .08, .1 + rng.random() * 1.3), .08, "white")
            box((x - .55, 1.24, -1.0), (.5, .2, .36), "teal", .05)
            box((x - .55, 1.5, -1.1), (.34, .36, .02), "white", 0)
        elif i == 2:  # storyboard workshop: easel, pinned frames and giant pencils
            for dx in (-.55, .55):
                tube((R + dx, 0, -4.0), (R + dx * .2, 2.3, -4.5), .05, "wood", 8)
            box((R, 1.35, -4.2), (1.25, .95, .06), "white", .02)
            box((R, 1.42, -4.16), (1.05, .62, .02), "teal", 0)
            ball((R + .15, 1.4, -4.14), .16, "yellow", .9)
            box((R, .85, -4.12), (1.4, .06, .16), "wood")
            tube((L, 0, -4.4), (L, .9, -4.4), .42, "blue", 20)
            for k, m in enumerate(("red", "yellow", "green", "glow_pink")):
                t = k * math.tau / 4 + .4
                a, b = (L + math.cos(t) * .2, .5, -4.4 + math.sin(t) * .2), (L + math.cos(t) * .42, 2.0 + .12 * k, -4.4 + math.sin(t) * .3)
                tube(a, b, .09, m, 6)
                tube(b, tuple(q + (q - w) * .12 for q, w in zip(b, a)), .09, "wood", 6, .01)
        elif i == 3:  # review cinema: seats facing the screen and a popcorn cart
            for sx in (-1.55, 1.55):
                for z in (-3.3, -4.3):
                    box((x + sx, .42, z), (.72, .2, .6), "red", .07)
                    box((x + sx, .85, z + .3), (.72, .9, .16), "red", .07)
                    for dx in (-.4, .4):
                        box((x + sx + dx, .45, z), (.1, .5, .6), "darksteel", .03)
            box((x + .75, 1.24, -.95), (.32, .26, .3), "red", .03)
            for k in range(14):
                ball((x + .63 + rng.random() * .24, 1.4 + rng.random() * .1, -1.05 + rng.random() * .2), .05, "white")
        elif i == 4:  # render farm: racks of machines
            for sx in (-1.75, -1.0, 1.0, 1.75):
                box((x + sx, 1.15, -4.7), (.66, 2.3, .7), "black", .04)
                for k in range(9):
                    y = .3 + k * .23
                    box((x + sx, y, -4.34), (.56, .16, .03), "darksteel", 0)
                    for n in range(3):
                        ball((x + sx - .2 + n * .09, y, -4.31), .025, ("glow_green", "glow_cyan", "glow_pink")[(k + n + int(sx * 4)) % 3])
            for sx in (-1.4, 1.4):
                tube((x + sx, 2.35, -4.7), (x + sx, 5.4, -5.5), .07, "yellow", 10)
        elif i == 5:  # scheduling office: filing cabinets, a big clock and post trays
            for sx in (0, .62):
                box((L - .25 + sx, .8, -4.6), (.58, 1.6, .7), "teal", .03)
                for k in range(3):
                    box((L - .25 + sx, .32 + k * .5, -4.24), (.48, .42, .03), "white", 0)
                    box((L - .25 + sx, .38 + k * .5, -4.2), (.16, .04, .04), "darksteel", 0)
            tube((R, 0, -4.5), (R, 1.2, -4.5), .07, "steel", 12)
            tube((R, 1.65, -4.58), (R, 1.65, -4.4), .52, "yellow", 28)
            tube((R, 1.65, -4.42), (R, 1.65, -4.36), .45, "white", 28)
            box((R, 1.8, -4.34), (.05, .32, .02), "black", 0)
            box((R + .1, 1.65, -4.33), (.24, .05, .02), "red", 0)
            for k, m in enumerate(("red", "yellow", "green")):
                box((x - .6, 1.14 + k * .09, -.95), (.5, .05, .34), m, .01)
        elif i == 6:  # publishing studio: ring light, camera and a presenter's microphone
            tube((L, 0, -4.0), (L, 1.4, -4.0), .035, "black", 8)
            for k in range(28):
                a0, a1 = k * math.tau / 28, (k + 1) * math.tau / 28
                tube((L + math.cos(a0) * .5, 1.75 + math.sin(a0) * .5, -4.0), (L + math.cos(a1) * .5, 1.75 + math.sin(a1) * .5, -4.0), .07, "lamp", 8)
            for a in range(3):
                t = a * math.tau / 3 + .5
                tube((R + math.cos(t) * .45, 0, -4.0 + math.sin(t) * .45), (R, 1.3, -4.0), .035, "black", 6)
            box((R, 1.5, -4.0), (.42, .4, .66), "darksteel", .07)
            tube((R, 1.5, -3.66), (R, 1.5, -3.4), .13, "black", 16, .17)
            ball((R + .16, 1.76, -3.8), .05, "glow_pink")
            tube((x - .85, 1.1, -.8), (x - .7, 1.62, -.75), .025, "steel", 8)
            tube((x - .7, 1.62, -.75), (x - .42, 1.72, -.65), .025, "steel", 8)
            tube((x - .44, 1.72, -.66), (x - .24, 1.7, -.58), .08, "black", 14)
        else:  # analytics centre: building blocks and the trophy cabinet
            for k, (h, m) in enumerate(((.6, "teal"), (1.0, "blue"), (1.5, "yellow"), (2.0, "red"))):
                box((L - .55 + k * .42, h / 2, -4.5), (.34, h, .5), m, .05)
            plinth(R, -4.3, 1.0)
            tube((R, 1.0, -4.3), (R, 1.08, -4.3), .22, "wood", 18)
            tube((R, 1.08, -4.3), (R, 1.35, -4.3), .05, "yellow", 12)
            tube((R, 1.35, -4.3), (R, 1.8, -4.3), .12, "yellow", 20, .3)
            for d in (-1, 1):
                for k in range(8):
                    a0, a1 = k * math.pi / 8 - math.pi / 2, (k + 1) * math.pi / 8 - math.pi / 2
                    tube((R + d * (.24 + math.cos(a0) * .16), 1.62 + math.sin(a0) * .16, -4.3), (R + d * (.24 + math.cos(a1) * .16), 1.62 + math.sin(a1) * .16, -4.3), .03, "yellow", 6)
    for i in range(COUNT):
        gx = i * GAP + GAP / 2
        planter(gx, -5.3)
        arcade(gx, i)
        if i % 2 == 0 and i < COUNT - 1:
            sofa(gx, 2.6, ("blue", "teal", "red", "blue")[i // 2])
        else:
            planter(gx, 3.6)


def slab():
    """The thick edge between the two storeys, so the building reads as one cutaway."""
    box((END / 2, -.42, 6.98), (END + 18, .76, .3), "darksteel", .05)
    tube((-9, -.12, 7.14), (END + 9, -.12, 7.14), .045, "glow_pink", 8)
    tube((-9, -.72, 7.14), (END + 9, -.72, 7.14), .045, "glow_cyan", 8)
    x = -8.4
    while x < END + 8.6:
        box((x, -.42, 7.16), (.12, .5, .08), "steel", .02)
        x += 1.3
    grid(-9, END + 9, 24, 7, -6.4, 8, lambda x, z: (x, -.8, z), "darksteel")


RISE = 7.4


def lift():
    """A glass lift through both floors. Everything called cab moves; the rest is the shaft."""
    x, z, tall = 0, 0, RISE + 3.4
    for dx in (-1.0, 1.0):
        for dz in (-.85, .85):
            box((x + dx, tall / 2, z + dz), (.14, tall, .14), "shell2", .04)
        tube((x + dx, .05, .95), (x + dx, tall, .95), .03, "glow_cyan", 8)
        tube((x + dx * .82, .05, -.8), (x + dx * .82, tall, -.8), .04, "graphite", 8)
    for k in range(int(tall / 1.35) + 1):
        for dx in (-1.0, 1.0):
            box((x + dx, k * 1.35, 0), (.08, .08, 1.6), "shell2", .02)
        box((x, k * 1.35, -.85), (1.9, .08, .08), "shell2", .02)
    for y in (2.86, RISE + 2.86):
        box((x, y, .9), (2.14, .2, .2), "orange", .06)
        for dx in (-.7, -.35, 0, .35, .7):
            ball((x + dx, y, 1.02), .055, "lamp")
        box((x + 1.0, y - 1.6, .98), (.2, .42, .08), "graphite", .03)
        ball((x + 1.0, y - 1.5, 1.03), .05, "glow_green")
        ball((x + 1.0, y - 1.68, 1.03), .05, "glow_pink")
    tube((x, tall + .1, -.3), (x, tall + .1, .3), .42, "orange", 24)
    mark = len(scene.collection.objects)
    box((0, .07, 0), (1.76, .14, 1.5), "shell", .05)
    box((0, .16, 0), (1.6, .04, 1.36), "graphite", .01)
    box((0, 2.5, 0), (1.76, .16, 1.5), "shell", .06)
    box((0, 2.4, 0), (1.2, .05, .9), "lamp", .02)
    for dx in (-.84, .84):
        for dz in (-.7, .7):
            tube((dx, .1, dz), (dx, 2.5, dz), .05, "shell2", 12)
        tube((dx, 1.0, -.7), (dx, 1.0, .7), .035, "orange", 10)
        for k in range(5):
            tube((dx, .2, -.5 + k * .25), (dx, 1.0, -.5 + k * .25), .015, "shell2", 6)
    tube((-.84, 1.0, -.7), (.84, 1.0, -.7), .035, "orange", 10)
    tube((0, 2.55, 0), (0, 3.2, 0), .05, "shell2", 10)
    return list(scene.collection.objects)[mark:]


def gable_house(x, z, w, d, h, wall, turn=False):
    box((x, h / 2, z), (w, h, d), wall, .06)
    a, b, t = w / 2 + .25, d / 2 + .25, min(w, d) * .55
    if turn:
        link("roof", [(x - a, h, z - b), (x - a, h, z + b), (x - a, h + t, z), (x + a, h, z - b), (x + a, h, z + b), (x + a, h + t, z)], [(0, 1, 2), (4, 3, 5), (1, 4, 5, 2), (3, 0, 2, 5)], "red")
    else:
        link("roof", [(x - a, h, z + b), (x + a, h, z + b), (x, h + t, z + b), (x - a, h, z - b), (x + a, h, z - b), (x, h + t, z - b)], [(0, 1, 2), (4, 3, 5), (1, 4, 5, 2), (3, 0, 2, 5)], "red")
    box((x + w * .22, h + t * .7, z), (.5, t, .5), "graphite", .04)
    for i in range(max(1, int(w / 1.5))):
        for y in range(max(1, int(h / 2))):
            wx = x - w / 2 + (i + .5) * w / max(1, int(w / 1.5))
            box((wx, 1.2 + y * 2, z + d / 2 + .03), (.75, 1.0, .08), "lamp" if rng.random() < .55 else "graphite", .03)
            box((wx, .66 + y * 2, z + d / 2 + .1), (.9, .1, .22), "white", .02)


def van(x, z, m, turn=1):
    box((x, 1.15, z), (3.2, 1.7, 1.6), m, .18)
    box((x + turn * 1.95, .85, z), (1.0, 1.1, 1.55), m, .2)
    box((x + turn * 2.0, 1.2, z), (.72, .5, 1.6), "graphite", .1)
    box((x + turn * 2.46, .62, z), (.08, .2, 1.2), "lamp", .02)
    for dx in (-1.0, 1.7):
        for dz in (-.8, .8):
            tube((x + turn * dx, .36, z + dz - .1), (x + turn * dx, .36, z + dz + .1), .36, "black", 18)
            tube((x + turn * dx, .36, z + dz - .12), (x + turn * dx, .36, z + dz + .12), .16, "shell2", 12)


def clump(p, r, m, squash=.9, detail=2):
    """A rounded mass of leaves: a dense ball pushed in and out, never a plain sphere."""
    import bmesh
    from mathutils import noise as field
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    seed = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))
    for v in bm.verts:
        n = v.co.normalized()
        v.co = n * (1 + .24 * field.noise(n * 2.1 + seed) + .15 * field.noise(n * 5.3 + seed))
        v.co.z *= squash
        v.co = v.co * r + B(p)
    d = bpy.data.meshes.new("clump")
    bm.to_mesh(d); bm.free()
    d.materials.append(MATS[m])
    o = bpy.data.objects.new("clump", d)
    scene.collection.objects.link(o)
    return o


LEAVES = ("green", "leaf2", "leaf3", "leaf4")


def big_tree(x, z, k=1., base=0.):
    top = Vector((x + rng.uniform(-.12, .12), base + 1.7 * k, z))
    tube((x, base, z), tuple(top), .17 * k, "trunk", 12, .1 * k)
    kind = rng.sample(LEAVES, 2)
    for n in range(5):  # boughs, each ending in its own mass of leaves
        a = n * math.tau / 5 + rng.uniform(-.3, .3)
        end = top + Vector((math.cos(a) * .75 * k, rng.uniform(.35, .7) * k, math.sin(a) * .75 * k))
        tube(tuple(top - Vector((0, .3 * k, 0))), tuple(end), .06 * k, "trunk", 7, .03 * k)
        clump(end, rng.uniform(.6, .8) * k, rng.choice(kind))
    for _ in range(7):
        a, h = rng.random() * math.tau, rng.uniform(.6, 1.7)
        clump(top + Vector((math.cos(a) * .5 * k, h * k, math.sin(a) * .5 * k)), rng.uniform(.5, .72) * k, rng.choice(kind))


def pine(x, z, k=1.):
    tube((x, 0, z), (x, 1.0 * k, z), .13 * k, "trunk", 10)
    for n in range(6):
        y, rr = (.7 + n * .62) * k, (1.25 - n * .19) * k
        sides = 22
        v = [(x + math.cos(i * math.tau / sides) * rr * (1 + .13 * (i % 2)), y - .12 * (i % 2) * k, z + math.sin(i * math.tau / sides) * rr * (1 + .13 * (i % 2))) for i in range(sides)] + [(x, y + .95 * k, z)]
        link("pine", v, [((i + 1) % sides, i, sides) for i in range(sides)] + [tuple(range(sides))], ("green", "leaf4")[n % 2])


def rock(x, z, r):
    clump((x, r * .3, z), r, "stone", .62)


def flowers(x, z, w):
    for _ in range(int(w * 5)):
        px, pz = x + rng.uniform(-w / 2, w / 2), z + rng.uniform(-.35, .35)
        tube((px, .1, pz), (px, .42, pz), .012, "green", 5)
        ball((px, .45, pz), .06, rng.choice(("red", "orange", "white", "glow_pink")))


def street_lamp(x, z):
    tube((x, 0, z), (x, 3.4, z), .05, "graphite", 8)
    tube((x, 3.4, z), (x + .7, 3.55, z), .035, "graphite", 8)
    ball((x + .75, 3.45, z), .17, "lamp", .6)


def outside():
    """The works itself lives in tools/campus.py."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import campus
    campus.build({**globals(), "L": -9.3, "R": END + 9.3, "TOP": 7.4 + 6.75})


def inside(upstairs):
    """Shell and stations live in tools/interiors.py."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import interiors
    mat("hazardpaint", "f2a81d", .6); mat("gold", "f5c04a", .25, .9)
    for name, c in (("leaf3", "86b93f"), ("leaf4", "2f7a4d")):
        mat(name, c, .75)
    interiors.make(globals(), upstairs)


CAB = []
if FLOOR == "lift":
    for _n, _c in (("shell", "eef1f5"), ("shell2", "aeb8c8"), ("graphite", "2b313d"), ("orange", "ff7a26")):
        mat(_n, _c, .4)
    CAB = lift()
elif FLOOR == "tower":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tower
    tower.make(globals()); tower.face_in(scene)
elif FLOOR == "outside":
    if PREVIEW:  # show both floors inside it
        inside(True); slab()
        for o in scene.collection.objects:
            o.location.z += 7.4
        inside(False)
    outside()
elif FLOOR == "studio":
    inside(True)
    slab()
else:
    inside(False)


def dusk():
    """Evening sky, a low warm sun, and the light that spills out of both floors."""
    from mathutils import Euler
    w = scene.world = bpy.data.worlds.new("sky"); w.use_nodes = True
    n = w.node_tree; bg = n.nodes["Background"]
    tc = n.nodes.new("ShaderNodeTexCoord"); sep = n.nodes.new("ShaderNodeSeparateXYZ"); ramp = n.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements; e[0].position, e[0].color = .0, (1, .36, .26, 1); e[1].position, e[1].color = .5, (.02, .055, .2, 1); m = e.new(.17); m.color = (.2, .16, .42, 1)
    n.links.new(tc.outputs["Generated"], sep.inputs[0]); n.links.new(sep.outputs["Z"], ramp.inputs[0]); n.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .62
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); scene.collection.objects.link(sun)
    sun.data.energy, sun.data.color, sun.data.angle = 1.9, (1, .66, .42), .04; sun.rotation_euler = Euler((1.08, .1, -.75))
    if FLOOR == "outside":  # moonlight on the far side, now that you can walk the view right round
        moon = bpy.data.objects.new("moon", bpy.data.lights.new("moon", "SUN")); scene.collection.objects.link(moon)
        moon.data.energy, moon.data.color, moon.data.angle = 1.15, (.56, .7, 1), .1; moon.rotation_euler = Euler((-1.0, .15, .5))
    if FLOOR == "tower":
        sun.data.energy = 1.2; tower.light(scene, bpy, B, linear, hexrgb)
        return
    for lvl in (0, 7.4):
        for i in range(COUNT):
            # Every station: a warm soft key from the front, its own colour washing the wall behind, a cool rim.
            tone = [linear(hexrgb(c)) for c in ROOM][i]
            for at, power, size, color, aim in (((i * GAP - .6, lvl + 5.7, 2.6), 230, 2.4, (1, .82, .62), (i * GAP, lvl + .9, -1.6)), ((i * GAP, lvl + 5.6, -3.4), 95, 1.6, tone, (i * GAP, lvl + 1.6, -6)),
                                                ((i * GAP + 1.8, lvl + 5.2, -4.4), 70, 1.0, (.6, .8, 1), (i * GAP, lvl + 1.2, -1.2))):
                l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color = power, size, color
                o = bpy.data.objects.new("l", l); scene.collection.objects.link(o); o.location = B(at); o.rotation_euler = (B(aim) - B(at)).to_track_quat("-Z", "Y").to_euler()


def preview_outside():
    dusk()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
    p, t, lens = {"wide": ((-31, 25, 58), (14.5, 9.5, 0), 25), "low": ((-15, 5, 27), (4, 10.5, -1), 21), "in": ((11.5, 4.3, 7.6), (16.6, 2.0, -3), 24), "inwide": ((9, 5.4, 15), (17, 2.4, -3), 24), "up": ((11.5, 11.7, 7.6), (16.6, 9.4, -3), 24), "right": ((72, 24, 46), (26, 8, -2), 26)}[os.getenv("VIEW", "wide")]
    cam.location = B(p); cam.rotation_euler = (B(t) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; cam.data.clip_end = 400
    scene.render.engine = "CYCLES"; scene.cycles.samples = int(os.getenv("SPP", "20")); scene.cycles.use_denoising = True; scene.cycles.max_bounces = 5
    scene.render.resolution_x, scene.render.resolution_y = int(os.getenv("RX", "960")), int(os.getenv("RY", "560"))
    scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"; scene.view_settings.exposure = .35 if os.getenv("VIEW", "wide") in ("wide", "low", "right") else -.25
    scene.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)


def preview_tower():
    dusk()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
    lvl = int(os.getenv("ROOM", "0")) * 8
    cam.location = B((1.6, lvl + 3.0, 10.6)); cam.rotation_euler = (B((0, lvl + 2.35, -2.5)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens, cam.data.clip_end = 24, 300
    scene.render.engine = "CYCLES"; scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = int(os.getenv("SPP", "20")), True, 6
    scene.render.resolution_x, scene.render.resolution_y = 1000, 560
    scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .1
    scene.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)


def preview():
    station = float(os.getenv("STATION", "3"))
    bpy.ops.import_scene.gltf(filepath=str(OUT.with_name("studio-workers.glb")))
    for i, key in enumerate(("research", "writer", "storyboard", "reviewer", "renderer", "scheduler", "publisher", "analytics")):
        o = bpy.data.objects.get("worker_" + key)
        if o:
            o.parent = None
            o.location = B((i * GAP - .45, 0, -1.75))
            o.rotation_euler = (0, 0, 0)
            o.scale = o.scale * 1.45
    for i in (1, 2, 3, 4):
        box((i * GAP - .2, 1.3, .9), (.8, .65, .75), "wood") if FLOOR == "factory" else None
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    cam.location = B((station * GAP - 8.5, 4.6, 8.0))
    cam.rotation_euler = (B((station * GAP + 1.0, 1.6, -2.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 32
    scene.camera = cam
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    tone, power, key_power, key_color = {"daylight": ((.45, .55, .7), .55, 380, (1, .86, .65)),
                                         "neon": ((.05, .06, .12), .5, 130, (.55, .7, 1)),
                                         "lab": ((.8, .84, .9), .7, 300, (1, .97, .93))}[THEME]
    bg.inputs["Color"].default_value = (*tone, 1)
    bg.inputs["Strength"].default_value = power
    for i in range(COUNT):
        for dz, scale, color in ((1.5, 1.0, key_color), (-3.5, .6, (1, .75, .5) if THEME != "lab" else (.9, .95, 1))):
            light = bpy.data.lights.new("l", "AREA")
            light.energy, light.size, light.color = key_power * scale, 1.8, color
            o = bpy.data.objects.new("l", light)
            scene.collection.objects.link(o)
            o.location = B((i * GAP, 5.6, dz))
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 960, 640
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)


if PREVIEW:
    preview_tower() if FLOOR == "tower" else preview_outside() if FLOOR == "outside" else preview()
    raise SystemExit(0)

# Join by material to keep draw calls low, then bake ambient occlusion into the vertices
for o in scene.collection.objects if FLOOR == "lift" else ():
    bpy.context.view_layer.objects.active = o
    for mod in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
cab_names = {o.name for o in CAB}
for name, moving in [(n, v) for n in list(MATS) for v in (False, True)] if FLOOR == "lift" else ():
    group = [o for o in scene.collection.objects if o.type == "MESH" and o.data.materials[0].name == name and (o.name in cab_names) == moving and not o.name.startswith(("Factory_", "cab_"))]
    if not group:
        continue
    bpy.ops.object.select_all(action="DESELECT")
    for o in group:
        o.select_set(True)
    bpy.context.view_layer.objects.active = group[0]
    if len(group) > 1:
        bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = ("cab_" if moving else "Factory_") + name
    if FLOOR != "factory" and name not in ("floor", "fence"):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))

def bake_world():
    """Path-traced light, worked out once here and kept in the paint: the page draws all of this without lighting it.

    Everything becomes a handful of meshes: painted (light included), lit (lamps and glowing lines), gloss
    (windows, which still get live reflections), panes (clear glass) and the floor (its texture times its light).
    Each is cut into lengths along the building so what is off screen is never drawn.
    """
    import bmesh
    LIT = {n: m for n, m in MATS.items() if n.startswith(("glow", "lamp", "cyan", "pink", "inner", "warmlight", "screenlit"))}
    GLOSS, WIDE = ("sky_glass", "night", "glass"), ("ground", "ground2", "hill", "hill2")
    col = scene.collection.objects
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.max_bounces = "CPU", int(os.getenv("SPP", "64")), 6
    dusk()
    stand = []
    if FLOOR == "outside":  # the two floors, simplified, for light to land on
        stand = [box((END / 2, y, .3), (END + 18, .3, 13), "darksteel", 0) for y in (-.2, 7.2)]
    elif FLOOR != "tower":  # only this floor's own lamps reach it
        for o in [o for o in col if o.type == "LIGHT"]:
            if o.data.type == "SUN" or (o.location.z > 7.4) != (FLOOR == "studio"):
                bpy.data.objects.remove(o)
            elif FLOOR == "studio":
                o.location.z -= 7.4
    limits = {"city": 7, "city2": 7, "ground": 1.3, "ground2": 1.8, "hill": 9, "hill2": 9, "floor": .3, "graphite": 1.2, "shell": 1.3, "oak": 1.2, "carpet": .5, "darksteel": .6}
    clean = bpy.data.materials.new("plainfloor"); clean.use_nodes = True
    clean.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.72, .72, .72, 1); clean.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .5
    groups, tally = {}, {}
    for o in [o for o in col if o.type == "MESH" and o not in stand]:
        name = o.data.materials[0].name
        kind = "lit" if name in LIT else "gloss" if name in GLOSS else "fence" if name in ("fence", "clear") else "floor" if name == "floor" else "painted"
        bpy.context.view_layer.objects.active = o
        for mod in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mod.name)
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); o.matrix_world.identity()
        if kind == "painted" or kind == "floor":  # adaptive tessellation: long edges are split until light has somewhere to land
            limit = limits.get(name, 1.6 if FLOOR == "outside" else .9)
            for _ in range(7):
                long = [e for e in bm.edges if e.calc_length() > limit]
                if not long or len(bm.verts) > 90000: break
                bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        soft = name in ("leaf2", "leaf3", "leaf4", "green", "cushion", *WIDE)
        for e in bm.edges: e.smooth = len(e.link_faces) != 2 or e.calc_face_angle(0) < math.radians(60 if soft else 38)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(o.data); bm.free()
        tally[name] = tally.get(name, 0) + len(o.data.polygons)
        layer = o.data.color_attributes.new("Color", "BYTE_COLOR", "CORNER"); o.data.color_attributes.active_color = layer
        if kind == "lit":
            q = LIT[name].node_tree.nodes["Principled BSDF"]; c = np.array(q.inputs["Emission Color"].default_value[:3]); c = np.clip(c / max(c.max(), 1e-3), 0, 1) ** .8
            if name == "screenlit": c = np.array((.03, .16, .38))
            layer.data.foreach_set("color", np.tile((*c, 1), len(layer.data)).astype(np.float32))
        if kind == "floor": o.data.materials[0] = clean
        xs = [v.co.x for v in o.data.vertices]; cell = 0 if kind == "floor" or max(xs) - min(xs) > 24 else int(((max(xs) + min(xs)) / 2 + 40) // (GAP * (3 if FLOOR == "outside" else 2))) + 1
        if FLOOR == "tower":  # one set of meshes a room, so the page only draws the room you are in
            low, span = min(v.co.z for v in o.data.vertices), max(math.hypot(v.co.x, v.co.y) for v in o.data.vertices)
            cell = 9 if span > 15 else max(0, min(3, int((low + .3) // 8))) + 1
        groups.setdefault((kind, cell), []).append(o)
    print("PARTS", sorted(tally.items(), key=lambda t: -t[1])[:14], "total", sum(tally.values()), flush=True)
    made = []
    for (kind, cell), members in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in members: o.select_set(True)
        bpy.context.view_layer.objects.active = members[0]
        if len(members) > 1: bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active; o.name = f"{kind}_{cell}"; made.append((kind, o))
    bpy.ops.object.select_all(action="DESELECT")
    todo = [o for kind, o in made if kind in ("painted", "gloss", "floor")]
    for o in todo: o.select_set(True)
    bpy.context.view_layer.objects.active = todo[0]
    bpy.ops.object.bake(type="COMBINED", target="VERTEX_COLORS")
    for o in todo:  # corners that share a point and a normal share one colour: less grain, far fewer vertices
        me = o.data; n = len(me.loops); c = np.empty(n * 4, np.float32); layer = me.color_attributes.active_color; layer.data.foreach_get("color", c); c = c.reshape(-1, 4)
        v = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", v); nn = np.empty(n * 3, np.float32); me.corner_normals.foreach_get("vector", nn); nn = np.round(nn.reshape(-1, 3) * 4).astype(np.int64) + 8
        key = v.astype(np.int64) * 8000 + nn[:, 0] * 400 + nn[:, 1] * 20 + nn[:, 2]; _, inv = np.unique(key, return_inverse=True); inv = inv.ravel(); count = np.bincount(inv)
        for ch in range(3): c[:, ch] = (np.bincount(inv, c[:, ch]) / count)[inv]
        layer.data.foreach_set("color", c.ravel())
    for o in stand: bpy.data.objects.remove(o)
    for o in [o for o in col if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    for kind, o in made:
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials.get("w_" + kind) or bpy.data.materials.new("w_" + kind))
        for poly in o.data.polygons: poly.material_index = 0
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_normals=True, export_texcoords=True, export_yup=True)
    print("WROTE", OUT, OUT.stat().st_size, "triangles", sum(len(o.data.polygons) for _, o in made))


if FLOOR != "lift":
    bake_world()
    raise SystemExit(0)

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 24
scene.world = bpy.data.worlds.new("w")
scene.world.light_settings.distance = .9
bpy.ops.object.select_all(action="DESELECT")
for o in scene.collection.objects:
    if any(k in o.name for k in ("glass", "lamp", "glow", "fence")):
        continue
    attr = o.data.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    o.data.color_attributes.active_color = attr
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
# Keep the occlusion gentle so paint stays bright.
for o in bpy.context.selected_objects:
    attr = o.data.color_attributes.active_color
    values = np.empty(len(attr.data) * 4, dtype=np.float32)
    attr.data.foreach_get("color", values)
    values[0::4] = values[1::4] = values[2::4] = .45 + .55 * values[0::4]
    attr.data.foreach_set("color", values)

bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_vertex_color="ACTIVE",
                          export_all_vertex_colors=False, export_yup=True,
                          export_draco_mesh_compression_enable=False, export_image_format="NONE" if FLOOR != "factory" else "AUTO")  # upstairs borrows the materials of the floor below
print("WROTE", OUT, OUT.stat().st_size, "triangles", sum(len(p.vertices) - 2 for o in scene.collection.objects for p in o.data.polygons))
