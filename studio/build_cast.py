"""Create editable native Blender character assets, with authored demo motion.

Run: blender -b --python studio/build_cast.py -- assets/cast
No external media or provider calls. Each file has its own complete pivot rig.
"""
from pathlib import Path
import sys, math
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_scene import setup, shot, cube, Vector, M
output=Path(sys.argv[sys.argv.index("--")+1]).resolve();output.mkdir(parents=True,exist_ok=True)
for name in ("barry","milo","pip","captain","clerk"):
    # Fresh scene keeps every character's bones/pivots independently editable.
    bpy.ops.wm.read_factory_settings(use_empty=True);M.clear()
    if bpy.context.scene.world is None:bpy.context.scene.world=bpy.data.worlds.new("Studio world")
    scene,actor,head,motion,camera=setup("intro",[],540,960,3,"station","idle",name)
    # Remove set props and keep only the rig, lighting and camera for turntable.
    keep={actor,*actor.children_recursive,camera}
    for obj in list(scene.objects):
        if obj not in keep and obj.type!="LIGHT":bpy.data.objects.remove(obj,do_unlink=True)
    cube("Studio floor",(0,0,-.11),(50,50,.20),(.32,.39,.44),.06)
    scene.render.fps=24;scene.frame_start=1;scene.frame_end=96
    scene.timeline_markers.clear()
    for f,label in [(1,"Idle / anticipation"),(25,"Clap"),(49,"Surprised reaction"),(73,"Walk cycle")]:scene.timeline_markers.new(label,frame=f)
    for f in range(1,97):
        beat=(f-1)//24;t=((f-1)%24)/23;stage=("intro","intro","reaction","intro")[beat];action=("idle","clap","react","walk")[beat]
        shot(scene,actor,head,motion,camera,stage,t,"station",action)
        actor.location.x=0 if beat!=3 else actor.location.x+.8
        camera.location=(.33,-7.6,3.1)
        camera.rotation_euler=(Vector((0,0,1.45))-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.lens=55
        for obj in (actor,head,*[o for o in actor.children_recursive if o.type=="EMPTY" or o.name.startswith(("Pip mouth","Pip lower lip","Eyebrow"))]):
            for prop in ("location","rotation_euler","scale"):obj.keyframe_insert(data_path=prop,frame=f,group="Character motion")
    actor["storyline_character"]=name;actor["rig_type"]="Articulated local pivot hierarchy; editable keyframed transform channels"
    actor["revision"]="0.3.0";scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output/(name+".blend")),compress=True)
    print("CAST_SAVED",name,len(actor.children_recursive),flush=True)
