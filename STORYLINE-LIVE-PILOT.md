# Storyline V1.2 — Live Production Pilot / Claude handover

## Links
- Current owner-private hosted preview and live-server entry: https://storyline-studio-v12.wakingchina1.chatgpt.site
- Local authenticated application: http://127.0.0.1:8765/game
- Earlier designs (retain): https://storyline-mission-control.wakingchina1.chatgpt.site ; https://storyline-foundry.wakingchina1.chatgpt.site ; https://storyline-studio-floor.wakingchina1.chatgpt.site ; https://storyline-studio-tycoon.wakingchina1.chatgpt.site
- The hosted Git source contains the React frontend only. No Storyline GitHub repository or Railway deployment was found. The attached source archive is the cumulative local backend and UI upgrade, not a database export.

## Owner startup
1. Stop the old Studio. Back up the entire original installation, particularly data/studio.sqlite3, credentials, .venv, voice models, and original assets. Extract this archive onto the original project, not over the backup. It deliberately excludes live SQLite, credentials and private uploads.
2. On Windows run Launch-Live-Pilot.bat. On macOS/Linux use the existing Python virtual environment, install requirements.txt, and run python launch_live.py. Blender, FFmpeg, FFprobe and local Pocket/Kokoro are needed for the corresponding render features. The pilot starts without them, and reports missing capabilities honestly.
3. Use username studio and the unique session password shown in the local console. Keep the console running. The launcher sets publishing OFF regardless of saved provider configuration.
4. In the live game click Run production now. It performs the real daily workflow, records the episode and actual job results, then opens Admin. It is once-per-day idempotent, not a simulated busy animation. Admin also has a daily schedule and the option to queue a preview if local voice is configured.
5. For mobile testing, optionally install cloudflared from https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/ . With the authenticated local pilot running, start an email-restricted Quick Tunnel in a separate console (cloudflared 2026.9.2+):
   cloudflared tunnel --url http://127.0.0.1:8765 --allowed-mail YOUR_EMAIL
   Open the HTTPS address printed by cloudflared with /game appended, or paste it in the hosted site's live-server address input. Use the email restriction and studio password; don't share the password. The hosted site does not collect credentials. Quick Tunnels are temporary testing only and stop when the console/PC stops. Do not start a public tunnel on an unauthenticated server. No test of the actual owner's tunnel was possible here.
   Official docs: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/
6. Stop the tunnel and Studio when done. No paid dependencies or publishing authorization is introduced by this pilot.

## Claude: work from this source, not a rebuild
Preserve the approved V1 visual identity and original assets, V1/V1.1 fallbacks, real data and config. Read STORYLINE-V1.2.md, this file, README.md, and the existing code. Use Graphify (graphify-out/GRAPH_REPORT.md and graph.json; AST-only graph, graphify update .) for efficient repository navigation. Use the minimum suitable model and usage. Never claim a screenshot, simulation, or structural QA is creative quality. No subscriptions, no real posts without explicit approval, no fabricated analytics.

Project: Python/FastAPI/SQLite + React/Vite/Three.js, native Blender assets, FFmpeg, local voice. Main files:
- server.py HTTP/auth, scheduler, render queue, workflows
- studio/engine.py Store and worker receipts; studio/autopilot.py daily factory
- studio/render.py, studio/poly_scene.py and studio/render_techniques.py native pipeline
- studio/character_library.py, assets/poly-cast, assets/character-library native cast/versioning
- studio/game_progression.py real XP; studio/admin_health.py capabilities and diagnostics
- game-ui/src/App.jsx, World.jsx, Library.jsx, Jarvis.jsx, jarvisCommands.js; dist compiled UI; web/game served compiled game.
- launch_live.py and Launch-Live-Pilot.bat, new secure pilot launcher (local-only unless owner explicitly opens a tunnel)
- tests/ and QA docs.

Priority: first work on the actual owner machine, verify live API and real factory jobs before adding further visuals. Review the bad animation and improve rigging, lip-sync, shot composition, character continuity, natural local voices, and benchmark quality; retain real, persistent reference sheets and original character versions. Then improve immersive campus game, autonomous agents and actual authorized platform APIs. Publishing remains off during testing. Use Hyperframes only if free and compatible for actual post-production overlays/captions, not as a replacement for Blender, or to fake animation. Krea API is not included; no paid services.

Current verified pilot: hosted preview deployed, real authenticated browser click created an episode in an isolated SQLite database, factory status ready, nine worker roles, zero verified uploads, unauthorized request 401, 390px game viewport no overflow. Owner's PC/live database, email-restricted tunnel, final creative benchmark, real social connection and full agent autonomy are NOT verified.

## Optional Vork renderer — evaluated, not selected
User's Facebook reel describes https://github.com/voyager-so/vork (open-source MIT OR Apache-2.0; example media may have separate rights). Its published GPU benchmarks are promising, and it has glTF/USD import, procedural materials, physics, camera rendering, rigging, and 2D motion graphics. This is not evidence of superior Storyline character animation. It requires a compatible GPU; no working local Vork installation or compatible GPU was verified in this environment. Do not use paid cloud. On the owner's supported GPU, benchmark an approved Storyline GLB, identical camera/framing, rig/animation, shadows, 9:16 resolution and sample quality against Blender before adding an opt-in adapter. Preserve Blender native models and rig continuity. If it does not improve actual quality or speed without cost, leave it out.
