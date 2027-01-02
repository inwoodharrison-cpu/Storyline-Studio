# World Story (original rule-based shorts)

The new format is an opt-in production lane inside the same Storyline episode store, not a separate studio. Original clay remains selectable; existing drafts and films keep their format. Smack Ops is unchanged.

1. Open Make → World Story, enable the format. Use the updated worker. The page uses actual worker heartbeats and episode receipts; it does not claim daily production until actual episodes exist.
2. The local Ollama writer claims a durable one-job lease, creates an original rule story and typed shot plan. Validation requires our opener, 10–20-line script, two to four places, 20–60 word-anchored shots, and supported props/cast/poses only. No arbitrary generated code or URLs run.
3. The existing script and storyboard are created and structurally reviewed. The owner reads the script and approves the exact plan digest, independent of the legacy 'ask before filming' option. No preview or full render may bypass the approval.
4. The scheduler queues approved World Stories to the updated remote worker; it never hands a World Story to the clay renderer. The browser renderer creates real word timestamps, contact sheet, framing QA, exact frames and verified mobile audio master. The worker reports real progress. It pauses for PC effort settings; a pause is not counted as render failure.
5. Leave a text note on an exact frame in the existing video editor. The rendered shot receipt identifies the original line. The local writer creates a new version; untouched lines must match the original plan, and the new version returns for script approval. Old record/video remains. If timing or requested change cannot be represented, fail closed.
6. Existing publishing lock and final review remain unchanged; no automatic posts or fabricated metrics. Target 5–10 good videos/day is a goal, not a guaranteed result.

## Setup and limitations

Use Setup-World-Story.bat in the existing PC worker folder; it preserves worker-config.json, reuses the existing virtual environment, installs free npm dependencies and Chromium, then the owner restarts the existing worker. No paid APIs, cloud GPU subscription, or Blender dependency for the new format. The new lane cannot autonomously write/film until its worker reports local Ollama and renderer capabilities. Production performance depends on owner hardware and must be measured. Current engine supports explicit character size/float transforms and authored props and sets; it does not yet support arbitrary morphs, general-purpose cloth physics, or guaranteed humour/retention. Source casts remain exactly the five original GLBs. Further character acting, adaptive visual QA and direct in-world scene recording are separate enhancements; the current page reports real browser-renderer jobs.
