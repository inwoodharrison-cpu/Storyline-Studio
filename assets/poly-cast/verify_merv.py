"""Blender-side genuine mesh + articulated and append proof. No render."""
from pathlib import Path
import sys, bpy, math, json
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from merv import append_character,controls,apply_pose,blend_pose
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
root=append_character(s,HERE/"Merv_lowpoly.blend")
c=controls(root)
meshes=[o for o in root.children_recursive if o.type=="MESH"]
assert len(meshes)>50
assert all(not p.use_smooth for o in meshes for p in o.data.polygons)
assert all(not o.animation_data for o in [root,*root.children_recursive]),"Preview keys not cleared"
external=[i for i in bpy.data.images if i.source in ("FILE","MOVIE","SEQUENCE","TILED")]
assert not external,"Unexpected external image texture"
report={"mesh_parts":len(meshes),"verts":sum(len(o.data.vertices) for o in meshes),"polygons":sum(len(o.data.polygons) for o in meshes),"control_count":len(c),"all_flat_faceted":True,"external_images":len(external),"poses":{}}
for pose in ("neutral","incredulous","pointing"):
    apply_pose(root,pose);bpy.context.view_layer.update()
    coords={k:tuple(round(x,5) for x in c[k].matrix_world.translation) for k in ("elbow.L","elbow.R","wingtip.L","wingtip.R","head","jaw","ankle.L","ankle.R")}
    report["poses"][pose]={"world_pivots":coords,"jaw_x":round(c["jaw"].rotation_euler.x,4),"head_deg":tuple(round(math.degrees(q),2) for q in c["head"].rotation_euler)}
    assert all(abs(c["ankle."+k].matrix_world.translation.z-.19)<1e-5 for k in ("L","R"))
assert report["poses"]["neutral"]["jaw_x"]!=report["poses"]["incredulous"]["jaw_x"]
assert Vector(report["poses"]["pointing"]["world_pivots"]["wingtip.L"]).x>Vector(report["poses"]["neutral"]["world_pivots"]["wingtip.L"]).x+.2
apply_pose(root,"neutral");p0=c["wingtip.L"].matrix_world.translation.copy()
apply_pose(root,"pointing");p1=c["wingtip.L"].matrix_world.translation.copy()
blend_pose(root,"neutral","pointing",.5);pm=c["wingtip.L"].matrix_world.translation.copy()
assert (pm-p0).length>.05 and (p1-pm).length>.05
report["blend_midpoint_distinct"]=True
# Check actual proof animation exists when explicitly requested.
root2=append_character(s,HERE/"Merv_lowpoly.blend",location=(4,0,0),keep_preview_keys=True)
c2=controls(root2)
assert c2["jaw"].animation_data and c2["head"].animation_data
s.frame_set(1);jaw0=c2["jaw"].rotation_euler.x
s.frame_set(25);jaw1=c2["jaw"].rotation_euler.x
assert abs(jaw1-jaw0)>.2
report["native_preview_keys_verified"]=True
(HERE/"verification.json").write_text(json.dumps(report,indent=2))
print("MERV VERIFIED",report["mesh_parts"],report["verts"],report["polygons"],report["control_count"],"poses+blend+preview keys")
