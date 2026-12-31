"""Export the factory's characters: python tools/build_characters.py (needs bpy)."""
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
import people

bpy.ops.wm.read_factory_settings(use_empty=True)
col = bpy.context.scene.collection
for i, key in enumerate(k for k in people.CAST if k != "lead"):
    people.build(col, key).location.x = (i - 3.5) * 1.2
# Lighter for phones: the factory sees these small, so they need far fewer triangles.
for o in col.all_objects:
    if o.type == "MESH" and len(o.data.polygons) > 200:
        bpy.context.view_layer.objects.active = o
        mod = o.modifiers.new("phone", "DECIMATE")
        mod.ratio = .35
out = ROOT / "game-ui" / "src" / "studio-workers.glb"
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_yup=True, export_apply=True)
print("WROTE", out, out.stat().st_size)
