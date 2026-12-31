"""Merv: an original hand-designed, low-poly city pigeon for Storyline Studio.

Geometry is constructed locally in Blender from authored ring contours,
faceted meshes and articulated object pivots. There are no imported assets,
AI image textures or external scripts. The native asset is independently
appendable through its POLY_MERV collection; it faces -Y, feet at Z=0.
"""
from __future__ import annotations
import bpy, math
from pathlib import Path
from mathutils import Vector

ASSET=Path(__file__).with_name("Merv_lowpoly.blend")
COLLECTION_NAME="POLY_MERV"
PREFIX="Merv."
POSE_NAMES=("neutral","incredulous","pointing")
_PAL={
 "head":"485D6D","headlight":"617783","headmid":"526C75","headshade":"34444E",
 "forehead":"526977","neck":"39696B","cheek":"778A8C","eye":"FFF1D9","pupil":"152833",
 "lid":"566D7C","brow":"263B46","beak":"E6A744","beaklight":"F5BE58","beakdark":"9E5A2F",
 "nostril":"744A36","jacket":"DDA02E","jacketshade":"B9751E","jacketlight":"EAB958",
 "trim":"344A43","zip":"F0EBD6","body":"3A5362","wing":"5D7781","wingtip":"384E59",
 "boot":"AE552D","sole":"392C27","bootlight":"CA783C","metal":"8FBBB0",
 "tail":"385966","crest":"344B5A",
}

def _srgb(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def _rgba(s):return tuple(_srgb(int(s[i:i+2],16)/255) for i in (0,2,4))+(1.,)
def material(key, color=None, roughness=.8):
    name=PREFIX+"mat."+key;m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=_rgba(color or _PAL[key])
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=m.diffuse_color;p.inputs["Roughness"].default_value=roughness
    p.inputs["Specular IOR Level"].default_value=.20
    return m

def _link(name,data,col,parent=None,loc=(0,0,0)):
    ob=bpy.data.objects.new(PREFIX+name,data);col.objects.link(ob);ob.parent=parent;ob.location=loc
    return ob
def pivot(name,c,parent=None,loc=(0,0,0)):
    ob=_link(name,None,c,parent,loc);ob.empty_display_type="PLAIN_AXES";ob.empty_display_size=.08
    ob["merv_control"]=name
    return ob
def mesh(name,c,parent,verts,faces,mats,location=(0,0,0),indices=None):
    d=bpy.data.meshes.new(PREFIX+name+".mesh");d.from_pydata(verts,[],faces);d.update()
    ob=_link(name,d,c,parent,location)
    for m in mats:d.materials.append(material(m))
    for i,p in enumerate(d.polygons):
        p.use_smooth=False
        if indices:p.material_index=indices[i%len(indices)]%len(mats)
    return ob

def loft(name,c,parent,levels,matkeys,sides=8,location=(0,0,0),phase=math.pi/8):
    """A deliberate angular contour: (z, x-radius, y-radius, x-offset,y-offset).
    Quads keep broad readable planes; endcaps are simple ngon polygons.
    """
    vs=[]
    for z,rx,ry,dx,dy in levels:
        for i in range(sides):
            a=phase+i*2*math.pi/sides;vs.append((dx+rx*math.cos(a),dy+ry*math.sin(a),z))
    fs=[tuple(reversed(range(sides)))];labels=[0]
    for level in range(len(levels)-1):
        for i in range(sides):
            a=level*sides+i;b=level*sides+(i+1)%sides
            fs.append((a,b,b+sides,a+sides));labels.append((i+level//3)%len(matkeys))
    fs.append(tuple((len(levels)-1)*sides+i for i in range(sides)));labels.append(0)
    return mesh(name,c,parent,vs,fs,matkeys,location,labels)

def bevel_box(name,c,parent,location,dims,matkey,bevel=.03):
    x,y,z=(d/2 for d in dims)
    vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    fs=[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
    ob=mesh(name,c,parent,vs,fs,[matkey],location)
    if bevel:
        m=ob.modifiers.new("Single bevel, low poly","BEVEL");m.width=bevel;m.segments=1
        m.affect="EDGES"
    return ob

def _poly_slab(name,c,parent,outline,depth,matkey,location=(0,0,0)):
    """Extruded authored XY? outline uses local x/z, front faces point -Y."""
    n=len(outline);v=[(x,-depth/2,z) for x,z in outline]+[(x,depth/2,z) for x,z in outline]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,c,parent,v,f,[matkey],location)

def _ellipse_cap(name,c,parent,rx,rz,depth,matkeys,location=(0,0,0),sides=10):
    # Three-depth broad front-facing, flat-faceted eye/cheek disk. No UV sphere.
    v=[];rings=((.72,depth*.5),(1.,0),(.72,-depth*.68))
    for scale,y in rings:
        for i in range(sides):
            a=i*math.tau/sides;v.append((rx*scale*math.cos(a),y,rz*scale*math.sin(a)))
    f=[tuple(reversed(range(sides)))];labels=[0]
    for k in range(2):
        for i in range(sides):
            a=k*sides+i;b=k*sides+(i+1)%sides
            f.append((a,b,b+sides,a+sides));labels.append((k+i%3)%len(matkeys))
    f.append(tuple(range(2*sides,3*sides)));labels.append(0)
    return mesh(name,c,parent,v,f,matkeys,location,labels)

def _toe(name,c,parent,side):
    root=pivot("ankle."+side,c,parent,((-1 if side=="R" else 1)*.205,0,.19))
    # Really shaped wedge boot: pronounced lower sole, flattened chunky toe.
    outline=[(-.16,-.25),(.13,-.25),(.19,-.15),(.18,.12),(.10,.19),(-.10,.19),(-.17,.10),(-.19,-.11)]
    n=len(outline);v=[]
    for z,scale,dy in ((-.19,.98,0),(-.108,1.04,0),(.03,.92,-.013),(.13,.68,.04)):
        v.extend((x*scale,y*scale+dy,z) for x,y in outline)
    fs=[tuple(reversed(range(n)))];labs=[0]
    for k in range(3):
        for i in range(n):
            a=k*n+i;b=k*n+(i+1)%n;fs.append((a,b,b+n,a+n));labs.append(0 if k==0 else 1 if k==1 else 2)
    fs.append(tuple(3*n+i for i in range(n)));labs.append(2)
    mesh("boot."+side,c,root,v,fs,["sole","boot","bootlight"],indices=labs)
    for i in (-1,1):
        bevel_box("boot-lace."+side+"."+str(i),c,root,(0,-.081-i*.045,.085),(.175,.026,.025),"zip",.004)
    return root

def _wing(name,c,torso,sign):
    s="L" if sign==1 else "R"
    shoulder=pivot("shoulder."+s,c,torso,(sign*.41,0,.49))
    # Jacket sleeve, tapered angular fabric folds.
    loft("sleeve."+s,c,shoulder,[(-.28,.138,.14,0,0),(-.20,.177,.16,0,0),(.045,.17,.16,0,0),(.105,.12,.12,0,0)],
         ["jacket","jacketshade","jacketlight"],sides=7,phase=0)
    elbow=pivot("elbow."+s,c,shoulder,(0,0,-.22))
    loft("wing.forearm."+s,c,elbow,[(-.31,.064,.086,0,-.025),(-.20,.134,.115,0,-.015),(-.03,.118,.12,0,0),(.035,.124,.10,0,0)],
         ["wing","headmid","wingtip"],sides=6,phase=math.pi/6)
    hand=pivot("wingtip."+s,c,elbow,(0,-.02,-.23))
    # Three layered broad, asymmetrical primaries. Each is faceted not a finger.
    for i in range(3):
        x=-.066+i*.064;L=(.25,.31,.20)[i]
        outline=[(-.055,0),(.05,.015),(.06,-L*.72),(.018,-L),(-.035,-L*.76)]
        _poly_slab("primary."+s+"."+str(i),c,hand,outline,.063,"wingtip",(x,-.042+i*.019,-.045))
    return shoulder,elbow,hand

def _beak(c,head):
    # A broad trapezoid base at the face, long taper and an angular overbite.
    v=[(-.16,-.31,.205),(.16,-.31,.205),(-.105,-.285,.315),(.105,-.285,.315),
       (-.08,-.55,.23),(.08,-.55,.23),(0,-.66,.18),(0,-.48,.275)]
    f=[(0,1,3,2),(0,2,7,4),(1,5,7,3),(2,3,7),(4,7,5,6),(0,4,6,5,1)]
    mesh("beak.upper",c,head,v,f,["beak","beaklight","beakdark"],indices=[0,0,1,1,1,2])
    jaw=pivot("jaw",c,head,(0,-.29,.183))
    v=[(-.145,-.03,0),(.145,-.03,0),(-.105,-.10,-.073),(.105,-.10,-.073),(0,-.34,-.012),(0,-.27,-.069)]
    f=[(0,1,4),(0,2,3,1),(0,4,5,2),(1,3,5,4),(2,5,3)]
    mesh("beak.lower",c,jaw,v,f,["beak","beakdark","beaklight"],indices=[2,1,0,0,1])
    for sign in (-1,1):
        nostril=_ellipse_cap("nostril."+str(sign),c,head,.027,.013,.006,["nostril"],(sign*.095,-.425,.277),8)
        nostril.rotation_euler.x=.23
    return jaw

def _eye(side,sign,c,head):
    root=pivot("eye."+side,c,head,(sign*.22,-.273,.385))
    # Distinct outer eye plane/light under-eye cheek patch.
    _ellipse_cap("eyepatch."+side,c,root,.176,.174,.095,["cheek","headlight"],(0,-.024,-.025),10)
    _ellipse_cap("eyewhite."+side,c,root,.133,.142,.083,["eye"],(0,-.065,0),12)
    pupil=pivot("pupil."+side,c,root,(0,-.124,-.012))
    _ellipse_cap("pupil.dark."+side,c,pupil,.061,.079,.032,["pupil"],(0,-.007,0),10)
    _ellipse_cap("pupil.speck."+side,c,pupil,.015,.021,.010,["eye"],(-.018,-.033,.024),6)
    # Upper eyelid trapez takes the prim and creates deadpan squint. Control
    # is moving/rotating an opaque eyelid in front of actual eye geometry.
    lid=pivot("lid."+side,c,root,(0,-.147,.080))
    _poly_slab("eyelid."+side,c,lid,[(-.133,.01),(-.103,.091),(.095,.10),(.139,.023),(.127,-.010),(-.125,-.020)],.030,"lid")
    brow=pivot("brow."+side,c,root,(0,-.155,.167))
    _poly_slab("brow.shape."+side,c,brow,[(-.134,-.015),(-.102,.029),(.10,.022),(.135,-.009),(.104,-.023),(-.10,-.021)],.037,"brow")
    return root,pupil,lid,brow

def build_character(scene=None,location=(0,0,0),heading=0.0,scale=1.0):
    scene=scene or bpy.context.scene
    col=bpy.data.collections.new(COLLECTION_NAME);scene.collection.children.link(col)
    col["storyline_character_id"]="merv";col["original_character"]=True
    root=pivot("root",col,None,location);root.rotation_euler.z=heading;root.scale=(scale,)*3
    root["character_id"]="merv";root["height_m"]=2.12;root["forward"]="-Y";root["original_geometry"]=True
    torso=pivot("torso",col,root,(0,0,.70))
    for s,sign in (("L",1),("R",-1)):
        leg=pivot("leg."+s,col,root,(sign*.199,0,.68))
        loft("shins."+s,col,leg,[(-.49,.102,.112,0,.025),(-.35,.092,.095,0,.01),(-.17,.115,.103,0,.015),(.03,.133,.124,0,.01)],["body","wingtip"],sides=6)
        _toe("boot",col,root,s)
    # Purposefully chunky work jacket, convex chest and slight beer-belly silhouette.
    loft("jacket",col,torso,[(-.19,.32,.245,0,.03),(-.08,.445,.315,0,.015),(.25,.46,.338,0,-.018),(.44,.435,.30,0,.02),(.61,.31,.23,0,.015),(.70,.23,.19,0,.015)],["jacket","jacketlight","jacket","jacketshade"],sides=10,phase=math.pi/10)
    loft("hem",col,torso,[(-.19,.33,.25,0,.025),(-.118,.36,.28,0,.025)],["trim"],sides=10,phase=math.pi/10)
    # High turned T-shirt/coat collar, chest facing -Y.
    loft("feather.neck",col,torso,[(.58,.224,.19,0,.02),(.78,.234,.205,0,.018),(.86,.192,.18,0,.015)],["neck","headmid","head"],sides=8)
    loft("collar",col,torso,[(.575,.34,.225,0,.026),(.655,.30,.235,0,.017),(.71,.27,.215,0,.007)],["trim","body"],sides=8)
    # Contrasting zipper placket, collar notch, two diagonal workwear pockets.
    bevel_box("zipper.tape",col,torso,(0,-.326,.23),(.038,.025,.60),"trim",.003)
    for i in range(11):
        bevel_box("zipper.tooth."+str(i),col,torso,(0,-.344,-.01+i*.052),(.024,.012,.018),"zip",.0015)
    bevel_box("zipper.pull",col,torso,(.001,-.363,.43),(.044,.024,.087),"metal",.005)
    for s,sign in (("L",1),("R",-1)):
        pocket=bevel_box("pocket."+s,col,torso,(sign*.265,-.293,.13),(.164,.032,.144),"jacketshade",.023)
        pocket.rotation_euler.y=.31*sign
        welt=bevel_box("pocket.welt."+s,col,torso,(sign*.264,-.313,.21),(.18,.025,.035),"trim",.006)
        welt.rotation_euler.y=.31*sign
    # Plain original geometric triangular safety patch, no wordmark.
    _poly_slab("safety.patch",col,torso,[(-.045,-.027),(.046,-.027),(.0,.05)],.018,"zip",(.224,-.293,.42))
    for side in (-1,1):_wing("wing",col,torso,side)
    tail=pivot("tail",col,torso,(0,.29,-.045))
    for i in range(3):
        feather=loft("tail.feather."+str(i),col,tail,[(-.24,.067,.055,0,.30),(-.11,.09,.06,0,.22),(.06,.086,.06,0,0)],["tail","headshade"],6,(.12*(i-1),0,0))
        feather.rotation_euler.y=(i-1)*.12
    head=pivot("head",col,torso,(0,.012,.77))
    # Chunky pigeon head, engineered contour with broad mostly planar cheek
    # surfaces and a skewed angular crown, never a smoothed sphere.
    loft("head.facets",col,head,[(-.09,.255,.21,0,.045),(.05,.342,.272,0,.03),(.25,.455,.326,0,.026),(.48,.422,.313,0,.032),(.62,.31,.244,-.02,.054),(.685,.19,.18,-.05,.052)],
        ["head","headmid","headlight","headshade","head"],sides=10,phase=math.pi/10)
    # Swept three feather crest makes a recognizable asymmetrical silhouette.
    for i,(x,h,tilt) in enumerate(((-.155,.17,-.32),(-.055,.205,-.25),(.048,.13,-.22))):
        crest=mesh("crest."+str(i),col,head,[(-.08,-.065,0),(.08,-.065,0),(.085,.083,0),(-.08,.083,0),
          (-.027,-.011,h),(-.071,.08,h*.68)],[(0,3,2,1),(0,1,4),(1,2,4),(2,3,5,4),(3,0,4,5)],["crest","headshade","headmid"],(x,.052,.61),[0,1,2,0,1])
        crest.rotation_euler.y=tilt
    # Feather cheek wedges at head sides, accented sculptural color blocks.
    for s,sign in (("L",1),("R",-1)):
        ob=_poly_slab("cheek.feathers."+s,col,head,[(-.075,.05),(.09,.08),(.109,-.045),(.04,-.107),(-.075,-.077)],.036,"headlight",(sign*.255,-.246,.13))
        ob.rotation_euler.z=sign*.36
        _eye(s,sign,col,head)
    _beak(col,head)
    apply_pose(root,"neutral")
    return root

def controls(root):
    out={o.get("merv_control"):o for o in [root,*root.children_recursive] if o.get("merv_control")}
    # Checks catch broken append or unexpected asset rather than silent fallback.
    names=("root","torso","head","jaw","eye.L","eye.R","pupil.L","pupil.R","lid.L","lid.R","brow.L","brow.R","shoulder.L","shoulder.R","elbow.L","elbow.R","wingtip.L","wingtip.R","tail")
    if any(n not in out for n in names):raise ValueError("Merv native hierarchy is incomplete")
    return out

# Degrees, intentional asymmetry, slight eyebrow placement and pupil direction.
# Pose tuples: torsoXYZ, headXYZ, left shoulderXYZ, right shoulderXYZ, left/right elbow,
# jaw open degrees, left/right eyelid z offsets, brow rotations, gaze x.
_POSES={
 "neutral":((0,0,0),(0,-3,-4),(5,-11,-7),(3,13,8),(-8,5),2,(-.035,-.034),(7,-6),.010),
 "incredulous":((0,3,-4),(-7,-13,9),(18,-32,-8),(5,25,16),(-33,-14),18,(-.004,-.042),(-11,-13),.028),
 "pointing":((0,-6,8),(-2,8,-12),(12,-92,-8),(-8,25,9),(-6,-37),10,(-.006,-.022),(-12,8),-.032),
}
def apply_pose(root,pose,frame=None):
    """Select artistic pose. Keys all genuine transforms when frame is supplied.
    Scene placement is not changed. Expressions are not lip-sync.
    """
    if pose not in _POSES:raise ValueError(f"Unknown Merv pose: {pose}")
    return _apply_values(root,_POSES[pose],frame=frame)

def _apply_values(root,values,frame=None):
    c=controls(root)
    torso,head,sl,sr,elbow,jaw,lids,brows,gaze=values
    deg=math.radians
    def r(k,xyz):c[k].rotation_euler=tuple(deg(v) for v in xyz)
    r("torso",torso);r("head",head);r("shoulder.L",sl);r("shoulder.R",sr)
    r("elbow.L",(elbow[0],-7,-5));r("elbow.R",(elbow[1],5,6))
    r("wingtip.L",(5,0,0));r("wingtip.R",(-3,0,0))
    r("jaw",(jaw,0,0));r("tail",(0,3-min(1.,max(0.,(jaw-2)/8))*12,0))
    for i,s in enumerate(("L","R")):
        c["lid."+s].location.z=.080+lids[i]
        c["brow."+s].location.z=.167+(.02*min(1.,max(0.,(jaw-2)/8)) if s=="L" else 0)
        r("brow."+s,(0,brows[i],0))
        c["pupil."+s].location.x=gaze
        c["pupil."+s].location.z=-.012+(.016*min(1.,max(0.,(jaw-10)/8)) if s=="L" else 0)
    if frame is not None:
        for name,o in c.items():
            if name!="root":o.keyframe_insert(data_path="rotation_euler",frame=frame)
            if name.startswith(("lid.","brow.","pupil.")):o.keyframe_insert(data_path="location",frame=frame)
    bpy.context.view_layer.update()
    return root

def blend_pose(root,start,end,amount,frame=None):
    """Interpolate actual articulated transforms for continuous native motion."""
    if start not in _POSES or end not in _POSES:raise ValueError("Unknown Merv acting pose")
    q=min(1.,max(0.,float(amount)))
    def lerp(a,b):return tuple(lerp(x,y) for x,y in zip(a,b)) if isinstance(a,tuple) else a+(b-a)*q
    return _apply_values(root,lerp(_POSES[start],_POSES[end]),frame=frame)

def append_character(scene,asset_path=ASSET,location=(0,0,0),heading=0.0,scale=1.0,keep_preview_keys=False):
    """Append only the character collection, not the portrait lights/set."""
    asset_path=Path(asset_path)
    if not asset_path.is_file():raise FileNotFoundError(asset_path)
    with bpy.data.libraries.load(str(asset_path),link=False) as (src,dst):
        if COLLECTION_NAME not in src.collections:raise ValueError("Merv collection missing")
        dst.collections=[COLLECTION_NAME]
    col=dst.collections[0];scene.collection.children.link(col)
    roots=[o for o in col.all_objects if o.get("merv_control")=="root"]
    if len(roots)!=1:raise ValueError("Expected one Merv hierarchy root")
    root=roots[0];root.location=location;root.rotation_euler.z=heading;root.scale=(scale,)*3
    controls(root)
    if not keep_preview_keys:
        # The distributed blend contains three proof-pose actions. Independent
        # episodes direct their own pose keys; don't silently replay proof poses.
        for o in [root,*root.children_recursive]:
            if o.animation_data:o.animation_data_clear()
        apply_pose(root,"neutral")
    return root
