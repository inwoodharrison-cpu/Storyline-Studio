"""Pure graphics report contract; all eleven keywords must be assessed."""
VERSION="poly-graphics-v1"
EFFECTS=("displacement_mapping","fractal_trees","alpha_masking","procedural_textures","soft_shadows","ambient_occlusion","planar_reflections","flow_maps","particle_systems","volumetric_lighting","bloom")
STATUS=("Applied","Not applicable","Not yet implemented")
def validate_graphics_report(r,location):
    if not isinstance(r,dict) or r.get("version")!=VERSION or r.get("location")!=location:raise ValueError("Graphics report scope mismatch")
    effects=r.get("effects")
    if not isinstance(effects,dict) or set(effects)!=set(EFFECTS):raise ValueError("All eleven effects required")
    for x in effects.values():
        if not isinstance(x,dict) or x.get("status") not in STATUS or not isinstance(x.get("detail"),str) or not x["detail"].strip():raise ValueError("Invalid effect provenance")
    return r
