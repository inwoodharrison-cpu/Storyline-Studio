# Storyline faceted human family

Original low-poly geometry, no third-party models or copied reference images. Arthur and Nina are visually related draft characters for owner approval—not established approved production assets. Each has a 19-bone skeleton, actual weighted meshes, GLB plus native `.blend`, four rendered turntable/studio views, content hashes and generated reference sheet. Named jaw, head and FK limbs can be posed, but these assets do not include word-level phoneme animation, full facial blendshape systems or a validated acting library. Voice directions are descriptive, not recorded voices. Existing Merv assets are separate and preserved.

Regenerate the two original proofs in a **fresh output folder**:

```sh
blender -b -t 4 -P tools/build_character_library.py -- assets/character-library-new
python tools/build_character_reference_sheet.py assets/character-library-new
```

For a new versioned character draft, supply a profile JSON as a second argument. The generator enforces the style's safe name, two shared silhouette families, width/head bounds, material colors and immutable version directory:

```json
{"id":"frank","version":1,"name":"Frank","variant":"courier","personality":"Unreasonably formal apprentice","voice":"Dry, regional UK delivery", "skin":"#ce9674", "hair":"#49362b","top":"#885241","trim":"#313a3d","pants":"#3d5157","shoe":"#292b30","eye":"#584530","width":1.12,"head":1.02}
```

```sh
blender -b -t 4 -P tools/build_character_library.py -- assets/character-library-new frank.json
python tools/build_character_reference_sheet.py assets/character-library-new
```

Run Blender from the application root. Reference compositions require Pillow, use actual rendered pixels, and are deterministic. Rendering can take minutes on CPUs. Do not overwrite pinned versions; visual and owner approval still required. Style generation constrains geometry/mat defaults, not a general AI art generator. The helper `studio/library_actor.py` appends a caller-validated native rig and poses it in Blender.
