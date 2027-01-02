"""Read model for the factory floor: every recorded step of every episode."""
import json

from studio import kit, notes, social_queue, world_story

STATIONS = (("research", "Research"), ("script", "Script"), ("storyboard", "Storyboard"), ("review", "Quality check"),
            ("render", "Render"), ("approval", "Your approval"), ("publish", "Publish"))


def _load(value):
    try:
        return json.loads(value) if value else None
    except ValueError:
        return None


def _station(e, published):
    """The step an episode is currently waiting at."""
    for key in ("research", "script", "storyboard", "review"):
        if not e[key]:
            return key
    if not e["review"].get("passed"):
        return "review"
    if not e["render"]:
        return "render"
    if not e["approval"]:
        return "approval"
    return "done" if published else "publish"


def view(store, jobs, worker_seen=None, limit=25, hidden=lambda e: False, unwritten=lambda e: False, needs_ok=lambda e: False):
    kit.init(store)
    social_queue.init(store)
    versions, days = notes.summary(store), notes.plans(store)
    with store.connect() as c:
        latest = [dict(x) for x in c.execute("SELECT agent,action,status,message,created_at,episode_id FROM events WHERE status='complete' ORDER BY id DESC LIMIT 8")]
        rows = [dict(r) for r in c.execute("SELECT * FROM episodes ORDER BY id DESC LIMIT ?", (limit,))]
        episodes = []
        rows = [r for r in rows if not hidden({**r, "render": _load(r["render"]), "approval": _load(r["approval"])})]
        for row in rows:
            e = {k: _load(row[k]) for k in ("research", "script", "storyboard", "review", "render", "approval", "publication")}
            events = [dict(x) for x in c.execute(
                "SELECT agent,action,status,message,created_at FROM events WHERE episode_id=? ORDER BY id", (row["id"],))]
            job = jobs.get(str(row["id"])) or {}
            posted = [dict(x) for x in c.execute("SELECT platform,url,views,created_at FROM posted WHERE episode_id=?", (row["id"],))]
            published = bool(c.execute("SELECT 1 FROM social_jobs WHERE episode_id=? AND status='published' UNION SELECT 1 FROM posted WHERE episode_id=?", (row["id"], row["id"])).fetchone())
            artifact=e["render"]
            try:
                p=(store.render_root/artifact["path"]).resolve()
                present=p.is_relative_to(store.render_root) and p.is_file() and p.stat().st_size==artifact["bytes"]
            except (KeyError,TypeError,OSError,ValueError):present=False
            episodes.append({
                "id": row["id"], "format": "world" if world_story.plan_for(e) else "clay", "title": row["title"], "premise": row["premise"], "created_at": row["created_at"],
                "station": "script" if not e["render"] and not e["approval"] and unwritten(row) else _station(e, published),
                "writing": bool(not e["render"] and not e["approval"] and unwritten(row)),
                "needs_ok": bool(e["storyboard"] and not unwritten(row) and needs_ok({**row, "render": e["render"], "approval": e["approval"]})),
                "sources": [{k: s.get(k) for k in ("title", "url", "notes")} for s in (e["research"] or {}).get("source_receipts", [])],
                "script": None if not e["render"] and unwritten(row) else (e["script"] or {}).get("narration"),
                "scenes": [{k: s.get(k) for k in ("title", "narration", "visual", "seconds", "location", "screen")} for s in ([] if not e["render"] and unwritten(row) else (e["storyboard"] or {}).get("scenes", []))],  # nobody sees a placeholder
                "checks": (e["review"] or {}).get("checks", []),
                "render_job": {k: job.get(k) for k in ("status", "error", "stage", "frames_total", "frames_rendered", "pictures", "seconds_left","work_active","waiting_reason")} if job else None,
                "video":bool(present),"video_missing":bool(artifact and not present),
                "approval": (e["approval"] or {}).get("decision"),
                "replaced": str((e["approval"] or {}).get("notes") or "").startswith("Replaced by episode"),
                "events": events, "posted": posted, "post_day": days.get(row["id"]), **versions.get(row["id"], {}),
            })
    return {"stations": [{"key": k, "label": label, "waiting": [e["id"] for e in episodes if e["station"] == k]} for k, label in STATIONS],
            "episodes": episodes, "orders": notes.orders(store), "latest": latest, "worker_last_seen_seconds": worker_seen}
