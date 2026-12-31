# Merv: The toaster parking ticket — motion benchmark

Original four-shot miniature comedy: receipt-printer toaster, breakfast loading bay, appeals office, then two *forms* of bread. Original native geometry and the retained Merv rig. Source .blend and Blender Python build/render scripts are included; the local render scene can be regenerated with the existing Merv asset. Nothing has been published.

## Reproduction (free local tools)
From this directory, with Blender 4.3 and FFmpeg:
- `blender -b -P build_toaster_benchmark.py` rebuilds the original scene. The prebuilt scene is also provided. A rebuilt .blend will change the scene hash; back up existing frame checkpoints before rerendering.
- `python edit_audio.py` edits the original retained Pocket Marius audition (source WAV included). NumPy is required if regenerating audio; prepared narration/foley WAV is provided.
- `BENCH_WIDTH=216 BENCH_SAMPLES=8 BENCH_STEP=1 blender -b -P render_toaster_benchmark.py` renders all 181 native 24fps frames. The shipped recipe is the exact input hash and settings; if frames are absent this renders them. Use environment variable syntax appropriate to your OS.
- `python assemble_benchmark.py` validates the recipe and combines source frames, sound, and dialogue captions with noise reduction and a 2-frame final hold. Output is 432×768 scaled from 216×384, not native 1080p.
- For a higher fidelity local render, use BENCH_WIDTH=1080 BENCH_SAMPLES=64 BENCH_STEP=1, then pass `--frames frames-1080x1920-64s-1step --width 1080` to the assembly script. This is a suggested local recipe, not a completed or verified full-quality render: allow substantial compute time.

## Eleven-technique assessment
1. True displacement: not applicable at this small interior scale; bump is not true displacement.
2. Fractal trees: not applicable.
3. Alpha masking: not applicable; original opaque geometry.
4. Procedural textures: applied to original materials (noise, color ramps, bump).
5. Soft shadows: applied through Cycles area lights.
6. Ambient occlusion: contact depth from Cycles lighting; no explicit AO pass implemented.
7. Planar reflections: not applicable; no planar mirror/water; ordinary material specular.
8. Flow map: not applicable.
9. Particles: not applicable.
10. Volumetric lighting: not applied; indoor clarity prioritised.
11. Bloom: not applied. Displays use restrained emission.

## Creative and technical limits
Native four-camera animation; mechanical ticket movement and toast reveal; recurring Merv with wing/head/body pose changes. Retained original Pocket Marius stock voice (prior asset documentation: CC BY 4.0 model and donated CC0 stock voice); no music; original procedural non-musical foley. Captions aligned manually to measured phrase boundaries; not phoneme-level or lip-synchronised dialogue. The CPU build lacks OpenImageDenoise and headless Eevee failed to initialise; FFmpeg noise reduction is a preview workaround. Source remains grainy/soft at low native resolution, facial acting and shot staging need further development. This is not the creative approval benchmark or authorised social release.
