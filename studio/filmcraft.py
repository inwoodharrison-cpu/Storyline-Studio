"""Free, reusable Blender scene craft. No external services or assets required.

Profiles configure rendering; authored geometry, light and animation remain
the director's responsibility. Effects that need those assets are reported
as conditional rather than invented. Compatible with Blender 4.3+.
"""
from __future__ import annotations
from pathlib import Path
import math
import random
import bpy
from mathutils import Vector

PROFILES = {
    "interior": {"look": "AgX - Medium High Contrast", "world_strength": .30, "glare": 3.0, "shutter": .28},
    "closeup": {"look": "AgX - Medium High Contrast", "world_strength": .25, "glare": 3.0, "shutter": .22},
    "outdoor_day": {"look": "AgX - Medium High Contrast", "world_strength": .25, "glare": 4.0, "shutter": .28},
    "rain_dusk": {"look": "AgX - Medium High Contrast", "world_strength": .35, "glare": 2.5, "shutter": .38},
}

def _socket(node, key, value):
    if node.inputs.get(key) is not None:
        node.inputs[key].default_value = value

def _principled(material):
    if not material.use_nodes:
        material.use_nodes = True
    node = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if node is None:
        raise ValueError("Material requires a Principled BSDF")
    return node

def _set_unlinked(socket, value):
    if socket is not None and not socket.is_linked:
        socket.default_value = value

def pbr_material(name, base=(.18,.18,.18), *, roughness=.5, metallic=0.,
                 coat=0., coat_roughness=.20, bump_scale=None,
                 bump_strength=.15, bump_distance=.02, maps=None):
    """Create a physical material; optional licensed local base, roughness,
    metallic and normal textures are color-managed independently.
    Procedural microdetail adds a real bump normal without external files.
    """
    if not (0 <= roughness <= 1 and 0 <= metallic <= 1 and 0 <= coat <= 1):
        raise ValueError("Physical material parameters must be within 0..1")
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    ns, ls = material.node_tree.nodes, material.node_tree.links
    p = _principled(material)
    _socket(p,"Base Color", (*base,1.))
    _socket(p,"Roughness",roughness)
    _socket(p,"Metallic",metallic)
    _socket(p,"Coat Weight",coat)
    _socket(p,"Coat Roughness",coat_roughness)
    normal = None
    for key, filepath in (maps or {}).items():
        if key not in ("base","roughness","metallic","normal"):
            raise ValueError("Unknown PBR map: " + str(key))
        path=Path(filepath).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        texture=ns.new("ShaderNodeTexImage")
        texture.label=f"{key} | local asset"
        # Separate datablocks avoid changing color-space of a reused image.
        texture.image=bpy.data.images.load(str(path), check_existing=False)
        texture.image.colorspace_settings.name="sRGB" if key=="base" else "Non-Color"
        if key=="normal":
            normal=ns.new("ShaderNodeNormalMap")
            ls.new(texture.outputs["Color"],normal.inputs["Color"])
        else:
            dest={"base":"Base Color","roughness":"Roughness","metallic":"Metallic"}[key]
            ls.new(texture.outputs["Color"],p.inputs[dest])
    if bump_scale is not None:
        noise=ns.new("ShaderNodeTexNoise")
        _socket(noise,"Scale",bump_scale);_socket(noise,"Detail",3.);_socket(noise,"Roughness",.6)
        coords=ns.new("ShaderNodeTexCoord")
        ls.new(coords.outputs["Object"],noise.inputs["Vector"])
        bump=ns.new("ShaderNodeBump")
        _socket(bump,"Strength",bump_strength);_socket(bump,"Distance",bump_distance)
        ls.new(noise.outputs["Fac"],bump.inputs["Height"])
        if normal is not None:ls.new(normal.outputs["Normal"],bump.inputs["Normal"])
        normal=bump
    if normal is not None:
        ls.new(normal.outputs["Normal"],p.inputs["Normal"])
    return material

def wet_material(material, *, roughness=.18, coat=.55):
    """Surface-specific wetness; preserve linked PBR maps and existing normal."""
    if not .02<=roughness<=1 or not 0<=coat<=1:raise ValueError("Invalid wet surface parameters")
    p=_principled(material)
    _set_unlinked(p.inputs.get("Roughness"),roughness)
    _set_unlinked(p.inputs.get("Coat Weight"),coat)
    _set_unlinked(p.inputs.get("Coat Roughness"),.16)
    return material

def instance(source, collection, location):
    """Share mesh datablock instead of duplicating asset geometry."""
    if source.type!="MESH":raise ValueError("The source must be a mesh")
    obj=source.copy()
    obj.data=source.data
    collection.objects.link(obj)
    obj.location=location
    return obj

def scatter_instances(source, collection, *, count, bounds, seed=11,
                      scale_range=(1.,1.), yaw=True):
    """Deterministic linked instancing of authored foliage/props."""
    if not 0<=count<=10000:raise ValueError("Instance count must be 0..10000")
    rng=random.Random(seed);objects=[]
    lo, hi=bounds
    for i in range(count):
        item=instance(source,collection,tuple(rng.uniform(a,b) for a,b in zip(lo,hi)))
        item.name=f"{source.name} instance {i+1:04d}"
        factor=rng.uniform(*scale_range)
        item.scale=tuple(s*factor for s in source.scale)
        if yaw:item.rotation_euler.z+=rng.uniform(-math.pi,math.pi)
        objects.append(item)
    return objects

def soft_area(collection,name,location,target, *, power=300.,size=3.,color=(1.,1.,1.)):
    """Motivated area source; light size creates soft, physical penumbra."""
    data=bpy.data.lights.new(name,"AREA")
    data.energy=max(0.,power);data.size=max(.01,size);data.color=color
    ob=bpy.data.objects.new(name,data);collection.objects.link(ob)
    ob.location=location;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
    return ob

def reflection_plane(collection, name, location, *, rotation=(0,0,0),
                     influence=.35, size=5.):
    """Author a real EEVEE planar probe. It must align with a reflective plane.
    Cycles reflects geometry directly and should not use this helper.
    """
    data=bpy.data.lightprobes.new(name,"PLANE")
    data.influence_distance=max(.01,influence)
    ob=bpy.data.objects.new(name,data);collection.objects.link(ob)
    ob.location=location;ob.rotation_euler=rotation;ob.scale=(size,size,1)
    return ob

def _mesh_box(collection, name, location, dimensions):
    sx,sy,sz=(float(x)/2 for x in dimensions)
    v=[(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
       (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj);obj.location=location
    return obj

def atmosphere_box(collection, location, dimensions, *, density=.018,
                   anisotropy=.25, color=(.65,.76,.90), name="Atmosphere"):
    """A bounded scattering volume, not a scene-wide opaque fog overlay."""
    if not 0<=density<=.2 or not -.95<=anisotropy<=.95:
        raise ValueError("Use a subtle physically motivated atmosphere")
    ob=_mesh_box(collection,name,location,dimensions)
    material=bpy.data.materials.new(name+" volume")
    material.use_nodes=True;n=material.node_tree.nodes;l=material.node_tree.links
    n.clear();out=n.new("ShaderNodeOutputMaterial");vol=n.new("ShaderNodeVolumeScatter")
    _socket(vol,"Color",(*color,1.));_socket(vol,"Density",density);_socket(vol,"Anisotropy",anisotropy)
    l.new(vol.outputs["Volume"],out.inputs["Volume"])
    ob.data.materials.append(material)
    ob["filmcraft_kind"]="bounded_volume"
    return ob

def _curves(ob):
    """An object's animation curves: Blender 5 keeps them in layers, older versions on the action itself."""
    action=ob.animation_data.action
    if hasattr(action,"fcurves"):return list(action.fcurves)
    return [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]

def rain_streaks(collection, *, bounds, count=180, seed=34, speed=8.,
                 first=1,last=48,fps=24,wind=(.8,0.),material=None):
    """Real keyframed small drops, shared mesh, no flat overlaid rain.
    Generate only camera-relevant volume. Bounds constrain the start positions;
    streaks move beyond them (no teleport, no 'rain' indoors).
    """
    if not 1<=count<=1500 or last<=first or fps<=0:raise ValueError("Invalid rain setup")
    rng=random.Random(seed); lo,hi=bounds
    # Narrow square cross-section with an elongated vertical silhouette.
    source=_mesh_box(collection,"Rain drop shared geometry",(0,0,0),(.006,.006,.12))
    if material is None:
        material=pbr_material("Rain specular",(.32,.40,.48),roughness=.10,coat=.65)
    source.data.materials.append(material);source.hide_render=True;source.hide_set(True)
    falls=[]
    for i in range(count):
        pos=Vector(tuple(rng.uniform(a,b) for a,b in zip(lo,hi)))
        ob=instance(source,collection,pos);ob.name=f"Rain drop {i+1:04d}"
        ob.hide_render=False;ob.hide_set(False)
        ob.scale.z=rng.uniform(.65,1.3);ob.rotation_euler=Vector((wind[0],wind[1],-speed)).to_track_quat("Z","Y").to_euler()
        # Full trajectory authored; frame-start phase randomized so a still
        # has naturally distributed drops even while shutter is active.
        start=first-rng.randint(0,5)
        ob.keyframe_insert("location",frame=start)
        horizon=(last-start)/fps
        ob.location=pos+Vector((wind[0],wind[1],-speed))*horizon
        ob.keyframe_insert("location",frame=last)
        for fc in _curves(ob):
            for kp in fc.keyframe_points:kp.interpolation="LINEAR"
        falls.append(ob)
    return falls

def aim_camera(camera, target, *, lens=35., focus=None, fstop=4.):
    """Intentional perspective and depth-of-field rather than universal blur."""
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens=lens
    camera.data.dof.use_dof=focus is not None
    if focus is not None:
        camera.data.dof.focus_distance=max(.05,(Vector(focus)-camera.location).length)
        camera.data.dof.aperture_fstop=fstop
    return camera

def chase_camera(camera, poses, *, lens=35., fstop=5.6):
    """Authored camera follow path: iterable (frame, location, look_at, focus).
    Interpolation is real Blender keyframes; subject tracking remains explicit.
    """
    poses=list(poses)
    if len(poses)<2:raise ValueError("At least two authored camera poses required")
    if any(b[0]<=a[0] for a,b in zip(poses,poses[1:])):raise ValueError("Frames must increase")
    for frame,loc,target,focus in poses:
        camera.location=loc;aim_camera(camera,target,lens=lens,focus=focus,fstop=fstop)
        camera.keyframe_insert("location",frame=frame)
        camera.keyframe_insert("rotation_euler",frame=frame)
        if focus is not None:camera.data.dof.keyframe_insert("focus_distance",frame=frame)
    return camera

def _emission_present(scene):
    for o in scene.objects:
        if o.hide_render:continue
        for slot in o.material_slots:
            mat=slot.material
            if mat is None or not mat.use_nodes:continue
            for node in mat.node_tree.nodes:
                if node.type=="EMISSION" and node.inputs["Strength"].default_value>1.5:return True
                if node.type=="BSDF_PRINCIPLED":
                    socket=node.inputs.get("Emission Strength")
                    if socket and (socket.is_linked or socket.default_value>1.5):return True
    return False

def _glow5(scene,threshold):
    """Blender 5 keeps the compositor in a node group."""
    if scene.compositing_node_group:return True
    tree=bpy.data.node_groups.new("Filmcraft Highlight Glow","CompositorNodeTree")
    tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    layers=tree.nodes.new("CompositorNodeRLayers");glare=tree.nodes.new("CompositorNodeGlare");out=tree.nodes.new("NodeGroupOutput")
    glare.inputs["Type"].default_value="Bloom";glare.inputs["Threshold"].default_value=threshold;glare.inputs["Strength"].default_value=.55
    tree.links.new(layers.outputs["Image"],glare.inputs["Image"]);tree.links.new(glare.outputs["Image"],out.inputs["Image"])
    scene.compositing_node_group=tree
    return True

def _glow(scene,threshold):
    # Preserve existing compositor chains. Insert only in a direct layer to
    # Composite chain, and never stack extra glow nodes on repeated calls.
    scene.use_nodes=True
    if not hasattr(scene,"node_tree"):return _glow5(scene,threshold)
    ns=scene.node_tree.nodes;ls=scene.node_tree.links
    previous=ns.get("Filmcraft Highlight Glow")
    if previous:
        if hasattr(previous,"threshold"):previous.threshold=threshold
        return True
    out=next((n for n in ns if n.type=="COMPOSITE"),None)
    if out is None:return False
    link=out.inputs["Image"].links[0] if out.inputs["Image"].is_linked else None
    if not link or link.from_node.type!="R_LAYERS":return False
    src=link.from_socket;ls.remove(link)
    glow=ns.new("CompositorNodeGlare");glow.name="Filmcraft Highlight Glow"
    glow.label="Restrained luminous highlights";glow.glare_type="FOG_GLOW";glow.quality="HIGH"
    if hasattr(glow,"threshold"):glow.threshold=threshold
    ls.new(src,glow.inputs["Image"]);ls.new(glow.outputs["Image"],out.inputs["Image"])
    return True

def apply_profile(scene,name="interior", *, hdri=None,keyframed=False, bloom=True):
    if name not in PROFILES:raise ValueError("Unknown film profile")
    config=PROFILES[name];report={"profile":name,"applied":[],"conditional":[]}
    engine=scene.render.engine
    if engine=="BLENDER_WORKBENCH":
        report["conditional"].append("Workbench cannot render physical effects; use EEVEE or Cycles")
        return report
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look=config["look"]
    report["applied"].append("AgX color transform (not ACES)")
    if engine in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT") and hasattr(scene.eevee,"use_raytracing"):
        scene.eevee.use_raytracing=True
        if hasattr(scene.eevee,"use_shadows"):scene.eevee.use_shadows=True
        if hasattr(scene.eevee,"shadow_ray_count"):scene.eevee.shadow_ray_count=4
        report["applied"].append("EEVEE ray tracing (screen approximation) and soft shadows")
        if any(o.type=="LIGHT_PROBE" and o.data.type=="PLANE" for o in scene.objects):
            report["applied"].append("authored planar reflection probe")
        else:report["conditional"].append("planar reflection requires an authored probe aligned to a reflective surface")
    elif engine=="CYCLES":
        report["applied"].append("Cycles path-traced light transport and physical reflections")
    if keyframed and hasattr(scene.render,"use_motion_blur"):
        scene.render.use_motion_blur=True
        scene.render.motion_blur_shutter=config["shutter"]
        report["applied"].append("motion blur from real keyframes")
    else:report["conditional"].append("motion blur requires keyframed movement")
    if scene.world is None:scene.world=bpy.data.worlds.new("Film environment")
    scene.world.use_nodes=True
    nodes=scene.world.node_tree.nodes;links=scene.world.node_tree.links
    bg=next((n for n in nodes if n.type=="BACKGROUND"),None)
    if bg is not None and hdri is not None:
        p=Path(hdri).resolve()
        if not p.is_file() or p.suffix.lower() not in (".hdr",".exr"):raise ValueError("Select a licensed local HDR environment")
        env=nodes.get("Filmcraft HDR") or nodes.new("ShaderNodeTexEnvironment");env.name="Filmcraft HDR"
        env.image=bpy.data.images.load(str(p),check_existing=True)
        links.new(env.outputs["Color"],bg.inputs["Color"])
        report["applied"].append("HDR environment")
    elif bg is not None and name=="outdoor_day":
        sky=nodes.get("Filmcraft Sky") or nodes.new("ShaderNodeTexSky")
        sky.name="Filmcraft Sky";sky.sky_type="NISHITA" if "NISHITA" in sky.bl_rna.properties["sky_type"].enum_items.keys() else "MULTIPLE_SCATTERING";sky.sun_elevation=.55;sky.sun_rotation=1.1
        links.new(sky.outputs["Color"],bg.inputs["Color"])
        bg.inputs["Strength"].default_value=config["world_strength"]
        report["applied"].append("Nishita atmospheric sky")
    elif name=="rain_dusk" and bg is not None and not bg.inputs["Color"].is_linked:
        bg.inputs["Color"].default_value=(.08,.12,.21,1.)
        bg.inputs["Strength"].default_value=config["world_strength"]
        report["applied"].append("restrained dusk environment")
    # No automatic fog/precipitation in interior or closeup profiles.
    if any(o.get("filmcraft_kind")=="bounded_volume" for o in scene.objects):
        report["applied"].append("authored bounded atmospheric scatter")
    if bloom and _emission_present(scene):
        if _glow(scene,config["glare"]):report["applied"].append("restrained luminous highlight glow")
        else:report["conditional"].append("existing compositor needs explicit highlight glow connection")
    report["conditional"] += ["material-specific PBR/normal/coat","instancing and controlled weather when authored"]
    # Native AgX label remains honest; ACES requires a separately installed
    # OCIO configuration, never just a renamed display transform.
    return report
