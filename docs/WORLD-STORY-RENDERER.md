# World Story renderer

An independent renderer for authored, supported `world-story` plans, using the existing cast GLBs from `game-ui/src/cast-glb`. It does not change the legacy renderer. The vendored MIT source in `video-maker/` retains the original author attribution/license. The caption font has its own included OFL license. Three.js and Playwright are pinned by the npm lock. No browser binaries, dependency folders, caches, frame sequences or rendered demos should be committed.

## Run on a render machine

- Install Node.js, Python, FFmpeg/ffprobe.
- Install free Python packages `edge-tts`, NumPy, SciPy.
- Run `npm ci` in `video-maker`. Use a working installed Chromium/Chrome, or install Playwright's free Chromium headless shell (`npx playwright install chromium --only-shell`). Set `STORYLINE_CHROMIUM` to its executable if automatic discovery cannot find it. `PLAYWRIGHT_BROWSERS_PATH` is honored when set. A browser wrapper which cannot execute is rejected.
- The five exact cast files must remain present. `studio.world_render.available()` tests local prerequisites; it does not guarantee remote voice availability or runtime GPU quality.

The adapter accepts an output MP4 path or a directory (writing episode.mp4). It takes the native validated kit schema (title, narrator, places, lines, line shots). It fixes cast slot IDs, voice and music policy. Each render uses a fresh temporary working directory beside the destination. Voice uses Microsoft Edge free UK neural TTS, actual returned word boundaries and sample-exact line concatenation. The worker first renders a contact sheet and samples frame composition at 0.1 s intervals. For fixable framing issues only, the adapter widens the camera frame up to 1.65 and repeats the sheet/QA at most twice, with unchanged narration, cast, actions, cuts and shot timeline. Persistent QA issues fail before full render; this is automated geometry QA, not creative review. It then renders deterministic frame times at 30 fps (360×640 preview; 1080×1920 full), mixes narration and only explicitly authored in-shot soft bonks (never music or cut sounds), masters the audio, verifies encoded true peak, integrated loudness, decoded frame count, exact dimensions and audio stream, then atomically promotes the finished MP4. Output includes exact shot start/end times, frame count, measured loudness, and any accepted action-only audio cues; preview/full aren't promises that a joke is good or a character motion is perfect.

The actual network voice service must be reachable; no paid provider or estimated word timings are substituted. QA or unavailable dependencies stop the job. No publishing, account access or auto-download of dependencies at runtime. A pause sentinel stops the active stage, deletes temporary work, and does not promote a partial film. Resume means re-rendering, not a promised frame checkpoint.

Tests: `python -m unittest discover -s tests -p test_world_render.py`. Set `STORYLINE_WORLD_INTEGRATION=1` for the real short render test after installing prerequisites. 
