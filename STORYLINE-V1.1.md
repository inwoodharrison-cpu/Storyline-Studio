# Storyline Studio V1.1

Upgrade for the existing local Storyline workspace, not a replacement database.

1. Keep a backup of the current directory (especially data/ and configuration). Stop the running app.
2. Extract this cumulative upgrade ZIP into the existing project directory, allowing included files to be replaced. It contains the previously released V1 upgrade and the V1.1 changes; it does not contain data/ or credentials. If installing from scratch, first follow STORYLINE-V1.md and restore the earlier archive chain.
3. Start with the existing Launch-Studio.bat or original local server command and visit http://127.0.0.1:8765/game.
4. Private hosted snapshot preview: https://storyline-studio-v11.wakingchina1.chatgpt.site. The approved V1 preview remains unchanged at https://storyline-studio-v1.wakingchina1.chatgpt.site. Only the authenticated local workspace runs actual jobs.

## Added in V1.1
- Jarvis: exact ID or uniquely matched episode title selection, production queue, episode brief and next action, review summary and daily missions. Example: “open episode 4 then episode brief”. No guessed ambiguous selections.
- Confirmed actual Story Room ideas, draft creation (idempotent), and individual Researcher, Writer, Storyboard Artist and Reviewer stages via existing backend. Example: “find three funny video ideas”, “create idea 1”, “assign the researcher”, “assign the writer”. Ideas come from the original curated story room; no claims of live trend discovery.
- Actual stage-derived next-work recommendation in Reel Workshop; no synthetic missions, XP, worker activity, or audiences. Protected approving/publishing/deleting commands remain blocked.
- Four-shot original Merv comedy motion benchmark, native Blender scene and reproducible render/edit scripts in assets/poly-style/toaster-ticket. This is a motion preview, not a final publishing-ready 1080p video, and is not inserted into the live queue or approved. Retains the original Marius stock narration audition.

## Verification
- Five JavaScript command/progression tests passed.
- Three isolated backend game route tests (including stage dispatch, idempotency, actual progression); five isolated progression tests passed.
- Authenticated desktop Chromium browser tested true idea generation, draft creation, research/writer stage dispatch, queue recommendations, episode selection, and protected action blocking.
- Emulated 390×844 mobile Chromium tested actual live navigation and snapshot mutation lock; no horizontal overflow. Physical microphone/device performance are not verified.
- Precompiled frontend built successfully, hosted recorded preview deployment succeeded. Existing V1 original archive remains intact. No paid dependency/configuration added.
- Direct platform publishing, authenticated metrics, true live trend viewing, and complete autonomous multi-agent production remain outstanding. No posts were made and no fabricated data was inserted.

For benchmark assembly and graphics technique assessment see assets/poly-style/toaster-ticket/README.md.
