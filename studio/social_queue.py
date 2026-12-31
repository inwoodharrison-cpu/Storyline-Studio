"""Durable owner-approved social publishing jobs. No automatic write unless
the host opted in and the owner approves the exact video, audience and time.
"""
from __future__ import annotations
import datetime as dt
import json, os, threading
from studio.engine import WorkflowError, timestamp, utc_now

PLATFORMS={"instagram_reels","tiktok","youtube_shorts"}
TERMINAL={"published","sent","failed","cancelled","needs_review"}
LOCK=threading.Lock()
def enabled():return os.getenv("STUDIO_ENABLE_SOCIAL_POSTING")=="1"
def init(store):
    with store.connect(True) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS social_jobs(
          id INTEGER PRIMARY KEY, episode_id INTEGER NOT NULL REFERENCES episodes(id),
          platform TEXT NOT NULL, account_id TEXT NOT NULL, account_label TEXT NOT NULL,
          title TEXT NOT NULL, caption TEXT NOT NULL, "when" TEXT NOT NULL,
          sha256 TEXT NOT NULL, approved_at TEXT NOT NULL, status TEXT NOT NULL,
          remote_id TEXT, external_url TEXT, error TEXT, receipt TEXT, made_for_kids INTEGER, updated_at TEXT NOT NULL,
          UNIQUE(episode_id,platform,account_id))""")
        if "made_for_kids" not in {r[1] for r in c.execute("PRAGMA table_info(social_jobs)")}:
            c.execute("ALTER TABLE social_jobs ADD COLUMN made_for_kids INTEGER")
def checked_path(store, episode):
    if not episode.get("approval") or episode["approval"].get("decision")!="approved":
        raise WorkflowError("Approve the exact finished video first.")
    r=episode.get("render") or {}
    if r.get("metadata",{}).get("quality")!="full":raise WorkflowError("Only an approved full-quality rendered video can be published.")
    p=(store.render_root/r["path"]).resolve()
    if not p.is_relative_to(store.render_root) or not p.is_file() or store._hash(p)!=r.get("sha256"):
        raise WorkflowError("The approved video is missing or has changed.")
    return p,r["sha256"]
def required_credits(episode):
    render=(episode.get("render") or {}).get("metadata",{}).get("renderer",{})
    result=[]
    if render.get("narration")=="pocket_tts_local_cpu":
        result.append("Synthetic narration: Kyutai Pocket TTS English (CC BY 4.0), donated stock voice (CC0). https://huggingface.co/kyutai/pocket-tts-without-voice-cloning")
    if "dex" in render.get("character_ids",[]):
        result.append("Character adapted from Snow Rig (CC) Blender Foundation | studio.blender.org — CC BY 4.0. https://studio.blender.org/characters/snow/v4/")
    return result
def account_list():
    from studio import social_transport
    return social_transport.accounts()
def list_jobs(store):
    init(store)
    with store.connect() as c:
        return [dict(x) for x in c.execute('SELECT id,episode_id,platform,account_id,account_label,title,caption,"when",sha256,status,remote_id,external_url,error,updated_at FROM social_jobs ORDER BY "when",id')]
def queue(store,payload):
    if not enabled():raise WorkflowError("Live publishing is disabled. Configure accounts and enable STUDIO_ENABLE_SOCIAL_POSTING on the host.")
    if payload.get("confirm") is not True:raise WorkflowError("Explicit approval of the exact video, caption, destination and time is required.")
    ident=payload.get("episode_id")
    if type(ident) is not int or ident<=0:raise WorkflowError("Choose a valid approved episode.")
    platform=payload.get("platform");account=payload.get("account_id")
    if platform not in PLATFORMS or not isinstance(account,str) or not account.strip() or len(account)>200:raise WorkflowError("Select an authorized account and platform.")
    made_for_kids=payload.get("made_for_kids")
    if platform=="youtube_shorts" and type(made_for_kids) is not bool:raise WorkflowError("Select the YouTube audience designation.")
    when=timestamp(payload.get("when"))
    if dt.datetime.fromisoformat(when.replace("Z","+00:00"))<dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=10):
        raise WorkflowError("Choose a scheduled time at least ten minutes from now.")
    title=payload.get("title");caption=payload.get("caption")
    if not isinstance(title,str) or not title.strip() or len(title)>95 or not isinstance(caption,str) or len(caption)>1800 or not caption.strip():
        raise WorkflowError("Use a title of 1–95 and caption of 1–1,800 characters.")
    dest=next((x for x in account_list() if x.get("platform")==platform and x.get("account_id")==account and x.get("ready") is True),None)
    if not dest:raise WorkflowError("Account unavailable, not connected, or does not support automatic publishing.")
    init(store)
    with store.connect(True) as c:
        e=store._episode(c,ident);_,sha=checked_path(store,e)
        if any(credit not in caption for credit in required_credits(e)):raise WorkflowError("The approved caption must include the required asset credits.")
        old=c.execute("SELECT id,status FROM social_jobs WHERE episode_id=? AND platform=? AND account_id=?",(ident,platform,account)).fetchone()
        if old and old["status"]!="cancelled":raise WorkflowError("This episode already has a job for this destination. Review the existing receipt; no duplicate created.")
        if old:c.execute("DELETE FROM social_jobs WHERE id=? AND status='cancelled'",(old["id"],))
        jid=c.execute('INSERT INTO social_jobs(episode_id,platform,account_id,account_label,title,caption,"when",sha256,approved_at,status,made_for_kids,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
          (ident,platform,account,str(dest.get("label") or account),title.strip(),caption.strip(),when,sha,utc_now(),"queued",int(made_for_kids) if type(made_for_kids) is bool else None,utc_now())).lastrowid
        store._event(c,"scheduler","social_queued","complete",f"Owner approved {platform} publishing job for {dest.get('label') or account}.",ident,{"job_id":jid})
    return next(x for x in list_jobs(store) if x["id"]==jid)
def cancel(store,ident):
    if type(ident) is not int or ident<=0:raise WorkflowError("Invalid job.")
    init(store)
    with store.connect(True) as c:
        row=c.execute("SELECT * FROM social_jobs WHERE id=?",(ident,)).fetchone()
        if not row:raise WorkflowError("Job not found.")
        if row["status"]!="queued":raise WorkflowError("Only local jobs not yet submitted can be cancelled here. For submitted jobs, inspect the provider.")
        c.execute("UPDATE social_jobs SET status='cancelled',updated_at=? WHERE id=?",(utc_now(),ident))
        store._event(c,"scheduler","social_cancelled","complete","Owner cancelled an unsubmitted local job.",row["episode_id"],{"job_id":ident})
    return {"status":"cancelled","jobs":list_jobs(store)}
def _update(store, job, status, receipt=None,error=None):
    receipt=receipt or {}
    with store.connect(True) as c:
        c.execute("UPDATE social_jobs SET status=?,remote_id=COALESCE(?,remote_id),external_url=COALESCE(?,external_url),receipt=COALESCE(?,receipt),error=?,updated_at=? WHERE id=?",
          (status,receipt.get("remote_id"),receipt.get("external_url"),json.dumps(receipt) if receipt else None,error,utc_now(),job["id"]))
        store._event(c,"publisher","social_"+status,"complete" if status in ("scheduled","published","sent") else "error" if status in ("failed","needs_review") else "running",
            f"{job['platform']} · {status}"+(" · "+error if error else ""),job["episode_id"],{"job_id":job["id"],"remote_id":receipt.get("remote_id")})
def run(store, *, poll=False):
    """One job per pass; submitted jobs never retried blindly. Explicitly scheduled
    future time is retained by the provider; the local host need not stay awake at post time."""
    if not enabled():return {"status":"disabled","jobs":list_jobs(store)}
    from studio import social_transport
    if not LOCK.acquire(blocking=False):return {"status":"busy","jobs":list_jobs(store)}
    try:
        init(store)
        with store.connect(True) as c:
            # An interrupted process in 'submitting' has unknown provider outcome.
            c.execute("UPDATE social_jobs SET status='needs_review',error='Interrupted provider request: reconcile before any retry',updated_at=? WHERE status='submitting'",(utc_now(),))
            row=c.execute('SELECT * FROM social_jobs WHERE status="queued" ORDER BY "when",id LIMIT 1').fetchone()
            job=dict(row) if row else None
            if job:c.execute("UPDATE social_jobs SET status='submitting',updated_at=? WHERE id=?", (utc_now(),job["id"]))
        if job:
            try:
                if dt.datetime.fromisoformat(job["when"].replace("Z","+00:00"))<=dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=6):
                    raise WorkflowError("Scheduled time is too close or past. Review and choose a new time; no late automatic post.")
                p,sha=checked_path(store,store.get_episode(job["episode_id"]))
                if sha!=job["sha256"]:raise WorkflowError("Approved render hash no longer matches.")
                if job["platform"]=="youtube_shorts":job["made_for_kids"]=bool(job["made_for_kids"])
                else:job.pop("made_for_kids",None)
                receipt=social_transport.submit(p,job)
                remote=receipt.get("remote_id")
                if not remote:raise ValueError("Provider returned no ID.")
                status=receipt.get("status")
                if status=="submitted_needs_review":status="needs_review"
                if status not in ("scheduled","accepted","processing","published","sent","submitted","private_uploaded","failed","needs_review"):status="needs_review"
                _update(store,job,status,receipt,error=None if status!="needs_review" else "Unrecognized provider status; reconcile.")
            except Exception as exc:
                # Do not expose provider bodies or secret-containing URLs.
                ambiguous=getattr(exc,"ambiguous",True)
                error=str(exc)[:220] if isinstance(exc,WorkflowError) else ("Provider outcome uncertain; reconcile before retry." if ambiguous else "Provider rejected the request; check connection and account eligibility.")
                _update(store,job,"needs_review" if ambiguous else "failed",error=error)
        elif poll:
            # Reconcile at most one post per user-trigger or periodic run.
            with store.connect() as c:
                row=c.execute('SELECT * FROM social_jobs WHERE status IN ("scheduled","accepted","processing","submitted","private_uploaded") AND "when"<=? ORDER BY updated_at,id LIMIT 1',(utc_now(),)).fetchone()
            if row:
                job=dict(row)
                try:
                    prior=json.loads(job["receipt"]);
                    if job["platform"]=="youtube_shorts":job["made_for_kids"]=bool(job["made_for_kids"])
                    else:job.pop("made_for_kids",None)
                    receipt=social_transport.check(job,prior)
                    status=receipt.get("status")
                    if receipt.get("remote_id")!=job["remote_id"]:raise ValueError("Mismatched receipt ID")
                    if status=="submitted_needs_review":status="needs_review"
                    if status in ("scheduled","accepted","processing","published","sent","failed","needs_review","submitted","private_uploaded"):
                        _update(store,job,status,receipt)
                except Exception:
                    # Read-only failure is safe to revisit after delay.
                    with store.connect(True) as c:c.execute("UPDATE social_jobs SET error='Could not reconcile provider status yet.',updated_at=? WHERE id=?",(utc_now(),job["id"]))
        return {"status":"checked","jobs":list_jobs(store)}
    finally:LOCK.release()
