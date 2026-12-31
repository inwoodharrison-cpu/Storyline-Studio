"""Author the self-contained Blender asset, then render three real pose stills."""
from pathlib import Path
import sys, math, bpy, os
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from merv import build_character, apply_pose, material, bevel_box, POSE_NAMES
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
root=build_character(s)
stage=bpy.data.collections.new("MERV_PORTRAIT_STAGE");s.collection.children.link(stage)
def light(name,loc,color,energy,size):
    d=bpy.data.lights.new(name,'AREA');d.color=color;d.energy=energy;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(name,d);stage.objects.link(o);o.location=loc
    o.rotation_euler=(Vector((0,0,1.15))-o.location).to_track_quat('-Z','Y').to_euler()
    return o
# Matte neutral stage: shadow and warm/cool shape separation without cosmetic shine.
floor_mat=bpy.data.materials.new("Studio / warm concrete");floor_mat.use_nodes=True
p=floor_mat.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(.21,.23,.225,1);p.inputs["Roughness"].default_value=.87
floor_mat.diffuse_color=(.21,.23,.225,1)
mesh=bpy.data.meshes.new("Studio floor");mesh.from_pydata([(-18,-18,-.004),(18,-18,-.004),(18,18,-.004),(-18,18,-.004)],[],[(0,1,2,3)]);mesh.update()
o=bpy.data.objects.new("Studio floor",mesh);stage.objects.link(o);mesh.materials.append(floor_mat)
s.world.use_nodes=True;s.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.14,.17,.20,1);s.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.45
light("Soft warm key",(-3,-4,5),(1,.84,.67),650,3.8)
light("Cool balanced fill",(2,-2.8,3.3),(.62,.81,1),280,3.2)
light("Warm separation light",(0.9,2.4,3.5),(1,.74,.47),570,3)
camd=bpy.data.cameras.new("Merv portrait lens");cam=bpy.data.objects.new("Merv portrait camera",camd);stage.objects.link(cam)
cam.location=(.62,-4.75,2.15);target=Vector((0,0,1.12))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
camd.sensor_fit="VERTICAL";camd.sensor_height=32;camd.lens=50;camd.clip_end=100
s.camera=cam
s.render.engine=os.getenv("MERV_RENDER_ENGINE","BLENDER_EEVEE_NEXT")
s.eevee.taa_render_samples=int(os.getenv("MERV_SAMPLES","16"))
s.render.resolution_x=int(os.getenv("MERV_WIDTH","540"));s.render.resolution_y=int(os.getenv("MERV_HEIGHT","960"));s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG";s.render.threads_mode="FIXED";s.render.threads=2;s.render.film_transparent=False
s.view_settings.view_transform="AgX" if s.render.engine!="BLENDER_WORKBENCH" else "Standard"
if s.render.engine!="BLENDER_WORKBENCH":
    s.view_settings.look="AgX - Medium High Contrast";s.view_settings.exposure=-.1
else:
    sh=s.display.shading;sh.light="STUDIO";sh.color_type="MATERIAL";sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type="BOTH";sh.show_specular_highlight=False
s.render.fps=24;s.frame_start=1;s.frame_end=49
frames=[1,25,49]
for frame,pose in zip(frames,POSE_NAMES):
    s.frame_set(frame);apply_pose(root,pose,frame=frame)
    if pose=="pointing":
        cam.location=(.62,-5.12,2.12);target=Vector((.28,0,1.12));cam.data.lens=44
    else:
        cam.location=(.62,-4.75,2.15);target=Vector((0,0,1.12));cam.data.lens=50
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert(data_path="location",frame=frame)
    cam.keyframe_insert(data_path="rotation_euler",frame=frame)
    cam.data.keyframe_insert(data_path="lens",frame=frame)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Merv_lowpoly.blend"),compress=True)
print("MERV_ASSET_SAVED",len(root.children_recursive),flush=True)
for pose,frame in zip(POSE_NAMES,frames):
    s.frame_set(frame)
    s.render.filepath=str(HERE/("Merv-"+pose+".png"))
    bpy.ops.render.render(write_still=True)
    print("MERV_POSE_RENDERED",pose,frame,flush=True)
