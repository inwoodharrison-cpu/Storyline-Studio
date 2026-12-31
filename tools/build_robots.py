"""The factory floor's own crew: eight robots, one built for each station, and four more who look after the tower (needs bpy).

python tools/build_robots.py             writes game-ui/src/studio-robots.glb
PREVIEW=/tmp/x.png python tools/...      renders them side by side instead
They stand on the same skeleton as the agents, so every move in studio/moves.py fits them.
"""
import math
import os
import sys
from pathlib import Path


import bpy  # first: bmesh only exists once it is loaded
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
import people
people.CRAFT = False
JOINTS = ("pelvis", "chest", "head", "arm_L", "elbow_L", "arm_R", "elbow_R", "leg_L", "knee_L", "leg_R", "knee_R", "lid_L", "lid_R")
PARENT = {"chest": "pelvis", "head": "chest", "arm_L": "chest", "arm_R": "chest", "elbow_L": "arm_L", "elbow_R": "arm_R", "leg_L": "pelvis", "leg_R": "pelvis",
          "knee_L": "leg_L", "knee_R": "leg_R", "lid_L": "head", "lid_R": "head"}
COLORS = ("37d6ff", "ff3d9a", "ffc24b", "b085ff", "ff7a45", "7cf29a", "5f9bff", "48e0c2", "ffc24b", "ff3d9a", "b085ff", "37d6ff")  # the last four look after the tower
SHELL, SHADE, DARK, STEEL, GLASS = "eef1fb", "c9cfe6", "1b1d38", "6d7396", "0b0d22"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene, col = bpy.context.scene, bpy.context.scene.collection
people.build(col, "renderer")
bpy.context.view_layer.update()
REST = {j: bpy.data.objects[f"renderer_{j}"].matrix_world.copy() for j in JOINTS}
for o in list(col.all_objects):
    bpy.data.objects.remove(o)


def lin(h, k=1.):
    return tuple(min(1., (int(h[i:i + 2], 16) / 255) ** 2.2 * k) for i in (0, 2, 4)) + (1.,)


def material(name, rough, metal=0., emit=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]
    c = m.node_tree.nodes.new("ShaderNodeVertexColor")
    c.layer_name = "Color"
    m.node_tree.links.new(c.outputs["Color"], s.inputs["Base Color"])
    s.inputs["Roughness"].default_value, s.inputs["Metallic"].default_value = rough, metal
    if emit:
        m.node_tree.links.new(c.outputs["Color"], s.inputs["Emission Color"])
        s.inputs["Emission Strength"].default_value = emit
    return m


BODY, GLOW = material("bot_body", .3), material("bot_glow", .4, emit=2.2 if os.getenv("PREVIEW") else 1.)


class Bot:
    def __init__(self, n):
        self.n, self.key, self.c, self.parts, self.eyes = n, f"bot{n}", COLORS[n], [], []

    def add(self, make, joint, color, at, size=(1, 1, 1), turn=(0, 0, 0), bevel=0., seg=3, glow=False, flat=False):
        bm = bmesh.new()
        make(bm)
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*size, 1)), verts=bm.verts)
        if bevel:
            sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .7]
            bmesh.ops.bevel(bm, geom=sharp, offset=bevel, segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ Euler(turn).to_matrix().to_4x4(), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = not flat
        a = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
        rgb = lin(color)
        for d in a.data:
            d.color = rgb
        me.materials.append(GLOW if glow else BODY)
        o = bpy.data.objects.new("part", me)
        col.objects.link(o)
        if not flat:
            me.set_sharp_from_angle(angle=.75)
            o.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = True
        self.parts.append((o, joint))
        return o

    # Shapes. Everything faces -Y, which is the front.
    def box(self, j, c, at, size, bevel=.03, **k):
        return self.add(lambda b: bmesh.ops.create_cube(b, size=1), j, c, at, size, bevel=bevel, **k)

    def ball(self, j, c, at, size, **k):
        return self.add(lambda b: bmesh.ops.create_uvsphere(b, u_segments=28 if max(size) > .3 else 12, v_segments=16 if max(size) > .3 else 7, radius=.5), j, c, at, size, **k)

    def rod(self, j, c, at, r, h, turn=(0, 0, 0), r2=None, bevel=.0, n=0, **k):
        n = n or (24 if r > .09 else 12)
        return self.add(lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h), j, c, at, turn=turn, bevel=bevel, seg=1 if r < .09 else 2, **k)

    def ring(self, j, c, at, r, thick, turn=(0, 0, 0), **k):
        def make(b):
            n, m, rows = (30, 6, []) if r > .1 else (12, 4, [])
            for i in range(n):
                a = i / n * math.tau
                rows.append([b.verts.new(((r + thick * math.cos(t / m * math.tau)) * math.cos(a), (r + thick * math.cos(t / m * math.tau)) * math.sin(a), thick * math.sin(t / m * math.tau))) for t in range(m)])
            for i in range(n):
                for t in range(m):
                    b.faces.new((rows[i][t], rows[(i + 1) % n][t], rows[(i + 1) % n][(t + 1) % m], rows[i][(t + 1) % m]))
        return self.add(make, j, c, at, turn=turn, **k)

    def eye(self, side, at, size=(.05, .02, .085)):
        """A lit eye on its own little bone, so it can blink."""
        self.eyes.append((side, Vector(at)))
        self.ball(f"lid_{side}", self.c, at, size, glow=True)

    def face(self, y, z, gap=.075, smile=True, size=(.05, .02, .085)):
        self.eye("L", (-gap, y, z), size)
        self.eye("R", (gap, y, z), size)
        if smile:
            for i in range(5):
                a = math.radians(-50 + i * 25)
                self.ball("head", self.c, (math.sin(a) * .05, y, z - .055 - math.cos(a) * .028), (.02, .014, .014), glow=True)


FRONT = (math.pi / 2, 0, 0)  # turns an upright shape to point at the viewer
SIDE = (0, math.pi / 2, 0)


def limbs(b):
    for s, x in (("L", -1), ("R", 1)):
        arm, elbow, leg, knee = (REST[f"{p}_{s}"].translation for p in ("arm", "elbow", "leg", "knee"))
        b.ball(f"arm_{s}", b.c, arm + Vector((x * .012, 0, .0)), (.15, .15, .15))
        b.rod(f"arm_{s}", DARK, (arm + elbow) / 2, .034, .16)
        for k in (.3, .55, .8):
            b.ring(f"arm_{s}", STEEL, arm.lerp(elbow, k), .034, .009)
        b.ball(f"elbow_{s}", STEEL, elbow, (.085, .085, .085))
        b.rod(f"elbow_{s}", SHELL, elbow + Vector((x * .004, 0, -.075)), .058, .115, r2=.045, bevel=.012)
        b.ring(f"elbow_{s}", b.c, elbow + Vector((x * .005, 0, -.125)), .052, .012)
        hand = elbow + Vector((x * .006, 0, -.17))
        b.ball(f"elbow_{s}", DARK, hand, (.085, .08, .075))
        for dx, dy, lean in ((-.026, -.012, -.2), (.026, -.012, .2), (0, .03, 0)):
            b.rod(f"elbow_{s}", SHELL, hand + Vector((dx, dy, -.045)), .016, .06, turn=(.25 if dy > 0 else -.15, lean, 0), r2=.013, bevel=.006, n=12)
        b.ball(f"leg_{s}", STEEL, leg + Vector((0, 0, -.02)), (.12, .12, .12))
        b.rod(f"leg_{s}", DARK, (leg + knee) / 2, .042, .2)
        b.ring(f"leg_{s}", STEEL, leg.lerp(knee, .55), .042, .01)
        b.ball(f"knee_{s}", b.c, knee, (.1, .1, .1))
        b.rod(f"knee_{s}", SHELL, knee + Vector((0, 0, -.115)), .05, .15, r2=.062, bevel=.014)
        b.box(f"knee_{s}", SHELL, (knee.x, -.035, .052), (.155, .27, .1), bevel=.042, seg=3)
        b.box(f"knee_{s}", DARK, (knee.x, -.035, .012), (.16, .275, .028), bevel=.01, seg=1)
        b.box(f"knee_{s}", b.c, (knee.x, -.13, .072), (.11, .07, .05), bevel=.02, seg=1)


def torso(b, kind):
    b.rod("pelvis", DARK, (0, 0, .55), .105, .1, bevel=.02)
    b.ring("pelvis", STEEL, (0, 0, .585), .1, .016)
    if kind == "egg":
        b.ball("chest", SHELL, (0, 0, .81), (.43, .37, .46))
        b.ring("chest", b.c, (0, 0, .73), .198, .016)
        b.rod("chest", DARK, (0, -.172, .86), .062, .03, turn=FRONT, bevel=.008)
        b.rod("chest", b.c, (0, -.186, .86), .045, .02, turn=FRONT, bevel=.006, glow=True)
    elif kind == "box":
        b.box("chest", SHELL, (0, 0, .8), (.4, .3, .38), bevel=.075, seg=5)
        b.box("chest", b.c, (0, -.012, .665), (.405, .3, .05), bevel=.018)
        b.box("chest", GLASS, (0, -.146, .85), (.23, .03, .14), bevel=.02)
        for i, h in enumerate((.035, .07, .05, .09)):
            b.box("chest", b.c, (-.066 + i * .044, -.164, .8 + h / 2), (.026, .012, h), bevel=.004, glow=True, seg=1)
    else:  # barrel, with a tool belt
        b.rod("chest", SHELL, (0, 0, .8), .19, .36, r2=.165, bevel=.05, n=28)
        b.ring("chest", b.c, (0, 0, .665), .192, .02)
        b.ring("chest", b.c, (0, 0, .955), .158, .013)
        for x in (-.07, 0, .07):
            b.ball("chest", b.c, (x, -.183, .87), (.036, .022, .036), glow=True)
        for z in (.755, .785, .815):
            b.box("chest", STEEL, (0, -.187, z), (.14, .014, .012), bevel=.004, seg=1)
    b.box("chest", SHADE, (0, .18, .82), (.24, .1, .25), bevel=.035)
    b.box("chest", b.c, (0, .235, .86), (.13, .02, .035), bevel=.008, glow=True)
    b.rod("chest", DARK, (0, 0, 1.03), .05, .1)
    b.ring("chest", STEEL, (0, 0, 1.03), .05, .012)
    b.ring("chest", STEEL, (0, 0, 1.06), .05, .012)


def head(b):
    n, h = b.n, "head"
    if n == 0:  # research: a dish that listens to the whole internet
        b.ball(h, SHELL, (0, 0, 1.27), (.46, .42, .4))
        b.box(h, GLASS, (0, -.15, 1.275), (.37, .15, .22), bevel=.07, seg=6)
        b.face(-.23, 1.295)
        b.rod(h, STEEL, (.02, .02, 1.49), .018, .1)
        b.rod(h, b.c, (.03, .0, 1.585), .035, .1, turn=(.75, .25, 0), r2=.165, n=28)
        b.rod(h, SHELL, (.044, -.026, 1.612), .02, .07, turn=(.75, .25, 0), r2=.15, n=28)
        b.rod(h, STEEL, (.055, -.055, 1.64), .009, .13, turn=(.75, .25, 0), n=10)
        b.ball(h, b.c, (.07, -.1, 1.685), (.045, .045, .045), glow=True)
        for x in (-1, 1):
            b.rod(h, b.c, (x * .225, 0, 1.27), .07, .05, turn=SIDE, bevel=.014)
    elif n == 1:  # script: a typewriter with a pencil behind its ear
        b.box(h, SHELL, (0, 0, 1.28), (.46, .32, .31), bevel=.07, seg=5)
        b.box(h, GLASS, (0, -.155, 1.29), (.37, .03, .21), bevel=.035, seg=4)
        b.face(-.176, 1.315)
        b.rod(h, DARK, (0, .02, 1.45), .038, .44, turn=SIDE, bevel=.01)
        for x in (-1, 1):
            b.rod(h, b.c, (x * .235, .02, 1.45), .05, .04, turn=SIDE, bevel=.01)
        b.box(h, "ffffff", (0, .045, 1.565), (.29, .012, .25), bevel=.004, turn=(-.16, 0, 0), seg=1)
        for i in range(4):
            b.box(h, STEEL, (-.02 if i == 3 else 0, .03 + .008 * i, 1.53 + i * .035), (.16 if i == 3 else .2, .012, .011), bevel=.002, turn=(-.16, 0, 0), seg=1)
        b.rod(h, "ffc24b", (.255, -.02, 1.33), .02, .27, turn=(.5, 0, 0), n=6, flat=True)
        b.rod(h, "f3d3a8", (.255, -.1, 1.189), .0, .05, turn=(.5, 0, 0), r2=.02, n=6, flat=True)
        b.rod(h, b.c, (.255, .053, 1.463), .021, .035, turn=(.5, 0, 0), n=12)
    elif n == 2:  # storyboard: a picture frame that draws
        b.box(h, b.c, (0, 0, 1.3), (.6, .16, .4), bevel=.05, seg=4)
        b.box(h, SHELL, (0, -.012, 1.3), (.54, .16, .34), bevel=.04, seg=4)
        b.box(h, GLASS, (0, -.085, 1.3), (.46, .03, .26), bevel=.03, seg=4)
        b.face(-.106, 1.325, gap=.095)
        for x, c in ((-.17, "ff3d9a"), (-.06, "37d6ff"), (.06, "7cf29a"), (.17, "ff7a45")):
            b.rod(h, c, (x, .02, 1.555), .02, .11, bevel=.006, n=12)
            b.rod(h, SHELL, (x, .02, 1.625), .02, .05, r2=.004, n=12)
        b.box(h, DARK, (0, .02, 1.505), (.44, .08, .03), bevel=.01)
    elif n == 3:  # quality check: one enormous eye that misses nothing
        b.ball(h, SHELL, (0, .02, 1.28), (.42, .38, .4))
        b.rod(h, b.c, (0, -.135, 1.29), .185, .1, turn=FRONT, bevel=.03, n=32)
        b.rod(h, GLASS, (0, -.18, 1.29), .15, .05, turn=FRONT, bevel=.02, n=32)
        b.eye("L", (0, -.205, 1.29), (.15, .03, .15))
        b.ball(h, GLASS, (0, -.222, 1.29), (.07, .02, .07))
        b.ball(h, "ffffff", (.045, -.226, 1.335), (.035, .014, .035), glow=True)
        b.box(h, SHELL, (0, -.15, 1.475), (.36, .13, .045), bevel=.018, turn=(-.25, 0, 0))
        b.rod(h, STEEL, (.12, .05, 1.52), .01, .12, turn=(0, .2, 0), n=8)
        b.ball(h, b.c, (.132, .05, 1.585), (.05, .05, .05), glow=True)
    elif n == 4:  # filming: the head is the camera
        b.box(h, SHELL, (0, .02, 1.27), (.32, .42, .3), bevel=.05, seg=4)
        b.box(h, b.c, (0, .02, 1.155), (.325, .425, .05), bevel=.016)
        b.rod(h, DARK, (0, -.235, 1.29), .115, .13, turn=FRONT, bevel=.02, n=28)
        b.ring(h, b.c, (0, -.3, 1.29), .108, .017, turn=FRONT)
        b.rod(h, GLASS, (0, -.295, 1.29), .098, .03, turn=FRONT, bevel=.01, n=28)
        b.eye("L", (0, -.312, 1.29), (.105, .02, .105))
        b.ball(h, "ffffff", (.028, -.324, 1.32), (.026, .01, .026), glow=True)
        for y, r in ((-.07, .125), (.17, .105)):
            b.rod(h, DARK, (0, y, 1.42 + r), r, .075, turn=SIDE, bevel=.012, n=28)
            for s in (-1, 1):
                b.ring(h, b.c, (s * .04, y, 1.42 + r), r * .86, .011, turn=SIDE)
                b.rod(h, SHELL, (s * .04, y, 1.42 + r), .035, .02, turn=SIDE)
        b.ball(h, "ff3b4e", (.11, -.195, 1.4), (.045, .03, .045), glow=True)
    elif n == 5:  # your approval: a show bell with a lamp on top
        b.rod(h, SHELL, (0, 0, 1.2), .225, .16, bevel=.03, n=32)
        b.ball(h, SHELL, (0, 0, 1.285), (.45, .45, .42))
        b.box(h, GLASS, (0, -.19, 1.27), (.33, .09, .14), bevel=.04, seg=4)
        b.face(-.243, 1.292, smile=False, gap=.07)
        b.ring(h, b.c, (0, 0, 1.135), .225, .02)
        b.rod(h, DARK, (0, 0, 1.5), .075, .04, bevel=.01)
        b.ball(h, b.c, (0, 0, 1.55), (.125, .125, .15), glow=True)
        for x in (-1, 1):
            b.rod(h, b.c, (x * .23, 0, 1.27), .06, .045, turn=SIDE, bevel=.012)
    elif n == 6:  # publish: a rocket, ready to go
        b.rod(h, SHELL, (0, 0, 1.26), .185, .27, bevel=.03, n=32)
        b.rod(h, b.c, (0, 0, 1.475), .178, .17, r2=.055, n=32)
        b.ball(h, b.c, (0, 0, 1.56), (.112, .112, .1))
        b.ring(h, STEEL, (0, 0, 1.392), .182, .014)
        b.box(h, GLASS, (0, -.14, 1.265), (.29, .12, .16), bevel=.05, seg=4)
        b.face(-.206, 1.287, gap=.068)
        def fin(bm):
            pts = [(0, 0), (.13, -.02), (.15, -.12), (.0, -.03), (0, .17)]
            pts = [(0, .16), (.11, .0), (.14, -.13), (0, -.07)]
            low, high = ([bm.verts.new((x, y, z)) for x, z in pts] for y in (-.016, .016))
            bm.faces.new(low), bm.faces.new(high[::-1])
            for i in range(4):
                bm.faces.new((low[i], high[i], high[(i + 1) % 4], low[(i + 1) % 4]))
        for turn in (0, math.pi, math.pi / 2):
            at = Vector((math.cos(turn), math.sin(turn), 0)) * .178
            b.add(fin, h, b.c, (at.x, at.y, 1.2), turn=(0, 0, turn), bevel=.008, seg=2)
    elif n == 8:  # welcome hall: the concierge, in a cap and bow tie
        b.ball(h, SHELL, (0, 0, 1.27), (.42, .4, .4))
        b.box(h, GLASS, (0, -.145, 1.26), (.33, .14, .19), bevel=.06, seg=5)
        b.face(-.222, 1.28, gap=.066)
        b.rod(h, "c92b4b", (0, .01, 1.465), .17, .13, bevel=.02)
        b.ring(h, b.c, (0, .01, 1.42), .17, .018)
        b.rod(h, "c92b4b", (0, .01, 1.535), .175, .02, bevel=.008)
        b.ball(h, b.c, (0, .01, 1.555), (.05, .05, .04))
        for x in (-1, 1):
            b.box("chest", "c92b4b", (x * .055, -.175, .985), (.085, .035, .07), bevel=.016, turn=(0, 0, 0))
        b.ball("chest", b.c, (0, -.19, .985), (.045, .04, .045))
    elif n == 9:  # screening room: the usher's head is a box of popcorn
        for i in range(8):
            a = i / 8 * math.tau + .39
            b.box(h, "ffffff" if i % 2 else "d3213f", (math.cos(a) * .165, math.sin(a) * .165, 1.25), (.05, .135, .32), bevel=.012, turn=(0, 0, a))
        b.box(h, GLASS, (0, -.2, 1.25), (.28, .07, .18), bevel=.03, seg=4)
        b.face(-.24, 1.27, gap=.06)
        b.ring(h, "ffffff", (0, 0, 1.41), .18, .02)
        for i, (x, y, z, r) in enumerate(((0, 0, 1.5, .17), (-.1, -.05, 1.46, .13), (.1, -.04, 1.47, .14), (.05, .1, 1.47, .13), (-.07, .09, 1.48, .13), (-.02, -.11, 1.46, .12), (.02, .01, 1.575, .11), (-.09, .02, 1.54, .1), (.09, .03, 1.55, .1))):
            b.ball(h, "fff0c4" if i % 3 else "ffe08a", (x, y, z), (r, r, r * .9))
    elif n == 10:  # cast gallery: the curator, beret and magnifying glass
        b.ball(h, SHELL, (0, 0, 1.27), (.44, .4, .4))
        b.box(h, GLASS, (0, -.145, 1.265), (.34, .14, .19), bevel=.06, seg=5)
        b.face(-.222, 1.285, smile=False, gap=.066)
        b.rod(h, STEEL, (.066, -.232, 1.285), .062, .02, turn=FRONT)
        b.ring(h, "ffc24b", (.066, -.238, 1.285), .066, .009, turn=FRONT)
        b.ball(h, b.c, (.03, .02, 1.475), (.46, .42, .13))
        b.rod(h, b.c, (.05, .02, 1.55), .014, .07)
        b.ring("elbow_R", "ffc24b", REST["elbow_R"].translation + Vector((.0, -.1, -.2)), .075, .013, turn=FRONT)
        b.rod("elbow_R", DARK, REST["elbow_R"].translation + Vector((.0, -.04, -.12)), .014, .09, turn=(.9, 0, 0))
    elif n == 11:  # sky deck: the navigator, headset on
        b.box(h, SHELL, (0, 0, 1.28), (.4, .34, .34), bevel=.12, seg=5)
        b.box(h, GLASS, (0, -.155, 1.285), (.35, .07, .17), bevel=.035, seg=4)
        b.box(h, b.c, (0, -.196, 1.29), (.27, .012, .035), bevel=.005, glow=True, seg=1)
        b.ring(h, DARK, (0, 0, 1.31), .215, .02, turn=FRONT)
        for x in (-1, 1):
            b.rod(h, b.c, (x * .215, 0, 1.28), .085, .06, turn=SIDE, bevel=.018)
        b.rod(h, DARK, (.19, -.13, 1.2), .012, .26, turn=(1.35, 0, .12), n=8)
        b.ball(h, b.c, (.165, -.245, 1.175), (.05, .05, .05), glow=True)
        b.rod(h, STEEL, (-.215, .03, 1.45), .008, .26, n=8)
        b.ball(h, b.c, (-.215, .03, 1.585), (.045, .045, .045), glow=True)
    else:  # results: a chart on its head
        b.box(h, SHELL, (0, 0, 1.27), (.42, .34, .32), bevel=.08, seg=5)
        b.box(h, GLASS, (0, -.16, 1.285), (.34, .04, .21), bevel=.04, seg=4)
        b.face(-.184, 1.31)
        b.box(h, DARK, (0, .02, 1.445), (.32, .15, .035), bevel=.012)
        for i, (t, c) in enumerate(((.08, b.c), (.15, b.c), (.11, b.c), (.22, "ffffff"))):
            b.box(h, c, (-.113 + i * .075, .02, 1.455 + t / 2), (.05, .08, t), bevel=.01, seg=2, glow=True)
        for x in (-1, 1):
            b.rod(h, b.c, (x * .21, 0, 1.27), .055, .05, turn=SIDE, bevel=.012)


KIND = ("egg", "box", "barrel", "egg", "barrel", "egg", "barrel", "box", "barrel", "box", "egg", "barrel")


def build(n):
    b = Bot(n)
    limbs(b)
    torso(b, KIND[n])
    head(b)
    data = bpy.data.armatures.new(b.key + "_skeleton")
    arm = bpy.data.objects.new("rig_" + b.key, data)
    col.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    lit = dict(b.eyes)
    for j in JOINTS:
        bone = data.edit_bones.new(f"{b.key}_{j}")
        bone.length = .1
        bone.matrix = Matrix.Translation(lit[j[-1]]) if j.startswith("lid") and j[-1] in lit else REST[j]
        bone.length = .1
        if j in PARENT:
            bone.parent = data.edit_bones[f"{b.key}_{PARENT[j]}"]
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    dg = bpy.context.evaluated_depsgraph_get()
    done = []
    for o, joint in b.parts:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        q = bpy.data.objects.new("p", me)
        col.objects.link(q)
        for j in JOINTS:
            q.vertex_groups.new(name=f"{b.key}_{j}")
        q.vertex_groups[f"{b.key}_{joint}"].add(range(len(me.vertices)), 1., "REPLACE")
        q.select_set(True)
        done.append(q)
        bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = done[0]
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = body.data.name = "body_" + b.key
    body.parent = arm
    body.modifiers.new("skeleton", "ARMATURE").object = arm
    arm.location.x = (n - 5.5) * 1.0
    return arm, body


made = [build(n) for n in range(12)] if not os.getenv('ONLY') else [build(int(n)) for n in os.environ['ONLY'].split(',')]
print("TRIS", sum(len(p.vertices) - 2 for _, b in made for p in b.data.polygons))
if os.getenv("PREVIEW"):
    for n, (arm, _) in enumerate(made):
        arm.location = ((n % 4 - 1.5) * .95, 0, 0 if n > 3 else 2.0) if len(made) > 4 else ((n - 1.5) * .95, 0, 1.0)
        arm.rotation_euler.z = -.32 if n % 2 else .32
    me = bpy.data.meshes.new("w")
    me.from_pydata([(-9, 2, -3), (9, 2, -3), (9, 2, 9), (-9, 2, 9)], [], [(0, 1, 2, 3)])
    w = bpy.data.materials.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.03, .02, .12, 1)
    me.materials.append(w)
    col.objects.link(bpy.data.objects.new("w", me))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    col.objects.link(cam)
    scene.camera = cam
    cam.location, cam.data.lens = (0, -9, 2.2), 78
    cam.rotation_euler = (Vector((0, 0, 1.85)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .4, .8, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .5
    for loc, e, size, c in (((-4, -5, 6), 600, 3, (1, .92, .85)), ((5, -4, 3), 260, 4, (.7, .8, 1)), ((3, 1.6, 5), 300, 2, (1, .5, .9)), ((-4, 1.6, 3), 260, 2, (.4, .8, 1))):
        li = bpy.data.objects.new("a", bpy.data.lights.new("a", "AREA"))
        li.data.energy, li.data.size, li.data.color, li.location = e, size, c, loc
        li.rotation_euler = (Vector((0, 0, 1.8)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(li)
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 32, True
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1400
    scene.render.filepath = os.environ["PREVIEW"]
    bpy.ops.render.render(write_still=True)
else:
    out = Path(os.getenv("OUT", ROOT / "game-ui" / "src" / "studio-robots.glb"))
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_yup=True, export_animations=False, export_vertex_color="ACTIVE", export_skins=True,
                              export_def_bones=False, export_rest_position_armature=True)
    print("WROTE", out, out.stat().st_size)
