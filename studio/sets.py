"""Recolour a stage and add set dressing, so one room makes many different sets."""
import math
import random

import people

THEMES = {
    "morning": {"cream": "f7e2b8", "teal": "e79a62", "teal_dark": "7a5a86", "tile": "f2e6d0"},
    "teal": {"cream": "d8efe9", "teal": "1f8f8a", "teal_dark": "14555c", "tile": "e6efe9"},
    "sunset": {"cream": "ffc9a3", "teal": "d9546a", "teal_dark": "5b2a5e", "tile": "f4d3c0"},
    "candy": {"cream": "ffe3f1", "teal": "ef6fae", "teal_dark": "6b4bb8", "tile": "f6ecfb"},
    "night": {"cream": "4a5378", "teal": "2c6fb0", "teal_dark": "1b2250", "tile": "6a7090"},
    "mint": {"cream": "eafbe7", "teal": "55b97f", "teal_dark": "2d6b55", "tile": "edf6e8"},
}


def _colour(hexcode):
    rgb = [int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in rgb], 1)


def dress(scene, col, look):
    import bpy
    from poly_scene import box, ico, rod
    for key, hexcode in THEMES[look["theme"]].items():
        m = bpy.data.materials.get("PolySet." + key)
        if m and m.use_nodes:
            node = m.node_tree.nodes.get("Principled BSDF")
            if node and not node.inputs["Base Color"].is_linked:
                node.inputs["Base Color"].default_value = _colour(hexcode)
    rng = random.Random(look["theme"] + "".join(look["decor"]))
    for item in look["decor"]:
        if item == "plants":
            for x in (-1.75, 1.8):
                box("pot", col, None, (x, 1.35, .22), (.42, .42, .44), "teal")
                for i in range(9):
                    a = i * 2.4
                    ico("leaf", col, None, (x + .2 * math.cos(a), 1.35 + .16 * math.sin(a), .55 + .09 * i), (.19, .15, .2), "leaf")
        elif item == "crates":
            for x, z, s in ((1.75, .25, .5), (1.78, .68, .36), (-1.85, .22, .44)):
                box("crate", col, None, (x, 1.6, z), (s, s, s), "wood")
        elif item == "boxes":
            for i in range(5):
                box("parcel stack", col, None, (-1.95 + .2 * (i % 2), 1.5, .16 + .3 * i), (.5 - .04 * i, .4, .28), "amber")
        elif item == "lamps":
            for x in (-1.1, 1.1):
                rod("cord", col, None, (x, .9, 3.5), (x, .9, 2.75), .012, "dark")
                ico("shade", col, None, (x, .9, 2.68), (.26, .26, .16), "gold")
        elif item == "posters":
            for x in (-1.5, 1.5):
                box("poster", col, None, (x, 2.55, 1.9), (.66, .04, .9), "paper")
                box("poster art", col, None, (x, 2.52, 2.0), (.52, .02, .46), rng.choice(("red", "blue", "gold", "olive")))
        elif item == "bunting":
            for i in range(15):
                x = -2.1 + .3 * i
                box("flag", col, None, (x, 1.4, 2.75 + .1 * math.cos(x * 1.5)), (.17, .02, .2), ("red", "gold", "blue", "olive")[i % 4])
