"""Pure game-floor read model. All XP/achievement evidence comes from the Store.

No writes, awards, provider calls, scheduling, or publishing. A game rank is a
display convention (100 earned workflow XP per level), not an audience score.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re
from urllib.parse import urlparse

from studio.game_progress import state_for_game

LEVEL_XP = 100
RANK_TITLES = ((1,"Starter"),(3,"Maker"),(5,"Producer"),(10,"Director"),(20,"Studio Chief"),(50,"Studio Legend"))


def _number(value):
    return value if type(value) is int and value >= 0 else 0


def _rows(value):
    return [r for r in value if isinstance(r,dict)] if isinstance(value,list) else []


def _dict(value):
    return value if isinstance(value,dict) else {}


def _level(xp):
    points=_number(xp)
    level=points//LEVEL_XP+1
    return {"xp":points,"level":level,"level_xp":points%LEVEL_XP,
            "next_level_xp":LEVEL_XP-points%LEVEL_XP,"progress_pct":points%LEVEL_XP,
            "title":next(title for threshold,title in reversed(RANK_TITLES) if level>=threshold)}


def _progress(row):
    target=max(1,_number(row.get("target")))
    raw=_number(row.get("progress"))
    p=min(raw,target)
    return {k:row[k] for k in ("id","label","section") if k in row} | {
        "progress":p,"observed_count":raw,"target":target,
        "complete":p==target,"percent":round(100*p/target,1),
        "status":"complete" if p==target else "pending",
    }


def _known_published(j):
    u=j.get("external_url")
    try: url=urlparse(u) if isinstance(u,str) else None
    except ValueError: return False
    hosts={"youtube_shorts":{"www.youtube.com","youtube.com","youtu.be"},
           "instagram_reels":{"www.instagram.com","instagram.com"},"tiktok":{"www.tiktok.com","tiktok.com"}}
    return (j.get("platform") in hosts and
            j.get("status")=="published" and isinstance(j.get("remote_id"),str) and bool(j["remote_id"].strip()) and
            url is not None and url.scheme=="https" and url.hostname in hosts[j["platform"]] and
            not url.username and not url.password and bool(url.path.strip("/")))


def _full_artifact(e):
    r=_dict(e.get("render"))
    return (_dict(r.get("metadata")).get("quality")=="full" and
            isinstance(r.get("sha256"),str) and bool(re.fullmatch(r"[0-9a-f]{64}",r["sha256"])) and
            _number(r.get("bytes"))>0 and _number(_dict(r.get("video_probe")).get("width"))==1080 and
            _number(_dict(r.get("video_probe")).get("height"))==1920)


def _when(value):
    if not isinstance(value,str):return None
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except ValueError:return None


def _audience(state,receipts,now):
    """Only explicit adapter-authenticated eligible owned-post receipts qualify.

    Current Store has no such adapter. Do not pass manual metrics, public
    YouTube Data API counters, or player estimates into receipts. Provider
    policy must permit the specific achievement use; YouTube is excluded
    until reviewed. Correction/duplicate timestamps use the lower count.
    """
    published={(j["platform"],j["remote_id"]) for j in _rows(state.get("social_jobs")) if _known_published(j)}
    latest={}
    for r in _rows(receipts):
        key=(r.get("platform"),r.get("external_post_id"))
        if (r.get("platform") not in ("instagram_reels","tiktok") or not isinstance(key[1],str) or key not in published or
            r.get("verified") is not True or r.get("provenance")!="authorized_owner_analytics" or
            r.get("achievement_use_permitted") is not True or r.get("metric")!="views" or
            type(r.get("views")) is not int or r["views"]<0):
            continue
        observed=_when(r.get("observed_at"))
        if observed is None or observed>now:continue
        old=latest.get(key)
        if old is None or observed>old[0] or (observed==old[0] and r["views"]<old[1]):
            latest[key]=(observed,r["views"])
    highest=max((v[1] for v in latest.values()),default=None)
    milestones=[]
    for threshold in (10000,50000):
        p=min(highest or 0,threshold)
        milestones.append({"id":f"views_{threshold}","label":f"{threshold//1000}K verified views",
                           "unlocked":highest is not None and highest>=threshold,
                           "progress":p if highest is not None else None,"target":threshold,
                           "percent":round(100*p/threshold,1) if highest is not None else None,
                           "status":"locked" if highest is None else ("unlocked" if highest>=threshold else "in_progress"),
                           "section":"analytics"})
    pending={ (r.get("platform"),r.get("external_post_id"),r.get("threshold")) for r in _rows(state.get("milestones"))
             if r.get("active") and r.get("verified") is not True and
             isinstance(r.get("platform"),str) and isinstance(r.get("external_post_id"),str) and type(r.get("threshold")) is int}
    return {"available":bool(latest),"verified_posts":len(latest),"highest_verified_views":highest,
            "milestones":milestones,"pending_manual_count":len(pending),
            "scope":"Best eligible single owned post, not total views or unique reach. Manual records and public API counters do not unlock awards."}


def _episode_objective(e,render_jobs,jobs):
    ident=e.get("id")
    if not e.get("research"): step=("research","Collect reference evidence","research")
    elif not e.get("script"): step=("script","Write the original script","writer")
    elif not e.get("storyboard"): step=("storyboard","Finish the storyboard","storyboard")
    elif not _dict(e.get("review")).get("passed"):step=("review","Resolve structural review","reviewer")
    elif _dict(e.get("approval")).get("decision")=="rejected":return {"id":ident,"status":"rejected","next_action":"Revise this rejected episode","worker":"owner"}
    elif not _full_artifact(e):step=("render","Render and register full-quality video","renderer")
    elif _dict(e.get("approval")).get("decision")!="approved":step=("approval","Review and approve the rendered video","owner")
    else:
        related=[j for j in jobs if j.get("episode_id")==ident]
        if any(_known_published(j) for j in related):step=("published","Review eligible verified analytics","analytics")
        elif any(j.get("status") in ("queued","scheduled","submitting","sent") for j in related):
            step=("publish","Wait for verified provider publication","publisher")
        elif any(j.get("status") in ("failed","needs_review") for j in related):
            step=("reconcile","Reconcile the provider receipt","publisher")
        else:step=("schedule","Approve a provider schedule","scheduler")
    status="ready"
    job=_dict(render_jobs.get(str(ident)))
    if step[0]=="render" and job.get("status")=="running":status="working"
    elif step[0] in ("publish","published"):status="awaiting_evidence"
    return {"id":ident,"stage":step[0],"status":status,"next_action":step[1],"worker":step[2]}


def progression(state, *, game=None, eligible_audience_receipts=(), now=None):
    """Safely expose this module's output in the floor-state response.

    Optional game is the existing state_for_game(s) snapshot. Optional eligible
    audience receipts must be from an audited authorized adapter, never HTTP
    user payloads. No adapter is configured in current Storyline builds.
    """
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:raise ValueError("Use timezone-aware now")
    state=_dict(state)
    if game is None:
        # Legacy game function annotates workers; make detached shallow copies.
        base=dict(state,agents=[dict(a) for a in _rows(state.get("agents"))])
        game=state_for_game(base,now=now)
    game=_dict(game)
    episodes=_rows(state.get("episodes"))
    jobs=_rows(state.get("social_jobs"))
    workers=[]
    unique={}
    for a in _rows(state.get("agents")):
        name=a.get("name")
        if isinstance(name,str) and name and name not in unique:unique[name]=a
    ordered=sorted(unique.values(),key=lambda a:(-_number(a.get("xp")),a["name"]))
    prior=None
    for i,a in enumerate(ordered):
        xp=_number(a.get("xp"))
        rank=workers[-1]["rank"] if prior==xp else i+1
        prior=xp
        workers.append({"name":a["name"],"label":a.get("label",a["name"]),"rank":rank,**_level(xp),
                        "percent":xp%LEVEL_XP,"workflow_xp":_number(a.get("workflow_xp")),
                        "milestone_xp":_number(a.get("milestone_xp")),
                        "status":"working" if a.get("is_working") is True else "idle",
                        "last_status":a.get("last_status"),"last_action":a.get("last_action"),
                        "is_working":a.get("is_working") is True})
    campaign=[_progress(q) for q in _rows(game.get("campaign"))]
    # Strengthen old game's quality claim with actual registered artifact evidence.
    full=sum(_full_artifact(e) for e in episodes)
    approved=sum(_full_artifact(e) and _dict(e.get("approval")).get("decision")=="approved" for e in episodes)
    verified_posts=len({(j["platform"],j["remote_id"]) for j in jobs if _known_published(j)})
    confirmed_schedules=len({(j["platform"],j["remote_id"]) for j in jobs if
                             j.get("platform") in ("youtube_shorts","instagram_reels","tiktok") and
                             isinstance(j.get("remote_id"),str) and bool(j["remote_id"].strip()) and
                             (j.get("status")=="scheduled" or _known_published(j))})
    for i,q in enumerate(campaign):
        counts={"first_cut":full,"first_review":approved,"first_schedule":confirmed_schedules,"first_publish":verified_posts}
        if q.get("id") in counts:campaign[i]=_progress(dict(q,progress=counts[q["id"]]))
    first_pending=next((i for i,q in enumerate(campaign) if not q["complete"]),None)
    for i,q in enumerate(campaign):
        if not q["complete"]:q["status"]="active" if i==first_pending else "locked"
    audience=_audience(state,list(eligible_audience_receipts),now)
    achievements=[{**q,"unlocked":q["complete"]} for q in campaign]+audience["milestones"]
    selected=next((e for e in episodes if type(e.get("id")) is int and _dict(e.get("approval")).get("decision")!="rejected"),None)
    selected_model=_episode_objective(selected,_dict(state.get("render_jobs")),jobs) if selected else None
    return {"studio":_level(_dict(state.get("xp")).get("total")),
            "campaign":campaign,
            "next_objective":campaign[first_pending] if first_pending is not None else None,
            "daily":[_progress(q) for q in _rows(game.get("daily"))],
            "workers":workers,"achievements":achievements,"audience":audience,
            "selected_episode":selected_model,
            "scope":"Persisted workflow XP and evidence only. Worker ranks compare work XP, not virality. One level per 100 XP. No new XP or actions are created."}
