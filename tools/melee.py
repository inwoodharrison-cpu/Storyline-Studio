"""Special melee weapons (the third weapon). +X is forward, Z is up, the hand is at the origin.
Usage: python3 melee.py OUT_DIR [--render] [name ...]"""
import sys, os, math
import numpy as np, bpy
from guns import *
from guns import curve, mesh_from, link, noise

def damascus(name, dark, light, glow=None):
    """Folded-steel waves painted into the base colour."""
    m = material(name, dark, 1, .24, grain='brushed'); n = 512; rng = np.random.default_rng(abs(hash(name)) % 2**32)
    y, x = np.mgrid[0:n, 0:n] / n
    f = np.sin((y * 9 + noise(n, 8, rng) * 2.6 + noise(n, 32, rng) * .5 + np.sin(x * TAU * 2) * .35) * TAU) * .5 + .5
    a, b = (np.array([int(c[i:i+2], 16) / 255 for i in (0, 2, 4)]) for c in (dark, light))
    rgb = a + (b - a) * (f ** 2.5)[..., None]; rgb[rng.random((n, n)) < .01] *= .6
    img = bpy.data.images.new(name + 'd', n, n, alpha=True)
    img.pixels.foreach_set(np.dstack((np.clip(rgb, 0, 1), np.ones((n, n)))).astype(np.float32).ravel()); img.pack()
    nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    return m

def resample(pts, n):
    p = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return np.c_[[np.interp(np.linspace(0, d[-1], n), d, p[:, i]) for i in (0, 1)]].T

def blade(spine, edge, thick, flat='fold', bright='edge', grind=.55, n=60):
    """A ground blade: full thickness along the spine, a grind line, then a true cutting edge. Both lists run hilt to tip."""
    def smooth(p):
        p = [p[0]] + list(p) + [p[-1]]; out = []
        for i in range(1, len(p) - 2):
            a, b, c, d = map(np.array, p[i-1:i+3])
            for k in range(8):
                t = k / 8; out.append(.5*(2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t*t*t))
        out.append(np.array(p[-2])); return out
    S = resample(smooth(spine), n); E = resample(smooth(edge), n); G = S + (E - S) * grind; h = thick / 2
    def sheet(rows, mat, cap):
        V = []; F = []
        for i in range(n):
            for (pt, half) in rows(i): V += [(pt[0], -half, pt[1]), (pt[0], half, pt[1])]
        w = len(rows(0))
        for i in range(n - 1):
            a = i*w*2; b = (i+1)*w*2
            for j in range(w - 1):
                for s in (0, 1): F.append((a+j*2+s, b+j*2+s, b+(j+1)*2+s, a+(j+1)*2+s))
            if cap: F.append((a, b, b+1, a+1))
        F.append(tuple(j*2 for j in range(w)) + tuple(j*2+1 for j in reversed(range(w))))
        return link(mesh_from(V, F), mat, 0)
    taper = lambda i: h * (1 - .55 * max(0, i/(n-1) - .72) / .28)
    sheet(lambda i: [(S[i], taper(i)), (G[i], taper(i) * .96)], flat, True)
    sheet(lambda i: [(G[i], taper(i) * .96), (E[i], .0002)], bright, False)
    return S

def wrap(x0, x1, z, ry, rz, mat, turns, stitch='pearl'):
    """A handle wound in leather cord, stitched along both faces."""
    core = prof([(x0, z + rz*.8), (x1, z + rz*.8), (x1, z - rz*.8), (x0, z - rz*.8)], ry*1.5/W, 'dark', bevel=.006, smoothpts=False)
    step = (x1 - x0) / turns
    for i in range(turns):
        x = x0 + (i + .5) * step
        wire([(x - step*.35, -ry*.2, z + rz), (x - step*.1, -ry, z), (x + step*.2, -ry*.2, z - rz), (x + step*.35, ry*.2, z - rz),
              (x + step*.1, ry, z), (x - step*.2, ry*.2, z + rz), (x - step*.35, -ry*.2, z + rz)], step*.36, mat)
        for s in (-1, 1): box((x, s*(ry + step*.34), z), (step*.16, .0012, step*.55), stitch, .6, .0004)

def splice():
    """SPLICE: a butterfly knife whose two handles are strips of film."""
    for s, a in ((1, .0), (-1, .0)):
        z = s * .0125
        prof([(-.125, z + .009), (.0, z + .009), (.006, z), (.0, z - .009), (-.125, z - .009), (-.134, z)], .016, 'blue' if s > 0 else 'dark', bevel=.004, smoothpts=False)
        for i in range(9):
            for side in (-1, 1): box((-.115 + i*.0135, side*.0108, z), (.007, .0012, .0085), 'pearl' if s < 0 else 'film', 0, .0012)
        for side in (-1, 1): strip_z = z + s*.0068; box((-.062, side*.0108, strip_z), (.118, .0012, .0014), 'glow', 0, .0004)
        disc(-.004, z, 0, .0062, .028, 'gold', 24); disc(-.126, z, 0, .0048, .026, 'gold', 24)
    box((-.138, 0, 0), (.007, .012, .03), 'gold', 0, .0025)
    blade([(.006, .016), (.08, .018), (.135, .017), (.168, .004), (.19, -.006)], [(.006, -.016), (.07, -.019), (.125, -.022), (.165, -.018), (.19, -.006)], .0065)
    for i in range(4): disc(.034 + i*.022, .007, 0, .0048 - i*.0005, .0078, 'glow', 20)

def hookcut():
    """HOOKCUT: a claw blade with a working film reel for its finger ring."""
    blade([(.0, .022), (.045, .03), (.095, .018), (.128, -.016), (.14, -.066)], [(-.004, -.014), (.032, -.006), (.068, -.014), (.102, -.04), (.14, -.066)], .0075, grind=.42)
    wrap(-.105, -.006, .004, .0105, .019, 'grip', 9, 'orange')
    prof([(-.008, .029), (.008, .027), (.012, -.018), (-.008, -.022)], .03, 'gold', bevel=.004)
    PART[0] = 'spin'
    torus((-.138, 0, .002), .027, .0065, 'gold', 'y'); torus((-.138, 0, .002), .019, .002, 'glow', 'y')
    for i in range(5):
        a = TAU*i/5; disc(-.138 + math.cos(a)*.027, .002 + math.sin(a)*.027, 0, .0036, .0155, 'dark', 12)
    PART[0] = 'body'

def clapstick():
    """CLAPSTICK: a cleaver built like a clapperboard, striped clap bar along the spine."""
    blade([(.01, .058), (.07, .06), (.14, .062), (.2, .06), (.208, .052)], [(.01, -.03), (.08, -.042), (.15, -.045), (.196, -.03), (.208, .052)], .008, grind=.68)
    prof([(.008, .058), (.2, .061), (.2, .084), (.008, .08)], .012, 'dark', bevel=.003, smoothpts=False)
    for i in range(6):
        x = .026 + i*.031
        for s in (-1, 1): prof([(x, .06), (x + .014, .06), (x + .026, .081), (x + .012, .081)], .001, 'pearl', y=s*.0083, bevel=.0004, smoothpts=False)
    disc(.016, .07, 0, .009, .022, 'gold', 24)
    for x in (.06, .1, .14): disc(x, .036, 0, .0055, .0092, 'dark', 24)
    wrap(-.118, -.008, .012, .012, .017, 'grip', 10, 'gold')
    prof([(-.012, .044), (.012, .044), (.012, -.022), (-.012, -.016)], .032, 'orange', bevel=.004)
    prof([(-.136, .03), (-.116, .032), (-.116, -.008), (-.142, -.012)], .03, 'gold', bevel=.005)

def nightshoot():
    """NIGHT SHOOT: a tanto with folded black steel and a lit fuller."""
    blade([(.012, .016), (.09, .022), (.17, .027), (.228, .03), (.258, .03)], [(.012, -.017), (.09, -.014), (.165, -.011), (.22, -.008), (.258, .03)], .007, flat='nightfold', grind=.5)
    for s in (-1, 1): box((.095, s*.0037, .0095), (.13, .0006, .0026), 'ember', .045, .0002)
    disc(.004, 0, 0, .0001, .0001, 'gold', 6)
    lathe([(-.002, .027), (.007, .03), (.012, .025)], 'gold', 0, 0, 10)
    wrap(-.135, -.004, 0, .0115, .0165, 'blue', 11)
    prof([(-.156, .018), (-.135, .019), (-.135, -.019), (-.156, -.016), (-.164, 0)], .03, 'gold', bevel=.005)
    wire([(-.16, 0, -.006), (-.18, -.006, -.03), (-.172, -.01, -.062)], .0022, 'orange'); disc(-.17, -.07, -.01, .011, .006, 'gold', 6)

def afterglow():
    """AFTERGLOW: a projector hilt that throws a blade of light between two steel rails."""
    lathe([(-.15, .012), (-.142, .021), (-.12, .021), (-.114, .016), (-.03, .016), (-.022, .025), (.004, .025), (.012, .017)], 'dark', 0, 0, 40)
    for i in range(6): torus((-.106 + i*.0135, 0, 0), .0172, .0034, 'grip')
    for x in (-.118, -.026): torus((x, 0, 0), .022, .0028, 'gold')
    torus((-.132, 0, 0), .0215, .002, 'glow')
    for s in (-1, 1):
        prof([(-.004, s*.016), (.03, s*.034), (.06, s*.026), (.036, s*.018), (.02, s*.01)], .016, 'gold', bevel=.003, smoothpts=False)
    blade([(.014, .007), (.12, .012), (.2, .012), (.262, 0)], [(.014, -.007), (.12, -.012), (.2, -.012), (.262, 0)], .006, flat='glow', bright='glow')
    for s in (-1, 1): wire([(.01, 0, s*.014), (.09, 0, s*.019), (.17, 0, s*.018), (.205, 0, s*.015)], .0022, 'steel')
    disc(-.008, 0, .0235, .008, .006, 'glass', 24); disc(-.008, 0, -.0235, .008, .006, 'glass', 24)

def spool():
    """SPOOL: a ring blade around a film reel, spun on one finger."""
    n = 5
    for i in range(n):
        a = TAU*i/n
        pt = lambda r, d: (.06 + math.cos(a + d)*r, math.sin(a + d)*r)
        blade([pt(.064, 0), pt(.067, .4), pt(.071, .72), pt(.104, 1.15)], [pt(.086, -.06), pt(.102, .36), pt(.108, .75), pt(.104, 1.15)], .0055, grind=.4, n=30)
    torus((.06, 0, 0), .068, .0072, 'dark', 'y'); torus((.06, 0, 0), .059, .0022, 'glow', 'y')
    reel(.06, 0, 0, .046, .014, 'gold', 5)
    wrap(-.036, .0, 0, .01, .013, 'grip', 4, 'orange')

MELEE = [('splice', splice, 'SPLICE', 'Butterfly knife'), ('hookcut', hookcut, 'HOOKCUT', 'Claw knife'), ('clapstick', clapstick, 'CLAPSTICK', 'Cleaver'),
         ('nightshoot', nightshoot, 'NIGHT SHOOT', 'Tanto'), ('afterglow', afterglow, 'AFTERGLOW', 'Light blade'), ('spool', spool, 'SPOOL', 'Ring blade')]

def main():
    out = sys.argv[1]; do = '--render' in sys.argv; only = [a for a in sys.argv[2:] if not a.startswith('--')]
    os.makedirs(out, exist_ok=True)
    for key, fn, title, kind in MELEE:
        if only and key not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True); M.clear(); M.update(materials()); PART[0] = 'body'
        M.update(fold=damascus('fold', '586170', 'c9d2de'), nightfold=damascus('nightfold', '0c0e14', '5d6577'), edge=material('edge', 'dfe6ef', 1, .16, bump=.35))
        finish(fn() or {})
        tris = sum(len(p.vertices) - 2 for o in bpy.context.collection.objects if o.type == 'MESH' for p in o.data.polygons)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, key + '.glb'), export_format='GLB', export_yup=True, export_image_format='AUTO')
        print(key, title, tris, 'tris', flush=True)
        if do: render(os.path.join(out, key + '.png'))

if __name__ == '__main__': main()
