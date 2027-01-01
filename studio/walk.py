"""XP for jobs done on foot in the factory. Levels work like the agents': 100 XP each.

The points for each job live here, so the page can only say which job was done.
Each job pays once a day. This never touches the agents' own XP.
"""
from datetime import datetime, timezone

JOBS = {
    "director": {"call": 10, "desks": 40, "idea": 30},
    "big-ears": {"agents": 30, "hello": 25, "screen": 15},
    "ginger-man": {"dash": 20, "reels": 35, "desks": 15},
    "wide-head": {"crates": 30, "agents": 15, "reels": 25},
    "pineapple-man": {"tour": 30, "hello": 20, "screen": 15},
    "tiny-grandad": {"sit": 15, "plants": 30, "boss": 15},
}


def _today():
    return datetime.now(timezone.utc).date().isoformat()


def _table(c):
    c.execute("CREATE TABLE IF NOT EXISTS walk_xp(character TEXT NOT NULL,job TEXT NOT NULL,"
              "day TEXT NOT NULL,xp INTEGER NOT NULL,PRIMARY KEY(character,job,day))")


def _view(c):
    xp = {name: 0 for name in JOBS}
    for row in c.execute("SELECT character,SUM(xp) AS xp FROM walk_xp GROUP BY character"):
        if row["character"] in xp:
            xp[row["character"]] = row["xp"]
    done = {name: [] for name in JOBS}
    for row in c.execute("SELECT character,job FROM walk_xp WHERE day=?", (_today(),)):
        if row["character"] in done:
            done[row["character"]].append(row["job"])
    return {"day": _today(), "xp": xp, "done": done}


def view(store):
    with store.connect(True) as c:
        _table(c)
        return _view(c)


def finish(store, character, job):
    points = JOBS.get(character if isinstance(character, str) else "", {}).get(job if isinstance(job, str) else "")
    if not points:
        return {"error": "No such job.", "awarded": 0}
    with store.connect(True) as c:
        _table(c)
        new = c.execute("INSERT OR IGNORE INTO walk_xp VALUES(?,?,?,?)", (character, job, _today(), points)).rowcount
        return {**_view(c), "awarded": points if new else 0}
