"""Both floors of the works, inside: the same shell, light and craft as the outside (tools/campus.py).

Three tiers of detail: big calm forms (ribs, curved wall, ceiling baffles), panel breaks, then small
machinery gathered where the work happens. Positions stay where the page and the agents expect them.
"""
import math
import random
from mathutils import Vector

rng = random.Random(5)
TINT = ("37d6ff", "ff3d9a", "ffc24b", "b085ff", "ff7a45", "7cf29a", "5f9bff", "48e0c2")


def make(k, upstairs):
    import campus
    kit = campus.build({**k, "ONLY_KIT": True, "L": -9.3, "R": k["END"] + 9.3, "TOP": 14.15})
    G = {**k, **kit}
    box, tube, ball, grid, link, mat = (G[n] for n in ("box", "tube", "ball", "grid", "link", "mat"))
    mesh, skin, sheet, plan, slab, lathe, pipe, tree, clump = (G[n] for n in ("mesh", "skin", "sheet", "plan", "slab", "lathe", "pipe", "tree", "clump"))
    GAP, COUNT, END = k["GAP"], k["COUNT"], k["END"]
    X0, X1 = -9., END + 9.
    for i, c in enumerate(TINT):
        mat(f"tint{i}", c, .5); mat(f"glow{i}", c, .4, emit=2.4)
    mat("cushion", "f2ede4", .9); mat("clear", "cfe6ff", .05); MATS_ = G["MATS"]["clear"].node_tree.nodes["Principled BSDF"]; MATS_.inputs["Alpha"].default_value = .13; mat("carpet", "2b3350", .95); mat("screenlit", "123a66", .3, emit=.9); mat("floorline", "aebbd0", .5); mat("night", "152a5c", .2, emit=.5); mat("warmlight", "ffdca8", .5, emit=2.2)

    def curve(points, n=10):
        P = [Vector(p) for p in points]; out = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
            for q in range(n):
                t = q / n; out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        return out + [P[-1]]

    def rope(points, r, m, seg=10, r2=None):
        """One continuous swept tube with rounded ends: no joints to see, and no hidden faces to draw."""
        P = [Vector(points[0])]
        for p in points[1:]:
            if (Vector(p) - P[-1]).length > .004: P.append(Vector(p))
        if len(P) < 2: return None
        closed = (P[0] - P[-1]).length < .01 and len(P) > 3; seg = max(4, seg if r > .03 else min(seg, 6)); V, F = [], []; side = None
        if closed: P = P[:-1]
        n = len(P)
        for i, p in enumerate(P):
            d = ((P[(i + 1) % n] if closed or i < n - 1 else p) - (P[i - 1] if closed or i else p)).normalized()
            side = d.orthogonal().normalized() if side is None else (side - d * side.dot(d)).normalized(); up = d.cross(side)
            w = r + ((r2 or r) - r) * i / max(1, n - 1); V += [tuple(p + (side * math.cos(q * math.tau / seg) + up * math.sin(q * math.tau / seg)) * w) for q in range(seg)]
        for i in range(n if closed else n - 1):
            j, twist = (i + 1) % n, 0
            if closed and j == 0:  # line the seam up with where it began
                twist = min(range(seg), key=lambda t: (Vector(V[i * seg]) - Vector(V[t])).length)
            F += [(i * seg + q, i * seg + (q + 1) % seg, j * seg + (q + 1 + twist) % seg, j * seg + (q + twist) % seg) for q in range(seg)]
        if not closed:
            for i, s in ((0, -1), (n - 1, 1)):
                d = (P[-1] - P[-2] if s > 0 else P[1] - P[0]).normalized() * s; w = (r2 or r) if s > 0 else r; V.append(tuple(P[i] + d * w * .45)); c = len(V) - 1
                F += [(i * seg + (q + 1) % seg, i * seg + q, c) if s < 0 else (i * seg + q, i * seg + (q + 1) % seg, c) for q in range(seg)]
        return mesh("rope", V, F, m, True)

    def pill(cx, cy, w, h, z, d, m, r=None, n=8, bevel=.02):
        """A rounded plate standing upright, facing the room."""
        r = min(w, h) / 2 * .98 if r is None else min(r, min(w, h) / 2 * .98); pts = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(n + 1):
                a = math.radians(a0 + 90 * i / n); pts.append((cx + sx * (w / 2 - r) + math.cos(a) * r, cy + sy * (h / 2 - r) + math.sin(a) * r))
        c = len(pts); o = mesh("pill", [(x, y, z + d) for x, y in pts] + [(x, y, z) for x, y in pts], [tuple(range(c)), tuple(range(2 * c - 1, c - 1, -1))] + [((i + 1) % c, i, c + i, c + (i + 1) % c) for i in range(c)], m)
        if bevel: b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
        return o

    def hoop(cx, cy, cz, r, w, m, axis="z", seg=40, a0=0, a1=math.tau, squash=1.):
        f = {"z": lambda a: (cx + math.cos(a) * r, cy + math.sin(a) * r * squash, cz), "y": lambda a: (cx + math.cos(a) * r, cy, cz + math.sin(a) * r * squash), "x": lambda a: (cx, cy + math.sin(a) * r * squash, cz + math.cos(a) * r)}[axis]
        rope([Vector(f(a0 + (a1 - a0) * i / seg)) for i in range(seg + 1)], w, m, 10)

    # ---- shell -----------------------------------------------------------
    grid(X0, X1, 230, 7, -6.4, 56, lambda x, z: (x, 0, z), "floor")
    for i in range(int((X1 - X0) / 2.6) + 1):  # panel breaks laid into the floor
        if not upstairs: box((X0 + i * 2.6, .004, .3), (.03, .012, 13.4), "darksteel", 0)
    if not upstairs:
        for z in (2.35, 4.9): box(((X0 + X1) / 2, .006, z), (X1 - X0, .012, .03), "darksteel", 0)
        for z, m in ((-.42, "glow_cyan"), (2.35, "glow_cyan")): box(((X0 + X1) / 2, .014, z), (X1 - X0, .02, .05), m, 0)
        x = X0  # chevrons on the driving lane
        while x < X1:
            link("chev", [(x, .013, 3.3), (x + .4, .013, 3.3), (x + .75, .013, 3.62), (x + .4, .013, 3.94), (x, .013, 3.94), (x + .35, .013, 3.62)], [(5, 2, 1, 0), (4, 3, 2, 5)], "hazardpaint"); x += 1.3
    # lower wall: a sculpted panel skin with a cove of light above it
    ripple = lambda u, v: .04 + .4 * (.5 + .5 * math.sin(u * 60 + v * 4) * math.cos(u * 23))
    skin(lambda u, v: (X0 + (X1 - X0) * u, 1.86 * v, -6.12 - .16 * math.sin(math.pi * v)), 120, 3, ripple, .12, "shell", 1)
    grid(X0, X1, 40, 0, 1.9, 2, lambda x, y: (x, y, -6.26), "graphite")
    box(((X0 + X1) / 2, 1.96, -6.02), (X1 - X0, .14, .5), "shell", .05)
    tube((X0, 2.06, -5.86), (X1, 2.06, -5.86), .04, "glow_pink", 6)
    grid(X0, X1, 60, 1.9, 7, 6, lambda x, y: (x, y, -6.36), "graphite")
    for i in range(-1, COUNT + 1):  # one great rounded window behind every station
        cx = i * GAP
        pill(cx, 4.02, 4.0, 3.5, -6.33, .12, "shell", .9, bevel=.04); pill(cx, 4.02, 3.68, 3.18, -6.24, .05, "night", .76, bevel=0)
        for dx in (-.62, .62): box((cx + dx, 4.02, -6.16), (.05, 3.16, .06), "shell2", 0)
        box((cx, 4.75, -6.16), (3.64, .05, .06), "shell2", 0)
        if 0 <= i < COUNT:
            pts = []
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for q in range(7): a = math.radians(a0 + 15 * q); pts.append(Vector((cx + sx * (2.0 - .9) + math.cos(a) * .9, 4.02 + sy * (1.75 - .9) + math.sin(a) * .9, -6.17)))
            rope(pts + pts[:1], .028, f"glow{i}", 6)
        # far towers with lit windows, so there is a world outside
        for q in range(4):
            h = rng.uniform(.5, 1.9); wx = cx - 1.3 + q * .85; box((wx, 2.5 + h / 2, -6.185), (.5, h, .01), "blue", 0)
            for a in range(int(h / .2)):
                if rng.random() < .6: box((wx + rng.choice((-.12, .1)), 2.6 + a * .2, -6.178), (.09, .06, .01), "warmlight", 0)
    for i in range(-2, COUNT + 1):  # ribs sweep from the floor up into the ceiling, a line of light on each
        x = i * GAP + GAP / 2 + (.0 if -2 < i < COUNT else 0)
        if not X0 < x < X1: continue
        spine = curve([(x, 0, -5.55), (x, 2.4, -5.95), (x, 5.0, -5.6), (x, 6.35, -3.9), (x, 6.62, -.8), (x, 6.66, 2.6)], 9)
        for a, b in zip(spine, spine[1:]):
            d = (b - a).normalized(); n = Vector((0, -d.z, d.y)); V = []
            for p in (a, b):
                for sx, sn in ((-.19, -.16), (.19, -.16), (.12, .2), (-.12, .2)): V.append(tuple(p + Vector((sx, 0, 0)) + n * -sn))
            mesh("rib", V, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "shell")
        rope([p + Vector((0, -.02, .0)) + Vector((0, -.17 if p.y > 5.6 else 0, .19 if p.y < 6.4 else 0)) for p in spine[4:]], .032, "glow_cyan", 6)
        box((x, .12, -5.5), (.62, .24, .55), "graphite", .06)
    # ceiling: baffles that rise and fall like the roof, linear lights between them, services above
    grid(X0, X1, 40, -6.3, 3.4, 6, lambda x, z: (x, 6.98, z), "graphite")
    x = X0 + .3; q = 0
    while x < X1:
        if abs(((x + GAP / 2) % GAP) - 0) > .35 and abs(((x + GAP / 2) % GAP) - GAP) > .35:
            wave = lambda z: 6.42 + .2 * math.sin(x * .55 + z * .9); prev = None; V = []
            for s in range(13):
                z = -4.2 + s * .5; V += [(x - .035, wave(z), z), (x + .035, wave(z), z), (x + .035, 6.95, z), (x - .035, 6.95, z)]
            mesh("baffle", V, [(3, 2, 1, 0), (48, 49, 50, 51)] + [(s * 4 + a, s * 4 + (a + 1) % 4, s * 4 + 4 + (a + 1) % 4, s * 4 + 4 + a) for s in range(12) for a in range(4)], "shell")
        x += .52; q += 1
    for i in range(COUNT):
        for dx in (-1.3, 1.3): box((i * GAP + dx, 6.36, -1.1), (.12, .07, 4.4), "lamp", .02); box((i * GAP + dx, 6.42, -1.1), (.24, .08, 4.6), "graphite", .02)
    for z, r, m in ((-5.0, .2, "shell2"), (-4.66, .09, "orange"), (-4.45, .07, "teal")):
        tube((X0, 5.95 + (.1 if r < .1 else 0), z), (X1, 5.95 + (.1 if r < .1 else 0), z), r, m, 16)
        x = X0 + 1
        while x < X1: tube((x - .05, 5.95 + (.1 if r < .1 else 0), z), (x + .05, 5.95 + (.1 if r < .1 else 0), z), r * 1.25, "graphite", 16); x += 2.6

    # ---- things used on both floors ---------------------------------------
    def desk(x, i):
        """A floating rounded worktop on one curved leg, a wide curved screen, keyboard, mug and a lamp."""
        top = plan(x, -.95, 2.15, .86, 0, .7, 6); slab(top, 1.02, 1.1, "shell", 0, .025); slab(top, .985, 1.02, "graphite", -.04, 0)
        for dx in (-.78, .78):
            leg = curve([(x + dx, 1.0, -.95), (x + dx * 1.04, .55, -1.12), (x + dx * 1.1, .05, -.95)], 6); rope(leg, .055, "shell2", 12); box((x + dx * 1.1, .03, -.95), (.12, .05, .74), "graphite", .02)
        P = [(x + .3 + math.sin(a) * 1.5 * .62, -1.42 + math.cos(a) * .35 - .02) for a in (-.75 + 1.5 * q / 14 for q in range(15))]
        P = [(x + .3 + (q - 7) / 7 * .64, -1.24 + .16 * ((q - 7) / 7) ** 2) for q in range(15)]
        for (a, za), (b, zb) in zip(P, P[1:]):
            mesh("scr", [(a, 1.27, za), (b, 1.27, zb), (b, 1.79, zb), (a, 1.79, za)], [(0, 1, 2, 3)], "screenlit"); mesh("scrb", [(a, 1.24, za - .04), (b, 1.24, zb - .04), (b, 1.82, zb - .04), (a, 1.82, za - .04)], [(3, 2, 1, 0)], "shell2")
            for y in (1.255, 1.805): tube((a, y, za - .02), (b, y, zb - .02), .022, "shell2", 6)
        for s in (0, -1): tube((P[s][0], 1.25, P[s][1] - .02), (P[s][0], 1.81, P[s][1] - .02), .022, "shell2", 6)
        for q in range(5): box((x + .3 - .42 + rng.uniform(0, .1), 1.7 - q * .085, -1.19), (rng.uniform(.2, .55), .028, .004), (f"glow{i}", "floorline")[q % 2], 0)
        lathe(x + .3, -1.26, [(.17, 1.1), (.17, 1.12), (.03, 1.14), (.03, 1.3)], "shell2", 20)
        slab(plan(x - .5, -.8, .62, .22, 0, .5, 4), 1.1, 1.135, "graphite", 0, .01)
        for r in range(3):
            for c in range(10): box((x - .76 + c * .057, 1.142, -.87 + r * .065), (.045, .014, .05), "cushion" if (r + c) % 7 else f"tint{i}", .004)
        lathe(x + .84, -.74, [(.055, 1.1), (.06, 1.22), (.05, 1.22), (.046, 1.12), (0, 1.12)], f"tint{i}", 18); hoop(x + .905, 1.16, -.74, .035, .011, f"tint{i}", "z", 14)
        arm = [Vector(p) for p in ((x - .98, 1.1, -1.15), (x - 1.02, 1.55, -1.2), (x - .72, 1.78, -1.05))]; rope(arm, .016, "graphite", 8); lathe(x - .7, -1.03, [(.02, 1.81), (.1, 1.72), (.095, 1.715), (0, 1.76)], f"tint{i}", 18); ball((x - .7, 1.735, -1.03), .035, "lamp")

    def core(x, z, i=0, h=2.5):
        """Energy column: a machined base, clear tube, stacked field rings and a twin helix of light."""
        g = f"glow{i % COUNT}"
        lathe(x, z, [(.5, 0), (.52, .05), (.5, .14), (.38, .2), (.36, .42), (.42, .5), (.4, .58)], "shell", 36); hoop(x, .1, z, .515, .018, g, "y", 32); hoop(x, .46, z, .425, .014, "glow_cyan", "y", 32)
        for q in range(12): a = q * math.tau / 12; box((x + math.cos(a) * .375, .31, z + math.sin(a) * .375), (.05, .16, .05), "graphite", .012)
        tube((x, .56, z), (x, h, z), .3, "clear", 26)
        for y in (.95, 1.5, 2.05): lathe(x, z, [(.3, y - .05), (.37, y - .035), (.37, y + .035), (.3, y + .05)], "shell2", 30); hoop(x, y, z, .375, .01, g, "y", 28)
        for w in (0, math.pi): rope([Vector((x + math.cos(q * .42 + w) * .17, .6 + (h - .65) * q / 44, z + math.sin(q * .42 + w) * .17)) for q in range(45)], .026, g if w else "glow_cyan", 6)
        tube((x, .58, z), (x, h, z), .05, "lamp", 10)
        lathe(x, z, [(.4, h - .02), (.42, h + .06), (.36, h + .22), (.2, h + .3), (0, h + .3)], "shell", 32)
        for w in (.6, 2.7, 4.8): rope(curve([(x + math.cos(w) * .22, h + .24, z + math.sin(w) * .22), (x + math.cos(w) * .4, h + .7, z - .1), (x + math.cos(w) * .2, 4.4, z - .35), (x + math.cos(w) * .15, 5.85, -5.0)], 7), .035, "graphite", 8)

    def dock(x, z, i=0):
        """A charging dock with a little service robot parked on it."""
        g = f"glow{i % COUNT}"; slab(plan(x, z, 1.5, .8, 0, .9, 8), 0, .05, "graphite", 0, .01); P = [Vector((a, .055, b)) for a, b in plan(x, z, 1.4, .7, 0, .9, 8)]; rope(P + P[:1], .012, g, 6)
        slab(plan(x - .12, z, .82, .5, 0, .85, 8), .09, .34, "shell", 0, .09); slab(plan(x - .12, z, .6, .34, 0, .85, 8), .33, .37, "graphite", 0, .015); lathe(x - .02, z, [(.12, .36), (.12, .42), (.09, .46), (0, .47)], "shell2", 22); hoop(x - .02, .4, z, .122, .008, "glow_cyan", "y", 22)
        box((x + .285, .24, z), (.03, .08, .3), "night", .01); box((x + .3, .24, z), (.01, .02, .22), "glow_cyan", 0)
        for dx in (-.4, .14):
            for dz in (-.24, .24): tube((x + dx, .1, z + dz - .035), (x + dx, .1, z + dz + .035), .09, "graphite", 18)
        box((x - .66, .2, z), (.12, .34, .42), "shell2", .04); box((x - .595, .24, z), (.012, .12, .24), g, 0)

    def projector(x, z, i=0):
        """A round table that throws up a slowly turning model of the building."""
        g = f"glow{i % COUNT}"; lathe(x, z, [(.4, 0), (.42, .05), (.16, .14), (.14, .52), (.3, .62), (.62, .68), (.66, .74), (.62, .8), (.5, .8), (.48, .76), (0, .76)], "shell", 40); hoop(x, .8, z, .56, .016, g, "y", 40); lathe(x, z, [(.47, .765), (0, .765)], "night", 36)
        for q, (r, y) in enumerate(((.44, .86), (.36, .98), (.27, 1.12), (.16, 1.28))): hoop(x, y, z, r, .008, "glow_cyan" if q % 2 else g, "y", 32)
        for q in range(9): h = .1 + .38 * abs(math.sin(q * 2.1)); a = q * 2.4; r = .06 + .032 * q; box((x + math.cos(a) * r, .82 + h / 2, z + math.sin(a) * r), (.05, h, .05), "glow_cyan" if q % 3 else g, 0)

    def partition(gx, i):
        """A curved glass screen in a white frame between two stations, with a planted base."""
        frame = curve([(gx, .12, -.35), (gx, 1.55, -.42), (gx, 1.95, -.95), (gx, 1.98, -2.6), (gx, 1.95, -3.2), (gx, .12, -3.55)], 7); rope(frame, .05, "shell", 10); rope([p + Vector((0, -.09, 0)) for p in frame[6:-6]], .014, f"glow{max(0, min(COUNT - 1, i))}", 6)
        mesh("pane", [tuple(p) for p in frame], [tuple(range(len(frame)))], "clear")
        slab(plan(gx, -1.95, .42, 3.4, 0, .9, 5), 0, .26, "shell", 0, .05)
        for dx, m in ((-.1, f"glow{max(0, i)}"), (.1, "glow_cyan")): tube((gx + dx, .33, -3.35), (gx + dx, .33, -.55), .045, "clear", 14); tube((gx + dx, .33, -3.35), (gx + dx, .33, -.55), .02, m, 8)
        for q in range(8): box((gx, .33, -3.3 + q * .386), (.34, .14, .06), "shell2", .02)

    def robot(x, z, m="orange", pose=0, s=1.):
        """A six-axis arm: turned base, fat joints, cables along the back, a two-finger hand."""
        lathe(x, z, [(.44 * s, 0), (.46 * s, .08), (.34 * s, .16), (.3 * s, .42 * s), (.34 * s, .5 * s)], "graphite", 32); hoop(x, .1, z, .46 * s, .018, "glow_cyan", "y", 28)
        J = [Vector((x, .62 * s, z)), Vector((x + (.12 - pose * .3) * s, 1.75 * s, z - .05)), Vector((x + (.95 - pose * .5) * s, 2.2 * s, z + .4 * s)), Vector((x + (1.25 - pose * .4) * s, 1.62 * s, z + .6 * s))]
        for (a, b), r in zip(zip(J, J[1:]), (.17, .13, .09)):
            tube(tuple(a), tuple(b), r * s, m, 18, r * .78 * s); d = (b - a).normalized(); tube(tuple(a + d * .2 * s), tuple(a + d * .27 * s), r * 1.12 * s, "shell", 18)
        for a, r in zip(J, (.25, .21, .17, .12)): tube(tuple(a - Vector((.2 * s * r / .2, 0, 0)) * .9), tuple(a + Vector((.2 * s * r / .2, 0, 0)) * .9), r * s, "shell", 24); tube(tuple(a - Vector((r * s * .95, 0, 0))), tuple(a + Vector((r * s * .95, 0, 0))), r * .55 * s, "graphite", 20)
        rope(curve([J[0] + Vector((0, 0, -.24 * s)), (J[0] + J[1]) / 2 + Vector((-.05, 0, -.3 * s)), J[1] + Vector((0, .2 * s, -.2 * s)), (J[1] + J[2]) / 2 + Vector((0, .24 * s, 0)), J[2] + Vector((0, .16 * s, 0))], 6), .025 * s, "graphite", 7)
        e = J[-1]; box((e.x, e.y - .14 * s, e.z), (.2 * s, .08 * s, .14 * s), "graphite", .02)
        for d in (-.07, .07): box((e.x + d * s, e.y - .28 * s, e.z), (.03 * s, .22 * s, .08 * s), "shell2", .01)

    def cabinet(x, z, w, h, m="shell", rows=6, glow="glow_cyan"):
        """Server and control cabinet: rounded body, vents, drawer fronts, status lights."""
        box((x, h / 2 + .06, z), (w, h, .62), m, .07); box((x, .03, z), (w * .86, .06, .5), "graphite", 0)
        box((x, h / 2 + .06, z + .305), (w * .84, h * .88, .03), "graphite", .03)
        for q in range(rows):
            y = .22 + (q + .5) * (h * .8) / rows; box((x, y, z + .33), (w * .74, h * .8 / rows * .72, .03), "darksteel", .008)
            for a in range(4): box((x - w * .26 + a * .055, y, z + .35), (.03, .022, .012), (glow, "glow_green", "glow_pink")[(a * q + a) % 3], 0)
            for a in range(3): box((x + w * .18, y - .03 + a * .03, z + .35), (w * .26, .01, .01), "black", 0)

    def books(x, z, y, w):
        u = 0
        while u < w - .06:
            t, h = rng.uniform(.045, .1), rng.uniform(.24, .4); box((x + u + t / 2, y + h / 2, z), (t * .92, h, .26), rng.choice(("red", "teal", "yellow", "cushion", "blue", "orange", "tint3")), .012); u += t + .004
            if rng.random() < .1: u += .12

    def shelves(x, z, w=1.7, h=2.6):
        """Bent-ply shelving: one ribbon that runs up the side and folds across."""
        n = 4; ribbon = []
        for q in range(n):
            y = .3 + q * h / n; l, r = x - w / 2, x + w / 2; ribbon += [(l, y, z), (r, y, z)] if q % 2 == 0 else [(r, y, z), (l, y, z)]
        for a, b in zip(ribbon, ribbon[1:]): box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (abs(b[0] - a[0]) + .07, abs(b[1] - a[1]) + .07, .36), "shell2", .03)
        for q in range(n): y = .3 + q * h / n + .035; books(x - w / 2 + .1, z, y, w - .2 - rng.uniform(0, .4)); tube((x - w / 2 + .05, y + .52, z + .15), (x + w / 2 - .05, y + .52, z + .15), .012, "warmlight", 5) if q < n - 1 else None

    def crate(x, y, z, s, m="orange"):
        box((x, y + s / 2, z), (s, s, s), m, .05)
        for d in (-.3, 0, .3): box((x + d * s, y + s / 2, z + s / 2 + .008), (.05 * s, s * .8, .02), "graphite", .005)
        for a in (-1, 1):
            for b in (0, 1): box((x + a * s * .46, y + .04 + b * (s - .08), z + s * .46), (.09 * s, .09 * s, .09 * s), "shell2", .01)

    # ---- downstairs: the line ----------------------------------------------
    def conveyor():
        """The line: a white rounded chassis with glowing lips, twin-leg pedestals and drives you can see."""
        l, r = -2.35, END + 2.35
        for z, s in ((.31, -1), (1.49, 1)):
            box(((l + r) / 2, .84, z), (r - l, .24, .13), "shell", .055); box(((l + r) / 2, .7, z), (r - l, .09, .08), "graphite", .02)
            tube((l, .985, z), (r, .985, z), .022, "glow_pink", 8); tube((l, .74, z + s * .075), (r, .74, z + s * .075), .014, "glow_cyan", 6)
        box(((l + r) / 2, .8, .9), (r - l, .12, 1.08), "graphite", 0)
        for x in (l, r): tube((x, .84, .28), (x, .84, 1.52), .13, "shell2", 24); tube((x, .84, .2), (x, .84, 1.6), .06, "orange", 18)
        x = -1.75
        while x < END + 2.2:
            for z in (.42, 1.38): rope(curve([(x, .76, z), (x, .42, z + (.05 if z > 1 else -.05)), (x, .05, z + (.16 if z > 1 else -.16))], 5), .06, "shell", 12, .085)
            box((x, .04, .9), (.3, .07, 1.5), "graphite", .025); tube((x, .4, .42), (x, .4, 1.38), .035, "shell2", 10); x += 2.6
        for i in range(COUNT):
            x = i * GAP + 1.9; box((x, .56, 1.6), (.66, .34, .3), "graphite", .07); tube((x - .33, .56, 1.6), (x - .5, .56, 1.6), .12, "shell2", 20)
            for q in range(6): box((x - .2 + q * .07, .56, 1.755), (.03, .22, .015), "shell2", 0)
            ball((x + .24, .66, 1.75), .035, "glow_green"); rope(curve([(x + .33, .56, 1.6), (x + .6, .4, 1.62), (x + .75, .7, 1.52)], 6), .022, "orange", 8)

    def stage_pad(x, i):
        """A low rounded plinth marks each station, ringed in its own colour."""
        pts = plan(x, -2.0, 4.1, 3.1, 0, .35, 8); slab(pts, .0, .035, "graphite", 0, 0); slab(pts, .03, .05, "carpet" if upstairs else "darksteel", -.03, 0)
        P = [Vector((a, .05, b)) for a, b in pts]; rope(P + P[:1], .016, f"glow{i}", 6)

    def ground():
        conveyor()
        for i in range(COUNT):
            x = i * GAP; stage_pad(x, i); desk(x, i)
            if i == 0:  # research: a data globe in gimbal rings, a wall of books, a dish
                shelves(x - 1.4, -4.75, 1.5); cx, cz = x + .65, -4.35
                lathe(cx, cz, [(.62, 0), (.62, .16), (.42, .26), (.2, .5), (.24, .62)], "shell", 36); hoop(cx, .2, cz, .56, .022, "glow_cyan", "y")
                ball((cx, 1.55, cz), .52, "night") if 0 else lathe(cx, cz, [(.56 * math.cos(a), 1.55 + .56 * math.sin(a)) for a in (-math.pi / 2 + math.pi * q / 18 for q in range(19))], "night", 36)
                for q in range(5): a = -1.05 + q * .52; hoop(cx, 1.55 + .575 * math.sin(a), cz, .575 * math.cos(a), .009, "glow_cyan", "y", 36)
                for q in range(6):
                    a = q * math.pi / 6; rope([Vector((cx + .575 * math.cos(t) * math.cos(a), 1.55 + .575 * math.sin(t), cz + .575 * math.cos(t) * math.sin(a))) for t in (math.tau * s / 36 for s in range(37))], .007, "glow_cyan", 5)
                hoop(cx, 1.55, cz, .74, .035, "shell", "z"); hoop(cx, 1.55, cz, .84, .03, "orange", "y"); hoop(cx, 1.55, cz, .92, .028, "shell2", "x")
                rope([Vector((cx - .92, 1.55, cz)), Vector((cx - .7, .8, cz)), Vector((cx - .2, .55, cz))], .04, "shell", 10); rope([Vector((cx + .92, 1.55, cz)), Vector((cx + .7, .8, cz)), Vector((cx + .2, .55, cz))], .04, "shell", 10)
            elif i == 1:  # script: the giant typewriter, properly built
                cx, cz = x, -4.4; pts = plan(cx, cz, 2.7, 1.55, 0, .45, 8); slab(pts, .1, .62, "orange", 0, .1); slab(plan(cx, cz - .16, 2.5, 1.2, 0, .45, 8), .6, .98, "orange", 0, .12); slab(plan(cx, cz - .3, 2.2, .85, 0, .5, 8), .95, 1.18, "shell", 0, .07)
                for dx in (-1.1, 1.1):
                    for dz in (-.5, .5): lathe(cx + dx, cz + dz, [(.13, 0), (.13, .11), (.09, .12)], "graphite", 16)
                for r in range(3):
                    for q in range(11): kx, kz, ky = cx - 1.02 + q * .2 + .05 * (r % 2), cz + .68 - r * .19, .66 + r * .1; tube((kx, ky - .05, kz), (kx, ky + .06, kz), .02, "graphite", 6); lathe(kx, kz, [(.07, ky + .05), (.078, ky + .08), (.066, ky + .1), (0, ky + .09)], "cushion" if (q + r) % 5 else "tint1", 14)
                tube((cx - 1.42, 1.42, cz - .22), (cx + 1.42, 1.42, cz - .22), .16, "graphite", 28)
                for s in (-1, 1): tube((cx + s * 1.42, 1.42, cz - .22), (cx + s * 1.6, 1.42, cz - .22), .13, "shell2", 24); tube((cx + s * 1.18, 1.42, cz - .22), (cx + s * 1.24, 1.42, cz - .22), .2, "shell", 24)
                page = curve([(0, 1.36, cz - .4), (0, 1.62, cz - .34), (0, 2.3, cz - .42), (0, 2.95, cz - .6), (0, 3.15, cz - .85)], 6)
                for a, b in zip(page, page[1:]): mesh("page", [(cx - .8, a.y, a.z), (cx + .8, a.y, a.z), (cx + .8, b.y, b.z), (cx - .8, b.y, b.z)], [(0, 1, 2, 3), (3, 2, 1, 0)], "cushion")
                for q in range(9): y = 1.78 + q * .125; z = cz - .335 - max(0, y - 1.9) * .19; box((cx - .1 * (q % 3), y, z), (1.25 - .22 * (q % 3), .035, .012), "graphite" if q else "tint1", 0)
                for q in range(15): a = math.pi * (.18 + .64 * q / 14); tube((cx, 1.16, cz + .05), (cx + math.cos(a) * .55, 1.16 + math.sin(a) * .1, cz + .05 - math.sin(a) * .28), .012, "shell2", 5)
            elif i == 2:  # storyboard: a curved gallery of lit frames and a light table
                for r in range(2):
                    for q in range(4):
                        a = -.62 + q * .413; cx, cz = x + math.sin(a) * 2.6, -5.25 + (1 - math.cos(a)) * 2.4; y = 2.62 - r * 1.02; c, s = math.cos(a * .9), math.sin(a * .9)
                        def plate(w, h, d0, m, dx=0., dy=0.): mesh("frame", [(cx + (dx + ux * w / 2) * c - 0, y + dy + uy * h / 2, cz + (dx + ux * w / 2) * -s * -1 * .9 + d0) for ux, uy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], m)
                        plate(.94, .84, 0, "shell"); plate(.84, .74, .02, ("night", "tint2", "tint0", "tint1", "tint5", "night", "tint4", "tint3")[r * 4 + q])
                        if (q + r) % 2: plate(.84, .24, .03, "tint5", 0, -.25); plate(.2, .3, .04, "cushion", .1, -.1)
                        else: plate(.3, .44, .03, "cushion", -.14, -.12); plate(.16, .16, .04, "warmlight", .26, .2)
                rope([Vector((x + math.sin(a) * 2.6, 3.16, -5.2 + (1 - math.cos(a)) * 2.4)) for a in (-.86 + 1.72 * q / 24 for q in range(25))], .05, "shell", 10); rope([Vector((x + math.sin(a) * 2.6, 3.09, -5.1 + (1 - math.cos(a)) * 2.4)) for a in (-.86 + 1.72 * q / 24 for q in range(25))], .022, "warmlight", 6)
                for a in (-.84, .84): rope([Vector((x + math.sin(a) * 2.6, 3.16, -5.2 + (1 - math.cos(a)) * 2.4)), Vector((x + math.sin(a) * 2.66, 0, -5.1 + (1 - math.cos(a)) * 2.4))], .05, "shell", 10)
                pts = plan(x, -3.95, 1.9, .8, 0, .6, 6); slab(pts, .72, .84, "shell", 0, .03); slab(pts, .83, .85, "warmlight", -.09, 0); lathe(x, -3.95, [(.42, 0), (.42, .06), (.14, .12), (.12, .72)], "graphite", 24)
                for q in range(5): slab(plan(x - .62 + q * .31, -3.95 + rng.uniform(-.1, .1), .25, .36, rng.uniform(-.3, .3), .1, 2), .855, .862, rng.choice(("tint0", "tint1", "tint2", "cushion")), 0, 0)
            elif i == 3:  # quality check: a scanner ring round the belt and a robot that picks
                hoop(x + .9, 1.42, .9, 1.02, .16, "shell", "x", 44); hoop(x + .78, 1.42, .9, .98, .03, "glow_green", "x", 44); hoop(x + 1.02, 1.42, .9, .98, .03, "glow_green", "x", 44)
                for q in range(16): a = q * math.tau / 16; box((x + .9, 1.42 + math.sin(a) * 1.18, .9 + math.cos(a) * 1.18), (.2, .1, .1), "graphite", .02)
                for z in (-.16, 1.96): box((x + .9, .3, z), (.52, .6, .34), "graphite", .08); ball((x + .9, .64, z), .06, "glow_green")
                robot(x - 1.5, -4.1, "teal"); cabinet(x + 1.35, -4.75, .8, 2.1, glow="glow_green"); cabinet(x + .45, -4.75, .8, 1.6, glow="glow_green")
                hoop(x - .4, .3, -4.4, .32, .05, "shell2", "y"); 
                for q in range(3): crate(x - .55 + q * .42, .0, -4.5 - .1 * q, .38, ("tint3", "tint5", "orange")[q])
            elif i == 4:  # filming: a curved LED wall, a camera on a crane, soft light
                n = 26
                for q in range(n):
                    a0, a1 = -1.02 + 2.04 * q / n, -1.02 + 2.04 * (q + 1) / n; f = lambda a, r: (x + math.sin(a) * r * 1.02, -3.55 - math.cos(a) * r * .86 + .35)
                    (xa, za), (xb, zb) = f(a0, 2.05), f(a1, 2.05); (xc, zc), (xd, zd) = f(a0, 2.2), f(a1, 2.2)
                    mesh("led", [(xa, .16, za), (xb, .16, zb), (xb, 3.1, zb), (xa, 3.1, za)], [(0, 1, 2, 3)], "green"); mesh("ledb", [(xc, .1, zc), (xd, .1, zd), (xd, 3.2, zd), (xc, 3.2, zc)], [(3, 2, 1, 0)], "graphite")
                    for y in (.1, 3.2): tube((xa, y, za - .06), (xb, y, zb - .06), .06, "shell", 8)
                    if q % 5 == 0: tube((xc, .1, zc), (xc, 3.2, zc), .045, "shell2", 8)
                lathe(x, -4.1, [(1.55, .05), (1.55, .1), (0, .1)][::1], "green", 44)
                base = Vector((x + 1.62, 0, -2.5)); lathe(base.x, base.z, [(.4, 0), (.4, .1), (.14, .2), (.12, 1.5), (.18, 1.55), (.18, 1.72)], "graphite", 24); boom = [base + Vector((.55, 1.35, .35)), base + Vector((0, 1.68, 0)), base + Vector((-.95, 2.35, -.72))]
                tube(tuple(boom[0]), tuple(boom[2]), .055, "shell", 12); tube(tuple(boom[0] - Vector((0, .16, 0))), tuple(boom[2] - Vector((0, .16, 0))), .03, "shell2", 8); box(tuple(boom[0]), (.36, .3, .3), "graphite", .05)
                c = boom[2] - Vector((0, .3, 0)); box(tuple(c), (.34, .34, .56), "graphite", .07); tube((c.x, c.y, c.z - .28), (c.x, c.y, c.z - .52), .12, "shell2", 24, .16); tube((c.x, c.y, c.z - .5), (c.x, c.y, c.z - .53), .13, "night", 24); ball((c.x + .12, c.y + .2, c.z + .2), .03, "glow_pink")
                for q in (-.12, .14): tube((c.x - .07, c.y + .3, c.z + q), (c.x + .07, c.y + .3, c.z + q), .14, "graphite", 24)
                for dx, s in ((-1.95, 1), (2.15, -1)):
                    tube((x + dx, 0, -3.1), (x + dx, 2.6, -3.1), .03, "graphite", 8); hoop(x + dx + s * .1, 2.78, -3.2, .34, .035, "graphite", "z"); lathe(x + dx, -3.1, [(.26, 0), (.26, .05), (.03, .07)], "graphite", 18); mesh("soft", [(x + dx + s * .1 + math.cos(a) * .33, 2.78 + math.sin(a) * .33, -3.17) for a in (math.tau * q / 24 for q in range(24))], [tuple(range(24))], "lamp")
            elif i == 5:  # your approval: a hydraulic stamp press
                cx, cz = x - .85, -4.5; slab(plan(cx, cz, 1.7, 1.1, 0, .4, 6), 0, .72, "shell", 0, .09); slab(plan(cx, cz, 1.3, .8, 0, .4, 6), .72, .82, "graphite", 0, .03); slab(plan(cx, cz, .8, .56, 0, .3, 5), .82, .85, "cushion", 0, 0)
                for dx in (-.72, .72): tube((cx + dx, .7, cz), (cx + dx, 3.15, cz), .085, "shell2", 20); tube((cx + dx, .72, cz), (cx + dx, .84, cz), .14, "graphite", 20)
                slab(plan(cx, cz, 1.95, .95, 0, .5, 7), 3.0, 3.5, "orange", 0, .13); lathe(cx, cz, [(.3, 3.5), (.3, 3.78), (.22, 3.86), (0, 3.86)], "shell2", 28); tube((cx, 3.0, cz), (cx, 1.95, cz), .13, "shell2", 24); lathe(cx, cz, [(.0, 2.02), (.3, 2.0), (.42, 1.84), (.46, 1.5), (.46, 1.42), (0, 1.42)], "tint5", 32); hoop(cx, 1.45, cz, .47, .02, "glow_green", "y")
                for dx in (-.95, .95): rope(curve([(cx + dx * .8, 3.25, cz - .3), (cx + dx * 1.15, 2.6, cz - .45), (cx + dx * 1.0, 1.2, cz - .5), (cx + dx * .7, .4, cz - .3)], 8), .035, "graphite", 8)
                ball((cx + .62, .86, cz + .4), .1, "red"); lathe(cx + .62, cz + .4, [(.14, .72), (.14, .8), (.1, .82)], "graphite", 18)
            elif i == 6:  # publish: a launch dish and a pneumatic tube that carries videos up and out
                cx, cz = x - .75, -4.6; lathe(cx, cz, [(.7, 0), (.7, .12), (.4, .2), (.16, .5), (.13, 2.2), (.2, 2.3)], "shell", 32); hoop(cx, .14, cz, .66, .02, f"glow{i}", "y")
                n = Vector((.25, .62, .74)).normalized(); u = n.orthogonal().normalized(); w = n.cross(u); c = Vector((cx, 2.62, cz)); V, F = [], []
                for r in range(8):
                    for q in range(32): a = q * math.tau / 32; rr = .95 * r / 7; V.append(tuple(c + (u * math.cos(a) + w * math.sin(a)) * rr + n * (rr * rr * .42)))
                for r in range(7):
                    for q in range(32): a, b = r * 32 + q, r * 32 + (q + 1) % 32; F += [(a, b, b + 32, a + 32), (a + 32, b + 32, b, a)]
                mesh("dish", V, F, "shell", True); rope([c + (u * math.cos(a) + w * math.sin(a)) * .95 + n * .38 for a in (q * math.tau / 32 for q in range(33))], .03, "orange", 8)
                f = c + n * .85
                for a in (0, 2.1, 4.2): tube(tuple(c + (u * math.cos(a) + w * math.sin(a)) * .8 + n * .27), tuple(f), .018, "shell2", 6)
                ball(tuple(f), .09, f"glow{i}")
                for q in range(1, 4): rope([f + n * .24 * q + (u * math.cos(a) + w * math.sin(a)) * .16 * q for a in (s * math.tau / 28 for s in range(29))], .014, f"glow{i}", 5)
                tx = x + 1.35; lathe(tx, -4.6, [(.52, 0), (.52, .7), (.44, .8)], "graphite", 28); tube((tx, .8, -4.6), (tx, 6.3, -4.6), .36, "clear", 28)
                for q in range(9): hoop(tx, .85 + q * .66, -4.6, .39, .04, "shell", "y", 28)
                for y, m in ((1.6, "tint1"), (2.95, "tint2"), (4.3, "tint0")): box((tx, y, -4.6), (.32, .5, .08), "graphite", .04); box((tx, y, -4.55), (.27, .44, .01), m, 0)
                crate(tx - .95, 0, -3.95, .5); crate(tx - .9, .5, -4.0, .36, "teal")
            else:  # results: a curved wall of light, with a trophy in front (decoration, not figures)
                n = 22
                for q in range(n):
                    a0, a1 = -.7 + 1.4 * q / n, -.7 + 1.4 * (q + 1) / n; f = lambda a, r: (x + math.sin(a) * r, -2.35 - math.cos(a) * r)
                    (xa, za), (xb, zb) = f(a0, 2.6), f(a1, 2.6); mesh("wall", [(xa, .5, za), (xb, .5, zb), (xb, 3.1, zb), (xa, 3.1, za)], [(0, 1, 2, 3)], "night"); (xc, zc), (xd, zd) = f(a0, 2.72), f(a1, 2.72); mesh("wallb", [(xc, .42, zc), (xd, .42, zd), (xd, 3.18, zd), (xc, 3.18, zc)], [(3, 2, 1, 0)], "shell2")
                    for y in (.46, 3.14): tube((xa, y, za - .05), (xb, y, zb - .05), .07, "shell", 8)
                    if 2 < q < n - 3: h = .35 + 1.7 * (q / n) ** 1.6 + .2 * math.sin(q * 1.7); (xe, ze) = f((a0 + a1) / 2, 2.53); box((xe, .72 + h / 2, ze), (.1, h, .05), ("glow7", "glow0", "glow2")[q % 3], .015)
                for a in (-.6, .6): p = (x + math.sin(a) * 2.66, -2.35 - math.cos(a) * 2.66); lathe(p[0], p[1], [(.2, 0), (.2, .08), (.07, .14), (.07, .5)], "graphite", 16)
                cx, cz = x + 1.35, -3.6; lathe(cx, cz, [(.32, 0), (.32, .1), (.24, .14), (.24, .86), (.3, .92), (.3, .98), (0, .98)], "shell", 28); lathe(cx, cz, [(.16, .98), (.15, 1.04), (.05, 1.08), (.045, 1.24), (.1, 1.32), (.21, 1.5), (.25, 1.78), (.23, 1.78), (.18, 1.52), (0, 1.36)], "gold", 32)
                for s in (-1, 1): hoop(cx + s * .24, 1.6, cz, .11, .022, "gold", "z", 18)
        for i in range(-1, COUNT):
            gx = i * GAP + GAP / 2
            if i >= 0: partition(gx, i)
            if i % 2: core(gx, -4.75, i)
            else: [crate(gx - .3 + q * .56, 0, -5.0, .5, ("orange", "teal", "shell2")[(i + q) % 3]) for q in range(2)]; crate(gx - .05, .5, -5.0, .42, "shell2")
            if i % 2 == 0: dock(gx, 5.5, i)

    # ---- upstairs: eight rooms --------------------------------------------
    def sofa(x, z, m, w=1.9):
        """One soft curve: seat, wrapped back, seams, cushions, metal sled legs."""
        slab(plan(x, z, w, .86, 0, .7, 7), .2, .46, m, 0, .1); slab(plan(x, z + .04, w * .86, .7, 0, .6, 7), .44, .56, m, 0, .07)
        back = [Vector((x + math.cos(a) * w * .5, .72, z - math.sin(a) * .42)) for a in (-.35 + (math.pi + .7) * q / 22 for q in range(23))]; rope(back, .15, m, 14); rope([p - Vector((0, .2, 0)) for p in back], .15, m, 14)
        for q in range(1, 4): box((x - w * .43 + q * w * .215, .565, z + .06), (.012, .012, .66), "graphite", 0)
        for dx, c in ((-.5, "tint2"), (.46, "cushion")): o = box((x + dx, .72, z - .1), (.42, .36, .15), c, .07); 
        for dx in (-.7, .7): rope([Vector((x + dx, .2, z - .3)), Vector((x + dx, .03, z - .34)), Vector((x + dx, .03, z + .34)), Vector((x + dx, .2, z + .3))], .02, "gold", 8)

    def gate(x, i):
        """Light gates between rooms: thin blade arches on a shared spine, each with a line of light inside."""
        for q, z in enumerate((-3.45, -2.45, -1.45, -.45)):
            lean = .16 * math.sin(q * 1.3 + i); P = curve([(x - .95, .02, z), (x - .98 + lean, 1.1, z), (x - .62 + lean, 2.3, z), (x, 2.62, z), (x + .62 + lean, 2.3, z), (x + .98 + lean, 1.1, z), (x + .95, .02, z)], 7) if False else curve([(x, .02, z), (x + lean, 1.2, z), (x + lean * .6, 2.35, z + .12)], 8)
            rope(P, .06, "shell", 12, .035); rope([p + Vector((0, 0, .062)) for p in P[2:]], .012, f"glow{i}", 6); lathe(x, z, [(.17, 0), (.17, .05), (.09, .1)], "graphite", 22)
        spine = curve([(x, 2.42, -3.7), (x, 2.56, -2.6), (x, 2.56, -1.3), (x, 2.42, -.15)], 8); rope(spine, .085, "shell", 12); rope([p - Vector((0, .09, 0)) for p in spine], .02, f"glow{i}", 6)
        for z in (-2.95, -1.95, -.95):  # a clear pane with a status bar in each bay
            box((x, 1.3, z), (.03, 1.5, .78), "clear", 0); box((x + .02, 1.86, z), (.012, .04, .5), "glow_cyan", 0); box((x + .02, 1.74, z - .1), (.012, .025, .3), f"glow{i}", 0); box((x + .02, 1.66, z - .05), (.012, .025, .4), "floorline", 0)

    def studio():
        for i in range(COUNT):
            x = i * GAP; L, R = x - 1.45, x + 1.5
            pts = plan(x, -1.0, 4.1, 5.2, 0, .3, 8); slab(pts, .0, .03, "graphite", 0, 0); slab(pts, .028, .045, "carpet", -.03, 0); P = [Vector((a, .045, b)) for a, b in pts]; rope(P + P[:1], .02, f"glow{i}", 6); slab(plan(x, .95, 2.2, .1, 0, .95, 5), .045, .055, f"glow{i}", 0, 0); desk(x, i)
            if i == 0:
                shelves(L + .05, -4.85, 1.6); cx, cz = R - .1, -4.25
                for a in range(3): t = a * math.tau / 3 + .4; tube((cx + math.cos(t) * .52, .03, cz + math.sin(t) * .52), (cx, 1.25, cz), .035, "shell2", 10, .045); ball((cx + math.cos(t) * .52, .04, cz + math.sin(t) * .52), .05, "graphite")
                a, b = Vector((cx - .55, 1.08, cz + .38)), Vector((cx + .55, 1.95, cz - .5)); d = (b - a).normalized(); tube(tuple(a), tuple(a + d * .5), .09, "shell", 24, .1); tube(tuple(a + d * .48), tuple(a + d * 1.05), .13, "shell", 24, .145); tube(tuple(a + d * 1.0), tuple(b), .165, "shell", 28, .19)
                for q, r in ((.48, .14), (1.02, .17), (1.5, .2)): tube(tuple(a + d * q), tuple(a + d * (q + .05)), r, "gold", 28)
                tube(tuple(a - d * .16), tuple(a), .055, "graphite", 18); lathe(cx, cz, [(.14, 1.2), (.14, 1.36)], "graphite", 18)
            elif i == 1:
                sofa(R - .15, -4.3, "tint1"); shelves(L, -4.9, 1.5); lx = x + .3; lathe(lx, -4.9, [(.2, 0), (.2, .04), (.02, .06), (.02, 1.75)], "gold", 20); lathe(lx, -4.9, [(.2, 2.1), (.32, 1.72), (.31, 1.71), (.19, 2.08)], "cushion", 28); ball((lx, 1.8, -4.9), .09, "lamp")
                for _ in range(9): clump((x - 1.4 + rng.random() * 2.8, .1, .2 + rng.random() * 1.1), .075, "cushion", 1.)
                lathe(R - .15, -3.35, [(.36, .36), (.38, .4), (0, .4)], "shell2", 28); lathe(R - .15, -3.35, [(.2, 0), (.2, .03), (.03, .05), (.03, .36)], "graphite", 18); books(R - .3, -3.35, .4, .2)
            elif i == 2:
                for dx in (-.55, .55): tube((R + dx, 0, -3.9), (R + dx * .15, 2.35, -4.5), .04, "shell2", 10)
                tube((R, 0, -4.9), (R, 2.3, -4.5), .035, "shell2", 10); box((R, 1.38, -4.18), (1.35, 1.0, .06), "cushion", .02); box((R, 1.4, -4.145), (1.2, .84, .01), "tint0", 0); clump((R + .2, 1.45, -4.13), .2, "tint2", .9); box((R, 1.12, -4.14), (1.2, .28, .012), "tint5", 0); box((R, .86, -4.1), (1.45, .06, .18), "shell2", .02)
                cx, cz = L + .05, -4.5; lathe(cx, cz, [(.4, 0), (.44, .05), (.44, .9), (.4, .95), (.36, .93), (.36, .2), (0, .2)], "shell", 32); hoop(cx, .5, cz, .447, .02, "glow2", "y")
                for q, m in enumerate(("red", "tint2", "tint5", "tint1", "tint0")):
                    t = q * math.tau / 5 + .4; a, b = Vector((cx + math.cos(t) * .16, .4, cz + math.sin(t) * .16)), Vector((cx + math.cos(t) * .38, 1.95 + .1 * q, cz + math.sin(t) * .28)); d = (b - a).normalized(); tube(tuple(a), tuple(b), .085, m, 6); tube(tuple(b), tuple(b + d * .2), .085, "shell2", 6, .03); tube(tuple(b + d * .2), tuple(b + d * .27), .03, "graphite", 6, .004)
                for q in range(6): box((x - .3 + .16 * q, 1.115 + .004 * q, -.7), (.14, .006, .2), f"tint{q}", 0)
            elif i == 3:
                for sx in (-1.5, 1.5):
                    for z in (-3.15, -4.35):
                        cx = x + sx; slab(plan(cx, z, .82, .74, 0, .6, 6), .22, .5, "red", 0, .08); P = [Vector((cx + math.cos(a) * .38, .95, z + .1 + math.sin(a) * .36)) for a in (math.pi * q / 14 for q in range(15))]
                        W = lambda u, v, r: (cx + math.cos(math.pi * (-.08 + 1.16 * u)) * (r + .07 * v), .34 + .78 * v + .05 * math.sin(math.pi * u), z + .06 + math.sin(math.pi * (-.08 + 1.16 * u)) * (r + .02 * v))
                        o = sheet(lambda u, v: W(1 - u, v, .36), 22, 6, "red", -1, True); o.modifiers["solid"].thickness = .13; rope([Vector(W(u / 20, 1, .41)) for u in range(21)], .05, "shell2", 10)
                        for d in (-1, 1): box((cx + d * .42, .66, z - .02), (.13, .08, .5), "shell2", .03)
                        lathe(cx, z, [(.24, 0), (.24, .05), (.08, .08), (.08, .24)], "graphite", 18)
                lathe(x + .72, -.95, [(.09, 1.1), (.13, 1.34), (.12, 1.34), (.08, 1.12)], "red", 16)
                for _ in range(16): clump((x + .72 + rng.uniform(-.09, .09), 1.36 + rng.random() * .07, -.95 + rng.uniform(-.09, .09)), .032, "cushion", 1.)
                lathe(x, -4.8, [(.3, 0), (.3, .7), (.24, .78), (.24, 1.0), (0, 1.0)], "graphite", 24); box((x, 1.18, -4.8), (.5, .32, .6), "shell", .08); tube((x, 1.18, -5.1), (x, 1.18, -5.28), .1, "shell2", 24, .12); tube((x, 1.18, -5.27), (x, 1.18, -5.29), .1, "warmlight", 24)
            elif i == 4:
                for sx in (-1.72, -.98, .98, 1.72): cabinet(x + sx, -4.8, .7, 2.5, "shell", 8, "glow4")
                for sx in (-1.35, 1.35): rope(curve([(x + sx, 2.6, -4.8), (x + sx, 3.4, -4.9), (x + sx * .9, 4.6, -5.1), (x + sx * .9, 5.8, -5.0)], 8), .08, "orange", 12); rope(curve([(x + sx + .14, 2.6, -4.85), (x + sx + .1, 3.6, -4.95), (x + sx * .9 + .16, 5.8, -5.0)], 8), .035, "graphite", 8)
                lathe(x, -4.75, [(.3, 0), (.34, .1), (.34, 1.9), (.26, 2.05), (0, 2.05)], "sky_glass", 30); [hoop(x, .2 + q * .3, -4.75, .35, .022, "glow4" if q % 2 else "shell2", "y", 28) for q in range(7)]
            elif i == 5:
                for sx in (0, .66):
                    cx = L - .3 + sx; box((cx, .88, -4.75), (.6, 1.7, .68), "tint5" if sx else "shell", .06)
                    for q in range(3): box((cx, .36 + q * .52, -4.4), (.5, .45, .03), "cushion", .03); rope([Vector((cx - .1, .44 + q * .52, -4.37)), Vector((cx - .08, .44 + q * .52, -4.33)), Vector((cx + .08, .44 + q * .52, -4.33)), Vector((cx + .1, .44 + q * .52, -4.37))], .012, "gold", 6)
                cx, cz = R, -4.55; lathe(cx, cz, [(.3, 0), (.3, .06), (.07, .12), (.06, 1.25)], "graphite", 24); tube((cx, 1.72, cz - .09), (cx, 1.72, cz + .06), .56, "shell", 44); tube((cx, 1.72, cz + .055), (cx, 1.72, cz + .07), .49, "cushion", 44); hoop(cx, 1.72, cz + .07, .53, .025, "glow5", "z")
                for q in range(12): a = q * math.tau / 12; box((cx + math.sin(a) * .41, 1.72 + math.cos(a) * .41, cz + .075), (.03, .03, .01) if q % 3 else (.05, .05, .012), "graphite", 0)
                tube((cx, 1.72, cz + .09), (cx + .02, 2.05, cz + .09), .018, "graphite", 6); tube((cx, 1.72, cz + .1), (cx + .24, 1.68, cz + .1), .022, "orange", 6)
                for q, m in enumerate(("tint1", "tint2", "tint5")): slab(plan(x - .55, -.72, .5, .3, .05 * q, .2, 3), 1.1 + q * .055, 1.14 + q * .055, m, 0, .01)
            elif i == 6:
                cx = L + .05; lathe(cx, -4.1, [(.28, 0), (.28, .05), (.03, .08), (.03, 1.2)], "graphite", 20); hoop(cx, 1.8, -4.1, .54, .085, "shell", "z", 40); hoop(cx, 1.8, -4.03, .54, .05, "lamp", "z", 40); box((cx, 1.8, -4.12), (.24, .46, .04), "graphite", .03); box((cx, 1.8, -4.095), (.2, .4, .01), "screenlit", 0)
                cx, cz = R, -4.1
                for a in range(3): t = a * math.tau / 3 + .5; tube((cx + math.cos(t) * .5, .02, cz + math.sin(t) * .5), (cx, 1.25, cz), .028, "graphite", 8, .04)
                box((cx, 1.5, cz), (.4, .42, .66), "graphite", .08); box((cx, 1.5, cz + .1), (.42, .1, .3), "tint6", .02); tube((cx, 1.5, cz + .33), (cx, 1.5, cz + .62), .13, "shell2", 26, .17); tube((cx, 1.5, cz + .6), (cx, 1.5, cz + .64), .14, "night", 26); box((cx, 1.82, cz - .1), (.12, .16, .34), "shell2", .04); ball((cx + .16, 1.75, cz + .24), .035, "glow_pink")
                rope(curve([(x - .92, 1.1, -.78), (x - .95, 1.45, -.8), (x - .7, 1.68, -.72), (x - .45, 1.62, -.62)], 6), .018, "graphite", 8); tube((x - .46, 1.63, -.62), (x - .28, 1.58, -.56), .062, "graphite", 20, .07); hoop(x - .37, 1.605, -.59, .1, .01, "gold", "x", 20)
            else:
                for q, (h, m) in enumerate(((.6, "tint0"), (1.0, "tint3"), (1.5, "tint2"), (2.05, "tint1"))): cx = L - .55 + q * .44; tube((cx, .05, -4.6), (cx, h, -4.6), .17, m, 28); ball((cx, h, -4.6), .17 * 1.0, m); lathe(cx, -4.6, [(.21, 0), (.21, .06), (.18, .07)], "graphite", 24); hoop(cx, .09, -4.6, .19, .014, f"glow{i}", "y", 24)
                cx, cz = R, -4.4; lathe(cx, cz, [(.44, 0), (.44, .08), (.34, .14), (.34, .84), (.42, .92), (.42, 1.0), (0, 1.0)], "shell", 32); lathe(cx, cz, [(.2, 1.0), (.19, 1.08), (.06, 1.13), (.055, 1.32), (.13, 1.42), (.28, 1.66), (.33, 2.0), (.31, 2.0), (.24, 1.68), (0, 1.46)], "gold", 36)
                for s in (-1, 1): hoop(cx + s * .31, 1.76, cz, .14, .028, "gold", "z", 20)
                hoop(cx, .98, cz, .43, .018, "warmlight", "y")
        for i in range(COUNT):
            gx = i * GAP + GAP / 2; core(gx, -4.8, i); gate(gx, i)
            if i % 2 == 0 and i < COUNT - 1: sofa(gx, 2.7, ("tint6", "teal", "tint4", "tint3")[i // 2], 2.1); projector(gx + 1.95, 3.0, i)
            else: dock(gx, 4.4, i)

    (studio if upstairs else ground)()
