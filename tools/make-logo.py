"""Render the Storyline logo in the house clay style: python tools/make-logo.py out_folder [face|word] (needs bpy)."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
import people

FONT = ROOT / "assets" / "fonts" / "LilitaOne-Regular.ttf"
CREAM, BLUE = "fffaf0", "1f9bff"


def start(width, height, clear):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 24, True, 4
    s.view_settings.view_transform = "Khronos PBR Neutral"
    s.render.resolution_x, s.render.resolution_y, s.render.film_transparent = width, height, clear
    s.render.image_settings.color_mode = "RGBA"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    b = s.world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value, b.inputs["Strength"].default_value = (.93, .95, 1, 1), .75
    return s


def lamp(s, at, energy, size, aim):
    d = bpy.data.lights.new("l", "AREA")
    d.energy, d.size = energy, size
    o = bpy.data.objects.new("l", d)
    o.location, o.rotation_euler = at, (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(o)


def shoot(s, eye, aim, wide, out):
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    c.data.type, c.data.ortho_scale = "ORTHO", wide
    c.location, c.rotation_euler = eye, (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(c)
    s.camera, s.render.filepath = c, str(out)
    bpy.ops.render.render(write_still=True)


def sunny(s, at=(0, 0, 0), scale=1., headless_body=True):
    """The host, or just his head."""
    r = people.build(s.collection, "lead")
    people.pose(r, .5, .3, "idle", jaw=0, gesture=0, nod=0)
    c = people.controls(r)
    c["head"].rotation_euler = (0, 0, 0)
    c["brow_R"].rotation_euler.y += .16  # one raised eyebrow: the whole joke in one feature
    c["brow_R"].location.z += .02
    if headless_body:
        keep = set(c["head"].children_recursive) | {c["head"], r}
        for o in r.children_recursive:
            if o not in keep:
                o.hide_render = True
    r.location, r.scale = at, (scale,) * 3
    return r


def letters(s, body, size, colour, at, depth=.2, name="t"):
    """Clay letters: extruded, then re-moulded so every edge is soft."""
    d = bpy.data.curves.new(name, "FONT")
    d.body, d.size, d.extrude, d.resolution_u, d.space_character = body, size, size * depth, 16, 1.07
    d.font = bpy.data.fonts.load(str(FONT), check_existing=True)
    text = bpy.data.objects.new(name + " text", d)
    s.collection.objects.link(text)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(text.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(text)
    o = bpy.data.objects.new(name, mesh)
    mesh.materials.clear()
    mesh.materials.append(people._material(colour, .42))
    o.location, o.rotation_euler = at, (math.pi / 2, 0, 0)
    s.collection.objects.link(o)
    mould = o.modifiers.new("mould", "REMESH")
    mould.mode, mould.voxel_size, mould.use_smooth_shade = "VOXEL", size * .009, True
    soft = o.modifiers.new("soft", "SMOOTH")
    soft.factor, soft.iterations = .5, 14
    bpy.context.view_layer.update()
    return o


def wall(s, colour):
    me = bpy.data.meshes.new("wall")
    me.from_pydata([(-9, .9, -9), (9, .9, -9), (9, .9, 9), (-9, .9, 9)], [], [(0, 1, 2, 3)])
    me.materials.append(people._material(colour, .8))
    s.collection.objects.link(bpy.data.objects.new("wall", me))


if __name__ == "__main__":
    out, kinds = Path(sys.argv[1]), sys.argv[2:] or ["face", "word"]
    if "face" in kinds:
        s = start(1024, 1024, False)
        wall(s, BLUE)
        r = sunny(s, headless_body=False)
        pom = next(o for o in r.children_recursive if "pom" in o.name)
        pom.location.z -= .075  # squashed down so his face can fill a small icon
        pom.scale = [v * 1.12 for v in pom.scale]
        lamp(s, (-1.6, -2.6, 2.9), 70, 1.6, (0, 0, 1.4))
        lamp(s, (1.8, -2, 1.5), 22, 2, (0, 0, 1.4))
        shoot(s, (0, -4, 1.415), (0, 0, 1.415), .70, out / "face.png")
        shoot(s, (0, -4, 1.40), (0, 0, 1.40), 1.0, out / "maskable.png")  # room for phones that cut icons into circles
    if "word" in kinds:
        s = start(1600, 560, True)
        a = letters(s, "ST", 1, CREAM, (0, 0, 0), name="a")
        gap = .6
        x = a.bound_box[4][0] + .04
        sunny(s, (x + gap / 2, 0, -1.475), 1.42)
        letters(s, "RYLINE", 1, CREAM, (x + gap + .02, 0, 0), name="b")
        b = bpy.data.objects["b"]
        end = b.location.x + b.bound_box[4][0]
        lamp(s, (-.6, -2.2, 3.6), 210, 1.6, (end / 2, 0, .4))
        lamp(s, (end + .8, -2.6, .2), 26, 2, (end / 2, 0, .4))
        s.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .5
        shoot(s, (end / 2 - .8, -5, .98), (end / 2, 0, .53), end + .22, out / "word.png")
