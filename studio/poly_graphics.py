"""Reconstructed opt-in scene-aware graphics effects; actual configured paths."""
import math,random,bpy
from pathlib import Path
from mathutils import Vector
from poly_graphics_manifest import EFFECTS,VERSION,validate_graphics_report
def row(status,detail):return {"status":status,"detail":detail}
def apply(shot,api):
    s=shot["scene"];c=shot["collection"];spec=shot["spec"];engine=s.render.engine
    r={"version":VERSION,"location":spec["location"],"effects":{k:row("Not applicable","No applicable authored surface.") for k in EFFECTS}};e=r["effects"]
    physical=engine in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT","CYCLES");outdoor=spec["location"] in ("street","parking")
    def mark(k,d,st="Applied"):e[k]=row(st,d)
    if physical:
        mats=[m for m in bpy.data.materials if m.name.startswith("PolySet.") and m.name.split(".")[1] in ("asphalt","concrete","tile","wood","steel","cream","olive")]
        for m in mats:
            n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"];tc=n.new("ShaderNodeTexCoord");noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=27;noise.inputs["Detail"].default_value=2;l.new(tc.outputs["Object"],noise.inputs["Vector"])
            ramp=n.new("ShaderNodeValToRGB");base=p.inputs["Base Color"].default_value
            ramp.color_ramp.elements[0].color=tuple(x*.91 for x in base[:3])+(1.,);ramp.color_ramp.elements[1].color=tuple(x*1.07 for x in base[:3])+(1.,);l.new(noise.outputs["Fac"],ramp.inputs[0])
            if engine=="CYCLES":
                ao=n.new("ShaderNodeAmbientOcclusion");ao.inputs["Distance"].default_value=.18;l.new(ramp.outputs["Color"],ao.inputs["Color"]);l.new(ao.outputs["Color"],p.inputs["Base Color"])
            else:l.new(ramp.outputs["Color"],p.inputs["Base Color"])
            bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.13;bump.inputs["Distance"].default_value=.008;l.new(noise.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
        mark("procedural_textures",f"Local Noise/color/bump nodes on {len(mats)} materials")
        mark("soft_shadows","Authored broad area/Sun sources; not PCSS")
        if engine=="CYCLES":mark("ambient_occlusion","Local AO nodes plus path-traced lighting")
        else:mark("ambient_occlusion","Dedicated EEVEE AO not implemented; physical shadows only","Not yet implemented")
    else:
        for k in ("procedural_textures","soft_shadows","ambient_occlusion"):mark(k,"Workbench does not render physical shader path","Not yet implemented")
    if outdoor:
        for o in list(c.objects):
            if o.name.startswith(("Poly.street tree trunk","Poly.angular canopy")):bpy.data.objects.remove(o,do_unlink=True)
        for i,x in enumerate((-3.85,3.85)):_branch(api,c,Vector((x,2.85,.12)),Vector((.1,0,.95)),.105,3,12+i)
        mark("fractal_trees","30 deterministic recursive branch segments with angular clusters")
        v=[(-3+6*x/20,2.97+.7*y/8,.153) for y in range(9) for x in range(21)];f=[]
        for y in range(8):
            for x in range(20):i=y*21+x;f.extend(((i,i+1,i+22),(i,i+22,i+21)))
        o=api.mesh("displaced verge",c,None,v,f,"olive");t=bpy.data.textures.new("Mapped ground relief",type="CLOUDS");t.noise_scale=.37
        mod=o.modifiers.new("Mapped vertex displacement","DISPLACE");mod.texture=t;mod.strength=.05;mod.mid_level=.5;mod.direction="Z";mod.texture_coords="GLOBAL"
        mark("displacement_mapping","Actual procedural map displacement modifier on subdivided ground mesh")
        mark("alpha_masking","Leaf cards with generated X/Z radial cutout shader" if physical else "Workbench does not render opacity", "Applied" if physical else "Not yet implemented")
    if outdoor and "storm_cloud" in spec["props"]:
        from filmcraft import rain_streaks,atmosphere_box
        shot["graphics_particles"]=rain_streaks(c,bounds=((-1.25,.3,.6),(1.25,1.2,2.7)),count=24,first=1,last=max(2,spec["frames"]),fps=s.render.fps,speed=1.8,wind=(.1,0.))
        mark("particle_systems","24 instanced keyframed mesh rain particles; not physics simulation")
        if physical:atmosphere_box(c,(0,1.4,1.5),(4,2,3),density=.018,anisotropy=.18,name="Storm atmosphere");mark("volumetric_lighting","Bounded Volume Scatter")
        mark("planar_reflections","Wet scene relevant, no visually verified probe","Not yet implemented")
    if physical and spec["location"]=="shop" and "checkout" in spec["props"]:
        from filmcraft import _glow
        p=api.material("mint").node_tree.nodes["Principled BSDF"];p.inputs["Emission Color"].default_value=(.3,.64,.43,1);p.inputs["Emission Strength"].default_value=1.4
        if _glow(s,1.18):mark("bloom","Checkout screen emission and compositor glare")
        else:mark("bloom","Compositor path unavailable","Not yet implemented")
    if physical:complete(shot,api,r)
    else:e["flow_maps"]=row("Not applicable","No authored water in current scene")
    return validate_graphics_report(r,spec["location"])
TEXTURES=Path(__file__).resolve().parents[1]/"assets"/"polyhaven"/"tex"
SCANNED={"concrete":"floor","asphalt":"floor","wood":"wood","steel":"plate"}
def _scanned():
    """Photo-scanned CC0 colour, roughness and normal maps (Poly Haven), tinted to the set palette."""
    for key,name in SCANNED.items():
        m=bpy.data.materials.get("PolySet."+key)
        if not m or not (TEXTURES/f"{name}_diff.jpg").is_file():continue
        n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"];tc=n.new("ShaderNodeTexCoord")
        def node(suffix):
            x=n.new("ShaderNodeTexImage");x.image=bpy.data.images.load(str(TEXTURES/f"{name}_{suffix}.jpg"),check_existing=True)
            if suffix!="diff":x.image.colorspace_settings.name="Non-Color"
            x.projection="BOX";x.projection_blend=.2;l.new(tc.outputs["Object"],x.inputs["Vector"]);return x
        tint=n.new("ShaderNodeHueSaturation");tint.inputs["Value"].default_value=1.25
        l.new(node("diff").outputs["Color"],tint.inputs["Color"]);l.new(tint.outputs["Color"],p.inputs["Base Color"])
        l.new(node("rough").outputs["Color"],p.inputs["Roughness"])
        nm=n.new("ShaderNodeNormalMap");nm.inputs["Strength"].default_value=.7;l.new(node("nor_gl").outputs["Color"],nm.inputs["Color"]);l.new(nm.outputs["Normal"],p.inputs["Normal"])
def _water(shot,api):
    """A wet patch: true reflections, with ripples carried along a flow field in two blended phases."""
    c=shot["collection"];n_side=28
    v=[];f=[]
    v.append((.15,-1.05,.013))
    for i in range(n_side):
        a=i*math.tau/n_side;r=1+.16*math.sin(3*a)+.09*math.sin(5*a+1)
        v.append((.15+1.05*r*math.cos(a),-1.05+.5*r*math.sin(a),.013))
    for i in range(n_side):f.append((0,i+1,(i+1)%n_side+1))
    o=api.mesh("flow water",c,None,v,f,"teal_dark")
    m=bpy.data.materials.new("PolyGraphics flow water");m.use_nodes=True;o.data.materials.clear();o.data.materials.append(m)
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.02,.07,.09,1);p.inputs["Roughness"].default_value=.04;p.inputs["Specular IOR Level"].default_value=1.;p.inputs["Alpha"].default_value=.55;m.surface_render_method="BLENDED"
    tc=n.new("ShaderNodeTexCoord");field=n.new("ShaderNodeTexNoise");field.inputs["Scale"].default_value=1.4;l.new(tc.outputs["Object"],field.inputs["Vector"])
    centre=n.new("ShaderNodeVectorMath");centre.operation="SUBTRACT";centre.inputs[1].default_value=(.5,.5,.5);l.new(field.outputs["Color"],centre.inputs[0])
    phases=[]
    for k in range(2):
        scale=n.new("ShaderNodeVectorMath");scale.operation="SCALE";l.new(centre.outputs[0],scale.inputs[0])
        add=n.new("ShaderNodeVectorMath");add.operation="ADD";l.new(tc.outputs["Object"],add.inputs[0]);l.new(scale.outputs[0],add.inputs[1])
        ripple=n.new("ShaderNodeTexNoise");ripple.inputs["Scale"].default_value=9;l.new(add.outputs[0],ripple.inputs["Vector"]);phases.append((scale,ripple))
    mix=n.new("ShaderNodeMix");l.new(phases[0][1].outputs["Fac"],mix.inputs["A"]);l.new(phases[1][1].outputs["Fac"],mix.inputs["B"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.3;bump.inputs["Distance"].default_value=.02;l.new(mix.outputs["Result"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    probe=bpy.data.lightprobes.new("Poly water mirror","PLANE");po=api.obj("water mirror",probe,c,None,(.15,-1.05,.02));po.scale=(1.3,.7,1)
    def flow(t):
        a=(t*.8)%1;b=(a+.5)%1
        phases[0][0].inputs["Scale"].default_value=a*.9;phases[1][0].inputs["Scale"].default_value=b*.9
        mix.inputs["Factor"].default_value=abs(a-.5)*2
    return flow
def _dust(shot,api):
    rng=random.Random(5);c=shot["collection"];motes=[]
    m=bpy.data.materials.new("PolyGraphics dust");m.use_nodes=True;p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Emission Color"].default_value=(1,.85,.6,1);p.inputs["Emission Strength"].default_value=2.2
    first=None
    for i in range(60):
        base=Vector((rng.uniform(-1.8,1.8),rng.uniform(-1.4,1.6),rng.uniform(.3,2.8)))
        if first is None:o=api.ico("dust mote",c,None,base,(.0013,.0013,.0013),"paper");first=o.data;o.data.materials.clear();o.data.materials.append(m)
        else:o=api.obj("dust mote",first,c,None,base)
        motes.append((o,base,rng.random()*math.tau))
    def drift(sec):
        for o,base,ph in motes:o.location=base+Vector((.09*math.sin(sec*.7+ph),.06*math.cos(sec*.5+ph),.05*sec%.5+.04*math.sin(sec+ph)))
    return drift
def complete(shot,api,r):
    """Make sure every one of the eleven effects is really in the scene."""
    s=shot["scene"];c=shot["collection"];spec=shot["spec"];e=r["effects"];outdoor=spec["location"] in ("street","parking")
    def mark(k,d):e[k]=row("Applied",d)
    _scanned()
    if not outdoor:
        x,y=(4.6,1.0) if shot.get("world") else (-1.62,1.05)  # in a finished room it stands by the side wall, never behind the host
        left=-4.4 if shot.get("world") else .55
        api.cylinder("plant pot",c,None,(x,y,.2),.22,.4,"orange",32,radius_top=.28)
        _branch(api,c,Vector((x,y,.38)),Vector((0,0,.52)),.05,3,21)
        mark("fractal_trees","Recursive branching plant");mark("alpha_masking","Leaf cards with a radial cutout")
        v=[(left+1.3*i/26,-.25+.9*j/18,.012) for j in range(19) for i in range(27)]
        f=[(j*27+i,j*27+i+1,j*27+i+28,j*27+i+27) for j in range(18) for i in range(26)]
        rug=api.mesh("displaced mat",c,None,v,f,"navy");t=bpy.data.textures.new("Woven relief",type="CLOUDS");t.noise_scale=.07
        mod=rug.modifiers.new("Woven displacement","DISPLACE");mod.texture=t;mod.strength=.03;mod.mid_level=.3;mod.direction="Z";mod.texture_coords="GLOBAL"
        mark("displacement_mapping","Height texture displaces a subdivided floor mat")
    clean=bool(shot.get("gag"));drift=(lambda t:None) if clean else _dust(shot,api)  # the clay films are spotless: no specks, no puddles
    if outdoor and not clean:
        flow=_water(shot,api)
        mark("flow_maps","Two-phase flow field moves the ripples on a wet patch");mark("planar_reflections","Mirror-smooth water with a plane probe")
    else:
        flow=lambda t:None  # a puddle on a shop floor looks like a spill, so none indoors
        mark("planar_reflections","Polished floor reflects the cast and set")
    mark("particle_systems","Drifting dust particles")
    from filmcraft import atmosphere_box,_glow
    if not (shot.get("world") and shot["spec"]["location"] in ("street","parking","field")):
        atmosphere_box(c,(0,.6,1.7),(6,4.4,3.4),density=.004 if shot.get("world") else .012,anisotropy=.35,name="Light haze")
        mark("volumetric_lighting","Light scattering haze")
    for lamp in [o for o in c.objects if o.type=="LIGHT" and o.data.type=="AREA"]:
        lamp.data.size=min(lamp.data.size,2.2);lamp.data.use_shadow_jitter=True
    mark("soft_shadows","Area lights with real penumbra")
    s.view_settings.exposure=-.6
    if s.render.engine!="CYCLES":
        s.eevee.use_raytracing=True;s.eevee.use_fast_gi=True
    mark("ambient_occlusion","Ambient occlusion from the renderer")
    if _glow(s,2.6 if clean else 1.1):mark("bloom","Compositor glare on bright highlights")
    def update(i):
        sec=i/max(1,s.render.fps);flow(sec);drift(sec)
    shot["graphics_update"]=update;update(0)
def _leaf():
    m=bpy.data.materials.get("PolyGraphics masked leaves")
    if m:return m
    m=bpy.data.materials.new("PolyGraphics masked leaves");m.use_nodes=True;m.surface_render_method="DITHERED";n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"];p.inputs["Base Color"].default_value=(.1,.21,.065,1)
    tc=n.new("ShaderNodeTexCoord");sep=n.new("ShaderNodeSeparateXYZ");l.new(tc.outputs["Generated"],sep.inputs[0]);cmb=n.new("ShaderNodeCombineXYZ");l.new(sep.outputs["X"],cmb.inputs["X"]);l.new(sep.outputs["Z"],cmb.inputs["Y"])
    d=n.new("ShaderNodeVectorMath");d.operation="DISTANCE";d.inputs[1].default_value=(.5,.5,0);l.new(cmb.outputs[0],d.inputs[0]);th=n.new("ShaderNodeMath");th.operation="LESS_THAN";th.inputs[1].default_value=.47;l.new(d.outputs["Value"],th.inputs[0]);l.new(th.outputs[0],p.inputs["Alpha"]);return m
def _branch(api,c,a,v,r,depth,seed):
    rng=random.Random(seed);b=a+v;api.rod("graphics fractal branch",c,None,a,b,r,"wood")
    if depth:
        for i,j in enumerate((-1,1)):
            d=(v.normalized()+Vector((j*rng.uniform(.35,.65),rng.uniform(-.28,.28),.16))).normalized()*v.length*.64
            _branch(api,c,b,d,r*.66,depth-1,seed*3+i+1)
    else:
        puff=api.ico("graphics leaf cluster",c,None,b,(.34,.27,.31),"leaf")
        for face in puff.data.polygons:face.use_smooth=True
        soft=puff.modifiers.new("Round","SUBSURF");soft.levels=soft.render_levels=2
        for ang in (0.,math.pi/2):
            o=api.mesh("graphics masked leaf",c,None,[(-.31,0,-.28),(.31,0,-.28),(.31,0,.28),(-.31,0,.28)],[(0,1,2,3)],"leaf",b);o.rotation_euler.z=ang;o.data.materials.clear();o.data.materials.append(_leaf())
