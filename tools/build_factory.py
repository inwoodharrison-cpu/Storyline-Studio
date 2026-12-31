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

OUT = Path(__file__).resolve().parents[1] / "game-ui" / "src" / "factory-world.glb"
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

mat("floor", rough=.35, tex=image("concrete", conc))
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


# Floor, walkway and displaced brick back wall
grid(-9, END + 9, 190, 7, -6.4, 44, lambda x, z: (x, 0, z), "floor")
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

def preview():
    station = 3.0
    bpy.ops.import_scene.gltf(filepath=str(OUT.with_name("studio-workers.glb")))
    for i, key in enumerate(("research", "writer", "storyboard", "reviewer", "renderer", "scheduler", "publisher", "analytics")):
        o = bpy.data.objects.get("worker_" + key)
        if o:
            o.parent = None
            o.location = B((i * GAP - .45, 0, -1.75))
            o.rotation_euler = (0, 0, 0)
            o.scale = o.scale * 1.45
    for i in (1, 2, 3, 4):
        box((i * GAP - .2, 1.3, .9), (.8, .65, .75), "wood")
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
    preview()
    raise SystemExit(0)

# Join by material to keep draw calls low, then bake ambient occlusion into the vertices
for o in scene.collection.objects:
    bpy.context.view_layer.objects.active = o
    for mod in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
for name in list(MATS):
    group = [o for o in scene.collection.objects if o.data.materials[0].name == name]
    if not group:
        continue
    bpy.ops.object.select_all(action="DESELECT")
    for o in group:
        o.select_set(True)
    bpy.context.view_layer.objects.active = group[0]
    if len(group) > 1:
        bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = "Factory_" + name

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
                          export_draco_mesh_compression_enable=False, export_image_format="AUTO")
print("WROTE", OUT, OUT.stat().st_size, "triangles", sum(len(p.vertices) - 2 for o in scene.collection.objects for p in o.data.polygons))
