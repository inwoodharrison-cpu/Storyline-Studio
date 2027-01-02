"""The film studio inside the game: which scripts are ready, their voice, and taking in the finished take.

Nothing here writes or invents anything. A script can only be filmed once the owner has said yes to it,
and the take is registered through the same checked path as every other render.
"""
import hashlib
import json
import re
import secrets
import shutil
import subprocess
from pathlib import Path

from studio import beats
from studio.engine import WorkflowError
from studio.world_story import plan_for

MAX_TAKE = 60 * 1024 * 1024  # one request: a batch of frames, or the soundtrack
MAX_FILM = 900 * 1024 * 1024


def _scenes(episode):
    return (episode.get("storyboard") or {}).get("scenes") or []


def _timeline(scenes):
    """For each line: the picture for every few words, and the word on which each thing is named."""
    out = []
    for s in beats.fill([dict(s) for s in scenes]):
        words = str(s.get("narration", "")).split()
        things, seen = [], set()
        for i, word in enumerate(words):
            for name in beats._things(" ".join(words[i:i + 2])):
                if name not in seen and name in beats._things(" ".join(words[i:i + 2])) and (name in beats._things(word) or i + 1 < len(words) and name not in beats._things(words[i + 1])):
                    things.append([i, name])
                    seen.add(name)
        out.append({"narration": s.get("narration", ""), "location": s.get("location", "station"), "action": s.get("action", "idle"),
                    "character": s.get("character", "auto"), "props": s.get("props", []), "kind": s.get("scene_type", ""), "title": s.get("title", ""),
                    "things": things,
                    "beats": [{k: b[k] for k in ("from", "staging", "with", "location", "quote") if k in b} for b in s["beats"]]})
    return out


def queue(store, style, parked):
    """Every script with no video yet, and whether the owner has said yes to it."""
    out = []
    for e in store.state()["episodes"]:
        scenes = _scenes(e)
        if plan_for(e) or not scenes or e.get("render") or e.get("approval") or parked(e):
            continue
        out.append({"id": e["id"], "title": e["title"], "approved": not style.needs_ok(e), "scenes": _timeline(scenes)})
    return sorted(out, key=lambda r: (not r["approved"], r["id"]))


def line(store, episode_id, number):
    scenes = _scenes(store.get_episode(episode_id))
    if not 0 <= number < len(scenes) or not scenes[number].get("narration"):
        raise WorkflowError("There is no line there.")
    return scenes[number]["narration"]


def voice_file(store, text, speak):
    """One spoken line, kept so that a second take costs nothing."""
    folder = store.render_root / ".voices"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (hashlib.sha256(text.encode()).hexdigest()[:24] + ".mp3")
    if not path.is_file() or path.stat().st_size < 500:
        said = speak(text)
        audio, marks = said if isinstance(said, tuple) else (said, [])
        if len(audio) < 500:
            raise WorkflowError("The voice did not come through. Try the take again.")
        path.write_bytes(audio)
        path.with_suffix(".json").write_text(json.dumps(marks))
    return path


def word_times(path, text):
    """When each word of the line starts in this recording, or [] if the voice did not say."""
    try:
        marks = json.loads(path.with_suffix(".json").read_text())
    except (OSError, ValueError):
        return []
    plain = lambda w: re.sub(r"[^a-z0-9]", "", str(w).lower())
    heard, at = "", []
    for word, start in marks:
        at += [start] * len(plain(word))
        heard += plain(word)
    out, cursor = [], 0
    for word in text.split():
        want = plain(word)
        found = heard.find(want, cursor) if want else -1
        if 0 <= found <= cursor + 24:
            out.append(round(at[found], 3))
            cursor = found + len(want)
        else:
            out.append(None)
    return out


def check(store, style, episode_id):
    e = store.get_episode(episode_id)
    if plan_for(e):raise WorkflowError("World Stories use the word-timed browser renderer, not the clay film stage.")
    if not _scenes(e):
        raise WorkflowError("There is no script to film.")
    if e.get("render"):
        raise WorkflowError("This one already has a video.")
    if e.get("approval"):
        raise WorkflowError("This version is finished with.")
    if style.needs_ok(e):
        raise WorkflowError("Read the script and say film it first.")
    return e


def frames(store, style, episode_id, token, number, data):
    """A batch of the camera's frames. The first batch throws away any take that never finished."""
    check(store, style, episode_id)
    if not re.fullmatch(r"[0-9a-f]{16}", token) or not 0 <= number < 400 or data[:2] != b"\xff\xd8":
        raise WorkflowError("Those are not frames from the studio camera.")
    takes = store.render_root / ".takes"
    folder = takes / f"{episode_id}-{token}"
    if number == 0:
        for old in takes.glob(f"{episode_id}-*"):
            shutil.rmtree(old, ignore_errors=True)
        folder.mkdir(parents=True, exist_ok=True)
    if not folder.is_dir():
        raise WorkflowError("That take was lost. Film it again.")
    if sum(p.stat().st_size for p in folder.iterdir()) + len(data) > MAX_FILM:
        raise WorkflowError("That take is too long to keep.")
    (folder / f"{number:04d}.mjpeg").write_bytes(data)
    return {"ok": True}


def finish(store, style, episode_id, token, sound):
    """The editor's pass: join the frames to the soundtrack as a clean 9:16 MP4 with even loudness, then register it."""
    e = check(store, style, episode_id)
    if not re.fullmatch(r"[0-9a-f]{16}", token):
        raise WorkflowError("That take was lost. Film it again.")
    take = store.render_root / ".takes" / f"{episode_id}-{token}"
    parts = sorted(take.glob("*.mjpeg"))
    if not parts or [p.stem for p in parts] != [f"{n:04d}" for n in range(len(parts))] or sound[:4] != b"RIFF":
        raise WorkflowError("That take was lost. Film it again.")
    folder = store.render_root / f"episode-{episode_id}-{secrets.token_hex(6)}"
    folder.mkdir(parents=True, exist_ok=True)
    raw, audio, out = folder / "take.mjpeg", folder / "take.wav", folder / "video.mp4"
    with raw.open("wb") as joined:
        for part in parts:
            with part.open("rb") as piece:
                shutil.copyfileobj(piece, joined)
    audio.write_bytes(sound)
    try:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "mjpeg", "-framerate", "30", "-i", str(raw), "-i", str(audio),
                        "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-af", "loudnorm=I=-15:TP=-2:LRA=11,alimiter=limit=0.7:level=false", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                        str(out)], timeout=600, check=True, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        out.unlink(missing_ok=True)
        raise WorkflowError("The editor could not read that take. Film it again.") from None
    finally:
        raw.unlink(missing_ok=True)
        audio.unlink(missing_ok=True)
    shutil.rmtree(take, ignore_errors=True)
    if not e.get("render_handoff"):
        store.advance(episode_id, "render_handoff")
    attempt = store.start_render_job(episode_id, "full", "local")
    try:
        store.record_render(episode_id, out, {"quality": "full", "renderer": "game_studio", "voice": "edge-tts"})
    except Exception:
        store.finish_render_job(attempt, "failed")
        raise
    store.finish_render_job(attempt, "complete")
    store.log("renderer", "filmed_in_game_studio", "complete", "Filmed on the game's sound stage and cut by the editor.", episode_id)
    return {"episode_id": episode_id, "video": f"/api/episodes/{episode_id}/video"}
