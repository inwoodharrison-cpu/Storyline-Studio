# Original Merv look-development: The Parking Receipt

**Not an approved episode.** A deliberately small original three-beat comedy scene. Merv pays £2.80, the parking kiosk dispenses an absurdly long thermal receipt, and Merv reacts with a deadpan expression. No external creator assets, samples, music or generated claims of audience response.

- The exact original Merv native collection was appended (87 descendants), not rebuilt.
- Original covered-carpark set, machined kiosk, fictional Parkmate display, signage, conduits, bollards, thermal receipt mesh and animated shape key.
- Three distinct actual camera cuts across 72 source-frame positions at 24fps: transaction (1–21), paper (22–42), reaction (43–72).
- Pose, eye and head keys deliberately change across the sequence. No phoneme lip-sync claim.
- Three **real rendered** 360×640 frames at source frames 8, 35, 57, using Cycles CPU 24 samples. Raw frames retained in `raw-renders/`; `proof-*.png` copies have FFmpeg nonlocal-means denoise applied. Residual grain remains, and these stills are not final quality. Headless EEVEE failed to initialize reliably; local Blender 4.3.2 lacks OIDN.
- The included 3-second WAV is locally authored mechanical Foley only (motor, card-reader chirp, paper noise), no speech or music.

`scene-verification.json` records actual native metadata assertions and all eleven techniques. Four applied with scene evidence: displaced granite kerb geometry, procedural surfaces, Cycles soft area shadows, floor AO. The others were judged not relevant in a dry, clear concrete interior; none is represented as implemented in this scene just because of a word in a prompt. No paid services.

## Rebuild or render locally

Native blend is self-contained. With original `assets/poly-cast/Merv_lowpoly.blend` and `merv.py` installed:

```sh
blender -b --disable-autoexec --factory-startup --python build_parking_scene.py
blender -b --disable-autoexec --factory-startup --python verify_parking.py
python parking_foley.py
```

Optional `STORYLINE_MERV_ASSET` absolute file path if asset is not in the known relative location. The on-disk source uses the loaded Barlow Condensed font when installed, otherwise Blender's built-in font. For repeatable native frame rendering use `render_parking_checkpoint.py` (atomic per-frame commits; exact source/settings checkpoint identity; default full-resolution 1080×1920, 24fps; configurable CPU sample settings). No app backend, progression or publishing records are touched.

Actual dialogue, complete story development, natural voiceover, precise caption alignment and full-quality sequence review are still required before release.

## Verified motion proof

`merv-parking-motion-proof.mp4` is an actual 3-second H.264/AAC motion proof, 180×320 at 24 source/render/output fps; 72 separately rendered native Cycles frames (6 samples) and 72 distinct decoded frames. FFmpeg decoded both streams without errors. Resume test reused the completed first frame rather than re-rendering. Eight decoded frames were visually sampled in `motion-contact-sheet.png`; the joke, paper feed, camera cuts and Merv's changed acting are visible, but the low-resolution sample is deliberately grainy. `motion-verification.json` is the actual verification result. Foley-only audio is intentionally quiet (measured -33.1 dB mean/−17 dB peak). This is not a release and not a finished voiced episode.
