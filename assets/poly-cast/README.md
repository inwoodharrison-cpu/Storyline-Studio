# Merv — original low-poly pigeon
A deliberately non-human deadpan recurring comedy character: an angular city pigeon in a mustard work jacket, dark collar, orange work boots and an asymmetrical feather crest. Built directly in Blender from authored mesh contours, extruded polygons, and deliberately faceted shading; no borrowed character, image assets, or model generation service.

## Native character
- `Merv_lowpoly.blend`: self-contained Blender asset; append only collection `POLY_MERV`.
- Main control root: `Merv.root`; forward is **-Y**, nominal height ≈2.29m (including crest), feet at **Z=0**.
- `merv.py`: `build_character(scene,location,heading,scale)`, `append_character(scene,asset_path,location,heading,scale)` and `apply_pose(root,pose,frame=None)`; `blend_pose(root,start,end,amount,frame=None)` makes continuous acting motion. Imported proof keys are cleared by default; use `keep_preview_keys=True` to retain them.
- Poses: `neutral`, `incredulous`, `pointing`. Head, body, beak, eyelids, eyebrows, pupils, wings, elbows, tail are real independent object hierarchies with recorded animation keys. Feet remain planted; no lip-sync or motion capture.
- Character and accessory meshes created from scratch for the project, with original colors and geometric proportions.
- Proof images show actual render output, not conceptual illustration. Approval of design and a full episode render still necessary.

Rebuild inside Blender only, with `blender -b --disable-autoexec --factory-startup --python assets/poly-cast/build_merv.py`.
