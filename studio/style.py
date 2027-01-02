"""How every video sounds: the owner's opening line, and how rude the scripts may be."""
import json
from pathlib import Path

from studio import ideas
from studio.engine import WorkflowError, utc_now


EFFORT = ("away", "gentle", "full", "off")  # how hard the PC may work: only when nobody is using it, slowly all the time, flat out, or not at all


class Style:
    def __init__(self, data):
        self.path = Path(data) / "style.json"

    def read(self):
        try:
            kept = json.loads(self.path.read_text(encoding="utf8"))
        except (OSError, ValueError):
            kept = {}
        options = [o for o in kept.get("options") or [] if isinstance(o, dict) and ideas.fits(o.get("text"))]
        level = kept.get("language") if kept.get("language") in ideas.LEVELS else "sweary"
        chosen = kept.get("opener") if isinstance(kept.get("opener"), str) else None
        # Until the owner picks, the agents' best one is used. An empty choice means no opening line at all.
        using = chosen if chosen is not None else (options[0]["text"] if options else "")
        return {"language": level, "opener": using, "picked": chosen is not None, "options": options, "wanted": bool(kept.get("wanted")) or not options,
                "ask": kept.get("ask") is not False, "world_story_enabled": kept.get("world_story_enabled") is True, "world_daily_target": kept.get("world_daily_target") if type(kept.get("world_daily_target")) is int and 5<=kept["world_daily_target"]<=10 else 5, "effort": kept.get("effort") if kept.get("effort") in EFFORT else "away"}

    def _save(self, **change):
        try:
            kept = json.loads(self.path.read_text(encoding="utf8"))
        except (OSError, ValueError):
            kept = {}
        kept.update(change, at=utc_now())
        part = self.path.with_suffix(".part")
        part.write_text(json.dumps(kept), encoding="utf8")
        part.replace(self.path)
        return self.read()

    def choose(self, payload):
        """The owner's decision: language, one of the lines, their own line, none, or ask for more."""
        change = {}
        if "world_daily_target" in payload:
            if type(payload["world_daily_target"]) is not int or not 5<=payload["world_daily_target"]<=10:raise WorkflowError("Daily target must be 5–10.")
            change["world_daily_target"]=payload["world_daily_target"]
        if "world_story_enabled" in payload:
            if type(payload["world_story_enabled"]) is not bool:raise WorkflowError("Choose World Story on or off.")
            change["world_story_enabled"]=payload["world_story_enabled"]
        if "language" in payload:
            if payload["language"] not in ideas.LEVELS:
                raise WorkflowError("Pick clean, cheeky or sweary.")
            change["language"] = payload["language"]
        if "opener" in payload:
            said = str(payload["opener"] or "").strip()
            if said:
                tidy = ideas.opener(said)
                if not tidy:
                    raise WorkflowError("Two to five words that lead into “if you…”, with no swearing. It cannot be one other people already use.")
                said = tidy
            change["opener"] = said
        if "effort" in payload:
            if payload["effort"] not in EFFORT:
                raise WorkflowError("Pick one of the four choices for your PC.")
            change["effort"] = payload["effort"]
        if isinstance(payload.get("ask"), bool):
            change["ask"] = payload["ask"]
        if payload.get("more"):
            change["wanted"] = True
        if not change:
            raise WorkflowError("Nothing to change.")
        return self._save(**change)

    def _greenlit(self):
        try:
            rows = json.loads(self.path.read_text(encoding="utf8")).get("greenlit")
        except (OSError, ValueError):
            rows = None
        return rows if isinstance(rows, list) else []

    def green(self, episode_id, episode=None):
        """The owner has read this script and wants it filmed."""
        from studio.world_story import plan_for,digest
        p=plan_for(episode or {})
        if p:
            try: kept=json.loads(self.path.read_text(encoding="utf8")).get("world_greenlit",{})
            except (OSError,ValueError):kept={}
            if not isinstance(kept,dict):kept={}
            kept[str(episode_id)]=digest(p)
            self._save(world_greenlit=dict(list(kept.items())[-300:]))
        else:self._save(greenlit=[*[i for i in self._greenlit() if i != episode_id], episode_id][-300:])

    def needs_ok(self, episode):
        """A finished script nobody has said yes to yet. Changes the owner asked for are already a yes."""
        from studio.world_story import plan_for,digest
        p=plan_for(episode)
        if p:
            try: kept=json.loads(self.path.read_text(encoding="utf8")).get("world_greenlit",{})
            except (OSError,ValueError):kept={}
            return not (isinstance(kept,dict) and kept.get(str(episode["id"]))==digest(p))
        return (self.read()["ask"] and not episode.get("render") and not episode.get("approval") and episode["id"] not in self._greenlit()
                and not str(episode.get("idempotency_key") or "").startswith("auto-edit-"))

    def found(self, rows):
        """New opening lines from the agents, best first, without losing the ones already there."""
        now = self.read()["options"]
        have = {r["text"].lower() for r in now}
        for r in rows if isinstance(rows, list) else []:
            text = ideas.opener(r.get("text")) if isinstance(r, dict) else None
            mark = r.get("mark") if isinstance(r, dict) else None
            if text and ideas.fits(text) and text.lower() not in have and isinstance(mark, (int, float)) and not isinstance(mark, bool):
                now.append({"text": text, "mark": round(max(0., min(10., float(mark))), 1)})
                have.add(text.lower())
        now.sort(key=lambda r: -r["mark"])
        self._save(options=now[:16], wanted=False)
        return self.read()

    def for_agents(self):
        now = self.read()
        return {"language": now["language"], "opener": now["opener"]}


def start(scenes, opener):
    """Put the opening line in front of the first line as it is filmed: 'Round our way, if you…'."""
    if not opener or not scenes:
        return scenes
    line = scenes[0].get("narration") or ""
    if line.lower().startswith(opener.lower()):
        return scenes
    if not line.lower().startswith(("if ", "what to do if ")):
        return scenes
    rest = line[len("what to do "):] if line.lower().startswith("what to do if ") else line
    return [{**scenes[0], "narration": f"{opener} {rest[0].lower() + rest[1:]}", "opener": opener}, *scenes[1:]]
