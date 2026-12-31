"""Optional licensed native rig asset for production-quality character work.

Runs inside Blender. Import only the known local Dex asset, not arbitrary
external .blend files. No embedded code execution or procedural human meshes.
The facial motions here are visual acting beats, not phoneme lip sync.
"""
from pathlib import Path
import math
import bpy
from mathutils import Vector, Quaternion

ASSET = Path(__file__).resolve().parents[1]/"assets"/"new-cast"/"Dex_character.blend"
POSES = {
    # Each entry: (upper arm down left, right, forearm swing left, right,
    # head lean, chest twist, left eyebrow rise, right eyebrow rise).
    # Plus jaw opening in degrees, left and right eyelid height, relaxed
    # finger curl. These are expression beats, not speech/phoneme mapping.
    "neutral": (80, -80, -8, 8, 0, 0, 0, 0, 0, -.004, -.004, 11),
    "explain": (63, -80, -60, 6, -5, -5, .010, -.002, 3, -.002, -.006, 8),
    "react": (43, -63, -72, 36, -8, 3, .014, .009, 11, .002, .002, 4),
    "disbelief": (67, -78, -46, 16, -9, -4, .011, -.005, 3, -.002, -.010, 12),
    "shrug": (49, -49, -58, 58, 5, 0, .006, .004, 6, -.002, -.003, 7),
}

def _rot(rig, name, axis, degrees):
    bone = rig.pose.bones[name]
    basis = bone.bone.matrix_local.to_quaternion()
    bone.rotation_mode = 'QUATERNION'
    bone.rotation_quaternion = basis.inverted() @ Quaternion(Vector(axis), math.radians(degrees)) @ basis
    return bone

def _local_delta(rig, name, direction):
    bone = rig.pose.bones[name]
    bone.location = bone.bone.matrix_local.to_3x3().inverted() @ Vector(direction)
    return bone

def append_dex(scene, *, location=(0,0,0), heading=0.0, scale=1.0):
    """Append an actual packed native rig plus its skin, clothing, textures and controls."""
    if not ASSET.is_file():
        raise FileNotFoundError("Optional Dex native character asset not installed")
    with bpy.data.libraries.load(str(ASSET), link=False) as (source, loaded):
        if 'CH-snow' not in source.collections:
            raise ValueError("Unexpected character package")
        loaded.collections = ['CH-snow']
    collection = loaded.collections[0]
    if collection is None:
        raise ValueError("Could not load Dex collection")
    scene.collection.children.link(collection)
    collection['storyline_native_dex'] = True
    items = list(collection.all_objects)
    rigs = [ob for ob in items if ob.type == 'ARMATURE' and ob.name.startswith('RIG-Snow')]
    if len(rigs) != 1:
        raise ValueError("Dex character collection must contain one native rig")
    controls = rigs[0]
    control_objects = set(items)
    root = bpy.data.objects.new("Dex / character placement", None)
    scene.collection.objects.link(root)
    for ob in items:
        if ob.name.startswith('WGT-') or ob.name.startswith('META-Snow'):
            ob.hide_render=True
        if ob.parent not in control_objects:
            world = ob.matrix_world.copy()
            ob.parent = root
            ob.matrix_world = world
    root["native_dex"] = True
    root.location = location
    root.rotation_euler.z = heading
    root.scale = (scale,)*3
    bpy.context.view_layer.update()
    return root, controls

def apply_pose(rig, pose, *, frame=None):
    """Named first-stage acting poses. Can also insert real interpolation keyframes."""
    if pose not in POSES:
        raise ValueError(f"Unknown acting pose: {pose}")
    p = rig.pose.bones['Properties']
    p['ik_left_upperarm'] = 0.
    p['ik_right_upperarm'] = 0.
    rig.update_tag()
    bpy.context.view_layer.update()
    return _set_control_values(rig, POSES[pose], frame=frame)

def _set_control_values(rig, values, *, frame=None):
    p=rig.pose.bones["Properties"]
    left, right, elbow_left, elbow_right, head, twist, brow_l, brow_r, jaw, lid_l, lid_r, curl = values
    changed = [
        _rot(rig,'FK-UpperArm.L',(0,1,0),left),
        _rot(rig,'FK-UpperArm.R',(0,1,0),right),
        _rot(rig,'FK-Forearm.L',(0,0,1),elbow_left),
        _rot(rig,'FK-Forearm.R',(0,0,1),elbow_right),
        _rot(rig,'Head',(0,1,0),head),
        _rot(rig,'FK-Chest',(0,0,1),twist),
        _rot(rig,'Jaw',(1,0,0),jaw),
    ]
    translated = [_local_delta(rig,'MSTR-Eyebrow.L',(0,0,brow_l)),
                  _local_delta(rig,'MSTR-Eyebrow.R',(0,0,brow_r)),
                  _local_delta(rig,'MSTR-Eyelid_Upper.L',(0,0,lid_l)),
                  _local_delta(rig,'MSTR-Eyelid_Upper.R',(0,0,lid_r))]
    # Curled rather than T-pose-flat fingers, using true FK finger controls.
    for side in ('L','R'):
        for finger in ('Index','Middle','Ring','Pinky'):
            for segment,multiplier in ((1,1),(2,.6),(3,.35)):
                bone=rig.pose.bones.get(f'FK-Finger_{finger}{segment}.{side}')
                if bone:
                    bone.rotation_mode='QUATERNION'
                    bone.rotation_quaternion=Quaternion((1,0,0),math.radians(curl*multiplier))
                    changed.append(bone)
    if frame is not None:
        for bone in changed:
            bone.keyframe_insert(data_path='rotation_quaternion', frame=int(frame), group='Dex acting')
        for bone in translated:
            bone.keyframe_insert(data_path='location', frame=int(frame), group='Dex expression')
        for prop_name in ('ik_left_upperarm','ik_right_upperarm'):
            p.keyframe_insert(data_path=f'["{prop_name}"]', frame=int(frame), group='Dex controls')
    bpy.context.view_layer.update()
    return rig

def acting_beats(rig, beats):
    """Sequence of (frame, pose); artist-authored timing, no simulated motion claims."""
    frames = [int(frame) for frame,_ in beats]
    if not frames or frames != sorted(set(frames)):
        raise ValueError("Acting-beat frames must be strictly increasing")
    for frame, name in beats:
        apply_pose(rig, name, frame=frame)
    return rig

def blend_pose(rig, start, end, amount):
    """Continuous per-frame control interpolation for checkpoint rendering."""
    if start not in POSES or end not in POSES:
        raise ValueError("Unsupported native acting beat")
    q=min(1.,max(0.,float(amount)))
    values=tuple(a+(b-a)*q for a,b in zip(POSES[start],POSES[end]))
    return _set_control_values(rig,values)
