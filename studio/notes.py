"""The edit window: notes pinned to a moment, revisions, versions and standing orders for each agent.

A note belongs to a line (scene) of one version. Sending notes back makes one new version; only the
lines with notes are changed, and the PC only films those lines again.
"""
import json
import re
from pathlib import Path

from studio import devices
from studio.engine import WorkflowError, utc_now
from studio.gags import GUESTS, STAGINGS, VIEWS
from studio.render_job import as_filmed
from studio.things import NEAR, WORDS

AGENTS = {"research": "research", "script": "writer", "storyboard": "storyboard", "review": "reviewer",
          "render": "renderer", "approval": "scheduler", "publish": "publisher"}
WRITERS_ROOM = ("research", "writer", "storyboard", "reviewer")  # these read their orders before every job
STAGED = {"hold": "He holds it up", "carry": "He carries it", "giant": "As big as a house", "legs": "It grows legs",
          "help": "Argue over it", "crowd": "A crowd stares", "swarm": "Dozens of them", "bed": "Tucked up in bed", "pile": "A heap of people",
          "line": "On the washing line", "bath": "In the bath", "pram": "In a pram", "lead": "On a lead", "counter": "Over a counter", "dinner": "Sat down to dinner",
          "desk": "Behind a desk", "pot": "In a flowerpot", "parked": "Getting a ticket", "sick": "Ill in bed",
          "feed": "He feeds it", "follow": "It follows him home", "chase": "It chases someone", "bark": "It shouts at something", "flood": "It floods the place crying", "sneeze": "A massive sneeze",
          "grow": "It grows huge", "shrink": "It shrinks to nothing", "multiply": "One turns into loads", "slam": "He whacks it", "throw": "He throws it", "shout": "He shouts at it", "hide": "He hides from it",
          "run": "He grabs it and runs", "call": "He is on the phone", "queue": "A queue of people with theirs", "knock": "It turns up at the door", "rain": "It gets rained on", "pay": "His money flies off",
          "boom": "It blows up", "sit": "It sits in his chair", "push": "He shoves it along", "drop": "It falls from the sky", "says": "Someone says it, in a bubble", "day": "A page off the calendar",
          "hug": "He hugs it", "fly": "It floats away with him", "dig": "It digs up the garden", "spill": "Loads pour out of it", "wear": "He dresses it up", "ride": "It drives off", "steal": "It nicks something", "boil": "It overheats, steam everywhere",
          "dance": "They dance", "stare": "It stares at him", "note": "It holds up a note", "laugh": "It laughs at him", "smell": "It stinks", "hearts": "Hearts everywhere", "leave": "It leaves with a suitcase",
          "door": "He shuts the door on it", "fix": "He hammers at it", "wait": "A giant clock", "number": "A giant number", "show": "He shows the thing being talked about", "act": "He acts it out", "wants": "It asks for something, in a bubble", "floor": "It has his bed, he is on the floor"}


def init(store):
    with store.connect(True) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS edit_notes(id INTEGER PRIMARY KEY, root INTEGER NOT NULL, episode_id INTEGER NOT NULL,
            at REAL NOT NULL, scene INTEGER NOT NULL, text TEXT NOT NULL, change TEXT NOT NULL, status TEXT NOT NULL,
            fixed_in INTEGER, answer TEXT, created_at TEXT NOT NULL, until REAL, marks TEXT)""")
        c.execute("CREATE TABLE IF NOT EXISTS post_plan(episode_id INTEGER PRIMARY KEY, day TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS agent_orders(id INTEGER PRIMARY KEY, agent TEXT NOT NULL, text TEXT NOT NULL, created_at TEXT NOT NULL)")


def source_of(key):
    m = re.match(r"auto-edit-(\d+)-", str(key or ""))
    return int(m[1]) if m else None


def family(store, episode_id):
    """(first version, [every version's id, oldest first])."""
    with store.connect() as c:
        rows = {r["id"]: source_of(r["idempotency_key"]) for r in c.execute("SELECT id,idempotency_key FROM episodes")}
    if episode_id not in rows:
        raise WorkflowError("That video does not exist.")
    root = episode_id
    while rows.get(root) in rows and rows[root] is not None:
        root = rows[root]
    members, grew = {root}, True
    while grew:
        more = {i for i, parent in rows.items() if parent in members} - members
        members |= more
        grew = bool(more)
    return root, sorted(members)


def timings(episode):
    """Where each line starts in the finished video, falling back to the planned lengths."""
    scenes = (episode.get("storyboard") or {}).get("scenes") or []
    meta=(episode.get("render") or {}).get("metadata") or {}
    from studio.world_story import plan_for
    p=plan_for(episode); shots=meta.get("renderer",{}).get("shot_timing",[])
    if p and shots and scenes:
        N=len(p["lines"]);g=len(scenes);cuts=[]
        for i in range(g):
            low=i*N//g+1; high=(i+1)*N//g
            group=[s for s in shots if low<=int(s["line"])<=high]
            if not group:break
            start=min(float(s["start"]) for s in group);end=max(float(s["end"]) for s in group)
            cuts.append({"start":round(start,3),"seconds":round(end-start,3)})
        if len(cuts)==g:return cuts
    filmed = meta.get("scenes") or []
    out, start = [], 0.0
    for i, s in enumerate(scenes):
        real = filmed[i] if len(filmed) == len(scenes) and isinstance(filmed[i], dict) else {}
        length = float(real.get("actual_seconds") or s["seconds"])
        out.append({"start": round(start, 3), "seconds": round(length, 3)})
        start += length
    return out


def on_screen(store, episode):
    """What is where in the finished picture, a few times a second, so the owner can tap it. Older films have none."""
    try:
        path = (store.render_root / episode["render"]["path"]).with_name("where.json")
        return json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _row(r):
    return {"id": r["id"], "episode_id": r["episode_id"], "at": r["at"], "scene": r["scene"], "text": r["text"],
            "change": json.loads(r["change"]), "status": r["status"], "fixed_in": r["fixed_in"], "answer": r["answer"],
            "until": r["until"], "marks": json.loads(r["marks"] or "[]")}


def rows(store, root):
    init(store)
    with store.connect() as c:
        return [_row(r) for r in c.execute("SELECT * FROM edit_notes WHERE root=? ORDER BY scene,at,id", (root,))]


def view(store, episode_id):
    """Everything the edit window shows."""
    root, ids = family(store, episode_id)
    versions, cuts = [], {}
    for n, i in enumerate(ids, 1):
        e = store.get_episode(i)
        versions.append({"id": i, "n": n, "video": bool(e.get("render")), "approval": (e.get("approval") or {}).get("decision"),
                         "title": e["title"], "created_at": e["created_at"]})
        cuts[i] = timings(e)
    episode = store.get_episode(episode_id)
    parent = source_of(episode.get("idempotency_key"))
    since = None
    if parent in ids:
        old = store.get_episode(parent)
        since = {"id": parent, "n": ids.index(parent) + 1, "changes": compare(as_filmed(old), as_filmed(episode)),
                 "seconds": round(sum(c["seconds"] for c in cuts[episode_id]) - sum(c["seconds"] for c in cuts[parent]), 1)}
    scenes = [{**t, "line": s["narration"], "location": s.get("location"), "staging": s.get("staging"), "view": s.get("view"), "who": s.get("who"),
               "thing": (thing := next(iter(s.get("props") or []), None)), "screen": (devices.clean(s.get("screen") or devices.guess(s["narration"])) if thing in devices.DEVICES else None)} for s, t in zip(as_filmed(episode), cuts[episode_id])]
    notes = []
    for note in rows(store, root):
        fixed = cuts.get(note["fixed_in"]) or []
        first = cuts.get(note["episode_id"]) or []
        notes.append({**note, "from": first[note["scene"]] if note["scene"] < len(first) else None,
                      "to": fixed[note["scene"]] if note["scene"] < len(fixed) else None})
    meta = (episode.get("render") or {}).get("metadata") or {}
    return {"id": episode_id, "root": root, "versions": versions, "scenes": scenes, "notes": notes, "since": since, "approval": (episode.get("approval") or {}).get("decision"), "video": bool(episode.get("render")), "title": episode["title"], "map": on_screen(store, episode), "fps": meta.get("sample_fps") or 24,
            "duration": round(sum(s["seconds"] for s in scenes), 3),
            "choices": {"staging": STAGED, "view": VIEWS, "who": {k: v[0] for k, v in GUESTS.items()},
                        "location": {k: k.capitalize() for k in sorted(NEAR)}, "thing": {k: k.replace("_", " ").capitalize() for k in sorted(WORDS)}}}


def _marks(raw):
    """Freehand strokes on the picture, as fractions of its width and height."""
    out = []
    for stroke in raw if isinstance(raw, list) else []:
        points = [[round(min(1, max(0, float(p[0]))), 3), round(min(1, max(0, float(p[1]))), 3)] for p in stroke[:300]
                  if isinstance(p, (list, tuple)) and len(p) == 2 and all(type(v) in (int, float) for v in p)] if isinstance(stroke, list) else []
        if len(points) > 1:
            out.append(points)
    return out[:12]


def where(marks):
    """What the owner's drawing points at, in words the agents can use."""
    points = [p for stroke in marks for p in stroke]
    if not points:
        return ""
    x, y = ((min(p[k] for p in points) + max(p[k] for p in points)) / 2 for k in (0, 1))
    wide = max(p[0] for p in points) - min(p[0] for p in points) > .7 and max(p[1] for p in points) - min(p[1] for p in points) > .7
    if wide:
        return "the whole picture"
    up, side = "top" if y < .33 else "bottom" if y > .67 else "middle", "left" if x < .33 else "right" if x > .67 else "middle"
    return "the middle of the picture" if up == side else f"the {up} {side} of the picture"


def covers(note, cuts):
    """Every line a note touches: one moment, or all of a range."""
    end = note["until"] if note["until"] is not None else note["at"]
    return [i for i, c in enumerate(cuts) if i == note["scene"] or (c["start"] < end - .05 and c["start"] + c["seconds"] > note["at"] + .05)]


def _part(note, cuts):
    """How far through its line a note on one moment is, from 0 to 1."""
    if note["until"] is not None or note["scene"] >= len(cuts):
        return None
    cut = cuts[note["scene"]]
    return min(.999, max(0., (note["at"] - cut["start"]) / max(.1, cut["seconds"])))


def _change(raw):
    """Only choices the studio can film."""
    raw = raw if isinstance(raw, dict) else {}
    allowed = {"staging": STAGINGS, "view": VIEWS, "who": GUESTS, "location": NEAR, "thing": WORDS}
    out = {k: raw[k] for k, options in allowed.items() if isinstance(raw.get(k), str) and raw[k] in options}
    line = " ".join(str(raw.get("line") or "").split())[:300]
    if line:
        out["line"] = line
    if screen := devices.clean(raw.get("screen")):
        out["screen"] = screen
    return out


def add(store, episode_id, payload):
    init(store)
    episode = store.get_episode(episode_id)
    scenes = (episode.get("storyboard") or {}).get("scenes") or []
    if not scenes:
        raise WorkflowError("This video has no script yet.")
    if (episode.get("approval") or {}).get("decision") == "approved":
        raise WorkflowError("This version is approved. Notes go on videos waiting for you.")
    try:
        at = max(0.0, float(payload.get("at") or 0))
    except (TypeError, ValueError):
        raise WorkflowError("That moment is not in the video.") from None
    cuts = timings(episode)
    scene = max((i for i, c in enumerate(cuts) if c["start"] <= at + 1e-3), default=0)
    text, change = " ".join(str(payload.get("text") or "").split())[:400], _change(payload.get("change"))
    if change.get("line") == scenes[scene]["narration"]:
        change.pop("line")
    if not text and not change:
        raise WorkflowError("Say what to change, or pick one of the options.")
    until, marks = payload.get("until"), _marks(payload.get("marks"))
    until = round(float(until), 3) if type(until) in (int, float) and until > at + .2 else None
    if until is not None and "line" in change:
        raise WorkflowError("New words belong to one line. Leave them as a note on a single moment.")
    root, _ = family(store, episode_id)
    with store.connect(True) as c:
        c.execute("INSERT INTO edit_notes(root,episode_id,at,scene,text,change,status,created_at,until,marks) VALUES(?,?,?,?,?,?,'open',?,?,?)",
                  (root, episode_id, round(at, 3), scene, text, json.dumps(change), utc_now(), until, json.dumps(marks)))
    return view(store, episode_id)


def remove(store, note_id):
    init(store)
    with store.connect(True) as c:
        r = c.execute("SELECT * FROM edit_notes WHERE id=?", (note_id,)).fetchone()
        if not r or r["status"] != "open":
            raise WorkflowError("Only a note that has not been sent can be removed.")
        c.execute("DELETE FROM edit_notes WHERE id=?", (note_id,))
    return {"status": "removed"}


def check(store, note_id, verdict):
    """The owner looked at a fix: it is right, or it goes back as a note on the newest version."""
    init(store)
    if verdict not in ("fixed", "not_yet"):
        raise WorkflowError("Say fixed or not yet.")
    with store.connect(True) as c:
        r = c.execute("SELECT * FROM edit_notes WHERE id=?", (note_id,)).fetchone()
        if not r or r["status"] != "check":
            raise WorkflowError("That note is not waiting to be checked.")
        if verdict == "fixed":
            c.execute("UPDATE edit_notes SET status='fixed' WHERE id=?", (note_id,))
            return {"status": "fixed"}
        c.execute("UPDATE edit_notes SET status='not_yet' WHERE id=?", (note_id,))
        cuts = timings(store.get_episode(r["fixed_in"]))
        at = cuts[r["scene"]]["start"] if r["scene"] < len(cuts) else 0
        until = None if r["until"] is None else round(at + r["until"] - r["at"], 3)  # a range stays a range
        c.execute("INSERT INTO edit_notes(root,episode_id,at,scene,text,change,status,created_at,until) VALUES(?,?,?,?,?,?,'open',?,?)",
                  (r["root"], r["fixed_in"], at, r["scene"], r["text"], r["change"], utc_now(), until))
    return {"status": "reopened"}


def apply_changes(scenes, notes):
    """Put the picked options into their lines."""
    out = [dict(s) for s in scenes]
    for note, number in [(n, i) for n in notes for i in n.get("scenes") or [n["scene"]]]:
        change = dict(note["change"])
        scene = out[number]
        thing = change.pop("thing", None)
        if thing:
            scene["props"] = [thing]
        if "line" in change:
            scene["narration"] = change.pop("line")
            scene["visual"] = f"{scene['title']}: {scene['narration']}"[:800]
        if change.get("who") and "staging" not in change and scene.get("staging") not in ("help", "crowd", "pile"):
            change["staging"] = "help"  # someone else can only be seen when a second person is in the shot
        scene.update(change)
        if note["change"].get("line"):
            scene.pop("beats", None)  # new words need new pictures
        elif {"staging", "location", "who"} & set(change):
            _repicture(scene, change, note.get("part"))
        if note["change"].get("line"):
            scene["seconds"] = max(3, min(12, round(len(scene["narration"].split()) / 2.6) + 1))
    return out


def _repicture(scene, change, part):
    """A change to what is seen goes to the picture that was on screen at that moment (part is how far through the line), or to every one."""
    from studio import beats
    rows = beats.clean(scene.get("beats"), scene["narration"]) or beats.plan(scene)
    if not rows:
        return
    word = part * len(scene["narration"].split()) if part is not None else None
    hit = [rows[max((i for i, b in enumerate(rows) if b["from"] <= word), default=0)]] if word is not None else rows
    for b in hit:
        b.update({k: change[k] for k in ("staging", "location", "who") if k in change})
        if "staging" in change:
            b.pop("face", None)
            b.pop("with", None)
    scene["beats"] = rows


def send_back(store, edits, episode_id, apply_edit):
    """Turn every open note into one job. Picked options are applied at once; words go to the writer on the PC."""
    init(store)
    root, _ = family(store, episode_id)
    episode = store.get_episode(episode_id)
    if episode.get("approval"):
        raise WorkflowError("This version is finished with. Open the newest one.")
    notes = [n for n in rows(store, root) if n["status"] == "open" and n["episode_id"] == episode_id]
    if not notes:
        raise WorkflowError("Add a note first.")
    cuts = timings(episode)
    for n in notes:
        n["scenes"] = covers(n, cuts)
        n["part"] = _part(n, cuts)
    if pending(store, episode_id):
        raise WorkflowError("The agents are already working on this one.")
    said = "; ".join(n["text"] or ", ".join(v if isinstance(v, str) else "new messages on the screen" for v in n["change"].values()) for n in notes)[:280]
    written = [n for n in notes if n["text"]]
    _mark(store, notes, "working")
    if written:
        edits.add(episode_id, said, notes=[{"scene": i, "text": n["text"] + (f" (the owner drew on {where(n['marks'])})" if n["marks"] else "")} for n in written for i in n["scenes"]], picked=[n["id"] for n in notes])
        return {"status": "sent", "notes": len(notes)}
    try:
        new = apply_edit(store, episode_id, episode["title"], apply_changes(as_filmed(episode), notes), said)
    except Exception:
        _mark(store, notes, "open")
        raise
    finish(store, [n["id"] for n in notes], new)
    return {"status": "remade", "episode_id": new, "notes": len(notes)}


def pending(store, episode_id):
    with store.connect() as c:
        return bool(c.execute("SELECT 1 FROM edit_notes WHERE episode_id=? AND status='working'", (episode_id,)).fetchone())


def _mark(store, notes, status):
    with store.connect(True) as c:
        c.executemany("UPDATE edit_notes SET status=? WHERE id=?", [(status, n["id"]) for n in notes])


def finish(store, ids, new, answers=None):
    with store.connect(True) as c:
        c.executemany("UPDATE edit_notes SET status='check',fixed_in=? WHERE id=?", [(new, i) for i in ids])
        for i, answer in (answers or {}).items():
            c.execute("UPDATE edit_notes SET answer=? WHERE id=?", (str(answer)[:200], i))


def failed(store, ids, why):
    with store.connect(True) as c:
        c.executemany("UPDATE edit_notes SET status='open',answer=? WHERE id=?", [(str(why)[:200], i) for i in ids])


def revised(store, spec, scenes, apply_edit):
    """The PC has rewritten the lines with notes. Everything else stays exactly as it was."""
    ids = spec["picked"]
    episode = store.get_episode(spec["episode_id"])
    before = as_filmed(episode)
    notes = [n for n in rows(store, family(store, spec["episode_id"])[0]) if n["id"] in ids]
    for n in notes:
        n["scenes"] = covers(n, timings(episode))
        n["part"] = _part(n, timings(episode))
    base = apply_changes(before, notes)
    touched = {n["scene"] for n in spec["notes"]}
    if not isinstance(scenes, list) or len(scenes) != len(base):
        raise WorkflowError("The writer did not send back every line.")
    out = []
    for i, scene in enumerate(base):
        new = scenes[i] if i in touched and isinstance(scenes[i], dict) else {}
        now = {**{k: scene.get(k) for k in ("staging", "view", "who", "location", "screen")}, "line": scene["narration"], "thing": next(iter(scene.get("props") or []), None)}
        wanted = _change({**new, "line": new.get("narration"), "thing": next(iter(new.get("props") or []), None)})
        now["view"] = now["view"] or "front"  # the ordinary camera, so choosing it is not a change
        change = {k: v for k, v in wanted.items() if v != now[k]}
        out += apply_changes([scene], [{"scene": 0, "change": change, "part": next((n["part"] for n in notes if i in n["scenes"]), None)}])
    if out == before:
        raise WorkflowError("The agents could not turn that into a change. Try saying it another way, or pick an option.")
    new_id = apply_edit(store, spec["episode_id"], episode["title"], out, spec["request"])
    finish(store, ids, new_id)
    return new_id


def summary(store):
    """Per video: version number, notes waiting, being worked on, or ready to check."""
    init(store)
    with store.connect() as c:
        parents = {r["id"]: source_of(r["idempotency_key"]) for r in c.execute("SELECT id,idempotency_key FROM episodes ORDER BY id")}
        counts = [dict(r) for r in c.execute("SELECT episode_id,fixed_in,status,COUNT(*) n FROM edit_notes GROUP BY episode_id,fixed_in,status")]
    out = {}
    for i, parent in parents.items():
        out[i] = {"version": out[parent]["version"] + 1 if parent in out else 1, "notes_open": 0, "notes_working": 0, "notes_check": 0}
    for r in counts:
        key, where = {"open": ("notes_open", "episode_id"), "working": ("notes_working", "episode_id"), "check": ("notes_check", "fixed_in")}.get(r["status"], (None, None))
        if key and r[where] in out:
            out[r[where]][key] += r["n"]
    return out


def orders(store):
    init(store)
    with store.connect() as c:
        return [dict(r) for r in c.execute("SELECT id,agent,text,created_at FROM agent_orders ORDER BY id")]


def for_prompts(store):
    out = {}
    for o in orders(store):
        out.setdefault(o["agent"], []).append(o["text"])
    return out


def give_order(store, station, text):
    """A standing instruction the agent reads before every job from now on."""
    agent, text = AGENTS.get(station), " ".join(str(text or "").split())[:240]
    if agent not in WRITERS_ROOM:
        raise WorkflowError("That agent does not take standing instructions.")
    if len(text) < 4:
        raise WorkflowError("Tell them what you want.")
    init(store)
    with store.connect(True) as c:
        if c.execute("SELECT COUNT(*) FROM agent_orders WHERE agent=?", (agent,)).fetchone()[0] >= 8:
            raise WorkflowError("They already have eight instructions. Remove one first.")
        c.execute("INSERT INTO agent_orders(agent,text,created_at) VALUES(?,?,?)", (agent, text, utc_now()))
    store.log(agent, "owner_instruction", "complete", text)
    return {"say": "Got it. I'll do that on every video from now on.", "orders": orders(store)}


def drop_order(store, ident):
    init(store)
    with store.connect(True) as c:
        c.execute("DELETE FROM agent_orders WHERE id=?", (ident,))
    return {"orders": orders(store)}


def plan(store, episode_id, day):
    """The day the owner wants to post an approved video. Nothing is posted by the studio itself."""
    init(store)
    e = store.get_episode(episode_id)
    if (e.get("approval") or {}).get("decision") != "approved":
        raise WorkflowError("Approve the video first.")
    if day and not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])-([0-2]\d|3[01])", str(day)):
        raise WorkflowError("Pick a day.")
    with store.connect(True) as c:
        c.execute("DELETE FROM post_plan WHERE episode_id=?", (episode_id,))
        if day:
            c.execute("INSERT INTO post_plan VALUES(?,?)", (episode_id, day))
    return {"day": day or None}


def plans(store):
    init(store)
    with store.connect() as c:
        return {r["episode_id"]: r["day"] for r in c.execute("SELECT * FROM post_plan")}


def compare(before, after):
    """What changed between two versions, in plain words, line by line."""
    names = {"staging": STAGED, "view": VIEWS, "who": {k: v[0] for k, v in GUESTS.items()}}
    out = []
    for i, (a, b) in enumerate(zip(before, after)):
        if a["narration"] != b["narration"]:
            out.append({"scene": i, "what": "New words"})
        for k in ("staging", "view", "who"):
            if (a.get(k) or ("front" if k == "view" else None)) != b.get(k) and b.get(k):
                out.append({"scene": i, "what": names[k][b[k]]})
        if a.get("location") != b.get("location"):
            out.append({"scene": i, "what": f"Moved to the {b['location']}"})
        if (a.get("props") or [])[:1] != (b.get("props") or [])[:1] and b.get("props"):
            out.append({"scene": i, "what": f"Now a {b['props'][0].replace('_', ' ')}"})
        if a.get("screen") != b.get("screen") and b.get("screen"):
            out.append({"scene": i, "what": "The screen says “" + " / ".join(m["text"] for m in b["screen"]["messages"]) + "”"})
    return out
