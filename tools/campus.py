"""The outside of the factory: a futuristic works, modelled in Blender for tools/build_factory.py.

Parametric facade (every panel's opening follows a rule), stepped massing, curtain wall, skybridges,
courtyard, arcade viaduct, deconstructivist entrance, green roofs. Positions use page coordinates.
"""
import math
import os
import random
import bmesh
import bpy
from mathutils import Vector

rng = random.Random(7)


def build(k):
    box, tube, ball, grid, link, clump, B, MATS, scene, mat = (k[n] for n in ("box", "tube", "ball", "grid", "link", "clump", "B", "MATS", "scene", "mat"))
    L, R, TOP = k["L"], k["R"], k["TOP"]
    MID = (L + R) / 2
    mat("shell", "eef1f5", .28, .1); mat("shell2", "c3cad6", .35, .2); mat("graphite", "2b313d", .4, .5)
    mat("ground", "7d8594", .24); mat("ground2", "646c7b", .3); mat("sky_glass", "24508a", .08, .3, emit=.12)
    mat("inner", "ffcf90", .5, 0, emit=1.1); mat("cyan", "35d8ff", .3, 0, emit=3.2); mat("pink", "ff4fa3", .3, 0, emit=3)
    mat("orange", "ff7a26", .35, .1); mat("grass", "4f8f4a", .8); mat("hill", "41567a", .95); mat("hill2", "5d769c", .95); mat("water", "1c5f86", .04, .2)

    # ---- building blocks -------------------------------------------------
    def mesh(name, verts, faces, m, smooth=False):
        d = bpy.data.meshes.new(name)
        d.from_pydata([B(v) for v in verts], [], faces)
        d.materials.append(MATS[m]); d.update()
        o = bpy.data.objects.new(name, d); scene.collection.objects.link(o)
        if smooth:
            for p in d.polygons: p.use_smooth = True
        return o

    def skin(fn, nu, nv, hole, lift, m="shell", flip=1):
        """Parametric facade: a diagrid of folded panels. hole(u,v) sets each opening, lift how far it stands out."""
        V, F = [], []
        for j in range(-1, nv * 2):
            for i in range(nu + 1):
                cu, cv = (i + (.5 if j % 2 else 0)) / nu, (j + 1) / (2 * nv)
                clampu, clampv = lambda a: min(1, max(0, a)), lambda a: min(1, max(0, a))
                ring = [(clampu(cu - .5 / nu), cv), (cu if cu <= 1 else 1, clampv(cv - .5 / nv)), (clampu(cu + .5 / nu), cv), (cu if cu <= 1 else 1, clampv(cv + .5 / nv))]
                if cu > 1: continue
                P = [Vector(fn(*q)) for q in ring]
                n = (P[2] - P[0]).cross(P[3] - P[1])
                if n.length < 1e-5: continue
                n = n.normalized() * flip; c = sum(P, Vector()) / 4
                h = hole(cu, cv); up = lift * (.35 + .65 * (1 - h))
                P = [c + (q - c) * .97 for q in P]
                I = [c + (q - c) * h + n * up for q in P]; D = [q - n * (up + .02) for q in I]
                s = len(V); V += [tuple(q) for q in P + I + D]
                for a in range(4):
                    b = (a + 1) % 4
                    for f in ((s + a, s + b, s + 4 + b, s + 4 + a), (s + 4 + a, s + 4 + b, s + 8 + b, s + 8 + a)):
                        F.append(f if flip > 0 else f[::-1])
        return mesh("skin", V, F, m)

    def sheet(fn, nu, nv, m, off=0, both=True):
        V = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
        o = mesh("sheet", V, F, m, True)
        if both:
            mod = o.modifiers.new("solid", "SOLIDIFY"); mod.thickness = .12; mod.offset = off
        return o

    def plan(cx, cz, w, d, turn, r=.35, n=6):
        """A rounded rectangle, seen from above."""
        out = []; hw, hd = w / 2, d / 2; rr = min(hw, hd) * r
        for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(n + 1):
                a = math.radians(a0 + 90 * i / n)
                x, z = sx * (hw - rr) + math.cos(a) * rr, sz * (hd - rr) + math.sin(a) * rr
                out.append((cx + x * math.cos(turn) - z * math.sin(turn), cz + x * math.sin(turn) + z * math.cos(turn)))
        return out

    def slab(pts, y0, y1, m, grow=0., bevel=.05):
        cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts); n = len(pts)
        q = [(cx + (x - cx) * (1 + grow), cz + (z - cz) * (1 + grow)) for x, z in pts]
        o = mesh("slab", [(x, y0, z) for x, z in q] + [(x, y1, z) for x, z in q], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], m, False)
        if bevel:
            b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
        return o

    def lathe(cx, cz, prof, m, seg=40, smooth=True, squash=1.):
        n = len(prof)
        V = [(cx + math.cos(a * math.tau / seg) * r, y, cz + math.sin(a * math.tau / seg) * r * squash) for r, y in prof for a in range(seg)]
        F = [(j * seg + i, (j + 1) * seg + i, (j + 1) * seg + (i + 1) % seg, j * seg + (i + 1) % seg) for j in range(n - 1) for i in range(seg)]
        return mesh("lathe", V, F, m, smooth)

    def pipe(points, r, m, seg=12):
        """A bent pipe with rounded elbows and flanges."""
        P = [Vector(p) for p in points]
        path = [P[0]]
        for a, b, c in zip(P, P[1:], P[2:]):
            k1, k2 = b + (a - b).normalized() * r * 3, b + (c - b).normalized() * r * 3
            for t in range(6):
                t /= 5; path.append(k1 * (1 - t) ** 2 + b * 2 * t * (1 - t) + k2 * t * t)
        path.append(P[-1])
        for a, b in zip(path, path[1:]):
            if (b - a).length > .01: tube(tuple(a), tuple(b), r, m, seg)
        for a, b in zip(P, P[1:]):
            c, d = (a + b) / 2, (b - a).normalized() * .08
            tube(tuple(c - d), tuple(c + d), r * 1.35, "graphite", seg)

    def leaves(c, r, m, n):
        """Foliage: thousands of small folded leaves over a dark core, instead of a smooth ball."""
        c = Vector(c); V, F = [], []
        for _ in range(n):
            d = Vector((rng.gauss(0, 1), rng.gauss(.25, 1), rng.gauss(0, 1))).normalized(); p = c + d * r * rng.uniform(.82, 1.12)
            t = d.cross(Vector((rng.random(), rng.random(), rng.random()))).normalized(); q = (d * .55 + d.cross(t) * .8).normalized(); l = min(rng.uniform(.13, .22) * (.7 + r * .5), r * .34); w = l * .42
            s0 = len(V); V += [tuple(p - q * l), tuple(p + t * w + d * .03), tuple(p + q * l), tuple(p - t * w + d * .03)]; F += [(s0, s0 + 1, s0 + 2), (s0, s0 + 2, s0 + 3)]
        o = mesh("leaves", V, F, m); return o
    def tree(x, z, size=1., base=0.):
        H = 2.1 * size; lean = rng.uniform(-.2, .2); top = Vector((x + lean, base + H, z)); tube((x, base, z), tuple(top), .15 * size, "trunk", 10, .09 * size)
        kinds = rng.sample(("green", "leaf2", "leaf3", "leaf4"), 2)
        for i in range(7):
            a = i * 2.4 + rng.random(); rr = rng.uniform(.5, 1.05) * size if i else 0; e = top + Vector((math.cos(a) * rr, rng.uniform(.3, 1.35) * size, math.sin(a) * rr))
            tube(tuple(top - Vector((0, .3 * size, 0))), tuple(e), .055 * size, "trunk", 6, .02); r = rng.uniform(.55, .8) * size; m = rng.choice(kinds)
            clump(tuple(e), r * .86, "leaf4", .85); leaves(tuple(e), r, m, int(150 * size))
    k = {**k, "big_tree": tree}

    if k.get("ONLY_KIT"):  # tools/interiors.py builds with the same tools
        return {n: v for n, v in locals().items() if callable(v)}

    def works_wave():
        # ---- the works: one flowing roof that folds down at both ends --------
        U0, U1 = L - 3.2, R + 3.2
        def roof(u, v):
            x = U0 + (U1 - U0) * u
            prof = ((-9.6, 0), (-10.6, 7), (-9.2, TOP + .6), (-3, TOP + 2.6), (4, TOP + 2.9), (8.9, TOP + 1.5))
            t = min(4.9999, v * 5); i = int(t); f = t - i
            p = [prof[max(0, min(5, i + d))] for d in (-1, 0, 1, 2)]
            cr = lambda q: .5 * (2 * p[1][q] + (p[2][q] - p[0][q]) * f + (2 * p[0][q] - 5 * p[1][q] + 4 * p[2][q] - p[3][q]) * f * f + (3 * p[1][q] - p[0][q] - 3 * p[2][q] + p[3][q]) * f ** 3)
            z, y = cr(0), cr(1); w = min(1, max(0, (y - 5) / 9))
            y += w * (1.5 * math.sin(x * .17 + 1.1) * max(0, v - .25) * 1.4 + .5 * math.sin(x * .41 + z * .3))
            z += w * 1.5 * math.sin(x * .115 + .6) * max(0, v - .5) * 2
            end = max(0, abs(u - .5) * 2 - .9) / .1  # the ends sweep down like a wing tip
            return (x, max(0, y - end ** 2 * 1.7 * w), z)
        wave = lambda u, v: .5 + .5 * math.sin(u * 19 + v * 6) * math.cos(u * 7 - v * 9)
        skin(roof, 84, 12, lambda u, v: .06 + .8 * wave(u, v) ** 1.3, .42, flip=-1)
        sheet(lambda u, v: tuple(Vector(roof(u, v)) - Vector((0, .16, 0))), 120, 30, "sky_glass")
        for k1, m in ((1.0, "shell"), (.985, "cyan")):  # the leading edge: a bright lip and a line of light
            pts = [Vector(roof(i / 150, k1)) + Vector((0, 0 if m == "shell" else -.34, .05 if m == "shell" else .12)) for i in range(151)]
            for a, b in zip(pts, pts[1:]): tube(tuple(a), tuple(b), .3 if m == "shell" else .07, m, 10)
        for s, X in ((-1, L - .9), (1, R + .9)):  # end walls: bulging panel skins over lit glass
            def wall(u, v, s=s, X=X):
                z = -9 + 16.6 * u; h = roof(0 if s < 0 else 1, .42 + .56 * u)[1] - .3
                return (X + s * (1.5 * math.sin(math.pi * min(1, v * 1.05)) * (.75 + .25 * math.sin(u * 5))), h * v, z)
            skin(wall, 13, 11, lambda u, v: .06 + .8 * (.5 + .5 * math.sin(v * 7 - u * 5)), .42, flip=-s)
            sheet(lambda u, v, w=wall, s=s: (w(u, v)[0] - s * .25, w(u, v)[1], w(u, v)[2]), 16, 14, "sky_glass")
            def rib(a, b, r, m, w=wall, s=s):
                pts = [Vector(w(a[0] + (b[0] - a[0]) * i / 12, a[1] + (b[1] - a[1]) * i / 12)) - Vector((s * .5, 0, 0)) for i in range(13)]
                for p, q in zip(pts, pts[1:]): tube(tuple(p), tuple(q), r, m, 8)
            for i in range(-3, 5):
                for d in (1, -1):
                    u0, u1 = i / 4, i / 4 + d * .8; v0, v1 = 0., 1.
                    if u0 < 0 or u0 > 1: continue
                    if u1 > 1: v1 = (1 - u0) / (u1 - u0); u1 = 1
                    if u1 < 0: v1 = u0 / (u0 - u1); u1 = 0
                    rib((u0, v0), (u1, v1), .11, "shell")
            rib((0, .5), (1, .5), .16, "shell"); rib((0, .53), (1, .53), .04, "cyan")
            for dz in (0, .55):  # a tall blade where the wall meets the front
                pts = [Vector(wall(1, i / 24)) + Vector((s * dz * .4, 0, .15 + dz * .3)) for i in range(25)]
                for a, b in zip(pts, pts[1:]): tube(tuple(a), tuple(b), .26 if not dz else .06, "shell" if not dz else "pink", 10)
        for i in range(5):  # green roof terraces set into the wave, with skylight domes between
            u = .12 + i * .19; c = Vector(roof(u, .74))
            slab(plan(c.x, c.z - .6, 6.2, 3.2, .05, .9, 8), c.y + .02, c.y + .5, "shell", 0, .08)
            slab(plan(c.x, c.z - .6, 5.7, 2.7, .05, .9, 8), c.y + .46, c.y + .56, "grass", 0, 0)
            for _ in range(9): clump((c.x + rng.uniform(-2.3, 2.3), c.y + .72, c.z - .6 + rng.uniform(-.8, .8)), rng.uniform(.28, .55), rng.choice(("green", "leaf2", "leaf4")), .8)
            d = Vector(roof(u + .095, .72))
            lathe(d.x, d.z, [(1.35, d.y + .0), (1.35, d.y + .25), (1.2, d.y + .3)], "shell", 32)
            lathe(d.x, d.z, [(1.2 * math.cos(t * math.pi / 16), d.y + .28 + .75 * math.sin(t * math.pi / 16)) for t in range(9)], "sky_glass", 32)

        # The exoskeleton: a diagrid of steel under the roof, with a line of light in every other rib.
        def under(u, v): return Vector(roof(u, v)) - Vector((0, .42, 0))
        for i in range(-3, 17):
            for d in (1, -1):
                pts = [under((i + d * 2.6 * t / 14) / 16, .42 + .57 * t / 14) for t in range(15) if 0 <= (i + d * 2.6 * t / 14) / 16 <= 1]
                for a, b in zip(pts, pts[1:]): tube(tuple(a), tuple(b), .1, "shell", 6)
                if i % 4 == 0:
                    for a, b in zip(pts, pts[1:]): tube(tuple(a - Vector((0, .13, 0))), tuple(b - Vector((0, .13, 0))), .035, "cyan" if d > 0 else "pink", 5)
        return lambda x: roof((x - U0) / (U1 - U0), .8)[1], TOP, roof

    def floors_glass(depth=7.6):
        """End walls of fins over lit glass, shared by the two flat-roofed designs."""
        for s, X in ((-1, L - .7), (1, R + .7)):
            sheet(lambda u, v, X=X: (X, TOP * v, -7 + (7 + depth) * u), 14, 10, "sky_glass")
            for i in range(30):
                z = -7 + (7 + depth) * i / 29; w = .35 + .75 * (.5 + .5 * math.sin(i * .5)); box((X + s * (w / 2 + .08), TOP / 2, z), (w, TOP, .1), "shell", .03)
            for y in (.2, 7.0, TOP): box((X + s * .5, y, (depth - 7) / 2), (1.3, .34, 7 + depth), "shell2", .06)
            tube((X + s * 1.2, 7.0, -7), (X + s * 1.2, 7.0, depth), .05, "cyan", 6)

    def works_halo():
        """A giant panelled ring floating over the halls, carried by a diagrid of legs."""
        floors_glass(); pts = plan(MID, .2, R - L + 6, 17.5, 0, .75, 12)
        slab(pts, TOP + .1, TOP + .62, "shell", 0, .16); slab(pts, TOP + .58, TOP + .7, "grass", -.02, 0); slab(pts, TOP - .02, TOP + .12, "graphite", -.03, 0)
        for a, b in zip(pts, pts[1:] + pts[:1]): tube((a[0], TOP + .1, a[1]), (b[0], TOP + .1, b[1]), .06, "cyan", 6)
        RX, RZ, CY, rr = 33.5, 13.5, TOP + 6.6, 2.5
        def ring(u, v):
            a, q = u * math.tau, v * math.tau; swell = rr * (1 + .32 * math.cos(a - 2.2)); c = Vector((MID + math.cos(a) * RX, CY + 2.6 * math.sin(a) * -1 + 1.1 * math.cos(a), math.sin(a) * RZ - .6))
            out = Vector((math.cos(a) / RX, 0, math.sin(a) / RZ)).normalized()
            return tuple(c + out * math.cos(q) * swell * 1.15 + Vector((0, math.sin(q) * swell * .8, 0)))
        skin(ring, 132, 11, lambda u, v: .05 + .8 * (.5 + .5 * math.sin(u * 31 + v * 9)) ** 1.4, .36, flip=-1)
        def core(u, v): p, c = Vector(ring(u, v)), (Vector(ring(u, 0)) + Vector(ring(u, .5))) / 2; return tuple(c + (p - c) * .9)
        sheet(core, 140, 18, "sky_glass", 0, False)
        for v, m, r in ((.5, "inner", .16), (.0, "cyan", .1)):  # light along the inner and outer lips
            P = [Vector(ring(i / 160, v)) + (Vector((MID, 0, 0)) - Vector((ring(i / 160, v)[0], 0, ring(i / 160, v)[2]))).normalized() * (.42 if v else -.42) for i in range(161)]
            for a, b in zip(P, P[1:]): tube(tuple(a), tuple(b), r, m, 8)
        for i in range(26):  # crossing legs
            for d in (1.7, -1.7):
                a, b = i / 26, (i + d) / 26; p = Vector(ring(a, .75)); q = Vector((MID + math.cos(b * math.tau) * (R - L) * .5, TOP + .6, math.sin(b * math.tau) * 7.6)); tube(tuple(p), tuple(q), .13, "shell", 10, .17)
        for _ in range(60):
            a = rng.random() * math.tau; clump((MID + math.cos(a) * 27 * rng.uniform(.3, .95), TOP + .95, math.sin(a) * 7 * rng.uniform(.2, .9)), rng.uniform(.35, .7), rng.choice(("green", "leaf2", "leaf4")), .8)
        for x in (-19, -9, 9, 19): tree(MID + x, -2.5, 1.0, TOP + .6)
        return (lambda x: TOP + .7), TOP - 1.9, None

    def works_terraces():
        """Stacked blocks, each slid and turned on the one below, braced in orange steel, planted on every step."""
        floors_glass(); y = TOP + .1
        slab(plan(MID, .3, R - L + 4, 16.6, 0, .12), y - .1, y + .45, "shell", 0, .12); y += .45
        for n, (cx, w, d, h, turn, z) in enumerate(((MID - 9, 36, 13.5, 4.4, .03, -1.4), (MID + 7.5, 30, 12, 4.4, -.07, -2.4), (MID - 6, 23, 10.5, 4.4, .12, -3), (MID + 6, 14, 9, 5.4, -.16, -3.4))):
            pts = plan(cx, z, w, d, turn, .5, 8); slab(pts, y, y + .32, "shell", .025, .1); slab(pts, y + .32, y + h - .3, "sky_glass" if n % 2 else "inner", -.03, 0); slab(pts, y + h - .32, y + h, "shell", .025, .1); slab(pts, y + h - .02, y + h + .08, "grass", -.03, 0)
            P = [Vector((x, 0, zz)) for x, zz in pts]; loop = P + P[:1]; per = 0
            for a, b in zip(loop, loop[1:]):  # fins that open and close as they run round
                m = max(1, int((b - a).length / .55))
                for q in range(m):
                    c = a + (b - a) * q / m; per += 1; o = (c - Vector((cx, 0, z))).normalized(); depth = .18 + .62 * (.5 + .5 * math.sin(per * .16 + n)); e = c + o * depth
                    for yy0, yy1 in ((y + .3, y + h - .3),):
                        t = Vector((-o.z, 0, o.x)) * .05; V = [tuple(k1 + Vector((0, yy, 0))) for yy in (yy0, yy1) for k1 in (c - t, e - t, e + t, c + t)]
                        mesh("fin", V, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "shell")
                tube(tuple(a * 1.0 + Vector((0, y + h - .36, 0))), tuple(b + Vector((0, y + h - .36, 0))), .05, ("cyan", "pink")[n % 2], 6)
            for q in range(int(w * 1.6)):
                a = rng.uniform(-.47, .47) * w; clump((cx + a, y + h + .3, z + d * rng.choice((-.36, .36)) + a * turn), rng.uniform(.35, .7), rng.choice(("green", "leaf2", "leaf3", "leaf4")), .8)
            tree(cx - w * .4 * (1 if n % 2 else -1), z + d * .22, .9, y + h); y += h
        for s, X in ((-1, L - 1.9), (1, R + 1.9)):  # braces and tie rods at both ends
            for z0 in (-6, 7.2):
                tube((X, 0, z0), (X, TOP + .6, z0), .34, "orange", 16); ball((X, TOP + .6, z0), .5, "graphite")
            for a, b in (((X, .4, -6), (X, 7, 7.2)), ((X, .4, 7.2), (X, 7, -6)), ((X, 7.2, -6), (X, TOP, 7.2)), ((X, 7.2, 7.2), (X, TOP, -6))): tube(a, b, .17, "orange", 12)
        lift_x = R - 6
        for dx in (-.9, .9):
            for dz in (-.9, .9): tube((lift_x + dx, TOP, 4 + dz), (lift_x + dx, y + 1, 4 + dz), .1, "shell", 8)
        for q in range(9): box((lift_x, TOP + 1 + q * 2.1, 4), (2, .1, 2), "shell2", .02)
        box((lift_x, TOP + 9, 4), (1.6, 2.2, 1.6), "inner", .15)
        return (lambda x: TOP + .5), TOP - 3.6, None

    design = os.getenv("DESIGN", "wave")
    crest, Y0, roof = {"wave": works_wave, "halo": works_halo, "terraces": works_terraces}[design]()
    front = 7.9 if design == "terraces" else 5.6
    if True:
        # The name, standing on the crest of the roof.
        text = bpy.data.curves.new("name", "FONT"); text.body = "STORYLINE"; text.size, text.extrude, text.bevel_depth, text.bevel_resolution, text.align_x, text.space_character = 4.3, .32, .05, 2, "CENTER", 1.08
        from pathlib import Path
        face = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "TitanOne-Regular.ttf"
        if face.is_file(): text.font = bpy.data.fonts.load(str(face))
        for back, m in ((0, "inner"), (.38, "orange")):
            t = bpy.data.objects.new("name", text.copy()); scene.collection.objects.link(t)
            t.data.extrude = .04 if not back else .3; t.location = B((MID, Y0 + 3.9, front - back)); t.rotation_euler = (math.pi / 2, 0, 0)
            bpy.ops.object.select_all(action="DESELECT"); t.select_set(True); bpy.context.view_layer.objects.active = t; bpy.ops.object.convert(target="MESH")
            t.data.materials.clear(); t.data.materials.append(MATS[m])
        for x in range(-15, 16, 5):
            gy = crest(MID + x); tube((MID + x, gy, 4.8), (MID + x, Y0 + 5.6, 5.1), .08, "graphite", 8); tube((MID + x, gy, 3.6), (MID + x, Y0 + 5, 5.1), .05, "graphite", 6)
        tube((MID - 16, Y0 + 3.75, 5.2), (MID + 16, Y0 + 3.75, 5.2), .1, "graphite", 8)

    # ---- stepped massing: the control tower, each floor turned a little --
    tx, tz = L - 15, -3
    y = 0.
    for f in range(17):
        step = f // 5
        w = (9.6, 8, 6.5, 5.2)[step] * (1 + .03 * math.sin(f)); t = math.radians(f * 4.2 - 10)
        pts = plan(tx, tz, w, w * .86, t, .6)
        slab(pts, y, y + .3, "shell", .07, .09)
        slab(pts, y + .3, y + 1.42, "sky_glass" if f % 4 != 2 else "inner", -.03, 0)
        for i in range(0, len(pts), 1):  # curtain wall mullions
            x, z = pts[i]; tube((x, y + .3, z), (x, y + 1.42, z), .035, "shell2", 5)
        if f % 5 == 4:
            for _ in range(8):
                a = rng.random() * math.tau; clump((tx + math.cos(a) * w * .46, y + 1.6, tz + math.sin(a) * w * .4), .42, rng.choice(("green", "leaf2")), .85)
        y += 1.42
    for i in range(10):  # tower exoskeleton
        for d in (1, -1):
            pts = []
            for q in range(35):
                yy = y * q / 34; w = (9.6, 8, 6.5, 5.2)[min(3, int(yy / 1.42) // 5)]; w = 5.35 - 2.5 * yy / y; a = i * math.tau / 10 + d * yy * .062
                pts.append(Vector((tx + math.cos(a) * w * 1.02, yy, tz + math.sin(a) * w * .95)))
            for a, b in zip(pts, pts[1:]): tube(tuple(a), tuple(b), .085, "shell", 6)
    lathe(tx, tz, [(2.4, y), (4.3, y + .9), (4.5, y + 1.1), (4.3, y + 1.3)], "shell", 48)
    lathe(tx, tz, [(4.15, y + 1.3), (3.7, y + 2.5)], "inner", 48); lathe(tx, tz, [(4.0, y + 2.5), (4.1, y + 2.65), (2.4, y + 3.2), (0, y + 3.4)], "shell", 48)
    lathe(tx, tz, [(4.56, y + 1.04), (4.62, y + 1.1), (4.56, y + 1.16)], "cyan", 48)
    tube((tx, y + 3.3, tz), (tx, y + 8, tz), .12, "shell", 10, .03); ball((tx, y + 8, tz), .16, "pink")

    def skybridge(a, b, r=1.05):
        a, b = Vector(a), Vector(b); n = int((b - a).length / .95); d = (b - a).normalized()
        tube(tuple(a), tuple(b), r * .9, "sky_glass", 20)
        for i in range(n + 1):
            c = a + (b - a) * i / n; tube(tuple(c - d * .07), tuple(c + d * .07), r, "shell", 20)
        tube(tuple(a - Vector((0, r * .98, 0))), tuple(b - Vector((0, r * .98, 0))), .16, "shell", 8)
        for s in (-1, 1): tube(tuple(a + Vector((0, -r * .7, s * r * .75))), tuple(b + Vector((0, -r * .7, s * r * .75))), .05, "cyan", 6)
    skybridge((tx + 3.4, 9.4, 1.2), (L - 1.8, 9.4, 1.2))

    # ---- courtyard building: a ring of labs around a garden --------------
    cx, cz = R + 17, .5
    for f in range(3):
        y0 = f * 2.5; r = 9.2 - f * .55
        def band(u, v, y0=y0, r=r): a = -u * math.tau; rr = r + .25 * math.sin(a * 6 + f * 1.3); return (cx + math.cos(a) * rr, y0 + .35 + 1.9 * v, cz + math.sin(a) * rr)
        lathe(cx, cz, [(5, y0), (r + .5, y0), (r + .62, y0 + .16), (r + .5, y0 + .34), (5, y0 + .34)], "shell", 72)
        lathe(cx, cz, [(r - .3, y0 + .3), (r - .3, y0 + 2.5)], "inner" if f != 1 else "sky_glass", 72)
        for i in range(108):  # fins that turn as they go round, so the wall ripples
            a = i * math.tau / 108; t = a + .75 * math.sin(a * 3 + f); c = (cx + math.cos(a) * (r + .1), cz + math.sin(a) * (r + .1)); q = (math.cos(t) * .34, math.sin(t) * .34); w = (-math.sin(t) * .035, math.cos(t) * .035)
            P = [(c[0] + sx * q[0] + sz * w[0], yy, c[1] + sx * q[1] + sz * w[1]) for yy in (y0 + .34, y0 + 2.5) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            mesh("fin", P, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "shell")
        lathe(cx, cz, [(5, y0 + 2.5), (5, y0 + .3)], "sky_glass", 48)
    lathe(cx, cz, [(5, 7.5), (8.6, 7.5), (8.8, 7.7), (8.6, 7.95), (5.2, 7.95), (5, 7.7)], "shell", 72)
    lathe(cx, cz, [(8.35, 7.97), (5.35, 7.97)][::-1], "grass", 72)
    for _ in range(46):
        a, r = rng.random() * math.tau, rng.uniform(5.7, 8); clump((cx + math.cos(a) * r, 8.2, cz + math.sin(a) * r), rng.uniform(.3, .6), rng.choice(("green", "leaf2", "leaf3", "leaf4")), .8)
    lathe(cx, cz, [(5, .12), (0, .12)], "grass", 48); k["big_tree"](cx, cz, 1.9)
    lathe(cx, cz, [(9.45, 7.68), (9.5, 7.72), (9.45, 7.76)], "cyan", 72) if 0 else None
    skybridge((R + 1.8, 9.2, 0), (cx - 7.2, 9.2, 0))
    tube((cx - 7.2, 7.9, 0), (cx - 7.2, 10.4, 0), 1.35, "shell", 24)

    # ---- deconstructivist entrance: tilted shards of shell and glass -----
    for i, (dx, h, lean, m) in enumerate(((0, 8.5, .34, "shell"), (1.5, 6.6, -.22, "sky_glass"), (2.7, 9.8, .16, "shell2"), (4.0, 5.4, -.36, "shell"), (-1.5, 5.2, -.3, "sky_glass"))):
        x, z = R + 4.4 + dx, 9 + (i % 3) * .6
        a = [(x - .9, 0, z), (x + .9, 0, z - .5), (x + .5, 0, z + .75)]; b = [(px + lean * h * .6 + (.6 if j == 1 else 0), h * (1 - .22 * j), pz - lean * 2.2) for j, (px, _, pz) in enumerate(a)]
        o = mesh("shard", a + b, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], m); bv = o.modifiers.new("bevel", "BEVEL"); bv.width, bv.segments = .04, 2
        tube(a[2], b[2], .05, ("cyan", "pink")[i % 2], 6)

    # ---- greeble kit: small parts with a job, placed in clusters ----------
    def unit(x, y, z, w=1.6, h=1.1, d=1.3):
        """Air handler: chamfered body, recessed panels, louvres, a caged fan, feet and a service pipe."""
        box((x, y + .12 + h / 2, z), (w, h, d), "shell2", .07)
        for dx in (-.4, .4):
            for dz in (-.4, .4): box((x + dx * w, y + .06, z + dz * d), (.14, .14, .14), "graphite", .02)
        for q in range(7): box((x - w * .2, y + .3 + q * h * .1, z + d / 2 + .02), (w * .48, .035, .06), "graphite", 0)
        box((x + w * .28, y + .12 + h * .5, z + d / 2 + .015), (w * .3, h * .68, .05), "shell", .02); box((x + w * .36, y + h * .55, z + d / 2 + .06), (.04, .2, .05), "orange", 0)
        lathe(x, z, [(d * .4, y + h + .1), (d * .4, y + h + .26), (d * .34, y + h + .26), (d * .32, y + h + .14), (0, y + h + .14)], "graphite", 24)
        for q in range(5): a = q * math.tau / 5; tube((x, y + h + .2, z), (x + math.cos(a) * d * .31, y + h + .2, z + math.sin(a) * d * .31), .035, "shell", 5)
    def stair(x, z, h, turn=0):
        """Zigzag service stair in a steel frame."""
        n = max(1, int(h / 2.4))
        for sx in (-1.4, 1.4):
            for sz in (-.5, .5): tube((x + sx, 0, z + sz), (x + sx, h + .9, z + sz), .05, "graphite", 6)
        for f in range(n):
            s = 1 if f % 2 else -1; y0 = f * 2.4
            for q in range(9): box((x - s * 1.05 + s * q * .26, y0 + .14 + q * .27, z + (.25 if f % 2 else -.25)), (.27, .04, .46), "shell2", 0)
            box((x + s * 1.2, y0 + 2.38, z), (.6, .06, 1.1), "graphite", 0)
            tube((x - s * 1.1, y0 + 1, z + .52), (x + s * 1.1, y0 + 3.3, z + .52), .03, "orange", 5)
    for i in range(6 if roof else 0):  # rooftop plant between the planters
        u = .165 + i * .134; c = Vector(roof(u, .5)); 
        for q in range(3): unit(c.x + (q - 1) * 2.1, c.y + .25, c.z + (.4 if q == 1 else 0), 1.6 + .3 * (q == 1), .9 + .4 * (q == 1))
        pipe([(c.x - 3, c.y + .3, c.z + 1.2), (c.x - 3, c.y + .75, c.z + 1.2), (c.x + 3, c.y + .75, c.z + 1.2), (c.x + 3, c.y + .3, c.z + 1.2)], .1, "orange", 8)
    # portal crane lifting a container over the yard
    gx, gz = 36.5, 13
    for dx in (-4.6, 4.6):
        for dz in (-3.2, 3.2):
            tube((gx + dx, .5, gz + dz), (gx + dx * .92, 10.6, gz + dz * .35), .3, "orange", 14, .22); box((gx + dx, .36, gz + dz), (1.5, .6, .7), "graphite", .1)
            for q in (-.42, .42): tube((gx + dx + q, .25, gz + dz - .3), (gx + dx + q, .25, gz + dz + .3), .26, "shell2", 16)
        tube((gx + dx * .96, 5.4, gz - 2.2), (gx + dx * .96, 5.4, gz + 2.2), .14, "orange", 10); box((gx + dx * .92, 10.8, gz), (.9, .7, 3), "orange", .12)
    for dz in (-.8, .8):
        box((gx, 11.3, gz + dz), (13.6, .55, .4), "shell", .08); tube((gx - 6.8, 11.02, gz + dz), (gx + 6.8, 11.02, gz + dz), .05, "cyan", 6)
        for q in range(14): tube((gx - 6.6 + q * .95, 11.55, gz + dz), (gx - 6.1 + q * .95, 12.2, gz + dz * .2), .045, "shell2", 5); tube((gx - 6.1 + q * .95, 12.2, gz + dz * .2), (gx - 5.65 + q * .95, 11.55, gz + dz), .045, "shell2", 5)
    tube((gx - 6.3, 12.2, gz), (gx + 6.4, 12.2, gz), .09, "shell", 8); box((gx - 1, 10.7, gz), (1.9, .9, 2.2), "graphite", .12); box((gx - 1, 10.7, gz + 1.12), (1.2, .4, .05), "inner", 0)
    for dx in (-.7, .7):
        for dz in (-.5, .5): tube((gx - 1 + dx, 10.3, gz + dz), (gx - 1 + dx, 6.6, gz + dz), .025, "graphite", 5)
    box((gx - 1, 6.5, gz), (2.6, .2, 1.5), "orange", .05); box((gx - 1, 5.65, gz), (2.5, 1.45, 1.7), "teal", .08)
    for q in range(7): box((gx - 2 + q * .33, 5.65, gz + .87), (.09, 1.2, .05), "shell2", 0)

    # ---- plant behind: vessels, stacks, pipe racks ------------------------
    for i, (x, h, r) in enumerate(((L + 5, 22, 3), (L + 12.5, 25.5, 3.4), (L + 20.5, 21, 2.7), (R - 13, 24, 3.3), (R - 5.5, 20.5, 2.8))):
        z = -17.5
        lathe(x, z, [(r * .8, 0), (r, 1.2), (r, h - r)] + [(r * math.cos(t * math.pi / 20), h - r + r * math.sin(t * math.pi / 20)) for t in range(1, 11)], "shell", 48)
        for yy in (h - r - .4, h - r - 3.6, h * .5):
            lathe(x, z, [(r + .02, yy - .16), (r + .14, yy - .1), (r + .14, yy + .1), (r + .02, yy + .16)], "cyan" if yy == h - r - .4 else "graphite", 48)
        for q in range(12):  # panel seams
            a = q * math.tau / 12; tube((x + math.cos(a) * r, 1.2, z + math.sin(a) * r), (x + math.cos(a) * r, h - r, z + math.sin(a) * r), .045, "shell2", 5)
        lathe(x, z, [(r + .1, h - r - 2.6), (r + 1.1, h - r - 2.6), (r + 1.1, h - r - 2.45), (r + .1, h - r - 2.45)], "graphite", 36)
        for q in range(24):
            a = q * math.tau / 24; tube((x + math.cos(a) * (r + 1.05), h - r - 2.5, z + math.sin(a) * (r + 1.05)), (x + math.cos(a) * (r + 1.05), h - r - 1.5, z + math.sin(a) * (r + 1.05)), .03, "orange", 5)
        lathe(x, z, [(r + 1.05, h - r - 1.55), (r + 1.12, h - r - 1.5), (r + 1.05, h - r - 1.45)], "orange", 36)
    for i, x in enumerate((L + 5, L + 12.5, R - 13)):
        stair(x + 4.2, -15.6, 15)
        for q in range(4): unit(x - 3 + q * 1.9, 0, -13.5, 1.5, 1.3 + .5 * (q % 2), 1.3)
    for x in range(int(L) + 5, int(R) - 3, 6):  # the frames that carry the pipe rack
        for dz in (-.9, .9): tube((x, 14, -13 + dz), (x, 20, -13 + dz), .1, "shell", 8)
        tube((x, 17.35, -13.9), (x, 17.35, -12.1), .08, "shell", 6); tube((x, 19.95, -13.9), (x, 19.95, -12.1), .08, "shell", 6)
    for x, h in ((MID - 3.6, 31), (MID, 35), (MID + 3.6, 29)):  # three slim stacks that lean into each other
        lathe(x, -19, [(2.1, 0), (1.25, h * .4), (1.0, h * .75), (1.3, h), (1.12, h), (.85, h * .75)], "shell", 40)
        for yy in (.62, .8, .97): 
            r = {.62: 1.1, .8: 1.06, .97: 1.3}[yy]; lathe(x, -19, [(r + .03, h * yy - .13), (r + .1, h * yy), (r + .03, h * yy + .13)], "pink" if yy == .97 else "cyan", 40)
    for q, m in enumerate(("shell2", "orange", "shell2", "graphite")):
        pipe([(L + 5, 17.6 + q * .5, -15.4 + q * .1), (L + 5, 17.6 + q * .5, -13), (R - 5, 17.6 + q * .5, -13), (R - 5, 17.6 + q * .5, -15.4)], .19, m)

    # ---- arcade: a maglev line on arches, swinging round the back ---------
    def rail(t): a = math.radians(205 + 130 * t); return Vector((MID + math.cos(a) * 62, 7.6, 14 + math.sin(a) * 45))
    N = 44
    for i in range(N):
        a, b = rail(i / N), rail((i + 1) / N); d = (b - a).normalized(); s = Vector((-d.z, 0, d.x)); ln = (b - a).length
        V, seg = [], 10
        outer = [(0, 0), (0, 7.4), (ln, 7.4), (ln, 0)]
        arch = [(ln * .5 - math.cos(q * math.pi / seg) * ln * .38, 4.2 + math.sin(q * math.pi / seg) * 2.3) for q in range(seg + 1)]
        front = [(0, 0), (ln * .12, 0)] + arch + [(ln * .88, 0), (ln, 0), (ln, 7.4), (0, 7.4)]; n = len(front)
        for side in (-.7, .7): V += [tuple(a + d * px + s * side + Vector((0, py - 7.6, 0))) for px, py in front]
        mesh("arch", V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(q, n + q, n + (q + 1) % n, (q + 1) % n) for q in range(n)], "shell")
        c = (a + b) / 2
        tube(tuple(a + Vector((0, .05, 0))), tuple(b + Vector((0, .05, 0))), .28, "graphite", 8); tube(tuple(a + s * .74 - Vector((0, .3, 0))), tuple(b + s * .74 - Vector((0, .3, 0))), .06, "cyan", 6)
    for t0 in (.84, .1):
        P = [rail(t0 + i * .0085) + Vector((0, 1.25, 0)) for i in range(13)]
        for i, (a, b) in enumerate(zip(P, P[1:])):
            r1, r2 = (.3 if i == 0 else 1.0), (.3 if i == 11 else 1.0); tube(tuple(a), tuple(b), r1, "shell", 20, r2)
            if 0 < i < 11: tube(tuple(a + Vector((0, .22, 0))), tuple(b + Vector((0, .22, 0))), .99, "sky_glass" if i % 2 else "inner", 20)

    # ---- the yard ---------------------------------------------------------
    grid(L - 60, R + 60, 90, 46, 7.05, 28, lambda x, z: (x, -.05, z), "ground")
    grid(L - 60, L - .5, 40, 7.05, -44, 34, lambda x, z: (x, -.05, z), "ground"); grid(R + .5, R + 60, 40, 7.05, -44, 34, lambda x, z: (x, -.05, z), "ground")
    grid(L - .5, R + .5, 20, -7, -44, 20, lambda x, z: (x, -.05, z), "ground2")
    for z in range(10, 46, 5): box((MID, -.045, z), (R - L + 120, .02, .05), "graphite", 0)
    for x in range(int(L) - 55, int(R) + 56, 5): box((x, -.045, 26.5), (.05, .02, 39), "graphite", 0)
    r3 = random.Random(4)
    for ix in range(int(L) - 55, int(R) + 51, 5):
        for iz in range(10, 41, 5):
            if r3.random() < .3 and iz != 15: box((ix + 2.5, -.047, iz + 2.5), (4.9, .012, 4.9), "ground2", 0)
            if r3.random() < .16: box((ix + 2.5, -.03, iz + .25), (1.6, .03, .22), "graphite", 0)
    for bay in range(5):  # numbered loading bays
        x0 = -4 + bay * 9.5
        for dx in (0, 4.6): box((x0 + dx, -.035, 11.2), (.14, .02, 5.2), "orange", 0)
        for q in range(8): link("chevron", [(x0 + .3 + q * .55, -.028, 8.5), (x0 + .55 + q * .55, -.028, 8.5), (x0 + .85 + q * .55, -.028, 9.1), (x0 + .6 + q * .55, -.028, 9.1)], [(0, 3, 2, 1), (0, 1, 2, 3)], "orange")
    for z, m in ((14.2, "cyan"), (20.4, "cyan")): box((MID, -.02, z), (R - L + 120, .03, .11), m, 0)
    for x in range(int(L) - 50, int(R) + 50, 4): box((x, -.025, 17.3), (1.7, .02, .13), "shell", 0)
    def truck(x, z, s, c):
        """A cabless self-driving hauler: one rounded body, light bars, covered wheels."""
        def body(u, v):
            a = v * math.tau; q = abs(2 * u - 1); e = (1 - q ** 7) ** .5 if q < 1 else 0; ca, sa = math.cos(a), math.sin(a); f = lambda t: math.copysign(abs(t) ** .45, t)
            return (x + s * (u - .5) * 7.2, 1.62 + f(sa) * 1.18 * (.55 + .45 * e), z + f(ca) * 1.15 * (.6 + .4 * e))
        sheet(body, 26, 28, "shell", 0, False); 
        box((x - s * .5, 1.75, z), (4.4, 1.5, 2.36), c, .12); box((x + s * 3.42, 1.75, z), (.3, .35, 1.6), "sky_glass", .08); box((x + s * 3.6, 1.2, z), (.08, .1, 1.5), "cyan", .02); box((x - s * 3.58, 1.2, z), (.08, .1, 1.5), "pink", .02)
        for q in (-2.75, 1.75): box((x + s * q, 1.62, z), (.05, 2.2, 2.34), "graphite", .3)
        box((x + s * 2.9, 2.86, z), (.7, .22, 1.1), "graphite", .08); lathe(x + s * 2.9, z, [(.2, 2.95), (.2, 3.16), (.14, 3.22), (0, 3.22)], "shell2", 18)
        for q in range(4): box((x - s * (.1 + q * .62), 2.83, z), (.54, .05, 1.5), "sky_glass", .02)
        for dz in (-1.19, 1.19):
            for q in range(5): box((x - s * 1.9 + s * q * .7, 1.75, z + dz), (.04, 1.3, .03), "graphite", 0)
        for dx in (-2.4, -1.2, 2.3):
            for dz in (-1, 1): tube((x + dx, .42, z + dz * .8), (x + dx, .42, z + dz * 1.12), .42, "graphite", 20); tube((x + dx, .42, z + dz * 1.1), (x + dx, .42, z + dz * 1.15), .22, "shell2", 14)
    truck(9, 15.8, 1, "orange"); truck(33, 18.8, -1, "teal"); truck(-14, 18.8, -1, "shell2"); truck(19.6, 10.4, 1, "teal")
    def arm(x, z, turn, reach=1.):
        lathe(x, z, [(.95, 0), (.95, .25), (.6, .5), (.6, .9)], "graphite", 28); c, s = math.cos(turn), math.sin(turn)
        a, b, d = Vector((x, 1.1, z)), Vector((x - c * .7, 3.6, z - s * .7)), Vector((x + c * 2.3 * reach, 4.1, z + s * 2.3 * reach)); e = d + Vector((c * .3, -1.3, s * .3))
        for p, q, r in ((a, b, .36), (b, d, .28), (d, e, .18)): tube(tuple(p), tuple(q), r, "orange", 16, r * .8)
        for p, r in ((a, .52), (b, .46), (d, .34)): tube(tuple(p + Vector((s * r, 0, -c * r))), tuple(p - Vector((s * r, 0, -c * r))), r * .95, "shell", 24)
        box(tuple(e), (.7, .16, .7), "graphite", .04); box(tuple(e - Vector((0, .5, 0))), (.95, .8, .95), "shell2", .08)
    for x, t in ((12.6, .3), (15.2, 2.5), (24.6, .5)): arm(x, 10.3, t)
    for gx in (4.4, 28.6):  # container stacks, lit seams
        for i in range(3):
            for j in range(3 - i % 2):
                box((gx + j * 0 + (i - 1) * 2.3, .75 + j * 1.45, 11), (2.15, 1.38, 1.7), ("shell", "orange", "teal", "shell2", "graphite")[(i * 2 + j + int(gx)) % 5], .1)
                for q in range(6): box((gx + (i - 1) * 2.3 - .85 + q * .34, .75 + j * 1.45, 11.87), (.09, 1.1, .05), "shell2", 0)
    for px, pz in ((L - 6, 27), (R + 7, 27), (MID, 28.5)):  # landing pads and delivery drones
        lathe(px, pz, [(3.6, 0), (3.6, .22), (3.4, .3), (0, .3)], "graphite", 48); lathe(px, pz, [(3.0, .32), (2.86, .32)][::-1], "cyan", 48); lathe(px, pz, [(1.3, .32), (1.18, .32)][::-1], "shell", 36)
    def drone(x, y, z, s=1.):
        lathe(x, z, [(0, y - .3 * s), (.75 * s, y - .16 * s), (.95 * s, y), (.7 * s, y + .2 * s), (0, y + .32 * s)], "shell", 28); lathe(x, z, [(.96 * s, y - .04), (1.0 * s, y), (.96 * s, y + .04)], "cyan", 28); box((x, y - .75 * s, z), (.9 * s, .7 * s, .9 * s), "orange", .08)
        for a in range(4):
            a = a * math.tau / 4 + .78; q = (x + math.cos(a) * 1.75 * s, z + math.sin(a) * 1.75 * s); tube((x, y, z), (q[0], y + .1, q[1]), .09 * s, "graphite", 8)
            lathe(q[0], q[1], [(.62 * s, y), (.72 * s, y + .1), (.62 * s, y + .22), (.56 * s, y + .1), (.62 * s, y)], "shell", 24)
    drone(L - 6, 1.7, 27, 1.2); drone(R + 5, 13, 16, 1.); drone(L - 4, 19.5, 6, 1.); drone(MID + 6, 21.5, 4, .9)
    # Finished videos leave in a glass tube, little lit cards inside, and drop at the loading bay.
    P = [Vector(p) for p in ((L + 1, 2.4, 6.4), (L + 1.5, 5.2, 9.5), (L + 6, 6.3, 12.4), (L + 14, 5.6, 13.2), (L + 20, 3.4, 12.6), (L + 23.5, 1.5, 11.6))]
    path = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for q in range(12):
            t = q / 12; path.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    path.append(P[-1])
    for i, (a, b) in enumerate(zip(path, path[1:])):
        d = (b - a).normalized(); side = d.cross(Vector((0, 1, 0))).normalized()
        for s in (-1, 1): tube(tuple(a + side * s * .62 - Vector((0, .5, 0))), tuple(b + side * s * .62 - Vector((0, .5, 0))), .07, "shell", 8); tube(tuple(a + side * s * .62 + Vector((0, .62, 0))), tuple(b + side * s * .62 + Vector((0, .62, 0))), .035, "cyan", 6)
        if i % 3 == 0:
            ringp = [a + (side * math.cos(q * math.tau / 18) + d.cross(side) * math.sin(q * math.tau / 18)) * .82 for q in range(19)]
            for p, q in zip(ringp, ringp[1:]): tube(tuple(p), tuple(q), .05, "shell", 6)
        if i % 4 == 1:
            o = box((0, 0, 0), (.62, 1.0, .09), "graphite", .05); f = box((0, 0, .055), (.54, .9, .02), ("cyan", "pink", "inner")[(i // 4) % 3], 0)
            for ob in (o, f): ob.location = B(tuple(a + Vector((0, .1, 0)))); ob.rotation_euler = (0, 0, math.atan2(-d.z, d.x))
    for i in (14, 26, 38, 50): a = path[i]; tube((a.x, 0, a.z), (a.x, a.y - .7, a.z), .13, "shell", 12, .09)

    # gardens: long sculpted beds with a pool, never single lollipop trees
    for gx, gz, w, dd in ((L - 14, 10.5, 13, 5), (R + 17, 14.6 - 2.2, 12, 3.4), (L - 24, 27, 15, 6), (R + 23, 27, 15, 6), (16, 28, 14, 4.2)):
        pts = plan(gx, gz, w, dd, .06, .95, 10); slab(pts, -.05, .42, "shell", .03, .08); slab(pts, .38, .48, "grass", -.03, 0)
        for _ in range(int(w * 2.2)): clump((gx + rng.uniform(-w * .4, w * .4), .7, gz + rng.uniform(-dd * .32, dd * .32)), rng.uniform(.3, .65), rng.choice(("green", "leaf2", "leaf3", "leaf4")), .8)
        for q in range(max(2, int(w / 5))): k["big_tree"](gx + (q + .5) * w / max(2, int(w / 5)) - w / 2, gz, rng.uniform(1., 1.35), .4)
    pts = plan(L - 14, 16.8 - 0, 12, 0.1, 0, .9)
    x = L - 40
    while x < R + 42:  # curved lamp posts
        pipe([(x, 0, 21.8), (x, 4.6, 21.8), (x, 4.9, 20.2)], .07, "shell", 8); box((x, 4.84, 20.5), (.28, .07, 1.3), "inner", .02); x += 10
    # far hills in haze
    for m, z0, h, s in (("hill", -46, 9, .07), ("hill2", -60, 15, .045)):
        grid(L - 90, R + 90, 120, 0, 1, 6, lambda x, t, z0=z0, h=h, s=s: (x, -1 + t ** .7 * (h * (.62 + .38 * math.sin(x * s + z0)) + 2.2 * math.sin(x * s * 3.3) + .9 * math.sin(x * s * 8.1)), z0 - t * 12), m)
    from random import Random
    r2 = Random(3)
    for i in range(70):
        x = L - 58 + i * (R - L + 116) / 69; k["pine"](x + r2.uniform(-.8, .8), -36 + r2.uniform(-4, 4), r2.uniform(1.6, 2.6))
