"""Original Storyline Merv comedy benchmark; native Blender scene + 4-shot animatic.
Original narration retained from Storyline Pocket Marius audition (attribution in README).
No protected art/audio, no network or paid dependencies.
"""
import bpy, os, sys, math, random
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
R=Path(os.environ.get('STORYLINE_PROJECT_ROOT',D.parent/'base' if (D.parent/'base/assets/poly-cast').is_dir() else D.parents[2]))
sys.path.insert(0,str(R/'assets/poly-cast'))
from merv import append_character,apply_pose,controls
ASSET=R/'assets/poly-cast/Merv_lowpoly.blend'
random.seed(42)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
def rgb(h):
    a=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a)+(1,)
def mat(n,h,r=.62,m=0,tex=0,em=0):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=rgb(h);p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=a.diffuse_color;p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
    if em:p.inputs['Emission Color'].default_value=a.diffuse_color;p.inputs['Emission Strength'].default_value=em
    if tex:
        n=a.node_tree.nodes;l=a.node_tree.links;noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=tex;noise.inputs['Detail'].default_value=2
        tc=n.new('ShaderNodeTexCoord');l.new(tc.outputs['Object'],noise.inputs['Vector']);ramp=n.new('ShaderNodeValToRGB');v=a.diffuse_color
        ramp.color_ramp.elements[0].color=tuple(.83*q for q in v[:3])+(1,);ramp.color_ramp.elements[1].color=tuple(min(1,1.17*q) for q in v[:3])+(1,)
        l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color']);bu=n.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.12;bu.inputs['Distance'].default_value=.008;l.new(noise.outputs['Fac'],bu.inputs['Height']);l.new(bu.outputs[0],p.inputs['Normal'])
    return a
M={
'wall':mat('Ceramic smoke','697d83',.83,0,14),'cream':mat('Ceramic ivory','f0e3c8',.8,0,27),'slate':mat('Carbon slate','30393c',.8,0,24),
'wood':mat('Toast shop maple','b47c44',.66,0,12),'dark':mat('Obsidian','18292d',.53),'blue':mat('Marine enamel','355f6d',.42,.18),
'steel':mat('Satin alloy','9aa7a4',.34,.55,37),'black':mat('Insulated polymer','1a2121',.66),'body':mat('Warm ivory appliance','d9d4bd',.39,.10),
'orange':mat('Safety copper','e88446',.43,.08),'ivory':mat('Parking letters','fbe7b8',.72),'yellow':mat('Bay pigment','e4b755',.87,0,18),'stone':mat('Fine grey concrete','566669',.9,0,22),
'road':mat('Asphalt grit','343f42',.95,0,28),'mint':mat('Display phosphor','afe7c2',.42,0,.0,.3),'red':mat('Warning phosphor','e95f41',.48,0,.0,.45),
'paper':mat('Thermal ticket','f5edda',.85),'ink':mat('Print','4f5d62',.9),'crust':mat('Golden toasted crust','b57632',.92,0,29),'bread':mat('Toasted crumb','efca86',.93,0,38),
'light':mat('Warm backlight','fff4d8',.45,0,0,1.3)
}
def box(n,loc,dim,m,bevel=.035,parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(M[m])
    if parent:o.parent=parent
    if bevel:
        b=o.modifiers.new('Authored soft edges','BEVEL');b.width=min(bevel,min(dim)*.25);b.segments=2;o.modifiers.new('Weighted planar normals','WEIGHTED_NORMAL')
    return o
def group(n,loc):
    o=bpy.data.objects.new(n,None);s.collection.objects.link(o);o.location=loc;return o
def cyl(n,loc,r,d,m,rot=None,parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=d,location=loc);o=bpy.context.object;o.name=n;o.data.materials.append(M[m])
    if rot:o.rotation_euler=rot
    if parent:o.parent=parent
    return o
FONT=Path('/usr/share/fonts/truetype/artifacts/barlow-condensed/BarlowCondensed_700Bold.ttf')
font=bpy.data.fonts.load(str(FONT)) if FONT.is_file() else None
def txt(n,val,loc,size,m,align='CENTER',parent=None,flat=False):
    d=bpy.data.curves.new(n,'FONT');d.body=val;d.align_x=align;d.size=size;d.extrude=.0006
    if font:d.font=font
    o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=((0 if flat else math.pi/2),0,0);o.data.materials.append(M[m])
    if parent:o.parent=parent
    return o
def area(n,loc,target,power,color,size):
    d=bpy.data.lights.new(n,'AREA');d.energy=power;d.color=color;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
def lights(x,kind='inside'):
    area('Broad soft key',(x-3,-4,5),(x,0,1),900,(1,.86,.72),3)
    area('Cool shape fill',(x+3,-3,3.5),(x,0,1),400,(.72,.86,1),3.7)
    area('Motivated rim',(x,2.2,4),(x,0,1),650,(1,.94,.82),2.3)
def cam(n,pos,target,lens):
    d=bpy.data.cameras.new(n);d.sensor_fit='VERTICAL';d.sensor_height=32;d.lens=lens;d.clip_end=50
    o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
def mark(n,f,c):
    m=s.timeline_markers.new(n,frame=f);m.camera=c
def slice_bread(n,loc,scale=1):
    """Original extruded bread silhouette (rounded crown, uneven corners) not an image."""
    r=group(n,loc);outline=[(-.37,-.33),(.36,-.33),(.38,.01),(.43,.16),(.34,.32),(.21,.40),(0,.44),(-.22,.41),(-.37,.30),(-.43,.16),(-.38,0)]
    def mesh(n,scale,m,y):
        npts=len(outline);v=[(x*scale,dy+y,z*scale) for dy in (-.09,.09) for x,z in outline]
        f=[tuple(range(npts)),tuple(reversed(range(npts,2*npts)))]+[(i,(i+1)%npts,(i+1)%npts+npts,i+npts) for i in range(npts)]
        mesh=bpy.data.meshes.new(n);mesh.from_pydata(v,[],f);mesh.update();o=bpy.data.objects.new(n,mesh);s.collection.objects.link(o);o.parent=r;o.data.materials.append(M[m]);return o
    a=mesh(n+' baked crust',1,'crust',0);b=mesh(n+' toasted centre',.88,'bread',-.015)
    r.scale=(scale,)*3
    for i in range(8):
        x=random.uniform(-.24,.24);z=random.uniform(-.21,.25)
        cyl('Tiny bread crumb',(x,-.115,z),random.uniform(.014,.026),.012,'crust',(math.pi/2,0,0),r)
    return r
def toaster(n,loc,scale=1,appeal=False):
    r=group(n,loc);r.scale=(scale,)*3
    box('Insulated appliance base',(0,0,.09),(1.24,.70,.18),'dark',.08,r)
    box('Rounded ceramic shell',(0,0,.48),(1.20,.65,.78),'body',.12,r)
    box('Front brushed facia',(0,-.345,.49),(1.09,.04,.55),'steel',.055,r)
    box('Display recess',(-.16,-.374,.55),(.56,.026,.27),'black',.02,r)
    txt('Appliance display','APPEAL' if appeal else 'PCN 001',(-.16,-.392,.56),.112,'mint',parent=r)
    txt('Department','PARKING CONTROL',(0,-.376,.30),.085,'dark',parent=r)
    for x in (.26,.43):
        cyl('Metal knob',(x,-.376,.56),.064,.055,'dark',(math.pi/2,0,0),r)
        cyl('Knob cap',(x,-.41,.56),.045,.027,'orange' if x>.3 else 'blue',(math.pi/2,0,0),r)
    # two real slots in top, dark inset plus surrounding metal seams
    for x in (-.28,.28):
        box('Top slot rim',(x,0,.88),(.44,.47,.04),'steel',.025,r)
        box('Dark heating channel',(x,0,.905),(.34,.37,.035),'black',.017,r)
    box('Printer slot',(0,-.371,.18),(.66,.047,.07),'black',.014,r)
    for i in range(5):box('Cooling slit',(.606,0,.37+i*.075),(.023,.30,.018),'dark',.005,r)
    return r
def ticket(n,loc,parent):
    w=.44;ny=26;vs=[];faces=[]
    def coords(L):
       return [((i/2-.5)*w,-.02-.13*j/ny-.04*math.sin(j/ny*3),-L*j/ny+.045*math.sin(j/ny*5)) for j in range(ny+1) for i in range(3)]
    vs=coords(.035)
    for j in range(ny):
      for i in range(2):
        k=j*3+i;faces.append((k,k+1,k+4,k+3))
    d=bpy.data.meshes.new(n);d.from_pydata(vs,[],faces);d.update();o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.parent=parent;o.location=loc;d.materials.append(M['paper'])
    uv=d.uv_layers.new(name='Ticket coordinates')
    for p in d.polygons:
      for li in p.loop_indices:
        i=d.loops[li].vertex_index;uv.data[li].uv=((i%3)/2,(i//3)/ny)
    m=M['paper'].copy();m.name='Ticket line print';d.materials[0]=m;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');coord=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(coord.outputs['UV'],sep.inputs[0])
    mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=11;nt.links.new(sep.outputs['Y'],mul.inputs[0]);mod=nt.nodes.new('ShaderNodeMath');mod.operation='PINGPONG';mod.inputs[1].default_value=.5;nt.links.new(mul.outputs[0],mod.inputs[0]);n=nt.nodes.new('ShaderNodeMath');n.operation='LESS_THAN';n.inputs[1].default_value=.07;nt.links.new(mod.outputs[0],n.inputs[0])
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=rgb('f5edda');mix.inputs[2].default_value=rgb('596161');nt.links.new(n.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],p.inputs['Base Color'])
    o.shape_key_add(name='Rest');key=o.shape_key_add(name='Ticket Feed')
    for i,v in enumerate(coords(.85)):key.data[i].co=v
    for f,v in ((1,0),(7,0),(16,.24),(33,1),(49,1)):
      key.value=v;key.keyframe_insert('value',frame=f)
    o.modifiers.new('Paper thickness','SOLIDIFY').thickness=.004
    return o
# SHOT 1: snack-counter kitchen with kettle, ceramic shelf and toaster issuing paper.
box('Kitchen floor',(0,0,-.13),(10,10,.24),'slate')
box('Ceramic kitchen background',(0,2.65,2.3),(10,.2,4.6),'wall',.02)
for z in (.6,1.2,1.8,2.4,3.0):
  box('Recessed grout line',(0,2.53,z),(10,.018,.018),'slate',0)
for x in (-3,-1.5,0,1.5,3):
  box('Wall vertical seam',(x,2.52,1.9),(.016,.014,3.7),'slate',0)
box('Cabinet / worktop',(0,.53,.65),(4.5,1.22,1.3),'blue',.045)
box('Maple counter',(0,.51,1.34),(4.7,1.30,.11),'wood',.045)
for x in (-1.5,-.5,.5,1.5):
  box('Inset cabinet door',(x,-.10,.64),(.93,.06,1.13),'blue',.025)
  box('Machine handle',(x,-.155,1.05),(.33,.055,.055),'steel',.022)
box('Overhead shelf',(0,2.30,2.88),(3.8,.62,.14),'wood')
for x,sz in ((-1.23,.42),(-.68,.33),(1.04,.37),(1.52,.5)):
  cyl('Ceramic canister',(x,2.26,2.98+sz/2),.17,sz,'cream')
  cyl('Canister lid',(x,2.26,3.0+sz),.18,.045,'dark')
box('Breakfast mat',(-.96,.23,1.415),(.8,.65,.025),'slate',.015)
tr=toaster('Kitchen toaster',(0,.0,1.40),1.24)
receipt=ticket('Animated physical thermal ticket',(0,-.390,.158),tr)
txt('Counter sign','BREAKFAST SERVICE',(0,2.518,2.46),.29,'ivory')
lights(0)
c1=cam('01 / hook',(-.55,-4.7,2.38),(0,.24,1.76),46)
# SHOT 2: breakfast legally in a loading bay, exterior original street.
X=15
box('Outdoor asphalt',(X,0,-.11),(12,12,.21),'road')
box('Loading bay back wall',(X,2.7,1.88),(10,.28,3.76),'stone')
box('Loading bay yellow datum',(X,2.527,.95),(10,.06,.27),'yellow',.014)
box('Loading sign carrier',(X,2.51,2.66),(3.45,.14,.76),'blue')
txt('Loading sign text','LOADING BAY',(X,2.419,2.66),.36,'ivory')
txt('Subsign','NO BREAKFAST',(X,2.419,2.40),.18,'yellow')
for x in (X-2,X+2):
  box('Bay line',(x,-.5,.009),(.12,4,.018),'yellow',.006)
for i in range(5):
  o=box('Diagonal loading marks',(X-1.4+i*.7,1.6,.009),(.11,.65,.018),'yellow',.004);o.rotation_euler.z=-.5
txt('Bay floor number','04',(X,-.94,.024),.7,'yellow',flat=True)
for x in (X-2.3,X+2.3):
  cyl('Safety bollard',(x,1.1,.5),.11,1,'orange');cyl('Dark bollard band',(x,1.1,.71),.114,.15,'black')
# plate with toast in the bay, a visual gag
cyl('Oversize breakfast plate',(X+.67,.09,.09),.54,.15,'cream')
b=slice_bread('Illegal parked toast',(X+.67,.09,.182),.84);b.rotation_euler.x=-math.pi/2
m=append_character(s,ASSET,location=(X-.74,-.42,0),heading=.19,scale=.89)
for f,p in ((49,'neutral'),(55,'incredulous'),(71,'pointing'),(83,'pointing'),(98,'incredulous')):apply_pose(m,p,f)
for f,v in ((49,.54),(68,.54),(85,.31),(98,.11)):
    c=controls(m)['head'];c.rotation_euler.z=v;c.keyframe_insert('rotation_euler',frame=f)
lights(X)
c2=cam('02 / illegal toast',(X-.20,-5.85,3.0),(X+.08,.24,1.47),35)
# SHOT 3 & 4: bureaucratic appeal desk. Same original Merv in new setting.
X=30
box('Appeal office floor',(X,0,-.12),(10,10,.24),'slate')
box('Appeal office wall',(X,2.55,2.45),(10,.2,4.9),'wall')
box('Office timber wainscot',(X,2.41,.84),(9.9,.065,1.68),'blue')
box('Office title carrier',(X,2.385,3.14),(3.66,.12,.66),'dark')
txt('Office sign','APPEALS / 01',(X,2.309,3.07),.36,'ivory')
box('Appeal counter',(X+.66,.20,.65),(2.18,1.0,1.30),'dark',.055)
box('Appeal counter top',(X+.66,.20,1.34),(2.30,1.06,.11),'wood',.05)
box('Counter rail',(X+.66,-.34,.83),(1.92,.045,.17),'blue')
txt('Counter print','EVIDENCE WINDOW',(X+.66,-.369,.80),.15,'ivory')
a=toaster('Appeal toaster',(X+.77,.13,1.40),.94,appeal=True)
m2=append_character(s,ASSET,location=(X-.83,-.38,0),heading=.31,scale=.89)
for f,p in ((97,'neutral'),(104,'pointing'),(117,'incredulous'),(127,'neutral'),(148,'incredulous'),(181,'incredulous')):apply_pose(m2,p,f)
for f,v in ((97,.30),(115,.52),(132,.25),(148,.12),(181,.07)):
 c=controls(m2)['head'];c.rotation_euler.z=v;c.keyframe_insert('rotation_euler',frame=f)
# Form 1 and Form 2 physically spring from toaster slots on final beat.
for x,angle in ((-.28,-.08),(.28,.08)):
    bread=slice_bread('Original evidence bread', (x,0,.82),.46);bread.parent=a
    bread.rotation_euler.y=angle
    for f,z in ((1,.55),(136,.55),(153,.55),(161,1.32),(166,1.18),(181,1.18)):
        bread.location.z=z;bread.keyframe_insert('location',frame=f)
    # form labels on toast surfaces
    txt('Evidence form label','FORM A' if x<0 else 'FORM B',(0,-.126,.065),.20,'ink',parent=bread)
lights(X)
c3=cam('03 / appeal',(X-.20,-5.85,2.2),(X,.20,1.65),38)
c4=cam('04 / punchline',(X+.78,-3.75,2.75),(X+.77,.12,2.32),50)
# Slow animation of the cameras, not static crops. Lens holds, modest push-in.
def drift(c,first,last,dz,dy):
    p=c.location.copy()
    c.keyframe_insert('location',frame=first);c.location=p+Vector((0,dy,dz));c.keyframe_insert('location',frame=last)
drift(c1,1,48,-.04,.17);drift(c2,49,96,-.05,.15);drift(c3,97,135,.04,.11);drift(c4,136,181,.05,.14)
for n,f,c in [('Ticket',1,c1),('Loading bay',49,c2),('Appeal',97,c3),('Two forms',136,c4)]:mark(n,f,c)
s.camera=c1
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.15,.19,.22,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.46
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(os.getenv('BENCH_SAMPLES','8'));s.cycles.use_denoising=False;s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.12
s.render.threads_mode='FIXED';s.render.threads=6;s.render.resolution_x=216;s.render.resolution_y=384;s.render.resolution_percentage=100
s.render.fps=24;s.frame_start=1;s.frame_end=181;s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.15
s.frame_set(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'toaster-ticket.blend'),compress=True)
print('BENCHMARK_NATIVE_SAVED',flush=True)
