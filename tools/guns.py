"""Builds the six Arena weapons in Blender (bpy). +X is forward, Z is up, the trigger hand is at the origin.
Usage: python3 guns.py OUT_DIR [--render] [name ...]"""
import sys, math, os
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

TAU = math.pi * 2

def images(name, strength, grain, base):
    """Tileable noise: a roughness map and a matching normal map (brushed grain plus pits)."""
    n = 256; rng = np.random.default_rng(abs(hash(name)) % 2**32)
    h = np.zeros((n, n))
    for f, a in ((8, .5), (32, .3), (128, .2)):
        g = rng.random((f, f)); x = np.arange(n) * f / n; i = x.astype(int); t = x - i; j = (i + 1) % f
        r = g[i][:, i] * (1 - t) + g[i][:, j] * t; s = g[j][:, i] * (1 - t) + g[j][:, j] * t
        h += a * (r * (1 - t[:, None]) + s * t[:, None])
    if grain == 'brushed': h += .35 * rng.random((n, 1))
    if grain == 'knurl':
        y, x = np.mgrid[0:n, 0:n]; h = .3 * h + np.abs(np.sin((x + y) * TAU / 32) * np.sin((x - y) * TAU / 32))
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nm = np.dstack((-dx, -dy, np.ones_like(h))); nm /= np.linalg.norm(nm, axis=2, keepdims=True)
    ro = np.clip(base + (h - h.mean()) * .22, .03, 1)
    out = []
    for suffix, rgb in (('n', nm * .5 + .5), ('r', np.dstack((ro,) * 3))):
        img = bpy.data.images.new(name + suffix, n, n, alpha=True); img.colorspace_settings.name = 'Non-Color'
        img.pixels.foreach_set(np.dstack((rgb, np.ones((n, n)))).astype(np.float32).ravel()); img.pack(); out.append(img)
    return out

def paint(name, colour, metal):
    """The base colour map: tonal blotches, grime and fine bright scratches, so no face reads as one flat fill."""
    n = 512; rng = np.random.default_rng(abs(hash(name + 'c')) % 2**32)
    h = np.zeros((n, n))
    for f, a in ((4, .5), (16, .3), (64, .2)):
        g = rng.random((f, f)); x = np.arange(n) * f / n; i = x.astype(int); t = x - i; t = t*t*(3-2*t); j = (i + 1) % f
        r = g[i][:, i] * (1 - t) + g[i][:, j] * t; q = g[j][:, i] * (1 - t) + g[j][:, j] * t
        h += a * (r * (1 - t[:, None]) + q * t[:, None])
    base = np.array([int(colour[i:i+2], 16) / 255 for i in (0, 2, 4)])
    rgb = base * (1 + (h - h.mean())[..., None] * .42)
    rgb[rng.random((n, n)) < .012] *= .62
    light = np.clip(base * 1.25 + (.32 if metal > .5 else .18), 0, 1)
    for _ in range(90):
        x, y = rng.integers(0, n, 2); a = rng.normal(.4, .5); ln = rng.integers(5, 34)
        for k in range(ln): rgb[int(y + math.sin(a)*k) % n, int(x + math.cos(a)*k) % n] = light
    img = bpy.data.images.new(name + 'c', n, n, alpha=True)
    img.pixels.foreach_set(np.dstack((np.clip(rgb, 0, 1), np.ones((n, n)))).astype(np.float32).ravel()); img.pack()
    return img

def noise(n, f, rng):
    g = rng.random((f, f)); x = np.arange(n) * f / n; i = x.astype(int); t = x - i; t = t*t*(3-2*t); j = (i + 1) % f
    r = g[i][:, i] * (1 - t) + g[i][:, j] * t; q = g[j][:, i] * (1 - t) + g[j][:, j] * t
    return r * (1 - t[:, None]) + q * t[:, None]

CAMOS = ('nitrate', 'circuit', 'aurora', 'goldleaf')

def camo(kind, stage):
    """One tile of a camo: (colour, glow). Stage 0 is calm, 1 is firing, 2 is on a streak."""
    n = 512; rng = np.random.default_rng(7 + CAMOS.index(kind))
    y, x = np.mgrid[0:n, 0:n] / n
    wx = x + (noise(n, 4, rng) - .5) * .28 + (noise(n, 16, rng) - .5) * .05
    wy = y + (noise(n, 4, rng) - .5) * .28 + (noise(n, 16, rng) - .5) * .05
    heat = noise(n, 4, rng); grain = noise(n, 64, rng)
    rgb = lambda c: np.array([int(c[i:i+2], 16) / 255 for i in (0, 2, 4)])
    def blend(k, *cols):
        k = np.clip(k, 0, 1) * (len(cols) - 1); out = np.zeros(k.shape + (3,))
        for i in range(len(cols) - 1):
            m = (k >= i) & (k <= i + 1); t = (k - i)[..., None]
            out[m] = (rgb(cols[i]) * (1 - t) + rgb(cols[i+1]) * t)[m]
        return out
    if kind == 'nitrate':          # burning film stock: black char split by lava
        pts = rng.random((38, 2)); d = np.full((2, n, n), 9.0)
        for px, py in pts:
            dx = np.abs(wx % 1 - px); dy = np.abs(wy % 1 - py)
            v = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy))
            d[1] = np.minimum(d[1], np.maximum(d[0], v)); d[0] = np.minimum(d[0], v)
        edge = d[1] - d[0]; w = (.008, .015, .027)[stage]
        crack = np.clip(1 - edge / w, 0, 1); halo = np.clip(1 - edge / (w * 4), 0, 1) ** 2
        col = blend(grain, '0b0807', '2a1b14') + halo[..., None] * rgb('5a1600') * (.5 + stage * .4)
        hot = blend(crack * (.45 + heat * .55 + stage * .18), '000000', 'a51200', 'ff6a00', 'ffd25a', 'ffe27a')
        glow = hot * (crack > 0)[..., None]
    elif kind == 'circuit':        # neon traces and pads
        cells = 7; cx = (x * cells).astype(int); cy = (y * cells).astype(int); fx = x * cells % 1; fy = y * cells % 1
        pick = rng.integers(0, 4, (cells, cells))[cy, cx]; live = rng.random((cells, cells))[cy, cx]
        lw = .07
        line = ((pick == 0) & (np.abs(fy - .5) < lw)) | ((pick == 1) & (np.abs(fx - .5) < lw)) | ((pick == 2) & (np.abs(fx - fy) < lw * 1.3)) | ((pick == 3) & (np.abs(fx + fy - 1) < lw * 1.3))
        pad = (np.hypot(fx - .5, fy - .5) < .2) & (live > .72)
        on = (line | pad) & (live > (.35, .15, 0)[stage])
        col = blend(grain, '050c1c', '12213f'); col[line | pad] = rgb('1b4a7a')
        hue = (('1e7bff', '46d8ff'), ('22c8ff', 'd5fbff'), ('a03cff', 'ff4fd0'))[stage]
        glow = blend(heat, *hue) * on[..., None]
    elif kind == 'aurora':         # liquid bands of light
        f = np.sin((wx * 2 + wy * 3 + noise(n, 4, rng) * 1.4) * TAU); f2 = np.sin((wx * 5 - wy * 2 + heat) * TAU)
        k = (f * .65 + f2 * .35) * .5 + .5
        cols = (('060718', '123a6b', '0fae9c', '6a2bd9', '100828'), ('081028', '1565d8', '2cf0c0', 'b14bff', '1a0a3a'), ('24052e', 'ff2fa0', 'ffd45a', '38f0ff', '3a0a55'))[stage]
        col = blend(k, *cols)
        glow = col * np.clip((k - (.52, .4, .25)[stage]) * 3, 0, 1)[..., None]
        col = col * .55
    else:                          # goldleaf: hammered gold with black lacquer scrollwork
        f = np.sin((noise(n, 4, rng) * 7 + wx * 3) * TAU)
        vein = np.clip(1 - np.abs(f) / .28, 0, 1)
        col = blend(noise(n, 32, rng) * .7 + grain * .3, '8a5a10', 'f4bc3c', 'ffe9a0'); col[vein > .35] = rgb('120c06')
        edge = np.clip(1 - np.abs(np.abs(f) - .3) / .09, 0, 1)
        glow = blend(heat, 'ff9a1e', 'fff2b0') * (edge * (.0, .6, 1)[stage])[..., None]
    out = []
    for suffix, a in (('c', col), ('e', glow)):
        img = bpy.data.images.new(kind + suffix + str(stage), n, n, alpha=True)
        img.pixels.foreach_set(np.dstack((np.clip(a, 0, 1), np.ones((n, n)))).astype(np.float32).ravel()); img.pack(); out.append(img)
    return out

def skin(m, kind, stage):
    """Repaint a material with a camo and let its glow map light up."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; cimg, eimg = camo(kind, stage)
    for name, img in (('Base Color', cimg), ('Emission Color', eimg)):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs['Color'], b.inputs[name])
    b.inputs['Emission Strength'].default_value = ((.9, 1.25, 1.6)[stage] if kind != 'aurora' else (.7, .95, 1.2)[stage])
    b.inputs['Metallic'].default_value = .95 if kind == 'goldleaf' else .35

def srgb(h):
    return tuple(((int(h[i:i+2], 16) / 255) ** 2.2) for i in (0, 2, 4)) + (1,)

def material(name, colour, metal, rough, coat=0, glow=0, grain='noise', bump=1.2):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(colour); b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08
    if glow:
        b.inputs['Emission Color'].default_value = srgb(colour); b.inputs['Emission Strength'].default_value = glow
        return m
    nimg, rimg = images(name, bump, grain, rough)
    tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = paint(name, colour, metal); nt.links.new(tc.outputs['Color'], b.inputs['Base Color'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = rimg; nt.links.new(t.outputs['Color'], b.inputs['Roughness'])
    t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = nimg; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .6
    nt.links.new(t2.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def materials():
    return dict(
        pearl=material('pearl', 'eeebe4', .25, .3, coat=.8),
        blue=material('blue', '1668e8', .75, .28, coat=.5),
        orange=material('orange', 'ff7412', .85, .3, grain='brushed'),
        steel=material('steel', '8d96a6', 1, .26, grain='brushed'),
        dark=material('dark', '23262e', .9, .42, grain='brushed'),
        grip=material('grip', '16171c', 0, .75, grain='knurl', bump=2.5),
        gold=material('gold', 'f2b33c', 1, .22, grain='brushed'),
        film=material('film', '2a1a12', .3, .18, coat=1),
        glass=material('glass', '0d2a55', 1, .04, coat=1),
        glow=material('glow', '4fc0ff', 0, .4, glow=5),
        ember=material('ember', 'ff8a24', 0, .4, glow=5))

M = {}
W = 1.32                 # how deep the bodies are: flat slabs read as toys
PART = ['body']          # moving parts get their own name so the game can animate them

def link(mesh, mat, bevel=0.0, seg=3, smooth=True):
    o = bpy.data.objects.new(PART[0], mesh); bpy.context.collection.objects.link(o)
    mesh.materials.append(M[mat]); o['part'] = PART[0]
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(30)
    if smooth:
        for p in mesh.polygons: p.use_smooth = True
        mesh.set_sharp_from_angle(angle=math.radians(50))
        if bevel:
            w = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True
    return o

def mesh_from(verts, faces):
    me = bpy.data.meshes.new('m'); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return me

def curve(pts, n=8):
    """Catmull-Rom through the points; a point written (x,z,1) stays a sharp corner."""
    out = []; L = len(pts)
    for i in range(L):
        p1, p2 = pts[i], pts[(i + 1) % L]; p0 = pts[i - 1]; p3 = pts[(i + 2) % L]
        s1 = len(p1) > 2; s2 = len(p2) > 2
        a = p1[:2] if s1 else p0[:2]; d = p2[:2] if s2 else p3[:2]
        out.append(tuple(p1[:2]))
        if s1 and s2: continue
        for k in range(1, n):
            t = k / n
            out.append(tuple(.5 * (2*p1[j] + (p2[j]-a[j])*t + (2*a[j]-5*p1[j]+4*p2[j]-d[j])*t*t + (3*p1[j]-a[j]-3*p2[j]+d[j])*t*t*t) for j in (0, 1)))
    return out

def prof(pts, thick, mat, y=0, bevel=.006, smoothpts=True):
    """A side silhouette given in (x,z), extruded to a thickness."""
    p = curve(pts) if smoothpts else [q[:2] for q in pts]
    if y == 0: thick *= W
    n = len(p)
    V = [(x, y - thick/2, z) for x, z in p] + [(x, y + thick/2, z) for x, z in p]
    F = [tuple(range(n)), tuple(range(2*n - 1, n - 1, -1))] + [(i, (i+1) % n, n + (i+1) % n, n + i) for i in range(n)]
    return link(mesh_from(V, F), mat, bevel)

def lathe(sections, mat, z=0, y=0, seg=48, axis='x', bevel=.0015, at=0):
    """Turned part: sections is [(position along the axis, radius), ...]."""
    V, F = [], []
    for s, r in sections:
        for k in range(seg):
            a = TAU * k / seg; c, sn = math.cos(a) * r, math.sin(a) * r
            V.append((s, y + c, z + sn) if axis == 'x' else (at + c, s + y, z + sn))
    for i in range(len(sections) - 1):
        for k in range(seg):
            F.append((i*seg + k, i*seg + (k+1) % seg, (i+1)*seg + (k+1) % seg, (i+1)*seg + k))
    F.append(tuple(range(seg))); F.append(tuple(range((len(sections)-1)*seg, len(sections)*seg)))
    return link(mesh_from(V, F), mat, bevel, 2)

def cyl(x0, x1, r, z, mat, y=0, r1=None, seg=48):
    return lathe([(x0, r), (x1, r if r1 is None else r1)], mat, z, y, seg)

def disc(x, z, y, r, thick, mat, seg=48):
    """A drum lying flat against the side of the gun (axis across it)."""
    return lathe([(-thick/2, r), (thick/2, r)], mat, z, y, seg, 'y', .003, at=x)

def torus(centre, R, r, mat, axis='x', seg=48, side=12):
    V, F = [], []
    cx, cy, cz = centre
    for i in range(seg):
        a = TAU * i / seg
        for j in range(side):
            b = TAU * j / side; d = R + r * math.cos(b); h = r * math.sin(b)
            if axis == 'x': V.append((cx + h, cy + d * math.cos(a), cz + d * math.sin(a)))
            elif axis == 'y': V.append((cx + d * math.cos(a), cy + h, cz + d * math.sin(a)))
            else: V.append((cx + d * math.cos(a), cy + d * math.sin(a), cz + h))
    for i in range(seg):
        for j in range(side):
            F.append((i*side+j, ((i+1) % seg)*side+j, ((i+1) % seg)*side+(j+1) % side, i*side+(j+1) % side))
    return link(mesh_from(V, F), mat)

def box(c, s, mat, tilt=0, bevel=.003):
    V = []
    ct, st = math.cos(tilt), math.sin(tilt)
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                x, z = dx*s[0]/2, dz*s[2]/2
                V.append((c[0] + x*ct - z*st, c[1] + dy*s[1]/2, c[2] + x*st + z*ct))
    F = [(0,1,3,2), (4,6,7,5), (0,4,5,1), (2,3,7,6), (0,2,6,4), (1,5,7,3)]
    return link(mesh_from(V, F), mat, bevel, 2)

def wire(pts, r, mat):
    cu = bpy.data.curves.new('w', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 5; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for b, p in zip(sp.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('w', cu); bpy.context.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    return link(me, mat)

def bolts(points, y, r=.006, mat='orange'):
    """Orange hex bolts on both flanks: the studio's signature detail."""
    y *= W
    for x, z in points:
        for s in (-1, 1):
            lathe([(s*(y - .004), r), (s*(y + .003), r), (s*(y + .005), r*.7)], mat, z, 0, 6, 'y', .0006, at=x)

def vents(x0, z, y, n, step, w, h, mat='dark', tilt=.5):
    y *= W
    for i in range(n):
        for s in (-1, 1): box((x0 + i*step, s*y, z), (w, .004, h), mat, tilt, .0015)

def strip(x0, x1, z, y, mat='glow', h=.006):
    y *= W
    for s in (-1, 1): box(((x0+x1)/2, s*y, z), (x1-x0, .004, h), mat, 0, .0015)

def plate(pts, body, mat='pearl', proud=.004, bevel=.0025):
    """A raised armour panel on both flanks of a body that is `body` thick, with a dark seam round it."""
    cx = sum(p[0] for p in pts)/len(pts); cz = sum(p[1] for p in pts)/len(pts)
    for s in (-1, 1):
        y = s*body*W/2
        prof([(cx + (x-cx)*1.09, cz + (z-cz)*1.16) for x, z in pts], .002, 'dark', y=y + s*.0004, bevel=.0006, smoothpts=False)
        prof(pts, proud, mat, y=y + s*proud/2, bevel=bevel, smoothpts=False)

def teeth(x0, x1, z, w=.026, step=.014, mat='dark'):
    """Accessory rail: a spine with raised lugs."""
    box(((x0+x1)/2, 0, z), (x1-x0, w*.6, .006), mat, 0, .0015)
    x = x0 + step/2
    while x < x1 - step/3:
        box((x, 0, z + .005), (step*.55, w, .006), mat, 0, .0015); x += step

def pipe(pts, r, y, mat='steel'):
    """A conduit run down both flanks, clipped at every point."""
    for s in (-1, 1):
        wire([(x, s*y*W, z) for x, z in pts], r, mat)
        for x, z in pts: torus((x, s*y*W, z), r*1.5, r*.6, 'orange', 'x', 16, 8)

def grip(mat='grip', shift=0, rake=1.0):
    prof([(-.01+shift, .012), (.045+shift, .012), (.03+shift, -.028), (.012+shift-.004*rake, -.075), (-.004+shift-.014*rake, -.112, 1),
          (-.052+shift-.016*rake, -.108, 1), (-.04+shift-.006*rake, -.055), (-.032+shift, -.018)], .03, mat, bevel=.011)

def guard(x0=.02, x1=.095, mat='dark'):
    wire([(x0, 0, -.046), ((x0+x1)/2 + .012, 0, -.052), (x1, 0, -.03), (x1 + .004, 0, .004)], .0042, mat)
    prof([(.04, .004), (.052, .004), (.05, -.02), (.056, -.036, 1), (.046, -.034, 1), (.038, -.016)], .007, 'orange', bevel=.002)

def reel(x, z, y, R, thick, rim='steel', spokes=5):
    for s in (-1, 1):
        torus((x, y + s*thick/2, z), R*.9, R*.085, rim, 'y')
        for i in range(spokes):
            a = TAU*i/spokes
            prof([(x + math.cos(a-.09)*R*.2, z + math.sin(a-.09)*R*.2), (x + math.cos(a-.2)*R*.88, z + math.sin(a-.2)*R*.88),
                  (x + math.cos(a+.2)*R*.88, z + math.sin(a+.2)*R*.88), (x + math.cos(a+.09)*R*.2, z + math.sin(a+.09)*R*.2)],
                 R*.07, rim, y=y + s*thick/2, bevel=.001, smoothpts=False)
        disc(x, z, y + s*thick/2, R*.24, R*.1, 'orange', 6)
        disc(x, z, y + s*(thick/2 + R*.06), R*.09, R*.05, 'dark', 24)
    disc(x, z, y, R*.66, thick*.8, 'film')
    torus((x, y, z), R*.68, R*.012, 'glow', 'y')

# ---------------------------------------------------------------- the six

def sniper():
    """LONGTAKE: laid out like Black Ops 2's DSR 50. Bullpup, magazine behind the grip, a spare carried in front
    of the trigger, a huge blast compensator and a bipod hung from the top rail."""
    # chassis: one long spine from the butt to the fore-end
    prof([(-.46,.03,1),(-.45,.098),(-.34,.104),(-.22,.096),(-.08,.108),(.12,.11),(.22,.102,1),(.22,.03,1),(.12,.004),(.02,.01),(-.08,-.004),(-.22,.0),(-.3,.032),(-.4,.036)], .056, 'pearl', bevel=.012)
    plate([(-.4,.09),(-.25,.084),(-.22,.052),(-.38,.052)], .056, 'blue'); plate([(-.06,.092),(.16,.094),(.19,.06),(.0,.052)], .056, 'blue')
    plate([(-.17,.036),(-.04,.034),(-.06,.014),(-.16,.016)], .056, 'steel')
    # thumbhole: the lower strut of the stock
    prof([(-.46,.032,1),(-.41,.03),(-.33,-.002),(-.22,-.012),(-.2,-.03,1),(-.34,-.052),(-.43,-.084,1),(-.462,-.08,1)], .038, 'pearl', bevel=.012)
    prof([(-.462,.108,1),(-.492,.09),(-.498,-.074),(-.468,-.094,1),(-.452,-.08,1),(-.452,.095,1)], .056, 'grip', bevel=.012)
    prof([(-.4,.102),(-.38,.128),(-.27,.13),(-.22,.102)], .044, 'blue', bevel=.012)      # cheek rest
    for x in (-.37,-.25): disc(x,.108,0,.009,.072,'orange',12)
    cyl_v = lambda x,z0,z1,r,mat: wire([(x,0,z0),(x,0,z1)], r, mat)                       # rear monopod
    cyl_v(-.39,-.05,-.128,.008,'steel'); torus((-.39,0,-.09),.012,.004,'orange','z'); box((-.39,0,-.132),(.03,.03,.01),'grip')
    grip(); guard(.02,.098)
    # the feeding magazine, behind the grip
    PART[0]='mag'
    prof([(-.17,.002),(-.085,.002),(-.094,-.096,1),(-.158,-.104,1)], .036, 'dark', bevel=.007); strip(-.15,-.11,-.055,.019,'ember',.012)
    PART[0]='body'
    # the spare, clipped in ahead of the trigger
    prof([(.115,.012),(.2,.014),(.19,-.082,1),(.128,-.09,1)], .034, 'dark', bevel=.007); strip(.14,.176,-.042,.018,'glow',.01)
    prof([(.108,.014),(.208,.016),(.204,-.012,1),(.112,-.014,1)], .042, 'steel', bevel=.004)
    # handguard: a long slotted hull
    prof([(.215,.104,1),(.56,.096),(.64,.076),(.62,.044),(.5,.03),(.3,.026),(.215,.032,1)], .05, 'pearl', bevel=.012)
    plate([(.25,.09),(.52,.086),(.57,.07),(.28,.066)], .05, 'steel')
    vents(.27,.049,.0265,8,.038,.018,.016,'dark',0)
    strip(.26,.56,.034,.026,'glow',.005)
    teeth(.24,.54,.019,.028)
    # free-floating fluted barrel
    cyl(.6,.93,.017,.064,'dark')
    for k in range(6):
        t=TAU*k/6; wire([(.65,math.cos(t)*.018,.064+math.sin(t)*.018),(.89,math.cos(t)*.018,.064+math.sin(t)*.018)], .0028, 'steel')
    for x in (.64,.9): torus((x,0,.064),.021,.005,'orange')
    # blast compensator
    lathe([(.915,.022),(.93,.04),(1.06,.044),(1.085,.03)], 'dark', .064, bevel=.004)
    for x in (.945,.975,1.005,1.035):
        torus((x,0,.064),.044,.0048,'steel')
        for sd in (-1,1): box((x+.014,sd*.042,.064),(.012,.006,.036),'grip',0,.002)
    torus((1.07,0,.064),.032,.006,'orange'); cyl(1.084,1.09,.016,.064,'glow')
    # top rail with the bipod slung from it
    teeth(-.1,.58,.116,.028,.016)
    box((.555,0,.128),(.05,.062,.022),'steel',0,.006)
    for sd in (-1,1):
        wire([(.555,sd*.036,.128),(.59,sd*.07,.06),(.65,sd*.125,-.115)], .0085, 'dark')
        disc(.555,.128,sd*.036,.014,.012,'orange',10)
        torus((.6,sd*.08,.04),.0115,.004,'orange','z',16,8)
        box((.653,sd*.128,-.124),(.045,.022,.014),'grip',0,.005)
    # scope
    lathe([(-.09,.03),(-.045,.036),(-.02,.026),(.16,.026),(.2,.034),(.22,.05),(.33,.054),(.345,.046)], 'dark', .196)
    for x,r in ((-.07,.036),(.235,.052),(.31,.055)): torus((x,0,.196),r,.0045,'orange')
    cyl(.34,.348,.042,.196,'glass'); cyl(-.094,-.088,.025,.196,'glass'); torus((.35,0,.196),.03,.002,'glow')
    for x in (.0,.14): prof([(x-.02,.12),(x+.026,.12),(x+.012,.175),(x-.008,.175)], .018, 'steel', bevel=.003)
    disc(.07,.232,0,.017,.03,'blue',10); disc(.07,.196,-.036,.018,.024,'steel',14)
    # bolt handle, behind the grip as on a bullpup
    PART[0]='bolt'
    wire([(-.2,-.036,.07),(-.21,-.082,.062),(-.23,-.096,.04)], .0068, 'steel'); disc(-.232,.032,-.098,.015,.022,'orange',14)
    PART[0]='body'
    PART[0]='spin'; reel(-.31,.068,-.042,.034,.012); PART[0]='body'
    pipe([(-.28,.012),(-.16,.018),(-.02,.026),(.1,.028),(.2,.04)], .0036, .031)
    bolts([(-.43,.07),(-.2,.08),(.2,.085),(.6,.062)], .029)
    return dict(muzzle=(1.09,0,.064), sight=(-.12,0,.196), fore=(.36,0,.02))

def pistol():
    """CLAPPER: a sidearm with a clapperboard slide and a tiny reel chamber."""
    prof([(-.055, .012), (-.04, .03), (.14, .03), (.16, .016), (.14, -.006), (.06, -.01), (-.02, .0)], .03, 'dark', bevel=.006)
    PART[0] = 'slide'
    prof([(-.062, .034, 1), (-.048, .068), (.0, .074), (.17, .066), (.195, .05, 1), (.188, .033, 1)], .034, 'pearl', bevel=.007)
    for i in range(5): box((.03 + i*.024, 0, .072 - i*.0012), (.01, .047, .008), 'dark' if i % 2 else 'orange', 0, .001)
    vents(-.04, .05, .0172, 4, .011, .004, .024)
    box((-.045, 0, .072), (.012, .02, .012), 'dark'); box((.165, 0, .072), (.006, .005, .014), 'ember', 0, .001)
    strip(.04, .17, .044, .0172, h=.0035)
    plate([(-.02, .05), (.03, .066), (.09, .062), (.05, .05)], .034, 'steel', .0025, .001); box((.075, 0, .0715), (.13, .008, .004), 'steel', -.05, .001)
    PART[0] = 'body'
    teeth(.08, .15, -.012, .018, .012); pipe([(.0, .008), (.06, .004), (.12, .01)], .0028, .016)
    PART[0] = 'spin'; reel(.052, .016, 0, .027, .054, 'gold', 6); PART[0] = 'body'
    grip(rake=1.2); guard(.018, .09)
    prof([(-.022, -.012), (.014, -.012), (-.012, -.085), (-.046, -.083)], .033, 'blue', bevel=.005)
    PART[0] = 'mag'; prof([(-.07, -.11), (-.012, -.114), (-.014, -.128, 1), (-.074, -.122, 1)], .036, 'orange', bevel=.005); PART[0] = 'body'
    cyl(.165, .205, .012, .016, 'steel'); torus((.205, 0, .016), .011, .0028, 'glow'); cyl(.2, .207, .006, .016, 'dark')
    bolts([(-.03, .012), (.12, .012)], .016, .0048)
    return dict(muzzle=(.21, 0, .016), sight=(-.06, 0, .087), fore=(-.02, 0, -.06))

def assault():
    """FINAL CUT: the assault rifle. A bridged top, a scalloped shroud and a swept film-cell magazine."""
    prof([(-.11, .002), (-.09, .07), (.02, .086), (.2, .08), (.25, .055), (.23, .006), (.15, -.012), (.04, .004), (-.05, -.008)], .05, 'pearl', bevel=.012)
    prof([(-.08, .02), (.03, .058), (.18, .05), (.21, .022), (.1, .016), (.0, .024)], .06, 'dark', bevel=.005)
    # scalloped shroud
    prof([(.24, .078), (.34, .084), (.52, .062), (.55, .044, 1), (.52, .02), (.45, .03), (.4, .008), (.34, .022), (.29, .0), (.24, .012)], .046, 'blue', bevel=.01)
    vents(.31, .052, .024, 5, .037, .008, .036, 'dark', -.6)
    cyl(.5, .66, .013, .044, 'steel'); cyl(.62, .7, .022, .044, 'dark', r1=.019)
    for x in (.64, .66, .68): torus((x, 0, .044), .021, .0032, 'orange')
    cyl(.696, .704, .01, .044, 'glow')
    # bridge sight with a holo window
    wire([(-.05, 0, .078), (.0, 0, .128), (.1, 0, .132), (.25, 0, .124), (.31, 0, .08)], .0095, 'dark')
    torus((.07, 0, .166), .026, .0045, 'steel'); box((.07, 0, .14), (.04, .022, .016), 'dark')
    torus((.07, 0, .166), .006, .001, 'ember', 'x', 24, 6); box((.07, 0, .166), (.001, .0025, .0025), 'ember', 0, 0)
    grip(); guard()
    plate([(-.08, .05), (-.04, .072), (.04, .072), (-.01, .046)], .05, 'blue'); plate([(.12, .074), (.2, .068), (.22, .046), (.14, .048)], .05, 'steel')
    plate([(.3, .062), (.44, .058), (.47, .044), (.33, .042)], .046, 'pearl')
    teeth(.0, .25, .131, .022); teeth(.28, .48, .078, .024); teeth(.26, .42, -.002, .022)
    pipe([(-.06, -.002), (.06, .012), (.16, -.004), (.25, .022), (.38, .022), (.5, .03)], .0036, .027)
    PART[0] = 'mag'
    prof([(.105, -.004), (.19, -.006), (.2, -.07), (.232, -.15), (.255, -.185, 1), (.19, -.205, 1), (.135, -.13), (.11, -.065)], .032, 'dark', bevel=.009)
    for k, (x, z) in enumerate(((.15, -.045), (.16, -.078), (.174, -.11), (.19, -.14), (.207, -.168))):
        for s in (-1, 1): box((x, s*.0172*W, z), (.044, .004, .016), 'glow' if k < 4 else 'ember', -.25 - k*.09, .002)
    PART[0] = 'body'
    # stock
    wire([(-.1, 0, .062), (-.2, 0, .07), (-.33, 0, .05)], .014, 'steel')
    prof([(-.2, .075), (-.33, .09), (-.37, .07), (-.375, -.07), (-.34, -.085), (-.3, -.01), (-.22, .03)], .042, 'pearl', bevel=.012)
    prof([(-.37, .078), (-.4, .06), (-.4, -.07), (-.37, -.08)], .046, 'grip', bevel=.008)
    disc(-.31, .035, 0, .026, .072, 'orange', 6)
    PART[0] = 'bolt'; cyl(-.02, .03, .007, .058, 'orange', y=-.036); PART[0] = 'body'
    strip(-.06, .19, .066, .027, h=.0045)
    bolts([(-.07, .045), (.215, .035), (.27, .042), (.5, .045)], .026)
    return dict(muzzle=(.71, 0, .044), sight=(-.08, 0, .166), fore=(.36, 0, -.005))

def marksman():
    """FOCAL: the marksman rifle. A barrel built like a stack of camera lenses and a thumbhole stock."""
    prof([(-.08, .004), (-.07, .064), (.06, .078), (.22, .07), (.26, .046), (.2, .006), (.05, -.01)], .044, 'steel', bevel=.01)
    # thumbhole stock as two flowing arms
    prof([(-.06, .062), (-.18, .056), (-.3, .084), (-.45, .078), (-.455, .036), (-.34, .03), (-.22, .018), (-.1, .024)], .04, 'pearl', bevel=.014)
    prof([(-.455, .042), (-.46, -.07), (-.42, -.078), (-.33, -.05), (-.18, -.05), (-.05, -.018), (-.07, -.004), (-.2, -.02), (-.33, -.014), (-.41, .036)], .036, 'pearl', bevel=.012)
    prof([(-.455, .082), (-.49, .06), (-.492, -.062), (-.458, -.08)], .044, 'grip', bevel=.01)
    prof([(-.35, .086), (-.24, .1), (-.15, .074), (-.2, .058), (-.32, .074)], .03, 'blue', bevel=.008)
    grip(rake=.7); guard()
    plate([(-.04, .05), (.02, .066), (.16, .06), (.1, .044)], .044, 'pearl'); plate([(.3, .02), (.46, .016), (.52, .0), (.36, -.006)], .05, 'pearl')
    plate([(-.44, .068), (-.38, .07), (-.36, .05), (-.44, .048)], .04, 'steel')
    teeth(-.05, .2, .08, .02); pipe([(-.06, .012), (.08, .006), (.22, .03), (.34, .018), (.48, .022)], .0034, .025, 'gold')
    for i in range(5): box((.37 + i*.036, 0, -.021), (.018, .04, .007), 'dark', 0, .0015)
    # fore-end: long curved hull under the lens barrel
    prof([(.22, .04), (.42, .028), (.6, .036), (.63, .018), (.5, -.012), (.34, -.02), (.23, .004)], .05, 'blue', bevel=.014)
    strip(.3, .52, .004, .026, 'ember', .005)
    lathe([(.24, .022), (.33, .022), (.34, .036), (.4, .036), (.41, .024), (.5, .024), (.51, .033), (.56, .033), (.57, .019), (.78, .017), (.79, .027), (.86, .03)], 'dark', .056)
    for x, r in ((.345, .037), (.395, .037), (.515, .034), (.555, .034), (.795, .028)): torus((x, 0, .056), r, .0042, 'gold')
    cyl(.855, .866, .021, .056, 'glass')
    for a in range(3):
        t = TAU*a/3 + math.pi/2
        wire([(.55, math.cos(t)*.03, .056 + math.sin(t)*.03), (.68, math.cos(t)*.036, .056 + math.sin(t)*.036), (.8, math.cos(t)*.027, .056 + math.sin(t)*.027)], .0045, 'steel')
    # aperture sight: round iris
    lathe([(-.02, .024), (.04, .022), (.13, .022), (.17, .033), (.2, .033)], 'pearl', .135)
    cyl(.196, .205, .026, .135, 'glass'); cyl(-.025, -.018, .018, .135, 'glass')
    for x in (-.012, .165): torus((x, 0, .135), .027 if x < 0 else .034, .0038, 'blue')
    for x in (.02, .11): box((x, 0, .096), (.022, .018, .044), 'dark')
    PART[0] = 'mag'; prof([(.09, -.006), (.17, -.008), (.172, -.082), (.15, -.1), (.095, -.088)], .03, 'gold', bevel=.008); PART[0] = 'body'
    PART[0] = 'bolt'; wire([(.04, -.02, .06), (.03, -.055, .055)], .006, 'steel'); disc(.03, .055, -.06, .012, .014, 'orange', 12); PART[0] = 'body'
    bolts([(-.04, .036), (.2, .036), (.45, .012), (-.42, .058)], .0235)
    return dict(muzzle=(.87, 0, .056), sight=(-.06, 0, .135), fore=(.38, 0, -.018))

def smg():
    """JUMPCUT: the SMG. A teardrop body fed by a film reel drum with the strip running into the breech."""
    prof([(-.12, .02), (-.08, .082), (.04, .098), (.17, .078), (.27, .052), (.28, .022, 1), (.18, .002), (.08, -.012), (.0, .004), (-.07, -.004)], .056, 'orange', bevel=.018)
    prof([(-.09, .03), (.02, .072), (.16, .058), (.25, .034), (.1, .026), (-.02, .032)], .064, 'pearl', bevel=.008)
    grip(rake=.9); guard(.02, .09)
    plate([(-.08, .056), (-.04, .076), (.06, .086), (.04, .064)], .056, 'blue'); plate([(.17, .056), (.23, .048), (.25, .03), (.19, .036)], .056, 'steel')
    teeth(-.04, .14, .098, .022, .013); pipe([(-.1, .022), (-.02, .008), (.07, .012), (.18, .02), (.26, .036)], .0036, .031)
    PART[0] = 'mag'; reel(.15, -.062, 0, .074, .03, 'steel', 5); prof([(.11, .0), (.19, .0), (.172, -.03), (.128, -.03)], .036, 'dark', bevel=.004); PART[0] = 'body'
    # the film strip curling from the drum up into the gun
    for s in (-.006, .006): wire([(.222, s, -.07), (.25, s, -.025), (.232, s, .012), (.205, s, .02)], .0018, 'gold')
    for i in range(6):
        t = i/5; box((.226 + .026*math.sin(t*math.pi), 0, -.068 + .082*t), (.006, .02, .008), 'film', .4 - t, .001)
    # barrel in a three-prong cage
    cyl(.26, .36, .012, .042, 'steel'); cyl(.355, .362, .008, .042, 'glow')
    for a in range(3):
        t = TAU*a/3 + math.pi/2
        wire([(.24, math.cos(t)*.022, .042 + math.sin(t)*.022), (.31, math.cos(t)*.034, .042 + math.sin(t)*.034), (.375, math.cos(t)*.018, .042 + math.sin(t)*.018)], .0055, 'blue')
    torus((.352, 0, .042), .022, .0045, 'orange')
    # wire stock and a ring sight
    wire([(-.1, 0, .068), (-.2, 0, .078), (-.27, 0, .05), (-.268, 0, -.03), (-.21, 0, -.04), (-.11, 0, .004)], .0085, 'dark')
    prof([(-.265, .066), (-.29, .04), (-.288, -.035), (-.262, -.045)], .036, 'grip', bevel=.008)
    torus((.02, 0, .132), .022, .004, 'dark'); box((.02, 0, .105), (.024, .014, .016), 'dark'); box((.02, 0, .132), (.001, .003, .003), 'ember', 0, 0)
    box((.2, 0, .09), (.008, .006, .03), 'ember', -.4, .002)
    prof([(.19, .004), (.25, .022), (.235, -.035, 1), (.205, -.042, 1)], .03, 'grip', y=0, bevel=.01)
    vents(-.06, .052, .033, 4, .018, .006, .03, 'dark', .7)
    strip(.03, .2, .014, .029, h=.004)
    bolts([(-.085, .022), (.23, .04), (.03, .08)], .029)
    return dict(muzzle=(.37, 0, .042), sight=(-.02, 0, .132), fore=(.22, 0, -.02))

def premiere():
    """THE PREMIERE: the rare one. A hand-held projector cannon: twin reels, a huge lens and a gold film belt."""
    prof([(-.15, -.005), (-.16, .09), (-.08, .13), (.12, .138), (.24, .11), (.27, .04), (.2, -.01), (.06, -.022), (-.06, .0)], .1, 'dark', bevel=.026)
    prof([(-.13, .02), (-.11, .1), (.08, .112), (.2, .09), (.22, .04), (.08, .02)], .114, 'gold', bevel=.012)
    prof([(-.1, .038), (-.085, .086), (.06, .092), (.16, .072), (.14, .048)], .122, 'pearl', bevel=.008)
    vents(-.075, .066, .062, 7, .022, .007, .034, 'dark', .35)
    plate([(-.13, .06), (-.09, .11), (-.03, .118), (-.07, .064)], .1, 'steel', .006); plate([(.13, .11), (.21, .095), (.23, .05), (.16, .05)], .1, 'steel', .006)
    teeth(-.1, .18, -.018, .05, .022, 'gold'); pipe([(-.14, .03), (-.05, .01), (.07, .004), (.17, .018), (.25, .05)], .008, .058, 'gold')
    for i in range(6): lathe([(.43 + i*.012, .083), (.435 + i*.012, .083)], 'dark', .058)
    PART[0] = 'spin'; reel(-.07, .215, 0, .085, .03, 'gold', 5); reel(.13, .205, 0, .072, .03, 'gold', 6); PART[0] = 'body'
    for x, z in ((-.07, .215), (.13, .205)):
        for s in (-1, 1): wire([(x*.6, s*.032, .128), (x, s*.028, z)], .007, 'steel')
    wire([(-.07, 0, .3), (.03, 0, .262), (.13, 0, .277)], .0045, 'film')
    wire([(-.15, 0, .21), (-.2, 0, .13), (-.15, 0, .07)], .0045, 'film')
    # the lens
    lathe([(.25, .07), (.3, .07), (.31, .056), (.4, .056), (.42, .074), (.5, .084), (.53, .092), (.56, .092)], 'pearl', .058)
    for x, r in ((.275, .072), (.325, .058), (.395, .058), (.505, .087)): torus((x, 0, .058), r, .0075, 'gold')
    torus((.56, 0, .058), .078, .012, 'dark'); cyl(.535, .566, .062, .058, 'glass')
    torus((.568, 0, .058), .052, .005, 'ember'); torus((.57, 0, .058), .03, .004, 'glow'); cyl(.565, .573, .013, .058, 'ember')
    for a in range(4):
        t = TAU*a/4 + math.pi/4
        wire([(.22, math.cos(t)*.075, .058 + math.sin(t)*.075), (.4, math.cos(t)*.105, .058 + math.sin(t)*.105), (.52, math.cos(t)*.1, .058 + math.sin(t)*.1)], .007, 'orange')
    grip(rake=.6); guard()
    wire([(.16, 0, -.012), (.2, 0, -.07), (.29, 0, -.07), (.33, 0, .0)], .016, 'grip')
    wire([(-.15, 0, .09), (-.27, 0, .1), (-.33, 0, .04)], .022, 'pearl')
    prof([(-.31, .1), (-.37, .07), (-.37, -.07), (-.33, -.085), (-.3, .0)], .07, 'grip', bevel=.018)
    PART[0] = 'mag'; lathe([(-.075, .052), (.075, .052)], 'steel', -.062, 0, 10, 'y', .007, at=.1)
    for s in (-1, 1): torus((.1, s*.078, -.062), .036, .006, 'ember', 'y'); disc(.1, -.062, s*.078, .018, .012, 'glow', 24)
    PART[0] = 'body'
    bolts([(-.13, .075), (.18, .075), (.23, .03), (-.1, .012)], .05, .008)
    return dict(muzzle=(.58, 0, .058), sight=(-.2, 0, .14), fore=(.25, 0, -.07))

def shotgun():
    """CLIFFHANGER: the shotgun. A heavy pump under a ribbed heat shield, a box of shells and a stock folded over the top."""
    prof([(-.13, .0), (-.12, .085), (.02, .098), (.17, .09), (.19, .02), (.08, -.01), (-.06, -.004)], .058, 'dark', bevel=.016)
    prof([(-.11, .016), (-.1, .072), (.02, .082), (.15, .072), (.16, .03), (.02, .018)], .066, 'pearl', bevel=.008)
    plate([(-.09, .03), (-.07, .068), (.01, .072), (-.01, .03)], .066, 'blue'); plate([(.05, .028), (.07, .07), (.14, .064), (.13, .03)], .066, 'orange')
    grip(rake=.8); guard()
    # barrel, shell tube and the slotted heat shield
    cyl(.17, .6, .021, .062, 'steel'); cyl(.17, .53, .018, .02, 'dark'); torus((.6, 0, .062), .022, .005, 'orange'); cyl(.595, .603, .014, .062, 'glow')
    torus((.53, 0, .02), .018, .005, 'gold')
    prof([(.18, .078), (.5, .078), (.5, .096), (.18, .1)], .03, 'dark', bevel=.008)
    for i in range(9):
        x = .205 + i*.033; torus((x, 0, .064), .029, .0042, 'steel'); box((x, 0, .101), (.016, .018, .004), 'ember', 0, .001)
    # the pump is the part that moves
    PART[0] = 'bolt'
    prof([(.27, -.008), (.28, .036), (.44, .036), (.45, -.008), (.43, -.026), (.29, -.026)], .05, 'grip', bevel=.012)
    for i in range(7): torus((.29 + i*.022, 0, .006), .033, .0036, 'orange')
    PART[0] = 'mag'
    prof([(.06, -.008), (.14, -.008), (.132, -.098), (.064, -.094)], .04, 'dark', bevel=.006)
    for i in range(3): box((.098, 0, -.03 - i*.024), (.05, .045, .008), 'gold', .04, .002)
    PART[0] = 'body'
    # folded hook stock riding over the top
    wire([(-.13, 0, .07), (-.2, 0, .1), (-.15, 0, .132), (.04, 0, .138), (.17, 0, .122), (.18, 0, .095)], .009, 'steel')
    wire([(-.2, 0, .1), (-.23, 0, .055), (-.2, 0, .02)], .01, 'grip')
    box((.02, 0, .148), (.05, .012, .012), 'dark'); box((.49, 0, .112), (.012, .006, .024), 'ember', 0, .002)
    reel(-.055, .044, .036, .03, .008, 'gold', 5)
    strip(-.08, .13, .002, .03, h=.004); bolts([(-.1, .075), (.15, .08), (.02, .01)], .034)
    return dict(muzzle=(.61, 0, .062), sight=(-.02, 0, .152), fore=(.36, 0, -.02))

GUNS = [('sniper', sniper, 'LONGTAKE', 'Sniper rifle'), ('pistol', pistol, 'CLAPPER', 'Pistol'), ('assault', assault, 'FINAL CUT', 'Assault rifle'),
        ('marksman', marksman, 'FOCAL', 'Marksman rifle'), ('smg', smg, 'JUMPCUT', 'SMG'), ('premiere', premiere, 'THE PREMIERE', 'Rare special'), ('shotgun', shotgun, 'CLIFFHANGER', 'Shotgun')]

def finish(points):
    """Apply modifiers, box-map the textures and merge into one mesh per moving part."""
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in bpy.context.collection.objects if o.type == 'MESH']
    baked = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)) for o in objs]
    for o, me in baked:
        o.modifiers.clear(); o.data = me
        uv = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]
        for p in me.polygons:
            n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co[a]*8, co[b]*8)
    groups = {}
    for o, _ in baked: groups.setdefault(o['part'], []).append(o)
    for part, group in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in group: o.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        if len(group) > 1: bpy.ops.object.join()
        group[0].name = part
    for name, p in points.items():
        e = bpy.data.objects.new(name, None); e.location = p; bpy.context.collection.objects.link(e)

def render(path):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 680
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    pts = [o.matrix_world @ Vector(c) for o in sc.collection.objects if o.type == 'MESH' for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); mid = (lo + hi)/2
    size = max(hi.x - lo.x, (hi.z - lo.z)*1.9)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1
    nt.links.new(sep.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs[0], ramp.inputs[0])
    el = ramp.color_ramp.elements; el[0].position = .25; el[0].color = (.004, .005, .012, 1); el[1].position = .85; el[1].color = (.12, .19, .38, 1)
    e = el.new(.52); e.color = (.018, .026, .06, 1)
    nt.links.new(ramp.outputs[0], nt.nodes['Background'].inputs['Color'])
    for loc, col, power, s in (((-.6, -1.3, 1.2), (1, .96, .92), 34, 1.0), ((1.2, -.5, .1), (.35, .65, 1), 16, .5), ((.1, 1.0, .7), (1, .45, .12), 30, .6), ((.2, -1.4, -.2), (.7, .8, 1), 7, 1.4)):
        L = bpy.data.lights.new('l', 'AREA'); L.energy = power*size; L.color = col; L.size = s
        o = bpy.data.objects.new('l', L); o.location = mid + Vector(loc)*max(size, .6); sc.collection.objects.link(o)
        o.rotation_euler = (mid - o.location).to_track_quat('-Z', 'Y').to_euler()
        L.energy = power * max(size, .6)**2 * .8
    cam = bpy.data.cameras.new('c'); cam.lens = 85; c = bpy.data.objects.new('c', cam); sc.collection.objects.link(c); sc.camera = c
    d = size * 2.75
    c.location = mid + Vector((.42, -1, .3)).normalized() * d
    c.rotation_euler = (mid - c.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def main():
    out = sys.argv[1]; do = '--render' in sys.argv; only = [a for a in sys.argv[2:] if not a.startswith('--')]
    for key, fn, title, kind in GUNS:
        if only and key not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True); M.clear(); M.update(materials()); PART[0] = 'body'
        tag = os.environ.get('CAMO', ''); stage = int(os.environ.get('STAGE', '0'))
        if tag:
            for mat in ('pearl', 'blue'): skin(M[mat], tag, stage)
        finish(fn())
        tris = sum(len(p.vertices) - 2 for o in bpy.context.collection.objects if o.type == 'MESH' for p in o.data.polygons)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, key + (('_' + tag) if tag else '') + '.glb'), export_format='GLB', export_yup=True, export_image_format='AUTO')
        print(key, title, tris, 'tris', os.path.getsize(os.path.join(out, key + '.glb'))//1024, 'KB', flush=True)
        if do: render(os.path.join(out, key + (('_' + tag + str(stage)) if tag else '') + '.png'))

if __name__ == "__main__": main()
