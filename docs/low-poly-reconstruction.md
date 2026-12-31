# Recovered opt-in low-poly renderer
This is a source reconstruction after the workspace interrupted. It is not byte-identical to the previous individually verified render implementation; no new full-quality video or creative approval is claimed. Keep legacy default.

Use `render_episode(story, output, style_profile="low_poly")`. Registered Merv (or no cast) uses the original native asset, not a toy fallback. Six stage types: shop, parking, street, station, kitchen, portrait. Eighteen explicit typed prop IDs include checkout, lemon and trolley. Invalid cast, location and action fail closed. Real normalized PCM energy drives the native jaw, authored poses drive gesture, trusted word timings can cue accent only. Not phoneme lip-sync. Render cache includes local scene, asset, performance and optional effects source identities.

Opting into low_poly enables per-scene eleven-effect reports by default. Set `STORYLINE_POLY_GRAPHICS=0` only for explicit plan-only renders; legacy remains separate. Blender Cycles denoising defaults disabled for compatibility with builds lacking OIDN; only set `STORYLINE_CYCLES_DENOISE=1` if supported locally.
- Displacement mapping: actual exterior subdivided mesh and procedural displacement map.
- Fractal trees: local recursive geometry.
- Alpha masking: procedural radial cutout on leaf cards.
- Procedural textures: muted noise, color ramp, bump on materials.
- Soft shadows: broad area/Sun sources, not PCSS.
- Ambient occlusion: Cycles node only; EEVEE dedicated AO marked unimplemented.
- Planar reflections: not yet implemented in these stages. Native Blender 4.3 PLANE probe requires Screen-Trace. 
- Flow maps: not applicable to dry scenes. A water lab was drafted before the workspace outage but not saved or tested.
- Particle systems: deterministic instanced keyframed rain in storm exterior only; not physics.
- Volumetric lighting: bounded atmosphere with rain only.
- Bloom: compositor glow only when checkout emits.
Reports describe authored scene configuration, not verified pixel quality. No external model or music used. Original Merv asset is required separately.
