# Storyline production functionality — 2 January 2027

This release improves the existing Storyline app without replacing its interface, existing characters, original clay format, walkable studio, or owner's records. The production engine remains free/local where previously configured. Publishing stays locked; no social accounts are connected by this release.

## The end-to-end workflow

1. Choose World Story in the existing production control. The generation lane is separate from clay; old drafts preserve their original format.
2. The free PC writer generates original ideas, taking broad inspiration from recent real public metadata and past owner feedback. The owner can alternatively queue a custom premise even while autonomous drafting is paused.
3. The script has a rule shown immediately, examples, narrator exception, personal cost, crisis/choice, and one emotional or funny callback. The target is six approximately ten-second beats, 150–165 spoken words, and 24–36 authored word-timed shots, adapted from the owner's new video master format. It retains Storyline's own opener, original cast and wardrobe, clean language, free narration, and final word captions. It does not copy reference characters or exact scripts.
4. The reviewer checks premise alignment, story coherence, visual coverage, and payoff. The owner approves the exact resulting script and typed shots before a render can queue.
5. The actual PC worker renders the approved plan; progress, failures, interruption and the distinct render attempt are kept. Rendering and upload recovery introduced earlier remain intact.
6. The owner reviews the actual full video, opens the exact correct episode, revises a scene or shot and approves its new version if needed.
7. The owner saves editable caption text for each platform and downloads or shares the approved video. Nothing posts automatically.
8. Daily targets count only approved, registered full videos. Optional device notifications announce real production milestones.

## New features and repairs

### Creative production

- **Actual ten-idea shortlist:** the updated free local model generates exactly ten distinct original topics with rule, narrator exception, climax and hook. Its selected topic and reason are persisted; the owner can choose another as a brief. Older workers are clearly flagged and cannot create new autonomous episodes under the outdated prompt. Existing previously approved clips may still render.
- **Owner brief queue:** submit a specific original rule, premise or direction. This creates a durable writing request, not a placeholder video.
- **Prioritisation:** exact revisions first, requested owner briefs next, autonomous work last. Legacy workers cannot accidentally pick up a brief they cannot interpret.
- **Idempotent requests:** retries of the same form submission do not create duplicate briefs.
- **Safe brief cancellation/retry:** cancel queued or failed briefs only; failed writing can be retried with a new lease while preserving old attempts.
- **Interrupted brief recovery:** if a draft was already committed during a crash, the worker resumes that record rather than creating duplicate episodes.
- **Owner alignment review:** a custom brief needs a separate passing relevance assessment, alongside story, visuals and payoff.
- **Originality and feedback:** prior actual approvals, rejected films and useful notes guide the writer, without treating them as viral performance or reproducing their stories.
- **Evidence-based topic research:** recent official YouTube metadata and worker-observed public search receipts are deduplicated, validated, grouped into generic topic categories, and labelled by source. Stale/invalid rows are not presented as fresh evidence. Missing evidence never becomes fake trends or invented views.
- **Older-worker capability detection:** separately reports whether the connected PC supports owner briefs, with an explicit upgrade blocker when needed.
- **Correct legacy Add an idea routing:** when World Story is selected, the existing idea action queues a World Story writing brief instead of silently creating clay.
- **Master format:** stronger six-act creative instruction, visual consequences, reaction/insert pacing, purposeful character choices, and six-act/word/shot constraints for new stories. Stored original scripts and existing approvals are not retroactively rewritten.
- **Keep clay safely:** selecting World Story prevents the scheduled clay generator and manual daily generator from producing unintended new clay scripts.

### Running the studio

- **Episode accountability:** search by title or exact ID; filter queued, script approval, active, final review, approved, and failed/interrupted/missing records.
- **Detailed status:** actual script approval, preview/full receipt, completion and final approval are separate.
- **Direct review navigation:** opens the specifically requested episode or reports that it is unavailable, not the first unrelated episode.
- **Bounded mobile list:** show batches of 40 results while search covers the returned records.
- **Explicit render retry:** only for an approved, not-finalized failed/interrupted World Story. It creates a new durable attempt; prior failed evidence remains. No automatic reapproval of an altered plan.
- **Interrupted attempts:** do not spin expensive autonomous retries; the owner can select a retry after inspection. Active remote jobs with retained pending specifications still resume after a restart.
- **Stale UI safeguards:** pending controls disable while status is offline, stale or another mutation is in flight. Superseded fetches cannot overwrite newer episode data.
- **Independent scheduler checks:** a failure in an unrelated task no longer skips the rest of the production cycle. Each step records real completion or error type, with no private exception content.
- **Diagnostics:** view last actual background task check, consecutive failures, current scheduler availability, measured free storage, and publishing-lock status.
- **Measured capacity:** historical median full-render elapsed time shown only after at least three present full-render receipts. No guessed videos/day.
- **Bounded media processing:** at most two concurrent server-side derivatives and one FFmpeg codec/filter thread per operation; duplicate requests won't start duplicate encoders. Artifacts are keyed to exact render hashes.
- **Accurate edit previews:** filmstrip and still positions use the actual verified video duration; stills clamp to valid media time, poster uses a valid interior frame, waveform maps the real narration stream. No invented timecodes.

### Editing, handoff and delivery

- **Saved captions per platform:** actual editable text persisted for TikTok, Instagram Reels and YouTube Shorts, tied to the exact approved episode and file hash.
- **Caption persistence after reload:** manual captions aren't discarded when the app closes; new versions don't accidentally inherit approval for a different file.
- **Better caption defaults:** original World Story rule, topic-aware copy and platform-specific text. Owner can edit all of it. Existing clay defaults stay available.
- **Private delivery ZIP:** approved full video metadata, exact original script, per-platform captions, character bible, six-act plan, authored shot JSON and CSV, and verified size/hash. The MP4 isn't duplicated in the archive; use the actual video download beside it.
- **Real timing only:** exact stored shot receipt windows are used; unknown or ambiguous times remain blank. Six ten-second windows are editorial targets, not fabricated exact clip durations.
- **Stable cast bible:** model identifiers and approved wardrobe selections per cast member, allowing consistent episode planning.
- **Tamper detection:** same-length changed media or changed approval blocks caption save and packet export; concurrent file changes are rejected.
- **Memory-safe sharing:** no whole-video preload when opening posting controls. Download directly; optional native share preparation is explicit, capped, streamed and hash-checked.
- **Honest clipboard status:** separate Copy caption and Download video controls; success is only reported after the action succeeds.
- **Manual metrics labels:** user-recorded post views are labelled unverified, not independently checked platform analytics.
- **Posting remains off:** no real upload, account connection, schedule or public post is performed.

### Notifications and data protection

- **Standard encrypted Web Push:** opt in from Storyline's bell on a supported installed web app. Permission is requested only after the owner taps Enable.
- **Background phone pings:** actual full-video-review and daily-goal events are candidates for push. Test button reports provider acceptance, never guesses actual device delivery.
- **Private push payloads:** lock-screen notifications do not reveal the script, episode title or private source data.
- **Device management:** registration and disable controls, an expiring-subscription cleanup, bounded retries and rate-limited test pings. No arbitrary network endpoint accepted.
- **No notification outage side effects:** a notification delivery failure does not stop production.
- **Private backup coverage:** new owner brief and caption records are included. Copied queued/writing briefs are paused for explicit review on restore; live worker leases are revoked on the copy. Device endpoints and VAPID key stay outside the progress database and ZIP.

## Sources used to check best practices

- [WebKit: Web Push for Home Screen web apps](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/) and [Meet Web Push](https://webkit.org/blog/12945/meet-web-push/) (owner gesture, supported services, notifications).
- [pywebpush maintained library](https://github.com/web-push-libs/pywebpush) (encrypted Web Push and VAPID, no paid API).
- [SQLite write-ahead logging](https://www.sqlite.org/wal.html) (durable isolated transaction-based job and receipt state).
- [OpenTimelineIO documentation](https://opentimelineio.readthedocs.io/en/latest/index.html) (editorial interchange principles: preserve timing, references and metadata separately; current export is CSV/JSON, not an OTIO file).
- [FFprobe documentation](https://ffmpeg.org/ffprobe.html) (verified dimensions, duration, and recorded streams).
- [TikTok Content Posting and sharing guidelines](https://developers.tiktok.com/docs/en/content-sharing-guidelines) and [YouTube video metadata](https://developers.google.com/youtube/data/reference/rest/v3/videos) (editable publishing metadata, explicit consent, actual account capability; no automated posting added).

## Not yet verified or implemented

- The connected owner PC must install the latest worker update and run an actual end-to-end original production batch. Existing V3 workers continue their previous supported tasks, but cannot process new owner briefs.
- Native notification delivery must be checked on the actual installed iPhone web app, after its owner taps enable and test. The encrypted payload, required auth and delivery state transitions are tested locally; provider acceptance is not proof of delivery.
- Six editorial beat targets do not force an exact 60.000-second file or six individually exported ten-second clips. Actual narration and shots retain their real verified timing.
- Full scene-by-scene filming for every walkable map, arbitrary prop physics, genuine audience analytics, and daily output throughput still require additional work or actual device evidence. The app never claims a synthetic seven-shot fixture was a complete episode.
