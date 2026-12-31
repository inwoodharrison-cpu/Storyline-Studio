"""Durable local daily drafting, explicit opt-in. Never posts to a platform."""
from __future__ import annotations
import datetime as dt
import json
from zoneinfo import ZoneInfo
from studio.engine import WorkflowError
UK=ZoneInfo("Europe/London")

def init(store):
    with store.connect(True) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS studio_autopilot
          (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL DEFAULT 0,
           hour INTEGER NOT NULL DEFAULT 9, minute INTEGER NOT NULL DEFAULT 0,
           render_preview INTEGER NOT NULL DEFAULT 0)""")
        c.execute("INSERT OR IGNORE INTO studio_autopilot(id) VALUES(1)")
        c.execute("""CREATE TABLE IF NOT EXISTS studio_daily_runs
          (day TEXT PRIMARY KEY,status TEXT NOT NULL,episode_id INTEGER,detail TEXT NOT NULL,updated_at TEXT NOT NULL)""")

def status(store):
    init(store)
    with store.connect() as c:
        settings=dict(c.execute("SELECT * FROM studio_autopilot WHERE id=1").fetchone())
        settings["enabled"]=bool(settings["enabled"]);settings["render_preview"]=bool(settings["render_preview"])
        settings["last_run"]=dict(x) if (x:=c.execute("SELECT * FROM studio_daily_runs ORDER BY day DESC LIMIT 1").fetchone()) else None
        return settings

def configure(store,payload):
    enabled=payload.get("enabled");preview=payload.get("render_preview",False);hour=payload.get("hour",9);minute=payload.get("minute",0)
    if type(enabled) is not bool or type(preview) is not bool or type(hour) is not int or type(minute) is not int or not 0<=hour<24 or not 0<=minute<60:
        raise WorkflowError("Choose a valid UK daily time.")
    init(store)
    with store.connect(True) as c:c.execute("UPDATE studio_autopilot SET enabled=?,hour=?,minute=?,render_preview=? WHERE id=1",(int(enabled),hour,minute,int(preview)))
    return status(store)

def _record(store,day,state,episode_id,detail):
    with store.connect(True) as c:
        c.execute("""INSERT INTO studio_daily_runs(day,status,episode_id,detail,updated_at) VALUES(?,?,?,?,?)
          ON CONFLICT(day) DO UPDATE SET status=excluded.status,episode_id=excluded.episode_id,detail=excluded.detail,updated_at=excluded.updated_at""",
          (day,state,episode_id,detail[:300],dt.datetime.now(dt.timezone.utc).isoformat()))

def run(store,force=False,now=None):
    """Idempotent once per local date. Resume real stages after interruption."""
    config=status(store)
    now=now or dt.datetime.now(UK)
    if now.tzinfo is None:raise ValueError("Timezone required.")
    now=now.astimezone(UK);day=now.date().isoformat()
    if not force and (not config["enabled"] or (now.hour,now.minute)<(config["hour"],config["minute"])):return None
    with store.connect() as c:prior=c.execute("SELECT * FROM studio_daily_runs WHERE day=?",(day,)).fetchone()
    if prior and prior["status"] in ("ready","render_started") and not force:return None
    if prior and prior["status"]=="blocked" and not force:return None
    key="daily-"+day
    state=store.state()
    episode=next((e for e in state["episodes"] if e.get("idempotency_key")==key),None)
    try:
        if not episode:
            ids=[s["id"] for s in state["sources"][:10]]
            if not ids:raise WorkflowError("Add at least one source observation before daily generation.")
            candidates=store.generate_ideas(ids,1)["ideas"]
            if not candidates:raise WorkflowError("The original idea bank is exhausted; supply new ideas or configure a local writing model.")
            idea=candidates[0]
            episode=store.create_episode({"title":idea["title"],"premise":idea["premise"],"source_ids":ids,"idempotency_key":key})
        _record(store,day,"planning",episode["id"],"Running local agent stages.")
        for stage in ["research","script","storyboard","review","render_handoff"]:
            episode=store.advance(episode["id"],stage)
            if stage=="review" and not episode["review"]["passed"]:raise WorkflowError("Structural review blocked the episode.")
        _record(store,day,"ready",episode["id"],"Ready for video production and owner review.")
        return {"day":day,"status":"ready","episode_id":episode["id"],"render_preview":config["render_preview"]}
    except WorkflowError as exc:
        ident=episode["id"] if episode else None
        _record(store,day,"blocked",ident,str(exc))
        store.log("scheduler","daily_draft","blocked",str(exc),ident)
        return {"day":day,"status":"blocked","error":str(exc),"episode_id":ident}
