"""Studio shots: the cast and the thing in question on a clean sweep of colour,
lit by soft boxes, the way moulded toys are photographed."""
import math

import bmesh
import bpy
from mathutils import Vector

import people

COLOURS = ("2f7fd1", "e0902f", "6db3de", "17a08a", "27338a", "d9465f")
STAGES = ("intro", "reaction", "inspection", "resolution")


def _pedestal(col, root):
    """A clean white plinth from the floor to the underside of the prop."""
    bpy.context.view_layer.update()
    lows = [(o.matrix_world @ Vector(c)).z for o in _tree(root) if o.type == "MESH" for c in o.bound_box]
    top = min(lows) - .005 if lows else 0
    if top < .15:
        return
    d = bpy.data.meshes.new("studio pedestal")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=.3, radius2=.3, depth=top)
    bm.to_mesh(d)
    bm.free()
    d.materials.append(people._material("f3efe6", .45))
    o = bpy.data.objects.new("studio pedestal", d)
    col.objects.link(o)
    o.location = (root.location.x, root.location.y, top / 2)
    edge = o.modifiers.new("Soft edge", "BEVEL")
    edge.width, edge.segments = .03, 4


def wanted(spec):
    return spec.get("scene_type") in STAGES and spec.get("location") not in ("street", "parking") and not spec.get("climax")


def _tree(o):
    yield o
    for child in o.children:
        yield from _tree(child)


def _light(col, loc, energy, size, colour):
    lamp = bpy.data.lights.new("studio soft box", "AREA")
    lamp.energy, lamp.size, lamp.color = energy, size, colour
    o = bpy.data.objects.new("studio soft box", lamp)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def apply(shot):
    col, spec, scene = shot["collection"], shot["spec"], shot["scene"]
    keep = {shot["camera"].name}
    for root in [shot["actor"]] + [o for _, o in shot["props"]]:
        if root:
            keep.update(o.name for o in _tree(root))
    for o in list(col.objects):
        if o.name not in keep:
            col.objects.unlink(o)
    # Bring cast and prop together so both sit comfortably in a tall frame.
    if shot["actor"] and shot["props"]:
        actor = shot["actor"]
        actor.location.x = -.25
        if "base_location" in actor.keys():
            actor["base_location"] = tuple(actor.location)
        root = shot["props"][0][1]
        for _, other in shot["props"][1:]:  # one hero prop per studio shot keeps it clean
            for part in _tree(other):
                if part.name in col.objects:
                    col.objects.unlink(part)
        shift = .32 - root.location.x
        root.location.x += shift
        root["base_location"] = tuple(root.location)
        _pedestal(col, root)
    colour = COLOURS[int(spec.get("shot", 0)) % len(COLOURS)]
    # Floor, curve and wall in one piece, so there is no horizon line.
    profile = [(-9.0, 0.0)] + [(1.5 + 1.1 * math.sin(a), 1.1 - 1.1 * math.cos(a)) for a in (i * math.pi / 2 / 14 for i in range(15))] + [(2.6, 9.0)]
    verts = [(x, y, z - .004) for y, z in profile for x in (-9, 9)]
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(profile) - 1)]
    mesh = bpy.data.meshes.new("studio sweep")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(people._material(colour, .8))
    for p in mesh.polygons:
        p.use_smooth = True
    col.objects.link(bpy.data.objects.new("studio sweep", mesh))
    scene.world = bpy.data.worlds.new("studio air")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.55, .65, .85, 1)
    bg.inputs["Strength"].default_value = .38
    _light(col, (-1.9, -2.2, 2.8), 85, 1.4, (1, .95, .88))
    _light(col, (2.3, -1.6, 1.3), 24, 2.2, (.82, .9, 1))
    _light(col, (1.1, 1.1, 2.7), 65, .6, (1, .9, .75))
    shot["studio"] = True
    shot["graphics_update"] = None
    shot["moving"] = []
