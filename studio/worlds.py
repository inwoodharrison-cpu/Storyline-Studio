"""The places the videos happen: full little sets, each with its own colour scheme,
built from soft-edged pieces so they read as the same toy world as the cast."""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

import people

FONT = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "LilitaOne-Regular.ttf"
PLACES = ("kitchen", "shop", "street", "parking", "station", "portrait", "bedroom", "field", "laundry")


def _linear(hexcode):
    values = [int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in values]


def _mat(hexcode, rough=.55, grain=0.0, scale=14.0, glow=0.0):
    """Clay paint; grain adds a procedural mottle and matching surface relief."""
    name = f"World.{hexcode}.{rough}.{grain}.{glow}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    rgb = _linear(hexcode)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    p = nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    if glow:
        p.inputs["Emission Color"].default_value = (*rgb, 1)
        p.inputs["Emission Strength"].default_value = glow
    grain *= .3  # smooth, like painted clay: only a hint of texture
    if grain:
        coords, noise = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 3
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .35, .65
        ramp.color_ramp.elements[0].color = (*[v * (1 - grain) for v in rgb], 1)
        ramp.color_ramp.elements[1].color = (*[min(1, v * (1 + grain)) for v in rgb], 1)
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], p.inputs["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .06
        bump.inputs["Distance"].default_value = .02
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


class Set:
    def __init__(self, col):
        self.col = col
        self.cache = {}

    def _add(self, mesh, loc, rot=(0, 0, 0), bevel=0.0):
        o = bpy.data.objects.new("world", mesh)
        self.col.objects.link(o)
        o.location, o.rotation_euler = loc, rot
        if bevel:
            m = o.modifiers.new("Soft edge", "BEVEL")
            m.width, m.segments = bevel, 3
        return o

    def _mesh(self, key, build, mat):
        key = key + (mat.name,)
        if key not in self.cache:
            bm = bmesh.new()
            build(bm)
            mesh = bpy.data.meshes.new("world")
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(mat)
            self.cache[key] = mesh
        return self.cache[key]

    def box(self, loc, size, mat, bevel=.02, rot=(0, 0, 0)):
        def build(bm):
            bmesh.ops.create_cube(bm, size=1)
            bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        return self._add(self._mesh(("box",) + tuple(size), build, mat), loc, rot, min(bevel, min(size) * .3))

    def tube(self, loc, radius, height, mat, top=None, rot=(0, 0, 0), bevel=.01):
        top = radius if top is None else top

        def build(bm):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=radius, radius2=top, depth=height)
            for f in bm.faces:
                f.smooth = len(f.verts) == 4
        return self._add(self._mesh(("tube", radius, height, top), build, mat), loc, rot, bevel)

    def ball(self, loc, size, mat):
        def build(bm):
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.5)
            bmesh.ops.scale(bm, vec=size, verts=bm.verts)
            for f in bm.faces:
                f.smooth = True
        return self._add(self._mesh(("ball",) + tuple(size), build, mat), loc)

    def prism(self, loc, width, depth, rise, mat):
        def build(bm):
            x, y = width / 2, depth / 2
            v = [bm.verts.new(p) for p in ((-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, 0, rise), (x, 0, rise))]
            for face in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (0, 3, 2, 1)):
                bm.faces.new([v[i] for i in face])
        return self._add(self._mesh(("prism", width, depth, rise), build, mat), loc, bevel=.02)

    def sign(self, body, loc, size, mat):
        d = bpy.data.curves.new("world sign", "FONT")
        d.body, d.size, d.extrude, d.bevel_depth = body, size, size * .18, size * .02
        d.align_x = d.align_y = "CENTER"
        if FONT.is_file():
            d.font = bpy.data.fonts.load(str(FONT), check_existing=True)
        d.materials.append(mat)
        return self._add(d, loc, (math.pi / 2, 0, 0))

    def plant(self, x, y, z, size, rng):
        self.tube((x, y, z + .14 * size), .13 * size, .28 * size, _mat("d9704a", .7), top=.18 * size)
        for i in range(22):
            a, up = rng.uniform(0, math.tau), rng.uniform(0, 1)
            r = (.24 - .14 * up) * size
            self.ball((x + r * math.cos(a), y + r * math.sin(a), z + (.34 + .5 * up) * size),
                      (.15 * size, .09 * size, .19 * size), _mat(rng.choice(("2f8f4e", "46a857", "6cbc5a")), .65))


def _room(s, wall, ceiling="fff7ea", trim=None):
    """Side walls and a ceiling, so a room holds up from the left, the right and low down."""
    for x in (-5.3, 5.3):
        s.box((x, -.8, 3.0), (.2, 8.2, 6.0), wall, 0)
        if trim:
            s.box((x * .978, -.8, .09), (.06, 8.2, .18), trim, .01)
    s.box((0, -.8, 6.05), (10.8, 8.2, .1), _mat(ceiling, .9), 0)


def _pendant(s, x, y, shade, cord):
    s.tube((x, y, 4.4), .012, 3.0, cord)
    s.tube((x, y, 2.92), .26, .22, shade, top=.09)
    s.ball((x, y, 2.82), (.2, .2, .14), _mat("fff2c4", .5, glow=4))


def _kitchen(s, rng):
    wall, tile, sage, oak = _mat("f7cf86", .8), _mat("fbf6ea", .2), _mat("4f8f7a", .42), _mat("b97f4b", .45, .22, 9)
    brass, white = _mat("e8b44a", .25), _mat("fdfaf2", .35)
    s.box((0, 3.05, 3.6), (14, .2, 7.2), wall, 0)
    _room(s, wall, trim=white)
    for i in range(-20, 21):  # offset splash-back tiles
        for j in range(5):
            s.box((i * .26 + (j % 2) * .13, 2.93, 1.03 + j * .135), (.248, .045, .122), tile, .012)
    for x in range(-6, 7):
        s.box((x * .86, 2.45, .46), (.84, .7, .88), sage)
        s.box((x * .86, 2.085, .46), (.66, .03, .66), _mat("5b9d87", .42))
        s.box((x * .86 + .25, 2.04, .68), (.05, .05, .2), brass)
    s.box((0, 2.42, .93), (10.4, .82, .09), oak)
    for x in (-3.75, -2.05, 2.05, 3.75):  # wall cupboards either side of the window
        s.box((x, 2.78, 2.35), (1.5, .42, 1.0), sage)
        for k in (-.37, .37):
            s.box((x + k, 2.55, 2.35), (.66, .035, .86), _mat("5b9d87", .42))
            s.box((x + k * .25, 2.51, 2.05), (.045, .045, .18), brass)
    s.box((0, 2.95, 2.25), (1.9, .1, 1.35), _mat("8fd4f5", .9, glow=.9), 0)
    for p, size in (((0, 2.9, 2.97), (2.12, .14, .1)), ((0, 2.86, 1.55), (2.2, .24, .1)), ((-.99, 2.9, 2.25), (.1, .14, 1.45)),
                    ((.99, 2.9, 2.25), (.1, .14, 1.45)), ((0, 2.89, 2.25), (.06, .08, 1.35)), ((0, 2.89, 2.25), (1.9, .08, .06))):
        s.box(p, size, white)
    for x, z in ((-.55, 1.85), (-.3, 1.88), (.55, 2.55)):
        s.ball((x, 2.95, z), (.5, .04, .2), _mat("ffffff", .9, glow=.6))
    for x in (-.93, .93):  # curtains
        for k in range(3):
            s.tube((x + k * .09 * (1 if x < 0 else -1), 2.8, 2.28), .065, 1.45, _mat("e2533f", .75))
    s.tube((0, 2.8, 3.03), .025, 2.4, brass, rot=(0, math.pi / 2, 0))
    s.plant(.62, 2.6, 1.58, .42, rng)
    s.plant(-2.55, 2.4, .97, .85, rng)
    for i, (x, c) in enumerate(((-1.55, "e2533f"), (-1.32, "f2b33d"), (-1.12, "2f6f9f"))):
        s.tube((x, 2.45, 1.13 + .03 * i), .09, .3 + .06 * i, _mat(c, .3))
        s.tube((x, 2.45, 1.31 + .06 * i), .095, .05, oak)
    s.tube((1.5, 2.4, 1.13), .16, .3, _mat("e2533f", .25), top=.13)  # kettle
    s.ball((1.5, 2.4, 1.3), (.24, .24, .12), _mat("e2533f", .25))
    s.tube((1.68, 2.4, 1.18), .025, .2, white, rot=(0, .9, 0))
    s.ball((2.15, 2.4, 1.05), (.5, .5, .22), white)
    for k in range(5):
        s.ball((2.15 + rng.uniform(-.13, .13), 2.4 + rng.uniform(-.1, .1), 1.17), (.14, .14, .14), _mat(rng.choice(("f39321", "e2533f", "8fbf3f")), .4))
    for x in (-1.7, 1.7):
        _pendant(s, x, 1.9, _mat("e2533f", .3), brass)
    a, b = _mat("e9dcc0", .35), _mat("c96f52", .35)
    for i in range(-10, 11):
        for j in range(-9, 8):
            s.box((i * .5, j * .5, -.04), (.492, .492, .08), a if (i + j) % 2 else b, .006)


def _shop(s, rng):
    navy, coral, cream, steel = _mat("243563", .5), _mat("ee5a47", .4), _mat("fbf1da", .5), _mat("b9c6d2", .3)
    s.box((0, 3.3, 3.6), (14, .2, 7.2), _mat("f6c453", .8), 0)
    _room(s, _mat("f6c453", .8), trim=navy)
    goods = ("e2433a", "f6b21f", "2f8fd1", "35a866", "8a4fc4", "f27b2a", "f4f0e2", "e85a9b")
    for unit in range(-4, 5):
        x = unit * 1.22
        s.box((x, 2.75, 1.05), (1.18, .4, 2.1), navy)
        s.box((x, 2.3, .09), (1.18, .75, .18), navy)
        for z in (.2, .72, 1.24, 1.72):
            s.box((x, 2.35, z), (1.16, .66, .045), steel, .008)
            s.box((x, 2.015, z), (1.16, .02, .075), _mat("ffd34d", .4), .004)
            px = x - .52
            kind = rng.choice(("box", "can", "bottle"))
            colour = _mat(rng.choice(goods), .35)
            while px < x + .48:
                if kind == "box":
                    h = .34
                    s.box((px + .09, 2.2, z + h / 2 + .03), (.17, .2, h), colour, .018)
                    s.box((px + .09, 2.095, z + .2), (.12, .012, .13), cream, .004)
                    px += .19
                elif kind == "can":
                    s.tube((px + .065, 2.18, z + .13), .062, .2, colour)
                    s.tube((px + .065, 2.18, z + .13), .064, .08, cream)
                    px += .14
                else:
                    s.tube((px + .065, 2.18, z + .15), .06, .24, colour)
                    s.tube((px + .065, 2.18, z + .31), .027, .09, colour)
                    s.tube((px + .065, 2.18, z + .37), .033, .04, cream)
                    px += .14
    s.box((0, 2.42, 2.45), (10.5, .24, .56), coral, .06)
    s.sign("FRESH & CHEAP", (0, 2.25, 2.45), .3, cream)
    for x in (-1.5, 1.5):  # pendant lamps
        _pendant(s, x, 1.9, _mat("1f9c8b", .3), navy)
    for i in range(42):  # bunting
        x = -5.1 + i * .25
        z = 3.05 - .12 * abs(math.sin(i * math.pi / 8))
        s.prism((x, 2.3, z), .15, .012, -.17, _mat(("ee5a47", "2f8fd1", "35a866", "fbf1da")[i % 4], .6))
    a, b = _mat("f3e7cc", .18), _mat("dfcba4", .18)
    for i in range(-10, 11):
        for j in range(-9, 8):
            s.box((i * .5, j * .5, -.04), (.494, .494, .08), a if (i + j) % 2 else b, .004)


def _house(s, x, y, wall, door, rng, lit=False):
    white, slate, glass = _mat("f8f4ea", .4), _mat("46525f", .6, .14, 22), _mat("ffd773", .4, glow=2.2) if lit else _mat("7fb9d8", .08)
    s.box((x, y, 1.45), (1.5, .8, 2.9), wall, .015)
    s.prism((x, y, 2.9), 1.54, 1.0, .55, slate)
    s.box((x + .45, y, 3.4), (.22, .22, .5), wall)
    for k in (-.05, .05):
        s.tube((x + .45 + k, y, 3.72), .035, .14, _mat("c9663f", .7))
    front = y - .42
    for row, (wx, wz, w, h) in enumerate(((-.34, 2.25, .44, .55), (.34, 2.25, .44, .55), (.33, .98, .52, .68))):
        s.box((x + wx, front, wz), (w + .09, .06, h + .09), white)
        s.box((x + wx, front - .03, wz), (w, .03, h), glass, .004)
        s.box((x + wx, front - .05, wz), (.028, .02, h), white, .003)
        s.box((x + wx, front - .05, wz), (w, .02, .028), white, .003)
        s.box((x + wx, front - .06, wz - h / 2 - .07), (w + .16, .14, .06), white)
    s.box((x - .36, front, .62), (.52, .06, 1.2), white)
    s.box((x - .36, front - .03, .58), (.42, .05, 1.08), door)
    for dz in (.32, .78):
        s.box((x - .36, front - .06, dz), (.3, .02, .34), door)
    s.ball((x - .21, front - .09, .56), (.05, .05, .05), _mat("e8b44a", .2))


def _street(s, rng, dusk=False):
    s.box((0, 1.5, -.02), (40, 2.6, .08), _mat("c3bcae", .7, .09, 6), 0)
    for i in range(-20, 21):
        s.box((i * .6, 1.5, .022), (.012, 2.5, .006), _mat("9d9789", .8), 0)
    s.box((0, .14, .03), (40, .16, .12), _mat("d8d2c4", .7))
    s.box((0, -5, -.07), (40, 10, .08), _mat("49515e", .8, .12, 18), 0)
    for i in range(-12, 13):
        s.box((i * 1.1, -1.5, -.028), (.55, .09, .01), _mat("f4f0e2", .5), 0)
    walls = ("b9503a", "ecd9ae", "cf7a4a", "7ba7c2", "a8443c", "e7a7a0")
    doors = ("1f6f5c", "d6382c", "244a9a", "f2b33d", "43304f")
    for i in range(-6, 7):
        _house(s, i * 1.52, 3.35, _mat(walls[i % len(walls)], .75, .1, 24), _mat(doors[i % len(doors)], .3), rng, dusk and rng.random() < .6)
    for i in range(-30, 31):  # front railings
        s.tube((i * .16, 2.62, .3), .012, .52, _mat("232a33", .35), bevel=0)
    s.box((0, 2.62, .55), (9.8, .035, .035), _mat("232a33", .35))
    black = _mat("2b313b", .35)
    for x in (-2.35, 2.35):  # lamp posts
        s.tube((x, .55, 1.35), .045, 2.7, black, top=.032).visible_shadow = False  # no stripes across the cast
        s.box((x - math.copysign(.2, x), .55, 2.7), (.45, .05, .05), black)
        s.ball((x - math.copysign(.4, x), .55, 2.63), (.2, .2, .14), _mat("fff0b8", .4, glow=5 if dusk else .8))
    for x in (-1.55, 1.75):  # street trees
        s.tube((x, 2.35, .75), .07, 1.5, _mat("8a5a36", .8), top=.05)
        for _ in range(26):
            s.ball((x + rng.uniform(-.38, .38), 2.35 + rng.uniform(-.25, .25), 1.8 + rng.uniform(-.34, .42)),
                   (.34, .3, .32), _mat(rng.choice(("3c9a4c", "58b255", "2f8344")), .7))
    s.tube((.95, .75, .42), .15, .8, _mat("d6382c", .3))  # pillar box
    s.ball((.95, .75, .83), (.34, .34, .2), _mat("d6382c", .3))
    s.box((.95, .6, .66), (.18, .03, .045), black)
    for i in range(14):
        x, z = rng.uniform(-9, 9), rng.uniform(4.6, 7.5)
        for k in range(5):
            s.ball((x + k * .34 - .7, 9, z + .16 * math.sin(k * 1.7)), (.7, .35, .42), _mat("8a7fb0" if dusk else "ffffff", 1, glow=.35 if dusk else .75))


def _station(s, rng):
    teal, yellow, cream, dark = _mat("17707a", .55), _mat("ffc83d", .35), _mat("fbf1da", .45), _mat("223044", .4)
    s.box((0, 3.1, 3.6), (14, .2, 7.2), teal, 0)
    _room(s, teal, trim=_mat("10545e", .5))
    s.box((0, 2.98, .55), (14, .06, 1.1), _mat("10545e", .5), 0)
    for i in range(-14, 15):
        s.box((i * .42, 2.94, .55), (.035, .035, 1.02), _mat("1b808a", .45), .006)
    s.box((0, 2.93, 1.14), (14, .1, .09), yellow)
    s.tube((0, 2.9, 2.55), .46, .1, dark, rot=(math.pi / 2, 0, 0))
    s.tube((0, 2.85, 2.55), .39, .03, cream, rot=(math.pi / 2, 0, 0))
    for q in range(12):
        a = q * math.tau / 12
        s.box((.32 * math.sin(a), 2.82, 2.55 + .32 * math.cos(a)), (.025, .02, .055), dark, .004, (0, a, 0))
    s.box((0, 2.81, 2.66), (.03, .02, .24), dark)
    s.box((.09, 2.8, 2.55), (.2, .02, .03), _mat("e2433a", .3))
    for x, c, word in ((-1.35, "ee5a47", "WAIT\nHERE"), (1.35, "7c5cc4", "TAKE A\nTICKET")):
        s.box((x, 2.95, 2.05), (.86, .07, 1.12), cream)
        s.box((x, 2.9, 2.05), (.76, .03, 1.02), _mat(c, .5))
        s.sign(word, (x, 2.86, 2.1), .17, cream)
    for x in (-4.3, -2.3, 0, 2.3, 4.3):
        for k in range(4):
            s.box((x - .54 + k * .36, 2.45, .5), (.32, .4, .07), yellow)
            s.box((x - .54 + k * .36, 2.66, .76), (.32, .07, .42), yellow)
        s.box((x, 2.5, .42), (1.5, .08, .07), dark)
        for dx in (-.65, .65):
            s.tube((x + dx, 2.5, .2), .035, .42, dark)
    s.plant(-1.15, 2.55, 0, 1.15, rng)
    s.plant(1.15, 2.55, 0, 1.15, rng)
    for x in (-2.6, 2.6):
        _pendant(s, x, 1.7, yellow, dark)
    a, b = _mat("e8ddc6", .2), _mat("b9ad97", .2)
    for i in range(-10, 11):
        for j in range(-9, 8):
            s.box((i * .5, j * .5, -.04), (.492, .492, .08), a if (i + j) % 2 else b, .004)


def _sky(scene, low, high):
    """A two-colour sky the camera sees, with soft coloured fill on the set."""
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = nodes["Background"]
    coords, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(coords.outputs["Generated"], split.inputs[0])
    links.new(split.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0, .5
    ramp.color_ramp.elements[0].color = (*_linear(low), 1)
    ramp.color_ramp.elements[1].color = (*_linear(high), 1)
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .75


def _bedroom(s, rng):
    wall, wood, sheet, duvet = _mat("34406f", .85), _mat("7a4e32", .45, .22, 9), _mat("f4f1ea", .8), _mat("3f7fd6", .8, .08, 6)
    s.box((0, 3.1, 3.6), (14, .2, 7.2), wall, 0)
    _room(s, wall, "5b689c", _mat("f4f1ea", .8))
    s.box((3.9, 2.7, 1.15), (1.5, .75, 2.3), wood, .05)  # wardrobe
    for k in (-.36, .36):
        s.box((3.9 + k, 2.3, 1.2), (.68, .05, 2.05), _mat("8f5f3f", .45), .02)
        s.ball((3.9 + k * .2, 2.25, 1.2), (.07, .07, .07), _mat("e8b44a", .25))
    s.plant(-4.3, 2.4, 0, 1.3, rng)
    s.box((-.2, 2.95, 1.0), (3.1, .18, 1.5), wood, .08)
    for x in range(-6, 7):
        s.tube((-.2 + x * .22, 2.84, 1.25), .035, .8, _mat("8f5f3f", .45))
    s.box((-.2, 1.95, .34), (3.0, 1.9, .36), wood, .06)
    s.box((-.2, 1.95, .62), (2.9, 1.85, .26), sheet, .12)
    s.box((-.2, 1.6, .76), (3.02, 1.3, .2), duvet, .1)
    s.box((-.2, 2.26, .84), (3.02, .14, .1), sheet, .05)
    for x in (-.9, .5):
        s.ball((x, 2.58, .92), (1.0, .55, .34), sheet)
    for x in (-2.35, 1.95):
        s.box((x, 2.55, .4), (.7, .6, .8), wood, .05)
        s.box((x, 2.23, .55), (.5, .03, .18), _mat("8f5f3f", .45))
        s.tube((x, 2.55, .97), .05, .34, _mat("e8b44a", .25))
        s.tube((x, 2.55, 1.28), .28, .34, _mat("ffdf9a", .8, glow=1.4), top=.18)
    s.box((1.9, 3.0, 2.55), (1.5, .08, 1.4), _mat("10183d", .3, glow=.5), 0)
    s.ball((2.15, 2.93, 2.85), (.42, .06, .42), _mat("fff6d0", .6, glow=2.0))
    for _ in range(16):
        s.ball((rng.uniform(1.25, 2.55), 2.94, rng.uniform(1.95, 3.15)), (.03, .02, .03), _mat("ffffff", .6, glow=2.5))
    for p, size in (((1.9, 2.95, 3.28), (1.66, .12, .1)), ((1.9, 2.95, 1.82), (1.7, .2, .1)), ((1.13, 2.95, 2.55), (.1, .12, 1.5)),
                    ((2.67, 2.95, 2.55), (.1, .12, 1.5)), ((1.9, 2.94, 2.55), (.06, .08, 1.4))):
        s.box(p, size, sheet)
    s.box((-2.0, 2.98, 2.4), (.9, .07, .7), wood)
    s.box((-2.0, 2.93, 2.4), (.74, .04, .54), _mat("f2a65a", .7))
    for i in range(-12, 13):
        s.box((i * .42, -.5, -.04), (.412, 8, .08), _mat(("6b442c", "77503a", "5f3c27")[i % 3], .4, .18, 8), .006)
    s.tube((-.1, .2, .008), 1.5, .012, _mat("c95d6e", .95, .12, 24))


def _field(s, rng):
    s.box((0, 4, -.06), (30, 20, .1), _mat("63b847", .9, .18, 5), 0)
    for x, y, w, h, c in ((-4.5, 9, 9, 3.0, "4f9e45"), (3.5, 10, 11, 3.8, "3f8a43"), (9, 8.5, 8, 2.4, "5aae4a"), (-10, 8, 8, 2.6, "458f3f")):
        s.ball((x, y, -.2), (w, 3.5, h), _mat(c, .9, .1, 3))
    for x in range(-9, 10):
        s.box((x * .62, 3.6, .42), (.09, .09, .85), _mat("b97f4b", .6, .2, 9))
    for z in (.35, .66):
        s.box((0, 3.6, z), (12, .05, .09), _mat("c89058", .6, .2, 9))
    for x, y, size in ((-2.6, 4.6, 1.25), (2.9, 5.0, 1.5), (5.2, 6.2, 1.1), (-5.0, 6.0, 1.4)):
        s.tube((x, y, .6 * size), .12 * size, 1.2 * size, _mat("7a4e32", .8))
        for dx, dz, r in ((0, 1.6, 1.25), (-.4, 1.3, .85), (.45, 1.35, .9), (0, 2.1, .8)):
            s.ball((x + dx * size, y, dz * size), (r * size,) * 3, _mat(rng.choice(("2f8f4e", "3f9d4a", "57ab4c")), .8, .1, 7))
    for _ in range(260):
        x, y = rng.uniform(-3.5, 3.5), rng.uniform(-1.4, 3.2)
        s.tube((x, y, .045), .014, .09, _mat(rng.choice(("4fa83a", "79c64f", "3f8f32")), .8), top=.001, rot=(rng.uniform(-.3, .3), rng.uniform(-.3, .3), 0), bevel=0)
    for _ in range(45):
        s.ball((rng.uniform(-3.2, 3.2), rng.uniform(.4, 3.3), .09), (.07, .07, .045), _mat(rng.choice(("ffffff", "ffd34d", "ff7fa8")), .6))
    for cx, cz in ((-4.2, 4.6), (1.4, 5.4), (5.8, 4.2)):
        for dx, r in ((0, 1.3), (-.75, .9), (.8, 1.0)):
            s.ball((cx + dx, 12, cz), (r * 1.2, .5, r * .7), _mat("ffffff", 1, glow=.7))


def _laundry(s, rng):
    wall, white, chrome = _mat("7fd1c7", .75), _mat("f6f7f8", .3), _mat("c6d0d8", .18)
    s.box((0, 3.3, 3.6), (14, .2, 7.2), wall, 0)
    _room(s, wall, trim=white)
    for unit in range(-5, 6):
        x = unit * .92
        s.box((x, 2.7, .55), (.88, .8, 1.1), white, .06)
        s.tube((x, 2.27, .5), .32, .08, chrome, rot=(math.pi / 2, 0, 0))
        s.tube((x, 2.22, .5), .23, .04, _mat("2b4a6f", .08), rot=(math.pi / 2, 0, 0))
        for k in range(3):
            s.ball((x - .25 + k * .13, 2.29, .98), (.07, .04, .07), _mat(("e2533f", "f6b21f", "35a866")[k], .35))
    s.tube((0, 2.75, 2.55), .03, 10.4, chrome, rot=(0, math.pi / 2, 0))
    for i in range(-18, 19):
        colour = _mat(rng.choice(("e2533f", "f6b21f", "2f8fd1", "35a866", "8a4fc4", "f4f0e2", "e85a9b", "243563")), .85)
        s.tube((i * .27, 2.75, 2.45), .012, .18, chrome)
        s.box((i * .27, 2.75, 1.98), (.19, .42, rng.uniform(.6, .85)), colour, .09)
    s.box((0, 3.15, 3.3), (2.9, .1, .62), _mat("243563", .4), .05)
    s.sign("DRY CLEAN-ISH", (0, 3.06, 3.3), .34, _mat("fbf1da", .5, glow=.4))
    a, b = _mat("eef1f3", .25), _mat("5fb8ae", .25)
    for i in range(-10, 11):
        for j in range(-9, 8):
            s.box((i * .5, j * .5, -.04), (.492, .492, .08), a if (i + j) % 2 else b, .006)


def _light(col, loc, energy, size, colour, aim=(0, .3, 1)):
    lamp = bpy.data.lights.new("world light", "AREA")
    lamp.energy, lamp.size, lamp.color = energy, size, colour
    o = bpy.data.objects.new("world light", lamp)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def build(scene, col, kind, spec):
    """Build the place for this scene. Returns False if there is no set for it."""
    if kind not in PLACES:
        return False
    rng = random.Random(17 + int(spec.get("shot", 0)) // 6)
    s = Set(col)
    place = "station" if kind == "portrait" else kind
    if place == "kitchen":
        _kitchen(s, rng)
    elif place == "shop":
        _shop(s, rng)
    elif place == "station":
        _station(s, rng)
    elif place == "bedroom":
        _bedroom(s, rng)
    elif place == "field":
        _field(s, rng)
    elif place == "laundry":
        _laundry(s, rng)
    else:
        _street(s, rng, dusk=place == "parking")
    if place == "bedroom":
        _sky(scene, "2a3566", "0b1030")
    elif place in ("street", "field"):
        _sky(scene, "cfeaff", "2f86e0")
    elif place == "parking":
        _sky(scene, "ff9a62", "1b2257")
    else:
        _sky(scene, "8a7a6a", "59636f")
    return True


def lights(scene, col, kind):
    """Key, fill and rim for the cast, tinted to suit the place."""
    outdoor = kind in ("street", "parking", "field")
    key, fill, rim = {"kitchen": ((1, .9, .76), (.74, .86, 1), (1, .78, .5)), "shop": ((1, .95, .88), (.8, .88, 1), (1, .72, .55)),
                      "street": ((1, .9, .72), (.68, .83, 1), (1, .85, .6)), "field": ((1, .93, .76), (.68, .83, 1), (1, .85, .6)), "parking": ((1, .66, .42), (.42, .52, 1), (1, .45, .6))}.get(
        kind, ((1, .93, .8), (.7, .92, 1), (1, .82, .45)))
    if kind == "bedroom":
        key, fill, rim = (.72, .8, 1), (.35, .48, 1), (1, .72, .4)
    # Four named lamps, as Blender Studio lights its films. The key shapes the face, a broad soft key opens the
    # shadows on the same side, the fill stays low so the form survives, and two rims lift the cast off the set.
    if kind != "bedroom":
        key, fill, rim = ([c * .65 + .35 for c in lamp] for lamp in (key, fill, rim))
    day = .34 if outdoor else .85  # outside, the sun does most of the work, and a strong lamp as well burns faces white
    _light(col, (-2.4, -3.1, 3.3), 150 * day, 1.5, key)
    _light(col, (-1.0, -4.4, 2.3), 55 * day, 3.6, key)
    _light(col, (3.1, -2.6, 1.6), 34, 3.2, fill)
    _light(col, (2.1, 1.5, 2.7), 85, 1.0, rim)
    _light(col, (-2.2, 1.5, 2.6), 60, 1.0, fill)
    if outdoor:
        sun = bpy.data.lights.new("world sun", "SUN")
        sun.energy, sun.angle, sun.color = (1.75 if kind in ("street", "field") else .9), .3, key
        o = bpy.data.objects.new("world sun", sun)
        col.objects.link(o)
        o.rotation_euler = (math.radians(52), math.radians(-22), 0)
    else:
        _light(col, (-2.5, .6, 3.3), 60, 2.0, key, (-.8, 2.6, 1))
        _light(col, (2.5, .6, 3.3), 60, 2.0, fill, (.8, 2.6, 1))
