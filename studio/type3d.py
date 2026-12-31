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


def plan(words, narration, fps, frames):
    """Which punch words burst in, and when: [(text, first, last, plate)]."""
    out = []
    spoken = [(clean(w), a, b) for w, a, b in words]
    for i, (w, a, b) in enumerate(spoken):
        if w.lower().rstrip(".,") == "instead":
            start = max(0, a - int(.8 * fps))
            out.append(("MISTAKE", start, start + int(.95 * fps), True))
    start = 0
    for sentence in re.findall(r"[^.?!]+[.?!]?", narration):
        n = len(sentence.split())
        part = spoken[start:start + n]
        if part and n <= 3 and start and not any(x[0] == "MISTAKE" for x in out):
            out.append((" ".join(p[0] for p in part).upper(), part[0][1], min(frames, part[-1][2] + int(.2 * fps)), False))
        start += n
    return out[:2]


class Titles:
    def __init__(self, col, camera, spec, fps):
        self.camera, self.fps = camera, fps
        self.hud = bpy.data.objects.new("Type.hud", None)
        col.objects.link(self.hud)
        self.hud.parent = camera
        words = spec.get("words") or []
        self.words = [(word(col, self.hud, clean(w) or "…", .078), a, b) for w, a, b in words]
        self.slams = []
        if int(spec.get("shot", 0)):
            for body, a, b, plate in plan(words, spec.get("narration", ""), fps, spec["frames"]):
                self.slams.append((slam(col, self.hud, body, plate), a, b))
        else:
            from things import headline
            body = headline(spec.get("narration", ""))
            if body:  # readable from the first frame, before a word is spoken
                self.slams.append((slam(col, self.hud, body, True), 0, min(spec["frames"], int(1.7 * fps))))
        self.spans = [(a, b) for _, a, b in self.slams]

    def update(self, i, lens, focus, near=.62):
        # Close enough to stay in front of the set, near enough to focus to stay sharp.
        distance = focus * near
        tall = distance * self.camera.data.sensor_height / lens
        self.hud.location = (0, 0, -distance)
        self.hud.scale = (tall,) * 3
        for root, a, b in self.slams:
            on = a <= i < b
            _visible(root, on)
            if on:
                t = min(1, (i - a) / max(1, self.fps * .22)) if a else 1
                pop = 1 + .55 * math.sin(math.pi * t) * (1 - t) + (t - 1) ** 3
                root.scale = (root["fit"] * max(.05, pop),) * 3
                root.location = (0, .3, 0)
                root.rotation_euler = (math.radians(-9), math.radians(14 * (1 - t) + 9 + 2 * math.sin(i * .5)), math.radians(6))
        for root, a, b in self.words:
            on = a <= i < b
            _visible(root, on)
            if on:
                t = min(1, (i - a) / max(1, self.fps * .12))
                root.scale = (root["fit"] * (.7 + .3 * t + .14 * math.sin(math.pi * t)),) * 3
                root.location = (0, .325 if lens >= 60 else -.2, 0)  # close-ups: above the head, so the mouth shows
                root.rotation_euler = (math.radians(-8), math.radians(7), 0)
