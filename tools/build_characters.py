"""Rig and animate the factory's characters: python tools/build_characters.py (needs bpy).

Each agent becomes one smooth skinned mesh on a real Blender armature, and every move in
studio/moves.py is keyframed onto that skeleton and exported as its own animation clip.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
import moves
import people
people.CRAFT = False  # the page draws plain paint

FPS = 20
KEYS = [k for k in people.CAST if k != "lead" and k not in people.TYPES and k not in people.FRESH]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
col = scene.collection
JOINTS = ("pelvis", "chest", "head", "arm_L", "elbow_L", "arm_R", "elbow_R", "leg_L", "knee_L", "leg_R", "knee_R", "lid_L", "lid_R")
PARENT = {"chest": "pelvis", "head": "chest", "arm_L": "chest", "arm_R": "chest", "elbow_L": "arm_L", "elbow_R": "arm_R", "leg_L": "pelvis", "leg_R": "pelvis",
          "knee_L": "leg_L", "knee_R": "leg_R", "lid_L": "head", "lid_R": "head"}
clay = bpy.data.materials.new("clay")
clay.use_nodes = True
shader = clay.node_tree.nodes["Principled BSDF"]
paint = clay.node_tree.nodes.new("ShaderNodeVertexColor")
paint.layer_name = "Color"
clay.node_tree.links.new(paint.outputs["Color"], shader.inputs["Base Color"])
shader.inputs["Roughness"].default_value = .48


def smooth(edge0, edge1, v):
    t = max(0., min(1., (v - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def rig(key, x):
    root = people.build(col, key)
    root.location.x = x
    bpy.context.view_layer.update()
    joints = {j: bpy.data.objects[f"{key}_{j}"] for j in JOINTS}
    data = bpy.data.armatures.new(f"{key}_skeleton")
    arm = bpy.data.objects.new(f"rig_{key}", data)
    col.objects.link(arm)
    arm.location.x = x
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for j in JOINTS:
        bone = data.edit_bones.new(f"{key}_{j}")
        bone.length = .1
        bone.matrix = arm.matrix_world.inverted() @ joints[j].matrix_world
        bone.length = .1
        if j in PARENT:
            bone.parent = data.edit_bones[f"{key}_{PARENT[j]}"]
    bpy.ops.object.mode_set(mode="OBJECT")
    meshes = []
    place = arm.matrix_world.inverted()
    at = {j: place @ joints[j].matrix_world.translation for j in JOINTS}
    for o in [o for o in root.children_recursive if o.type == "MESH"]:
        if len(o.data.polygons) > 200:
            mod = o.modifiers.new("phone", "DECIMATE")
            mod.ratio = .3
        part = o.name.split(".")[0][len(key) + 1:]
        holder = o if part in ("lid_L", "lid_R") else o.parent
        joint = holder.name.split(".")[0][len(key) + 1:]
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        mesh.transform(place @ o.matrix_world)
        rgb = tuple(o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)
        n = bpy.data.objects.new(f"skin_{key}_{part}", mesh)
        col.objects.link(n)
        while mesh.color_attributes:
            mesh.color_attributes.remove(mesh.color_attributes[0])
        attr = mesh.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
        for d in attr.data:
            d.color = rgb
        mesh.materials.clear()
        mesh.materials.append(clay)
        groups = {j: n.vertex_groups.new(name=f"{key}_{j}") for j in JOINTS}
        for v in mesh.vertices:
            # Share the weight across each joint, so cloth and skin bend instead of folding like cardboard.
            share = {joint: 1.}
            side = joint[-2:]
            if joint in ("arm_L", "arm_R", "elbow_L", "elbow_R"):
                low = smooth(.05, -.05, v.co.z - at["elbow" + side].z)
                share = {"arm" + side: 1 - low, "elbow" + side: low}
                if part.startswith("sleeve"):
                    grip = smooth(.03, -.035, v.co.z - at["arm" + side].z) * .5 + .5
                    share = {k: w * grip for k, w in share.items()} | {"chest": 1 - grip}
            elif joint in ("leg_L", "leg_R", "knee_L", "knee_R"):
                low = smooth(.05, -.05, v.co.z - at["knee" + side].z)
                share = {"leg" + side: 1 - low, "knee" + side: low}
                if part.startswith("trouser"):
                    grip = smooth(.06, -.05, v.co.z - at["leg" + side].z)
                    share = {k: w * grip for k, w in share.items()} | {"pelvis": 1 - grip}
            elif part == "torso":
                up = smooth(-.06, .1, v.co.z - at["chest"].z)
                share = {"chest": up, "pelvis": 1 - up}
            elif part == "neck":
                up = smooth(.98, 1.08, v.co.z)
                share = {"chest": 1 - up, "head": up}
            for j, w in share.items():
                if w > .001:
                    groups[j].add([v.index], w, "REPLACE")
        meshes.append(n)
    bpy.ops.object.select_all(action="DESELECT")
    for n in meshes:
        n.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = body.data.name = f"body_{key}"
    body.parent = arm
    body.modifiers.new("skeleton", "ARMATURE").object = arm
    return root, arm, joints


def record(root, arm, joints, key, name):
    """Act the move with the studio's own acting code, and keyframe the skeleton to match."""
    _, length, _ = moves.MOVES[name]
    steps = max(2, round(length * FPS))
    action = bpy.data.actions.new(name)
    arm.animation_data_create()
    arm.animation_data.action = action
    last = {}
    for f in range(steps + 1):
        people.pose(root, .5, (f % steps) / FPS * (length * FPS / steps), "idle", jaw=0, gesture=0, nod=0, move=name)
        for side in ("lid_L", "lid_R"):
            joints[side].scale = (1, 1, 1)
        bpy.context.view_layer.update()
        here = {j: arm.matrix_world.inverted() @ joints[j].matrix_world for j in JOINTS}
        for j in JOINTS[:-2]:
            bone = arm.pose.bones[f"{key}_{j}"]
            bone.rotation_mode = "QUATERNION"
            rest, up = bone.bone.matrix_local, PARENT.get(j)
            if up:
                basis = (bone.parent.bone.matrix_local.inverted() @ rest).inverted() @ (here[up].inverted() @ here[j])
            else:
                basis = rest.inverted() @ here[j]
            q = basis.to_quaternion()
            if j in last and q.dot(last[j]) < 0:
                q.negate()
            last[j] = bone.rotation_quaternion = q
            if not up:
                bone.location = basis.to_translation()
            bone.keyframe_insert("rotation_quaternion", frame=f)
            if j == "pelvis":
                bone.keyframe_insert("location", frame=f)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, action)
    track.mute = True
    arm.animation_data.action = None


made = [(k, *rig(k, (i - 3.5) * 1.2)) for i, k in enumerate(KEYS)]
key, root, arm, joints = made[0]
# Only the joints matter while recording, so everything heavy is put to one side.
for o in list(col.all_objects):
    if o.type == "MESH":
        o.hide_viewport = True
print("RIGGED", flush=True)
for name in moves.MOVES:
    record(root, arm, joints, key, name)
for o in col.all_objects:
    o.hide_viewport = False
print("ANIMATED", flush=True)
for b in arm.pose.bones:
    b.rotation_quaternion, b.location = (1, 0, 0, 0), (0, 0, 0)
for _, r, _, _ in made:
    for o in [*r.children_recursive, r]:
        bpy.data.objects.remove(o)
out = ROOT / "game-ui" / "src" / "studio-workers.glb"
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_yup=True, export_animation_mode="NLA_TRACKS", export_force_sampling=False, export_optimize_animation_size=True,
                          export_vertex_color="ACTIVE", export_skins=True, export_def_bones=False, export_rest_position_armature=True)
print("WROTE", out, out.stat().st_size, "clips", len(moves.MOVES))
if "--blend" in sys.argv:  # the rigs as a Blender file, for anyone who wants to animate by hand
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "assets" / "agents-rigged.blend"), compress=True)
