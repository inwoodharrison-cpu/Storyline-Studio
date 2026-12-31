"""Reconstructed opt-in scene-aware graphics effects; actual configured paths."""
import math,random,bpy
from mathutils import Vector
from poly_graphics_manifest import EFFECTS,VERSION,validate_graphics_report
def row(status,detail):return {"status":status,"detail":detail}
def apply(shot,api):
    s=shot["scene"];c=shot["collection"];spec=shot["spec"];engine=s.render.engine
    r={"version":VERSION,"location":spec["location"],"effects":{k:row("Not applicable","No applicable authored surface.") for k in EFFECTS}};e=r["effects"]
    physical=engine in ("BLENDER_EEVEE_NEXT","CYCLES");outdoor=spec["location"] in ("street","parking")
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
    e["flow_maps"]=row("Not applicable","No authored water in current scene")
    return validate_graphics_report(r,spec["location"])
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
        api.ico("graphics leaf cluster",c,None,b,(.34,.27,.31),"leaf")
        for ang in (0.,math.pi/2):
            o=api.mesh("graphics masked leaf",c,None,[(-.31,0,-.28),(.31,0,-.28),(.31,0,.28),(-.31,0,.28)],[(0,1,2,3)],"leaf",b);o.rotation_euler.z=ang;o.data.materials.clear();o.data.materials.append(_leaf())
