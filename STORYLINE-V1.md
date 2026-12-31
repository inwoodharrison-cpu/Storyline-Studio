# Storyline Studio V1 — local upgrade

**Run the real production application on your existing Storyline installation.** The hosted Studio V1 is a private interactive recorded preview and has no connection to your local database. It cannot start real jobs, earn XP, approve or publish.

## Install
1. Back up your entire current Storyline directory, especially data/ and local configuration. Stop the server.
2. On the current V0.9 installation, extract this update ZIP into the project root, allowing files named in this update to be replaced. Do not delete any existing project files. If starting from retained archives, extract V0.4 full, V0.8 upgrade, V0.9 upgrade and Original Blender Assets in that order first.
3. Start using the existing Launch-Studio.bat or existing local server command. Open http://127.0.0.1:8765/game. Use / for the original production interface and /floor for the previous 3D floor. The older game source/site remains in its original archive; the V0.9 entry HTML is retained as index-v0.9.html (its old compiled assets must be retained).
4. Your existing database, existing settings and authentication stay in place. The additive render-attempt table is created on startup. No data/ or secrets are included. No paid dependency was added.

## New and verified
- New native Blender/GLB campus: 8 room groups, 34,892 triangles, 29 PBR materials and 3 original embedded procedural textures. Matte physical-material HUD, focusable rooms, camera controls, event history, mobile inspector and navigation, idle render throttling.
- Jarvis, adapted from the owner's Hazway command/voice architecture: typed and browser-native voice commands, navigation, chained read-only status, local plan/render requests requiring confirmation. No trading logic or publishing/approval commands. Actual voice support depends on browser/device and may use its built-in speech service; physical microphone and uninterrupted iPhone calls were not verified.
- Repaired archive-chain omissions in game projection and task tracking. Durable local render attempts, duplicate claim prevention and interrupted-job recovery preserve recipe-keyed frame checkpoints.
- Uploaded reconstructed low-poly renderer integrated as an optional native Merv renderer. Select a supported Merv scene plan and local free narration provider in Reel Workshop. Legacy remains default; incompatible style settings fail closed. For the low-poly renderer: shop, parking, street, kitchen, portrait, station; supported typed props/actions in studio/poly_timing.py. A basic FFmpeg voice is an explicitly labelled fallback, not production-quality voice. No paid API selected by the game.
- Every scene plan assesses all eleven techniques. Native graphics receipts record actual configuration separately from visual approval. In the original campus, geometric displacement, recursive trees, original procedural textures and soft shadow lighting are implemented; dedicated ambient occlusion/PCSS and unused conditional effects are not claimed. Native low-poly storm smoke records 8 applied, planar reflections not yet implemented, and flow/bloom not applicable; these are not all visually apparent within the portrait crop.
- Original Merv parking-receipt animation: three-second 24fps proof, 72 actually rendered distinct frames with mechanical original Foley. Native source, stills, verification and contact sheet included in assets/poly-style/parking-receipt/. Separate tiny indoor and outdoor low-poly smoke artifacts included. None is an approved finished episode.

## QA scope
- Isolated backend data (no owner data touched): 95 focused regression tests: 88 passed, 7 optional-dependency skips; new graphics and uploaded renderer tests passed; real game-plan calls and actual persisted XP checked. All 11 navigation destinations with genuine local API were exercised in desktop Chromium 1440×900 and emulated mobile 390×844, plus room selection, mobile inspector and typed Jarvis navigation; no horizontal overflow in tested layouts.
- Browser native microphone, real device FPS, exact full-quality creative output, every technical effect in every scene, original source research viewing, direct Instagram/TikTok/YouTube publishing and authenticated analytics are NOT verified. No automatic external publishing or fabricated audience data. Full-quality voiced, caption-aligned and creatively approved content is still outstanding.
- Existing local server, game projections and auth are maintained. The snapshot in the game source is clearly marked recorded and never persisted to the real store.

## Rebuild frontend if needed
Node 20+; from game-ui run npm ci and npm run build. Then from the project root run python tools/install-game-build.py. Shipped web/game is already compiled. Blender sources and repeatable render tools remain local, open-source and free.
