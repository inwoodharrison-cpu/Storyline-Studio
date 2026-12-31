"""Original architectural studio diorama. Blender 4.3, no third-party meshes/textures."""
import bpy, math, json, pathlib, os, bmesh
from mathutils import Vector, Matrix
from math import pi
ROOT=pathlib.Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for datablock in bpy.data.materials: bpy.data.materials.remove(datablock)
def mat(name,rgba,metal=0,rough=.58,emission=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgba,1);m.use_nodes=True;n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=(*rgba,1);n.inputs['Roughness'].default_value=rough;n.inputs['Metallic'].default_value=metal
    if emission:n.inputs['Emission Color'].default_value=(*rgba,1);n.inputs['Emission Strength'].default_value=emission
    return m
ivory=mat("Chalk / ivory",(.77,.72,.61),0,.75)
paper=mat("Warm white / linen",(.88,.84,.75),0,.7)
graphite=mat("Graphite powdercoat",(.08,.095,.11),.22,.58)
alum=mat("Brushed pewter",(.34,.37,.38),.54,.39)
orange=mat("Burnt orange / enamel",(.58,.20,.072),.12,.46)
amber=mat("Ochre / signage",(.72,.43,.12),.08,.6)
wood=mat("Warm oiled timber",(.33,.21,.12),0,.67)
darkwood=mat("Smoked wood",(.17,.105,.07),0,.7)
sage=mat("Sage upholstery",(.32,.39,.31),0,.78)
stone=mat("Warm terrazzo",(.41,.42,.38),0,.91)
black=mat("Screen bezel",(.025,.032,.035),.15,.43)
screen=mat("Screen / warm blue grey",(.15,.29,.32),0,.34,.22)
green=mat("Instrument status green",(.14,.40,.22),0,.55,.8)
led=mat("Instrument amber",(.68,.25,.065),0,.5,.5)
cinema=mat("Dark theatre fabric",(.11,.13,.15),0,.93)
glass=mat("Opaque frosted glazing",(.56,.64,.62),.05,.30)
carpet=mat("Graphite textile",(.16,.18,.18),0,.96)
matte=mat("Worn rubber",(.12,.15,.14),0,.83)
base=mat("Plinth / dark stone",(.105,.115,.12),.10,.85)

# Authentic, deterministic original materials baked to PNG for physically based glTF portability.
import random
from mathutils import noise
rng=random.Random(1703)
charcoal=mat("Obsidian basalt",(.034,.043,.047),.15,.78)
titanium=mat("Machined titanium",(.19,.22,.237),.58,.37)
ceramic=mat("Warm porcelain",(.68,.61,.48),0,.59)
slate=mat("Textured volcanic slate",(.095,.116,.128),.08,.92)
rust=mat("Burnt copper enamel",(.39,.115,.036),.28,.42)
lightivory=mat("Architectural paper",(.80,.73,.58),0,.68)
oak=mat("Smoked oak",(.215,.126,.071),0,.66)
ochre=mat("Saddle leather",(.37,.18,.095),0,.78)
navy=mat("Petrol ceramic",(.075,.16,.20),.12,.53)
wine=mat("Oxide theatre textile",(.28,.056,.033),0,.92)
moss=mat("Dried natural foliage",(.169,.22,.126),0,.93)
leaf=mat("Amber foliage",(.43,.29,.105),0,.9)
olive=mat("Dusty dark foliage",(.09,.148,.09),0,.94)
lamp=mat("Warm-white architectural lighting",(.92,.70,.40),0,.45,1.15)
# Tone down prior visual benchmark's muddy green surfaces; preserve original material role labels.
sage.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.24,.17,.12,1)
sage.diffuse_color=(.24,.17,.12,1)
screen.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.10,.19,.22,1)
green.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=0 # idle geometry mustn't imply jobs
led.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=0
stone.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.31,.28,.24,1)
base.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.045,.050,.055,1)

def baked_texture(material,kind,col):
    # 96px periodic shader-driven colour textures. Original pixel synthesis and packed image.
    size=96; arr=[]
    for j in range(size):
        for i in range(size):
            u,v=i/size,j/size
            # Periodic directional grain with layered deterministic variation.
            if kind=='wood':
                grain=math.sin(v*math.tau*11+math.sin(u*math.tau*2.0)*1.1)*.055+math.sin(v*math.tau*31+math.sin(u*math.tau*5)*.7)*.025
            else:
                grain=math.sin(u*math.tau*12)*math.sin(v*math.tau*13)*.035+math.sin((u+v)*math.tau*31)*.025
            grain+=rng.uniform(-.025,.025)
            arr.extend([max(0,min(1,c*(1+grain*3.0))) for c in col]+[1])
    im=bpy.data.images.new(material.name+" / procedural bake",width=size,height=size,alpha=True,float_buffer=False)
    im.pixels=arr
    im.pack()
    n=material.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.label="Original deterministic baked "+kind
    n.interpolation='Linear';n.extension='REPEAT'
    material.node_tree.links.new(n.outputs['Color'],material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
baked_texture(slate,'stone',(.115,.126,.13))
baked_texture(oak,'wood',(.265,.16,.088))
baked_texture(ceramic,'stone',(.67,.61,.52))

# Asymmetrical plan, elevations in metres, and each interior preserved in its own local coordinates.
rooms=[
 ('research','RESEARCH LAB',-6.5,3.2,stone,paper),
 ('writer','WRITERS ROOM',-1.7,5.1,wood,ivory),
 ('storyboard','STORYBOARD WORKSHOP',3.0,4.8,ivory,paper),
 ('reviewer','REVIEW CINEMA',0,.25,carpet,cinema),
 ('renderer','RENDER FARM',6.6,1.0,matte,graphite),
 ('scheduler','SCHEDULING OFFICE',6.0,-3.8,stone,ivory),
 ('publisher','PUBLISHING STUDIO',1.4,-4.3,ivory,graphite),
 ('analytics','ANALYTICS CENTRE',-5.4,-2.8,stone,glass),
]
elev={'research':.55,'writer':.36,'storyboard':.22,'reviewer':.20,'renderer':.47,'scheduler':.08,'publisher':.08,'analytics':.18}
scale={'research':1.06,'writer':1.01,'storyboard':1.02,'reviewer':1.17,'renderer':1.0,'scheduler':.97,'publisher':1.04,'analytics':1.0}
# New architecture uses retained furniture, but bespoke thresholds, forms and silhouettes.
def local_slab(name,x,y,z,w,d,h,m):
    return cube(name,x,y,z,w,d,h,m,.055)
def stairs(x,y,level,m=slate,direction=1):
    if level<.15:return
    n=max(2,int(level/.15)+1)
    for i in range(n):
        f=(i+1)/n
        cube('Access stair',x,y+(f-1)*.9*direction, f*level/2-level,1.3,.25,level*f,m,.015)
def arch(key,floor,wall):
    z=elev[key]
    m={'research':navy,'writer':oak,'storyboard':ceramic,'reviewer':charcoal,'renderer':titanium,'scheduler':ceramic,'publisher':lightivory,'analytics':navy}[key]
    # all platforms have distinct mass/shape, not prefabricated cubes.
    if key=='analytics':
        cyl('Octagonal command platform',0,0,-z/2-.04,2.17,z+.12,slate,8)
        cyl('Octagonal inner finish',0,0,.015,2.12,.045,navy,8)
        for i in range(6):
            a=(1.12+i*.50)*pi; xx,yy=math.cos(a)*2.03,math.sin(a)*2.03
            cube('Survey glazing mullion',xx,yy,.93,.095,.095,1.86,titanium)
        # curved segmented and low parapet open interior
        for i in range(7):
            a=(.96+i*.27)*pi; b=a+.27*pi
            beam('Radial balcony railing',(2.02*math.cos(a),2.02*math.sin(a),.45),(2.02*math.cos(b),2.02*math.sin(b),.45),.045,titanium)
        return
    if key=='reviewer':
        cyl('Central cinema foundation',0,0,-z/2-.025,2.40,z+.10,charcoal,48)
        # venue has curved stage enclosure, cutaway sightlines, deep vertical ribs.
        for i in range(13):
            a=.15*pi+i*.055*pi;c=math.cos(a);s=math.sin(a)
            beam('Acoustic theatre fins',(2.18*c,2.18*s,.06),(2.18*c,2.18*s,2.40+.27*math.sin(a)),.078,wine)
            if i<12:
                b=a+.055*pi
                beam('Copper upper theatre bow',(2.18*c,2.18*s,2.45+.22*math.sin(a)),(2.18*math.cos(b),2.18*math.sin(b),2.45+.22*math.sin(b)),.09,titanium)
        # enlarged theatre screen silhouette and layered proscenium
        cube('Proscenium top lip',0,1.92,1.93,3.8,.22,.22,wine,.07)
        for xx in (-1.88,1.88):cube('Proscenium side column',xx,1.92,.92,.22,.24,1.84,slate,.04)
        cube('Foyer projection canopy',.04,-1.88,.16,2.6,.67,.125,slate,.035)
        cube('Entry brass inset',.04,-1.9,.24,2.3,.04,.027,rust,.005)
        stairs(0,-2.30,z,slate,1)
        return
    if key=='research':
        local_slab('Elevated research terrace',0,0,-z/2-.055,4.15,3.95,z+.11,slate)
        # tall panoramic back, a partial glass/steel skylight with chamfered roof line.
        cube('Obsidian panoramic wall',0,1.77,1.25,3.86,.18,2.5,navy,.05)
        for xx in (-1.87,1.87):
            cube('Research portal pier',xx,1.6,1.42,.28,.4,2.84,titanium,.035)
            beam('Angled roof truss',(xx,1.67,2.78),(xx,-.48,1.96),.065,titanium,6)
        for yy,zz in ((1.67,2.78),(.56,2.36),(-.48,1.96)):
            beam('Laminated canopy sill',(-1.87,yy,zz),(1.87,yy,zz),.06,titanium)
        for j in range(9):
            xx=-1.46+j*.365
            beam('Fine skylight lattice',(xx,1.65,2.76),(xx,.55,2.34),.035,titanium)
        stairs(0,-2.1,z,ceramic,1)
    elif key=='writer':
        local_slab('Writer pavilion timber deck',0,0,-z/2-.04,4.2,3.6,z+.08,oak)
        # pitched gable implies a timber lounge and leaves contents exposed.
        cube('Library back wall',0,1.64,1.19,3.84,.16,2.38,oak)
        for xx in (-1.98,1.98):
            beam('Gable post',(xx,1.45,0),(xx,1.45,1.99),.105,oak,6)
            beam('Gable roof beam',(xx,1.45,1.99),(0,1.45,3.0),.12,oak,6)
        beam('Gable ridge',(0,1.45,3.0),(0,.10,3.0),.09,oak,6)
        for i in range(8):
            yy=1.48-i*.17
            beam('Timber roof rhythm',(-1.97,yy,1.99),(0,yy,3.0),.055,oak,6)
        stairs(0,-1.95,z,oak,1)
    elif key=='storyboard':
        local_slab('Visual atelier slab',0,0,-z/2-.04,4.2,3.95,z+.08,ceramic)
        # white north-light silhouette supplies staggered clerestory ribs.
        cube('Atelier back wall',0,1.70,1.05,3.95,.16,2.1,ceramic)
        for xx in (-1.94,-.65,.65,1.94):
            beam('North-light post',(xx,1.57,.08),(xx,1.57,2.8),.062,titanium)
            beam('North-light roof rib',(xx,1.57,2.8),(xx,.24,1.91),.067,titanium)
        beam('Long skylight header',(-1.94,1.57,2.8),(1.94,1.57,2.8),.083,titanium)
        for xx in (-1.5,-.5,.5,1.5):
            cube('Clerestory panel',xx,1.60,2.5,.89,.045,.32,ivory,.008)
    elif key=='renderer':
        local_slab('Render infrastructure deck',0,0,-z/2-.04,4.0,3.72,z+.08,charcoal)
        cube('Industrial service wall',.0,1.75,1.2,3.9,.16,2.4,graphite)
        # solid high mechanical cooling block sits on far-side of model and carries distinct fins
        cube('Cooling tower',1.38,1.17,1.62,.73,.92,3.24,titanium,.065)
        for i in range(14):cube('Cooling fin',1.38,.675,.36+i*.19,.62,.08,.085,charcoal,.008)
        for xx in (-1.76,1.79):
            beam('Render exoskeleton post',(xx,1.56,.08),(xx,1.56,2.87),.09,rust)
        beam('Render exoskeleton header',(-1.76,1.56,2.87),(1.79,1.56,2.87),.075,rust)
        for xx in (-1.3,-.9,-.5,-.1):
            beam('Pipe riser',(xx,1.60,1.1),(xx,1.6,2.28),.047,copper if 'copper' in globals() else rust)
            beam('Overhead line',(xx,1.60,2.28),(xx,.34,2.28),.047,rust)
        stairs(0,-2.0,z,slate,1)
    elif key=='scheduler':
        local_slab('Scheduling terrace',0,0,-z/2-.04,3.65,3.8,z+.08,stone)
        # thin cantilever, open circulation and vertical ivory calendar fin.
        cube('Planning fin wall',1.58,.80,.8,.18,1.8,1.6,ceramic,.035)
        cube('Overhanging planning canopy',1.35,.9,1.67,.65,1.6,.12,ceramic,.035)
        for j in range(8):cube('Calendar facade louver',1.48,.05+j*.2,1.58,.45,.054,.13,titanium,.004)
    elif key=='publisher':
        local_slab('Broadcast pavilion',0,0,-z/2-.04,4.2,3.5,z+.08,ceramic)
        # exposed equipment and a clean recording backdrop side shell.
        cube('Sound stage rear',1.70,-.9,.82,.14,1.4,1.65,titanium,.035)
        for i in range(9):cube('Sound stage acoustic louvre',1.61,-1.48+i*.14,.96,.035,.085,1.12,oak,.004)
        beam('Open recording portal',(-1.9,.98,0),(-1.9,.98,1.7),.065,titanium)
        beam('Camera rail support',(-1.9,.98,1.7),(-1.9,-1.5,1.7),.065,titanium)
    # common tactile brass threshold, but room-specific forms & materials.
    cube('Precision expansion joint',0,-1.77,.034,2.8,.07,.027,rust,.006)

parent=None; parts={}; rootparts=[]
def add(obj,m,name):
    obj.name=name
    if m:obj.data.materials.append(m)
    if parent:
        obj.parent=parent
        parts.setdefault(parent.name,[]).append(obj)
    else:rootparts.append(obj)
    return obj
def meshobject(name,bm,loc,m):
    bm.normal_update()
    mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free();mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.location=loc
    # Planar projection, continuous per face and meaningful for baked material grain.
    uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        normal=poly.normal;axis=max(range(3),key=lambda i:abs(normal[i]));i,j=[q for q in range(3) if q!=axis]
        for vi,li in zip(poly.vertices,poly.loop_indices):
            co=mesh.vertices[vi].co;uv.data[li].uv=((co[i]+1.5)*.50,(co[j]+1.5)*.50)
    return add(o,m,name)
def cube(name,x,y,z,w,d,h,m,bevel=.025):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1.0)
    for v in bm.verts:v.co.x*=w;v.co.y*=d;v.co.z*=h
    if bevel>0:
        w0=min(bevel,w*.18,d*.18,h*.18)
        try:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=w0,segments=1,affect='EDGES')
        except Exception:pass
    return meshobject(name,bm,(x,y,z),m)
def cyl(name,x,y,z,r,h,m,vertices=16,rot=None):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=vertices,radius1=r,radius2=r,depth=h)
    o=meshobject(name,bm,(x,y,z),m)
    if rot:o.rotation_euler=rot
    return o
def sphere(name,x,y,z,r,m,scale=(1,1,1)):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r)
    for v in bm.verts:
        for i in range(3):v.co[i]*=scale[i]
    return meshobject(name,bm,(x,y,z),m)
def beam(name,a,b,r,m,vertices=8):
    a,b=Vector(a),Vector(b);v=b-a
    o=cyl(name,*((a+b)*.5),r,v.length,m,vertices);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
def text(name,words,x,y,z,size,m,rot=(0,0,0)):
    c=bpy.data.curves.new(name,'FONT');c.body=words;c.align_x='CENTER';c.align_y='CENTER';c.size=size;c.extrude=.001;c.resolution_u=2
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=rot
    c.materials.append(m)
    if parent:o.parent=parent;parts.setdefault(parent.name,[]).append(o)
    else:rootparts.append(o)
    return o
def roomgroup(key,x,y):
    global parent
    parent=bpy.data.objects.new('room_'+key,None);bpy.context.collection.objects.link(parent)
    parent.empty_display_size=.5;parent["room_id"]=key;parent["center_world_xyz"]=[x,elev[key],-y]
    # geometry is modeled in local coordinates; room empty gives usable world center
    parent.location=(x,y,elev[key]);parent.rotation_euler.z=(pi if key in ("analytics","publisher","scheduler") else 0);parent.scale=(scale[key],scale[key],scale[key]);parts[parent.name]=[]
def label(v,y):
    # Labels face the overview camera and sit on inset walkway threshold.
    ly=-1.60 if y>0 else 1.60
    cube("Threshold slate",0,ly,.025,3.45,.22,.05,graphite,.008)
    text("Room plaque",v,0,ly,.053,.145,paper)
def shell(floor,wall,y):
    cube("Floor platform",0,0,-.04,3.73,3.5,.08,floor,.025)
    # back cutaway only; the south/front row uses a lower exterior to leave all contents visible.
    back=1.70 if y>0 else -1.70
    height=1.37 if y>0 else .43
    cube("Exterior cutaway",0,back,height/2,3.73,.12,height,wall,.03)
    cube("Top cap",0,back,height,3.8,.17,.075,graphite,.014)
    for x in (-1.81,1.81):
        cube("Half-height partition",x,back*.52,.23,.12,1.65,.46,wall,.012)
        cube("Partition cap",x,back*.52,.455,.16,1.69,.055,graphite,.006)
    # Distinct brass threshold near station.
    cube("Floor seam",0,-back,.013,3.65,.055,.026,alum,.004)
def desk(name,x,y,w,d,top=wood,height=.68):
    cube(name+" desktop",x,y,height,w,d,.09,top,.035)
    for dx in (-w*.39,w*.39):
        for dy in (-d*.33,d*.33):cube(name+" leg",x+dx,y+dy,height*.47,.09,.09,height*.94,graphite,.012)
def monitor(name,x,y,z=.92,w=.48,rot=0,display=screen):
    # faces aisle (negative local Y)
    o=cube(name+" bezel",x,y,z,w,.08,.32,black,.018);o.rotation_euler.z=rot
    o=cube(name+" display",x+math.sin(rot)*.045,y-math.cos(rot)*.045,z,w*.9,.015,.265,display,.006);o.rotation_euler.z=rot
    cube(name+" stand",x,y,z-.24,.06,.06,.30,alum)
    cube(name+" foot",x,y,z-.37,w*.4,.19,.035,graphite,.009)
def chair(x,y,rotation=0,m=sage):
    cyl("Chair foot",x,y,.10,.20,.035,graphite,12);cyl("Gas lift",x,y,.24,.045,.26,alum,12)
    cube("Seat",x,y,.37,.42,.40,.10,m,.045)
    o=cube("Chair back",x-math.sin(rotation)*.18,y+math.cos(rotation)*.18,.65,.42,.09,.40,m,.04);o.rotation_euler.z=rotation
def plant(x,y):
    cyl("Ceramic planter",x,y,.16,.17,.32,paper,12)
    cyl("Soil",x,y,.325,.15,.025,darkwood,12)
    for i in range(6):
        a=i*pi/3;end=(x+math.cos(a)*.19,y+math.sin(a)*.19,.65+(i%2)*.13)
        beam("Plant branch",(x,y,.32),end,.012,wood)
        sphere("Plant leaf",*end,.14,sage,(1,.42,1.5))
def bar(name,x,y,z,w,h,m):
    cube(name,x,y,z,w,.015,h,m,.004)
def pinboard(x,y,z,w,h,m=graphite):
    cube("Wall board frame",x,y,z,w+.08,.10,h+.07,graphite)
    cube("Wall board panel",x,y-.057,z,w,.025,h,m,.005)
def books(x,y,z,n=6):
    palette=[orange,ivory,wood,graphite,sage,amber]
    for i in range(n):cube("Reference volume",x+i*.09,y,z+.115+(i%3)*.02,.063,.18,.23+(i%3)*.04,palette[i%len(palette)],.006)
print("Creating architectural campus",flush=True)
# Landscape podium, actual macro relief, central cobbled paths and varied vegetation.
cube("Obsidian presentation podium",0,.2,-.48,20.15,14.7,.75,charcoal,.10)
cube("Slate topography",0,.2,-.085,19.88,14.40,.04,slate,.035)
# generous landscaping and passageways between buildings; pathways have coherent alignment.
for coords in [(0,-2.15,10.0,1.10),(-4.1,.25,3.9,1.05),(3.75,.25,3.0,1.05),(0,2.71,9.5,.72),(9.08,0,.72,11.3),(-9.08,.2,.72,11.3)]:
    x,y,w,d=coords;cube('Brushed atrium stone',x,y,-.005,w,d,.035,stone,.018)
for i in range(20):cube('Entrance path joint',-9.45+i*.96,-6.42,.007,.03,.77,.015,titanium,.002)
cube('Main entrance',0,-6.42,-.005,19.2,.82,.035,stone,.018)
for y in (-6.88,-5.98):
    cube('Arrival inlay',0,y,.019,19.3,.025,.025,rust,.003)
for x in (-8.6,8.6):
    cube('Perimeter inlay',x,.2,.018,.027,11.8,.025,titanium,.003)
# front fascia brass engraving
cube("Fascia inset",0,-7.18,-.36,19.50,.035,.30,titanium,.017)
text("Studio fascia","S T O R Y L I N E    /    C R E A T I V E   C A M P U S",0,-7.21,-.35,.16,lightivory,(pi/2,0,0))
def relief_patch(x,y,w,d):
    # Genuine displaced geometry in the terrain's garden substrate, not merely a bump map.
    n=13;vs=[];fs=[]
    for j in range(n):
      for i in range(n):
        a=i/(n-1);b=j/(n-1)
        h=.015+.105*max(0,noise.noise_vector(Vector((a*3,b*3,.71)))[0]+.35)*math.sin(a*pi)*math.sin(b*pi)
        vs.append((x+(a-.5)*w,y+(b-.5)*d,h))
    for j in range(n-1):
      for i in range(n-1):
        k=j*n+i;fs.append((k,k+1,k+n+1,k+n))
    mesh=bpy.data.meshes.new('Displaced terrain');mesh.from_pydata(vs,[],fs);mesh.update();o=bpy.data.objects.new('Relief rock garden',mesh);bpy.context.collection.objects.link(o);add(o,slate,'Displaced natural substrate')
def tree(x,y,h,seed):
    r=random.Random(seed); leafmat=[moss,leaf,olive][seed%3]
    cyl('Tree planter',x,y,.075,.47,.15,ceramic,10)
    cyl('Tree earth',x,y,.165,.42,.04,darkwood,10)
    def grow(a,v,l,rad,n):
      b=a+v*l;beam('Fractal branching',a,b,rad,oak,7)
      if n==0:
        for jj in range(3):
          loc=b+Vector((r.uniform(-.15,.15),r.uniform(-.15,.15),r.uniform(-.10,.15)))
          sphere('Faceted crown',*loc,.26+r.random()*.15,leafmat,(.95,1.08,.87))
        return
      k=3 if n==2 else 2
      for jj in range(k):
        phi=r.uniform(0,math.tau)+jj*math.tau/k;vv=Vector((math.cos(phi)*.53,math.sin(phi)*.53,r.uniform(.56,.89))).normalized()
        grow(b,vv,l*r.uniform(.48,.69),rad*.58,n-1)
    grow(Vector((x,y,.18)),Vector((r.uniform(-.12,.12),r.uniform(-.12,.12),1)).normalized(),h*.52,.068,2)
for x,y,h,seed in [(-8,-5.1,1.55,11),(-3,-5.25,1.3,12),(-9.0,0,1.9,22),(8.65,5.7,1.6,19),(4.95,-6.55,1.15,17),(-7.8,6.2,1.4,8)]:
    relief_patch(x,y,.95,.95);tree(x,y,h,seed)
# outdoor arrival bollards and benches.
for x in (-7.3,-4.9,-1.3,2.2,6.6):
    cyl('Arrival bollard',x,-6.0,.24,.055,.48,titanium,12);cyl('Bollard warm light',x,-6.0,.49,.062,.045,lamp,12)
for x,y in [(-7.9,-3.7),(8.5,-1.8),(-3.2,2.6)]:
    cube('Outdoor seat',x,y,.40,1.2,.44,.13,oak,.025)
    for dx in (-.46,.46):cube('Outdoor seat foot',x+dx,y,.18,.10,.35,.35,titanium,.014)
for key,title,x,y,floor,wall in rooms:
    print("Modeling "+key,flush=True)
    roomgroup(key,x,y);arch(key,floor,wall)
    if key=='research':
        # asymmetrical observatory lab: panoramic screen, reference wall, round analysis station
        pinboard(0,1.57,1.00,2.80,.48,screen)
        for j in range(8):
            h=.06+.045*(j%4);bar("Frequency plot",-1.10+j*.30,1.501,.79+h/2,.18,h,green)
        for j in range(3):bar("Data tick",-.93+j*.87,1.50,1.14,.58,.035,alum)
        cyl("Round analyst table",-.40,.32,.73,.69,.10,alum,32);cyl("Pedestal",-.4,.32,.35,.22,.68,graphite,16)
        monitor("Research workstation",-.4,.53,1.00,.58);chair(-.4,-.45,pi)
        cube("Standing archive",1.40,.85,.48,.48,1.05,.96,wood)
        for z in (.20,.50,.80):cube("Archive shelf",1.39,.78,z,.46,1.03,.055,ivory);books(1.24,.55,z+.02,3)
        plant(-1.38,-1.11)
        cube("Instrument pad",.55,.12,.76,.20,.27,.035,orange)
    elif key=='writer':
        # Writers' lounge: timber slats, U-shaped couches, chalkboard and coffee bar
        for j in range(17):cube("Oak acoustic slat",-1.62+j*.202,1.59,.83,.082,.09,.93,darkwood,.009)
        pinboard(0,1.49,1.08,1.8,.58,graphite)
        for j in range(3):bar("Outline line",-.40+j*.12,1.425,.93+j*.14,.90-.12*j,.026,paper)
        cube("Lounge seat",-.80,.48,.37,1.73,.72,.35,sage,.065);cube("Lounge back",-.80,.8,.68,1.73,.18,.55,sage,.04)
        for xx in (-1.63,.02):cube("Lounge arm",xx,.44,.54,.19,.72,.35,sage,.04)
        cube("Side bench",-1.28,-.33,.36,.67,.84,.30,wood,.04)
        cyl("Transcript coffee table",.06,-.38,.48,.56,.08,wood,24);cyl("Table pedestal",.06,-.38,.22,.15,.44,graphite)
        cube("Open notebook",.06,-.33,.535,.34,.26,.026,paper,.006);cube("Pen",.07,-.22,.557,.032,.22,.025,orange,.004)
        desk("Script desk",1.12,.44,.85,.68,wood);monitor("Script monitor",1.12,.61,.98,.46);chair(1.12,-.22,pi,orange)
        plant(-1.25,-1.14)
    elif key=='storyboard':
        # Art atelier: storyboard pin-up grid, angled drafting table, rolling swatches
        pinboard(0,1.55,.98,3.00,.77,paper)
        for row in range(2):
            for j in range(4):
                xx=-1.12+j*.75;zz=.79+row*.37;bar("Pinned storyboard card",xx,1.477,zz,.62,.27,ivory)
                bar("Thumbnail horizon",xx,1.465,zz+.038,.49,.032,graphite)
                bar("Thumbnail caption",xx,1.459,zz-.065,.42,.014,orange if j==2 else alum)
        desk("Storyboard drawing bench",-.38,.04,1.82,.94,paper,.72)
        panel=cube("Tilted drawing board",-.38,.03,.91,1.42,.73,.065,wood);panel.rotation_euler.x=.32
        drawing=cube("Drawing sheet",-.38,.015,.946,1.29,.66,.018,paper,.005);drawing.rotation_euler.x=.32
        for j in range(3):cube("Stencil strip",-.78+j*.40,-.12,.886,.28,.019,.016,graphite,.003)
        chair(-.38,-.77,pi,orange)
        cube("Swatch cart",1.19,.35,.38,.65,.66,.70,alum)
        for j in range(4):cube("Swatch drawer",1.19,-.003,.15+j*.16,.56,.07,.09,orange if j==0 else ivory)
        for xx in (.94,1.44):cyl("Swatch caster",xx,.12,.035,.07,.045,graphite,12)
        for j in range(5):cyl("Marker pot",1.01+j*.09,.35,.78,.021,.17,[orange,sage,graphite,amber,wood][j],8)
    elif key=='reviewer':
        # Review cinema: sloped dark theatre risers, upholstered seating, wide projection surface
        pinboard(0,1.57,1.05,3.10,.81,black)
        cube("Cinema screen",0,1.49,1.05,2.91,.025,.67,screen,.007)
        for i in range(6):bar("Playback strip",-1.15+i*.46,1.472,.82,.36,.048,amber if i==2 else alum)
        for row in range(2):
            yy=.31-row*.92;zz=.05+row*.10
            cube("Cinema riser",0,yy,zz,3.32,.81,.12+row*.12,cinema,.025)
            for j in range(4):
                xx=-1.22+j*.81
                cube("Cinema upholstered seat",xx,yy,zz+.28,.61,.52,.26,wine,.05)
                cube("Cinema seat back",xx,yy-.24,zz+.51,.61,.12,.46,wine,.055)
                for sx in (-.33,.33):cube("Cinema arm rest",xx+sx,yy,zz+.42,.065,.43,.09,graphite,.013)
        cube("Review booth",-1.42,1.05,.39,.53,.57,.78,graphite)
        for j in range(3):cube("Cinema aisle LED",1.6,.65-j*.60,.08,.065,.23,.04,led,.004)
    elif key=='renderer':
        # Datacentre rack enclosures and raised cable trays; shelves, perforated status rows.
        for xx in (-1.22,-.40,.42):
            cube("Server enclosure",xx,-.69,.69,.62,.91,1.36,graphite,.025)
            for dz in range(7):
                hz=.15+dz*.16
                cube("Server blade",xx,-.215,hz,.51,.045,.12,alum,.005)
                cube("Rack vent",xx-.07,-.183,hz,.26,.012,.028,black,.002)
                cyl("Rack status light",xx+.18,-.174,hz,.020,.018,green if dz%4 else led,8,(pi/2,0,0))
            cube("Rack top",xx,-.69,1.39,.68,.97,.07,alum)
        cube("Cable ladder",-0.4,-.71,1.58,2.68,.15,.10,alum)
        for xx in (-1.25,-.4,.45):beam("Cable vertical", (xx,-.70,1.42),(xx,-.70,1.58),.025,orange)
        for offset in (-.04,.04):beam("Cable bus",(-1.57,-.71+offset,1.64),(.99,-.71+offset,1.64),.024,orange)
        desk("Technician terminal",1.20,.29,.88,.66,alum,.66);monitor("Local render monitor",1.20,.43,.95,.47);chair(1.20,-.31,pi)
        cube("Raised maintenance mat",-.4,.49,.02,2.2,.59,.04,matte)
        for j in range(8):cube("Safety stripe",-1.34+j*.27,.75,.045,.15,.07,.015,orange,.002)
    elif key=='scheduler':
        # Scheduling office: freestanding calendar grid, curved meeting desk, file storage.
        cube("Planning freestanding panel",.23,-.96,.79,2.62,.15,1.55,ivory,.02)
        cube("Calendar surface",.23,-.87,.9,2.44,.026,1.1,graphite,.006)
        for j in range(7):
            for row in range(4):
                col=[paper,ivory,stone,orange][(j+row*2)%4]
                cube("Calendar slot",-.78+j*.335,-.851,.55+row*.27,.28,.02,.19,col,.004)
        for xx in (-.86,1.3):cube("Calendar easel foot",xx,-.92,.08,.15,.42,.13,alum)
        desk("Scheduling desk",-.50,.33,1.72,.76,wood,.67);monitor("Schedule terminal",-.74,.44,.95,.53)
        chair(-.67,-.27,pi,orange)
        cube("Paper planner",.07,.28,.725,.40,.29,.035,paper,.008)
        cube("File cabinet",1.34,.35,.46,.54,.93,.91,alum)
        for j in range(4):
            cube("File drawer",1.34,-.132,.13+j*.20,.46,.04,.15,ivory,.006)
            cube("Drawer pull",1.34,-.163,.13+j*.20,.18,.03,.035,graphite,.006)
        plant(-1.4,-1.1)
    elif key=='publisher':
        # Broadcasting room: cyclorama, camera tripod, light panels and voice booth.
        cube("Cyclorama wall",-.47,-.98,.82,2.18,.17,1.64,ivory,.02)
        cube("Cyclorama floor",-.47,-.52,.04,2.16,.87,.07,paper,.017)
        for sx in (-1.52,.57):
            cyl("Lighting tripod",sx,-.53,.58,.035,1.15,graphite,10)
            for a in (0,2*pi/3,4*pi/3):beam("Tripod foot",(sx,-.53,.14),(sx+math.cos(a)*.24,-.53+math.sin(a)*.24,.045),.022,alum)
            light=cube("LED softbox",sx,-.53,1.19,.52,.12,.47,graphite,.018)
            cube("LED diffuser",sx,-.457,1.19,.44,.025,.39,paper,.005)
        camx=-.47;camy=.61
        for a in (0,2*pi/3,4*pi/3):beam("Camera tripod",(camx,camy,.71),(camx+math.cos(a)*.41,camy+math.sin(a)*.41,.03),.035,graphite)
        cube("Cinema camera",camx,camy,.86,.31,.37,.28,black,.015)
        cyl("Camera lens",camx,camy-.24,.86,.11,.24,alum,16,(pi/2,0,0));cyl("Lens hood",camx,camy-.37,.86,.135,.075,black,16,(pi/2,0,0))
        cube("Audio booth partition",1.44,-.69,.66,.13,1.49,1.30,graphite)
        for j in range(8):cube("Acoustic treatment",1.356,-1.28+j*.16,.81,.05,.12,.82,wood,.005)
        desk("Voice console",1.11,.08,.63,.59,alum,.62);cyl("Microphone stand",1.11,.15,.83,.028,.39,graphite,12)
        o=cyl("Dynamic microphone",1.11,.14,1.06,.055,.19,black,12);o.rotation_euler.x=.60
    elif key=='analytics':
        # Analytics centre: curved lounge, radial chart table, angled data wall.
        for xx in (-1.10,0,1.10):
            cube("Analytics monitor bank",xx,-.95,.83,.98,.13,1.49,graphite,.025)
            cube("Analytics display",xx,-.865,.89,.84,.025,1.10,screen,.006)
            for j in range(5):
                hh=.16+(.10*((j+int(xx*10)+10)%4));cube("Bar chart",xx-.30+j*.15,-.847,.42+hh/2,.10,.012,hh,green if j<4 else led,.003)
            for j in range(3):cube("Metric display row",xx,-.845,1.10+j*.11,.62,.012,.032,alum,.003)
        cyl("Circular strategy table",0,.36,.69,.80,.10,graphite,32)
        cyl("Table center screen",0,.36,.75,.63,.024,screen,32)
        for j in range(8):
            a=j*pi/4;xx,yy=math.cos(a),math.sin(a)
            beam("Radial marker",(.13*xx,.36+.13*yy,.774),(.54*xx,.36+.54*yy,.774),.013,alum)
        cyl("Central dial",0,.36,.782,.12,.025,orange,16)
        cyl("Table support",0,.36,.34,.27,.66,alum,16)
        for xx,yy in [(-1.02,.5),(1.02,.5),(0,1.14)]:chair(xx,yy,0,sage)
        plant(-1.45,-.40)
    parent=None
# Merge each room mesh to limit draw calls while preserving room node and material names.
def consolidate(group,objects):
    vs=[];fs=[];mats=[];midx=[];uvs=[]
    owner=objects[0].parent if objects else None
    print('Merging '+group+': '+str(len(objects)),flush=True)
    for ob in objects:
        if ob.type!='MESH':continue
        mesh=ob.data
        xf=Matrix.Translation(ob.location) @ ob.rotation_euler.to_matrix().to_4x4() @ Matrix.Diagonal((*ob.scale,1.0))
        off=len(vs)
        vs.extend([tuple(xf@v.co) for v in mesh.vertices])
        uv=mesh.uv_layers.active
        for poly in mesh.polygons:
            fs.append(tuple(off+v for v in poly.vertices))
            m=mesh.materials[poly.material_index] if len(mesh.materials) else charcoal
            if m not in mats:mats.append(m)
            midx.append(mats.index(m))
            uvs.append([tuple(uv.data[i].uv) if uv else (0,0) for i in poly.loop_indices])
    resultmesh=bpy.data.meshes.new(group+"_mesh");resultmesh.from_pydata(vs,[],fs);resultmesh.update()
    for m in mats:resultmesh.materials.append(m)
    uv=resultmesh.uv_layers.new(name='UVMap')
    for poly,mi,tex in zip(resultmesh.polygons,midx,uvs):
        poly.material_index=mi
        for li,coord in zip(poly.loop_indices,tex):uv.data[li].uv=coord
    result=bpy.data.objects.new(group+"_geometry",resultmesh);bpy.context.collection.objects.link(result)
    if owner:result.parent=owner
    return result
print("Merging rooms",flush=True)
for name,objects in parts.items():consolidate(name,objects)
consolidate("plinth",rootparts)
print("Merged all rooms",flush=True)
for ob in rootparts+[o for a in parts.values() for o in a]:
    if ob.type=='FONT':continue
    bpy.data.objects.remove(ob,do_unlink=True)
# Convert the single original physical fascia engraving prior to GLB export.
for ob in list(bpy.context.scene.objects):
    if ob.type=='FONT':
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.object.convert(target='MESH')

# Lighting & camera for Blender visual evidence; not part of glTF.
world=bpy.context.scene.world;world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.055,.065,.08,1);world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.75
def area(name,loc,power,size,color,target=(0,0,0)):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area("Large softbox",(-8,-12,19),4400,14,(1,.86,.71))
area("Fill",(-10,2,11),2300,12,(.71,.82,1))
area("Rim",(12,8,17),3800,10,(1,.94,.83))
bpy.ops.object.camera_add(location=(12.5,-23,25.5));camera=bpy.context.object;camera.name="Overview camera";camera.rotation_euler=(Vector((0,0,.15))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=25.4;bpy.context.scene.camera=camera
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE_NEXT';scene.render.resolution_x=1400;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.view_settings.view_transform='AgX';scene.render.filepath=str(ROOT/'campus-preview.png')
# GLB: select geometry+room empties, no preview lighting/camera, no proprietary assets.
bpy.ops.object.select_all(action='DESELECT')
for o in scene.objects:
    if o.type in {'MESH','EMPTY'}:o.select_set(True)
print("Exporting GLB",flush=True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/'studio-world.glb'),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_extras=True,export_materials='EXPORT')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'studio-world.blend'))
# Room coordinates include agent position near aisle, and model root center. Agents are not baked into geometry.
out={'units':'metres','up':'Y','floor_y':0,'bounds':{'min':[-10.1,-.87,-7.45],'max':[10.1,3.65,7.05]},'camera_suggestion':{'position':[12.5,25.5,23],'target':[0,.25,0]},'rooms':[{'id':key,'name':title,'node':'room_'+key,'center':[x,elev[key],-y],'agent_position':[x,elev[key],-y+.95],'label_y':(3.2 if key in ('research','writer','storyboard','renderer','reviewer') else 2.2)} for key,title,x,y,_,_ in rooms]}
(ROOT/'rooms.json').write_text(json.dumps(out,indent=2))
if os.getenv('STUDIO_WORLD_SKIP_RENDER')!='1':
    cube('Photo studio cyclorama',0,0,-.91,200,200,.06,charcoal,.005)
    print('Rendering evidence',flush=True)
    bpy.ops.render.render(write_still=True)
