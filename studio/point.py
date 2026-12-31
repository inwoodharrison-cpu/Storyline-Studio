"""Tap something in a finished film and say what to change. Simple requests are understood here at once;
anything else becomes a note for the writer on the PC, saying exactly what was tapped."""
import re

from studio import devices, notes
from studio.engine import WorkflowError
from studio.gags import GUESTS
from studio.render_job import as_filmed
from studio.things import NEAR, WORDS

TARGETS = ("host", "guest", "thing", "words", "place")
FILLER = set("""a an the this that these those it its it's to into in at on with for from of by be is was as and just please jarvis can could would you i id i'd want
like should have use change changed make swap switch replace move put set turn give show him her he she they them his instead more bit look looks film shoot
background place scene shot camera angle person guy one thing object picture somewhere there here now different right-now actually maybe side view zoom go""".split())
VIEW = {"close": "close closer closeup close-up nearer in", "wide": "wide wider back further far away out", "above": "above top overhead down",
        "low": "low lower below underneath", "left": "left", "right": "right", "front": "front straight"}
WHO = {"grump": "grump old man flat cap grumpy grandad", "dame": "dame woman lady old", "beanpole": "beanpole tall thin man", "showman": "showman loud man silver quiff"}
PLACE = {"parking": "car park parking lot", "street": "street road outside", "station": "train station platform", "kitchen": "kitchen", "bedroom": "bedroom",
         "field": "field garden grass", "laundry": "laundry laundrette launderette", "shop": "shop supermarket store"}
SAYS = re.compile(r"\b(?:says?|saying|reads?|reading)\b[:,]?\s+(.+)$|\b(?:message|text|messages|words?|line)\s+(?:be|to|into)\b[:,]?\s+(.+)$", re.I)


def _bare(text):
    return re.sub(r"\s+(?:instead|please)[.!]*$", "", text.strip(), flags=re.I).strip(" \"“”‘’'")


def _screen(scene, words):
    """The same screen with its last message, the one people read, changed."""
    spec = devices.clean(scene.get("screen") or devices.guess(scene["narration"]))
    if not spec or not words:
        return None
    rows = spec.get("messages") or []
    if not rows:
        return None
    pick = next((i for i in range(len(rows) - 1, -1, -1) if rows[i]["from"] != "me"), len(rows) - 1)
    rows[pick] = {**rows[pick], "text": words[:1].upper() + words[1:]}
    return devices.clean({**spec, "messages": rows}) if len(words) <= devices.LIMIT else None


def _thing(words):
    for key, pattern in WORDS.items():
        if re.fullmatch(rf"(?:{pattern})", words, re.I) or words == key.replace("_", " "):
            return key


def understand(text, target, scene):
    """The change this asks for, or None when it needs the writer. Never guesses: every word must be accounted for."""
    text = " ".join(str(text or "").split())
    low = re.sub(r"^(?:hey |ok |okay )?jarvis[, ]*", "", text.lower()).strip(" .!?")
    held = next(iter(scene.get("props") or []), None)
    said = SAYS.search(text)
    if said and target in ("thing", "words", None):
        words = _bare(said[1] or said[2])
        if held in devices.DEVICES and target != "words":
            screen = _screen(scene, words)
            return {"screen": screen} if screen else None
        if target == "words" and 4 <= len(words.split()) <= 30:
            return {"line": words[:1].upper() + words[1:] + ("" if words[-1:] in ".!?" else ".")}
        return None
    rest = [w for w in re.findall(r"[a-z0-9'-]+", low) if w not in FILLER]
    if target == "thing" and held and rest and re.search(rf"\b(?:{WORDS.get(held, held)})\b", rest[0]) and len(rest) > 1:
        rest = rest[1:]  # "swap the phone for a toaster"
    words = " ".join(rest)
    if not words:
        rest = [w for w in low.split() if w in ("in", "out", "back", "down")]  # "zoom in", "go back"
        return {"view": "close" if rest[:1] == ["in"] else "wide"} if re.search(r"\b(zoom|go|move|camera)\b", low) and rest[:1] in (["in"], ["out"], ["back"]) else None
    if target != "guest" and (thing := _thing(words)):
        return {"thing": thing}
    tables = [("who", WHO)] if target == "guest" else [("location", PLACE), ("view", VIEW)]
    for key, table in tables:
        fits = [k for k, names in table.items() if all(w in names.split() for w in rest)]
        if len(fits) == 1:
            return {key: fits[0]}
    return None


def name(target, scene):
    """What was tapped, in words the owner and the agents both use."""
    held = next(iter(scene.get("props") or []), None)
    return {"host": "the main character", "guest": f"the other person ({GUESTS[scene['who']][0].lower()})" if scene.get("who") in GUESTS else "the other person",
            "thing": f"the {held.replace('_', ' ')}" if held else "the thing", "words": "the words",
            "place": f"the background ({scene.get('location') or 'the set'})"}.get(target, "the picture")


def tell(store, edits, apply_edit, episode_id, payload, online):
    """One spoken change on one tapped thing. Applied and sent for filming at once unless they are still adding more."""
    text = " ".join(str(payload.get("text") or "").split())[:360]
    if len(text) < 2:
        raise WorkflowError("Say what to change.")
    target = payload.get("target") if payload.get("target") in TARGETS else None
    episode = store.get_episode(episode_id)
    scenes = as_filmed(episode)
    if not scenes:
        raise WorkflowError("This video has no script yet.")
    cuts = notes.timings(episode)
    at = max(0.0, float(payload.get("at") or 0))
    number = max((i for i, c in enumerate(cuts) if c["start"] <= at + 1e-3), default=0)
    scene = scenes[number]
    change = understand(text, target, scene)
    if change and all(scene.get(k) == v or (k == "thing" and [v] == (scene.get("props") or [])[:1]) for k, v in change.items()):
        return {"say": "It is already like that on this line. Tell me what looks wrong with it."}
    before = {n["id"] for n in notes.rows(store, notes.family(store, episode_id)[0])}
    notes.add(store, episode_id, {"at": at, "text": "" if change else f"About {name(target, scene)}: {text}", "change": change or {}})
    if not payload.get("now", True):
        return {"say": f"Added, on line {number + 1}. Tap the next thing, or send them all.", "change": change}
    try:
        done = notes.send_back(store, edits, episode_id, apply_edit)
    except WorkflowError:
        for n in notes.rows(store, notes.family(store, episode_id)[0]):
            if n["id"] not in before and n["status"] == "open":
                notes.remove(store, n["id"])  # it was not taken, so it must not linger
        raise
    if done["status"] == "remade":
        return {"say": f"Done. {plain(change)} on line {number + 1}." + (" Your PC films that line again now." if online else " Your PC will film it as soon as it is on."), "change": change, "episode_id": done["episode_id"]}
    return {"say": f"On it. Wren is changing line {number + 1} now, and the new version will appear here." if online else f"Got it. Line {number + 1} gets changed as soon as your PC is on.", "change": None}


def plain(change):
    if not change:
        return "Changed"
    (k, v), = list(change.items())[:1]
    return {"screen": lambda: f"The screen now says “{v['messages'][-1]['text']}”", "line": lambda: "New words", "thing": lambda: f"It is a {v.replace('_', ' ')} now",
            "location": lambda: f"Moved to the {v}", "view": lambda: f"New camera, {notes.VIEWS[v].lower()}", "who": lambda: f"{GUESTS[v][0]} is in the shot"}[k]()
