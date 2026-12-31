"""Close staging: cast and hero prop arranged to fill a tall frame."""
import math

import bmesh
import bpy
from mathutils import Vector

import people


def _pedestal(col, root, colour):
    """A clean plinth from the floor to the underside of the prop."""
    bpy.context.view_layer.update()
    lows = [(o.matrix_world @ Vector(c)).z for o in _tree(root) if o.type == "MESH" for c in o.bound_box]
    top = min(lows) - .005 if lows else 0
    if top < .15:
        return
    d = bpy.data.meshes.new("studio pedestal")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=.21, radius2=.21, depth=top)
    bm.to_mesh(d)
    bm.free()
    d.materials.append(people._material(colour, .45))
    o = bpy.data.objects.new("studio pedestal", d)
    col.objects.link(o)
    o.location = (root.location.x, root.location.y, top / 2)
    edge = o.modifiers.new("Soft edge", "BEVEL")
    edge.width, edge.segments = .03, 4


def wanted(spec):
    return True


def _tree(o):
    yield o
    for child in o.children:
        yield from _tree(child)


def apply(shot):
    """Stage cast and prop close together for a tall frame, on a small stand."""
    col, scene = shot["collection"], shot["scene"]
    if shot["actor"] and shot["props"]:
        actor = shot["actor"]
        actor.location.x = -.25
        if "base_location" in actor.keys():
            actor["base_location"] = tuple(actor.location)
        root = shot["props"][0][1]
        for _, other in shot["props"][1:]:  # one hero prop keeps the shot clean
            for part in _tree(other):
                if part.name in col.objects:
                    col.objects.unlink(part)
        # Big things stand beside and a little behind the host, small ones on the stand.
        big = bool(root.get("large"))
        root.location.x = .66 if big else .34
        if big:
            root.location.y = .4
        root["base_location"] = tuple(root.location)
        for o in list(col.objects):
            if o.name.split(".")[1:2] in (["display stand"], ["surface"], ["plinth"]):
                col.objects.unlink(o)
        _pedestal(col, root, {"kitchen": "c98a52", "shop": "243563", "station": "223044"}.get(shot["spec"]["location"], "f3efe6"))
    shot["studio"] = True
