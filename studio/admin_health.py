"""Owner-only read model for the Storyline operations console.

The HTTP route must positively authenticate the owner before invoking
`build_admin_health`. No credentials, paths, raw provider responses, captions,
URLs or user private source notes are exposed. It never starts a job, checks
external account APIs, posts content, mutates SQLite or awards XP.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import os
import re
import shutil

from studio.engine import AGENTS
from studio.game_progression import _known_published

ROOT=Path(__file__).resolve().parents[1]

# Roles are deliberately factual: "available" means an existing local code
# path, not that a worker is always running or that model output is creative.
ROLE_SCOPE={
 "character_designer":"Validates native reference/asset packages and pins approved character versions; no fake generated asset claim.",
 "research":"Retained source observations and optional authorised YouTube metadata; no live social scraping.",
 "writer":"Original local templates and optional loopback Ollama; no paid LLM dependency.",
 "storyboard":"Typed scene plan, editor and render handoff; not arbitrary text-to-video.",
 "reviewer":"Structural and technical advisory checks; owner must review actual creative quality.",
 "renderer":"Local Blender, FFmpeg, selected configured narration and resumable frame checkpoints.",
 "scheduler":"Durable local dry-run schedule and opt-in daily planning.",
 "publisher":"Protected provider-approved release queue; review, owner approval and provider receipt required.",
 "analytics":"Manual evidence only; no authenticated audience metrics adapter in this build.",
}

def _safe_token(value, fallback=None):
    return value if isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9_ -]{1,80}",value) else fallback

def _integer(value):
    return value if type(value) is int and value>=0 else None

def _stamp(value):
    if not isinstance(value,str):return None
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
        return parsed.isoformat() if parsed.tzinfo is not None else None
    except ValueError:return None

def _rows(value):
    return [row for row in value if isinstance(row,dict)] if isinstance(value,list) else []

def _optional_status(check,key="configured"):
    try:
        return check().get(key) is True
    except (ImportError, OSError, RuntimeError, ValueError, TypeError, AttributeError):
        return False

def _optional_tools():
    # Presence isn't proof of model inference or a successful render.
    from studio import pocket_voice,kokoro_voice,whisperx_words,openmontage_local
    from studio import motion_qa
    is_windows=os.name=="nt"
    venv_python=lambda name: ROOT/name/("Scripts/python.exe" if is_windows else "bin/python")
    programs={name:bool(shutil.which(name)) for name in ("blender","ffmpeg","ffprobe","node")}
    tools=[]
    def add(ident,label,status,detail):
        tools.append({"id":ident,"label":label,"status":status,"detail":detail})
    for ident,label in (("blender","Blender"),("ffmpeg","FFmpeg"),("ffprobe","FFprobe")):
        add(ident,label,"detected" if programs[ident] else "unavailable",
            "Executable detected; actual operation checked on use." if programs[ident] else "Executable not found on the local host PATH.")
    for ident,label,check in (("pocket","Pocket TTS",pocket_voice.status),
                              ("kokoro","Kokoro",kokoro_voice.status),
                              ("whisperx","WhisperX",whisperx_words.status)):
        ready=_optional_status(check)
        add(ident,label,"configured" if ready else "setup_required",
            "Pinned local assets/dependencies passed readiness check; operation checked on use." if ready else "Local optional model or environment missing or not verified.")
    audio=venv_python(".audio-analysis-venv").is_file()
    add("librosa","Librosa audio analysis","detected" if audio else "setup_required",
        "Isolated environment detected; library and audio checked on use." if audio else "Optional isolated analysis environment not present.")
    for ident,label,path in (("cinetic","Cinetic Studio",motion_qa.CINETIC),("motionmaxxing","Motionmaxxing",motion_qa.MOTIONMAXXING),
                             ("reanimate","Reanimate",motion_qa.REANIMATE/"compare.ts")):
        ready=path.is_file() and programs["ffmpeg"] and programs["ffprobe"] and (ident!="reanimate" or programs["node"])
        add(ident,label,"detected" if ready else "setup_required",
            "Local tool source and executable prerequisites detected; media check only on approved local footage." if ready else "Local tool source or executable prerequisite missing.")
    om=_optional_status(openmontage_local.status,"available")
    add("openmontage","OpenMontage","configured" if om else "setup_required",
        "Pinned isolated local adapter prerequisites verified." if om else "Optional upstream checkout/environment absent or does not meet the pin.")
    blendy=(ROOT/"vendor/blendy/mcp_server.py").is_file() and venv_python("vendor/blendy/.venv").is_file() and programs["blender"]
    add("blendy","Blendy","detected" if blendy else "setup_required",
        "Local bridge files detected; connection is not tested by this read-only view." if blendy else "Local optional Blender bridge setup absent.")
    return tools,programs

def _provider_status():
    flags=lambda *names:all(bool(os.getenv(name)) for name in names)
    enabled=os.getenv("STUDIO_ENABLE_SOCIAL_POSTING")=="1"
    yt=flags("STUDIO_YOUTUBE_CLIENT_ID","STUDIO_YOUTUBE_CLIENT_SECRET","STUDIO_YOUTUBE_REFRESH_TOKEN")
    buffer=flags("STUDIO_BUFFER_API_KEY","STUDIO_BUFFER_ORGANIZATION_ID")
    return [
      {"id":"youtube_shorts","label":"YouTube Shorts","status":"configured_unverified" if yt and enabled else "locked",
       "detail":"Official OAuth upload path. Credential presence is not eligibility or a verified connection; no outbound check."},
      {"id":"instagram_reels","label":"Instagram Reels","status":"configured_unverified" if buffer and enabled else "locked",
       "detail":"Existing authorised Buffer integration; direct Meta publishing adapter not implemented."},
      {"id":"tiktok","label":"TikTok","status":"configured_unverified" if buffer and enabled else "locked",
       "detail":"Existing authorised Buffer integration; direct TikTok publishing adapter not implemented."},
      {"id":"audience","label":"Audience analytics","status":"unavailable",
       "detail":"No authenticated audience adapter. Manual receipts never unlock verified audience XP."},
      {"id":"research_api","label":"YouTube metadata research","status":"configured_unverified" if flags("YOUTUBE_API_KEY") else "setup_required",
       "detail":"Optional official metadata key, only checked on explicit research action."},
      {"id":"local_model","label":"Loopback writing / vision","status":"configured_unverified" if flags("STUDIO_OLLAMA_URL","STUDIO_OLLAMA_MODEL") else "template_only",
       "detail":"Optional local model; provider has not been contacted. Built-in original story templates remain available."},
      {"id":"elevenlabs","label":"ElevenLabs","status":"configured_unverified" if flags("ELEVENLABS_API_KEY","ELEVENLABS_VOICE_ID") and os.getenv("STUDIO_ELEVENLABS_AUTHORIZED")=="1" else "disabled",
       "detail":"Explicit owner opt-in only. Credit balance and synthesis are not contacted or inferred."},
    ]

def _read_db(store):
    """Exact counts and local queue rows; query_only defends against side effects."""
    with store.connect() as c:
        c.execute("PRAGMA query_only=ON")
        c.execute("BEGIN")
        tables={row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        count=lambda table:c.execute("SELECT COUNT(*) FROM "+table).fetchone()[0]
        counts={"episodes":count("episodes"),"source_receipts":count("sources"),
                "distinct_references":c.execute("SELECT COUNT(DISTINCT url) FROM sources").fetchone()[0],
                "events":count("events"),"manual_metric_receipts":count("metrics")}
        grouped={row[0]:row[1] for row in c.execute("SELECT status, COUNT(*) FROM episodes GROUP BY status")}
        status_counts={_safe_token(k,"other"):v for k,v in grouped.items()}
        notices=[dict(r) for r in c.execute("SELECT id,episode_id,agent,action,status,created_at,xp FROM events ORDER BY id DESC LIMIT 20")]
        event_counts={row[0]:int(row[1]) for row in c.execute("SELECT agent,COUNT(*) FROM events GROUP BY agent")}
        failures={row[0]:int(row[1]) for row in c.execute("SELECT agent,COUNT(*) FROM events WHERE status IN ('error','blocked') GROUP BY agent")}
        # Read only the fields required to verify and describe status, never
        # account details, captions, raw receipts or error payloads.
        social=[dict(r) for r in c.execute("SELECT episode_id,platform,status,remote_id,external_url,updated_at FROM social_jobs ORDER BY id DESC")] if "social_jobs" in tables else []
        verified_count=len({(r["platform"],r["remote_id"]) for r in social if _known_published(r)})
        autopilot=None
        if "studio_autopilot" in tables:
            r=c.execute("SELECT enabled,hour,minute,render_preview FROM studio_autopilot WHERE id=1").fetchone()
            if r:autopilot={"enabled":bool(r[0]),"hour":r[1],"minute":r[2],"render_preview":bool(r[3])}
        daily=None
        if "studio_daily_runs" in tables:
            r=c.execute("SELECT day,status,episode_id,updated_at FROM studio_daily_runs ORDER BY day DESC LIMIT 1").fetchone()
            if r:daily={"day":r[0],"status":_safe_token(r[1],"unknown"),"episode_id":r[2],"updated_at":_stamp(r[3])}
        return counts,status_counts,notices,event_counts,failures,social,verified_count,autopilot,daily

def build_admin_health(store,*,authenticated,workflow=None,scheduler_running=False):
    """Owner-only sanitized JSON response with factual locally observed data.

    `authenticated=True` means an already successful HTTP owner-auth check;
    never pass a client-supplied boolean. A local unauthenticated demo cannot
    use this module. `workflow` may be server._workflow_state(floor_only=True)
    to include actual current renderer frame observations.
    """
    if authenticated is not True:
        raise PermissionError("Owner authentication required.")
    raw=workflow if isinstance(workflow,dict) else store.state()
    counts,episode_states,notices,event_counts,failures,social,verified,autopilot,daily=_read_db(store)
    durable=store.render_job_state()
    for k,v in (raw.get("render_jobs") or {}).items():
        if isinstance(v,dict):durable[str(k)]={**durable.get(str(k),{}),**v}
    render_jobs=[]
    for ident,job in durable.items():
        if not str(ident).isdigit() or int(ident)<=0 or not isinstance(job,dict):continue
        render_jobs.append({"episode_id":int(ident),"status":_safe_token(job.get("status"),"unknown"),
          "quality":_safe_token(job.get("quality")),"voice_provider":_safe_token(job.get("voice_provider")),
          "started_at":_stamp(job.get("started_at")),"updated_at":_stamp(job.get("updated_at")),
          "frames_rendered":_integer(job.get("frames_rendered")),"frames_total":_integer(job.get("frames_total"))})
    render_jobs.sort(key=lambda j:j["updated_at"] or j["started_at"] or "",reverse=True)
    public_jobs=[{"episode_id":r["episode_id"],"platform":_safe_token(r["platform"],"unknown"),
                  "status":_safe_token(r["status"],"unknown"),"verified_published":_known_published(r),
                  "updated_at":_stamp(r["updated_at"])} for r in social]
    tools,programs=_optional_tools()
    providers=_provider_status()
    by_name={w.get("name"):w for w in _rows(raw.get("agents"))}
    workers=[]
    for ident,(label,_) in AGENTS.items():
        w=by_name.get(ident,{})
        active=[]
        for j in _rows(w.get("active_jobs")):
            active.append({"episode_id":_integer(j.get("episode_id")),"action":_safe_token(j.get("action"),"unknown"),
                       "started_at":_stamp(j.get("started_at")),"platform":_safe_token(j.get("platform")),
                       "frames_rendered":_integer(j.get("frames_rendered")),"frames_total":_integer(j.get("frames_total"))})
        # Standalone calls may not use server's full live projection.
        if ident=="renderer" and not any(j.get("action")=="render" for j in active):
            active.extend({"episode_id":j["episode_id"],"action":"render","started_at":j["started_at"],
                           "frames_rendered":j["frames_rendered"],"frames_total":j["frames_total"]} for j in render_jobs if j["status"]=="running")
        if ident=="publisher" and not any(j.get("action")=="provider_submission" for j in active):
            active.extend({"episode_id":j["episode_id"],"action":"provider_submission","platform":j["platform"]} for j in public_jobs if j["status"]=="submitting")
        availability="available"
        if ident=="renderer":
            if not all(programs[x] for x in ("blender","ffmpeg","ffprobe")):availability="setup_required"
            elif not any(t["id"] in ("pocket","kokoro") and t["status"]=="configured" for t in tools):availability="local_voice_setup_required"
        if ident=="publisher":availability="configured_unverified" if any(r["status"]=="configured_unverified" for r in providers[:3]) else "locked"
        if ident=="analytics":availability="manual_only"
        workers.append({"id":ident,"name":ident,"label":label,"availability":availability,"scope":ROLE_SCOPE.get(ident,"Local role registered; inspect its actual workflow receipts."),
          "status":"working" if active else "idle","active_jobs":active,"xp":_integer(w.get("workflow_xp")) or 0,
          "recorded_events":event_counts.get(ident,0),"error_or_blocked_events":failures.get(ident,0),
          "last_action":_safe_token(w.get("last_action")),"last_status":_safe_token(w.get("last_status")),
          "last_at":_stamp(w.get("last_at"))})
    safe_events=[{"id":r["id"],"episode_id":r["episode_id"],"agent":_safe_token(r["agent"],"unknown"),
      "action":_safe_token(r["action"],"unknown"),"status":_safe_token(r["status"],"unknown"),
      "created_at":_stamp(r["created_at"]),"xp":_integer(r["xp"]) or 0} for r in notices]
    counts.update({"active_workers":sum(w["status"]=="working" for w in workers),"verified_publications":verified,
                   "render_attempt_episodes":len(render_jobs),"render_running":sum(j["status"]=="running" for j in render_jobs)})
    # These are current detected availability / historical job facts, not
    # independent assertions that every provider or optional dependency works.
    blockers=[{"id":t["id"],"label":t["label"],"detail":t["detail"]} for t in tools if t["status"] in ("unavailable","setup_required")]
    blockers.extend({"id":p["id"],"label":p["label"],"detail":p["detail"]} for p in providers[:4] if p["status"] in ("locked","unavailable"))
    return {"source":"local_store","generated_at":datetime.now(timezone.utc).isoformat(),"read_only":True,"authenticated":True,
      "health":{"database":"readable","scheduler":"running" if scheduler_running else "manual_only",
                "publishing_opt_in":os.getenv("STUDIO_ENABLE_SOCIAL_POSTING")=="1","network_checks":False},
      "counts":counts,"episode_states":episode_states,"workers":workers,"tools":tools,"providers":providers,"blockers":blockers,
      "jobs":{"render":render_jobs[:100],"publishing":public_jobs[:250],"autopilot":autopilot,"daily":daily},
      "recent_events":safe_events,
      "scope":"Owner-only local diagnostics. Recorded work and local readiness only; no provider probes, secrets, raw payloads, fake metrics or mutations."}
