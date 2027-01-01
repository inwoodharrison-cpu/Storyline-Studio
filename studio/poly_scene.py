"""Reconstructed opt-in local Merv scene renderer: authored angular sets."""
from __future__ import annotations
import json,math,os,sys,time
from pathlib import Path
import bpy
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/"assets/poly-cast"))
from poly_timing import validate_scene,validate_performance
import things
from poly_graphics_manifest import validate_graphics_report
import merv
ENGINE={"EEVEE":"BLENDER_EEVEE_NEXT","CYCLES":"CYCLES","WORKBENCH":"BLENDER_WORKBENCH"}
PALETTE={"cream":"F6E7C4","tile":"E4D3AE","teal":"1E93A8","teal_dark":"146074","steel":"8FA9B8","dark":"222C38","gold":"FFC61A","orange":"F5761F","olive":"5FAE4E","paper":"FFF4DA","red":"DE2F22","window":"8FD6F0","mint":"55D8AC","black":"1B2026","wood":"C8873F","asphalt":"4D5B68","concrete":"BCC2B8","blue":"2F7FD1","white":"F4F1E4","storm":"5F7188","leaf":"3F9A45","amber":"E8791F","navy":"22407A"}
def srgb(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def material(key):
    name="PolySet."+key;m=bpy.data.materials.get(name)
    if m:return m
    h=PALETTE[key];rgb=tuple(srgb(int(h[i:i+2],16)/255) for i in (0,2,4));m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(*rgb,1);p.inputs["Roughness"].default_value=.82 if key not in ("steel","window","mint") else .46;p.inputs["Specular IOR Level"].default_value=.23
    return m
def obj(name,data,col,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new("Poly."+name,data);col.objects.link(o);o.parent=parent;o.location=loc;return o
def empty(name,col,parent=None,loc=(0,0,0)):return obj(name,None,col,parent,loc)
def mesh(name,col,parent,v,f,mat,loc=(0,0,0)):
    d=bpy.data.meshes.new("Poly."+name);d.from_pydata(v,[],f);d.update();o=obj(name,d,col,parent,loc);d.materials.append(material(mat));return o
def dome(name,col,parent,loc,radius,height,mat,n=32,rows=9):
    """A smooth half sphere, for things that must read as round."""
    v=[(radius*math.cos(k/rows*math.pi/2)*math.cos(i*math.tau/n),radius*math.cos(k/rows*math.pi/2)*math.sin(i*math.tau/n),height*math.sin(k/rows*math.pi/2)) for k in range(rows) for i in range(n)]
    v.append((0,0,height));top=len(v)-1
    f=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(rows-1) for i in range(n)]
    f+=[((rows-1)*n+i,(rows-1)*n+(i+1)%n,top) for i in range(n)]
    o=mesh(name,col,parent,v,f,mat,loc);o.data.polygons.foreach_set("use_smooth",[True]*len(o.data.polygons));return o
def box(name,col,parent,loc,dims,mat,bevel=.025):
    x,y,z=(q/2 for q in dims);v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    o=mesh(name,col,parent,v,[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],mat,loc)
    if bevel:b=o.modifiers.new("Low-poly edge cut","BEVEL");b.width=min(bevel,min(dims)*.24);b.segments=1
    return o
def cylinder(name,col,parent,loc,radius,depth,mat,n=10,rotation=(0,0,0),radius_top=None):
    rt=radius if radius_top is None else radius_top
    v=[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z) for z,r in ((-depth/2,radius),(depth/2,rt)) for i in range(n)]
    f=[tuple(reversed(range(n))),tuple(n+i for i in range(n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,col,parent,v,f,mat,loc);o.rotation_euler=rotation;return o
def rod(name,col,parent,a,b,r,mat):
    a,b=Vector(a),Vector(b);d=b-a;o=cylinder(name,col,parent,(a+b)/2,r,d.length,mat,8);o.rotation_euler=d.to_track_quat("Z","Y").to_euler();return o
def ico(name,col,parent,loc,dims,mat):
    phi=(1+math.sqrt(5))/2
    v=[(-1,phi,0),(1,phi,0),(-1,-phi,0),(1,-phi,0),(0,-1,phi),(0,1,phi),(0,-1,-phi),(0,1,-phi),(phi,0,-1),(phi,0,1),(-phi,0,-1),(-phi,0,1)]
    f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    r=math.sqrt(1+phi*phi);return mesh(name,col,parent,[tuple(q/r*d for q,d in zip(p,dims)) for p in v],f,mat,loc)
def text(name,col,parent,body,loc,size,color="dark"):
    d=bpy.data.curves.new("Poly."+name,"FONT");d.body=body;d.align_x="CENTER";d.align_y="CENTER";d.size=size;d.extrude=max(.018,size*.16);d.bevel_depth=size*.022;d.bevel_resolution=2;o=obj(name,d,col,parent,loc);o.rotation_euler.x=math.pi/2;d.materials.append(material(color));return o
def area(col,name,loc,target,energy,size,color):
    d=bpy.data.lights.new("Poly."+name,"AREA");d.energy=energy;d.shape="DISK";d.size=size;d.color=color
    o=obj(name,d,col,None,loc);o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler();return o
def camera(col):
    d=bpy.data.cameras.new("Poly camera");d.sensor_fit="VERTICAL";d.sensor_height=32;return obj("camera",d,col)
def set_room(scene,col,kind):
    outdoor=kind in ("street","parking")
    box("floor",col,None,(0,0,-.1),(24,24,.2),"asphalt" if outdoor else "concrete" if kind=="portrait" else "tile",0)
    if kind=="portrait":box("matte wall",col,None,(0,4,4),(20,.25,8),"teal_dark",0)
    elif kind=="shop":
        for ix in range(-4,5):
            for iy in range(-3,5):box("floor tile",col,None,(ix*.65,iy*.65,.003),(.637,.637,.014),"cream" if (ix+iy)%2 else "tile",0)
        box("store wall",col,None,(0,2.9,2.3),(12,.25,4.6),"cream");box("stripe",col,None,(0,2.74,2.64),(12,.13,.6),"teal_dark")
        text("shop sign",col,None,"SELF SERVICE",(0,2.64,2.7),.17,"paper")
        for n,x in enumerate((-2.35,-.78,.78,2.35)):
            box("shelf backing",col,None,(x,2.15,.95),(1.42,.56,1.9),"teal")
            for j,z in enumerate((.29,.84,1.39)):
                box("shelf",col,None,(x,1.88,z),(1.39,.61,.066),"paper")
                for q in range(4):
                    colr=("gold","orange","olive","blue")[(q+j+n)%4];box("stock",col,None,(x-.48+q*.32,1.87,z+.19),(.245,.27,.29),colr)
                    box("label",col,None,(x-.48+q*.32,1.727,z+.2),(.15,.012,.11),"paper",.002)
    elif kind=="kitchen":
        box("kitchen wall",col,None,(0,3.,2.4),(14,.27,4.8),"cream")
        for x in (-2.4,-.8,.8,2.4):
            box("cabinet",col,None,(x,2.15,.54),(1.53,.72,1.08),"teal")
            box("handle",col,None,(x+.47,1.70,.73),(.31,.07,.055),"steel")
        box("worktop",col,None,(0,2.1,1.13),(6.4,.92,.14),"wood")
        box("window",col,None,(0,2.8,2.3),(2.1,.15,1.4),"window")
        box("window mullion",col,None,(0,2.69,2.3),(.08,.08,1.4),"paper")
    elif outdoor:
        box("raised pavement",col,None,(0,2.41,.06),(13,2.1,.16),"concrete")
        box("store exterior",col,None,(0,3.8,1.75),(12,.5,3.5),"cream")
        box("facade sign",col,None,(0,3.49,2.72),(5,.18,.49),"teal_dark");text("market sign",col,None,"CORNER MARKET",(0,3.35,2.72),.31,"paper")
        for x in (-3.7,-1.8,1.8,3.7):
            box("window",col,None,(x,3.47,1.59),(1.54,.08,1.63),"blue");box("mullion",col,None,(x,3.41,1.59),(.08,.08,1.65),"cream")
        box("doors",col,None,(0,3.41,1.18),(1.32,.11,2.12),"teal")
        for x in (-4.5,-2.25,0,2.25,4.5):box("parking line",col,None,(x,-.24,.005),(.07,4.2,.013),"cream",0)
        for x in (-5,5):cylinder("street tree trunk",col,None,(x,2.8,.72),.1,1.4,"wood",7);ico("angular canopy",col,None,(x,2.8,1.72),(.85,.70,.91),"leaf")
    elif kind=="station":
        box("station wall",col,None,(0,3.12,2.5),(14,.23,5),"teal_dark")
        for x in (-2.2,2.2):box("window",col,None,(x,2.8,2.22),(1.72,.04,1.51),"window")
        box("info board",col,None,(0,2.72,2.61),(1.82,.22,.57),"cream");text("info",col,None,"WAIT HERE",(0,2.58,2.61),.2)
        box("bench",col,None,(-2,1.8,.4),(2.2,.65,.12),"wood")
        for x in (-2.7,-1.3):box("bench leg",col,None,(x,1.8,.2),(.11,.38,.4),"steel")
    else:raise ValueError("Unregistered stage")
def make_prop(name,c):
    r=empty("hero."+name,c);large=False;rest=0.
    def B(n,p,d,m,bevel=.025):return box(n,c,r,p,d,m,bevel)
    def I(n,p,d,m):return ico(n,c,r,p,d,m)
    def R(n,a,b,q,m):return rod(n,c,r,a,b,q,m)
    def C(n,p,q,d,m,nv=10,rot=(0,0,0),top=None):return cylinder(n,c,r,p,q,d,m,nv,rot,top)
    if name in things.NEW:rest=things.build(name,sys.modules[__name__],c,r);large=name in things.LARGE
    elif name=="checkout":
        large=True;B("checkout base",(0,0,.55),(1.22,.78,1.1),"teal",.05);B("counter",(0,0,1.1),(1.51,.91,.115),"steel");B("belt",(-.34,0,1.18),(.65,.62,.055),"dark")
        B("scanner",(.31,-.11,1.18),(.48,.51,.04),"dark");B("scan line",(.31,-.11,1.205),(.32,.016,.011),"red",0)
        B("screen stand",(.35,.27,1.49),(.12,.12,.64),"steel");B("screen",(.35,.24,1.78),(.66,.15,.46),"dark");B("display",(.35,.15,1.78),(.57,.04,.36),"mint")
        text("checkout title",c,r,"UNEXPECTED",(.35,.121,1.85),.083);text("checkout line",c,r,"ITEM",(.35,.12,1.72),.13)
    elif name=="banana":
        import people
        pts=[(-.31,0,.06),(-.17,0,-.035),(0,0,-.08),(.19,0,-.025),(.29,0,.1)];thick=(.035,.075,.092,.078,.038)
        people._sculpt("banana",c,r,(0,0,0),[(pts[k],pts[k+1],thick[k],thick[k+1]) for k in range(4)],"ffcf1f",.38,voxel=.008,keep=.35)
        people._sculpt("stem",c,r,(0,0,0),[(pts[-1],(.33,0,.165),.03,.022)],"6b4a1e",.6,voxel=.004,keep=.5);rest=.17
    elif name=="lemon":
        import people
        people._sculpt("lemon",c,r,(0,0,.21),[((-.09,0,0),(.09,0,0),.2,.2),((-.3,0,0),(-.2,0,0),.035,.1),((.2,0,0),(.3,0,0),.1,.035)],"ffd21f",.42,voxel=.01,keep=.3)
        I("leaf",(.13,.01,.43),(.12,.04,.07),"leaf")
    elif name=="onion":
        import people
        people._sculpt("onion",c,r,(0,0,.24),[((0,0,-.02),(0,0,.01),.23,.23),((0,0,.08),(0,0,.27),.16,.03)],"d9822b",.3,voxel=.01,keep=.3)
        C("stem",(0,0,.53),.03,.09,"wood",12)
    elif name in ("trolley","basket"):
        large=name=="trolley";w=.76 if large else .57;d=.56 if large else .47;z=.52 if large else .1;zt=1.03 if large else .48
        B("basket floor",(0,0,z),(w,d,.045),"steel")
        for x in (-w/2,w/2):
            for q in range(6):
                y=-d/2+d*q/5;R("basket wire",(x,y,z),(x*1.12,y*1.12,zt),.011,"steel")
        for y in (-d/2,d/2):
            for q in range(7):
                x=-w/2+w*q/6;R("basket wire",(x,y,z),(x*1.12,y*1.12,zt),.011,"steel")
        for x in (-w*.56,w*.56):R("rim",(x,-d*.56,zt),(x,d*.56,zt),.027,"teal")
        for y in (-d*.56,d*.56):R("rim",(-w*.56,y,zt),(w*.56,y,zt),.027,"teal")
        if large:
            for x in (-.26,.26):
                for y in (-.18,.18):C("wheel",(x,y,.12),.115,.067,"dark",10,(0,math.pi/2,0));R("support",(x,y,.16),(x,y,.52),.022,"steel")
            R("handle",(-.42,.46,1.2),(.42,.46,1.2),.026,"teal")
    elif name=="vending_machine":
        large=True;B("cabinet",(0,0,.94),(1.05,.76,1.88),"teal");B("display",(-.13,-.4,1.2),(.58,.03,.92),"window")
        for j in range(3):
            for i in range(3):B("snack",(-.32+i*.17,-.423,.91+j*.24),(.13,.016,.16),("gold","red","olive")[(j+i)%3])
        B("delivery",(0,-.407,.26),(.72,.06,.26),"dark")
    elif name=="door":large=True;B("frame",(0,0,1.08),(1.23,.24,2.17),"wood");B("door",(0,-.15,1.04),(1.03,.12,1.97),"teal");I("knob",(.33,-.25,1.04),(.048,.048,.05),"gold")
    elif name in ("cloud","storm_cloud"):
        large=True;rest=1.56
        for x,z,s in ((-.32,.1,.34),(0,.19,.48),(.37,.11,.32),(.05,-.09,.37)):I("cloud",(x,0,z),(s,s*.68,s*.77),"storm" if name=="storm_cloud" else "white")
        if name=="storm_cloud":
            for i in range(5):
                p=C("rain",(-.32+i*.16,-.06,-.35-(i%2)*.15),.028,.19,"window",5,top=0.);p["rain_phase"]=i/5;p["rain_base_z"]=p.location.z
    elif name=="warning_cone":B("base",(0,0,.035),(.43,.43,.07),"dark");C("cone",(0,0,.29),.2,.5,"orange",8,top=.045);C("stripe",(0,0,.31),.132,.085,"paper",8,top=.108)
    elif name=="parcel":B("parcel",(0,0,.32),(.72,.60,.64),"wood");B("tape",(0,0,.649),(.12,.59,.016),"gold");B("shipping label",(.13,-.31,.40),(.25,.021,.17),"paper")
    elif name in ("clipboard","receipt","price_tag"):
        if name=="clipboard":B("board",(0,0,.38),(.46,.085,.76),"wood");B("paper",(0,-.049,.38),(.39,.015,.61),"paper");B("clip",(0,-.069,.70),(.25,.055,.09),"steel")
        elif name=="price_tag":B("price",(0,0,.27),(.47,.075,.31),"paper");text("price",c,r,"£999",(0,-.044,.27),.145)
        else:
            B("receipt",(0,0,.32),(.34,.055,.64),"paper")
            for j in range(6):B("rule",(0,-.032,.52-.073*j),(.24,.012,.012),"dark",0)
    elif name=="bell":C("bell base",(0,0,.045),.27,.09,"dark");dome("bell dome",c,r,(0,0,.09),.24,.21,"gold");C("plunger",(0,0,.35),.045,.105,"steel",8)
    elif name=="clock":
        rest=.36;C("clock",(0,0,0),.33,.16,"paper",12,(math.pi/2,0,0))
        for q in range(12):
            a=q*math.tau/12;tick=B("tick",(.254*math.sin(a),-.09,.254*math.cos(a)),(.022,.016,.044),"dark");tick.rotation_euler.y=a
        R("hour",(0,-.1,0),(-.11,-.1,.115),.023,"red");R("minute",(0,-.105,0),(.18,-.105,.08),.017,"dark")
    elif name=="umbrella":
        large=True;rad=.52;v=[(0,0,1.64)]+[(rad*math.cos(i*math.tau/8),rad*math.sin(i*math.tau/8),1.31) for i in range(8)]
        mesh("canopy",c,r,v,[(0,i+1,(i+1)%8+1) for i in range(8)],"red");R("shaft",(0,0,.01),(0,0,1.6),.018,"steel")
    else:raise ValueError("Unknown authored prop")
    r["large"]=large;r["rest_z"]=rest;return r
def setup(spec,w,h,threads,filmcraft="0",fps=24,graphics="0"):
    validate_scene(spec);validate_performance(spec["performance"],spec["frames"])
    bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;col=bpy.data.collections.new("POLY_STAGE");scene.collection.children.link(col)
    if spec.get("place"):spec=dict(spec,location=spec["place"])  # where this line actually happens
    loc=spec["location"];stage=spec["scene_type"];world=False
    if graphics=="1":
        import worlds
        world=worlds.build(scene,col,loc,spec)
    set_objects=list(col.objects)
    before_dressing=set()
    if not world:set_room(scene,col,loc)
    actor=None
    if spec["character"]!="none":
        if spec["character"] in ("merv","auto") and os.getenv("STORYLINE_CAST","crew")=="crew":
            import people
            actor=people.build(col,"lead",variant=spec.get("lead") or "lead");actor.location=(-.51,-.13,0);actor.scale=(1.12,)*3;actor["production_character_id"]="crew"
        elif spec["character"] in ("merv","auto"):
            actor=merv.append_character(scene,location=(-.51,-.13,0),scale=.85);actor["production_character_id"]="merv"
        else:
            from library_actor import append_asset
            actor=append_asset(scene,ROOT/"assets"/"character-library"/spec["character"]/"character.blend",location=(-.51,-.13,0),scale=.85)
            actor["production_character_id"]=spec["character"]
        if not spec["props"]:actor.location.x=0
    if spec.get("set"):
        import sets
        before_dressing=set(col.objects);sets.dress(scene,col,spec["set"]);set_objects+=[o for o in col.objects if o not in before_dressing]
    import devices
    devices.SCREEN["spec"]=spec
    props=[(p,make_prop(p,col)) for p in spec["props"]]
    for i,(p,o) in enumerate(props):
        x=(.49 if i==0 else .85-.44*(i-1)) if actor else (0 if i==0 else (-.76 if i%2 else .77));y=.18+i*.12;z=float(o["rest_z"])
        if i==0 and actor and p in ("checkout","trolley"):o.scale=(.86,)*3;y=.25
        if i==0 and not o["large"] and p not in ("parcel","warning_cone"):
            box("display stand",col,None,(x,y,.42),(.88,.66,.84),"teal_dark");box("surface",col,None,(x,y,.85),(.98,.77,.085),"wood");z+=.9
        elif i>0 and props[0][0]=="checkout" and p in ("banana","lemon","onion","receipt","price_tag"):x=.48+(.17 if i==2 else -.22);y=.06;z+=1.18*float(props[0][1].scale.z)
        elif i>0 and props[0][0] in ("trolley","basket") and p in ("banana","lemon","onion","receipt","price_tag","parcel"):o.parent=props[0][1];x=-.10 if i==1 else .13;y=0;z+=.57 if props[0][0]=="trolley" else .14
        elif i>0 and not o["large"]:box("plinth",col,None,(x,y,.32),(.50,.44,.64),"teal_dark");z+=.66
        o.location=(x,y,z);o["base_location"]=tuple(o.location);o["base_rotation"]=tuple(o.rotation_euler)
        if i>0 and o["large"]:o.scale=(.73,)*3
    eng=os.getenv("STORYLINE_RENDER_ENGINE","EEVEE").upper();samples=int(os.getenv("STORYLINE_RENDER_SAMPLES","16" if w<=540 else "14"))
    if eng not in ENGINE or not 1<=samples<=256:raise ValueError("Invalid renderer settings")
    scene.render.engine=ENGINE[eng] if eng!="EEVEE" or bpy.app.version<(5,0,0) else "BLENDER_EEVEE";scene.eevee.taa_render_samples=samples;scene.cycles.device="CPU";scene.cycles.samples=samples;scene.cycles.use_denoising=os.getenv("STORYLINE_CYCLES_DENOISE","0")=="1";scene.cycles.max_bounces=4;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.035 if w<=540 else .015
    scene.render.threads_mode="FIXED";scene.render.threads=max(1,min(6,int(threads)))
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.fps=fps;scene.frame_start=1;scene.frame_end=spec["frames"]
    if not world:
        scene.world=bpy.data.worlds.new("Poly sky ambient");scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.23,.29,.34,1);bg.inputs["Strength"].default_value=.52
        hdri=ROOT/"assets"/"polyhaven"/("outdoor.hdr" if loc in ("street","parking") else "indoor.hdr")
        if hdri.is_file():
            # Poly Haven (CC0) light and reflections; the camera still sees the plain backdrop.
            tree=scene.world.node_tree;env=tree.nodes.new("ShaderNodeTexEnvironment");env.image=bpy.data.images.load(str(hdri))
            lit=tree.nodes.new("ShaderNodeBackground");lit.inputs["Strength"].default_value=.55;tree.links.new(env.outputs["Color"],lit.inputs["Color"])
            path=tree.nodes.new("ShaderNodeLightPath");blend=tree.nodes.new("ShaderNodeMixShader")
            tree.links.new(path.outputs["Is Camera Ray"],blend.inputs["Fac"]);tree.links.new(lit.outputs["Background"],blend.inputs[1]);tree.links.new(bg.outputs["Background"],blend.inputs[2])
            tree.links.new(blend.outputs["Shader"],tree.nodes["World Output"].inputs["Surface"])
    scene.view_settings.view_transform="AgX" if eng!="WORKBENCH" else "Standard"
    if eng!="WORKBENCH":scene.view_settings.look="AgX - Medium High Contrast";scene.view_settings.exposure=-.17
    else:
        sh=scene.display.shading;sh.light="STUDIO";sh.color_type="MATERIAL";sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type="BOTH"
    if world:worlds.lights(scene,col,loc)
    else:
        if loc in ("street","parking"):
            d=bpy.data.lights.new("soft sun","SUN");d.energy=2.4;d.angle=.25;obj("sun",d,col).rotation_euler=(.62,-.48,-.58)
            area(col,"Outdoor key",(-3,-4,5),(0,0,1.2),450,4,(1,.86,.68));area(col,"Sky fill",(3,-2,4),(0,0,1.2),250,3,(.65,.82,1))
        else:
            area(col,"Warm diffuse key",(-3,-4,4.8),(0,0,1.3),820,4,(1,.84,.66));area(col,"Cool broad fill",(3,-2,3.1),(0,0,1.2),410,3.2,(.66,.84,1));area(col,"Rim",(1.4,2.2,4.1),(0,0,1.4),650,3,(1,.75,.48))
    cam=camera(col);scene.camera=cam
    if filmcraft=="1":
        from filmcraft import apply_profile
        apply_profile(scene,"outdoor_day" if loc in ("street","parking","field") else "closeup" if stage=="reaction" else "interior",keyframed=False,bloom=False)
    shot={"scene":scene,"collection":col,"actor":actor,"props":props,"camera":cam,"spec":spec,"world":world,"set_objects":set_objects}
    if world and spec.get("staging") and props and actor and actor.get("production_character_id")=="crew":
        import gags
        gags.apply(shot,spec["staging"]);props=shot["props"]
    if graphics=="1":
        from poly_graphics import apply
        shot["graphics_report"]=apply(shot,sys.modules[__name__])
    elif graphics!="0":raise ValueError("Invalid graphics flag")
    if graphics=="1":
        import action
        shot["upgrades"]=action.apply(shot,sys.modules[__name__]);shot["blur"]=action.motion_blur(scene,fps)
    if graphics=="1":
        # Toy colours: keep them saturated and let highlights roll off without greying.
        if eng!="WORKBENCH":
            scene.view_settings.view_transform="Khronos PBR Neutral";scene.view_settings.look="None"
            scene.view_settings.exposure=-.75
        import backdrop
        if world:
            scene.view_settings.exposure=-.7 if loc in ("street","field") else -.12
            if backdrop.wanted(spec) and not shot.get("gag"):backdrop.apply(shot)
        import type3d
        shot["titles"]=type3d.Titles(col,cam,spec,fps)
    if eng=="EEVEE":quick(scene)
    print("STORYLINE_RENDER_BACKEND",scene.render.engine,"SAMPLES",samples,flush=True);return shot
def pose_frame(shot,i,*,record_keys=False):
    s=shot["spec"];n=s["frames"];plan=s["performance"];a=shot["actor"];props=shot["props"];cam=shot["camera"];scene=shot["scene"]
    if type(i) is not int or not 0<=i<n:raise ValueError("Invalid frame")
    t=i/max(1,n-1);arc=math.sin(math.pi*t);ease=t*t*(3-2*t);scene.frame_set(i+1);action=s["action"];stage=s["scene_type"]
    gag=shot.get("gag");hands=look=None
    if gag:hands,look,_,_=gag["run"](i)
    if a:
        # Reusable body moves: walk on at the start, breathe while talking, hop on a reaction.
        if "base_location" not in a:a["base_location"]=tuple(a.location)
        base=Vector(a["base_location"]);sec=i/max(1,scene.render.fps);move=Vector((0,0,.010*(1+math.sin(sec*2.6))))
        if gag:move=Vector((0,0,0))
        elif int(s.get("shot",0))==0 and t<.14:
            left=1-t/.14;move.x-=.32*left*left;move.z+=.07*abs(math.sin(sec*9))*min(1,left*3)
        elif action=="react" and t<.3:move.z+=.16*math.sin(math.pi*t/.3)
        a.location=base+move
        if record_keys:a.keyframe_insert(data_path="location",frame=i+1)
    if a and a.get("production_character_id")=="crew":
        import people
        walking=max(0.,1-t/.14) if int(s.get("shot",0))==0 and not gag else 0.
        if gag:
            sec=i/max(1,scene.render.fps)
            people.pose(a,t,sec,"idle",move=None if shot.get("stage_walk") or gag["kind"]=="bed" else s.get("move"),jaw=0,gesture=plan["gesture"][i],nod=plan["head_nod"][i],walking=1. if shot.get("stage_walk") else 0.,record=i+1 if record_keys else None,hands=hands,look=look)
            gag["extras"](sec,i+1 if record_keys else None)
        else:        people.pose(a,t,i/max(1,scene.render.fps),action,jaw=plan["jaw"][i],gesture=plan["gesture"][i],nod=plan["head_nod"][i],walking=min(1.,walking*3),record=i+1 if record_keys else None,reach=(tuple(props[0][1]["base_location"][:2])+(max(.95,props[0][1]["base_location"][2]),) if props[0][1]["large"] else tuple(props[0][1]["base_location"])) if props else None)
    elif a and a.get("production_character_id")!="merv":
        from library_actor import pose_actor
        pose_actor(a,t,action, jaw=plan["jaw"][i], gesture=plan["gesture"][i], nod=plan["head_nod"][i],record_keys=record_keys)
    elif a:
        pose="pointing" if stage in ("intro","object","inspection") or action in ("point","scan","weigh","label","conveyor") else "incredulous"
        if action in ("react","sulk"):pose="incredulous"
        merv.blend_pose(a,"neutral",pose,plan["gesture"][i]);c=merv.controls(a)
        c["jaw"].rotation_euler.x=math.radians(1.7+20*plan["jaw"][i]);c["head"].rotation_euler.x+=math.radians(3*plan["head_nod"][i]+(7*arc if action=="sulk" else 0))
        a.rotation_euler.z=(.12 if props else -.055)+.08*arc
        if props:
            for side in ("L","R"):c["pupil."+side].location.x+=.014*arc
        if record_keys:
            for key,o in c.items():
                o.keyframe_insert(data_path="rotation_euler",frame=i+1)
                if key.startswith(("pupil.","lid.","brow.")):o.keyframe_insert(data_path="location",frame=i+1)
    if gag and record_keys:
        for o in [a,props[0][1],*gag["movers"]]:
            for path in ("location","rotation_euler","scale"):o.keyframe_insert(data_path=path,frame=i+1)
    for name,o in () if gag else props:
        base=Vector(o["base_location"]);o.location=base.copy();o.rotation_euler=tuple(o["base_rotation"])
        if action in ("scan","conveyor") and name in ("lemon","banana","onion","parcel") and o.parent is None:o.location.x=base.x-.38+.76*ease;o.rotation_euler.y=.24*ease
        elif action=="weigh" and name in ("lemon","banana","onion","parcel"):o.location.z=base.z+.11*arc
        elif name in ("cloud","storm_cloud"):
            o.location.z=base.z+.10*arc
            for p in o.children:
                if "rain_phase" in p:p.location.z=float(p["rain_base_z"])-((t*2.5+float(p["rain_phase"]))%1)*.43
        elif action=="label" and name in ("price_tag","receipt"):o.rotation_euler.y=.12*arc
        elif action=="conveyor" and name in ("basket","trolley"):o.location.x=base.x-.34+.68*ease
        if record_keys:o.keyframe_insert(data_path="location",frame=i+1);o.keyframe_insert(data_path="rotation_euler",frame=i+1)
    if a and props:
        target=Vector((.02,-.08,1.26)) if stage=="reaction" else Vector((.06,-.03,1.16));distance=5.12 if stage=="reaction" else 5.42;lens=42;cx=.12;cz=2.15
        if stage in ("reaction","resolution"):distance-=.17*ease
    elif a:target=Vector((0,-.04,1.2));distance=3.83;lens=46;cx=.32;cz=1.92
    else:target=Vector((0,0,1.02));distance=3.72;lens=44;cx=.4;cz=2.05
    if a and a.get("production_character_id")!="merv":
        # Frame human proportions independently of the shorter mascot.
        if stage=="reaction":target=Vector((a["base_location"][0],-.10,1.33));distance=3.0-.18*ease;lens=52;cx=a["base_location"][0]+.32;cz=1.53
        elif stage=="resolution":target=Vector((.02,-.02,1.10));distance=4.20-.12*ease;lens=43;cx=.25;cz=1.85
        elif props:target=Vector((.02,-.02,1.02));distance=4.65;lens=44;cx=.10;cz=1.88
        else:target=Vector((a["base_location"][0],-.05,1.18));distance=3.6;lens=51;cx=a["base_location"][0]+.30;cz=1.78
    if a:
        # Alternate the framing from scene to scene so consecutive beats read as cuts.
        kind=(int(s.get("shot",0))+int(i/max(1,scene.render.fps)/1.8))%5;head=Vector((a["base_location"][0],-.08,1.55 if a.get("production_character_id")!="merv" else 1.3))
        if kind==1:target=head;distance=2.55-.22*ease;lens=58;cx=a["base_location"][0]+.12;cz=head.z+.12
        elif kind==2:cx=target.x-1.75+.35*ease;distance*=.92;cz+=.12
        elif kind==3:cx=target.x+1.35-.30*ease;cz=.72;distance*=.9;lens=40
        elif kind==4:distance*=1.22-.16*ease;cz+=.75;lens=38
    if s["location"] in ("street","parking"):cz+=.1
    if s.get("climax"):
        # The big moment is framed wide so the breakage and flames are in shot.
        target=Vector((.3,-.1,1.12));distance=5.5-.5*ease;lens=40;cx=.55;cz=2.0
    if shot.get("studio"):
        # Close and confident: the character fills the frame.
        x=a["base_location"][0] if a else 0
        if props and a:target=Vector((.0,-.05,1.14));distance=4.25-.25*ease;lens=56;cx=.05;cz=1.6
        else:
            target=Vector((x,-.08,1.34));distance=3.1-.3*ease;lens=62;cx=x+.1;cz=1.45
            if int(i/max(1,scene.render.fps)/1.8)%2:distance*=.76;cz=1.6
    cam.location=(cx+.09*ease,-distance,cz);roll=0.;aperture=3.2 if shot.get("studio") else 7.1;near=.86 if shot.get("studio") else .62
    if gag:
        spot,aim,lens,roll=gag["cut"](i/max(1,scene.render.fps));target=Vector(aim);roll=math.radians(roll)
        cam.location=Vector(spot);near=.6;aperture=4.0 if (target-cam.location).length>1.9 else 14.0  # words stay sharp in the close-ups
    elif shot.get("world") and a:
        import shots
        slam=shot.get("titles") and any(x<=i<y for _,x,y in shot["titles"].slams)
        location,target,lens,roll,aperture=shots.frame(shot,i/max(1,scene.render.fps),ease,"wide" if slam or s.get("climax") else {"left":"left","right":"right","above":"top","low":"low","close":"face","wide":"wide"}.get(s.get("view"),s.get("camera")))
        cam.location=location;near=.82
    cam.rotation_euler=((target-cam.location).to_track_quat("-Z","Y")@Quaternion((0,0,1),roll)).to_euler();cam.data.lens=lens
    cam.data.dof.use_dof=scene.render.engine!="BLENDER_WORKBENCH";cam.data.dof.focus_distance=(target-cam.location).length;cam.data.dof.aperture_fstop=aperture
    if shot.get("titles"):shot["titles"].update(i,cam.data.lens,cam.data.dof.focus_distance,near)
    if record_keys:cam.keyframe_insert(data_path="location",frame=i+1);cam.keyframe_insert(data_path="rotation_euler",frame=i+1)
    if shot.get("graphics_update"):shot["graphics_update"](i)
    if record_keys:
        for o in shot.get("moving",()):o.keyframe_insert(data_path="location",frame=i+1);o.keyframe_insert(data_path="rotation_euler",frame=i+1)
    bpy.context.view_layer.update();return shot
def quick(scene):
    """The same picture in about a tenth of the time, measured on the owner's RTX 3060 (tools/speed_test.py): 9.2 seconds a frame down to 1.1.
    Nearly all of it was shadow rays, four from each of a dozen lights for every pixel of every pass."""
    e=scene.eevee
    e.shadow_ray_count=1;e.shadow_step_count=4
    if hasattr(e,"ray_tracing_options"):e.ray_tracing_options.resolution_scale="4"
    if hasattr(e,"fast_gi_resolution"):e.fast_gi_resolution="4"
    lamps=sorted((o for o in scene.objects if o.type=="LIGHT" and o.data.type!="SUN"),key=lambda o:-o.data.energy)
    for n,o in enumerate(lamps):
        if n>=3:o.data.use_shadow=False  # the strongest three throw the shadows, the rest only fill
    scene.render.use_persistent_data=True;scene.render.image_settings.compression=12
    if hasattr(scene.render,"compositor_device"):scene.render.compositor_device=os.getenv("STORYLINE_COMPOSITOR","GPU")
    if hasattr(scene.render,"compositor_denoise_device"):scene.render.compositor_denoise_device=os.getenv("STORYLINE_COMPOSITOR","GPU")
    tree=getattr(scene,"compositing_node_group",None)
    layers=next((n for n in tree.nodes if n.bl_idname=="CompositorNodeRLayers"),None) if tree else None
    if layers and not any(n.bl_idname=="CompositorNodeDenoise" for n in tree.nodes):
        clean=tree.nodes.new("CompositorNodeDenoise")  # fewer passes leave a little grain; this takes it out again
        for link in [k for k in tree.links if k.from_node==layers]:
            to=link.to_socket;tree.links.remove(link);tree.links.new(clean.outputs[0],to)
        tree.links.new(layers.outputs["Image"],clean.inputs["Image"])
def _corners(root):
    """The box round everything belonging to this object, in its own space."""
    out=[];todo=[root];back=root.matrix_world.inverted()
    while todo:
        o=todo.pop();todo+=o.children
        if o.type=="MESH" and not o.hide_render:out+=[back@(o.matrix_world@Vector(c)) for c in o.bound_box]
    if not out:return []
    low=[min(p[k] for p in out) for k in range(3)];high=[max(p[k] for p in out) for k in range(3)]
    return [Vector((x,y,z)) for x in (low[0],high[0]) for y in (low[1],high[1]) for z in (low[2],high[2])]
def who_is_where(shot):
    """[(name, object, its box)] for everything the owner might tap on in the finished film."""
    bpy.context.view_layer.update();gag=shot.get("gag") or {}
    rows=[("thing",o) for _,o in shot["props"][:1]]+([("host",shot["actor"])] if shot["actor"] else [])+[("guest",p) for p in gag.get("people",[])]
    return [(name,o,box) for name,o in rows if (box:=_corners(o))]
def seen(shot,rows):
    """[[name, left, top, right, bottom]] in hundredths of the picture, for this frame."""
    from bpy_extras.object_utils import world_to_camera_view
    out=[]
    for name,o,box in rows:
        spots=[world_to_camera_view(shot["scene"],shot["camera"],o.matrix_world@c) for c in box];spots=[p for p in spots if p.z>.05]
        if len(spots)<4:continue
        l,r=max(0,min(p.x for p in spots)),min(1,max(p.x for p in spots));t,b=max(0,1-max(p.y for p in spots)),min(1,1-min(p.y for p in spots))
        if r-l>.02 and b-t>.02:out.append([name,round(l*100),round(t*100),round(r*100),round(b*100)])
    return out
def cut_frames(path):
    """The frames either side of every jump the camera makes."""
    out=set()
    for i in range(1,len(path)):
        (a,qa),(b,qb)=path[i-1],path[i]
        if (b-a).length>.12 or qa.rotation_difference(qb).angle>math.radians(4):out|={i-1,i}
    return out
def render(job):
    w,h=job["width"],job["height"];fps=job["sample_fps"];scenes=job["scenes"]
    if type(w) is not int or type(h) is not int or w*16!=h*9 or w<180 or h>1920 or w%2 or h%2 or job.get("style_profile")!="low_poly" or fps not in (3,4,6,8,12,24) or not 1<=len(scenes)<=60:raise ValueError("Invalid low-poly render job")
    for s in scenes:validate_scene(s);validate_performance(s["performance"],s["frames"])
    total=sum(s["frames"] for s in scenes)
    if total>91*fps:raise ValueError("Duration exceeded")
    root=Path(job["frames_dir"]);root.mkdir(parents=True,exist_ok=True);index=0;count=0
    def ready(p):
        if not job.get("resume") or not p.is_file():return False
        try:
            with p.open("rb") as f:sig=f.read(8);head=f.read(16);f.seek(-12,2);end=f.read(12)
            return sig==b"\x89PNG\r\n\x1a\n" and head[:8]==b"\0\0\0\rIHDR" and int.from_bytes(head[8:12],"big")==w and int.from_bytes(head[12:16],"big")==h and end==b"\0\0\0\0IEND\xaeB\x82"
        except (OSError,ValueError):return False
    only=job.get("only")
    for number,spec in enumerate(scenes):
        if only is not None and number not in only:index+=spec["frames"];continue
        todo=[i for i in range(spec["frames"]) if not ready(root/f"frame_{index+i:06d}.png")]
        report_path=root/f"graphics_{index:06d}.json"
        needs_report=False
        if job.get("graphics")=="1":
            try:validate_graphics_report(json.loads(report_path.read_text(encoding="utf8")),spec["location"])
            except (OSError,ValueError):needs_report=True
        if todo or needs_report:
            shot=setup(spec,w,h,job["threads"],job.get("filmcraft","0"),fps,job.get("graphics","0"))
            if job.get("graphics")=="1":
                p=root/f"graphics_{index:06d}.json";tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(shot["graphics_report"]));os.replace(tmp,p)
            cuts=set()
            if todo and shot.get("blur"):
                path=[];pose_frame(shot,0);rows=who_is_where(shot);tapped=[]
                for i in range(spec["frames"]):
                    pose_frame(shot,i,record_keys=True);path.append((shot["camera"].location.copy(),shot["camera"].rotation_euler.to_quaternion()))
                    if i%6==3:tapped.append(seen(shot,[("words",o,b) for o,a,z in (shot["titles"].words if shot.get("titles") else []) if a<=i<z and (b:=_corners(o))]+rows))
                if job.get("graphics")=="1":
                    tmp=report_path.with_suffix(".tmp");tmp.write_text(json.dumps({**shot["graphics_report"],"map":tapped}));os.replace(tmp,report_path)
                gag=shot.get("gag");cuts={k for f in gag["cuts"]() for k in (f-1,f)} if gag else cut_frames(path)
            hold,rest=os.getenv("STORYLINE_PAUSE"),float(os.getenv("STORYLINE_REST","0") or 0)
            for i in todo:
                while hold and os.path.exists(hold):time.sleep(1)  # somebody is using the PC
                began=time.time();pose_frame(shot,i)
                # Blur belongs to things moving, never to a cut: it would smear one shot into the next, which reads as a flash.
                if shot.get("blur"):shot["scene"].render.use_motion_blur=i not in cuts
                dest=root/f"frame_{index+i:06d}.png";tmp=root/f".frame_{index+i:06d}.tmp.png";shot["scene"].render.filepath=str(tmp);bpy.ops.render.render(write_still=True);os.replace(tmp,dest);count+=1
                print("STORYLINE_FRAME_COMMITTED",index+i,flush=True)
                if rest:time.sleep(min(5,rest*(time.time()-began)))
        index+=spec["frames"]
    print("STORYLINE_RENDERED",total,"NEW",count,flush=True)
if __name__=="__main__":
    with open(sys.argv[sys.argv.index("--")+1],encoding="utf8") as f:render(json.load(f))
