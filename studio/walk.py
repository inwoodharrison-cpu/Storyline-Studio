"""XP for jobs done on foot in the factory. Levels work like the agents': 100 XP each.

The points for each job live here, so the page can only say which job was done.
Each job pays once a day. This never touches the agents' own XP.
"""
import json
from datetime import datetime, timezone

JOBS = {
    "director": {"call": 10, "desks": 40, "idea": 30},
    "big-ears": {"agents": 30, "hello": 25, "screen": 15},
    "ginger-man": {"dash": 20, "reels": 35, "desks": 15},
    "wide-head": {"crates": 30, "agents": 15, "reels": 25},
    "pineapple-man": {"tour": 30, "hello": 20, "screen": 15},
    "tiny-grandad": {"sit": 15, "plants": 30, "boss": 15},
}


# Worth the same to everybody: levels, the boss and the games outside.
PLAY = {"level-breakfast": 25, "level-garden": 30, "level-pillows": 35, "level-laundry": 40,
        "level-neon": 45, "level-boss": 100, "goal": 10, "race": 20}
LEVELS = ("breakfast", "garden", "pillows", "laundry", "neon", "boss")
OWN = ("spark", "bubble", "fire", "ghost", "rainbow", "heart", "quick", "triple")
TROPHIES = ("first", "half", "all", "boss", "star9", "star18", "rich", "goal", "race", "fast", "stomp", "cast")


def _today():
    return datetime.now(timezone.utc).date().isoformat()


def _table(c):
    c.execute("CREATE TABLE IF NOT EXISTS walk_xp(character TEXT NOT NULL,job TEXT NOT NULL,"
              "day TEXT NOT NULL,xp INTEGER NOT NULL,PRIMARY KEY(character,job,day))")
    c.execute("CREATE TABLE IF NOT EXISTS walk_save(id INTEGER PRIMARY KEY CHECK(id=1),data TEXT NOT NULL)")


def _view(c):
    xp = {name: 0 for name in JOBS}
    for row in c.execute("SELECT character,SUM(xp) AS xp FROM walk_xp GROUP BY character"):
        if row["character"] in xp:
            xp[row["character"]] = row["xp"]
    done = {name: [] for name in JOBS}
    for row in c.execute("SELECT character,job FROM walk_xp WHERE day=?", (_today(),)):
        if row["character"] in done:
            done[row["character"]].append(row["job"])
    row = c.execute("SELECT data FROM walk_save WHERE id=1").fetchone()
    return {"day": _today(), "xp": xp, "done": done, "save": json.loads(row["data"]) if row else None}


def view(store):
    with store.connect(True) as c:
        _table(c)
        return _view(c)


def finish(store, character, job):
    character, job = (v if isinstance(v, str) else "" for v in (character, job))
    points = JOBS.get(character, {}).get(job) or (PLAY.get(job) if character in JOBS else None)
    if not points:
        return {"error": "No such job.", "awarded": 0}
    with store.connect(True) as c:
        _table(c)
        new = c.execute("INSERT OR IGNORE INTO walk_xp VALUES(?,?,?,?)", (character, job, _today(), points)).rowcount
        return {**_view(c), "awarded": points if new else 0}


def _whole(value, most=10_000_000):
    return max(0, min(most, int(value))) if isinstance(value, (int, float)) and value == value else 0


def _time(value):
    return round(max(0.0, min(3600.0, float(value))), 2) if isinstance(value, (int, float)) and value == value else 0


def _merge(a, b):
    """Two saves into one, keeping the best of each, so a phone and a PC never wipe each other."""
    quick = [t for t in (a["race"], b["race"]) if t > 0]
    levels = {}
    for key in LEVELS:
        both = [s["levels"][key] for s in (a, b) if key in s["levels"]]
        if both:
            levels[key] = {"stars": both[0]["stars"] | both[-1]["stars"], "best": min(x["best"] for x in both)}
    return {**{k: max(a[k], b[k]) for k in ("coins", "goals", "squashed")}, "trail": b["trail"], "levels": levels,
            "race": min(quick) if quick else 0,
            **{k: sorted(set(a[k]) | set(b[k])) for k in ("own", "trophies", "cast")}}


def _clean(s):
    s = s if isinstance(s, dict) else {}
    some = lambda k: s.get(k) if isinstance(s.get(k), list) else []
    levels = s.get("levels") if isinstance(s.get("levels"), dict) else {}
    return {"coins": _whole(s.get("coins")), "goals": _whole(s.get("goals")), "squashed": _whole(s.get("squashed")),
            "race": _time(s.get("race")), "trail": s.get("trail") if s.get("trail") in OWN[:5] else "",
            "own": [k for k in OWN if k in some("own")], "trophies": [k for k in TROPHIES if k in some("trophies")],
            "cast": [n for n in range(6) if n in some("cast")],
            "levels": {k: {"stars": _whole(v.get("stars")) & 7 | 1, "best": _time(v.get("best"))}
                       for k, v in levels.items() if k in LEVELS and isinstance(v, dict)}}


def save(store, data):
    new = _clean(data)
    with store.connect(True) as c:
        _table(c)
        row = c.execute("SELECT data FROM walk_save WHERE id=1").fetchone()
        if row:
            new = _merge(json.loads(row["data"]), new)
        c.execute("INSERT OR REPLACE INTO walk_save VALUES(1,?)", (json.dumps(new),))
    return {"save": new}
