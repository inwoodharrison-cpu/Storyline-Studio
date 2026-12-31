"""Phones, tablets, laptops and till screens, built like the real thing, with words you can actually read.

Everything on a screen is laid out in points, the way an app is (a phone is 390 points wide),
then made as crisp shapes, so it stays sharp however close the camera gets.
"""
import math
import re
from pathlib import Path

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
DEVICES = ("phone", "tablet", "laptop")
APPS = ("chat", "call", "alert", "page")
LIMIT = 62  # letters in one message: any longer and nobody can read it before the shot changes
SCREEN = {"spec": None}  # the scene being built, set by poly_scene before the object is made


# What is on the screen -------------------------------------------------------------------------

def _line(text, limit=LIMIT):
    said = re.sub(r"[^\w\s'’.,?!:;£%&()/+\-…]", "", " ".join(str(text or "").split())).strip()
    if len(said) <= limit:
        return said
    return said[:limit + 1].rsplit(" ", 1)[0].rstrip(",;:- ")


def clean(screen):
    """A screen that is safe to build, or None. Used by the site, the writer and the film alike."""
    if not isinstance(screen, dict) or screen.get("app") not in APPS:
        return None
    out = {"app": screen["app"], "name": _line(screen.get("name"), 22) or "Messages"}
    rows = []
    for m in screen.get("messages") if isinstance(screen.get("messages"), list) else []:
        m = m if isinstance(m, dict) else {"text": m}
        text = _line(m.get("text"))
        if text:
            who = _line(m.get("from"), 14)
            rows.append({"from": "me" if who.lower() in ("me", "you", "i") else who, "text": text})
    if out["app"] in ("chat", "alert", "page") and not rows:
        return None
    out["messages"] = rows[:5]
    if button := _line(screen.get("button"), 18):
        out["button"] = button
    if clock := re.fullmatch(r"\s*(\d{1,2})[:.](\d{2})\s*", str(screen.get("time") or "")):
        if int(clock[1]) < 24 and int(clock[2]) < 60:
            out["time"] = f"{int(clock[1]):02d}:{clock[2]}"
    return out


def guess(narration, title=""):
    """When nobody has written the screen: only words already in the script, never made-up filler."""
    line = str(narration or "")
    said = re.findall(r"['‘“\"]([A-Z][^'’”\"]*(?:['’][a-z][^'’”\"]*)*)['’”\"]", line)
    if said:
        return clean({"app": "chat", "name": "Messages", "messages": [{"from": "", "text": s} for s in said[:3]]})
    parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+", line) if len(p.split()) > 1]
    parts = parts or [title or "New message"]
    return clean({"app": "alert", "name": "Reminder", "messages": [{"from": "", "text": p} for p in parts[:2]]})


# The object ------------------------------------------------------------------------------------

def _rgb(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92 for c in v]


def _material(name, colour, rough=.3, metal=0., glow=0., coat=0., spec=.5):
    import bpy
    key = f"Device.{name}.{colour}.{rough}.{glow}"
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*(_rgb(colour) if not glow else (.004, .004, .005)), 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Specular IOR Level"].default_value = spec
    if "Coat Weight" in p.inputs:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = .04
    if glow:
        p.inputs["Emission Color"].default_value = (*_rgb(colour), 1)
        p.inputs["Emission Strength"].default_value = glow
    return m


def _fade(top, bottom, glow):
    """A wallpaper that runs smoothly from one colour to another."""
    import bpy
    key = f"Device.fade.{top}.{bottom}.{glow}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = _material("fade" + bottom, top, .12, glow=glow, spec=.3)
    m.name = key
    t = m.node_tree
    where, split, ramp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*_rgb(bottom), 1), (*_rgb(top), 1)
    t.links.new(where.outputs["Generated"], split.inputs[0])
    t.links.new(split.outputs["Z"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], t.nodes["Principled BSDF"].inputs["Emission Color"])
    return m


def _outline(w, h, r, seg=10):
    """A rounded rectangle, centred, as (x, z) points."""
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    out = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            out.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return out


def _mesh(col, root, name, verts, faces, material, smooth=False):
    import bpy
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.materials.append(material)
    d.validate()
    if smooth:
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
        d.set_sharp_from_angle(angle=math.radians(40))
    o = bpy.data.objects.new(name, d)
    col.objects.link(o)
    o.parent = root
    return o


def _slab(col, root, name, w, h, r, y0, y1, material, at=(0, 0), edge=0., seg=10):
    """A rounded slab standing up, facing -Y, with softly rolled edges."""
    n = 4 * (seg + 1)
    loops = [(0, y0), (0, y1)]
    if edge:  # from the front face, round to the side, round again to the back
        roll = [(edge * (1 - math.sin(a)), edge * (1 - math.cos(a))) for a in (math.pi / 2 * k / 4 for k in range(5))]
        loops = [(i, y0 + e) for i, e in roll] + [(i, y1 - e) for i, e in reversed(roll)]
    verts = []
    for inset, y in loops:
        inner = _outline(w - 2 * inset, h - 2 * inset, max(.0005, r - inset), seg)
        verts += [(at[0] + x, y, at[1] + z) for x, z in inner]
    faces = [tuple(range(n))]
    for k in range(len(loops) - 1):
        faces += [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for i in range(n)]
    faces.append(tuple(reversed(range((len(loops) - 1) * n, len(loops) * n))))
    return _mesh(col, root, name, verts, faces, material, True)


def _disc(col, root, name, radius, y0, y1, material, at, edge=0.):
    return _slab(col, root, name, radius * 2, radius * 2, radius, y0, y1, material, at, edge, 12)


class Page:
    """A screen you can draw on, in points from its top left corner."""

    def __init__(self, col, root, width, height, points, y, centre=(0, 0), radius=0., glow=1.0, turn=None):
        self.col, self.root, self.w, self.h, self.y, self.centre, self.glow = col, root, width, height, y, centre, glow
        self.k = width / points
        self.points, self.tall = points, height / self.k
        self.radius, self.depth, self.parent = radius, 0, root
        self._fonts = {}

    def _y(self):
        self.depth += 1
        return self.y - self.depth * .00022

    def _at(self, x, y):
        return self.centre[0] - self.w / 2 + x * self.k, self.centre[1] + self.h / 2 - y * self.k

    def rect(self, x, y, w, h, r, colour, glow=None, parent=None, origin=None):
        cx, cz = self._at(x + w / 2, y + h / 2)
        if origin:
            cx, cz = cx - origin[0], cz - origin[1]
        depth = self._y()
        pts = _outline(w * self.k, h * self.k, r * self.k, 8)
        light = self.glow if glow is None else glow
        return _mesh(self.col, parent or self.root, "screen", [(cx + a, depth, cz + b) for a, b in pts], [tuple(range(len(pts)))],
                     _material("screen", colour, .12, glow=light, spec=.3) if isinstance(colour, str) else _fade(*colour, light))

    def shape(self, points, colour):
        pts, depth = [self._at(x, y) for x, y in points], self._y()
        return _mesh(self.col, self.root, "screen", [(a, depth, b) for a, b in pts], [tuple(range(len(pts)))], _material("screen", colour, .12, glow=self.glow, spec=.3))

    def font(self, weight):
        import bpy
        if weight not in self._fonts:
            path = FONTS / f"Inter-{weight}.ttf"
            self._fonts[weight] = bpy.data.fonts.load(str(path), check_existing=True) if path.is_file() else None
        return self._fonts[weight]

    def _curve(self, body, size, weight):
        import bpy
        d = bpy.data.curves.new("words", "FONT")
        d.body, d.size = body, size * self.k * 1.0
        if self.font(weight):
            d.font = self.font(weight)
        d.resolution_u = 4
        o = bpy.data.objects.new("words", d)
        self.col.objects.link(o)
        bpy.context.view_layer.update()
        return o

    def wide(self, body, size, weight="Regular"):
        import bpy
        o = self._curve(body, size, weight)
        w = o.dimensions.x / self.k
        d = o.data
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(d)
        return w

    def wrap(self, body, size, width, weight="Regular"):
        lines = [""]
        for word in body.split():
            longer = (lines[-1] + " " + word).strip()
            if lines[-1] and self.wide(longer, size, weight) > width:
                lines.append(word)
            else:
                lines[-1] = longer
        return lines

    def text(self, x, y, body, size, colour="14121f", weight="Regular", align="left", glow=None, parent=None, origin=None):
        """y is the baseline."""
        import bpy
        o = self._curve(body, size, weight)
        o.data.align_x = {"left": "LEFT", "centre": "CENTER", "right": "RIGHT"}[align]
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        d = o.data
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(d)
        cx, cz = self._at(x, y)
        if origin:
            cx, cz = cx - origin[0], cz - origin[1]
        depth = self._y()
        for v in mesh.vertices:
            v.co = (cx + v.co.x, depth, cz + v.co.y)
        mesh.materials.clear()
        mesh.materials.append(_material("screen", colour, .12, glow=self.glow if glow is None else glow, spec=.3))
        n = bpy.data.objects.new("words", mesh)
        self.col.objects.link(n)
        n.parent = parent or self.root
        return n

    def group(self, x, y):
        """Something that can pop up on its own, growing from this point."""
        import bpy
        at = self._at(x, y)
        g = bpy.data.objects.new("bubble", None)
        self.col.objects.link(g)
        g.parent = self.root
        g.location = (at[0], 0, at[1])
        return g, at


def _status(page, colour, time):
    page.text(34, 40, time, 21, colour, "SemiBold")
    x, w = page.points, page.points
    for i in range(4):
        page.rect(w - 104 + i * 6.4, 38 - 5 - i * 3, 4.4, 5 + i * 3, 1.2, colour)
    page.rect(w - 66, 25, 30, 15, 4.4, colour)
    page.rect(w - 64.4, 26.6, 26.8, 11.8, 3, "101018" if colour == "ffffff" else "ffffff")
    page.rect(w - 63, 28, 19, 9, 2, colour)
    page.rect(w - 35, 30, 2.4, 5.4, 1.2, colour)
    return x


def _appear(o, frame, rise):
    """Out of sight, then a quick, soft pop."""
    for f, k in ((1, .001), (max(1, frame - 1), .001), (frame, .72), (frame + 3, 1.03), (frame + 5, 1.)):
        o.scale = (k,) * 3
        o.keyframe_insert("scale", frame=f)
    del rise


def _chat(page, s, spec, top):
    name, rows = s["name"], s["messages"]
    people = {m["from"] for m in rows if m["from"] not in ("me", "")}
    W, H = page.points, page.tall
    page.rect(0, 0, W, H, page.radius / page.k, "ece8f8")
    page.rect(0, 0, W, 118 + top, page.radius / page.k, "ffffff")
    page.rect(0, 80, W, 38 + top, 0, "ffffff")
    page.rect(0, 117 + top, W, 1.2, 0, "d5cfe6")
    _status(page, "14121f", s.get("time", "09:41"))
    page.shape([(20, 78), (32, 66), (35, 69), (26, 78), (35, 87), (32, 90)], "6b4dff")
    page.rect(52, 56, 44, 44, 22, "7a5cff")
    page.text(74, 86, name[:1].upper(), 24, "ffffff", "Bold", "centre")
    group = len(people) > 1
    page.text(108, 78 if group else 87, name, 26, "14121f", "Bold")
    if group:
        page.text(108, 100, f"{len(people) + 1} people", 18, "77708f")
    size, gap = 32, 38.5
    y, frames = 136 + top, int(spec.get("frames") or 48)
    bottom = H - 78
    shown = []
    for m in rows:
        lines = page.wrap(m["text"], size, W * .7, "SemiBold")
        shown.append((m, lines, len(lines) * gap + 25 + (25 if group and m["from"] not in ("me", "") else 0)))
    while sum(t + 11 for _, _, t in shown) > bottom - y and len(shown) > 1:
        shown.pop(0)
    colours = {p: c for p, c in zip(sorted(people), ("d6336c", "1971c2", "2f9e44", "e8590c", "7048e8"))}
    for i, (m, lines, tall) in enumerate(shown):
        me = m["from"] == "me"
        named = group and m["from"] and not me
        w = min(W * .84, max([page.wide(t, size, "SemiBold") for t in lines] + [page.wide(m["from"], 20, "SemiBold") if named else 0]) + 36)
        x = W - 16 - w if me else 16
        g, at = page.group(x + (w - 14 if me else 14), y + tall)
        o = {"parent": g, "origin": at}
        fill, ink = ("6b4dff", "ffffff") if me else ("ffffff", "14121f")
        page.rect(x, y, w, tall, 21, fill, **o)
        page.rect(x + (w - 24 if me else 0), y + tall - 24, 24, 24, 7, fill, **o)
        if named:
            page.text(x + 18, y + 29, m["from"], 20, colours[m["from"]], "SemiBold", **o)
        for n, t in enumerate(lines):
            page.text(x + 18, y + 41 + n * gap + (25 if named else 0), t, size, ink, "SemiBold", **o)
        if i and frames > 30:  # the first is already there; the rest arrive while the line is being said
            _appear(g, round(frames * (.12 + .62 * i / len(shown))), 0)
        y += tall + 11
    page.rect(0, H - 70, W, 70, page.radius / page.k, "ffffff")
    page.rect(0, H - 70, W, 30, 0, "ffffff")
    page.rect(20, H - 60, W - 88, 40, 20, "efecf7")
    page.text(38, H - 32, "Message", 23, "8d86a3")
    page.rect(W - 58, H - 60, 40, 40, 20, "6b4dff")
    page.shape([(W - 38, H - 53), (W - 26, H - 40), (W - 34.5, H - 40), (W - 34.5, H - 28), (W - 41.5, H - 28), (W - 41.5, H - 40), (W - 50, H - 40)], "ffffff")


def _handset(page, x, y, colour):
    page.rect(x - 19, y - 5, 38, 10, 5, colour)
    for k in (-1, 1):
        page.rect(x + k * 14 - 7, y - 5, 14, 17, 4.5, colour)


def _call(page, s, spec, top):
    top = min(top, 215)
    W, H = page.points, page.tall
    page.rect(0, 0, W, H, page.radius / page.k, ("4a2a8c", "150a35"))
    for r, c in ((W * .29, "5b38a0"), (W * .235, "6c47b4")):
        page.rect(W / 2 - r, 250 + top * .4 - r, 2 * r, 2 * r, r, c)
    _status(page, "ffffff", s.get("time", "09:41"))
    page.rect(W / 2 - 68, 182 + top * .4, 136, 136, 68, "ff8a5b")
    page.text(W / 2, 275 + top * .4, s["name"][:1].upper(), 74, "ffffff", "Bold", "centre")
    size = 42
    while page.wide(s["name"], size, "Bold") > W - 50:
        size -= 3
    page.text(W / 2, 384 + top * .4, s["name"], size, "ffffff", "Bold", "centre")
    say = s["messages"][0]["text"] if s["messages"] else "Incoming call"
    for n, t in enumerate(page.wrap(say, 28, W - 60)[:3]):
        page.text(W / 2, 424 + top * .4 + n * 35, t, 28, "cfc4f5", "Regular", "centre")
    for x, c, t in ((W * .27, "f03e4d", "Decline"), (W * .73, "2fb65a", "Answer")):
        page.rect(x - 40, H - 178, 80, 80, 40, c)
        _handset(page, x, H - 140, "ffffff")
        page.text(x, H - 66, t, 21, "ffffff", "SemiBold", "centre")


def _alert(page, s, spec, top):
    W, H = page.points, page.tall
    page.rect(0, 0, W, H, page.radius / page.k, ("3a22a8", "ff6f91"))
    _status(page, "ffffff", s.get("time", "09:41"))
    page.text(W / 2, 166 + top * .5, s.get("time", "09:41"), 92, "ffffff", "Bold", "centre")
    y, frames = 214 + top, int(spec.get("frames") or 48)
    for i, m in enumerate(s["messages"][:3]):
        lines = page.wrap(m["text"], 30, W - 70)[:4]
        tall = 60 + len(lines) * 37
        if y + tall > H - 30:
            break
        g, at = page.group(W / 2, y + tall / 2)
        o = {"parent": g, "origin": at}
        page.rect(14, y, W - 28, tall, 24, "f5f1ff", **o)
        page.rect(30, y + 14, 28, 28, 8, "ff6b3d", **o)
        page.rect(42, y + 20, 4, 10, 2, "ffffff", **o)
        page.rect(42, y + 33, 4, 4, 2, "ffffff", **o)
        page.text(68, y + 35, m["from"] or s["name"], 22, "5a5270", "SemiBold", **o)
        page.text(W - 32, y + 35, "now", 17, "8d86a3", "Regular", "right", **o)
        for n, t in enumerate(lines):
            page.text(32, y + 78 + n * 37, t, 30, "14121f", "SemiBold" if not n else "Regular", **o)
        if i and frames > 30:
            _appear(g, round(frames * (.2 + .3 * i)), 0)
        y += tall + 12


def _page(page, s, spec, top):
    W, H = page.points, page.tall
    page.rect(0, 0, W, H, page.radius / page.k, "1c7ed6")
    page.rect(0, 112 + top, W, H - 112 - top, page.radius / page.k, "ffffff")
    page.rect(0, 112 + top, W, 80, 0, "ffffff")
    if W < 800:
        _status(page, "ffffff", s.get("time", "09:41"))
    page.text(24, 96 if W < 800 else 74, s["name"], 30, "ffffff", "Bold")
    y = 166 + top
    for i, m in enumerate(s["messages"][:4]):
        big = i == 0
        for t in page.wrap(m["text"], 40 if big else 30, W - 48, "Bold" if big else "Regular")[:4]:
            if y > H - 120:
                break
            page.text(24, y, t, 40 if big else 30, "14121f" if big else "4b4563", "Bold" if big else "Regular")
            y += 47 if big else 38
        y += 12
    if s.get("button"):
        page.rect(24, H - 104, W - 48, 62, 18, "1c7ed6")
        page.text(W / 2, H - 63, s["button"], 28, "ffffff", "Bold", "centre")


DRAW = {"chat": _chat, "call": _call, "alert": _alert, "page": _page}


def screen_for(spec):
    spec = spec or {}
    return clean(spec.get("screen")) or guess(spec.get("narration"), spec.get("title", "")) or {"app": "alert", "name": "Reminder", "messages": [{"from": "", "text": "New message"}]}


def build(name, col, root):
    """A phone, tablet or laptop standing on z=0. Returns its resting height."""
    spec = SCREEN["spec"] or {}
    s = screen_for(spec)
    glow = 1.35 if spec.get("location") in ("street", "field", "parking") else 1.12
    metal = _material("frame", "c9c3bb", .3, .9)
    dark = _material("glass", "050507", .06, coat=1., spec=.6)
    w, h, d, r, points, bezel = {"phone": (.47, .97, .05, .078, 390, .014), "tablet": (.74, .98, .045, .055, 600, .032), "laptop": (1.06, .70, .03, .035, 900, .026)}[name]
    lift = .035 if name == "laptop" else 0
    mid = (0, h / 2 + lift)
    _slab(col, root, "casing", w, h, r, -d / 2, d / 2, metal, mid, d * .22)
    _slab(col, root, "front glass", w - .012, h - .012, r - .006, -d / 2 - .0022, -d / 2 + .004, dark, mid, .0016)
    page = Page(col, root, w - 2 * bezel - .012, h - 2 * bezel - .012, points, -d / 2 - .0024, mid, max(.004, r - bezel - .006), glow)
    DRAW[s["app"]](page, s, spec, {None: 0, "tie": 250, "collar": 215, "ill": 215, "ticket": 215}.get(spec.get("sign"), 150))
    if name == "phone":
        page.rect(page.points / 2 - 50, 15, 100, 29, 14.5, "050507", 0.)
        page.rect(page.points / 2 + 24, 23, 13, 13, 6.5, "1b2348", 0.)
        for z, tall in ((.70, .075), (.60, .075), (.79, .035)):
            _slab(col, root, "button", .012, tall, .005, -.009, .009, metal, (-w / 2 - .002, z), .002)
        _slab(col, root, "button", .012, .115, .005, -.009, .009, metal, (w / 2 + .002, .68), .002)
    if name != "laptop":
        back = _material("back", "4b3f78", .3, .1, coat=.6)
        _slab(col, root, "back glass", w - .014, h - .014, r - .007, d / 2 - .004, d / 2 + .002, back, mid, .0015)
        cam = (w / 2 - .11, h - .12)
        _slab(col, root, "camera plate", .165, .17, .045, d / 2, d / 2 + .011, back, cam, .004)
        for dx, dz in ((-.037, .037), (-.037, -.037), (.04, 0)):
            at = (cam[0] + dx, cam[1] + dz)
            _disc(col, root, "lens ring", .031, d / 2 + .008, d / 2 + .02, metal, at, .003)
            _disc(col, root, "lens", .024, d / 2 + .018, d / 2 + .0212, dark, at, .001)
    else:
        import bpy
        base = _slab(col, root, "base", w, .72, .04, -.018, .018, metal, (0, 0), .008)
        base.rotation_euler, base.location = (math.pi / 2, 0, 0), (0, -.36, .03)
        keys = _material("keys", "1d1b26", .5)
        for row in range(5):
            for k in range(13):
                key = _slab(col, base, "key", .062, .05, .01, .017, .025, keys, ((k - 6) * .072, -.16 + row * -.0 + .27 - row * .062), .003, 4)
                key.name = "key"
        _slab(col, base, "pad", .34, .2, .02, .0175, .0195, _material("pad", "a6a1ae", .35, .7), (0, -.22), .001)
        bpy.context.view_layer.update()
    return 0.
