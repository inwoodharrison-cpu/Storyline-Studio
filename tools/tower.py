"""Inside Storyline Tower: four round rooms stacked on one lift, each with a real job on the site.

0 Welcome hall   today's goal and your trophies
1 Screening room your finished videos on the big screen
2 Cast gallery   every character and set, waiting for your yes
3 Sky deck       the whole studio at a glance, over the city

Built with the same tools, light and materials as both floors (tools/campus.py, tools/interiors.py).
Everything that changes (pictures, numbers, trophies) is drawn by the page in the frames left for it here.
"""
import math
import random
from mathutils import Vector

rng = random.Random(11)
STEP = 8.  # metres from one room to the next
ACCENT = ("ffc24b", "ff3d9a", "b085ff", "37d6ff")


def make(k):
    import campus
    import interiors
    kit = campus.build({**k, "ONLY_KIT": True, "L": -9., "R": 9., "TOP": 14.})
    G = {**k, **kit}
    box, tube, ball, mat = (G[n] for n in ("box", "tube", "ball", "mat"))
    mesh, skin, sheet, plan, slab, lathe = (G[n] for n in ("mesh", "skin", "sheet", "plan", "slab", "lathe"))
    for i, c in enumerate(ACCENT):
        mat(f"acc{i}", c, .45); mat(f"glow_a{i}", c, .4, emit=2.6)
    mat("terrazzo", "2a2752", .28); mat("deep", "17153a", .5); mat("velvet", "b3123f", .95); mat("velvet2", "7d0c34", .95); mat("cushion", "f2ede4", .9); mat("gold", "f5c04a", .25, .9); mat("carpet", "3a1f5e", .95)
    mat("clear", "cfe6ff", .05); G["MATS"]["clear"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .1; mat("glow_w", "fff1d8", .4, emit=2.2); mat("glow_cyan", "37d6ff", .4, emit=2.6); mat("glow_pink", "ff3d9a", .4, emit=2.6); mat("city", "3b3f7c", .8); mat("city2", "2c2f63", .8); mat("warmlight", "ffdca8", .5, emit=2.2); mat("screenback", "0b0d22", .3)

    def curve(points, n=10):
        P = [Vector(p) for p in points]; out = []
        for i in range(len(P) - 1):
            a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
            for q in range(n):
                t = q / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        return out + [P[-1]]

    def rope(points, r, m, seg=8):
        P = [Vector(p) for p in points]; V, F, side = [], [], None; n = len(P); closed = (P[0] - P[-1]).length < .01
        if closed: P = P[:-1]; n -= 1
        for i, p in enumerate(P):
            d = ((P[(i + 1) % n] if closed or i < n - 1 else p) - (P[i - 1] if closed or i else p)).normalized()
            side = d.orthogonal().normalized() if side is None else (side - d * side.dot(d)).normalized(); up = d.cross(side)
            V += [tuple(p + (side * math.cos(q * math.tau / seg) + up * math.sin(q * math.tau / seg)) * r) for q in range(seg)]
        for i in range(n if closed else n - 1):
            j = (i + 1) % n; F += [(i * seg + q, i * seg + (q + 1) % seg, j * seg + (q + 1) % seg, j * seg + q) for q in range(seg)]
        return mesh("rope", V, F, m, True)

    # Angles run round the room: 0 is right, 90 is the back wall, 180 is left.
    at = lambda a, r, y=0.: Vector((math.cos(math.radians(a)) * r, y, -math.sin(math.radians(a)) * r))
    arc = lambda r, y, a0, a1, n=40: [at(a0 + (a1 - a0) * i / n, r, y) for i in range(n + 1)]

    def face(a, r, y, w, h, d, m, lean=0., bevel=.04, round_=.12):
        """A plate on the wall, square on to the middle of the room."""
        c = at(a, r, y); right = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))); inn = -at(a, 1).normalized(); up = (Vector((0, 1, 0)) + inn * lean).normalized(); out = right.cross(up) * -1
        if out.dot(inn) < 0: out = -out
        pts, rr = [], min(round_, w / 2, h / 2)
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(6):
                t = math.radians(a0 + 18 * i); pts.append((sx * (w / 2 - rr) + math.cos(t) * rr, sy * (h / 2 - rr) + math.sin(t) * rr))
        n = len(pts); V = [tuple(c + right * x + up * yy + out * d) for x, yy in pts] + [tuple(c + right * x + up * yy) for x, yy in pts]
        o = mesh("face", V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], m)
        if bevel: b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
        return o

    def rib(a, y, lit, r=7.7, top=2.7, H=6.5):
        """One blade: up from the floor, leaning out, then sweeping over your head into the ring of light."""
        spine = curve([at(a, r - .25, y), at(a + 1.2, r + .15, y + 2.2), at(a + 2.6, r - .35, y + 4.6), at(a + 4.5, r - 2.1, y + 6.1), at(a + 7, top, y + H)], 9); V = []
        for i, p in enumerate(spine):
            d = (spine[min(i + 1, len(spine) - 1)] - spine[max(i - 1, 0)]).normalized(); t = Vector((0, 1, 0)).cross(p - Vector((0, p.y, 0))).normalized(); n = d.cross(t).normalized(); w = .2 - .09 * i / len(spine); dd = .34 - .12 * i / len(spine)
            V += [tuple(p + t * sx * w * (1 if sn < 0 else .55) + n * sn * dd * (-1 if n.dot(Vector((p.x, 0, p.z))) > 0 else 1) * -1) for sx, sn in ((-1, -.5), (1, -.5), (1, .5), (-1, .5))]
        F = [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(len(spine) - 1) for q in range(4)] + [(3, 2, 1, 0), tuple(range(len(V) - 4, len(V)))]
        o = mesh("rib", V, F, "shell"); b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments, b.limit_method = .03, 2, "ANGLE"
        inner = [p - (Vector((p.x, 0, p.z)).normalized() * .24 if p.y < y + 5.3 else Vector((0, .2, 0))) for p in spine[2:-1]]
        rope(inner, .028, lit, 6)

    def room(i, skirt=2.2):
        """Floor, wall, ribs, ceiling, lift and ramp: the same bones in every room, a different colour of light."""
        y, g = i * STEP, f"glow_a{i}"
        lathe(0, 0, [(0, y), (3.1, y), (6.4, y), (9.8, y)], "terrazzo" if i != 1 else "carpet", 72, False)
        for r, w, m in ((3.1, .035, g), (6.55, .03, g), (4.8, .012, "shell2")): lathe(0, 0, [(r - w, y + .012), (r + w, y + .012)], m, 72)
        for q in range(24):
            a = q * 15 + 7.5; p, n = at(a, 3.35, y + .006), at(a, 6.4, y + .006); t = at(a + 90, .009); mesh("line", [tuple(p - t), tuple(p + t), tuple(n + t), tuple(n - t)], [(0, 1, 2, 3)], "shell2")
        # lower wall: folded panels whose openings swell and shrink as they go round
        if skirt:
            skin(lambda u, v: tuple(at(-24 + 228 * u, 7.75 + .16 * math.sin(math.pi * v), y + skirt * v)), 84, max(2, round(skirt * 1.5)), lambda u, v: .1 + .42 * (.5 + .5 * math.sin(u * 40 + v * 5) * math.cos(u * 17)), .11, "shell", -1)
            sheet(lambda u, v: tuple(at(-24 + 228 * u, 8.05, y + skirt * v)), 60, 2, "deep", 0, False); rope(arc(7.62, y + skirt + .05, -24, 204, 80), .045, g, 6); sheet(lambda u, v: tuple(at(-24 + 228 * u, 7.5 + .6 * v, y + skirt)), 60, 1, "shell", 0, False)
        for q in range(14): rib(-22 + q * 17, y, g if q % 2 else "glow_w")
        # windows between the ribs
        for q in range(13):
            a = -13.5 + q * 17
            for h in (3.55, 4.75): rope(arc(8.0, y + h, a - 7.5, a + 7.5, 6), .022, "shell2", 5)
        sheet(lambda u, v: tuple(at(-24 + 228 * u, 8.12, y + skirt + (6.2 - skirt) * v)), 60, 1, "clear", 0, False)
        # ceiling: rings stepping up to a ring of light
        for r0, r1, h in ((9.8, 7.4, 6.55), (7.4, 5.7, 6.75), (5.7, 4.2, 6.95), (4.2, 2.85, 7.15)):
            lathe(0, 0, [(r0, y + h), (r1, y + h), (r1, y + h + .2)][::-1], "deep" if r0 > 7 else "shell", 72, False); lathe(0, 0, [(r1 + .02, y + h - .015), (r1 + .09, y + h - .015)][::-1], g if r1 != 5.7 else "glow_w", 72, False)
        lathe(0, 0, [(2.85, y + 7.35), (0, y + 7.35)][::-1], "deep", 48); lathe(0, 0, [(2.72, y + 6.62), (2.86, y + 6.58), (2.9, y + 6.72), (2.74, y + 6.76), (2.72, y + 6.62)], "shell", 64); lathe(0, 0, [(2.6, y + 6.6), (2.72, y + 6.6)][::-1], "glow_w", 64)
        # glass lift on the left
        lx, lz = at(168, 6.15).x, at(168, 6.15).z
        lathe(lx, lz, [(1.05, y), (1.1, y + .05), (1.1, y + .24), (1.0, y + .3), (0, y + .3)], "shell", 40); lathe(lx, lz, [(1.0, y + .3), (1.0, y + 6.6)], "clear", 40)
        for h in (.36, 1.5, 2.7, 3.9, 5.1, 6.3): lathe(lx, lz, [(1.0, y + h - .035), (1.05, y + h), (1.0, y + h + .035)], g if h in (.36, 2.7, 5.1) else "shell2", 40)
        for q in range(4): p = Vector((lx + math.cos(q * math.pi / 2 + .5) * 1.03, 0, lz + math.sin(q * math.pi / 2 + .5) * 1.03)); tube((p.x, y + .3, p.z), (p.x, y + 7, p.z), .035, "shell2", 8)
        # a ramp that climbs the right-hand wall to the next room
        steps = 40; W = []
        for q in range(steps + 1):
            a = -20 + 74 * q / steps; h = y + .02 + 6.9 * (q / steps) ** 1.35; W.append((a, h))
        V = [tuple(at(a, r, h - d)) for a, h in W for r, d in ((5.85, 0), (7.25, 0), (7.25, .16), (5.85, .16))]; F = [(j * 4 + q, j * 4 + (q + 1) % 4, j * 4 + 4 + (q + 1) % 4, j * 4 + 4 + q) for j in range(steps) for q in range(4)]
        mesh("ramp", V, F, "shell"); rope([at(a, 5.83, h - .1) for a, h in W], .035, g, 6); rope([at(a, 5.9, h + .92) for a, h in W], .03, "shell2", 8)
        for q in range(0, steps + 1, 4): a, h = W[q]; tube(tuple(at(a, 5.9, h)), tuple(at(a, 5.9, h + .92)), .018, "shell2", 6)

    def bench(a, r, y, m):
        pts = arc(r, y, a - 13, a + 13, 14); inner = arc(r - .72, y, a - 13, a + 13, 14)[::-1]; slab([(p.x, p.z) for p in pts + inner], y + .22, y + .46, m, 0, .09); slab([(p.x, p.z) for p in arc(r - .08, y, a - 12, a + 12, 14) + arc(r - .62, y, a - 12, a + 12, 14)[::-1]], y, y + .22, "graphite", 0, .02)

    def plinth(p, y, h, g, r=.36):
        lathe(p.x, p.z, [(r + .08, y), (r + .1, y + .05), (r + .02, y + .11), (r - .07, y + .2), (r - .07, y + h - .16), (r + .03, y + h - .07), (r + .03, y + h), (0, y + h)], "shell", 36)
        for hh in (.12, h - .03): lathe(p.x, p.z, [(r + .02, y + hh - .014), (r + .055, y + hh), (r + .02, y + hh + .014)], g, 36)

    # ---- 0: the welcome hall --------------------------------------------
    room(0)
    for q in range(8):  # one plinth for each award; the page puts the trophy on it
        a = 34 + q * 16.; p = at(a, 5.0); plinth(p, 0, 1.02 + .16 * (1 - abs(q - 3.5) / 3.5), "glow_a0"); h = 1.02 + .16 * (1 - abs(q - 3.5) / 3.5)
        lathe(p.x, p.z, [(.3, h), (.3, h + .72), (.24, h + .9), (.12, h + 1.0), (0, h + 1.03)], "clear", 28)
    lathe(0, 0, [(1.35, 0), (1.42, .06), (1.36, .16), (.9, .24), (.72, .42), (.86, .6), (1.2, .7), (1.26, .8), (1.18, .88), (.98, .88), (.96, .82), (0, .82)], "shell", 56)
    for r, h in ((1.38, .1), (1.23, .8)): lathe(0, 0, [(r, h - .016), (r + .035, h), (r, h + .016)], "glow_a0", 56)
    lathe(0, 0, [(.95, .835), (.3, .835)][::-1], "glow_a0", 48)
    # reception desk: one ribbon that folds from counter to floor
    D = arc(3.95, 0, 196, 238, 20)
    for y0, y1, r0, r1, m in ((.0, 1.02, 3.75, 4.35, "shell"), (1.02, 1.1, 3.62, 4.45, "shell2")):
        slab([(q.x, q.z) for q in arc(r1, 0, 196, 238, 20) + arc(r0, 0, 196, 238, 20)[::-1]], y0, y1, m, 0, .05)
    rope(arc(3.7, .52, 197, 237, 20), .03, "glow_a0", 6); rope(arc(3.7, .28, 197, 237, 20), .014, "glow_w", 6)
    bench(318, 6.4, 0, "acc3")

    # ---- 1: the screening room ------------------------------------------
    y = STEP; room(1, 2.2)
    face(90, 6.55, y + 3.2, 3.5, 5.7, .22, "graphite", 0, .06, .26); face(90, 6.36, y + 3.2, 3.22, 5.42, .04, "screenback", 0, 0, .16)
    P = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for q in range(7): t = math.radians(a0 + 15 * q); P.append(Vector((sx * 1.5 + math.cos(t) * .26, y + 3.2 + sy * 2.6 + math.sin(t) * .26, -6.3)))
    rope(P + P[:1], .035, "glow_a1", 6)
    for s in (-1, 1):  # velvet that really hangs in folds
        def drape(u, v, s=s): a = 90 - s * (17.5 + 26 * u); r = 6.95 + .16 * math.sin(u * 58) * (.55 + .45 * v); return tuple(at(a, r, y + .05 + 6.2 * v))
        sheet(drape, 110, 5, "velvet", 0, True); rope([at(90 - s * (17.5 + 26 * q / 12), 6.72, y + 2.2) for q in range(13)], .05, "gold", 8)
    lathe(0, 0, [(0, y + .0), (0, y)], "carpet", 8)
    slab([(math.cos(t) * 3.4, -4.6 + math.sin(t) * 1.1) for t in (q * math.tau / 40 for q in range(40))], y, y + .28, "deep", 0, .05); rope([(math.cos(t) * 3.42, y + .22, -4.6 + math.sin(t) * 1.12) for t in (q * math.tau / 40 for q in range(41))], .022, "glow_a1", 6)
    for row, (r, n, up) in enumerate(((1.2, 5, 0.), (3.0, 7, .24), (4.8, 9, .48))):  # seats in curved rows, each a step up
        zc = -4.9
        if up:
            ring = [(math.cos(math.radians(a)) * (r + 4.65), zc + math.sin(math.radians(a)) * (r + 4.65)) for a in range(38, 143, 5)] + [(math.cos(math.radians(a)) * (r + 3.05), zc + math.sin(math.radians(a)) * (r + 3.05)) for a in range(142, 37, -5)]
            slab(ring, y, y + up, "carpet", 0, .02); rope([(math.cos(math.radians(a)) * (r + 3.04), y + up - .03, zc + math.sin(math.radians(a)) * (r + 3.04)) for a in range(38, 143, 5)], .018, "glow_a1", 6)
        for q in range(n):
            a = math.radians(90 + (q - (n - 1) / 2) * (58 / (r + 4.0))); R = r + 3.9; cx, cz = math.cos(a) * R, zc + math.sin(a) * R; t = a - math.pi / 2
            slab(plan(cx, cz, .8, .72, t, .5, 5), y + up + .24, y + up + .5, "velvet", 0, .08)
            f = Vector((math.cos(a), 0, math.sin(a))); s = Vector((-f.z, 0, f.x)); c = Vector((cx, y + up, cz)) + f * .36
            V = [tuple(c + s * (x * .42) + Vector((0, h, 0)) + f * (.06 * h + d)) for h in (.3, .75, 1.12, 1.24) for x, d in ((-1, 0), (-.8, .1), (0, .13), (.8, .1), (1, 0), (.8, -.05), (0, -.03), (-.8, -.05))]
            o = mesh("back", V, [(j * 8 + i, j * 8 + (i + 1) % 8, j * 8 + 8 + (i + 1) % 8, j * 8 + 8 + i) for j in range(3) for i in range(8)] + [tuple(range(24, 32)), tuple(range(7, -1, -1))], "velvet2", True); b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments, b.limit_method = .05, 2, "ANGLE"
            for d in (-1, 1): p = Vector((cx, y + up + .62, cz)) + s * d * .47; box(tuple(p), (.12, .08, .12), "shell2", .02); tube((p.x, y + up, p.z), (p.x, y + up + .6, p.z), .035, "graphite", 8)
    # popcorn stand
    p = at(20, 4.4); slab(plan(p.x, p.z, 1.2, .8, .5, .4, 5), y, y + .95, "velvet", 0, .06); slab(plan(p.x, p.z, 1.3, .9, .5, .4, 5), y + .95, y + 1.03, "shell", 0, .02); lathe(p.x, p.z, [(.4, y + 1.03), (.42, y + 1.75), (.3, y + 1.8), (0, y + 1.95)], "clear", 28); lathe(p.x, p.z, [(.46, y + 1.75), (.5, y + 1.8), (.3, y + 2.02), (0, y + 2.1)], "velvet", 28)
    for _ in range(70): a, r = rng.random() * math.tau, .34 * math.sqrt(rng.random()); ball((p.x + math.cos(a) * r, y + 1.1 + rng.random() * .3, p.z + math.sin(a) * r), .055, "cushion")

    # ---- 2: the cast gallery --------------------------------------------
    y = 2 * STEP; room(2, 1.2)
    for q in range(7):  # glass tubes; the page floats a portrait in each
        a = 36 + q * 18; p = at(a, 4.7); lathe(p.x, p.z, [(.66, y), (.7, y + .06), (.64, y + .16), (.54, y + .26), (.54, y + .42), (.61, y + .5), (0, y + .5)], "shell", 40); lathe(p.x, p.z, [(.58, y + .5), (.58, y + 3.0)], "clear", 40)
        lathe(p.x, p.z, [(.61, y + 3.0), (.66, y + 3.06), (.6, y + 3.24), (.34, y + 3.34), (0, y + 3.36)], "shell", 40)
        for h, r in ((.1, .7), (.5, .6), (3.0, .61)): lathe(p.x, p.z, [(r - .01, y + h - .016), (r + .03, y + h), (r - .01, y + h + .016)], "glow_a2" if h != .5 else "glow_w", 40)
        lathe(p.x, p.z, [(.5, y + .505), (.16, y + .505)][::-1], "glow_a2", 36); tube((p.x, y + 3.34, p.z), (p.x * 1.05, y + 6.5, p.z * 1.05), .06, "shell2", 10)
    for q in range(5): face(48 + q * 21, 7.5, y + 4.55, 1.9, 1.25, .08, "shell", .12, .03, .16); face(48 + q * 21, 7.41, y + 4.55, 1.74, 1.09, .02, "screenback", .12, 0, .12)
    lathe(0, 0, [(1.1, y), (1.14, y + .05), (1.1, y + .3), (.95, y + .42), (0, y + .42)], "acc2", 48); lathe(0, 0, [(1.11, y + .1), (1.15, y + .12), (1.11, y + .14)], "glow_a2", 48)
    bench(300, 6.2, y, "acc2"); bench(238, 6.2, y, "acc1")

    # ---- 3: the sky deck ------------------------------------------------
    y = 3 * STEP; room(3, .5)
    for r0, r1, y0, y1, m in ((2.35, 3.15, 0, .86, "shell"), (2.15, 3.3, .86, .95, "shell2")):  # a horseshoe desk
        slab([(q.x, q.z) for q in arc(r1, 0, 18, 162, 44) + arc(r0, 0, 18, 162, 44)[::-1]], y + y0, y + y1, m, 0, .05)
    rope(arc(3.2, y + .45, 19, 161, 44), .03, "glow_a3", 6); rope(arc(2.3, y + .1, 19, 161, 44), .03, "glow_a3", 6)
    for q, a in enumerate((38, 64, 90, 116, 142)):  # low glass panels on the desk
        face(a, 2.72, y + 1.12, .78, .36, .03, "screenlit" if False else "glow_a3" if q == 2 else "deep", -.5, 0, .06)
    slab([(math.cos(t) * 1.5, math.sin(t) * 1.5) for t in (q * math.tau / 44 for q in range(44))], y, y + .14, "deep", 0, .03); lathe(0, 0, [(1.5, y + .06), (1.54, y + .08), (1.5, y + .1)], "glow_a3", 44)
    # the director's chair
    lathe(0, .15, [(.42, y + .14), (.44, y + .18), (.1, y + .24), (.08, y + .52)], "graphite", 28); slab(plan(0, .15, .92, .86, 0, .55, 6), y + .52, y + .74, "acc1", 0, .09)
    sheet(lambda u, v: ((u - .5) * (.98 - .22 * v), y + .66 + 1.12 * v, .15 + .44 + .12 * v - .26 * abs(u - .5) ** 1.6 * 2), 14, 8, "acc1", 0, True).modifiers["solid"].thickness = .15
    for s in (-1, 1): box((s * .52, y + .96, .1), (.13, .09, .6), "shell", .035); tube((s * .5, y + .6, .2), (s * .52, y + .94, .2), .035, "shell2", 8)
    for a, h, w, t in ((90, 4.35, 3.5, 2.0), (57, 4.2, 2.3, 1.5), (123, 4.2, 2.3, 1.5), (31, 3.95, 1.9, 1.3), (149, 3.95, 1.9, 1.3)):  # the wall of screens, hung in the window
        face(a, 5.6, y + h, w + .14, t + .14, .1, "graphite", .16, .03, .16); face(a, 5.49, y + h, w, t, .02, "screenback", .16, 0, .12)
        for d in (-.32, .32): p = at(a + d * w * 8, 5.75, y + h + t / 2); tube(tuple(p), (p.x * .93, y + 6.9, p.z * .93), .022, "shell2", 6)
    bench(300, 6.3, y, "acc3"); bench(240, 6.3, y, "acc3")

    # ---- the city below --------------------------------------------------
    for q in range(150):
        a, r = rng.uniform(-30, 210), rng.uniform(26, 62); p = at(a, r); w, d = rng.uniform(2.2, 4.6), rng.uniform(2.2, 4.6); h = rng.uniform(9, 24) * (1.35 if r > 44 else .8) + (12 if rng.random() < .14 else 0)
        slab(plan(p.x, p.z, w, d, rng.random(), .3, 2), -16, h - 9, rng.choice(("city", "city2")), 0, 0)
        for _ in range(int(h * 1.3)):
            s = rng.choice((-1, 1)); b = -at(a, 1); c = Vector((p.x, 0, p.z)) + b * (d * .62) + Vector((-b.z, 0, b.x)) * rng.uniform(-w * .4, w * .4); yy = rng.uniform(-8, h - 9.5)
            v = Vector((-b.z, 0, b.x)) * .22; mesh("lamp", [tuple(c - v + Vector((0, yy, 0))), tuple(c + v + Vector((0, yy, 0))), tuple(c + v + Vector((0, yy + .34, 0))), tuple(c - v + Vector((0, yy + .34, 0)))], [(0, 1, 2, 3)], rng.choice(("warmlight", "warmlight", "glow_cyan", "glow_pink")))


def face_in(scene):
    """Every surface must face the person in the room, or it bakes black and disappears."""
    import bmesh
    for o in [o for o in scene.collection.objects if o.type == "MESH"]:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        if not bm.faces:
            bm.free(); continue
        X, Y, Z = ([v.co[i] for v in bm.verts] for i in range(3)); level = STEP * max(0, min(3, int((min(Z) + .3) // STEP)))
        middle = Vector((0, 0, level + 2.6)); wide = max(math.hypot(x, y) for x, y in zip(X, Y)) > 2.3
        centred = abs(sum(X) / len(X)) < 1 and abs(max(X) + min(X)) < 2 or max(math.hypot(x, y) for x, y in zip(X, Y)) > 6.9
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        opened = any(len(e.link_faces) == 1 for e in bm.edges)
        if max(Z) - min(Z) < .012:  # lines and rings lying on a floor or a ceiling
            up = sum(f.normal.z * f.calc_area() for f in bm.faces); flip = up < 0 if (min(Z) - level) < 4 else up > 0
        elif opened and wide and centred:  # each loose panel is judged on its own
            flip, left = False, set(bm.faces)
            while left:
                island, edge = [], [left.pop()]
                while edge:
                    f = edge.pop(); island.append(f)
                    for g in (g for e in f.edges for g in e.link_faces if g in left):
                        left.discard(g); edge.append(g)
                if sum(f.normal.dot((middle - f.calc_center_median()).normalized()) * f.calc_area() for f in island) < 0:
                    bmesh.ops.reverse_faces(bm, faces=island)
        elif len(bm.faces) == 1:
            flip = bm.faces[0].normal.dot(middle - bm.faces[0].calc_center_median()) < 0
        else:
            flip = False
        if flip:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free()


def light(scene, bpy, B, linear, hexrgb):
    """Evening through the glass, a warm key from the front, and each room washed in its own colour."""
    def lamp(at, power, size, color, aim):
        l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color = power, size, color
        o = bpy.data.objects.new("l", l); scene.collection.objects.link(o); o.location = B(at); o.rotation_euler = (B(aim) - B(at)).to_track_quat("-Z", "Y").to_euler()
    for i, c in enumerate(ACCENT):
        y, tone = i * STEP, [v for v in linear(hexrgb(c))[:3]]; dim = .55 if i == 1 else 1.
        lamp((2.5, y + 6.0, 5.2), 300 * dim, 3.2, (1, .84, .68), (0, y + .8, -2.5)); lamp((-4.5, y + 5.6, 3.4), 130 * dim, 2.6, (.62, .74, 1), (-2, y + 1, -3))
        for a in (30, 90, 150):
            r = math.radians(a); lamp((math.cos(r) * 5, y + .5, -math.sin(r) * 5), 210, 1.4, tone, (math.cos(r) * 7.6, y + 3.6, -math.sin(r) * 7.6)); lamp((math.cos(r) * 3.2, y + 6.4, -math.sin(r) * 3.2), 170 * dim, 1.6, (.95, .9, 1), (math.cos(r) * 5, y + .6, -math.sin(r) * 5))
