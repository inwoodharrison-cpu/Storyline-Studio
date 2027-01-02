"""Jarvis for the studio: speaks with the HazView voice and turns requests into new video versions.

Simple edits are applied directly. Anything freer is handed to the PC, where a
free local model (Ollama) rewrites the storyboard. Nothing here publishes.
"""
import json, re, secrets, time
from pathlib import Path

from studio.render_job import as_filmed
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


async def spoken(text):
    """The same voice, with when each word starts: (MP3 bytes, [[word, seconds]])."""
    import edge_tts
    audio, marks = bytearray(), []
    async for chunk in edge_tts.Communicate(str(text)[:400], VOICE, rate="+6%", boundary="WordBoundary").stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
        elif chunk["type"] == "WordBoundary":
            marks.append([chunk["text"], chunk["offset"] / 1e7])
    return bytes(audio), marks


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
    from studio.world_story import plan_for
    if plan_for(old):raise WorkflowError("World Story edits must preserve the word-timed shot plan.")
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
    """Put the written script in place. If it is refused, a real older script is kept, but a placeholder goes back to the writer."""
    from studio import production
    old = store.get_episode(episode_id)
    placeholder, marker = production.stand_in(old), edits.folder / f"polished-{episode_id}"
    scenes = [{**s, "character": "auto"} if isinstance(s, dict) and s.get("character") in OLD_CAST else s for s in scenes] if isinstance(scenes, list) else scenes
    marker.write_text("done")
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
        if attempt is scenes and not production.stand_in(new):
            store.log("writer", "script_polish", "complete", "Lines rewritten by the local writer.", episode_id)
            return
        break
    if placeholder:  # never call a placeholder finished
        marker.unlink(missing_ok=True)
        edits.failed(episode_id)


OLD_CAST = ("dex", "barry", "milo", "captain", "clerk", "pip")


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

    def ask(self, question):
        """A question only the PC's model can answer. The answer is collected with answer_to."""
        ident = secrets.token_hex(6)
        folder = self.folder / "questions"
        folder.mkdir(exist_ok=True)
        for old in sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime)[:-30]:
            old.unlink(missing_ok=True)
        (folder / f"{ident}.json").write_text(json.dumps({"id": ident, "question": question[:400], "at": time.time()}))
        return ident

    def questions(self):
        rows = [json.loads(p.read_text()) for p in sorted((self.folder / "questions").glob("*.json"), key=lambda p: p.stat().st_mtime)]
        return [r for r in rows if "say" not in r and time.time() - r["at"] < 600]

    def answered(self, ident, say):
        path = self.folder / "questions" / f"{ident}.json"
        if not re.fullmatch(r"[a-f0-9]{12}", ident) or not path.is_file():
            raise WorkflowError("That question has gone.")
        path.write_text(json.dumps({**json.loads(path.read_text()), "say": " ".join(str(say or "").split())[:400] or "I don't know that one."}))

    def answer_to(self, ident):
        path = self.folder / "questions" / f"{ident}.json"
        if not re.fullmatch(r"[a-f0-9]{12}", str(ident)) or not path.is_file():
            raise WorkflowError("That question has gone.")
        row = json.loads(path.read_text())
        late = "say" not in row and time.time() - row["at"] > 240
        return {"say": row.get("say") or ("I couldn't work that one out. Your PC may be busy filming." if late else None)}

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

    def rescue(self, store):
        """Once: scripts lost to the refused placeholder cast go back to the writer, with the XP they cost. Returns how many."""
        from studio import production
        done, count = self.folder / "rescued-scripts", 0
        if done.exists():
            return 0
        for e in store.state()["episodes"]:
            if not production.stand_in(e):
                continue
            for name in (f"polished-{e['id']}", f"tries-{e['id']}"):
                (self.folder / name).unlink(missing_ok=True)
            binned = e.get("approval") or {}
            if binned.get("decision") == "rejected" and not str(binned.get("notes") or "").startswith("Replaced by") and "treat it like" in str(e.get("premise")).lower():
                store.reopen(e["id"])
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


CHANGE = re.compile(r"\b(change|make|remove|delete|cut|drop|rename|set|add|swap|replace|rewrite|redo|shorter|shorten|longer|funnier|put|move|turn|give|get rid|bigger|smaller|closer|instead)\b")
ASKING = re.compile(r"^(?:so |and |ok |okay |right |hey )?(?:what|whats|what's|who|whos|who's|why|when|where|how|which|is|are|am|do|does|did|has|have|any|explain|tell me|catch me|update me|fill me)\b")


def handle(store, edits, text, selected, worker_online, facts=None, only_answer=False, world_edit=None):
    """Answer one spoken or typed request. Returns {say, episode_id?, asked?}."""
    from studio import knowledge
    request = " ".join(str(text or "").split())[:600]
    low = re.sub(r"^(?:hey |hi |ok |okay )?jarvis[, ]*", "", request.lower())
    if not request:
        return {"say": "I didn't catch that."}
    wants_change = bool(CHANGE.search(low)) and not ASKING.search(low) or bool(re.match(r"(?:can|could|will|would) you\b", low) and CHANGE.search(low) and not re.search(r"\btell me|explain\b", low))
    if wants_change and only_answer:
        return {"say": "To change a video, open it and tap what you do not like, or ask me on the Factory page."}
    if not wants_change:
        said = knowledge.answer(facts, low) if facts else None
        if said:
            return {"say": said}
        if facts and worker_online:
            return {"say": "Let me think about that one.", "asked": edits.ask(request)}
        return {"say": "I don't know that one. " + ("" if worker_online else "Your PC is off, so I can't look any deeper. ") + "Ask me about a video, the agents, your ideas, or how anything here works."}
    named = knowledge._video(facts, low)[0] if facts else None
    ident = named["id"] if named and not selected else pick_episode(store, request, selected)
    if not ident:
        return {"say": "There's no video to change yet."}
    episode = store.get_episode(ident)
    if not episode.get("storyboard"):
        return {"say": "That one isn't storyboarded yet. Give it a moment."}
    from studio.world_story import plan_for
    if plan_for(episode):
        if world_edit:
            world_edit(ident,request)
            return {"say":"Queued the World Story revision for the local writer. The original is safe; the new script will need your approval.","episode_id":ident}
        return {"say":"Open the World Story editor and request the change there; the old version is safe."}
    result = quick_edit(episode["title"], as_filmed(episode), request)
    if result:
        new = apply_edit(store, ident, result[0], result[1], request)
        return {"say": f"Done. I've remade number {ident} as number {new} and sent it back down the line.", "episode_id": new}
    edits.add(ident, request)
    wait = "" if worker_online else " It will start when your PC connects."
    return {"say": f"On it. Your PC will rewrite number {ident}.{wait}", "episode_id": ident}
