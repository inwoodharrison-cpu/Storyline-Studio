"""The reusable kit and the last mile: approved cast and sets, post captions,
what has been posted, and ideas typed in by the owner.
"""
import base64
import hashlib
import json
import random
import re

from studio.engine import WorkflowError, utc_now
from studio.people import NAMES, NEWCOMERS

CAST_NAMES = {**NAMES, **NEWCOMERS}

PLACES = ("shop", "street", "parking", "kitchen", "portrait", "station")
THEMES = {"Morning": "morning", "Teal": "teal", "Sunset": "sunset", "Candy": "candy", "Night": "night", "Mint": "mint"}
DECOR = ("plants", "crates", "lamps", "posters", "bunting", "boxes")
WAITING_SETS = 4
MAX_SETS = 40
PLATFORMS = ("tiktok", "instagram_reels", "youtube_shorts")


LOOK = 3  # goes up when the characters are remodelled


def init(store):
    with store.connect(True) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS kit_items(
          id INTEGER PRIMARY KEY, kind TEXT NOT NULL, key TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
          recipe TEXT NOT NULL, status TEXT NOT NULL, preview BLOB, created_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS posted(
          id INTEGER PRIMARY KEY, episode_id INTEGER NOT NULL, platform TEXT NOT NULL, url TEXT NOT NULL,
          views INTEGER, created_at TEXT NOT NULL, UNIQUE(episode_id,platform))""")
        c.execute("""CREATE TABLE IF NOT EXISTS post_captions(
          episode_id INTEGER NOT NULL REFERENCES episodes(id), platform TEXT NOT NULL,
          render_sha256 TEXT NOT NULL, caption TEXT NOT NULL, updated_at TEXT NOT NULL,
          PRIMARY KEY(episode_id,platform,render_sha256))""")
        for key, name in CAST_NAMES.items():
            c.execute("INSERT OR IGNORE INTO kit_items(kind,key,name,recipe,status,created_at) VALUES('cast',?,?,?,?,?)",
                      ("cast:" + key, name, json.dumps({"lead": key, "look": LOOK}), "approved" if key in NEWCOMERS else "new", utc_now()))  # the owner has already said yes to the newcomers
        # When the characters are remodelled, ask the PC for new pictures but keep your decisions.
        for row in c.execute("SELECT id,recipe FROM kit_items WHERE kind='cast'").fetchall():
            recipe = json.loads(row["recipe"])
            if recipe.get("look") != LOOK:
                c.execute("UPDATE kit_items SET recipe=?,preview=NULL WHERE id=?", (json.dumps({**recipe, "look": LOOK}), row["id"]))


def make_set(store):
    """The scene maker: add one unseen set while few are waiting for a decision."""
    init(store)
    with store.connect(True) as c:
        rows = c.execute("SELECT key,status FROM kit_items WHERE kind='set'").fetchall()
        if len(rows) >= MAX_SETS or sum(r["status"] == "new" for r in rows) >= WAITING_SETS:
            return None
        seen = {r["key"] for r in rows}
        rng = random.Random(len(rows) + 7)
        for _ in range(200):
            place = PLACES[(len(rows)) % len(PLACES)]
            label, theme = rng.choice(list(THEMES.items()))
            decor = sorted(rng.sample(DECOR, 2))
            key = f"set:{place}:{theme}:{'+'.join(decor)}"
            if key in seen:
                continue
            name = f"{label} {'studio' if place == 'portrait' else place} with {decor[0]} and {decor[1]}"
            c.execute("INSERT INTO kit_items(kind,key,name,recipe,status,created_at) VALUES('set',?,?,?,'new',?)",
                      (key, name, json.dumps({"location": place, "theme": theme, "decor": decor}), utc_now()))
            store._event(c, "storyboard", "set_built", "complete", f"Scene maker built a new set: {name}.")
            return name
    return None


def items(store):
    init(store)
    with store.connect() as c:
        rows = c.execute("SELECT id,kind,name,status,preview IS NOT NULL AS has_preview FROM kit_items "
                         "ORDER BY kind, status='new' DESC, id").fetchall()
    return [dict(r) for r in rows]


def decide(store, ident, status):
    if status not in ("approved", "rejected"):
        raise WorkflowError("Choose approve or reject.")
    init(store)
    with store.connect(True) as c:
        if not c.execute("UPDATE kit_items SET status=? WHERE id=?", (status, ident)).rowcount:
            raise WorkflowError("That item no longer exists.")
    return {"status": status}


def preview_job(store):
    init(store)
    with store.connect() as c:
        row = c.execute("SELECT id,kind,recipe FROM kit_items WHERE preview IS NULL AND status!='rejected' ORDER BY id LIMIT 1").fetchone()
    return {"id": row["id"], "kind": row["kind"], "recipe": json.loads(row["recipe"])} if row else None


def save_preview(store, ident, encoded):
    try:
        data = base64.b64decode(str(encoded), validate=True)
    except ValueError:
        raise WorkflowError("The preview is not an image.")
    if not data.startswith(b"\x89PNG") or len(data) > 1_500_000:
        raise WorkflowError("The preview is not a small PNG.")
    init(store)
    with store.connect(True) as c:
        c.execute("UPDATE kit_items SET preview=? WHERE id=?", (data, ident))
    return {"status": "saved"}


def preview(store, ident):
    init(store)
    with store.connect() as c:
        row = c.execute("SELECT preview FROM kit_items WHERE id=?", (ident,)).fetchone()
    return bytes(row["preview"]) if row and row["preview"] else None


def dress(store, story, episode_id):
    """The scene planner: give each scene an approved lead and an approved set."""
    init(store)
    from studio.notes import family
    episode_id = family(store, episode_id)[0]  # every version of a video keeps the same look
    with store.connect() as c:
        rows = c.execute("SELECT kind,recipe FROM kit_items WHERE status='approved' ORDER BY id").fetchall()
    leads = [json.loads(r["recipe"])["lead"] for r in rows if r["kind"] == "cast"]
    sets = [json.loads(r["recipe"]) for r in rows if r["kind"] == "set"]
    # Everyone you approved gets a turn as the host. One host per video, and the others turn up in it.
    turn = episode_id % len(leads) if leads else 0
    lead, crew = (leads[turn], leads[turn + 1:] + leads[:turn]) if leads else (None, [])
    scenes = []
    for scene in story["scenes"]:
        scene = dict(scene)
        if lead:
            scene["lead"] = lead
        if crew:
            scene["crew"] = crew[:3]
            if episode_id % 2:  # every other video, one of your characters is the other person too
                scene["who"] = crew[0]
        matches = [s for s in sets if s["location"] == scene.get("location", "station")]
        if matches:
            pick = matches[episode_id % len(matches)]
            scene["set"] = {"theme": pick["theme"], "decor": pick["decor"]}
        scenes.append(scene)
    return {**story, "scenes": scenes}


def clean_dressing(row):
    """Only known names ever reach Blender."""
    out = {}
    if row.get("lead") in CAST_NAMES:
        out["lead"] = row["lead"]
    crew = row.get("crew")
    if isinstance(crew, list) and (crew := [c for c in crew if c in CAST_NAMES][:3]):
        out["crew"] = crew
    look = row.get("set")
    if isinstance(look, dict) and look.get("theme") in THEMES.values():
        decor = look.get("decor") if isinstance(look.get("decor"), list) else []
        out["set"] = {"theme": look["theme"], "decor": [d for d in decor if d in DECOR][:3]}
    return out


ASKS = ("Send this to someone it has happened to.", "Has this ever happened to you?", "What would you have done?",
        "Tag the person who would do this.", "Be honest, how far would you have gone?")


def _credits(episode):
    # The legacy in-game camera records renderer="game_studio" rather than
    # a renderer metadata dictionary. It has no conditional rig/voice labels.
    render=episode.get("render") or {};metadata=render.get("metadata") or {}
    renderer=metadata.get("renderer") if isinstance(metadata,dict) else None
    if not isinstance(renderer,dict):return []
    from studio.social_queue import required_credits
    # Preserve required narration attribution even if an old record lacks
    # the optional cast list.
    cast=renderer.get("character_ids")
    normalized={**episode,"render":{**render,"metadata":{**metadata,"renderer":{**renderer,
                "character_ids":cast if isinstance(cast,(list,tuple)) else []}}}}
    return required_credits(normalized)


def caption(episode):
    """The opening line, a question people want to answer, and tags about this video."""
    from studio.things import mentioned
    story = (episode.get("script") or {}).get("narration") or episode["premise"]
    hook = re.split(r"(?<=[.?!])\s", story)[0]
    about = list(dict.fromkeys(mentioned(story)))[:2]
    tags = ["#whattodoif", "#comedy", "#animation", "#britishhumour"] + ["#" + w.replace("_", "") for w in about]
    credits = _credits(episode)
    from studio.igtools import clean
    body = [clean(hook[:200]), ASKS[episode["id"] % len(ASKS)]]
    return "\n".join([*body, ".", " ".join(tags), *credits])[:1800]


def best_lines(store, limit=3):
    """Opening lines of your own most watched posts, from the views you record."""
    init(store)
    with store.connect() as c:
        rows = c.execute("SELECT episode_id,SUM(views) AS seen FROM posted WHERE views>0 GROUP BY episode_id ORDER BY seen DESC LIMIT ?", (limit,)).fetchall()
    out = []
    for row in rows:
        scenes = (store.get_episode(row["episode_id"]).get("storyboard") or {}).get("scenes") or []
        if scenes:
            out.append(f"{scenes[0]['narration']} ({row['seen']} views)")
    return out


def _delivery_ready(store, episode):
    """Cheap read-only availability indicator; save/export additionally hash the exact file."""
    r=episode.get("render") or {}
    if (episode.get("approval") or {}).get("decision")!="approved" or (r.get("metadata") or {}).get("quality")!="full":
        return False
    try:
        path=(store.render_root/r["path"]).resolve()
        return bool(re.fullmatch(r"[0-9a-f]{64}",r["sha256"]) and path.is_relative_to(store.render_root)
                    and path.is_file() and path.stat().st_size==r["bytes"] and r["bytes"]>0)
    except (OSError,TypeError,KeyError,ValueError):return False


def _caption_rows(c, episode):
    sha=(episode.get("render") or {}).get("sha256")
    rows={r["platform"]:dict(r) for r in c.execute(
        "SELECT platform,caption,updated_at FROM post_captions WHERE episode_id=? AND render_sha256=?",(episode["id"],sha))}
    default=caption(episode)
    return {p:{"caption":rows[p]["caption"] if p in rows else default,
               "saved":p in rows,"updated_at":rows[p]["updated_at"] if p in rows else None} for p in PLATFORMS}


def post_view(store, episode_id):
    init(store)
    with store.connect() as c:
        episode=store._episode(c,episode_id)
        done = [{**dict(r),"verified":False} for r in c.execute("SELECT platform,url,views FROM posted WHERE episode_id=?", (episode_id,))]
        captions=_caption_rows(c,episode)
    r=episode.get("render") or {}
    return {"caption":caption(episode),"captions":captions,"posted":done,"metrics_verified":False,
            "episode_id":episode_id,"render_sha256":r.get("sha256"),"video_bytes":r.get("bytes"),
            "delivery_ready":_delivery_ready(store,episode)}


def save_caption(store, episode_id, payload):
    """Persist a manual platform caption for the exact approved full artifact."""
    if not isinstance(payload,dict) or payload.get("platform") not in PLATFORMS:
        raise WorkflowError("Choose TikTok, Instagram or YouTube.")
    p=payload["platform"];value=payload.get("caption");wanted=payload.get("render_sha256")
    if not isinstance(value,str) or not value.strip() or len(value)>1800:
        raise WorkflowError("Caption must be 1–1800 characters.")
    value=value.strip()
    from studio.social_queue import checked_path
    init(store);episode=store.get_episode(episode_id)
    if not _delivery_ready(store,episode):raise WorkflowError("Approve an available full-quality video first.")
    path,sha=checked_path(store,episode)
    if wanted!=sha:raise WorkflowError("The approved video changed. Refresh before saving.")
    for credit in _credits(episode):
        if credit not in value:value+="\n"+credit
    if len(value)>1800:raise WorkflowError("Leave room for the required creator credits (1800 characters total).")
    with store.connect(True) as c:
        latest=store._episode(c,episode_id)
        if (latest.get("render") or {}).get("sha256")!=sha or latest.get("approval")!=episode.get("approval") or not _delivery_ready(store,latest):
            raise WorkflowError("The approved video changed. Refresh before saving.")
        c.execute("INSERT INTO post_captions VALUES(?,?,?,?,?) ON CONFLICT(episode_id,platform,render_sha256) DO UPDATE SET caption=excluded.caption,updated_at=excluded.updated_at",
                  (episode_id,p,sha,value,utc_now()))
    return post_view(store,episode_id)


def mark_posted(store, episode_id, platform, url, views=None):
    """The owner's own record of a post; nothing here talks to a platform."""
    init(store)
    episode = store.get_episode(episode_id)
    if not episode.get("approval") or episode["approval"].get("decision") != "approved":
        raise WorkflowError("Approve the video first.")
    if platform not in PLATFORMS:
        raise WorkflowError("Choose TikTok, Instagram or YouTube.")
    url = str(url or "").strip()
    if url and not re.fullmatch(r"https://[^\s\"'<>]{4,400}", url):
        raise WorkflowError("Paste the post's https link, or leave it empty.")
    if views in ("", None):
        views = None
    elif not str(views).isdigit() or int(views) > 10**10:
        raise WorkflowError("Views must be a whole number.")
    with store.connect(True) as c:
        c.execute("INSERT INTO posted(episode_id,platform,url,views,created_at) VALUES(?,?,?,?,?) "
                  "ON CONFLICT(episode_id,platform) DO UPDATE SET url=CASE WHEN excluded.url='' THEN posted.url ELSE excluded.url END,"
                  "views=COALESCE(excluded.views,posted.views)",
                  (episode_id, platform, url, None if views is None else int(views), utc_now()))
        store._event(c, "publisher", "posted_by_owner", "complete", f"You recorded a {platform} post.", episode_id)
    return post_view(store, episode_id)


def own_idea(store, idea):
    """An idea typed by the owner goes onto the line like any other."""
    idea = " ".join(str(idea or "").split())
    if not 8 <= len(idea) <= 600:
        raise WorkflowError("Describe the idea in a sentence or two.")
    title = re.split(r"(?<=[.?!])\s", idea)[0][:140].rstrip(".")
    ids = [s["id"] for s in store.state()["sources"][:10]]
    episode = store.create_episode({"title": title, "premise": idea, "source_ids": ids,
                                    "idempotency_key": "auto-own-" + hashlib.sha256(idea.encode()).hexdigest()[:16]})
    store.log("writer", "idea_received", "complete", "Waiting for the writer on your PC to script it (needs Ollama).", episode["id"])
    return {"episode_id": episode["id"]}


def retry(store, episode_id):
    store.get_episode(episode_id)
    with store.connect(True) as c:
        n = c.execute("UPDATE render_job_attempts SET status='interrupted' WHERE episode_id=? AND status='failed'", (episode_id,)).rowcount
        store._event(c, "renderer", "retry_requested", "complete", "You asked for another try.", episode_id)
    return {"cleared": n}
