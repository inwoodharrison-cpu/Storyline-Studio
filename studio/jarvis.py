"""Jarvis for the studio: speaks with the HazView voice and turns requests into new video versions.

Simple edits are applied directly. Anything freer is handed to the PC, where a
free local model (Ollama) rewrites the storyboard. Nothing here publishes.
"""
import json, re, secrets, time
from pathlib import Path

from studio.engine import WorkflowError

VOICE = "en-GB-RyanNeural"
STAGES = ("research", "script", "storyboard", "review", "render_handoff")
PLACES = ("shop", "street", "parking", "kitchen", "portrait", "station", "bedroom", "field", "laundry")


async def speech(text):
    """MP3 bytes in the same neural voice HazView uses (free edge-tts service)."""
    import edge_tts
    audio = bytearray()
    async for chunk in edge_tts.Communicate(str(text)[:400], VOICE, rate="+6%").stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
    return bytes(audio)


def quick_edit(title, scenes, request):
    """Return (title, scenes) for requests that need no language model, else None."""
    q = " ".join(request.strip().split())
    low = q.lower().rstrip(".!")
    scenes = [dict(s) for s in scenes]
    if m := re.search(r"(?:change|rename|set) (?:the )?title to (.+)$", low):
        return q[m.start(1):].strip(" .\"'")[:180], scenes
    if m := re.search(r"(?:remove|delete|cut|drop) scene (\d+)", low):
        i = int(m.group(1)) - 1
        if 0 <= i < len(scenes) and len(scenes) > 1:
            del scenes[i]
            return title, scenes
    if re.search(r"\b(?:shorter|shorten)\b", low) and len(scenes) > 2:
        del scenes[-2]
        return title, scenes
    if m := re.search(r"scene (\d+).{0,30}\b(?:in|to) (?:the |a )?(shop|street|car park|parking|kitchen|station)\b", low):
        i = int(m.group(1)) - 1
        if 0 <= i < len(scenes):
            scenes[i]["location"] = "parking" if m.group(2) == "car park" else m.group(2)
            return title, scenes
    if m := re.search(r"scene (\d+) (?:should )?(?:say|line to|to say)[: ]+(.+)$", low):
        i = int(m.group(1)) - 1
        if 0 <= i < len(scenes):
            line = q[m.start(2):].strip(" \"'")
            scenes[i]["narration"] = line[:1].upper() + line[1:]
            return title, scenes
    return None


def apply_edit(store, source_id, title, scenes, request):
    """Create the new version, run the agent stages, and retire the old one."""
    old = store.get_episode(source_id)
    new = store.create_episode({"title": title, "premise": old["premise"], "source_ids": old["source_ids"],
                                "custom_storyboard": {"scenes": scenes},
                                "idempotency_key": f"auto-edit-{source_id}-{secrets.token_hex(4)}"})
    for stage in STAGES:
        new = store.advance(new["id"], stage)
        if stage == "review" and not new["review"]["passed"]:
            raise WorkflowError("The new version did not pass the quality check.")
    store.log("owner", "change_requested", "complete", request[:300], new["id"])
    if old.get("review") and not old.get("approval"):
        store.approve(source_id, "rejected", f"Replaced by episode {new['id']}: {request[:200]}")
    return new["id"]


POLISH = ("Make every line funnier and punchier, open with a stronger hook and end on a clearer punchline. "
          "Keep the same story, the same number of scenes, and keep each line short.")


def apply_polish(store, edits, episode_id, scenes, title=None):
    """Improve an unfilmed episode in place; fall back to the original lines if the new ones fail."""
    old = store.get_episode(episode_id)
    (edits.folder / f"polished-{episode_id}").write_text("done")
    for attempt in (scenes, old["storyboard"]["scenes"]):
        try:
            new = store.revise_episode(episode_id, {**({"title": title} if title and attempt is scenes else {}), "custom_storyboard": {"scenes": attempt}})
            for stage in STAGES:
                new = store.advance(episode_id, stage)
                if stage == "review" and not new["review"]["passed"]:
                    raise WorkflowError("The rewrite did not pass the quality check.")
        except (WorkflowError, ValueError) as exc:
            store.log("writer", "script_polish", "blocked", str(exc)[:300], episode_id)
            continue
        if attempt is scenes:
            store.log("writer", "script_polish", "complete", "Lines rewritten by the local writer.", episode_id)
        return


def pick_episode(store, request, selected):
    if m := re.search(r"\b(?:video|episode|number) (\d+)\b", request.lower()):
        return int(m.group(1))
    if selected:
        return int(selected)
    episodes = [e for e in store.state()["episodes"] if not e.get("approval") and e.get("storyboard")]
    return max((e["id"] for e in episodes), default=None)


class Edits:
    """Free-form edits waiting for the model on the PC."""

    def __init__(self, data):
        self.folder = Path(data) / "edit-requests"
        self.folder.mkdir(parents=True, exist_ok=True)

    def add(self, episode_id, request, **more):
        ident = secrets.token_hex(6)
        (self.folder / f"{ident}.json").write_text(json.dumps({"id": ident, "episode_id": episode_id, "request": request, **more}))
        return ident

    writer_seen_at = 0.0

    def writer_ready(self):
        return time.time() - self.writer_seen_at < 900

    def polished(self, episode_id):
        return (self.folder / f"polished-{episode_id}").exists()

    def rewrite_old(self, episodes):
        """Unfilmed scripts from before the story planner go back to the writer, once. Returns how many."""
        done, count = self.folder / "planned-scripts", 0
        if done.exists():
            return 0
        for e in episodes:
            scenes = (e.get("storyboard") or {}).get("scenes") or []
            if str(e.get("idempotency_key", "")).startswith("auto-own-") and not e.get("render") and not e.get("approval") and scenes and not any(s.get("sign") for s in scenes):
                for name in (f"polished-{e['id']}", f"tries-{e['id']}"):
                    (self.folder / name).unlink(missing_ok=True)
                count += 1
        done.write_text("done")
        return count

    def failed(self, episode_id):
        """Count a script the writer could not get right."""
        path = self.folder / f"tries-{episode_id}"
        path.write_text(str(self.tries(episode_id) + 1))

    def goes(self, episode_id):
        path = self.folder / f"goes-{episode_id}"
        return int(path.read_text() or 0) if path.is_file() else 0

    def went(self, episode_id):
        (self.folder / f"goes-{episode_id}").write_text(str(self.goes(episode_id) + 1))

    def tries(self, episode_id):
        path = self.folder / f"tries-{episode_id}"
        return int(path.read_text() or 0) if path.is_file() else 0

    def stuck(self, episode_id):
        """After three rounds the writer moves on to another idea."""
        return self.tries(episode_id) >= 3 and not self.polished(episode_id)

    def candidate(self, episodes, busy):
        """The oldest drafted episode the PC writer has not improved yet."""
        from studio import production
        rows = [e["id"] for e in episodes if e.get("render_handoff") and not e.get("render") and not e.get("approval")
                and e["id"] not in busy and not self.polished(e["id"]) and not production.parked(e) and not self.stuck(e["id"])
                and not str(e.get("idempotency_key", "")).startswith("auto-edit-")]
        return min(rows, default=None)

    def next(self):
        files = sorted(self.folder.glob("*.json"), key=lambda p: p.stat().st_mtime)
        return json.loads(files[0].read_text()) if files else None

    def take(self, ident):
        path = self.folder / f"{ident}.json"
        if not re.fullmatch(r"[a-f0-9]{12}", ident) or not path.is_file():
            raise WorkflowError("That change request is no longer waiting.")
        spec = json.loads(path.read_text())
        path.unlink()
        return spec


def handle(store, edits, text, selected, worker_online):
    """Answer one spoken or typed request. Returns {say, episode_id?}."""
    request = " ".join(str(text or "").split())[:600]
    low = request.lower()
    if not request:
        return {"say": "I didn't catch that."}
    if re.search(r"\b(status|whats happening|what's happening|whats going on|where are we)\b", low):
        state = store.state()
        ready = [e["id"] for e in state["episodes"] if e.get("render") and not e.get("approval")]
        queued = [e["id"] for e in state["episodes"] if e.get("render_handoff") and not e.get("render") and not e.get("approval")]
        pc = "Your PC is connected." if worker_online else "Your PC isn't connected, so nothing is filming."
        return {"say": f"{len(ready)} videos are waiting for you, {len(queued)} waiting to be filmed. {pc}"}
    if not re.search(r"\b(change|make|remove|delete|cut|drop|rename|set|add|swap|replace|rewrite|redo|shorter|shorten|longer|funnier|put|move|say)\b", low):
        return {"say": "Tell me what to change on a video, or ask for the status."}
    ident = pick_episode(store, request, selected)
    if not ident:
        return {"say": "There's no video to change yet."}
    episode = store.get_episode(ident)
    if not episode.get("storyboard"):
        return {"say": "That one isn't storyboarded yet. Give it a moment."}
    result = quick_edit(episode["title"], episode["storyboard"]["scenes"], request)
    if result:
        new = apply_edit(store, ident, result[0], result[1], request)
        return {"say": f"Done. I've remade number {ident} as number {new} and sent it back down the line.", "episode_id": new}
    edits.add(ident, request)
    wait = "" if worker_online else " It will start when your PC connects."
    return {"say": f"On it. Your PC will rewrite number {ident}.{wait}", "episode_id": ident}
