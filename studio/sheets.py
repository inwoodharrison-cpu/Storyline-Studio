"""Reference sheets: every character from all the way round, every place from each camera angle.

python3 studio/sheets.py out_folder cast:lead place:kitchen ...   (needs bpy, or blender -b --python)
Writes one small picture per view; tools/make-reference-sheets.py lays them out.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import people
import poly_scene
import worlds
from sheets_views import FACES, PLACE_VIEWS, TURN


def _start(width, height):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 10, True, 4
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.render.resolution_x, scene.render.resolution_y = width, height
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene, scene.collection, camera


def _shoot(scene, camera, eye, aim, lens, path):
    camera.location, camera.data.lens = eye, lens
    camera.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def character(key, out):
    scene, col, camera = _start(300, 560)
    root = people.build(col, key)
    poly_scene.box("floor", col, None, (0, 0, -.05), (30, 30, .1), "window", 0)
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value, background.inputs["Strength"].default_value = (.62, .82, 1, 1), .8
    for loc, energy in (((-2.2, -3, 3.4), 150), ((2.6, -2.4, 1.8), 60), ((0, 3, 3), 60)):
        worlds._light(col, loc, energy, 3, (1, 1, 1))
    people.pose(root, .5, 1.2, "idle", jaw=0, gesture=0, nod=0)
    bpy.context.view_layer.update()
    tall = max(1.55, max(((o.matrix_world @ Vector(c)).z for o in root.children_recursive if o.type == "MESH" for c in o.bound_box), default=1.6))
    for name, angle in TURN:  # turn the character, keep the lights still
        root.rotation_euler.z = math.radians(angle)
        _shoot(scene, camera, (0, -6.2, tall / 2 + .1), (0, 0, tall / 2), 128 * 1.55 / tall, out / f"cast-{key}-{name}.png")
    scene.render.resolution_x, scene.render.resolution_y = 600, 560
    for name, angle, mood, _ in FACES:
        people.pose(root, .5, 1.2, mood, jaw=0, gesture=0, nod=0)
        root.rotation_euler.z = math.radians(angle)
        _shoot(scene, camera, (0, -4.2, 1.42), (0, 0, 1.38), 150, out / f"cast-{key}-{name}.png")


def place(kind, out):
    scene, col, camera = _start(420, 640)
    worlds.build(scene, col, kind, {"shot": 0})
    worlds.lights(scene, col, kind)
    scene.view_settings.exposure = -.7 if kind in ("street", "field") else -.12
    host = people.build(col, "lead")
    host.scale = (1.12,) * 3
    people.pose(host, .5, 1.2, "idle", jaw=0, gesture=0, nod=0)
    for name, angle, distance, height, aim, lens in PLACE_VIEWS:
        back = name == "behind the host"
        host.rotation_euler.z = math.pi if back else 0
        host.location = (-.45, 0, 0) if back or name == "front" else (0, 0, -20)  # in two views, for scale
        a = math.radians(angle)
        _shoot(scene, camera, (distance * math.sin(a), -distance * math.cos(a), height), (0, .3, aim), lens, out / f"place-{kind}-{name}.png")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    folder = Path(args[0]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    for item in args[1:]:
        what, key = item.split(":")
        (character if what == "cast" else place)(key, folder)
        print("SHEET", item, flush=True)
