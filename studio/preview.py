"""Blender: picture one kit item. blender -b --python preview.py -- item.json out.png"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import people
import poly_scene
import sets

item_path, out = sys.argv[sys.argv.index("--") + 1:][:2]
item = json.loads(Path(item_path).read_text(encoding="utf8"))
recipe = item["recipe"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection
cast = item["kind"] == "cast"
if cast:
    people.build(col, "lead", variant=recipe["lead"])
    poly_scene.box("floor", col, None, (0, 0, -.1), (12, 12, .2), "teal_dark", 0)
    poly_scene.box("wall", col, None, (0, 2, 2), (12, .2, 6), "teal", 0)
    at, eye = Vector((0, 0, .92)), Vector((.5, -4.3, 1.35))
else:
    poly_scene.set_room(scene, col, recipe["location"])
    sets.dress(scene, col, recipe)
    people.build(col, "lead").location = (-.5, 0, 0)
    at, eye = Vector((0, 1, 1.25)), Vector((.3, -5.6, 2.1))
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
col.objects.link(camera)
camera.location = eye
camera.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 55 if cast else 38
scene.camera = camera
scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes["Background"]
background.inputs["Color"].default_value = (.55, .62, .8, 1)
background.inputs["Strength"].default_value = .7
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 2.2
sun.rotation_euler = (.8, 0, .5)
col.objects.link(sun)
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 270, 480
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
