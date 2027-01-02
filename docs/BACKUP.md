# Storyline progress backup and PC-safe recovery

This feature exports a **private, metadata-only progress backup**. It is not a public share, an application installer, a video archive, or an automatic restore. An authenticated owner must initiate it. Never offer it through an unauthenticated route (including installations without a configured owner password).

## What the archive contains

- `storyline.sqlite3`: one consistent SQLite online backup, including committed episode ideas, scripts, approved plans, storyboard edits, research receipts, publishing/analytics records, agent history, cast assignments, and related current progress tables. Concurrent uncommitted work is not included.
- `manifest.json`: snapshot table counts, actual referenced media receipts, expected and observed SHA-256/file sizes, verification status, archived database size and digest. It distinguishes verified, missing, changed, unsafe, unreadable, invalid, and not-checked references. Paths are portable relative video references, never absolute server paths. Hash checks stream data in bounded chunks; record count, hash time and hash-byte budget are explicit. Files changing while checked are not asserted to be verified.
- Optional `style.json`: only known creative preferences (including the 5–10 daily target) and historical approval hints. Automation is off, script review is on, worker effort is off, and copied greenlights require owner reconfirmation.

There are **no video bytes** in the ZIP. Preserve the actual `renders/` folder separately on the PC or the user's authorized storage; the manifest matches existing copies against registered hashes. An absent or altered file cannot be reconstructed from a hash. The backup also excludes local social credentials, environment variables, worker configuration, arbitrary files, browser/voice packages, renderer assets, external account access and unregistered media. Preserve project source/assets through Git and normal asset backups. User-entered notes, scripts, account identifiers and historical provider receipts in the database are private data; they are not sanitized for public sharing, so never put passwords or API keys in notes.

SQLite's hot backup copies the database first. Only the copy is neutralized: writer lease tokens are replaced consistently across copied requests and attempt history, pending writer requests are marked failed for review, old worker heartbeat data removed, locally queued/submitting social jobs set to needs-review, autopilot disabled, and running render attempts interrupted. Old token bytes are purged using secure deletion and VACUUM. Submitted remote jobs and recorded publish outcomes are retained; no service is contacted. The database integrity and foreign-key checks and the archived database digest/ZIP CRC must succeed before the archive is atomically created. Existing archives are never overwritten. An unrecognized database table or credential-like schema column stops the export pending coverage review. Style and video checks are sampled separately from the DB snapshot, not claimed to be a single atomic filesystem snapshot.

## Restore on a PC (manual, no automatic writes)

1. Stop the Studio server and all render/writer workers on the PC. Keep social publishing disabled; disconnect external accounts until restored history is reconciled. Never overwrite a live instance blindly.
2. Retain your current database, WAL/SHM files, preferences, renders and worker setup in a *separate* private recovery copy. Use a separate fresh directory (prefer a local NTFS or other filesystem supporting atomic hard links) to inspect this archive. Check the archive came from your own trusted owner session; do not extract arbitrary archives.
3. Extract only the named known members (`storyline.sqlite3`, `manifest.json`, optional `style.json`). Verify the database SHA-256 against the manifest and use Python's sqlite3 or DB Browser to run `PRAGMA integrity_check;` and `PRAGMA foreign_key_check;`. Restore the DB into a new data directory, not beside stale WAL/SHM files. Use the matching/recent compatible Storyline source version.
4. Copy over the already preserved referenced videos, maintaining manifest relative paths inside the restored render root. Recompute SHA-256 and bytes and compare **both** before trusting approval history. The backup's manifest is evidence of the export-time checks only. If absent, changed or unchecked, obtain the original authorized file or re-render and seek fresh approval. Never relabel a different file as verified.
5. Optionally restore the sanitized style file. Keep automation disabled and review the historical approval hints as reference, not a new approval. Setup free model/browser/render dependencies and account access separately as necessary; do not import tokens/configuration from an old host. Preserve separate character asset libraries and other project-owned files.
6. Start the recovered Studio privately with workers and posting disabled; check episodes, XP, revisions, actual video playback and pending notes. Reconcile remotely scheduled/submitted social posts on their provider before retries. Reapprove and restart the workflow only once you are satisfied.

The restore is deliberately manual: there is no route to extract or overwrite a production database automatically. In case of mismatch or unexpected schema, leave the current live database untouched.

## Verification

```
python -m unittest discover -s tests -p test_backup.py
```

Tests use temporary local SQLite/media fixtures; no production records, cloud credentials or external accounts are accessed.
