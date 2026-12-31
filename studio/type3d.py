"""Every word in a video is a real 3D object: beveled captions and pop-out slam words.

Text rides on a rig in front of the camera, measured in fractions of the frame
height, so it stays put whatever the lens or framing does.
"""
import math
import re
from pathlib import Path

import bpy

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
WHITE, INK, YELLOW, RED = "ffffff", "14101c", "ffd21f", "e3172b"


def clean(word):
    return re.sub(r"[^\w'’\-!?£%.]", "", str(word))[:22].strip(".")


def _material(hexcode, glow):
    name = f"Type.{hexcode}.{glow}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    rgb = [int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in rgb]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = .3 if glow else .9
    p.inputs["Specular IOR Level"].default_value = .5 if glow else 0
    p.inputs["Emission Color"].default_value = (*rgb, 1)
    p.inputs["Emission Strength"].default_value = glow
    return m


def _font(name):
    path = FONTS / name
    return bpy.data.fonts.load(str(path), check_existing=True) if path.is_file() else None


def _show(o):
    o.visible_shadow = False
    return o


def word(col, parent, body, size, colour=WHITE, font="LilitaOne-Regular.ttf", width=.43):
    """White extruded letters with a chunky dark rim behind them."""
    root = bpy.data.objects.new("Type." + body, None)
    col.objects.link(root)
    root.parent = parent
    face = _font(font)
    layers = []
    for tag, offset, depth, z, hexcode, glow in (("face", 0, .13, 0, colour, .3), ("rim", .07, .1, -.2, INK, 0)):
        d = bpy.data.curves.new(f"Type.{tag}", "FONT")
        d.body = body
        if face:
            d.font = face
        d.align_x, d.align_y = "CENTER", "CENTER"
        d.size = 1.0
        d.extrude = depth
        d.offset = offset
        d.space_character = 1.14 if tag == "face" else 1.14
        d.bevel_depth = .01 if tag == "face" else .012
        d.bevel_resolution = 3
        d.materials.append(_material(hexcode, glow))
        o = bpy.data.objects.new(f"Type.{tag}", d)
        col.objects.link(o)
        o.parent = root
        o.location.z = z
        layers.append(_show(o))
    bpy.context.view_layer.update()
    wide = layers[0].dimensions.x * size
    root["fit"] = size * min(1.0, width / max(wide, .001))
    root["layers"] = [o.name for o in layers]
    return root


def slam(col, parent, body, plate):
    """A punch word; with a plate it becomes a solid sign that bursts into shot."""
    root = word(col, parent, body, .105, WHITE if plate else YELLOW, "TitanOne-Regular.ttf", .42)
    if plate:
        face = bpy.data.objects[root["layers"][0]]
        bpy.context.view_layer.update()
        w, h = face.dimensions.x + .5, max(1.45, face.dimensions.y + .6)
        x, y, z = w / 2, h / 2, .2
        v = [(sx * x, sy * y, sz * z) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        d = bpy.data.meshes.new("Type.plate")
        d.from_pydata(v, [], f)
        d.materials.append(_material(RED, .25))
        block = bpy.data.objects.new("Type.plate", d)
        col.objects.link(block)
        block.parent = root
        block.location.z = -.55
        bevel = block.modifiers.new("Soft edge", "BEVEL")
        bevel.width, bevel.segments = .12, 4
        _show(block)
        root["fit"] = min(root["fit"], .44 / w)
    return root


def _visible(root, on):
    for o in root.children:
        o.hide_render = o.hide_viewport = not on


SMALL = set("a an and are as at be but by for from had has have he her his i if in is it its it's my not of on or our out she so that that's the their them then there they this to up us was we were what when "
            "will with you you'll you're you've your don't it'll be been do did just get got one into".split())


def captions(words):
    """[(what is shown, first frame, last frame, whether it matters)]. One word at a time, two when they are tiny, and the word that carries the phrase in yellow."""
    shown, phrase, out = [(clean(w), w, a, b) for w, a, b in words], [], []

    def heavy(w):
        low = w.lower().strip("'’")
        return (bool(re.search(r"\d", w)) * 9) + (0 if low in SMALL else len(low))

    def close():
        if not phrase:
            return
        top = max(range(len(phrase)), key=lambda i: (heavy(phrase[i][0]), i))
        i = 0
        while i < len(phrase):
            w, _, a, b = phrase[i]
            key = i == top and heavy(w) >= 4
            after = phrase[i + 1] if i + 1 < len(phrase) else None
            if after and not key and w.lower() in SMALL and after[0].lower() in SMALL and i + 1 != top and len(w + after[0]) <= 9:
                out.append((f"{w} {after[0]}", a, after[3], False))
                i += 2
                continue
            if after and len(w) <= 2 and w.isalpha() and not key and len(w + after[0]) <= 10:  # "a notepad", never a lone "a"
                out.append((f"{w} {after[0]}", a, after[3], i + 1 == top and heavy(after[0]) >= 4))
                i += 2
                continue
            out.append((w or "…", a, b, key))
            i += 1
        phrase.clear()
    for item in shown:
        phrase.append(item)
        if item[1][-1:] in ".,;:?!":
            close()
    close()
    return out


class Titles:
    def __init__(self, col, camera, spec, fps):
        self.camera, self.fps, self.slams = camera, fps, []
        self.low = -.27 if any(p in ("phone", "tablet", "laptop") for p in spec.get("props") or []) else -.2  # clear of the words on a screen
        self.hud = bpy.data.objects.new("Type.hud", None)
        col.objects.link(self.hud)
        self.hud.parent = camera
        self.words = [(word(col, self.hud, w, .062 if key else .05, YELLOW if key else WHITE), a, b) for w, a, b, key in captions(spec.get("words") or [])]

    def update(self, i, lens, focus, near=.62):
        # Close enough to stay in front of the set, near enough to focus to stay sharp.
        distance = focus * near
        tall = distance * self.camera.data.sensor_height / lens
        self.hud.location = (0, 0, -distance)
        self.hud.scale = (tall,) * 3
        for root, a, b in self.words:
            on = a <= i < b
            _visible(root, on)
            if on:
                t = min(1, (i - a) / max(1, self.fps * .12))
                root.scale = (root["fit"] * (.7 + .3 * t + .14 * math.sin(math.pi * t)),) * 3
                root.location = (0, self.low, 0)  # small and always in the same spot, so the eyes never hunt for it
                root.rotation_euler = (math.radians(-4), 0, 0)
