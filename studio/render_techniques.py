"""Honest per-shot graphics plan and native Blender scene evidence.

An authored technique is not proof of visual quality. The report records
actual scene configuration separately from human visual review.
"""
from __future__ import annotations
import re

TECHNIQUES = (
    "displacement_mapping", "fractal_trees", "alpha_masking",
    "procedural_textures", "soft_shadows", "ambient_occlusion",
    "planar_reflections", "flow_maps", "particle_systems",
    "volumetric_lighting", "bloom",
)

def graphics_plan(spec: dict) -> list[dict]:
    description = " ".join(str(spec.get(key, "")) for key in
        ("title", "visual", "location", "props", "action")).lower()
    def has(pattern): return bool(re.search(pattern, description))
    likely = {
        "displacement_mapping": has(r"terrain|cliff|rock|stone|rough ground"),
        "fractal_trees": has(r"tree|forest|park|woodland"),
        "alpha_masking": has(r"foliage|leaves|fern|vine|tree|forest"),
        "procedural_textures": True,
        "soft_shadows": True,
        "ambient_occlusion": True,
        "planar_reflections": has(r"mirror|water|puddle|reflective|polished floor"),
        "flow_maps": has(r"river|waterfall|current|flowing water|waves|foam"),
        "particle_systems": has(r"rain|snow|sparks|dust|spray|storm"),
        "volumetric_lighting": has(r"fog|haze|mist|beam|smoke|storm"),
        "bloom": has(r"emissive|glow|neon|brilliant light|lightning|screen"),
    }
    return [{"technique": name, "status": "missing" if likely[name] else "not_applicable",
             "reason": "Suggested by shot description; native implementation not yet verified."
             if likely[name] else "No relevant surface or effect specified; reconsider during art direction.",
             "verification": "plan_only"} for name in TECHNIQUES]

def inspect_blender_scene(scene, spec: dict) -> list[dict]:
    report = graphics_plan(spec)
    objects = list(scene.objects)
    materials = {m for ob in objects if getattr(ob, "type", "") == "MESH" for m in ob.data.materials if m}
    materials = [m for m in materials if m.use_nodes and m.node_tree]
    nodes = [n for m in materials for n in m.node_tree.nodes]
    def tagged(tag): return [ob.name for ob in objects if ob.get("storyline_technique") == tag]
    physical = scene.render.engine in ("CYCLES", "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT")
    proof = {
        "displacement_mapping": [ob.name for ob in objects for mod in ob.modifiers
            if mod.type == "DISPLACE" and mod.show_render and abs(mod.strength) > 0],
        "fractal_trees": tagged("fractal_trees"),
        "alpha_masking": [m.name for m in materials for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"
            and n.inputs.get("Alpha") and n.inputs["Alpha"].is_linked],
        "procedural_textures": [n.name for n in nodes if n.type in {"TEX_NOISE","TEX_VORONOI","TEX_MUSGRAVE","TEX_WAVE"} and any(o.is_linked for o in n.outputs)],
        "soft_shadows": [ob.name for ob in objects if ob.type=="LIGHT" and ob.data.type=="AREA" and ob.data.energy>0 and ob.data.size>.2] if physical else [],
        "ambient_occlusion": [n.name for n in nodes if n.type=="AMBIENT_OCCLUSION" and any(o.is_linked for o in n.outputs)] if physical else [],
        "planar_reflections": [ob.name for ob in objects if ob.type=="LIGHT_PROBE" and ob.data.type=="PLANE"] if scene.render.engine in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT") else [],
        "flow_maps": tagged("flow_maps"),
        "particle_systems": [ob.name for ob in objects if len(ob.particle_systems)] + tagged("particle_systems"),
        "volumetric_lighting": [n.name for n in nodes if n.type in {"VOLUME_SCATTER","PRINCIPLED_VOLUME"} and any(o.is_linked for o in n.outputs)] if physical else [],
        "bloom": [n.name for n in scene.node_tree.nodes if n.type=="GLARE" and n.glare_type=="FOG_GLOW" and any(o.is_linked for o in n.outputs)] if physical and scene.use_nodes and scene.node_tree else [],
    }
    for row in report:
        names=proof[row["technique"]]
        if names:
            row.update(status="applied", reason="Native scene configuration contains matching evidence.",
                       verification="native_scene_inspection_not_visual_approval",
                       evidence=list(dict.fromkeys(names))[:12])
    return report
