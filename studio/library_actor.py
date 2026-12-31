"""Native Storyline cast loader and FK acting controls. Runs inside Blender.
Only caller-validated version-pinned files may be passed to this module.
Speech parameter is a jaw envelope, not a phoneme/viseme model.
"""
from pathlib import Path
import bpy, math
from mathutils import Vector, Quaternion

STYLE_ID='storyline-facet-01'


def append_asset(scene,path,location=(0,0,0),scale=1.0):
    path=Path(path).resolve()
    if not path.is_file() or path.suffix.lower()!='.blend':raise ValueError('Native character asset absent.')
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        if 'SL_Character' not in src.collections:raise ValueError('Character collection contract missing.')
        dst.collections=['SL_Character']
    coll=dst.collections[0];scene.collection.children.link(coll)
    rigs=[o for o in coll.all_objects if o.type=='ARMATURE' and o.get('storyline_style')==STYLE_ID]
    if len(rigs)!=1:
        scene.collection.children.unlink(coll);raise ValueError('Character skeleton contract mismatch.')
    rig=rigs[0];rig.location=location;rig.scale=(scale,)*3
    return rig


def pose_actor(actor,phase=0.,action='idle',speech=0.,*,jaw=None,gesture=0.,nod=0.,frame=None,record_keys=False):
    rig=actor;phase=float(phase);t=math.tau*phase
    speech=max(0,min(1,float(speech if jaw is None else jaw)));sway=math.sin(t);secondary=math.sin(t+.7)
    rotations={'spine':(0,0,1.4*sway),'chest':(0,0,2.5*secondary),'head':(1.5*secondary+float(nod)*8,1.5*sway,1.3*sway),'jaw':(18*speech,0,0)}
    if action=='walk':
        for name,side in [('L',1),('R',-1)]:
            rotations['thigh.'+name]=(side*23*sway,0,0);rotations['shin.'+name]=(max(0,-side*sway)*30,0,0);rotations['foot.'+name]=(-side*9*sway,0,0);rotations['upper_arm.'+name]=(-side*16*sway,0,0)
    elif action in ('react','shrug','point','explain','sulk','scan','weigh','label','conveyor'):
        g=max(0.,min(1.,float(gesture)));a=.35+.65*g
        rotations.update({'upper_arm.L':(-17*a,0,24*a),'forearm.L':(-38*a,0,0),'upper_arm.R':(-10*a,0,-15*a),'forearm.R':(-18*a,0,0),'head':(-4*a+float(nod)*8,6*a,3*a)})
        if action in ('scan','weigh','label','conveyor'):rotations.update({'upper_arm.L':(-33*a,0,14*a),'forearm.L':(-42*a,0,0)})
        if action=='sulk':rotations.update({'head':(11*a,0,0),'chest':(5*a,0,0)})
    for b in rig.pose.bones:
        deg=rotations.get(b.name,(0,0,0));basis=b.bone.matrix_local.to_quaternion();world=Quaternion((0,0,1),math.radians(deg[2]))@Quaternion((0,1,0),math.radians(deg[1]))@Quaternion((1,0,0),math.radians(deg[0]));b.rotation_mode='QUATERNION';b.rotation_quaternion=basis.inverted()@world@basis
        if frame is not None or record_keys:b.keyframe_insert('rotation_quaternion',frame=frame if frame is not None else bpy.context.scene.frame_current)
    return actor
