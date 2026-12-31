"""Original Storyline character family; Blender 4.x. Build: blender -b -t 4 -P tools/build_character_library.py -- [asset root].
No images or third-party geometry are loaded. All pieces are original vertex meshes and weighted to the common rig.
"""
import bpy, math, sys, json, re
from pathlib import Path
from mathutils import Vector
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ROOT=Path(ARGS[0]) if ARGS else Path(__file__).resolve().parents[1]/'assets/character-library'
ROOT.mkdir(parents=True,exist_ok=True)
RIG_NAME='SL_CharacterRig'; COLL='SL_Character'; STYLE='storyline-facet-01'
PROFILES=[dict(id='arthur',name='Arthur',personality='Overconfident courier; dry reactions, officious gestures',voice='A grounded adult UK voice, brisk with long awkward pauses',skin='#bd805e',hair='#3f2a24',top='#b36e2b',trim='#54392a',pants='#304a54',shoe='#292e33',eye='#59412f',width=1.04,head=.99,variant='courier'),dict(id='nina',name='Nina',personality='Resourceful technician; patient, quietly sarcastic',voice='Warm adult UK voice, measured and expressive',skin='#9d603f',hair='#2d2521',top='#376b67',trim='#d6ae83',pants='#4a3446',shoe='#302e31',eye='#373c2b',width=.90,head=.96,variant='technician')]

def validated_profile(data):
    if not isinstance(data,dict):raise ValueError('Character profile must be a JSON object.')
    unknown=set(data)-set(PROFILES[0])-{'version'}
    if unknown:raise ValueError('Unknown profile fields: '+', '.join(sorted(unknown)))
    variant=data.get('variant','courier')
    if variant not in ('courier','technician'):raise ValueError('Choose a supported silhouette variant.')
    base=dict(PROFILES[0 if variant=='courier' else 1]);base.update(data)
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,47}',str(data.get('id',''))):raise ValueError('Character id must be lowercase safe slug.')
    if not 1<=int(base.get('version',1))<=999:raise ValueError('Version must be positive.')
    for k in ('skin','hair','top','trim','pants','shoe','eye'):
        if not isinstance(base[k],str) or not re.fullmatch(r'#[a-fA-F0-9]{6}',base[k]):raise ValueError('Invalid material color: '+k)
    for k in ('name','personality','voice'):
        if not isinstance(base[k],str) or not 1<=len(base[k])<=150:raise ValueError('Invalid profile text: '+k)
    for k,lo,hi in [('width',.84,1.16),('head',.91,1.07)]:
        if isinstance(base[k],bool) or not lo<=float(base[k])<=hi:raise ValueError('Proportion outside shared style: '+k)
        base[k]=float(base[k])
    base['version']=int(base.get('version',1));return base

def material(name,hex,rough=.82):
    m=bpy.data.materials.new(name);m.diffuse_color=(*tuple((int(hex[i:i+2],16)/255)**2.2 for i in (1,3,5)),1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=rough;return m

def mesh(name,verts,faces,mat,bone=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);char.objects.link(o);o.data.materials.append(mat)
    if bone:
        g=o.vertex_groups.new(name=bone);g.add(list(range(len(verts))),1,'REPLACE');mod=o.modifiers.new('Storyline common skeleton','ARMATURE');mod.object=rig;o.parent=rig
    return o

def ring(z,x,y,rx,ry,n=10,rot=0):
    return [(x+rx*math.cos(2*math.pi*i/n+rot),y+ry*math.sin(2*math.pi*i/n+rot),z) for i in range(n)]
def loft(name,specs,mat,bone,n=10):
    vs=[v for z,x,y,rx,ry in specs for v in ring(z,x,y,rx,ry,n,math.pi/n)]
    fs=[tuple(reversed(range(n))),tuple(range((len(specs)-1)*n,len(specs)*n))]
    fs += [(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(specs)-1) for i in range(n)]
    return mesh(name,vs,fs,mat,bone)
def tube(name,a,b,r1,r2,mat,bone,n=8,flat=1.):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u).normalized();vs=[]
    for p,r in [(a,r1),(b,r2)]:
        vs += [tuple(p+r*math.cos(2*math.pi*i/n)*u+r*flat*math.sin(2*math.pi*i/n)*v) for i in range(n)]
    return mesh(name,vs,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat,bone)
def block(name,loc,dim,mat,bone,bevel=.14):
    x,y,z=loc;dx,dy,dz=[v/2 for v in dim];vs=[]
    for zz,scale in [(-dz,1-bevel),(-dz+2*dz*bevel,1),(dz-2*dz*bevel,1),(dz,1-bevel)]:
        vs.extend([(x+dx*scale*a,y+dy*scale*b,z+zz) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    fs=[(3,2,1,0),(12,13,14,15)]+[(j*4+i,j*4+(i+1)%4,(j+1)*4+(i+1)%4,(j+1)*4+i) for j in range(3) for i in range(4)]
    return mesh(name,vs,fs,mat,bone)
def ellipsoid(name,loc,r,mat,bone,n=12):
    x,y,z=loc;rx,ry,rz=r;vs=[(x,y,z-rz)];fs=[]
    for a in [-math.pi/3,-math.pi/6,0,math.pi/6,math.pi/3]:
        for j in range(n):
            t=2*math.pi*j/n;vs.append((x+rx*math.cos(a)*math.cos(t),y+ry*math.cos(a)*math.sin(t),z+rz*math.sin(a)))
    vs.append((x,y,z+rz));fs.extend((0,1+(i+1)%n,1+i) for i in range(n));fs.extend((1+k*n+i,1+k*n+(i+1)%n,1+(k+1)*n+(i+1)%n,1+(k+1)*n+i) for k in range(4) for i in range(n));fs.extend((1+4*n+i,1+4*n+(i+1)%n,len(vs)-1) for i in range(n));return mesh(name,vs,fs,mat,bone)
def look(cam,point):cam.rotation_euler=(Vector(point)-cam.location).to_track_quat('-Z','Y').to_euler()

def build(p):
    global char,rig
    bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
    char=bpy.data.collections.new(COLL);scene.collection.children.link(char)
    mats={k:material(k,p[k]) for k in ('skin','hair','top','trim','pants','shoe','eye')};mats.update(white=material('warm ivory sclera','#e9dac5'),dark=material('pupil','#1a1a1b'),lip=material('mouth','#743f35'),gold=material('antique brass','#c49f5f',.45),sole=material('sole','#171c21'))
    arm=bpy.data.armatures.new('Storyline common skeleton');rig=bpy.data.objects.new(RIG_NAME,arm);char.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    bone_specs={'ROOT':((0,0,0),(0,0,.24),None),'pelvis':((0,0,.91),(0,0,1.09),'ROOT'),'spine':((0,0,1.09),(0,0,1.28),'pelvis'),'chest':((0,0,1.28),(0,0,1.51),'spine'),'neck':((0,0,1.51),(0,0,1.64),'chest'),'head':((0,0,1.64),(0,0,1.93),'neck'),'jaw':((0,-.04,1.72),(0,-.095,1.66),'head')}
    for side,s in [('L',1),('R',-1)]:
        w=p['width'];sx=.235*s*w;el=.35*s*w;wr=.40*s*w
        bone_specs.update({f'upper_arm.{side}':((sx,0,1.46),(el,0,1.18),'chest'),f'forearm.{side}':((el,0,1.18),(wr,-.025,.94),f'upper_arm.{side}'),f'hand.{side}':((wr,-.025,.94),(wr,-.03,.81),f'forearm.{side}'),f'thigh.{side}':((s*.114*w,0,.96),(s*.12*w,0,.52),'pelvis'),f'shin.{side}':((s*.12*w,0,.52),(s*.125*w,0,.12),f'thigh.{side}'),f'foot.{side}':((s*.125*w,0,.12),(s*.125*w,-.17,.065),f'shin.{side}')})
    for n,(a,b,par) in bone_specs.items():
        bn=arm.edit_bones.new(n);bn.head=a;bn.tail=b
        if par:bn.parent=arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False);rig.show_in_front=True;rig['storyline_style']=STYLE;rig['character_id']=p['id']
    w=p['width'];h=p['head'];sk=mats['skin'];top=mats['top'];tr=mats['trim'];pa=mats['pants'];ha=mats['hair'];sh=mats['shoe']
    # Outfit silhouette uses tessellated rings and overlapping shoulder seams; avoid primitive sphere limbs.
    loft('trouser waist',[(.88,0,0,.19*w,.12),(.99,0,0,.20*w,.139),(1.09,0,0,.184*w,.121)],pa,'pelvis')
    loft('shirt lower',[(1.04,0,0,.183*w,.126),(1.14,0,0,.185*w,.136),(1.29,0,0,.211*w,.144)],top,'spine')
    loft('shirt yoke',[(1.24,0,0,.205*w,.14),(1.40,0,0,.247*w,.141),(1.47,0,0,.235*w,.122),(1.52,0,0,.11,.09)],top,'chest')
    loft('rib collar',[(1.505,0,0,.087,.076),(1.548,0,0,.082,.069)],tr,'chest')
    loft('neck',[(1.52,0,0,.068,.067),(1.65,0,0,.063,.064)],sk,'neck')
    block('utility chest pocket',(-.12*w,-.136,1.355),(.105,.025,.12),tr,'chest')
    block('pocket tab',(-.12*w,-.151,1.389),(.067,.015,.02),mats['gold'],'chest')
    loft('belt',[(.985,0,0,.195*w,.14),(1.025,0,0,.193*w,.139)],tr,'pelvis')
    block('belt clasp',(0,-.137,1.005),(.072,.024,.042),mats['gold'],'pelvis')
    for side,s in [('L',1),('R',-1)]:
        a,b,_=bone_specs['upper_arm.'+side];c,d,_=bone_specs['forearm.'+side];e,f,_=bone_specs['hand.'+side];mid=tuple(Vector(a).lerp(Vector(b),.50));tube('rolled sleeve '+side,(s*.191*w,0,1.415),mid,.091,.081,top,'upper_arm.'+side)
        tube('cuff '+side,tuple(Vector(a).lerp(Vector(b),.44)),tuple(Vector(a).lerp(Vector(b),.56)),.084,.081,tr,'upper_arm.'+side)
        tube('upper arm '+side,mid,b,.071,.059,sk,'upper_arm.'+side);tube('forearm '+side,c,d,.061,.041,sk,'forearm.'+side)
        hx=e[0];loft('hand '+side,[(.816,hx,-.025,.042,.043),(.868,hx,-.031,.052,.034),(.953,hx,-.025,.037,.031)],sk,'hand.'+side,8)
        tube('thumb '+side,(hx-s*.026,-.035,.91),(hx-s*.064,-.047,.865),.024,.014,sk,'hand.'+side,6)
        j,k,_=bone_specs['thigh.'+side];m,n,_=bone_specs['shin.'+side];tube('trouser thigh '+side,j,k,.109*w,.084*w,pa,'thigh.'+side,10);tube('trouser shin '+side,m,n,.086*w,.062*w,pa,'shin.'+side,10)
        x=n[0];block('work shoe '+side,(x,-.054,.085),(.146*w,.28,.142),sh,'foot.'+side,.2);block('outsole '+side,(x,-.058,.022),(.151*w,.29,.038),mats['sole'],'foot.'+side,.09)
    # Signature Storyline angular head: temple planes, cheek break, stepped chin, low-set expressive brow.
    def H(z,x=0,y=0):return (x*h,y*h,1.733+(z-1.76)*h)
    specs=[(1.635,0,-.025,.086,.081),(1.675,0,-.012,.116,.106),(1.759,0,0,.139,.115),(1.844,0,.016,.135,.109),(1.906,0,.023,.102,.081)]
    loft('head',[] if False else [(H(z)[2],x*h,y*h,rx*h,ry*h) for z,x,y,rx,ry in specs],sk,'head',12)
    loft('jaw chin',[(H(z)[2],0,y*h,rx*h,ry*h) for z,y,rx,ry in [(1.624,-.034,.065,.069),(1.652,-.022,.095,.093),(1.683,-.014,.104,.10)]],sk,'jaw',10)
    for s in (-1,1):
        block('ear',H(1.748,s*.132,.008),(.041*h,.048*h,.082*h),sk,'head',.22)
        # geometric eye sockets and brows give consistent readable closeups
        ellipsoid('eye white',H(1.786,s*.056,-.101),(.030*h,.015*h,.020*h),mats['white'],'head')
        ellipsoid('iris',H(1.786,s*.053,-.115),(.012*h,.005*h,.0145*h),mats['eye'],'head')
        ellipsoid('pupil',H(1.786,s*.053,-.119),(.007*h,.003*h,.009*h),mats['dark'],'head');ellipsoid('catchlight',H(1.791,s*.053-.003,-.122),(.0025,.001,.0025),mats['white'],'head',8)
        block('eyebrow',H(1.817,s*.056,-.105),(.073*h,.024*h,.02*h),ha,'head',.2)
    # Chiseled wedge nose and understated mouth, not marker lines.
    mesh('nose',[H(1.786,-.022,-.106),H(1.786,.022,-.106),H(1.735,-.027,-.111),H(1.735,.027,-.111),H(1.744,0,-.157)],[(0,2,4),(0,4,1),(1,4,3),(2,3,4),(0,1,3,2)],sk,'head')
    block('upper lip',H(1.704,0,-.111),(.067*h,.015*h,.013*h),mats['lip'],'head',.2)
    block('lower lip',H(1.694,0,-.110),(.063*h,.013*h,.009*h),mats['lip'],'jaw',.2)
    if p['variant']=='courier':
        loft('hair sculpt',[(H(z)[2],x*h,y*h,rx*h,ry*h) for z,x,y,rx,ry in [(1.831,0,.018,.141,.115),(1.899,-.008,.012,.132,.112),(1.946,-.023,.002,.105,.083),(1.963,-.055,-.011,.061,.064)]],ha,'head',10)
        block('sideburn left',H(1.803,.123,.005),(.025,.063,.072),ha,'head');block('sideburn right',H(1.803,-.123,.005),(.025,.063,.072),ha,'head')
        # A thin faceted beard surface follows the lower face rather than separate blocks.
        v=[]; n=9
        for row in range(3):
            for i in range(n):
                ang=math.pi*i/(n-1);rx=[.076,.113,.114][row];ry=[.078,.110,.104][row];z=[1.635,1.662,1.704 + .026*abs(math.cos(ang))][row];v.append(H(z,rx*math.cos(ang),-.020-ry*math.sin(ang)))
        f=[(r*n+i,r*n+i+1,(r+1)*n+i+1,(r+1)*n+i) for r in range(2) for i in range(n-1)];mesh('faceted beard',v,f,ha,'jaw')
    else:
        loft('hair cap',[(H(z)[2],0,y*h,rx*h,ry*h) for z,y,rx,ry in [(1.803,.038,.136,.091),(1.866,.022,.142,.118),(1.922,.029,.117,.09),(1.95,.03,.075,.066)]],ha,'head',10)
        loft('low bun',[(1.705,0,.102,.062,.045),(1.758,0,.138,.078,.073),(1.82,0,.12,.056,.052)],ha,'head',8)
    # Save reusable model sans render environment; native rig and meshes in named collection.
    out=ROOT/(p['id']+'-v'+str(p.get('version',1)));out.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'character.blend'))
    bpy.ops.export_scene.gltf(filepath=str(out/'character.glb'),export_format='GLB',use_selection=False,export_animations=False)
    return scene,out

def render_sheet_parts(scene,out):
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.013));floor=bpy.context.object;floor.name='Reference floor';floor.data.materials.append(material('reference slate','#666f72'))
    def light(n,pos,power,size,col):
        d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=col;o=bpy.data.objects.new(n,d);scene.collection.objects.link(o);o.location=pos;look(o,(0,0,1))
    light('large key',(-3,-4,5),550,4,(1,.89,.78));light('fill',(3,-2,2.7),250,3,(.76,.89,1));light('edge',(1.5,3,4),650,3,(1,.92,.84))
    world=bpy.data.worlds.new('Reference environment');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.32,.35,.38,1);world.node_tree.nodes['Background'].inputs[1].default_value=.4
    d=bpy.data.cameras.new('Reference camera');cam=bpy.data.objects.new('Reference camera',d);scene.collection.objects.link(cam);scene.camera=cam;d.type='ORTHO';d.ortho_scale=2.28
    scene.render.engine='CYCLES';scene.cycles.samples=64;scene.cycles.use_adaptive_sampling=True;scene.cycles.use_denoising=False;scene.render.resolution_x=400;scene.render.resolution_y=600;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX'
    for name,pos in [('front',(0,-5,1.02)),('side',(5,0,1.02)),('back',(0,5,1.02)),('portrait',(3,-5,1.85))]:
        cam.location=pos;look(cam,(0,0,1.025 if name!='portrait' else 1.65));d.ortho_scale=2.28 if name!='portrait' else .82;scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    # Verify model/rig counts before writing receipt. Reference images are actual rendered views.
    obs=[o for o in char.all_objects if o.type=='MESH'];meta=dict(id=out.name,version=int(out.name.rsplit('-v',1)[1]),style_id=STYLE,model='character.blend',gltf='character.glb',reference_sheet='reference.png',status='draft',collection=COLL,rig=RIG_NAME,bones=sorted(b.name for b in rig.data.bones),mesh_count=len(obs),vertices=sum(len(o.data.vertices) for o in obs),polygons=sum(len(o.data.polygons) for o in obs),weighted_meshes=sum(any(m.type=='ARMATURE' for m in o.modifiers) for o in obs),views=['front','side','back','portrait'],source='Original procedural modelling, visual style reference only',voice_configured=False,lip_sync='jaw control only; no phoneme model')
    (out/'metadata.json').write_text(json.dumps(meta,indent=2))

profiles=PROFILES
if len(ARGS)>1:
    profiles=[validated_profile(json.loads(Path(ARGS[1]).read_text()))]
    path=ROOT/(profiles[0]['id']+'-v'+str(profiles[0]['version']))
    if path.exists():raise FileExistsError('Character version already exists; choose a new version.')
for profile in profiles:
    scene,out=build(profile);render_sheet_parts(scene,out)
    meta=json.loads((out/'metadata.json').read_text());meta.update({k:profile[k] for k in ('name','personality','voice','skin','hair','top','trim','pants','shoe')});(out/'metadata.json').write_text(json.dumps(meta,indent=2))
