# Graph Report - base  (2026-12-31)

## Corpus Check
- 125 files · ~67,938 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: .bat 3, .glb 2, (none) 1)

## Summary
- 1263 nodes · 3334 edges · 67 communities (53 shown, 14 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 136 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- social_transport.py
- admin_health.py
- blender_scene.py
- research_growth.py
- os
- FloorEngine
- kokoro_voice.py
- .create_episode
- WorkflowError
- floor-source/package.json
- game-ui/package.json
- server.py
- whisperx_words.py
- pocket_voice.py
- game-ui/src/App.jsx
- Storyline V1.2 — Live Production Pilot / Claude handover
- World.jsx
- normalise_storyboard
- floor-source/src/App.jsx
- Storyline Studio
- audio_timing.py
- openmontage_local.py
- poly_scene.py
- os
- social_queue.py
- jarvisCommands.js
- hashlib
- autopilot.py
- character_library.py
- motion_qa.py
- Library.jsx
- story_room.py
- build_character_library.py
- design-toolkit/package.json
- Store
- math
- creative_review.py
- Jarvis
- render.py
- Filmcraft references — 30 December 2026
- .__init__
- Optional OpenMontage local toolkit
- Short-film production reference: single character, scene plan, continuity
- Model-derived word captions (free, local)
- Storyline • motion direction and local QA
- Storyline Studio V1 — local upgrade
- Storyline design toolkit
- Storyline production upgrade V0.8
- Dex — character look-development
- inline.mjs
- subprocess
- Zero-spend publishing pilot
- Storyline Studio V1.1
- run-blendy-mcp.sh
- setup-pocket-linux.sh
- Optional local neural narration
- launch-blendy.sh
- setup-pocket-windows.ps1
- BLENDY.md
- audio-timing.md
- low-poly-reconstruction.md
- floor-source/README.md
- game-ui/README.md
- STUDIO-TYCOON-V0.9.md
- Storyline V1.2 — local studio upgrade (31 December 2026)

## God Nodes (most connected - your core abstractions)
1. `Store` - 66 edges
2. `WorkflowError` - 60 edges
3. `render_episode()` - 38 edges
4. `utc_now()` - 31 edges
5. `normalise_storyboard()` - 26 edges
6. `empty()` - 23 edges
7. `group()` - 23 edges
8. `cube()` - 21 edges
9. `SocialTransportTests` - 20 edges
10. `progression()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `Optional public YouTube metadata` --references--> `refresh_youtube()`  [INFERRED]
  docs/research-growth.md → studio/research_growth.py
- `Editable inputs` --references--> `airliner()`  [INFERRED]
  docs/renderer.md → studio/blender_scene.py
- `Editable inputs` --references--> `bell()`  [INFERRED]
  docs/renderer.md → studio/blender_scene.py
- `Editable inputs` --references--> `clipboard()`  [INFERRED]
  docs/renderer.md → studio/blender_scene.py
- `Editable inputs` --references--> `clock()`  [INFERRED]
  docs/renderer.md → studio/blender_scene.py

## Import Cycles
- None detected.

## Communities (67 total, 14 thin omitted)

### Community 0 - "social_transport.py"
Cohesion: 0.08
Nodes (39): apply(), file_path(), load(), save(), accounts(), _api_url(), _b64(), _buffer_channels() (+31 more)

### Community 1 - "admin_health.py"
Cohesion: 0.08
Nodes (33): build_admin_health(), _integer(), _optional_status(), _optional_tools(), _provider_status(), _read_db(), _rows(), _safe_token() (+25 more)

### Community 2 - "blender_scene.py"
Cohesion: 0.10
Nodes (56): Editable inputs, Export, audio and quality, Local animated episode renderer, Test, airliner(), airplane_seat(), airport_window(), arc_line() (+48 more)

### Community 3 - "research_growth.py"
Cohesion: 0.09
Nodes (23): growth_youtube(), _api_get(), _api_video_id(), benchmark(), _cached_api(), dashboard(), _date(), _enum() (+15 more)

### Community 5 - "FloorEngine"
Cohesion: 0.27
Nodes (9): FloorEngine(), animate(), box(), draw(), face(), station(), syncVideo(), textTexture() (+1 more)

### Community 6 - "kokoro_voice.py"
Cohesion: 0.09
Nodes (18): main(), Config, _config(), configured(), _hash_file(), KokoroUnavailable, _package_ready(), _pcm() (+10 more)

### Community 7 - ".create_episode"
Cohesion: 0.18
Nodes (3): parse(), Engine, GameRoutes

### Community 8 - "WorkflowError"
Cohesion: 0.14
Nodes (13): discover(), do_render(), reference_file(), render(), counts(), j(), platform(), positive_id() (+5 more)

### Community 9 - "floor-source/package.json"
Cohesion: 0.08
Nodes (32): dependencies, gsap@^3.15.1, @gsap/react@^2.1.2, lucide-react@0.468.0, react@19.1.1, react-dom@19.1.1, smooothy@^0.0.35, three@0.183.0 (+24 more)

### Community 10 - "game-ui/package.json"
Cohesion: 0.08
Nodes (32): dependencies, gsap@^3.15.1, @gsap/react@^2.1.2, lucide-react@0.468.0, react@19.1.1, react-dom@19.1.1, smooothy@^0.0.35, three@0.183.0 (+24 more)

### Community 11 - "server.py"
Cohesion: 0.05
Nodes (51): add_source(), admin_health(), advance(), approve(), build_character(), cancel_social(), character_approve(), character_cast() (+43 more)

### Community 12 - "whisperx_words.py"
Cohesion: 0.15
Nodes (14): align_scene(), _check_alignment(), _clean(), _digest(), _duration(), _key(), _packages_present(), _paths() (+6 more)

### Community 13 - "pocket_voice.py"
Cohesion: 0.16
Nodes (12): _config(), configured(), _normalise(), _platform_binary(), pocket_scene(), PocketUnavailable, _ready(), _sha() (+4 more)

### Community 14 - "game-ui/src/App.jsx"
Cohesion: 0.22
Nodes (15): App(), inspector(), Badge(), cap(), date(), fmt(), level(), LiveConnection() (+7 more)

### Community 15 - "Storyline V1.2 — Live Production Pilot / Claude handover"
Cohesion: 0.40
Nodes (4): Claude: work from this source, not a rebuild, Links, Owner startup, Storyline V1.2 — Live Production Pilot / Claude handover

### Community 16 - "World.jsx"
Cohesion: 0.16
Nodes (22): along(), assetURL(), dist(), easing(), FOOTPRINTS, gridID(), gridPos(), gridWalkable() (+14 more)

### Community 17 - "normalise_storyboard"
Cohesion: 0.11
Nodes (8): _clean(), normalise_storyboard(), graphics_plan(), inspect_blender_scene(), _typed_props(), RendererContract, TechniquesTest, RigContract

### Community 18 - "floor-source/src/App.jsx"
Cohesion: 0.11
Nodes (17): App(), asNumber(), campaign, clamp(), COLORS, FloorDialog(), phases, PRESET (+9 more)

### Community 19 - "Storyline Studio"
Cohesion: 0.09
Nodes (18): Filmcraft rendering library, Local look-development proof, Owner-selected voice, Platforms / setup, Pocket TTS narration (free, local), Provenance and permissions, Free social publishing, Integration contract (+10 more)

### Community 20 - "audio_timing.py"
Cohesion: 0.17
Nodes (10): analyze_file(), analyze_render(), analyze_samples(), _intervals(), main(), propose_cuts(), _seconds(), _validate_cuts() (+2 more)

### Community 21 - "openmontage_local.py"
Cohesion: 0.18
Nodes (12): _asset(), catalog(), _env(), main(), OpenMontageUnavailable, _owned_root(), _probe(), _python() (+4 more)

### Community 22 - "poly_scene.py"
Cohesion: 0.05
Nodes (46): Choose a lighting profile by story location, aim_camera(), apply_profile(), atmosphere_box(), chase_camera(), _emission_present(), _glow(), instance() (+38 more)

### Community 23 - "os"
Cohesion: 0.19
Nodes (7): analyze_local(), ffprobe(), configured(), eleven_scene(), redirect_request(), VoiceError, words_from_alignment()

### Community 24 - "social_queue.py"
Cohesion: 0.20
Nodes (11): queue_social(), account_list(), cancel(), checked_path(), init(), list_jobs(), queue(), required_credits() (+3 more)

### Community 25 - "jarvisCommands.js"
Cohesion: 0.20
Nodes (15): answerStatus(), blocked(), count(), helpText, named(), nextProductionTask(), normaliseCommand(), number() (+7 more)

### Community 26 - "hashlib"
Cohesion: 0.29
Nodes (5): get(), main(), run(), sha(), _sha_compat()

### Community 27 - "autopilot.py"
Cohesion: 0.20
Nodes (7): autopilot_settings(), configure(), init(), _record(), run(), status(), import_catalog()

### Community 29 - "character_library.py"
Cohesion: 0.25
Nodes (11): recommend_cast(), run_daily(), approve(), assign(), cast_for(), create_character(), digest(), init() (+3 more)

### Community 30 - "motion_qa.py"
Cohesion: 0.14
Nodes (12): audit(), file_hash(), local_media(), main(), record_tool(), run_capture(), video_info(), main() (+4 more)

### Community 31 - "Library.jsx"
Cohesion: 0.20
Nodes (8): Admin(), load(), run(), CATALOG, CharacterLibrary(), load(), write(), sheetUrls

### Community 32 - "story_room.py"
Cohesion: 0.17
Nodes (6): episode_payload(), _find(), list_ideas(), _norm(), script_for(), StoryRoomTests

### Community 33 - "build_character_library.py"
Cohesion: 0.27
Nodes (11): block(), build(), ellipsoid(), loft(), look(), material(), mesh(), render_sheet_parts() (+3 more)

### Community 34 - "design-toolkit/package.json"
Cohesion: 0.19
Nodes (13): dependencies, gsap@^3.15.1, @gsap/react@^2.1.2, inspo-mcp@^0.2.0, smooothy@^0.0.35, gsap, @gsap/react, smooothy (+5 more)

### Community 37 - "math"
Cohesion: 0.23
Nodes (6): cues(), derive_scene_performance(), num(), validate_performance(), validate_scene(), Reconstructed

### Community 38 - "creative_review.py"
Cohesion: 0.27
Nodes (4): check_hook(), rank_references(), review_story(), CreativeReviewTest

### Community 40 - "Jarvis"
Cohesion: 0.55
Nodes (11): Jarvis(), confirm(), eligible(), endSession(), listen(), queueListen(), run(), say() (+3 more)

### Community 41 - "render.py"
Cohesion: 0.20
Nodes (13): validate_graphics_report(), _caption_word(), _captions(), _clock(), _has_flite(), _probe(), render_episode(), RenderError (+5 more)

### Community 43 - "Filmcraft references — 30 December 2026"
Cohesion: 0.25
Nodes (7): Chase graphics reference (muted visual inspection), Cinematography and Blender, Filmcraft references — 30 December 2026, Research library, Semigenius, user-supplied inspiration, Shot design gates, Tony's racing graphics reel, user-supplied

### Community 44 - ".__init__"
Cohesion: 0.08
Nodes (4): init(), ExternalJobTracking, FloorBackend, RenderLifecycle

### Community 45 - "Optional OpenMontage local toolkit"
Cohesion: 0.29
Nodes (6): Future use and licensing, Optional OpenMontage local toolkit, Reproduce the source-only setup (Linux, Python 3.12 verified), Use from the Storyline project directory, Verified evidence (30 December 2026), What it can do now

### Community 47 - "Short-film production reference: single character, scene plan, continuity"
Cohesion: 0.33
Nodes (5): Adapt the method locally, without a new paid provider, Observed source, Original short-film planning template, Short-film production reference: single character, scene plan, continuity, Why the hosted service is not installed

### Community 48 - "Model-derived word captions (free, local)"
Cohesion: 0.33
Nodes (5): Actual original narration proof, API contract, Installation, Model-derived word captions (free, local), Open-source provenance

### Community 49 - "Storyline • motion direction and local QA"
Cohesion: 0.33
Nodes (5): Direction gate before animation, Installation and licensing, Run the actual offline quality gate, Storyline • motion direction and local QA, Verification evidence

### Community 51 - "Storyline Studio V1 — local upgrade"
Cohesion: 0.33
Nodes (5): Install, New and verified, QA scope, Rebuild frontend if needed, Storyline Studio V1 — local upgrade

### Community 53 - "Storyline design toolkit"
Cohesion: 0.40
Nodes (4): Additional free, installable design tooling, Installed open/free tools, Reference services (free material only), Storyline design toolkit

### Community 56 - "Storyline production upgrade V0.8"
Cohesion: 0.40
Nodes (4): Production improvements, Storyline production upgrade V0.8, Verified on the cloud computer, Windows or Linux

### Community 57 - "Dex — character look-development"
Cohesion: 0.50
Nodes (3): Dex — character look-development, Use in Storyline Studio, Verification state

### Community 59 - "subprocess"
Cohesion: 0.28
Nodes (6): kokoro_scene(), assemble(), main(), prepare(), step(), _wav_write()

### Community 60 - "Zero-spend publishing pilot"
Cohesion: 0.50
Nodes (3): Current evidence, Proposed test, Zero-spend publishing pilot

### Community 61 - "Storyline Studio V1.1"
Cohesion: 0.50
Nodes (3): Added in V1.1, Storyline Studio V1.1, Verification

### Community 62 - "run-blendy-mcp.sh"
Cohesion: 0.50
Nodes (3): BLENDER_HOST, BLENDER_PORT, run-blendy-mcp.sh script

### Community 63 - "setup-pocket-linux.sh"
Cohesion: 1.00
Nodes (3): get(), setup-pocket-linux.sh script, verify()

### Community 76 - "Storyline V1.2 — local studio upgrade (31 December 2026)"
Cohesion: 0.29
Nodes (6): Character Library, Gameplay and Jarvis, Graphify, Production factory, QA and limitations, Storyline V1.2 — local studio upgrade (31 December 2026)

## Knowledge Gaps
- **3 isolated node(s):** `BLENDER_HOST`, `BLENDER_PORT`, `BLENDER_USER_SCRIPTS`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 345 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Store` connect `Store` to `admin_health.py`, `research_growth.py`, `os`, `.create_episode`, `WorkflowError`, `server.py`, `os`, `social_queue.py`, `autopilot.py`, `story_room.py`, `.__init__`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 11 inferred relationships involving `Store` (e.g. with `AdminHealth` and `AppWorkflow`) actually correct?**
  _`Store` has 11 INFERRED edges - model-reasoned connections that need verification._
- **What connects `BLENDER_HOST`, `BLENDER_PORT`, `BLENDER_USER_SCRIPTS` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `social_transport.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07747747747747748 - nodes in this community are weakly interconnected._
- **Why does `WorkflowError` connect `WorkflowError` to `os`, `.create_episode`, `server.py`, `social_queue.py`, `autopilot.py`, `character_library.py`, `Store`, `.__init__`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `WorkflowError` (e.g. with `list_characters()` and `AppWorkflow`) actually correct?**
  _`WorkflowError` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `admin_health.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07609427609427609 - nodes in this community are weakly interconnected._