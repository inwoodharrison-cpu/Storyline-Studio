"""Storyline / Merv's Parking Receipt — original Blender animation look-development.
Run inside Blender. No external downloads, no borrowed meshes; append original Merv.
The source asset path may be supplied with STORYLINE_MERV_ASSET.
"""
import bpy, math, os, sys, random
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parent
ASSET=Path(os.environ.get('STORYLINE_MERV_ASSET',next((x for x in [D.parent.parent/'poly-cast/Merv_lowpoly.blend',D.parent/'originals/assets/poly-cast/Merv_lowpoly.blend',D.parent/'poly-cast/Merv_lowpoly.blend'] if x.is_file()),D.parent/'originals/assets/poly-cast/Merv_lowpoly.blend')))
sys.path.insert(0,str(ASSET.parent))
from merv import append_character, apply_pose, controls
random.seed(27)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
def rgba(h):
    h=h.lstrip('#'); vals=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in vals)+(1,)
def material(name,color,rough=.5,metal=0,texture=None,emission=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');c=rgba(color)
    p.inputs['Base Color'].default_value=c;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    m.diffuse_color=c
    if emission:
        p.inputs['Emission Color'].default_value=c;p.inputs['Emission Strength'].default_value=emission
    if texture:
        scale,contrast,dist=texture
        nt=m.node_tree; n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=3;n.inputs['Roughness'].default_value=.68
        coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],n.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.20;ramp.color_ramp.elements[1].position=.8
        ramp.color_ramp.elements[0].color=tuple(v*(1-contrast) for v in c[:3])+(1,)
        ramp.color_ramp.elements[1].color=tuple(min(1,v*(1+contrast)) for v in c[:3])+(1,)
        nt.links.new(n.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(ramp.outputs['Color'],p.inputs['Base Color'])
        if dist:
            bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=dist
            nt.links.new(n.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],p.inputs['Normal'])
    return m
M={
'concrete':material('Raw aggregate / procedural','626765',.91,texture=(8,.23,.055)),
'road':material('Fine grit floor / procedural','38484d',.89,texture=(18,.25,.022)),
'wall':material('Warm masonry / procedural','7d817f',.83,texture=(5,.13,.035)),
'steel':material('Satin powder coating / procedural','233a43',.34,.55,texture=(33,.13,.004)),
'panel':material('Anodised aluminium','899a9e',.32,.72,texture=(47,.10,.002)),
'dark':material('Carbon-black rubber','202b2d',.6),
'white':material('Parking signage ivory','e8e1c8',.67),
'orange':material('Parking signal copper','dd783b',.42,.1),
'paint':material('Worn parking paint','cca854',.87,texture=(16,.18,.003)),
'blue':material('Marine enamel','386977',.48,.25),
'screen':material('Kiosk glass charcoal','0e252b',.16,.25),
'led':material('Status LCD diffuse','f3d69c',.35,0,emission=.58),
'green':material('Status verified green','8bdaa5',.42,0,emission=.40),
'light':material('Ceiling luminaire','ffe4c4',.32,0,emission=3),
'paper':material('Thermal paper','f6eddb',.76,texture=(26,.04,.002)),
'ink':material('Thermal print','42484a',.86),
}
def assign(o,mat):
    if mat:o.data.materials.append(M[mat] if isinstance(mat,str) else mat)
    return o
def box(name,loc,dim,mat,bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    assign(o,mat)
    if bevel:
        b=o.modifiers.new('Machined softened edges','BEVEL');b.width=bevel;b.segments=2
        n=o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    return o
def cyl(name,loc,r,depth,mat,vertices=20,rotation=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
    o=bpy.context.object;o.name=name
    if rotation:o.rotation_euler=rotation
    assign(o,mat);return o
def text(name,body,loc,size,mat,align='LEFT'):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.size=size;d.align_x=align
    d.extrude=.0007;d.space_character=1.05
    f=Path('/usr/share/fonts/truetype/artifacts/barlow-condensed/BarlowCondensed_700Bold.ttf')
    if f.is_file():d.font=bpy.data.fonts.load(str(f))
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(math.pi/2,0,0)
    assign(o,mat);return o
# Set: two-tone brutalist parking station, recessed signage, bay stripe, conduit runs.
box('Polished concrete slab',(0,0,-.17),(13,10,.32),'road',.02)
box('Back wall',(0,3.7,2.55),(13,.40,5.1),'wall',.02)
box('Painted architectural datum',(0,3.46,1.12),(12.9,.06,.72),'blue',.015)
box('Kerb plinth',(0,3.05,.10),(12.8,.52,.20),'concrete',.035)
# Displaced granite kerb facing geometry (real vertex deformation across surface).
verts=[];faces=[];nx=80;nz=6
for j in range(nz+1):
    for i in range(nx+1):
        x=-6.4+i*12.8/nx; z=.015+j*.17/nz
        y=2.78-(.006+random.random()*.014 if 0<j<nz and 0<i<nx else 0)
        verts.append((x,y,z))
for j in range(nz):
    for i in range(nx):
        a=j*(nx+1)+i;faces.append((a,a+1,a+1+nx+1,a+nx+1))
mesh=bpy.data.meshes.new('Kerb deformed mesh');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('Granite kerb / actual geometry displacement',mesh);s.collection.objects.link(o);assign(o,'concrete')
for x in (-4.8,4.8):
    box('Load-bearing pilaster',(x,3.18,2.45),(.54,.81,4.9),'concrete',.055)
    box('Safety band',(x,2.739,.78),(.55,.04,.64),'orange',.012)
    for z in (.54,.82):
        b=box('Dark marking',(x,2.712,z),(.53,.026,.11),'dark',.006)
        b.rotation_euler.y=.24
for z in (2.8,4.35):
    cyl('Conduit', (0,3.36,z),.052,12.4,'panel',12,(0,math.pi/2,0))
    for x in (-3.3,-1.1,1.1,3.3):box('Conduit strap',(x,3.34,z),(.12,.09,.16),'dark',.01)
box('Overhang ceiling',(0,1.52,4.97),(12.7,4.3,.25),'concrete',.04)
for x in (-3,0,3):
    box('Structural ceiling beam',(x,1.55,4.65),(.22,4.1,.34),'concrete',.04)
    box('Recessed strip luminaire',(x+.2,.95,4.60),(.15,1.9,.05),'dark',.025)
    box('Diffuse panel',(x+.2,.95,4.565),(.115,1.82,.025),'light',.01)
for x in (-2.15,2.26):
    box('Parking boundary stripe',(x,-.1,.004),(.105,5.8,.009),'paint',.006)
for k in range(5):
    box('Crosswalk stripe',(-4.7+k*.58,-1.65,.006),(.29,.75,.014),'white',.006)
# Recessed graphic signage / wayfinding. Original fictional station only.
box('Garage sign carrier',(0,3.39,3.73),(4.55,.19,.78),'steel',.055)
text('Parking mark','P',(-2.04,3.271,3.47),.48,'white')
text('Sign / upper','EXIT • SECTOR 04',(-1.43,3.27,3.71),.30,'white')
text('Sign / lower','PAY AT STATION',(-1.43,3.27,3.46),.18,'led')
# ticket station on right: asymmetric hardware, actual slot, display, reader, fasteners.
cx=.83
box('Kiosk foot',(cx,.45,.10),(1.30,.92,.20),'steel',.1)
box('Kiosk body',(cx,.52,1.43),(1.14,.75,2.48),'steel',.10)
box('Bronze signal border',(cx,.133,2.04),(1.08,.055,1.00),'orange',.04)
box('Kiosk graphite face',(cx,.086,1.95),(.98,.065,.79),'screen',.035)
box('LCD screen inlay',(cx,.042,2.06),(.85,.016,.47),'dark',.015)
text('Device label','PARKMATE / 04',(cx-.41,.025,2.42),.113,'white')
text('LCD / row 1','TOTAL',(cx-.36,.026,2.18),.12,'green')
text('LCD / amount','£ 2.80',(cx-.36,.025,1.98),.185,'led')
# card reader location
box('Metal reader plate',(cx-.15,.093,1.29),(.40,.12,.21),'panel',.045)
box('Contactless pad',(cx-.15,.017,1.29),(.31,.032,.125),'dark',.017)
for r in (.029,.049):
    o=cyl('NFC circular icon',(cx-.15,-.003,1.29),r,.012,'orange',16,(math.pi/2,0,0))
box('Receipt output',(cx+.19,.05,1.64),(.48,.083,.115),'dark',.023)
box('Paper extraction shade',(cx+.19,.003,1.672),(.44,.026,.025),'panel',.008)
for dx in (-.44,.44):
    for z in (.38,2.64):
        cyl('Service captive screw',(cx+dx,.141,z),.024,.034,'panel',10,(math.pi/2,0,0))
for i in range(4):box('Cooling grille',(cx+.578,.56,1.05+i*.1),(.02,.34,.029),'dark',.012)
# Bollards: clear depth and machine context.
for x,y in ((1.83,.52),(2.0,1.63)):
    cyl('Safety bollard',(x,y,.65),.10,1.3,'orange')
    cyl('Bollard collar',(x,y,1.05),.104,.15,'dark')
    cyl('Bollard base',(x,y,.05),.19,.10,'panel',16)
# Thermal paper ribbon (deformed actual mesh, keyframed shape keys); printer
# slot anchored, length increases; final paper pools in a wavy curl.
W=.34;NX=8;NY=72
def curve(t,L):
    u=t*L
    z=1.625-min(1.47,u)+max(0,u-1.47)*.05
    y=-.05-(.10*math.sin(u*2.4) if u<1.47 else .02+max(0,u-1.47)*.56)
    if u>1.47:
        z=.16+.045*math.sin((u-1.47)*10)
    return y,z
def paper_coords(L):
    return [(cx+.19+(i/NX-.5)*W, *curve(j/NY,L)) for j in range(NY+1) for i in range(NX+1)]
vs=paper_coords(.035);fs=[]
for j in range(NY):
    for i in range(NX):
        a=j*(NX+1)+i;fs.append((a,a+1,a+NX+2,a+NX+1))
pm=bpy.data.meshes.new('Receipt ribbon mesh');pm.from_pydata(vs,[],fs);pm.update()
paper=bpy.data.objects.new('Animated printed receipt',pm);s.collection.objects.link(paper);assign(paper,'paper')
uv=pm.uv_layers.new(name='Receipt UV')
for poly in pm.polygons:
    for li in poly.loop_indices:
        vi=pm.loops[li].vertex_index;uv.data[li].uv=((vi%(NX+1))/NX,(vi//(NX+1))/NY)
# Each thermal print line generated in shader from the actual UV mapping.
nt=M['paper'].node_tree;p=nt.nodes.get('Principled BSDF')
uvn=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uvn.outputs['UV'], sep.inputs[0])
mult=nt.nodes.new('ShaderNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=28;nt.links.new(sep.outputs['Y'],mult.inputs[0])
ping=nt.nodes.new('ShaderNodeMath');ping.operation='PINGPONG';ping.inputs[1].default_value=.5;nt.links.new(mult.outputs[0],ping.inputs[0])
less=nt.nodes.new('ShaderNodeMath');less.operation='LESS_THAN';less.inputs[1].default_value=.085;nt.links.new(ping.outputs[0],less.inputs[0])
pad=nt.nodes.new('ShaderNodeMath');pad.operation='PINGPONG';pad.inputs[1].default_value=.5;nt.links.new(sep.outputs['X'],pad.inputs[0])
gt=nt.nodes.new('ShaderNodeMath');gt.operation='GREATER_THAN';gt.inputs[1].default_value=.10;nt.links.new(pad.outputs[0],gt.inputs[0])
mixmask=nt.nodes.new('ShaderNodeMath');mixmask.operation='MULTIPLY';nt.links.new(gt.outputs[0],mixmask.inputs[0]);nt.links.new(less.outputs[0],mixmask.inputs[1])
mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[1].default_value=rgba('f6eddb');mix.inputs[2].default_value=rgba('454647');nt.links.new(mixmask.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],p.inputs['Base Color'])
paper.shape_key_add(name='Rest / paper edge')
key=paper.shape_key_add(name='Long receipt')
for i,v in enumerate(paper_coords(2.75)):key.data[i].co=v
for f,val in ((1,0),(8,0),(13,.08),(35,1),(72,1)):
    key.value=val;key.keyframe_insert('value',frame=f)
solid=paper.modifiers.new('Thermal paper thickness','SOLIDIFY');solid.thickness=.005
# Merv (actual preserved original character) gets bespoke acting keyframes.
root=append_character(s,ASSET,location=(-.68,-.43,0),heading=.20,scale=.88)
for f,pose in [(1,'neutral'),(8,'neutral'),(17,'pointing'),(21,'pointing'),(32,'incredulous'),(41,'incredulous'),(49,'neutral'),(57,'neutral'),(72,'incredulous')]:
    apply_pose(root,pose,f)
c=controls(root)
# Look at the paper and the camera; direct distinct eye and head actions.
for f,h,g in [(1,.32,.035),(12,.41,.047),(21,.35,.04),(30,.44,.045),(35,.39,.03),(42,.24,.02),(50,.04,.00),(63,-.05,-.025),(72,-.10,-.01)]:
    c['head'].rotation_euler.z=h;c['head'].keyframe_insert('rotation_euler',frame=f)
    for side in ('L','R'):
        p=c['pupil.'+side]; p.location.x=g;p.keyframe_insert('location',frame=f)
# Subtle geometry-aware ambient occlusion on the floor, around feet and kiosk.
nt=M['road'].node_tree;bsdf=nt.nodes.get('Principled BSDF')
base=bsdf.inputs['Base Color']; old=base.links[0].from_socket
ao=nt.nodes.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.44;ao.samples=8
amix=nt.nodes.new('ShaderNodeMixRGB');amix.blend_type='MULTIPLY';amix.inputs[0].default_value=.20
nt.links.new(old,amix.inputs[1]);nt.links.new(ao.outputs['AO'],amix.inputs[2]);nt.links.new(amix.outputs[0],base)
# Environmental lighting: grounded warm key, cool low fill, rim, bounced broad area shadows.
def area(name,loc,target,energy,color,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=rgba(color)[:3];d.shape='DISK';d.size=size
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
area('Large cinema key',(-3.5,-3.8,5.2),(0,0,1.2),1050,'ffe4c7',3.1)
area('Cool ambient bounce',(3.4,-2.9,3.5),(0,0,1.2),340,'d5e8ff',3.8)
area('High backlight',(-.4,2.6,4.34),(0,0,1.2),725,'fff2d2',2.6)
area('Wall separation',(2,1.65,4.35),(0,3.4,2.1),280,'c8e6ff',2.0)
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=rgba('7e8fa1');s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
# Shot 1: wide enough for context, then shot 2: receipt insert, shot 3: character payoff.
def cam(name,pos,target,lens):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    d.sensor_fit='VERTICAL';d.sensor_height=32;d.lens=lens;d.clip_end=100
    return o
a=cam('01 | Parking transaction',(.0,-6.7,2.58),(.14,.2,1.65),34)
b=cam('02 | Thermal paper reveal',(2.72,-4.0,2.15),(1.02,.12,1.42),45)
d=cam('03 | Merv payoff',(-.68,-4.05,1.86),(-.65,-.40,1.59),57)
for name,f,camob in [('Transaction',1,a),('Printer',22,b),('Reaction',43,d)]:
    mark=s.timeline_markers.new(name,frame=f);mark.camera=camob
s.camera=a;s.frame_start=1;s.frame_end=72;s.render.fps=24
s.render.engine=os.environ.get('STORYLINE_ENGINE','CYCLES')
if s.render.engine=='CYCLES':
    s.cycles.samples=int(os.environ.get('STORYLINE_SAMPLES','12'));s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.08;s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
else:s.eevee.taa_render_samples=int(os.environ.get('STORYLINE_SAMPLES','12'))
# Use Cycles geometry-aware contact shadows? EEVEE's shadow maps with near-field
# occlusion via GI and contact shadows; avoid falsely claiming a separate SSAO pass.
if hasattr(s.eevee,'use_shadow_jitter'):s.eevee.use_shadow_jitter=True
s.render.resolution_x=int(os.getenv('STORYLINE_WIDTH','450'));s.render.resolution_y=int(os.getenv('STORYLINE_HEIGHT','800'));s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.threads_mode='FIXED';s.render.threads=6
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.10
s.render.filepath=str(D/'frames'/'frame-')
bpy.context.preferences.filepaths.save_version=0;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'merv-parking-receipt.blend'),compress=True)
for frame in (8,35,57):
    s.frame_set(frame);s.render.filepath=str(D/f'proof-{frame:03}.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED_PROOF',frame,flush=True)
