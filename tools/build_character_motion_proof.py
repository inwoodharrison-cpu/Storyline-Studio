"""Proof of real asset reuse, native rig animation and independent cast instances.
Run inside Blender: blender -b -t 4 -P tools/build_character_motion_proof.py
"""
from pathlib import Path
import sys, json, math
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));from studio.library_actor import append_asset,pose_actor
lib=ROOT/'assets/character-library';bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
arthur=append_asset(s,lib/'arthur-v1/character.blend',(-.48,0,0));nina=append_asset(s,lib/'nina-v1/character.blend',(.52,.02,0));assert arthur!=nina
for f in (1,12,24):
    s.frame_set(f);pose_actor(arthur,(f-1)/24,'react',jaw=(f%12)/12,frame=f);pose_actor(nina,(f-1)/24,'idle',nod=.25,frame=f)
    bpy.context.view_layer.update()
assert arthur.pose.bones['forearm.L'].rotation_quaternion.angle>0
assert arthur.animation_data and arthur.animation_data.action
assert len([o for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arthur for m in o.modifiers)])==50
s.frame_set(12)
for rig in (arthur,nina):rig.rotation_euler.z=-.12 if rig==arthur else .12
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015));floor=bpy.context.object;m=bpy.data.materials.new('Studio slate');m.diffuse_color=(.14,.19,.22,1);floor.data.materials.append(m)
def point(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for name,pos,w,sz in [('Key',(-3,-4,5),550,4),('Fill',(3,-2,3),260,3),('Rim',(0,4,4),600,3)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=w;d.size=sz;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;point(o,(0,0,1))
d=bpy.data.cameras.new('Proof');d.type='ORTHO';d.ortho_scale=2.8;cam=bpy.data.objects.new('Proof',d);s.collection.objects.link(cam);cam.location=(.8,-7,2.1);point(cam,(0,0,.99));s.camera=cam
world=bpy.data.worlds.new('World');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[1].default_value=.35;s.world=world
s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=False;s.render.resolution_x=700;s.render.resolution_y=600;s.render.resolution_percentage=100;s.render.filepath=str(lib/'rig-pose-proof.png');bpy.ops.render.render(write_still=True)
(lib/'rig-verification.json').write_text(json.dumps({'passed':True,'proof':'rig-pose-proof.png','actual_rigs':[arthur.name,nina.name],'keyframes':[1,12,24],'native_bones':[len(arthur.pose.bones),len(nina.pose.bones)],'meaning':'Appended separate native character collections, rig weights and keyed FK pose verified. Not a finished film; no phoneme alignment.'},indent=2))
