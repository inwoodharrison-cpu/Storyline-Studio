"""Original procedural toy-world animation for Storyline Studio.
Run only inside Blender. Storyboard data selects fixed, non-executable primitives.
"""
import bpy
import math
import json
import os
import sys
from pathlib import Path
from mathutils import Vector

TAU=2*math.pi
M={}

def srgb(c):
    return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4

def material(name,rgb):
    key=(name,tuple(rgb))
    if key in M:return M[key]
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    nodes=m.node_tree.nodes;links=m.node_tree.links
    p=nodes.get("Principled BSDF")
    linear=tuple(srgb(c) for c in rgb)
    p.inputs["Base Color"].default_value=(*linear,1)
    label=name.lower()
    cloth=any(x in label for x in ("sleeve","jacket","scarf","trouser","cap","pocket","rib","seam","cardigan","shorts","sock","collar"))
    skin=any(x in label for x in ("clay face","ear","nose","mitten","thumb","cheek"))
    metal=any(x in label for x in ("metal","chrome","zipper","clip","coin slot","button","frame"))
    machine=any(x in label for x in ("kiosk","door leaf","hatch","crown","panel"))
    p.inputs["Roughness"].default_value=.88 if cloth else .58 if skin else .37 if machine or metal else .55
    p.inputs["Metallic"].default_value=.48 if metal else .06 if machine else 0
    p.inputs["Coat Weight"].default_value=.14 if machine else .045
    # Surface response is physically differentiated rather than universally shiny.
    if any(x in label for x in ("terrazzo","baggage claim floor","flight screen")):
        p.inputs["Roughness"].default_value=.31 if "screen" not in label else .22
        p.inputs["Coat Weight"].default_value=.22
    elif "carpet" in label or "runway tarmac" in label:
        p.inputs["Roughness"].default_value=.94
    elif "windshield" in label or "glass pane" in label:
        p.inputs["Roughness"].default_value=.19;p.inputs["Coat Weight"].default_value=.24
    p.inputs["Specular IOR Level"].default_value=.28 if cloth else .40
    if skin:p.inputs["Subsurface Weight"].default_value=.045
    if name.startswith("Barry") and (skin or "clay" in label or "nose" in label or "cheek" in label):
        p.inputs["Roughness"].default_value=.75;p.inputs["Coat Weight"].default_value=.0;p.inputs["Specular IOR Level"].default_value=.22
    if any(x in label for x in ("display glyph","screen glow","light indicator")):
        p.inputs["Emission Color"].default_value=(*linear,1);p.inputs["Emission Strength"].default_value=.9
    # Fine tactile clay/vinyl/fabric finish, built entirely procedurally.
    if cloth or skin or "cloud" in label or "floor tile" in label or "paper" in label:
        n=nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=150 if cloth else 145
        n.inputs["Detail"].default_value=2.0;n.inputs["Roughness"].default_value=.58
        coord=nodes.new("ShaderNodeTexCoord");links.new(coord.outputs["Object"],n.inputs["Vector"])
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.13 if cloth else .08
        bump.inputs["Distance"].default_value=.004 if cloth else .003
        links.new(n.outputs["Fac"],bump.inputs["Height"]);links.new(bump.outputs["Normal"],p.inputs["Normal"])
        ramp=nodes.new("ShaderNodeValToRGB");ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[1].position=.82
        ramp.color_ramp.elements[0].color=(*[max(0,c*.93) for c in linear],1)
        ramp.color_ramp.elements[1].color=(*[min(1,c*1.07+.001) for c in linear],1)
        links.new(n.outputs["Fac"],ramp.inputs["Fac"]);links.new(ramp.outputs["Color"],p.inputs["Base Color"])
    M[key]=m
    return m

def mat(o, name, rgb):
    o.data.materials.append(material(name,rgb))
    return o

def bevel(o, r=.08):
    m=o.modifiers.new("Soft moulded edges","BEVEL")
    m.width=r
    m.segments=5
    m=o.modifiers.new("Smooth normals","WEIGHTED_NORMAL");m.keep_sharp=True
    return o

def cube(name, loc, dims, color, radius=.08):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if radius:bevel(o,min(radius,min(dims)*.25))
    return mat(o,name,color)

def ball(name,loc,scale,color):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=loc)
    o=bpy.context.object;o.name=name;o.scale=scale
    for p in o.data.polygons:p.use_smooth=True
    return mat(o,name,color)

def cyl(name,loc,r,depth,color,rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=depth,location=loc,rotation=rotation)
    o=bpy.context.object;o.name=name
    for face in o.data.polygons:face.use_smooth=len(face.vertices)==4
    bevel(o,min(.05,r*.15));return mat(o,name,color)

def link_bar(name,a,b,r,color):
    va,vb=Vector(a),Vector(b);d=vb-va
    o=cyl(name,(va+vb)/2,r,d.length,color)
    o.rotation_euler=d.to_track_quat("Z","Y").to_euler();return o

def ring(name,loc,major,minor,color):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=36,minor_segments=8,
                                     location=loc,rotation=(math.pi/2,0,0))
    o=bpy.context.object;o.name=name
    for face in o.data.polygons:face.use_smooth=True
    return mat(o,name,color)

def empty(name,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o);o.location=loc;return o

def group(parent,objects):
    # All child placements start in this parent's local toy coordinate frame.
    for o in objects:o.parent=parent
    return parent

def text_obj(name,body,loc,size,color):
    bpy.ops.object.text_add(location=loc,rotation=(math.pi/2,0,0))
    o=bpy.context.object;o.name=name;o.data.body=body;o.data.align_x="CENTER";o.data.align_y="CENTER"
    o.data.size=size;o.data.extrude=.004;o.data.bevel_depth=.0015
    return mat(o,name,color)

def arc_line(name,points,r,color):
    curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D";curve.resolution_u=2
    spline=curve.splines.new("POLY");spline.points.add(len(points)-1)
    for p,co in zip(spline.points,points):p.co=(*co,1)
    curve.bevel_depth=r;curve.bevel_resolution=3
    o=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(o)
    return mat(o,name,color)

def smooth_line(name,points,r,color):
    curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D";curve.resolution_u=12
    spline=curve.splines.new("BEZIER");spline.bezier_points.add(len(points)-1)
    for p,xyz in zip(spline.bezier_points,points):
        p.co=xyz;p.handle_left_type="AUTO";p.handle_right_type="AUTO"
    curve.bevel_depth=r;curve.bevel_resolution=5
    obj=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(obj);return mat(obj,name,color)

def make_inspector(variant="inspector"):
    copper=(.91,.46,.12);rust=(.72,.28,.065);scarf=(.26,.54,.32);skin=(.80,.57,.37)
    black=(.10,.14,.17);cream=(.94,.90,.78);coal=(.23,.31,.36);cap=(.12,.38,.44)
    peach=(.76,.46,.32);maroon=(.29,.13,.10);gold=(.91,.68,.29)
    if variant=="passenger": copper=(.72,.34,.53);rust=(.49,.20,.35);scarf=(.88,.66,.24);cap=(.20,.34,.55);skin=(.86,.62,.43)
    elif variant=="pilot": copper=(.13,.24,.39);rust=(.09,.17,.28);scarf=(.83,.88,.91);cap=(.15,.23,.38);skin=(.62,.38,.24)
    elif variant=="milo": copper=(.92,.55,.16);rust=(.70,.34,.09);scarf=(.18,.45,.47);cap=(.20,.34,.55);skin=(.74,.47,.30);peach=(.67,.36,.26)
    elif variant=="agent": copper=(.20,.53,.48);rust=(.10,.32,.31);scarf=(.88,.79,.37);cap=(.20,.35,.37)

    root=empty(("Milo" if variant=="milo" else "Captain" if variant=="pilot" else "Clerk" if variant=="agent" else "Inspector Pip")+" — original character")
    parts=[]
    for x in (-.245,.245):
        side="Left" if x<0 else "Right"
        # Independent hips, knees and feet. Sculpted parts remain rigid clay
        # segments; pivots provide editable foot placement and swing.
        hip=empty("Pip "+side.lower()+" hip",(x,.015,.79));hip.parent=root
        knee=empty("Pip "+side.lower()+" knee",(0,0,-.34));knee.parent=hip
        foot=empty("Pip "+side.lower()+" foot",(0,0,-.37));foot.parent=knee
        group(hip,[ball(side+" trouser thigh",(0,0,-.19),(.20,.235,.24),coal)])
        group(knee,[ball(side+" trouser shin",(0,0,-.13),(.18,.20,.21),coal),
                    cube(side+" boot cuff",(0,.005,-.11),(.37,.38,.17),black,.075)])
        shoes=[cube(side+" rubber boot sole",(0,-.145,0),(.41,.66,.14),black,.075),
               ball(side+" rounded boot",(0,-.125,.135),(.214,.34,.21),(.19,.25,.28))]
        for j in range(3):
            shoes.append(cube(side+" sole tread",(0,-.375+j*.19,0),(.43,.032,.065),(.12,.16,.19),.012))
        group(foot,shoes)
    parts.extend([
        ball("Rounded sculpted amber rain jacket",(0,.012,1.06),(.49,.35,.58),copper),
        cube("Rain jacket thick hem",(0,.004,.6),(.86,.62,.14),rust,.06),
        ball("Jacket shoulder L",(-.34,0,1.32),(.23,.30,.23),copper),
        ball("Jacket shoulder R",(.34,0,1.32),(.23,.30,.23),copper),
        cube("Left jacket pocket",(-.25,-.31,.94),(.28,.09,.25),rust,.065),
        cube("Right jacket pocket",(.25,-.31,.94),(.28,.09,.25),rust,.065),
        cube("Left pocket flap",(-.25,-.368,1.03),(.30,.055,.08),copper,.02),
        cube("Right pocket flap",(.25,-.368,1.03),(.30,.055,.08),copper,.02),
        cube("Zipper fabric strip",(0,-.355,1.08),(.07,.032,.71),rust,.014),
        cube("Zipper metal pull",(0,-.382,1.25),(.043,.04,.105),gold,.01),
        ball("Green scarf collar",(0,0,1.53),(.48,.36,.17),scarf),
        cube("Scarf tail",(.20,-.32,1.34),(.22,.12,.40),scarf,.045),
        cube("Scarf tail second",(.37,-.23,1.43),(.16,.11,.23),(.19,.43,.28),.035),
        ball("Left pocket button",(-.25,-.398,1.015),(.033,.017,.033),gold),
        ball("Right pocket button",(.25,-.398,1.015),(.033,.017,.033),gold),
    ])
    for z in [.76+.065*i for i in range(8)]:
        parts.append(cube("Zipper metal tooth",(0,-.379,z),(.032,.012,.014),gold,.004))
    for z in [1.18,1.23,1.28]:
        parts.append(cube("Scarf embroidery",(.2,-.388,z),(.16,.012,.018),(.36,.65,.41),.005))
    for side,sign in (("left",-1),("right",1)):
        shoulder=empty("Pip "+side+" shoulder",(sign*.40,.00,1.34));shoulder.parent=root
        elbow=empty("Pip "+side+" elbow",(sign*.26,-.03,-.18));elbow.parent=shoulder
        upper=[link_bar(side+" rounded upper sleeve",(0,0,0),(sign*.26,-.03,-.18),.167,copper),
               ball(side+" shoulder cloth seam",(sign*.07,-.005,-.04),(.18,.18,.18),copper)]
        lower=[link_bar(side+" forearm sleeve",(0,0,0),(sign*.23,-.13,-.08),.151,copper),
               ball(side+" knitted cuff",(sign*.22,-.122,-.075),(.152,.146,.144),rust)]
        hand=empty("Pip "+side+" hand",(sign*.28,-.16,-.09));hand.parent=elbow
        hand_parts=[ball(side+" clay mitten",(sign*.071,-.035,0),(.145,.15,.17),skin),
                    ball(side+" thumb",(sign*.005,-.117,.055),(.064,.075,.093),skin)]
        for i in range(3):
            hand_parts.append(arc_line(side+" finger crease",[(sign*.075,-.174,-.055+i*.057),(sign*.137,-.154,-.058+i*.056)],.006,peach))
        group(shoulder,upper);group(elbow,lower);group(hand,hand_parts)
    head=empty("Pip head pivot",(0,0,1.76));head.parent=root
    h=[
        ball("Clay face",(0,0,.25),(.49,.435,.56),skin),
        ball("Ear L",(-.48,.005,.24),(.102,.09,.15),skin),
        ball("Ear R",(.48,.005,.24),(.102,.09,.15),skin),
        ball("Ear L inset",(-.49,-.058,.24),(.051,.028,.085),peach),
        ball("Ear R inset",(.49,-.058,.24),(.051,.028,.085),peach),
        ball("Nose bridge",(0,-.41,.255),(.105,.105,.14),skin),
        ball("Nose clay tip",(0,-.465,.155),(.12,.115,.10),skin),
        ball("Cheek L",(-.285,-.392,.095),(.075,.019,.043),peach),
        ball("Cheek R",(.285,-.392,.095),(.075,.019,.043),peach),
    ]
    for side,x in (("L",-.179),("R",.179)):
        eye=empty("Pip eye "+side,(x,-.395,.31));eye.parent=head
        group(eye,[ball("Eye whites",(0,0,0),(.139,.066,.149),cream),
                    ball("Iris",(0,-.064,0),(.079,.025,.082),(.24,.36,.24)),
                    ball("Pupil",(0,-.084,0),(.042,.017,.054),(.075,.10,.12)),
                    ball("Eye glint",(.020,-.100,.03),(.020,.006,.020),(1,1,1))])
        h.append(ring("Round frame "+side,(x,-.466,.31),.168,.025,(.18,.19,.18)))
        h.append(arc_line("Eyebrow "+side,[(x-.095,-.405,.485),(x,-.423,.516),(x+.093,-.40,.49)],.025,(.24,.19,.15)))
        h.append(link_bar("Glasses temple "+side,(x+( -.16 if x<0 else .16),-.465,.31),
                         (x+(-.28 if x<0 else .28),-.02,.30),.019,(.18,.19,.18)))
    h.extend([link_bar("Glasses bridge",(-.036,-.482,.32),(.036,-.482,.32),.022,(.18,.19,.18)),
        ball("Pip mouth",(.0,-.402,-.03),(.085,.023,.027),maroon),
        ball("Pip lower lip",(0,-.411,-.055),(.072,.014,.026),peach),
        ball("Teal ribbed knit cap",(0,.035,.64),(.515,.455,.255),cap),
        ball("Cap band",(0,-.005,.535),(.513,.455,.102),cap),
        ball("Cap pom-pom",(.08,.055,.875),(.145,.145,.145),scarf)])
    for j in range(36):
        angle=TAU*j/36
        x=.506*math.cos(angle);y=.449*math.sin(angle)-.004
        h.append(arc_line("Knit cap stitch",[(x*.98,y*.98,.489),(x,y,.536),(x*.98,y*.98,.577)],.008,(.10,.32,.37)))
    # Hand-made wool stitching, flank seams and subtle shape variation.
    for j in range(12):
        a=TAU*j/12;h.append(ball("Cap pom tuft",(.08+.105*math.cos(a),.055+.105*math.sin(a),.91),(.053,.053,.051),scarf))
    group(root,parts);group(head,h)
    if variant=="milo":
        # A distinct silhouette rather than a recolour of Pip: no glasses or
        # hat, and sculpted asymmetrical curls.
        for o in head.children:
            n=o.name.lower()
            if any(q in n for q in ("knit cap","cap band","pom","cap stitch","round frame","glasses")):o.hide_render=True;o.hide_set(True)
        hair=(.15,.095,.07)
        curls=[]
        for x,y,z,r in [(-.32,.03,.64,.20),(-.16,.05,.73,.22),(.03,.05,.77,.23),(.22,.06,.72,.23),(.36,.07,.61,.19),(-.39,.16,.52,.16),(.38,.16,.49,.15),(-.23,.28,.64,.20),(0,.30,.68,.23),(.24,.29,.62,.21)]:
            curls.append(ball("Milo sculpted curl",(x,y,z),(r,r*.84,r*.84),hair))
        group(head,curls)
        for o in head.children:
            if o.name.startswith("Clay face"):o.scale.x*=.94
    if variant=="pilot":
        for o in head.children:
            if "knit cap" in o.name.lower() or "cap band" in o.name.lower() or "pom" in o.name.lower() or "cap stitch" in o.name.lower():o.hide_render=True
        group(head,[ball("Captain cap crown",(0,.05,.67),(.53,.48,.19),(.12,.20,.34)),cube("Captain gold band",(0,-.39,.57),(.77,.14,.083),gold,.035),ball("Captain visor",(0,-.39,.51),(.51,.30,.07),(.08,.13,.22)),ball("Captain cap badge",(0,-.44,.64),(.085,.028,.074),gold)])
    return root,head

def make_barry():
    """Original comic lead: caricature, not another Inspector Pip reskin.
    Unbalanced silhouette, deliberate facial asymmetry, handcrafted clay.
    Reuses the animation control names, not the old character geometry.
    """
    skin=(.91,.66,.46);blush=(.83,.42,.30);ink=(.14,.09,.08);cream=(.96,.92,.78)
    jumper=(.66,.24,.17);trim=(.36,.14,.12);shirt=(.94,.84,.56);shorts=(.31,.36,.25)
    root=empty("Barry — original comedy lead");root["eye_spacing"]=.23;root["comedy_character"]=True
    # Wide potbelly over comically short shorts and lanky legs.
    torso=ball("Barry sculpted rust clay cardigan",(0,.02,1.15),(.43,.36,.45),jumper)
    for v in torso.data.vertices:
        z=v.co.z;v.co.x*=1.08-.20*z;v.co.y*=1.13-.10*z
    pieces=[torso,ball("Barry shirt collar",(0,-.025,1.48),(.25,.22,.11),shirt),
       ball("Barry high-waisted shorts",(0,.02,.78),(.38,.30,.24),shorts),
       ball("Barry belly shirt hem",(0,-.04,.90),(.39,.33,.10),trim)]
    # Crooked shirt collar and tiny buttons give the silhouette character.
    for x,ang in [(-.11,.35),(.11,-.35)]:
        c=cube("Barry crooked collar",(x,-.19,1.45),(.23,.07,.16),shirt,.045);c.rotation_euler.y=ang;pieces.append(c)
    for z in (1.05,1.20,1.35):pieces.append(ball("Barry off-centre cardigan button",(.025,-.35,z),(.032,.017,.032),cream))
    # Stripe across a slightly rounded belly, consistent at every location.
    for i,z in enumerate((.99,1.025)):
        pts=[(.38*math.cos(a),.32*math.sin(a),z) for a in [math.pi+math.pi*j/32 for j in range(33)]]
        pieces.append(smooth_line("Barry embroidered cardigan stripe",pts,.014,shirt))
    group(root,pieces)
    for side,sign in (("left",-1),("right",1)):
        x=.20*sign;hip=empty("Pip "+side+" hip",(x,0,.77));hip.parent=root
        knee=empty("Pip "+side+" knee",(0,0,-.29));knee.parent=hip
        foot=empty("Pip "+side+" foot",(0,0,-.35));foot.parent=knee
        group(hip,[ball("Barry short trouser "+side,(0,0,-.10),(.20,.19,.17),shorts),ball("Barry lanky thigh "+side,(0,0,-.225),(.084,.085,.145),skin)])
        group(knee,[ball("Barry skinny shin "+side,(0,0,-.13),(.071,.076,.18),skin),ball("Barry ankle sock "+side,(0,0,-.26),(.094,.09,.15),cream)])
        sock=(.65,.22,.16) if side=="left" else (.14,.39,.35)
        group(knee,[ball("Barry mismatched sock trim",(0,0,-.16),(.101,.10,.037),sock)])
        shoe=ball("Barry chunky clay trainer"+side,(0,-.13,-.015),(.135,.25,.11),(.18,.19,.17))
        group(foot,[shoe,ball("Barry trainer rubber sole",(0,-.13,-.07),(.14,.255,.044),cream)])
        shoulder=empty("Pip "+side+" shoulder",(sign*.33,.015,1.33));shoulder.parent=root
        elbow=empty("Pip "+side+" elbow",(sign*.24,-.015,-.22));elbow.parent=shoulder
        # Limbs are slender, rounded clay, not servo segments.
        sleeve=link_bar("Barry knit short sleeve",(0,0,0),(sign*.10,0,-.09),.126,jumper)
        arm=link_bar("Barry clay upper arm",(sign*.09,0,-.09),(sign*.24,-.015,-.22),.077,skin)
        group(shoulder,[sleeve,arm,ball("Barry rounded shoulder",(sign*.03,0,0),(.13,.13,.13),jumper)])
        group(elbow,[link_bar("Barry clay forearm",(0,0,0),(sign*.21,-.14,-.13),.071,skin),ball("Barry elbow clay", (0,0,0),(.076,.078,.076),skin)])
        hand=empty("Pip "+side+" hand",(sign*.24,-.15,-.15));hand.parent=elbow
        group(hand,[ball("Barry clay mitten",(sign*.04,-.03,0),(.105,.115,.14),skin),ball("Barry thumb",(0,-.085,.038),(.045,.05,.073),skin)])
    # The head is pear-shaped and absurdly large, with a potato nose,
    # uneven eyes, expressive brows, thin wisps of hair and a ridiculous moustache.
    head=empty("Pip head pivot",(0,0,1.55));head.parent=root
    face=ball("Barry sculpted clay face",(0,.025,.55),(.58,.47,.70),skin)
    for v in face.data.vertices:
        z=v.co.z;v.co.x*=1+.24*z;v.co.y*=1-.12*z;v.co.x+=.035*z*z
    h=[face,ball("Barry neck",(0,.015,-.01),(.18,.20,.20),skin),
       ball("Barry ear L",(-.50,.04,.48),(.14,.095,.16),skin),ball("Barry ear R",(.55,.04,.51),(.13,.09,.145),skin),
       ball("Barry ear inset L",(-.54,-.04,.48),(.066,.025,.08),blush),ball("Barry ear inset R",(.58,-.035,.51),(.055,.025,.075),blush),
       ball("Barry left cheek",(-.31,-.368,.40),(.134,.025,.067),(.86,.51,.36)),ball("Barry right cheek",(.32,-.362,.36),(.12,.021,.065),(.86,.51,.36)),
       ball("Barry potato nose",(0,-.438,.58),(.14,.15,.16),skin),ball("Barry crooked nose tip",(.025,-.57,.46),(.17,.135,.115),skin),
       ball("Barry nostril L",(-.067,-.652,.42),(.047,.021,.021),ink),ball("Barry nostril R",(.104,-.64,.42),(.044,.021,.02),ink)]
    for key,x,z,scale in (("L",-.23,.77,1.11),("R",.23,.75,.94)):
        eye=empty("Pip eye "+key,(x,-.405,z));eye.parent=head
        # Tiny, off-centre irises and enormous whites carry the joke.
        group(eye,[ball("Barry bulging eye white",(0,0,0),(.185*scale,.084,.193*scale),cream),
                   ball("Barry iris",(.023,-.100,.007),(.065,.026,.076),(.26,.32,.20)),
                   ball("Barry tiny pupil",(.024,-.123,.008),(.037,.014,.047),ink),
                   ball("Barry eye glint",(.037,-.136,.039),(.017,.006,.019),(1,1,1))])
        brow=smooth_line("Eyebrow "+key,[(x-.15,-.43,z+.20),(x,-.48,z+.29),(x+.15,-.43,z+.22)],.035,ink);h.append(brow)
    for i in range(5):
        x=-.22+i*.11
        h.append(smooth_line("Barry foolish hair sprig",[(x,.04,1.145),(x+.05,.02,1.28+.06*math.sin(i)),(x+.12,-.015,1.29+.09*math.sin(i)),(x+.17,-.045,1.22)],.016,ink))
    h.extend([ball("Pip mouth",(.02,-.440,.24),(.135,.027,.065),ink),
              ball("Pip lower lip",(.02,-.46,.18),(.117,.02,.027),(.72,.34,.26)),
              ball("Barry tooth L",(-.035,-.48,.265),(.036,.013,.037),cream),
              ball("Barry tooth R",(.045,-.48,.265),(.034,.013,.033),cream),
              smooth_line("Barry tiny moustache L",[(-.01,-.56,.385),(-.09,-.56,.36),(-.17,-.51,.37)],.045,ink),
              smooth_line("Barry tiny moustache R",[(.02,-.56,.383),(.10,-.56,.355),(.19,-.50,.362)],.045,ink)])
    # Signature expression: one ridiculous cheek mole and a raised brow.
    h.append(ball("Barry cheek mole",(.37,-.395,.32),(.018,.011,.017),ink))
    group(head,h);return root,head

def checkout():
    r=empty("Self service checkout")
    body=(.34,.44,.45);dark=(.15,.21,.22);trim=(.66,.68,.64);green=(.32,.83,.44)
    parts=[cube("Checkout pedestal",(0,0,.61),(.82,.73,1.22),body,.12),
        cube("Checkout worktop",(0,-.025,1.19),(1.55,.90,.16),trim,.065),
        cube("Scanner inset",(-.26,-.20,1.29),(.45,.34,.045),dark,.025),
        cube("Scanner red light indicator",(-.26,-.21,1.32),(.30,.024,.01),(.95,.20,.14),.003),
        cube("Bagging scale",(.58,-.04,1.30),(.76,.67,.10),(.72,.73,.69),.034),
        cube("Display support",(0,.25,1.65),(.22,.20,.66),body,.04),
        cube("Checkout monitor",(0,.23,2.02),(1.05,.19,.72),dark,.065),
        cube("Checkout display glow",(0,.122,2.02),(.87,.02,.54),(.33,.56,.42),.022),
        text_obj("Checkout screen prompt","UNEXPECTED", (0,.10,2.10),.115,(.96,.97,.89)),
        text_obj("Checkout screen second line","ITEM", (0,.10,1.94),.12,(.96,.97,.89)),
        cube("Receipt slot",(.29,-.18,1.40),(.33,.12,.055),dark,.015),
        ball("Checkout light indicator",(0,.22,2.48),(.057,.057,.057),green)]
    group(r,parts);return r
def banana():
    r=empty("Banana")
    pts=[(-.32,0,.06),(-.21,0,.0),(0,0,-.04),(.21,0,.0),(.32,0,.13)]
    group(r,[arc_line("Curved yellow banana",pts,.105,(.94,.76,.16)),
             ball("Banana stem",(-.34,0,.075),(.055,.07,.07),(.35,.31,.16)),ball("Banana tip",(.34,0,.14),(.04,.06,.055),(.40,.34,.16))])
    return r
def basket():
    r=empty("Wire shopping basket")
    parts=[cube("Basket base",(0,0,.08),(.60,.46,.12),(.29,.44,.32),.045)]
    for x in (-.30,.30):
        for z in (.17,.30,.43):parts.append(link_bar("Basket wire", (x,-.24,z),(x,.24,z),.022,(.22,.37,.27)))
    for y in (-.24,.24):
        for z in (.17,.30,.43):parts.append(link_bar("Basket wire",(-.30,y,z),(.30,y,z),.022,(.22,.37,.27)))
        for x in (-.30,-.15,0,.15,.30):parts.append(link_bar("Basket vertical wire",(x,y,.08),(x,y,.47),.022,(.22,.37,.27)))
    parts.append(arc_line("Basket handle",[(-.32,0,.44),(-.23,0,.70),(0,0,.81),(.23,0,.70),(.32,0,.44)],.035,(.25,.39,.27)))
    group(r,parts);return r
def price_tag():
    r=empty("Loose potatoes label")
    group(r,[cube("Sticker paper",(0,0,0),(.37,.018,.26),(.96,.95,.82),.012),
             text_obj("Price tag words","£2.79",(0,-.011,.057),.095,(.12,.13,.12)),
             text_obj("Price tag item","POTATOES",(0,-.011,-.043),.047,(.12,.13,.12))])
    for i in range(11):
        width=.008+.006*(i%3==0)
        group(r,[cube("Barcode stripe",(-.15+i*.03,-.012,-.094),(width,.005,.032),(.15,.16,.15),.001)])
    return r
def onion():
    r=empty("Bag of onions")
    parts=[]
    for i,(x,y,z) in enumerate([(-.25,0,.22),(.12,-.08,.21),(.28,.13,.20),(-.07,.13,.45)]):
        parts.append(ball("Copper onion bulb",(x,y,z),(.20,.19,.23),(.65,.36,.16)));parts.append(arc_line("Onion curled stalk",[(x,y,z+.20),(x+.025,y,z+.28),(x+.07,y,z+.29)],.025,(.51,.36,.17)))
    group(r,parts);return r

def vending():
    r=empty("Weather kiosk")
    teal=(.075,.45,.48);edge=(.04,.24,.26);dark=(.045,.085,.10);cream=(.94,.88,.72);citrus=(.95,.67,.17)
    parts=[cube("Kiosk moulded shell",(0,0,1.22),(1.47,.98,2.42),teal,.16),
        cube("Kiosk thick plinth",(0,0,.09),(1.54,1.03,.18),edge,.08),
        cube("Top crown",(0,0,2.42),(1.52,.99,.22),cream,.085),
        cube("Chrome crown trim",(0,-.01,2.28),(1.48,1.0,.035),(.61,.64,.60),.012),
        cube("Display frame",(-.13,-.49,1.53),(1.02,.10,1.23),edge,.08),
        cube("Dark display recess",(-.13,-.548,1.53),(.90,.04,1.08),dark,.055),
        cube("Shelf 1",(-.13,-.582,1.43),(.83,.12,.058),cream,.018),
        cube("Shelf 2",(-.13,-.582,1.08),(.83,.12,.058),cream,.018),
        cube("Control column",(.50,-.51,1.43),(.25,.10,1.14),cream,.055),
        cube("Display panel",(.50,-.576,1.84),(.19,.045,.17),dark,.025),
        text_obj("Display glyph","01",(.50,-.606,1.84),.10,(.51,.94,.53)),
        cube("Delivery hatch frame",(-.04,-.50,.46),(1.06,.10,.52),edge,.07),
        cube("Delivery hatch recess",(-.04,-.562,.46),(.93,.025,.40),dark,.05),
        cube("Hatch grip lip",(-.04,-.61,.24),(.93,.085,.08),cream,.024),
        text_obj("Vending marquee","FORECAST", (0,-.512,2.43),.16,edge)]
    for i in range(3):
        for j in range(2):
            col=[(.98,.65,.30),(.59,.86,.64),(.55,.77,.94)][i]
            x=-.41+i*.27;z=1.22+j*.35
            parts.extend([ball("Product capsule",(x,-.604,z),(.088,.061,.117),col),
                          cube("Capsule collar",(x,-.655,z-.015),(.127,.018,.027),cream,.009),
                          text_obj("Tiny shelf label",str(i+1+j*3),(x,-.653,z-.16),.052,edge)])
    for i in range(3):
        parts.extend([cyl("Round selection button",(.5,-.58,1.56-i*.17),.065,.06,citrus,(math.pi/2,0,0)),
                      cyl("Button metal rim",(.5,-.566,1.56-i*.17),.080,.035,edge,(math.pi/2,0,0))])
    parts.extend([cube("Coin slot",(.5,-.593,.96),(.17,.045,.055),dark,.01),
                  cube("Machine side seam",(.727,0,1.25),(.02,.76,1.95),edge,.01)])
    flap=empty("Kiosk hinged hatch",(-.04,-.58,.63));flap.parent=r
    group(flap,[cube("Hatch moving flap",(0,-.005,-.185),(.91,.043,.37),(.14,.24,.26),.038),
                cube("Hatch hand grip",(0,-.035,-.32),(.34,.053,.04),cream,.015)])
    return group(r,parts)

def cloud(storm=False):
    r=empty("Pocket storm cloud")
    c=(.64,.70,.80) if storm else (.92,.95,.96)
    parts=[ball("Cloud puff A",(-.34,0,0),(.39,.28,.25),c),
           ball("Cloud puff D",(-.22,.08,.16),(.28,.25,.28),c),
           ball("Cloud puff E",(.28,.07,.16),(.25,.25,.28),c),
           ball("Cloud puff B",(0,0,.2),(.40,.35,.37),c),
           ball("Cloud puff C",(.40,.03,-.02),(.35,.27,.25),c),
           ball("Cloud base",(0,0,-.15),(.61,.27,.18),c)]
    if storm:
        for x,z in [(-.36,-.51),(0,-.70),(.34,-.43)]:
            parts.append(ball("Big rain bead",(x,0,z),(.066,.066,.14),(.14,.46,.82)))
        parts.extend([link_bar("Lightning top",(.15,-.23,-.24),(.03,-.23,-.51),.055,(1,.75,.12)),
                      link_bar("Lightning centre",(.03,-.23,-.51),(.18,-.23,-.51),.05,(1,.75,.12)),
                      link_bar("Lightning lower",(.18,-.23,-.51),(.02,-.23,-.82),.045,(1,.75,.12))])
    return group(r,parts)

def clipboard():
    r=empty("Inspection clipboard")
    parts=[cube("Board",(0,0,0),(.64,.12,.90),(.53,.29,.12),.07),
      cube("Paper",(0,-.07,-.01),(.53,.035,.75),(.97,.94,.83),.04),
      cube("Clip",(0,-.10,.34),(.28,.11,.10),(.21,.26,.29),.025)]
    for i in range(4):parts.append(cube("Paper line",(.025,-.094,.15-i*.14),(.34,.012,.024),(.30,.45,.43),.003))
    parts.extend([link_bar("Tick short",(-.19,-.12,-.26),(-.08,-.12,-.37),.025,(.13,.56,.3)),
                   link_bar("Tick long",(-.08,-.12,-.37),(.22,-.12,-.10),.025,(.13,.56,.3))])
    return group(r,parts)

def umbrella():
    r=empty("Emergency umbrella")
    yellow=(.91,.60,.12); grey=(.19,.24,.28)
    parts=[ball("Umbrella dome",(0,0,.60),(.67,.67,.24),yellow),
           link_bar("Umbrella shaft",(0,0,.65),(0,0,-.48),.036,grey),
           ball("Umbrella handle",(0,-.04,-.49),(.09,.09,.12),grey)]
    for j in range(8):
        angle=TAU*j/8
        parts.append(ball("Umbrella scallop",(.51*math.cos(angle),.51*math.sin(angle),.53),(.18,.18,.08),yellow))
    return group(r,parts)

def receipt():
    r=empty("Enormous paper receipt")
    return group(r,[cube("Paper receipt",(0,0,0),(.62,.08,1.15),(.98,.95,.82),.07),
        cyl("Rolled edge",(0,0,.53),.075,.63,(.98,.95,.82),(0,math.pi/2,0)),
        *[cube("Receipt line",(0,-.047,.31-j*.12),(.41 if j%2 else .33,.015,.02),(.37,.43,.42),.005) for j in range(7)]])

def cone():
    r=empty("Safety cone")
    base=cube("Cone base",(0,0,.08),(.72,.72,.14),(.23,.26,.28),.05)
    bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.30,radius2=.065,depth=.8,location=(0,0,.5))
    o=mat(bpy.context.object,"Amber cone",(.93,.38,.09))
    stripe=cyl("Cone white stripe",(0,0,.4),.221,.11,(.93,.92,.83))
    return group(r,[base,o,stripe])

def clock():
    r=empty("Mischievous clock")
    p=[cyl("Clock face",(0,0,0),.52,.18,(.89,.87,.68),(math.pi/2,0,0)),
      ring("Clock rim",(0,-.105,0),.51,.045,(.15,.36,.44)),
      link_bar("Hour hand",(0,-.125,0),(-.18,-.125,.20),.03,(.20,.24,.26)),
      link_bar("Minute hand",(0,-.13,0),(.24,-.13,.18),.023,(.20,.24,.26))]
    return group(r,p)

def parcel():
    r=empty("Mystery parcel")
    return group(r,[cube("Parcel cardboard",(0,0,.48),(1.05,.84,.96),(.72,.46,.24),.08),
                 cube("Paper tape",(0,0,.98),(.24,.86,.04),(.90,.76,.48),.02),
                 cube("Label",(.19,-.425,.55),(.33,.02,.21),(.95,.91,.78),.03)])

def bell():
    r=empty("Desk service bell")
    return group(r,[cyl("Bell base",(0,0,.05),.37,.1,(.15,.25,.31)),
      ball("Bell dome",(0,0,.26),(.32,.32,.24),(.94,.69,.2)),
      cyl("Bell plunger",(0,0,.51),.08,.1,(.17,.27,.31))])

def door():
    r=empty("Odd freestanding door")
    return group(r,[cube("Door surround",(0,0,1.24),(1.25,.25,2.48),(.47,.29,.18),.08),
      cube("Door leaf",(0,-.15,1.2),(.99,.17,2.15),(.22,.52,.53),.06),
      ball("Door handle",(.34,-.28,1.15),(.07,.07,.07),(.95,.68,.19))])

def airliner():
    r=empty("Original miniature passenger aircraft")
    cream=(.92,.95,.94);navy=(.12,.25,.45);teal=(.22,.62,.65)
    parts=[ball("Aircraft fuselage",(0,0,.18),(1.86,.36,.38),cream),
           ball("Aircraft rounded nose",(1.6,0,.18),(.43,.34,.31),cream),
           cube("Aircraft fuselage stripe",(0,-.349,.12),(2.98,.035,.075),teal,.014),
           ball("Cockpit glazing",(1.45,-.26,.32),(.24,.105,.115),navy),
           cube("Tail fin",(-1.24,0,.57),(.43,.12,.82),navy,.06)]
    for y in (-.72,.72):
        wing=cube("Rounded aircraft wing",(-.02,y,.17),(.81,1.28,.085),cream,.04);wing.rotation_euler.z=(-.25 if y<0 else .25);parts.append(wing)
        parts.append(ball("Jet engine",(.20,y,.03),(.25,.145,.15),navy))
        parts.append(cube("Horizontal stabilizer",(-1.29,y*.48,.25),(.43,.52,.068),cream,.03))
    for i in range(9):
        parts.append(ball("Cabin window",(-1.1+i*.24,-.35,.24),(.058,.022,.078),navy))
    for x in (-.55,.9):parts.extend([link_bar("Landing gear",(x,0,-.03),(x,0,-.25),.035,navy),ball("Rubber wheel",(x,0,-.27),(.09,.075,.09),(.12,.14,.17))])
    return group(r,parts)

def luggage(captain=False):
    r=empty("Captain suitcase" if captain else "Rolling suitcase")
    color=(.82,.29,.17) if captain else (.21,.52,.58);edge=(.17,.24,.29);gold=(.92,.65,.23)
    parts=[cube("Moulded luggage shell",(0,0,.64),(.82,.57,1.18),color,.13),cube("Luggage zipper",(.0,-.294,.64),(.043,.021,1.00),edge,.008)]
    for x in (-.29,.29):parts.append(ball("Luggage wheel",(x,-.002,.055),(.105,.12,.10),edge))
    for x in (-.13,.13):parts.append(link_bar("Retractable handle",(x,0,1.17),(x,0,1.50),.035,edge))
    parts.append(link_bar("Handle grip",(-.17,0,1.5),(.17,0,1.5),.054,edge))
    if captain:
        for x in (-.19,.19):parts.extend([ball("Suitcase eye whites",(x,-.30,.80),(.105,.044,.122),(.98,.95,.87)),ball("Suitcase pupil",(x,-.346,.80),(.041,.016,.052),edge)])
        parts.append(ball("Suitcase smile",(0,-.30,.58),(.115,.033,.046),(.18,.12,.10)))
        parts.extend([ball("Suitcase captain hat",(0,0,1.43),(.50,.36,.15),(.14,.23,.39)),cube("Gold cap band",(0,-.31,1.35),(.70,.09,.075),gold,.025),ball("Cap brim",(0,-.31,1.31),(.45,.23,.055),edge)])
    return group(r,parts)

def ticket_booth():
    r=empty("Encore ticket booth");parts=[cube("Ticket booth lower shell",(0,0,.55),(1.36,.72,1.0),(.14,.48,.48),.12),cube("Ticket desk counter",(0,-.03,1.08),(1.48,.86,.17),(.92,.79,.55),.07),cube("Ticket booth marquee",(0,.13,2.24),(1.48,.24,.43),(.91,.51,.22),.07)]
    for x in (-.62,.62):parts.append(cube("Booth vertical post",(x,.16,1.65),(.13,.17,1.0),(.16,.35,.39),.035))
    parts.extend([text_obj("Encore ticket sign","ENCORE TICKETS",(0,-.01,2.25),.145,(.12,.23,.31)),text_obj("Ticket price sign","£5",(0,-.38,.64),.26,(.96,.91,.7)),cube("Ticket roll",(0,-.31,1.22),(.32,.2,.13),(.96,.92,.82),.03)])
    return group(r,parts)

def background_person(name,loc,j=0,scale=.76):
    r=empty(name,loc)
    skin=[(.89,.64,.43),(.59,.36,.23),(.76,.49,.32),(.93,.72,.55)][j%4]
    jacket=[(.17,.48,.65),(.79,.41,.18),(.71,.33,.49),(.38,.58,.35)][j%4]
    parts=[ball(name+" jacket",(0,0,.8),(.30,.22,.43),jacket),ball(name+" clay face",(0,0,1.43),(.32,.29,.35),skin),ball(name+" hair",(0,.03,1.64),(.33,.28,.16),(.20,.15,.12))]
    for side in (-1,1):
        parts.extend([ball(name+" eye",(side*.12,-.266,1.47),(.037,.019,.045),(.10,.12,.14)),ball(name+" boot",(side*.15,-.04,.14),(.13,.21,.14),(.18,.21,.26)),link_bar(name+" sleeve",(side*.22,0,.96),(side*.42,-.07,.64),.10,jacket)])
    group(r,parts);r.scale=(scale,)*3;return r

BUILDERS={"vending_machine":vending,"cloud":cloud,"storm_cloud":lambda:cloud(True),"clipboard":clipboard,
          "umbrella":umbrella,"receipt":receipt,"warning_cone":cone,"clock":clock,"parcel":parcel,"bell":bell,"door":door,"airliner":airliner,"suitcase":luggage,"captain_case":lambda:luggage(True),"ticket_booth":ticket_booth}
LOC={"vending_machine":(.94,.08,0),"door":(1.03,.16,0),"cloud":(.84,-.12,2.55),"storm_cloud":(.86,-.12,2.56),
     "clipboard":(.85,-.52,1.34),"umbrella":(.94,-.07,2.21),"receipt":(.91,-.24,1.67),
     "warning_cone":(.95,-.67,0),"clock":(1.01,.12,1.7),"parcel":(1.03,.05,0),"bell":(1.02,-.1,.8),"airliner":(0,0,.55),"suitcase":(.9,-.1,.1),"captain_case":(.9,-.1,.45),"ticket_booth":(.9,.13,0)}

BUILDERS.update({"checkout":checkout,"banana":banana,"basket":basket,"price_tag":price_tag,"onion":onion})
LOC.update({"checkout":(.90,.30,.0),"banana":(.70,-.15,1.46),"basket":(.95,-.25,.03),"price_tag":(0,-.46,.40),"onion":(.86,.20,.02)})

def light_area(name,loc,power,color,size,target):
    bpy.ops.object.light_add(type="AREA",location=loc)
    o=bpy.context.object;o.name=name;o.data.energy=power;o.data.color=color;o.data.shape="DISK";o.data.size=size
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    return o

def set_dressing(stage):
    # A complete original miniature station, not a flat stage or outside footage.
    wall=(.24,.38,.39);rail=(.73,.59,.39);cream=(.91,.86,.73)
    palettes={"intro":(.38,.55,.54),"object":(.35,.49,.55),"reaction":(.55,.43,.33),
              "inspection":(.38,.53,.44),"escalation":(.25,.37,.47),"resolution":(.48,.56,.38)}
    wall=palettes.get(stage,wall)
    cube("Painted station upper wall",(0,3.20,4.5),(20,.24,9.0),wall,.035)
    cube("Warm terrazzo foundation",(0,1,-.135),(15,15,.27),(.37,.32,.25),.03)
    for i in range(-4,5):
        for j in range(-3,5):
            cols=[(.75,.59,.42),(.68,.51,.36),(.81,.67,.47),(.72,.55,.39)]
            x=i*.92+(j%2)*.46;y=j*.92
            cube("Ceramic floor tile",(x,y,.015),(.896,.896,.035),cols[(i*17+j*11)%4],.011)
    for i in range(-5,6):
        cube("Station lower wall panel",(i*.90,3.045,.65),(.87,.11,1.27),(.54,.43,.30),.045)
        cube("Recessed panel inset",(i*.90,2.975,.65),(.70,.035,1.08),(.64,.50,.34),.04)
    cube("Wood dado rail",(0,2.93,1.34),(12,.19,.095),rail,.025)
    cube("Station skirting",(0,2.95,.08),(12,.16,.14),(.38,.28,.19),.035)
    # Window panes, brass frame, tactile wall-mounted notice; in the lens background.
    cube("Window dark frame",(0,3.02,2.64),(3.20,.18,2.0),(.22,.28,.26),.09)
    cube("Window inset",(0,2.91,2.65),(2.97,.055,1.76),(.66,.76,.75),.04)
    for x in (-.78,.78):
        cube("Window brass mullion",(x,2.86,2.65),(.055,.09,1.78),rail,.015)
    cube("Window horizontal brass detail",(0,2.86,2.65),(2.99,.09,.05),rail,.015)
    cube("Deep window sill",(0,2.80,1.72),(3.29,.35,.12),(.70,.52,.31),.04)
    # Generic original sign, not branding. Reflected light and soft shadows.
    cube("Station noticeboard",(-2.25,2.92,2.42),(1.03,.13,.91),(.21,.30,.29),.055)
    cube("Noticeboard paper",(-2.25,2.83,2.42),(.86,.044,.72),cream,.025)
    text_obj("Notice title","NOTICE",(-2.25,2.801,2.65),.13,(.18,.32,.30))
    for z in (2.46,2.34,2.22):
        cube("Noticeboard line",(-2.25,2.801,z),(.62,.016,.021),(.40,.42,.33),.004)
    # Continuous miniature bench in background, with rounded hand-turned legs.
    for z in (.54,.87,1.02):
        cube("Bench wooden slat",(2.05,1.90,z),(1.54,.28,.10),(.60,.43,.25),.045)
    for x in (1.48,2.62):
        cube("Bench leg",(x,1.89,.27),(.12,.32,.52),(.23,.29,.28),.035)
    cube("Bench seat",(2.05,1.72,.53),(1.58,.47,.10),(.65,.47,.27),.05)
    # Potted handcrafted leaves, small set details, no downloaded asset.
    for x,y in [(-2.33,1.71),(2.90,2.40)]:
        cyl("Terracotta pot",(x,y,.22),.29,.43,(.68,.34,.22))
        cyl("Pot top rim",(x,y,.43),.32,.095,(.75,.40,.25))
        for j in range(7):
            a=TAU*j/7
            v=Vector((x+.23*math.cos(a),y+.23*math.sin(a),.83+.10*(j%2)))
            link_bar("Plant stem",(x,y,.44),v,.018,(.24,.40,.20))
            leaf=ball("Eucalyptus leaf",v,(.105,.043,.23),(.22+.04*(j%3),.48+.04*(j%2),.29))
            leaf.rotation_euler=(.36*math.sin(a),.65*math.cos(a),a)

def airplane_seat(loc,color=(.16,.34,.55),name="Cabin seat"):
    r=empty(name,loc);parts=[cube(name+" cushion",(0,-.12,.48),(.67,.60,.16),color,.085),cube(name+" back",(0,.16,1.03),(.68,.20,1.09),color,.10),cube(name+" headrest",(0,.03,1.48),(.51,.13,.26),(.85,.80,.68),.06)]
    for side in (-1,1):
        parts.extend([cube(name+" foot",(side*.22,.05,.23),(.11,.48,.42),(.22,.30,.38),.025),cube(name+" armrest",(side*.38,-.02,.78),(.09,.62,.10),(.62,.67,.63),.03)])
    return group(r,parts)

def airport_window(x,y,z,width=1.45,height=1.24):
    cube("Aircraft window thick rim",(x,y,z),(width,.18,height),(.46,.60,.65),.18)
    cube("Aircraft window glazing",(x,y-.104,z),(width*.82,.035,height*.81),(.57,.81,.95),.12)
    for n in range(3):
        ball("Sky cloud outside window",(x+width*(-.26+n*.21),y-.132,z+.10+n*.08),(.19,.025,.07),(.95,.97,.96))

def location_set(location,stage):
    navy=(.16,.27,.40);cream=(.88,.88,.83);teal=(.17,.49,.52);gold=(.91,.60,.19)
    if location=="station":return set_dressing(stage)
    if location=="portrait":
        cube("Matte warm studio floor",(0,0,-.12),(30,30,.23),(.54,.49,.40),.03)
        cube("Soft studio background",(0,3.4,3.6),(25,.30,12),(.40,.48,.46),.04)
        return
    if location=="aircraft_cabin":
        cube("Cabin curved back wall",(0,3.2,2.9),(13,.28,5.7),(.82,.86,.84),.14)
        cube("Blue cabin carpet",(0,0,-.10),(13,13,.2),(.23,.34,.45),.04)
        cube("Cabin aisle runner",(0,0,.006),(1.5,13,.02),(.36,.47,.60),.015)
        for x in (-3.5,-1.75,0,1.75,3.5):airport_window(x,3.02,2.3,1.2,1.16)
        for x in (-2.2,2.2):
            for y in (-1.5,.1,1.75):airplane_seat((x,y,0))
            cube("Cabin overhead luggage rack",(x,1.9,3.12),(2.6,2.35,.55),cream,.13)
        cube("Cabin ceiling light",(0,1.3,3.68),(1.4,5.8,.08),(.96,.93,.79),.04)
        background_person("Row twelve passenger",(-2.15,1.05,.49),0,.83)
        background_person("Alarmed passenger",(2.15,1.05,.49),2,.83)
        text_obj("Row marker","ROW 12",(-1.75,2.91,3.20),.17,navy)
        for x in (-3.5,-1.75,0,1.75,3.5):
            cube("Cabin lower side panel",(x,2.99,1.28),(1.6,.12,.67),(.68,.74,.75),.06)
        for x in (-1.01,1.01):
            cube("Cabin overhead light strip",(x,1.35,3.60),(.13,5.65,.055),(.97,.95,.83),.025)
        cube("Seat twelve label",(-2.0,.94,2.01),(.40,.045,.19),navy,.04)
        text_obj("Seat row number","12",(-2.0,.91,2.01),.13,cream)
    elif location=="cockpit":
        cube("Cockpit hull",(0,3,2.6),(11,.34,5.3),(.32,.42,.47),.23)
        cube("Cockpit floor",(0,0,-.105),(12,10,.21),(.29,.34,.39),.035)
        for x in (-1.65,1.65):
            cube("Cockpit glass frame",(x,2.82,2.62),(3.2,.18,1.75),navy,.09);cube("Cockpit windshield",(x,2.70,2.62),(2.92,.03,1.49),(.60,.79,.89),.07)
            cube("View runway outside",(x,2.66,2.13),(2.75,.018,.34),(.38,.52,.52),.015)
            for j in range(3):
                ball("Cloud outside windshield",(x-.83+j*.72,2.657,2.88+.06*(j%2)),(.30,.012,.11),(.91,.95,.96))
            for j in range(4):
                cube("Runway perspective marking",(x-.07,2.64,2.05+j*.075),(.13+.038*j,.017,.014),cream,.002)
        cube("Flight instrument console",(0,1.5,.71),(5.6,.74,1.43),(.18,.25,.31),.13)
        for x in (-1.9,-.65,.65,1.9):
            cube("Instrument screen",(x,1.095,1.04),(1.08,.09,.63),(.07,.12,.16),.055)
            for dy in (-.12,.11):cube("Flight screen glow",(x,1.035,1.05+dy),(.72,.025,.075),(.27,.74,.60),.015)
            for j in range(4):ball("Avionics button",(x-.36+j*.24,1.027,.74),(.055,.025,.04),(.58,.63,.63))
        for x in (-1.7,1.7):airplane_seat((x,2.0,0),(.29,.36,.42),"Pilot chair")
        for x in (-1.25,1.2):
            cyl("Yoke stem",(x,-.02,.83),.067,.65,navy)
            tor=ring("Control wheel",(x,-.06,1.19),.31,.062,(.15,.18,.24));tor.rotation_euler=(math.pi/2,0,0)
        cube("Throttle housing",(1.0,-.24,.57),(.58,.48,1.04),navy,.08)
        link_bar("Throttle lever",(1.,-.29,1.06),(1.,-.50,1.52),.065,gold)
        ball("Throttle handle",(1.,-.50,1.52),(.12,.09,.11),(.86,.38,.23))
    elif location=="runway":
        cube("Airfield grass",(0,0,-.16),(30,35,.31),(.45,.61,.35),.02)
        cube("Runway tarmac",(0,0,.005),(18,3.8,.035),(.25,.30,.34),.012)
        for x in range(-8,9,2):cube("Runway white dash",(x,0,.029),(.9,.09,.018),(.92,.92,.81),.002)
        for y in (-1.72,1.72):
            cube("Runway edge stripe",(0,y,.03),(18,.10,.018),gold,.002)
        cube("Terminal exterior",(0,3.8,.76),(13,1.4,1.52),(.64,.72,.70),.09)
        for x in range(-5,6):cube("Terminal outside window",(x,3.085,1.03),(.82,.06,.68),(.29,.48,.58),.035)
        cube("Control tower stem",(4.3,4.2,1.61),(.74,.74,2.9),cream,.05)
        cube("Control tower cabin",(4.3,4.2,3.07),(1.34,1.08,.66),(.30,.49,.58),.05)
        for x in (-7,-3,1,5,9):
            for y in (-1.94,1.94):
                cyl("Runway low lamp",(x,y,.12),.055,.21,(.20,.23,.25));ball("Runway light indicator",(x,y,.25),(.06,.06,.044),(.89,.74,.28))
        for x in (-6,-3,0,3,6):
            cube("Terminal roof parapet",(x,3.8,1.60),(2.85,1.52,.12),cream,.04)
        # Distant hills and natural sky establish a real exterior.
        for j,x in enumerate(range(-18,19,6)):
            hill=ball("Distant grassy hill",(x,12,-.55),(5.5,2.5,2.15+(.5 if j%2 else .0)),(.43,.60,.47))
        for j,x in enumerate((-8,-3,4,11)):
            for k in range(3):ball("Distant cloud",(x+k*.64,14,5.4+(j%2)*.6+k*.06),(.92,.27,.35),(.95,.96,.97))
    elif location=="terminal":
        cube("Terminal terrazzo",(0,0,-.105),(15,12,.21),(.71,.69,.58),.035)
        cube("Airport glass back wall",(0,3.20,2.7),(14,.20,5.4),(.77,.83,.80),.04)
        for x in (-4.5,-2.25,0,2.25,4.5):
            cube("Terminal structural mullion",(x-1.08,3.0,2.7),(.13,.14,4.60),navy,.025)
            cube("Glass pane",(x,3.07,2.7),(1.98,.04,3.40),(.37,.61,.70),.07);cube("Window sill",(x,2.98,1.0),(2.05,.14,.10),navy,.015)
        cube("Departures board",(-1.8,2.91,2.88),(3.1,.13,.93),navy,.07)
        for x in (-3.7,0,3.7):
            cube("Airport ceiling light",(x,.35,3.83),(2.65,.30,.08),(.92,.95,.95),.035)
        text_obj("Gate sign","DEPARTURES",(-1.8,2.83,3.08),.20,gold);text_obj("Gate status","ENCORE - LANDING 6",(-1.8,2.825,2.73),.16,(.92,.94,.80))
        for x,y,j in [(-2.3,1.0,0),(-1.3,1.6,1),(.0,2.0,2),(2.5,1.7,3)]:background_person("Queue passenger "+str(j),(x,y,0),j,.82)
        for x in (-1.1,.0,1.1):cyl("Queue post",(x,1.15,.62),.045,1.18,navy);ball("Queue post crown",(x,1.15,1.22),(.08,.08,.08),gold)
        link_bar("Queue ribbon",(-1.1,1.15,1.10),(1.1,1.15,1.10),.035,(.77,.24,.26))
    elif location=="baggage_claim":
        cube("Baggage claim floor",(0,0,-.10),(15,11,.20),(.47,.58,.61),.03)
        cube("Baggage reclaim wall",(0,3.1,2.6),(15,.24,5.2),(.78,.82,.77),.08)
        cube("BAGGAGE CLAIM sign",(0,2.95,2.8),(3.3,.15,.58),teal,.07);text_obj("Baggage claim label","BAGGAGE CLAIM",(0,2.86,2.80),.26,(.95,.91,.78))
        cube("Conveyor rounded base",(0,.75,.35),(5.9,1.92,.7),(.22,.32,.37),.13)
        cube("Conveyor belt",(0,.75,.75),(5.78,1.8,.12),(.13,.20,.23),.035)
        for x in [i*.36 for i in range(-7,8)]:cube("Conveyor belt groove",(x,.75,.817),(.024,1.62,.013),(.36,.41,.43),.002)
        for j,x in enumerate((-2.0,2.1)):
            bag=luggage(False);bag.location=(x,.75,.82);bag.scale=(.62,)*3
        background_person("Passenger waiting",(2.45,2.1,0),1,.79)
        for y in (-1.45,-.65,.15,1.0,1.9):
            cube("Baggage floor grout",(0,y,.008),(14,.015,.007),(.55,.59,.58),.001)
        for x in (-3.2,-1.6,0,1.6,3.2):
            cube("Vertical baggage wall panel seam",(x,2.95,1.5),(.027,.025,3.0),(.65,.70,.68),.002)
    elif location in ("kitchen","shop","street"):
        cube("Location floor",(0,0,-.10),(14,12,.2),(.66,.58,.47) if location!="street" else (.35,.42,.43),.03)
        cube("Location wall",(0,3.2,2.75),(14,.24,5.5),(.78,.69,.54) if location=="kitchen" else (.54,.72,.67),.05)
        if location=="kitchen":
            for x in (-2.1,0,2.1):cube("Kitchen cabinet",(x,2.4,.60),(1.89,.72,1.2),teal,.07);cube("Kitchen worktop",(x,2.4,1.24),(1.98,.82,.13),cream,.05)
            airport_window(0,3.0,2.55,2.8,1.5)
        elif location=="shop":
            for x in (-2.2,2.2):
                cube("Store shelf",(x,2.4,1.24),(1.88,.50,2.46),navy,.08)
                for z in (.40,1.0,1.6,2.15):
                    cube("Shop shelf plank",(x,2.1,z),(1.74,.57,.10),cream,.03)
                    for j in (-1,0,1):cube("Shop packaged item",(x+j*.46,1.96,z+.21),(.30,.24,.32),[teal,gold,(.73,.32,.36)][j+1],.06)
            text_obj("Shop sign","CHECKOUT",(0,2.99,2.7),.32,navy)
        else:
            for x in (-3,-1.3,1.3,3):airport_window(x,2.98,2.1,1.1,1.5)
            cube("Pavement curb",(0,1.9,.14),(14,.5,.25),(.71,.70,.62),.03);cube("Road marking",(0,-.55,.018),(6,.12,.013),cream,.006)
    else:raise ValueError("Unknown location")

def hide_actor(root):
    root.hide_render=True
    for o in root.children_recursive:o.hide_render=True

def setup(stage,props,width,height,threads,location="station",action="idle",character="auto"):
    # Appended native rig contains hidden custom shapes not selected by object.select_all.
    # Clean only our previously appended cast collections before the legacy cleanup.
    for c in list(bpy.data.collections):
        if c.get("storyline_native_dex"):
            for obj in list(c.all_objects):
                bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.collections.remove(c)
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:bpy.data.meshes.remove(mesh)
    scene=bpy.context.scene
    engine=os.getenv("STORYLINE_RENDER_ENGINE","EEVEE").upper()
    if engine not in ("EEVEE","CYCLES","WORKBENCH"):
        raise ValueError("STORYLINE_RENDER_ENGINE must be EEVEE, CYCLES or WORKBENCH")
    scene.render.engine={"EEVEE":"BLENDER_EEVEE" if bpy.app.version>=(5,0,0) else "BLENDER_EEVEE_NEXT","CYCLES":"CYCLES","WORKBENCH":"BLENDER_WORKBENCH"}[engine]
    samples=int(os.getenv("STORYLINE_RENDER_SAMPLES","16" if width<=540 else "48"))
    if not 1<=samples<=256:raise ValueError("STORYLINE_RENDER_SAMPLES must be 1 to 256")
    scene.cycles.device="CPU";scene.cycles.samples=samples;scene.cycles.use_denoising=False
    scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=3
    scene.eevee.taa_render_samples=samples
    scene.render.resolution_x=width;scene.render.resolution_y=height;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.threads_mode="FIXED";scene.render.threads=threads
    scene.render.film_transparent=False
    scene.view_settings.view_transform="AgX" if engine!="WORKBENCH" else "Standard"
    if engine!="WORKBENCH":
        scene.view_settings.look="AgX - Medium High Contrast"
        scene.view_settings.exposure=-.15
    sh=scene.display.shading;sh.light="STUDIO";sh.color_type="MATERIAL"
    sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type="BOTH";sh.show_specular_highlight=True;sh.background_type="WORLD";sh.shadow_intensity=.32
    sh.cavity_ridge_factor=.8;sh.cavity_valley_factor=.7
    scene.world.color=(.35,.43,.45);scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.22,.29,.35,1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.30
    location_set(location,stage)
    # Soft key and cool fill; bright warm rim separates matte clay from set.
    light_area("Warm window key",(-3.4,-3.8,5.9),700,(1.0,.79,.61),3.45,(0,0,1.5))
    light_area("Cool soft fill",(3.4,-3.2,3.7),300,(.68,.83,1.0),3.6,(0,0,1.4))
    light_area("Amber edge light",(2.0,2.4,5.0),840,(1.0,.78,.52),2.7,(0,0,1.55))
    if location=="runway":
        scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.37,.62,.87,1)
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.75
        sun_data=bpy.data.lights.new("Warm outdoor sun","SUN");sun_data.energy=1.5;sun_data.angle=.16;sun_data.color=(1.0,.92,.77)
        sun=bpy.data.objects.new("Warm outdoor sun",sun_data);scene.collection.objects.link(sun);sun.rotation_euler=(.48,-.38,-.42)
    if stage=="escalation":
        light_area("Storm blue fill",(.9,-.15,3.4),48,(.30,.55,1.0),.70,(1.0,-.35,1.5))
    variant={"pip":"inspector","milo":"milo","captain":"pilot","clerk":"agent","none":"inspector","barry":"barry"}.get(character)
    if variant is None:variant="pilot" if location=="cockpit" else "passenger" if location=="aircraft_cabin" else "agent" if location=="terminal" else "inspector"
    if character=="dex":
        # Use an authored, textured and articulated native Blender rig. Missing
        # asset is an explicit error, never a fallback to the rejected toy cast.
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from rig_character import append_dex,apply_pose
        actor,head=append_dex(scene,location=(-.80,-.20,.035),scale=1.42)
        apply_pose(head,"neutral")
        # Texture-driven native skin needs less fill than the clay toy material.
        for light_ob in scene.objects:
            if light_ob.type=="LIGHT" and light_ob.data.type=="AREA":light_ob.data.energy*=.67
        scene.view_settings.exposure=-.38
        if location=="portrait":actor.location.x=0
    else:
        actor,head=(make_barry() if variant=="barry" else make_inspector(variant));actor.location=(-.86,-.15,.03)
    if character=="none" or action in ("takeoff","luggage_pilot"):hide_actor(actor)
    motion=[]
    for n,name in enumerate(props[:3]):
        if name not in BUILDERS:continue
        obj=BUILDERS[name]();loc=Vector(LOC[name])
        if name=="captain_case" and location=="baggage_claim":loc=Vector((.72,.75,.84))
        if name=="captain_case" and location=="cockpit":loc=Vector((-.55,-.25,.3));obj.scale=(1.25,)*3
        if n and name in ("clipboard","receipt","clock","bell","warning_cone","parcel"):loc.x=.42+(.42*n);loc.y=-.48-n*.14
        if name in ("cloud","storm_cloud") and len([p for p in props[:n] if p in ("cloud","storm_cloud")]):loc.x+=.50;loc.z+=.23
        if name=="price_tag" and variant=="barry":
            obj.parent=head;loc=Vector((-.09,-.438,1.04));obj.scale=(.84,)*3
        elif name=="clipboard" and stage in ("inspection","resolution") and character!="dex":
            # Board actually follows the arm, not floating beside the character.
            hand=bpy.data.objects.get("Pip right hand")
            obj.parent=hand;loc=Vector((.11,-.17,.13));obj.rotation_euler.y=.14
        else:
            if name in ("clipboard","receipt"):obj.rotation_euler.y=.14
        obj.location=loc
        motion.append((name,obj,loc.copy()))
    bpy.ops.object.camera_add()
    camera=bpy.context.object;camera.name="Cinematic vertical miniature camera";camera.data.type="PERSP"
    camera.data.sensor_fit="VERTICAL";camera.data.sensor_height=32;camera.data.clip_end=100
    camera.data.dof.use_dof=engine!="WORKBENCH";camera.data.dof.aperture_fstop=4.5
    scene.camera=camera
    # Shared profile, with expensive ray tracing opt-in for final quality.
    if os.getenv("STORYLINE_FILMCRAFT","0")=="1":
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from filmcraft import apply_profile
        print("STORYLINE_FILMCRAFT",apply_profile(scene,"outdoor_day" if location=="runway" else "interior"),flush=True)
    print("STORYLINE_RENDER_BACKEND",scene.render.engine,"SAMPLES",samples,flush=True)
    return scene,actor,head,motion,camera

def shot_dex(scene,actor,rig,motion,camera,stage,t,location,action):
    from rig_character import blend_pose
    arc=math.sin(math.pi*t);p=TAU*t
    # Coherent acting beats rather than whole-body floating. Feet stay planted
    # during speech/reactions; arm and expression controls actually deform meshes.
    target_pose={"intro":"explain","object":"disbelief","reaction":"react",
                 "inspection":"disbelief","escalation":"shrug","resolution":"disbelief"}.get(stage,"neutral")
    if action in ("point","scan","label","pilot"):target_pose="explain"
    elif action in ("react","clap"):target_pose="react"
    elif action in ("sulk","conveyor"):target_pose="disbelief"
    elif action in ("walk","queue"):target_pose="neutral"
    blend_pose(rig,"neutral",target_pose,arc)
    actor.location=(0 if location=="portrait" else -.80,-.20,.035)
    actor.rotation_euler.z=.045*math.sin(p)
    checkout_shot=location=="shop" and stage=="reaction" and any(n=="checkout" for n,_,_ in motion)
    if checkout_shot:
        # The expression is the story: Dex turns toward the accusing machine,
        # and the unreasonable prompt/banana are framed beside his face.
        actor.location.x=-.40;actor.location.y=-.43
        actor.rotation_euler.z=.16+.07*arc
    if action=="weigh": # Move to the checkout only when the storyboard asks.
        actor.location.x=-.8+.42*arc
    # Props are explicitly staged; native actor uses continuously sampled
    # rig transformations. Object-only physical movements remain deterministic.
    for i,(name,obj,base) in enumerate(motion):
        obj.location=base.copy();angle=p+i*.7
        if name in ("cloud","storm_cloud"):
            obj.location.z+=.15*math.sin(angle)
            if stage=="escalation":obj.location.z+=.28*arc
            if name=="storm_cloud":
                for j,child in enumerate(ch for ch in obj.children if ch.name.startswith("Big rain bead")):
                    child.location.z=-.35-((t*2.3+j*.28)%1)*.56
        elif name in ("receipt","clipboard","clock","umbrella","bell"):
            obj.rotation_euler.y=.1*math.sin(angle)
        if action=="scan" and name=="banana":
            obj.location.x-=.32*arc;obj.location.y-=.16*arc
        if checkout_shot and name=="checkout":
            obj.location=(.45,.25,0);obj.scale=(.79,)*3
        if checkout_shot and name=="banana":
            obj.location=(.70,.10,1.12);obj.scale=(.67,)*3
        if action=="conveyor" and name in ("suitcase","captain_case"):
            obj.location.x=base.x-1.1+2.2*t
        if action=="takeoff" and name=="airliner":
            obj.location.x=base.x-1.1+2.2*t;obj.location.z=base.z+.15+1.2*t*t
    # Native rig has a human-scaled silhouette. Frame the lead at about 76% of
    # the portrait height for single-subject shots, or preserve room for props.
    if checkout_shot:
        target=Vector((.02,-.02,1.83));distance=4.15;lens=42;camx=.27
    elif location=="portrait" or (not motion and stage in ("reaction","resolution")):
        x=actor.location.x;target=Vector((x,-.13,1.41));distance=4.35;lens=43;camx=x+.30
    elif stage=="reaction":
        x=actor.location.x;target=Vector((x,-.04,1.74));distance=4.55;lens=46;camx=x+.36
    else:
        target=Vector((-.16,0,1.42));distance=6.15;lens=42;camx=.55
    camera.location=(camx+.10*arc,-distance+.11*t,2.05+.035*arc)
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens=lens;camera.data.sensor_fit="VERTICAL";camera.data.sensor_height=32
    camera.data.dof.focus_distance=(camera.location-target).length;camera.data.dof.aperture_fstop=4.5

def shot(scene,actor,head,motion,camera,stage,t,location="station",action="idle"):
    if actor.get("native_dex"):
        return shot_dex(scene,actor,head,motion,camera,stage,t,location,action)
    # Pose arcs, three-dimensional prop movement and distinct framing.
    p=TAU*t;arc=math.sin(math.pi*t);wobble=math.sin(p)
    actor.location=(-.86,-.15,.03)
    actor.rotation_euler=(0,0,-.055)
    head.rotation_euler=(.025*math.sin(p+.7),0,.09*wobble)
    # Reset every limb each frame so disjoint checkpoint renders match.
    for side in ("left","right"):
        for joint in ("hip","knee","foot"):
            limb=bpy.data.objects.get("Pip "+side+" "+joint)
            if limb:limb.rotation_euler=(0,0,0)
    # Head, shoulders and elbows are independently articulated.
    left=bpy.data.objects["Pip left shoulder"];right=bpy.data.objects["Pip right shoulder"]
    le=bpy.data.objects["Pip left elbow"];re=bpy.data.objects["Pip right elbow"]
    left.rotation_euler=(.06,.12,.01);right.rotation_euler=(.06,-.15,-.01)
    le.rotation_euler=(0,.26,0);re.rotation_euler=(0,-.22,0)
    pose={"intro":(-.38,-.32,-.18,-.20),"object":(.05,-.95,.13,-.38),
          "reaction":(.78,-.68,.44,-.62),"inspection":(.1,-.68,.21,-.68),
          "escalation":(.80,-.88,.68,-.66),"resolution":(.10,-.58,.18,-.62)}.get(stage,(.2,-.3,.2,-.3))
    left.rotation_euler.y=pose[0]+.14*wobble;right.rotation_euler.y=pose[1]-.16*wobble
    le.rotation_euler.y=pose[2]+.16*arc;re.rotation_euler.y=pose[3]-.15*arc
    if stage in ("reaction","escalation"):
        actor.location.x-=.06*arc;actor.location.z+=.07*arc
        actor.rotation_euler.x=-.11*arc;actor.rotation_euler.y=.09*arc
        head.rotation_euler.x=-.10*arc;head.rotation_euler.z=.25*arc
    elif stage=="object":
        actor.rotation_euler.y=-.10*arc;head.rotation_euler.z=.19*arc
    elif stage=="inspection":
        head.rotation_euler.x=.11*arc;head.rotation_euler.z=.06
    mouth=bpy.data.objects.get("Pip mouth");lip=bpy.data.objects.get("Pip lower lip")
    if mouth and lip:
        if actor.get("comedy_character"):
            mouth.scale.x=.15+.05*arc;mouth.scale.z=.075+.05*arc if stage in ("reaction","escalation") else .045+.025*arc
            lip.location.z=.18-.025*arc
        elif stage in ("reaction","escalation"):mouth.scale.z=.059+.045*arc;mouth.scale.x=.070;lip.location.z=-.095
        elif stage=="resolution":mouth.scale.x=.10;mouth.scale.z=.030;lip.location.z=-.058
        else:mouth.scale.x=.065+.018*arc;mouth.scale.z=.023+.011*arc
    for key in ("L","R"):
        eye=bpy.data.objects.get("Pip eye "+key)
        brow=bpy.data.objects.get("Eyebrow "+key)
        if eye:
            blink=.20 if .47<t<.52 and stage not in ("reaction","escalation") else 1.0
            eye.scale.z=blink*(1.06 if stage in ("reaction","escalation") else 1.0)
            eye.location.x=((-1 if key=="L" else 1)*actor.get("eye_spacing",.179))+(.019*arc if stage in ("object","escalation") else 0)
        if brow:brow.location.z=(.040*arc if stage in ("reaction","escalation") else -.006*arc)
    # The hatch opens before the cloud exits, and droplets fall rather than
    # remaining glued to a static prop.
    flap=bpy.data.objects.get("Kiosk hinged hatch")
    if flap:flap.rotation_euler.x=-1.18*min(1,t/.23) if stage=="escalation" else 0
    for j,(name,obj,base) in enumerate(motion):
        angle=p+j*.6;obj.location=base.copy()
        if name in ("cloud","storm_cloud"):
            obj.location.z+=.16*math.sin(angle)
            obj.location.x+=.13*math.sin(angle*.5)
            obj.rotation_euler.z=.12*math.sin(angle)
            if stage=="escalation" and any(x[0]=="vending_machine" for x in motion):
                ramp=min(1,max(0,(t-.10)/.62));ramp=ramp*ramp*(3-2*ramp)
                obj.location.z=.65+(base.z-.65)*ramp+.13*math.sin(angle)*ramp
                obj.location.y=-.76+.12*ramp;obj.scale=(.42+.58*ramp,)*3
            if name=="storm_cloud":
                for k,child in enumerate(ch for ch in obj.children if ch.name.startswith("Big rain bead")):
                    child.location.z=-.35-((t*2.3+k*.28)%1)*.56
                    child.location.x=(-.33,0,.34)[k%3]
                for child in obj.children:
                    if child.name.startswith("Lightning"):child.hide_render=(int(t*11)%4==1)
        elif name=="clipboard" and obj.parent is not None:
            obj.location=base;obj.rotation_euler.y=.14+.08*arc
        elif name in ("clipboard","receipt","umbrella","clock"):
            obj.location.z+=.09*math.sin(angle);obj.rotation_euler.y=.14+.12*math.sin(angle)
        elif name in ("parcel","bell"):
            obj.location.z+=.08*arc;obj.rotation_euler.z=.13*math.sin(angle)
        elif name=="warning_cone":obj.rotation_euler.y=.06*math.sin(angle)
    # Each selected story action drives different body and prop movement.
    if action=="clap":
        beat=(math.sin(t*TAU*4)+1)*.5
        left.rotation_euler=(.22,-.08,1.60+beat*.50);right.rotation_euler=(.22,.08,-1.60-beat*.50)
        le.rotation_euler=(.18,.12,.35+beat*.21);re.rotation_euler=(.18,-.12,-.35-beat*.21)
        actor.location.z+=.055*math.sin(t*TAU*4)**2
        head.rotation_euler.z=.18*math.sin(t*TAU)
    elif action=="pilot":
        left.rotation_euler=(.08,-.38,.95);right.rotation_euler=(.12,-.52-arc*.42,-.60);re.rotation_euler.y=-.42*arc
        throttle=bpy.data.objects.get("Throttle handle")
        if throttle:throttle.location.y=-.50-.15*arc
        head.rotation_euler.z=.25*arc
    elif action=="takeoff":
        for name,obj,base in motion:
            if name=="airliner":obj.location=(base.x-1.10+2.35*t,base.y,base.z+.15+1.2*t*t);obj.rotation_euler=(0,-.13*arc,-.09*arc)
    elif action=="queue":
        actor.rotation_euler.z=.20*arc;right.rotation_euler.y=-.5-.22*arc
        people=[ob for ob in bpy.context.scene.objects if ob.name.startswith("Queue passenger ") and ob.type=="EMPTY"]
        for j,o in enumerate(people):
            if "base_x" not in o:o["base_x"]=o.location.x
            o.location.x=o["base_x"]+.10*arc*math.sin(j+1)
    elif action=="conveyor":
        for name,obj,base in motion:
            if name in ("captain_case","suitcase"):obj.location.x=base.x-1.1+2.20*t;obj.rotation_euler.z=.12*wobble
        head.rotation_euler.z=.34*arc;actor.location.x=-.86-.12*arc
    elif action=="luggage_pilot":
        for name,obj,base in motion:
            if name=="captain_case":obj.rotation_euler.y=.08*wobble;obj.rotation_euler.z=.16*math.sin(2*p);obj.location.z=base.z+.03*arc
    elif action=="walk":
        actor.location.x=-1.6+1.2*t
        actor.rotation_euler.z=math.pi*.42
        cycle=TAU*t*2
        actor.location.z+=.026*(1-math.cos(cycle*2))
        actor.rotation_euler.y=.045*math.sin(cycle)
        for side,phase in (("left",0),("right",math.pi)):
            a=cycle+phase
            hip=bpy.data.objects["Pip "+side+" hip"];knee=bpy.data.objects["Pip "+side+" knee"];foot=bpy.data.objects["Pip "+side+" foot"]
            hip.rotation_euler.x=.42*math.sin(a)
            knee.rotation_euler.x=.60*max(0,math.sin(a))
            foot.rotation_euler.x=-.16*math.sin(a)
        left.rotation_euler.x=.32*math.sin(cycle+math.pi);right.rotation_euler.x=.32*math.sin(cycle)
    elif action=="point":right.rotation_euler.y=-1.0-.24*arc
    elif action=="scan":
        right.rotation_euler.y=-.80-.40*arc;right.rotation_euler.z=-.55;head.rotation_euler.z=.18*arc
        for name,obj,base in motion:
            if name=="banana":obj.location.y=base.y-.25*arc;obj.location.x=base.x-.38*arc
    elif action=="weigh":
        actor.location=(.96,-.04,.02+1.23*arc);actor.rotation_euler.y=.12*wobble
        left.rotation_euler.y=.38;right.rotation_euler.y=-.38
        head.rotation_euler.z=.17*arc
    elif action=="label":head.rotation_euler.z=.12*wobble;right.rotation_euler.y=-1.08-.25*arc
    elif action=="sulk":
        actor.rotation_euler.x=.06;head.rotation_euler.x=.10+.06*arc;head.rotation_euler.z=.08*wobble
        left.rotation_euler.y=.12;right.rotation_euler.y=-.15
    elif action=="react":actor.rotation_euler.x=-.12*arc;head.rotation_euler.z=.22*wobble
    # Distinct story beats: establishing wide, inspection close-in, reaction
    # close-up, escalation wide and low; foreground props have depth.
    target_x,target_z,distance,lens,orbit,cam_z={
      "intro":(.0,1.40,9.7,47,1.2,3.75),"object":(.28,1.55,8.9,50,1.0,3.22),
      "reaction":(-.59,1.65,7.8,57,-.6,2.95),"inspection":(-.14,1.51,9.1,56,.9,3.35),
      "escalation":(-.06,1.50,9.8,44,1.0,3.25),"resolution":(-.04,1.42,9.6,50,.8,3.55)
    }.get(stage,(0,1.4,9.6,53,.7,3.6))
    if location=="portrait":target_x,target_z,distance,lens,orbit,cam_z=(-.80,1.46,7.8,58,.30,2.65)
    elif location=="shop":target_x,target_z,distance,lens,orbit,cam_z=(.05,1.52,8.7,48,.4,3.10)
    elif location=="kitchen":target_x,target_z,distance,lens,orbit,cam_z=(.02,1.48,7.6,51,.55,3.05)
    elif location=="aircraft_cabin":target_x,target_z,distance,lens,orbit,cam_z=(-.55,1.50,7.0,49,.45,2.9)
    elif location=="cockpit":target_x,target_z,distance,lens,orbit,cam_z=(-.28,1.52,7.2,49,.75,2.9)
    elif location=="runway":
        target_x,target_z,distance,lens,orbit,cam_z=(0,1.12,11.4,44,-1.15,3.8)
        for name,obj,base in motion:
            if name=="airliner":target_x=obj.location.x;target_z=obj.location.z+.30
    elif location=="terminal":target_x,target_z,distance,lens,orbit,cam_z=(.15,1.52,10.1,45,.5,3.55)
    elif location=="baggage_claim":target_x,target_z,distance,lens,orbit,cam_z=(.35,1.42,9.8,46,.65,3.25)
    if action=="luggage_pilot":target_x,target_z,distance,lens,orbit,cam_z=(-.24,1.27,6.2,57,.5,2.75)
    target=Vector((target_x,0,target_z))
    camera.location=(orbit+.38*arc,-distance+.16*t,cam_z+.08*arc)
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens=lens*(1+.032*t)
    camera.data.dof.focus_distance=(camera.location-target).length;camera.data.dof.aperture_fstop=3.2 if location in ("aircraft_cabin","cockpit") else 5.6

def render(job):
    root=Path(job["frames_dir"]);root.mkdir(parents=True,exist_ok=True)
    idx=0;total=sum(spec["frames"] for spec in job["scenes"])
    lo=int(job.get("frame_start",0));hi=int(job.get("frame_end",total))
    if not 0<=lo<=hi<=total:raise ValueError("Invalid frame interval")
    def ready(path):
        if not job.get("resume",False) or not path.is_file():return False
        try:
            with path.open("rb") as f:
                if f.read(8)!=b"\x89PNG\r\n\x1a\n":return False
                length=f.read(4);tag=f.read(4);dims=f.read(8)
                if length!=b"\0\0\0\r" or tag!=b"IHDR" or len(dims)!=8 or int.from_bytes(dims[:4],"big")!=job["width"] or int.from_bytes(dims[4:],"big")!=job["height"]:return False
                f.seek(-12,2);return f.read(12)==b"\0\0\0\0IEND\xaeB`\x82"
        except OSError:return False
    chosen=set(job.get("frame_indices",range(lo,hi)))
    if any(type(i) is not int or not lo<=i<hi for i in chosen):raise ValueError("Invalid requested frame index")
    rendered=0
    for scene_index,spec in enumerate(job["scenes"]):
        stage=spec["scene_type"];props=spec["props"];frames=spec["frames"];location=spec.get("location","station");action=spec.get("action","idle");character=spec.get("character","auto")
        if idx+frames<=lo or idx>=hi:idx+=frames;continue
        pending=[i for i in range(frames) if idx+i in chosen and not ready(root/f"frame_{idx+i:06d}.png")]
        if not pending:idx+=frames;continue
        scene,actor,head,motion,camera=setup(stage,props,job["width"],job["height"],job["threads"],location,action,character)
        scene.display.render_aa="8"
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from render_techniques import inspect_blender_scene
        graphics=inspect_blender_scene(scene,spec)
        for i in pending:
            t=i/max(1,frames-1)
            shot(scene,actor,head,motion,camera,stage,t,location,action)
            target=root/f"frame_{idx+i:06d}.png"
            temp=root/f".frame_{idx+i:06d}.tmp.png"
            scene.render.filepath=str(temp)
            bpy.ops.render.render(write_still=True)
            os.replace(temp,target);rendered+=1
            receipt=root/f"graphics_{scene_index:02d}.json"
            if not receipt.exists():
                pending_receipt=receipt.with_suffix(".tmp")
                pending_receipt.write_text(json.dumps(graphics,ensure_ascii=False),encoding="utf8")
                os.replace(pending_receipt,receipt)
            print("STORYLINE_FRAME_COMMITTED",idx+i,flush=True)
        idx+=frames
    print("STORYLINE_RENDERED",total if lo==0 and hi==total else hi-lo,"NEW",rendered,flush=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    with open(args[0],encoding="utf8") as fh:job=json.load(fh)
    if "filmcraft" in job:
        filmcraft_value=job["filmcraft"]
        if filmcraft_value not in ("0","1"):raise ValueError("filmcraft must be 0 or 1")
        os.environ["STORYLINE_FILMCRAFT"]=filmcraft_value
    render(job)

