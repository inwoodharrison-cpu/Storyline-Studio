from __future__ import annotations
import asyncio, gzip, hashlib, hmac, json, math, os, re, secrets, subprocess, threading, time, shutil
from functools import lru_cache
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import time
from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form,WebSocket
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from studio import kit,notes
from fastapi.responses import Response
from studio.engine import Store, WorkflowError
from studio.reference import analyze_local, ffprobe
from studio import autopilot,publishing,social_queue,local_config,character_library,remote_render,production,missions,factory,jarvis,gamefilm
local_config.apply()
from studio.voice import configured as voice_configured, estimate as voice_estimate
from studio.kokoro_voice import status as kokoro_status

def pocket_status():
    try:
        from studio.pocket_voice import status
        return status()
    except (ImportError, OSError):return {"configured":False,"reason":"Install Pocket TTS locally."}

ROOT=Path(__file__).resolve().parent
WEB=ROOT/"web"
FLOOR=WEB/"floor"
GAME=WEB/"game"
DATA=Path(os.getenv("STUDIO_DATA",str(ROOT/"data"))).resolve()
DATA.mkdir(parents=True,exist_ok=True)
SECRET=os.getenv("STUDIO_PASSWORD","")
STORE=Store(DATA/"studio.sqlite3")
autopilot.init(STORE)
social_queue.init(STORE)
character_library.init(STORE)
with STORE.connect(True) as c:c.execute("UPDATE character_builds SET status='interrupted',error='Previous process stopped' WHERE status='running'")
app=FastAPI(title="Storyline Studio",docs_url=None,redoc_url=None)
jobs={}
job_paths={}
from studio import signin
from studio import smacknet
lock=threading.RLock()
remote_queue=remote_render.Queue(STORE,DATA,jobs,lock) if remote_render.enabled() else None

def narration_providers():
    if remote_queue:return [p for p in remote_queue.providers() if p!="world_edge"]
    tools_ready,local_voice=_local_renderer_tools()
    return [p for p,ok in (("pocket",tools_ready and pocket_status().get("configured")),("kokoro",tools_ready and kokoro_status().get("configured")),("local",tools_ready and local_voice)) if ok]
daily_lock=threading.Lock()
scheduler_task=None
push_task=None
from studio import push,runtime_health
push_store=push.PushStore(DATA)
runtime_checks=runtime_health.RuntimeChecks()
FINGERPRINTED=re.compile(r"/game-assets/assets/[A-Za-z0-9_.-]+-[A-Za-z0-9_-]{8}[.][a-z0-9]+")
KEEPS=re.compile(r"/api/(?:episodes/\d+/(?:poster[.]jpg|clip[.]mp4)|reference/[a-z-]+[.]jpg)")
# The logo files, and nothing else, load before sign-in: phones fetch an app icon without the password.
BRAND={"/"+n for n in ("icon-48.png","icon-192.png","icon-512.png","icon-maskable-512.png","apple-touch-icon.png","favicon.ico","manifest.webmanifest","storyline-push.js")}
# Live publishing requires explicit opt-in, approved artifacts and authenticated accounts.
@app.middleware("http")
async def security(request:Request,call_next):
    # Host health checks carry no credentials; /health exposes only version and posting state.
    remember=False
    if SECRET and request.url.path=="/sign-in":return await signin.answer(request,SECRET)
    # An invite link opens Smack Ops and nothing else.
    if SECRET and request.method=="GET" and request.url.path.startswith("/smackops/join/"):
        if not smacknet.invited(request.url.path.rsplit("/",1)[-1],SECRET):return Response("That invite has ended. Ask for a new one.",status_code=403)
        response=Response(status_code=303,headers={"Location":"/smackops","Cache-Control":"no-store"})
        response.set_cookie(smacknet.GUEST,smacknet.token(SECRET),max_age=smacknet.MONTH,httponly=True,samesite="lax",secure="https" in (request.url.scheme,request.headers.get("x-forwarded-proto","")),path="/")
        return response
    guest=bool(SECRET) and smacknet.invited(request.cookies.get(smacknet.GUEST,""),SECRET) and smacknet.open_to_guests(request.url.path,request.method) and not signin.known(request,SECRET)
    if SECRET and not guest and not (request.url.path in {"/health",*BRAND,signin.FONT} and request.method in ("GET","HEAD")):
        remembered=signin.known(request,SECRET)
        if not remembered and not signin.basic(request,SECRET):
            if request.method=="GET" and "text/html" in request.headers.get("accept",""):return signin.page(request.url.path)
            return JSONResponse({"error":"Sign in to your studio."},status_code=401)
        # Anyone already signed in the old way is remembered, so they are not asked again.
        remember=not remembered and "text/html" in request.headers.get("accept","")
    if request.method not in ("GET","HEAD","OPTIONS"):
        origin=request.headers.get("origin")
        if origin and origin!=str(request.base_url).rstrip("/"):
            return JSONResponse({"error":"Cross-origin writes disabled."},status_code=403)
        # Enforce size before JSON decoding; multipart uploads have independent limits.
        try:cl=int(request.headers.get("content-length","0"))
        except ValueError:return JSONResponse({"error":"Invalid length"},status_code=400)
        limit=gamefilm.MAX_TAKE if request.url.path.startswith(("/api/studio/take/","/api/studio/frames/")) else remote_render.MAX_VIDEO+1024*1024 if remote_queue and remote_render.RESULT_PATH.fullmatch(request.url.path) else 52*1024*1024 if request.url.path=="/api/reference-file" else 250000
        if cl>limit:
            return JSONResponse({"error":"Request too large"},status_code=413)
    response=await call_next(request)
    # Built files carry a fingerprint in their name, so a phone or PC can keep them and open instantly next time.
    response.headers["Cache-Control"]="private, max-age=31536000, immutable" if response.status_code==200 and FINGERPRINTED.fullmatch(request.url.path) else response.headers.get("Cache-Control") if response.status_code==200 and "Cache-Control" in response.headers and KEEPS.fullmatch(request.url.path) else "no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["X-Frame-Options"]="DENY"
    if remember:signin.remember(response,request,SECRET)
    return response

@app.exception_handler(WorkflowError)
async def workflow_error(request,exc):return JSONResponse({"error":str(exc)},status_code=400)

@app.exception_handler(ValueError)
async def value_error(request,exc):return JSONResponse({"error":str(exc)},status_code=400)

app.mount("/static",StaticFiles(directory=WEB),name="static")
@app.get("/")
def home():
    # The studio is the site. The old plain page only shows where the studio has not been built.
    if (GAME/"index.html").is_file():return Response(status_code=307,headers={"Location":"/game"})
    return HTMLResponse((WEB/"index.html").read_text(),headers={"Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"})

# The optional built React floor is served only inside the same local, authenticated app.
# It never grants new permissions or publishes automatically. Vite base: /floor-assets/.
FLOOR_CSP="default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; media-src 'self' blob: data:; connect-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
FLOOR_ASSET_TYPES={".wav":"audio/wav",".ogg":"audio/ogg",".js":"text/javascript",".css":"text/css",".svg":"image/svg+xml",".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp",".woff2":"font/woff2",".ttf":"font/ttf",".ico":"image/x-icon",".glb":"model/gltf-binary",".hdr":"application/octet-stream",".gltf":"model/gltf+json",".bin":"application/octet-stream"}

@app.get("/floor")
def floor():
    root=FLOOR.resolve();index=(root/"index.html").resolve()
    if not index.is_relative_to(root) or not index.is_file():
        return HTMLResponse("Studio floor is not built yet. Return to the existing local studio at <a href='/'>/</a>.",status_code=503,headers={"Content-Security-Policy":FLOOR_CSP})
    return FileResponse(index,media_type="text/html",headers={"Content-Security-Policy":FLOOR_CSP})

@app.get("/floor-assets/{asset_path:path}")
def floor_asset(asset_path:str):
    # Only compiled, static Vite assets. Never expose the data folder or source/config files.
    if not re.fullmatch(r"assets/[A-Za-z0-9_.-]+",asset_path):raise HTTPException(404,"Asset unavailable.")
    root=(FLOOR/"assets").resolve();path=(FLOOR/asset_path).resolve()
    content_type=FLOOR_ASSET_TYPES.get(path.suffix.lower())
    if not content_type or not path.is_relative_to(root) or not path.is_file():raise HTTPException(404,"Asset unavailable.")
    return FileResponse(path,media_type=content_type,headers={"Content-Security-Policy":FLOOR_CSP})

@app.get("/{name}.png")
def brand_picture(name:str):
    path=ROOT/"assets"/"brand"/f"{name}.png"
    if not re.fullmatch(r"[a-z0-9-]+",name) or not path.is_file():raise HTTPException(404,"No such picture.")
    return FileResponse(path,media_type="image/png")

@app.get("/favicon.ico")
def favicon():return FileResponse(ROOT/"assets"/"brand"/"favicon.ico",media_type="image/x-icon")

@app.get("/manifest.webmanifest")
def manifest():
    icon=lambda n,s,**k:{"src":"/"+n+".png","sizes":f"{s}x{s}","type":"image/png",**k}
    return JSONResponse({"id":"/game","name":"Storyline","short_name":"Storyline","description":"Your AI video studio","start_url":"/game","scope":"/","display":"standalone","background_color":"#2a0d78","theme_color":"#2a0d78",
        "icons":[icon("icon-192",192),icon("icon-512",512),icon("icon-maskable-512",512,purpose="maskable")]},media_type="application/manifest+json")

@app.get("/storyline-push.js")
def push_service_worker():
    return FileResponse(WEB/"storyline-push.js",media_type="application/javascript",headers={"Cache-Control":"no-store","Service-Worker-Allowed":"/game"})

def _push_owner():
    if not SECRET:raise HTTPException(403,"Configure the studio owner password to use phone notifications.")
    if not push.available():raise HTTPException(503,"Phone notifications are not available on this server.")

@app.get("/api/push/key")
def push_key():
    _push_owner()
    return {"public_key":push_store.public_key()}

@app.post("/api/push/status")
def push_status(payload:dict):
    _push_owner();return push_store.status(payload.get("endpoint"))

@app.post("/api/push/subscribe")
def push_subscribe(payload:dict):
    _push_owner()
    with STORE.connect() as c:cursor=c.execute("SELECT COALESCE(MAX(id),0) FROM events").fetchone()[0]
    return push_store.subscribe(payload,cursor)

@app.post("/api/push/unsubscribe")
def push_unsubscribe(payload:dict):
    _push_owner();return push_store.unsubscribe(payload.get("endpoint"))

@app.post("/api/push/test")
def push_test(payload:dict):
    _push_owner();return push_store.test(payload.get("endpoint"))


@app.get("/game")
def studio_game():
    root=GAME.resolve();index=(root/"index.html").resolve()
    if not index.is_relative_to(root) or not index.is_file():
        return HTMLResponse("Studio game is not built yet. Open the existing studio at <a href='/'>/</a>.",status_code=503,headers={"Content-Security-Policy":FLOOR_CSP})
    return FileResponse(index,media_type="text/html",headers={"Content-Security-Policy":FLOOR_CSP})

# Smack Ops 2 is its own game with its own address, built from the same files.
@app.get("/smackops")
def smack_ops():
    # The same files, under its own name: its own tab title, boot screen and Home Screen app.
    index=GAME/"index.html"
    if not index.is_file():return studio_game()
    html=index.read_text(encoding="utf-8").replace("/manifest.webmanifest","/smackops.webmanifest").replace("Storyline","Smack Ops 2").replace('content="#2a0d78"','content="#05070c"')
    # The first frame is already the game's loading screen, the same markup as loadCover.js.
    boot=('<div id="root"><div class="lc" style="position:fixed"><div class="so-back"></div><img class="so-logo" src="/game-assets/real/ui/smackops.svg" alt="Smack Ops 2">'
          '<div class="so-foot"><p class="lc-line">Loading</p><div class="lc-bar"><u></u></div></div></div></div></body>')
    html=re.sub(r'<div id="root">.*</div></body>',lambda m:boot,html,flags=re.S).replace("<body>",'<body class="smackops">')
    # Nothing of the studio is fetched ahead for the game.
    html=re.sub(r'<link rel="preload" as="fetch"[^>]*/>',"",html).replace('href="/icon-48.png"','href="/game-assets/real/ui/smack-192.png"').replace('href="/apple-touch-icon.png"','href="/game-assets/real/ui/smack-192.png"')
    return HTMLResponse(html,headers={"Content-Security-Policy":FLOOR_CSP})

@app.websocket("/ws/smack")
async def smack_live(ws:WebSocket):
    await smacknet.serve(ws,SECRET)

# Only someone signed in to the studio can fetch the link: guests are turned away by the check above.
@app.get("/api/smack/invite")
def smack_invite():
    return JSONResponse({"path":"/smackops/join/"+smacknet.token(SECRET) if SECRET else "/smackops"},headers={"Cache-Control":"no-store"})

@app.get("/smackops.webmanifest")
def smack_manifest():
    icon=lambda n,s,**k:{"src":f"/game-assets/real/ui/smack-{s}.png","sizes":f"{s}x{s}","type":"image/png",**k}
    return JSONResponse({"name":"Smack Ops 2","short_name":"Smack Ops 2","start_url":"/smackops","scope":"/","display":"fullscreen","orientation":"landscape","background_color":"#0b0b0a","theme_color":"#0b0b0a",
        "icons":[icon("icon-192",192),icon("icon-512",512)]},media_type="application/manifest+json")

@app.get("/game-assets/{asset_path:path}")
def game_asset(asset_path:str,request:Request):
    if not re.fullmatch(r"assets/[A-Za-z0-9_.-]+|real/(?:[A-Za-z0-9_-]+/){1,3}[A-Za-z0-9_-]+\.[a-z]+",asset_path):raise HTTPException(404,"Asset unavailable.")
    root=(GAME/asset_path.split("/")[0]).resolve();path=(GAME/asset_path).resolve()
    content_type=FLOOR_ASSET_TYPES.get(path.suffix.lower())
    if not content_type or not path.is_relative_to(root) or not path.is_file():raise HTTPException(404,"Asset unavailable.")
    if path.suffix.lower() in (".glb",".js",".css") and "gzip" in request.headers.get("accept-encoding",""):
        return Response(_squeezed(str(path),path.stat().st_mtime_ns),media_type=content_type,headers={"Content-Security-Policy":FLOOR_CSP,"Content-Encoding":"gzip","Vary":"Accept-Encoding"})
    return FileResponse(path,media_type=content_type,headers={"Content-Security-Policy":FLOOR_CSP})

@lru_cache(maxsize=600)
def _squeezed(path,_changed):
    """Built files, packed once and kept: the 3D models travel at under half their size."""
    return gzip.compress(Path(path).read_bytes(),6)

@app.get("/health")
def health():return {"ok":True,"version":"0.8.0","world_story_version":4,"build":str(os.getenv("RAILWAY_GIT_COMMIT_SHA","local"))[:40],"posting":"authorized_queue" if social_queue.enabled() else "locked","real_metrics":False}

def _workflow_state(*,floor_only=False):
    s=STORE.state()
    with lock:
        s["render_jobs"]=STORE.render_job_state()
        for k,v in jobs.items():
            s["render_jobs"][str(k)]={**s["render_jobs"].get(str(k),{}),**v}
        paths=dict(job_paths)
    for ident,path in paths.items():
        j=s["render_jobs"].get(str(ident))
        if j and j["status"]=="running":
            try:
                task=next(path.glob(".episode-work-*/render.json"))
                plan=json.loads(task.read_text())
                j["frames_total"]=sum(int(r["frames"]) for r in plan["scenes"])
                j["frames_rendered"]=len(list(Path(plan["frames_dir"]).glob("frame_*.png")))
            except (StopIteration, OSError, ValueError, KeyError):pass
    if floor_only:
        # Schema was initialized at app startup. A poll must not run any setup
        # or retrieve account/caption/provider-response fields.
        with STORE.connect() as c:
            s["social_jobs"]=[dict(x) for x in c.execute("SELECT episode_id,platform,status,remote_id,external_url,updated_at FROM social_jobs")]
    else:
        s["social_jobs"]=social_queue.list_jobs(STORE)
        for episode in s.get("episodes",[]):episode["required_credits"]=social_queue.required_credits(episode)
    s["social_enabled"]=social_queue.enabled()
    remote_online=bool(remote_queue and remote_queue.last_seen_seconds() is not None and remote_queue.last_seen_seconds()<120)
    now=time.time()
    for k,v in s["render_jobs"].items():
        stage=str(v.get("stage") or "")
        fresh=type(v.get("progress_at")) in (int,float) and now-v["progress_at"]<90
        v["work_active"]=bool(v.get("status")=="running" and ((remote_online and fresh and stage and not stage.lower().startswith("paused")) or (not remote_queue and int(k) in paths)))
        if v.get("status")=="running" and not v["work_active"]:
            v["waiting_reason"]="Paused" if remote_online and fresh and stage.lower().startswith("paused") else "Waiting for worker progress"
    for worker in s.get("agents",[]):
        if worker["name"]=="renderer":
            real=[{"episode_id":int(k),"action":"render","frames_total":v.get("frames_total"),"frames_rendered":v.get("frames_rendered")} for k,v in s["render_jobs"].items() if v.get("work_active")]
            worker["active_jobs"].extend(real);worker["is_working"]=bool(worker["active_jobs"])
        if worker["name"]=="publisher":
            real=[{"episode_id":v["episode_id"],"action":"provider_submission","platform":v["platform"]} for v in s["social_jobs"] if v["status"]=="submitting"]
            worker["active_jobs"].extend(real);worker["is_working"]=bool(worker["active_jobs"])
    s["connectors"]["pocket_voice"]="configured" if pocket_status().get("configured") else "local_setup_required"
    s["version"]="0.8.0";s["scheduler"]="running" if scheduler_task and not scheduler_task.done() else "manual_only"
    from studio.game_progress import state_for_game
    s["game"]=state_for_game(s)
    return s

@app.get("/api/state")
def state():
    s=_workflow_state()
    s["autopilot"]=autopilot.status(STORE)
    s["connectors"]["elevenlabs_voice"]="configured" if voice_configured() else "not_authorised_or_configured"
    s["connectors"]["kokoro_voice"]="configured" if kokoro_status()["configured"] else "local_setup_required"
    s["connectors"]["visual_analysis"]="configured" if os.getenv("STUDIO_OLLAMA_URL") and os.getenv("STUDIO_VISION_MODEL") else "local_file_timing_only"
    try:
        from studio.research_growth import dashboard
        s["research_growth"]=dashboard(STORE)
    except ImportError:pass
    return s

def _floor_fields(value,fields):
    return {k:value[k] for k in fields if isinstance(value,dict) and k in value}

def _floor_render_available(render):
    if not isinstance(render,dict):return False
    try:
        path=(STORE.render_root/render["path"]).resolve()
        return path.is_relative_to(STORE.render_root) and path.is_file() and path.stat().st_size==render["bytes"]
    except (KeyError,TypeError,OSError,ValueError):return False

@app.get("/api/floor-state")
def floor_state():
    """Read-only projection of real persisted workflow and live in-process jobs.

    No raw paths, source URLs, account IDs, provider responses, arbitrary job
    errors or event messages are returned. No agents or providers are executed.
    """
    return _project_floor_state(_workflow_state(floor_only=True))

def _project_floor_state(s):
    agent_fields=("name","label","stage","availability","last_action","last_status","last_at","is_working","xp","workflow_xp","milestone_xp","level","level_xp")
    job_fields=("episode_id","action","started_at","frames_total","frames_rendered","platform")
    agents=[]
    for a in s.get("agents",[]):
        row=_floor_fields(a,agent_fields)
        row["active_jobs"]=[_floor_fields(j,job_fields) for j in a.get("active_jobs",[])]
        agents.append(row)
    episodes=[]
    for e in s.get("episodes",[]):
        row=_floor_fields(e,("id","title","status","updated_at"))
        board=e.get("storyboard")
        row["storyboard"]=None if not isinstance(board,dict) else {
            **_floor_fields(board,("duration_seconds",)),
            "scenes":[_floor_fields(x,("title","narration","visual","seconds","location","action","character","props","scene_type")) for x in board.get("scenes",[]) if isinstance(x,dict)]
        }
        row["review"]=_floor_fields(e.get("review"),("passed",)) if isinstance(e.get("review"),dict) else None
        render=e.get("render")
        row["render"]=None if not isinstance(render,dict) else {"quality":render.get("metadata",{}).get("quality"),"available":_floor_render_available(render)}
        if isinstance(render,dict):
            info=render.get("metadata",{}).get("renderer",{})
            if isinstance(info,dict):
                text=info.get("caption_timing")
                if isinstance(text,str):row["render"]["caption_timing"]=text[:200]
                for field in ("audio_timing_report","motion_qa"):
                    q=info.get(field)
                    if isinstance(q,dict):row["render"][field]=_floor_fields(q,("status","creative_review_required"))
        row["approval"]=_floor_fields(e.get("approval"),("decision",)) if isinstance(e.get("approval"),dict) else None
        job=s.get("render_jobs",{}).get(str(e["id"]))
        row["render_job"]=_floor_fields(job,("status","quality","frames_total","frames_rendered","work_active","waiting_reason","stage")) if isinstance(job,dict) else None
        episodes.append(row)
    # Game state is already calculated from persisted workflow, but return only
    # explicit floor UI fields, not arbitrary new provider or analytics output.
    game=_floor_fields(s.get("game"),("studio_level","xp","next_level_xp","active_workers","total_workers","audience_milestones"))
    game["campaign"]=[_floor_fields(q,("id","label","progress","target","complete","section")) for q in s.get("game",{}).get("campaign",[])]
    game["daily"]=[_floor_fields(q,("label","progress","target","complete")) for q in s.get("game",{}).get("daily",[])]
    objective=s.get("game",{}).get("next_objective")
    game["next_objective"]=_floor_fields(objective,("id","label","progress","target","complete","section")) if objective else None
    pocket=s.get("connectors",{}).get("pocket_voice","local_setup_required")
    verified=sum(j.get("status")=="published" and bool(j.get("remote_id")) and bool(j.get("external_url")) for j in s.get("social_jobs",[]))
    return {"version":s.get("version"),"generated_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"source":"local_store",
            "agents":agents,"episodes":episodes,"game":game,
            "events":[_floor_fields(ev,("id","episode_id","agent","action","status","created_at","xp")) for ev in s.get("events",[])[:50]],
            "source_count":len({x["url"] for x in s.get("sources",[]) if x.get("url")}),
            "source_receipts":len(s.get("sources",[])),
            "verified_publications":verified,
            "connectors":{"pocket_voice":pocket},"social_enabled":s.get("social_enabled") is True,
            "capabilities":{"plan":True,"render_preview":pocket=="configured","render_full":pocket=="configured","social_write":False,"verified_audience_metrics":False}}

@lru_cache(maxsize=1)
def _local_renderer_tools():
    from studio.render import _has_flite
    ffmpeg=shutil.which("ffmpeg")
    return bool(ffmpeg and shutil.which("ffprobe") and shutil.which("blender")), bool(ffmpeg and _has_flite(ffmpeg))

edit_queue=jarvis.Edits(DATA)
from studio.style import Style
style=Style(DATA)
from studio import world_story
world_pipeline=world_story.Pipeline(STORE,style)
from studio.idea_bank import Bank
bank=Bank(edit_queue.folder.parent)
edit_queue.rewrite_old(STORE.state()["episodes"])
edit_queue.rescue(STORE)

def _own(episode):
    """The agents write this one from the idea: their own ideas, and any script that is still only the built-in stand-in."""
    return production.stand_in(episode) or str(episode.get("idempotency_key","")).startswith("auto-own-")

def _learned(orders=False,skip=None):
    """Opening lines the owner approved, and titles they binned, teach the writer."""
    liked,binned=[],[]
    for e in STORE.state()["episodes"]:
        decision=(e.get("approval") or {}).get("decision")
        if decision=="approved":liked+=[s["narration"] for s in (e.get("storyboard") or {}).get("scenes",[])[:2]]
        elif decision=="rejected" and not str(e["approval"].get("notes") or "").startswith("Replaced by episode"):binned.append(f"{e['title']}: {e['premise'][:200]}")
    return {"liked":liked[-6:],"binned":binned[-6:],"best":kit.best_lines(STORE),"recent":[[s["narration"] for s in e["storyboard"]["scenes"]] for e in STORE.state()["episodes"] if e.get("storyboard") and e["id"]!=skip and not production.stand_in(e) and (e.get("approval") or {}).get("decision")!="rejected"][-16:],**({"orders":notes.for_prompts(STORE)} if orders else {}),"style":style.for_agents()}

def _awaiting_writer(episode):
    if world_story.plan_for(episode):return False  # detailed plan is already written and structurally reviewed
    # An idea without a written script is never filmed from the stand-in template.
    if _own(episode):return not edit_queue.polished(episode["id"]) or production.stand_in(episode)
    # While the PC writer is connected, let it improve a draft before it is filmed.
    return edit_queue.writer_ready() and not edit_queue.polished(episode["id"]) and not str(episode.get("idempotency_key","")).startswith("auto-edit-")

def _worker_online():
    if not remote_queue:return True
    seen=remote_queue.last_seen_seconds()
    return seen is not None and seen<120

@app.post("/api/jarvis/command")
def jarvis_command(payload:dict):
    with lock:return jarvis.handle(STORE,edit_queue,payload.get("text"),payload.get("episode_id"),_worker_online(),_facts(),only_answer=payload.get("only_answer") is True,world_edit=world_pipeline.request_revision)

def _facts():
    from studio import knowledge
    used=[x["title"] for x in STORE.state()["episodes"]][-60:]
    return knowledge.Facts(STORE,remote_queue.at_desk() if remote_queue else {},bank.fresh(used),style.read(),_worker_online(),style.needs_ok,lambda e:_own(e) and (not edit_queue.polished(e["id"]) or production.stand_in(e)),jobs)

@app.get("/api/jarvis/answer/{ident}")
def jarvis_answer(ident:str):return edit_queue.answer_to(ident)

@app.get("/api/worker/questions")
def worker_questions():
    from studio import knowledge
    rows=edit_queue.questions()
    if not rows:return {"questions":[]}
    with lock:facts=_facts()
    return {"questions":[{"id":r["id"],"prompt":knowledge.for_model(facts,r["question"])} for r in rows[:3]]}

@app.post("/api/worker/questions/{ident}")
def worker_question_answered(ident:str,payload:dict):
    edit_queue.answered(ident,payload.get("say"));return {"ok":True}

@app.post("/api/smoothness")
def smoothness(payload:dict):
    """How smooth the 3D floor really was on this device, written to the log so stutters can be found."""
    number=lambda k:round(float(payload.get(k)),1) if isinstance(payload.get(k),(int,float)) and not isinstance(payload.get(k),bool) and abs(payload[k])<1e6 else None
    clean=lambda k:re.sub(r"[^\w .,()/:+-]","",str(payload.get(k) or ""))[:90]
    print("SMOOTHNESS",json.dumps({**{k:number(k) for k in ("ms","late","refresh","pixels","level","calls")},"screen":clean("screen"),"card":clean("card")}),flush=True)
    return {"ok":True}

@app.post("/api/jarvis/tts")
async def jarvis_tts(payload:dict):
    try:audio=await jarvis.speech(payload.get("text") or "")
    except Exception:raise HTTPException(503,"Voice is unavailable")
    return Response(audio,media_type="audio/mpeg")

@app.get("/api/studio/queue")
def studio_queue():return {"scripts":gamefilm.queue(STORE,style,production.parked)}

@app.get("/api/studio/voice/{episode_id}/{number}")
def studio_voice(episode_id:int,number:int):
    import asyncio
    text=gamefilm.line(STORE,episode_id,number)
    try:path=gamefilm.voice_file(STORE,text,lambda t:asyncio.run(jarvis.spoken(t)))
    except WorkflowError:raise
    except Exception:raise HTTPException(503,"Voice is unavailable")
    return FileResponse(path,media_type="audio/mpeg",headers={"X-Word-Times":json.dumps(gamefilm.word_times(path,text))})

async def _studio_body(request):
    body=bytearray()
    async for chunk in request.stream():
        body+=chunk
        if len(body)>gamefilm.MAX_TAKE:raise HTTPException(413,"That take is too big.")
    return bytes(body)

@app.post("/api/studio/frames/{episode_id}/{token}/{number}")
async def studio_frames(episode_id:int,token:str,number:int,request:Request):
    return gamefilm.frames(STORE,style,episode_id,token,number,await _studio_body(request))

@app.post("/api/studio/take/{episode_id}")
async def studio_take(episode_id:int,token:str,request:Request):
    gamefilm.check(STORE,style,episode_id)
    sound=await _studio_body(request)
    from starlette.concurrency import run_in_threadpool
    return await run_in_threadpool(gamefilm.finish,STORE,style,episode_id,token,sound)

WRITING={"id":None,"at":0.}  # the one script the writer has in hand, so only that one says it is being written

@app.get("/api/worker/effort")
def worker_effort():return {"effort":style.read()["effort"]}

@app.get("/api/worker/edit")
def worker_edit(writer:int=0):
    given=_next_edit(writer);edit=given["edit"] or {}
    WRITING.update(id=edit.get("episode_id") if str(edit.get("id","")).startswith("polish-") else None,at=time.time())
    return given

def _next_edit(writer:int=0):
    if writer:edit_queue.writer_seen_at=time.time()
    spec=edit_queue.next()
    if not spec and writer:
        busy=remote_queue.busy_episodes() if remote_queue else set()
        ident=edit_queue.candidate([e for e in STORE.state()["episodes"] if not world_story.plan_for(e)],busy)
        if ident:
            e=STORE.get_episode(ident)
            spec_out={"id":f"polish-{ident}","episode_id":ident,"request":jarvis.POLISH,"title":e["title"],"scenes":e["storyboard"]["scenes"]}
            if _own(e):spec_out.update(request="Write this idea",idea=e["premise"][:600],learned=_learned(writer>1,ident))
            return {"edit":spec_out}
    if not spec:
        state=STORE.state()
        used=[x["title"] for x in state["episodes"]][-60:]
        if writer and not style.read().get("world_story_enabled") and production.ahead(state["episodes"],edit_queue.stuck)<production.READY and (production.agents_write() or not STORE.generate_ideas([],1)["ideas"]):
            return {"edit":{"id":"ideas","used":used,"learned":_learned(writer>1),"bank":bank.fresh(used)[:8]}}
        # Everything is written: have another go at the script that has waited longest, and keep it only if it is better.
        unread=sum(1 for x in state["episodes"] if x.get("storyboard") and _own(x) and edit_queue.polished(x["id"]) and not production.stand_in(x) and style.needs_ok(x))
        spare=[x for x in state["episodes"] if writer and unread<4 and _own(x) and x.get("storyboard") and edit_queue.polished(x["id"]) and not x.get("render") and not x.get("approval") and not (remote_queue and x["id"] in remote_queue.busy_episodes())]
        if spare:
            e=min(spare,key=lambda x:(edit_queue.goes(x["id"]),x["id"]));edit_queue.went(e["id"])
            return {"edit":{"id":f"sharpen-{e['id']}","episode_id":e["id"],"request":"Try to beat this script","title":e["title"],"idea":e["premise"][:600],"scenes":e["storyboard"]["scenes"],"learned":_learned(writer>1,e["id"])}}
        return {"edit":None}
    e=STORE.get_episode(spec["episode_id"])
    if world_story.plan_for(e):return {"edit":None}  # old clay editor cannot silently discard the word-timed plan
    from studio.render_job import as_filmed
    return {"edit":{**spec,"title":e["title"],"scenes":as_filmed(e)}}

@app.get("/api/worker/research")
def worker_research():
    used=[x["title"] for x in STORE.state()["episodes"]][-60:]
    rows=bank.fresh(used)
    return {"used":used+[r["idea"] for r in rows],"unmarked":[r for r in rows if r.get("mark") is None][:6],"count":len(rows),"orders":notes.for_prompts(STORE),"style":style.for_agents(),"openers":[o["text"] for o in style.read()["options"]] if style.read()["wanted"] else None}

@app.post("/api/worker/research")
def worker_research_result(payload:dict):
    """What the round-the-clock researcher found while the camera was busy."""
    with lock:
        used=[x["title"] for x in STORE.state()["episodes"]][-60:]
        new=bank.add(payload.get("ideas"),used)
        seen=[r for r in payload.get("videos") or [] if isinstance(r,dict) and r.get("title")][:5]
        if seen:
            STORE.log("research","trend_search","complete",(f"Searched YouTube Shorts for {str(payload.get('search') or 'comedy')[:60]}. Most watched: "+"; ".join(f"{str(r['title'])[:60]} ({r.get('views',0)} views)" for r in seen[:2]))[:480],details={"videos":seen})
        if new:STORE.log("research","ideas_banked","complete",f"Put {new} new idea{'s' if new>1 else ''} in the bank for the writer.")
    return {"new":new}

@app.post("/api/worker/openers")
def worker_openers(payload:dict):
    with lock:
        now=style.found(payload.get("openers"))
        if payload.get("openers"):STORE.log("research","opening_line","complete",f"Found {len(payload['openers'])} opening lines. Best so far: {now['options'][0]['text'] if now['options'] else 'none yet'}")
    return now

@app.post("/api/episodes/{episode_id}/film")
def film_it(episode_id:int):
    """The owner has read the script and wants it made."""
    with lock:
        e=STORE.get_episode(episode_id)
        if not e.get("storyboard") or e.get("approval"):raise WorkflowError("There is no script here to film.")
        if _awaiting_writer(e):raise WorkflowError("Wren is still writing this one.")
        if world_story.plan_for(e) and not (e.get("render_handoff") and (e.get("review") or {}).get("passed")):raise WorkflowError("World Story has not passed its script review.")
        style.green(episode_id,e);STORE.log("owner","script_approved","complete","Read the script and said film it.",episode_id)
    return {"ok":True}

@app.post("/api/episodes/{episode_id}/again")
def film_again(episode_id:int):
    """Same script, filmed again from scratch with everything the studio can do now."""
    with lock:
        e=STORE.get_episode(episode_id)
        if not e.get("render"):raise WorkflowError("This one has not been filmed yet.")
        if e.get("approval"):raise WorkflowError("This version is finished with. Open the newest one.")
        world=world_story.plan_for(e)
        if world:
            sc=world_story.scenes(world)
            episode=STORE.create_episode({"title":e["title"],"premise":e["premise"],"idempotency_key":"world-remake-"+secrets.token_hex(12),"script":{"scenes":sc},"storyboard":{"scenes":sc,"world_plan":world}})
            for stage in ("research","script","storyboard","review","render_handoff"):episode=STORE.advance(episode["id"],stage)
            style.green(episode["id"],episode)
            STORE.log("owner","script_approved","complete","Owner requested the same World Story be filmed again.",episode["id"])
            return {"episode_id":episode["id"],"say":"The same World Story is queued for your updated PC worker."}
        scenes=[{k:v for k,v in s.items() if k not in ("beats","move")} for s in e["storyboard"]["scenes"]]
        new=jarvis.apply_edit(STORE,episode_id,e["title"],scenes,"Film it again, same script")
        style.green(new)
    return {"episode_id":new,"say":"It's in line to be filmed again. Same script, new pictures."}

backup_lock=threading.Lock()

@app.get("/api/backup/manifest")
def studio_backup_manifest():
    if not SECRET:raise HTTPException(403,"Configure the studio owner password before exporting private data.")
    from studio import backup
    if not backup_lock.acquire(blocking=False):raise HTTPException(409,"A backup check is already in progress.")
    try:
        m=backup.backup_manifest(STORE);counts=m["video_status_counts"]
        unverified=m["video_records"]-counts.get("verified",0)
        return {"episodes":m["database_rows"].get("episodes",0),"rendered_videos":m["video_records"],
                "video_bytes":m["observed_distinct_video_bytes"],"missing_videos":counts.get("missing",0),
                "backup_scope":f"Private progress database and video hash manifest. MP4s stay in existing storage. {unverified} video records are missing, changed or unverified."}
    except (OSError,ValueError,TimeoutError) as exc:raise HTTPException(503,str(exc)[:180]) from None
    finally:backup_lock.release()

@app.get("/api/backup/export")
def studio_backup_export():
    if not SECRET:raise HTTPException(403,"Configure the studio owner password before exporting private data.")
    import tempfile
    from studio import backup
    from starlette.background import BackgroundTask
    if not backup_lock.acquire(blocking=False):raise HTTPException(409,"A backup is already in progress.")
    folder=Path(tempfile.mkdtemp(prefix="storyline-private-backup-"))
    try:
        path=backup.create_backup(STORE,style.path,folder/"storyline-backup.zip")
        return FileResponse(path,media_type="application/zip",filename="storyline-progress-backup.zip",headers={"Cache-Control":"no-store"},background=BackgroundTask(shutil.rmtree,folder,True))
    except (OSError,ValueError,TimeoutError) as exc:
        shutil.rmtree(folder,ignore_errors=True)
        raise HTTPException(503,str(exc)[:180]) from None
    finally:backup_lock.release()

@app.get("/api/world-story/status")
def world_status():
    with lock:return world_pipeline.status(dict(jobs),wardrobe_ready=not remote_queue or remote_queue.look()>=remote_render.WARDROBE_LOOK)

@app.get("/api/world-story/episodes")
def world_episodes():
    with lock:
        return {"episodes":world_pipeline.status(dict(jobs),wardrobe_ready=not remote_queue or remote_queue.look()>=remote_render.WARDROBE_LOOK,recent_limit=500)["recent"]}

@app.get("/api/world-story/diagnostics")
def world_diagnostics():
    from studio.world_story import plan_for
    eps=[e for e in STORE.state()["episodes"] if plan_for(e)]
    return {"checks":runtime_checks.snapshot(),"scheduler_running":bool(scheduler_task and not scheduler_task.done()),"storage":runtime_health.storage(DATA),"throughput":runtime_health.throughput(eps,STORE.render_root),"publishing_locked":not social_queue.enabled()}

@app.get("/api/world-story/briefs")
def world_briefs():return world_pipeline.briefs()

@app.post("/api/world-story/brief")
def world_brief(payload:dict):
    with lock:return world_pipeline.enqueue_brief(payload)

@app.post("/api/world-story/briefs/{brief_id}/retry")
def world_brief_retry(brief_id:int):
    with lock:return world_pipeline.retry_brief(brief_id)

@app.post("/api/world-story/briefs/{brief_id}/cancel")
def world_brief_cancel(brief_id:int):
    with lock:return world_pipeline.cancel_brief(brief_id)

@app.post("/api/world-story/{episode_id}/retry")
def world_render_retry(episode_id:int,payload:dict):
    with lock:
        ep=STORE.get_episode(episode_id)
        if not world_story.plan_for(ep) or style.needs_ok(ep) or ep.get("approval"):
            raise WorkflowError("Only an approved unfinalised World Story can be retried.")
        if (ep.get("render") or {}).get("metadata",{}).get("quality")=="full":
            raise WorkflowError("A full render is already registered.")
        latest=STORE.render_job_state().get(str(episode_id),{})
        if latest.get("status") not in ("failed","interrupted"):
            raise WorkflowError("This render has no failed or interrupted attempt to retry.")
        # Preserve previous attempt; use the same reviewed source and issue a new durable attempt.
        result=render(episode_id,{"preview":False,"style_profile":"world_story","voice_provider":"world_edge"})
        STORE.log("owner","world_story_retry","complete","Explicit retry of the same approved script.",episode_id)
        return {**result,"say":"New render attempt queued; previous attempt kept."}


@app.get("/api/world-story/{episode_id}/plan")
def world_plan_view(episode_id:int):
    ep=STORE.get_episode(episode_id);plan=world_story.plan_for(ep)
    if not plan:raise HTTPException(404,"This is not a World Story.")
    timing=((ep.get("render") or {}).get("metadata") or {}).get("renderer",{}).get("shot_timing",[])
    return {"episode_id":episode_id,"title":ep["title"],"approved":not style.needs_ok(ep),"render_available":_floor_render_available(ep.get("render")),"plan":plan,"shot_timing":timing if isinstance(timing,list) else []}

@app.post("/api/world-story/{episode_id}/revise")
def world_revise(episode_id:int,payload:dict):
    with lock:
        token=world_pipeline.request_revision(episode_id,payload.get("text"),moments=[payload["at"]] if "at" in payload else None,shot_idx=payload.get("shot_idx"),visual_only=payload.get("visual_only") is True)
        return {"status":"sent","token":token,"say":"Revision queued. The original is preserved and the new script needs your approval."}

@app.post("/api/world-story/settings")
def world_settings(payload:dict):
    with lock:
        choices={}
        if "enabled" in payload:
            if type(payload["enabled"]) is not bool:raise WorkflowError("Choose on or off.")
            choices["world_story_enabled"]=payload["enabled"]
        if "target" in payload:choices["world_daily_target"]=payload["target"]
        if not choices:raise WorkflowError("Choose a format or a daily target.")
        style.choose(choices)
        return world_status()

@app.post("/api/worker/world-story/heartbeat")
def world_heartbeat(payload:dict):
    if payload.get("protocol")!=2:return {"ok":False,"upgrade_required":True}
    world_pipeline.heartbeat(payload.get("writer"),payload.get("renderer"),briefs=payload.get("briefs") is True,topics=payload.get("topics") is True)
    return {"ok":True}

@app.post("/api/worker/world-story/claim")
def world_claim(payload:dict):
    if payload.get("protocol")!=2:return {"enabled":False,"task":None,"upgrade_required":True}
    with lock:return {"enabled":style.read()["world_story_enabled"],"task":world_pipeline.claim(payload.get("writer"),payload.get("renderer"),briefs=payload.get("briefs") is True,topics=payload.get("topics") is True,require_topics=True)}

@app.post("/api/worker/world-story/{token}/renew")
def world_renew(token:str,payload:dict):
    return {"ok":world_pipeline.renew(token,payload.get("lease_id"))}

@app.post("/api/worker/world-story/{token}")
def world_submit(token:str,payload:dict):
    with lock:return world_pipeline.submit(token,payload)

@app.get("/api/style")
def get_style():return style.read()

@app.post("/api/style")
def set_style(payload:dict):
    with lock:return style.choose(payload)

@app.post("/api/worker/edit/{ident}")
def worker_edit_result(ident:str,payload:dict):
    WRITING["id"]=None
    with lock:
        if ident=="ideas":
            seen=[r for r in payload.get("research") or [] if isinstance(r,dict) and r.get("title")][:5]
            if seen:
                STORE.log("research","trend_search","complete",("Looked at what is getting watched on YouTube Shorts: "+"; ".join(f"{str(r['title'])[:60]} ({r.get('views',0)} views)" for r in seen[:3]))[:480],details={"videos":seen})
            state=STORE.state()
            if production.ahead(state["episodes"],edit_queue.stuck)<production.READY and payload.get("idea"):
                kit.own_idea(STORE,payload["idea"])
            elif not payload.get("idea"):
                STORE.log("reviewer","idea_check","complete","None of this round's ideas were good enough. The writer is trying again.")
            return {"status":"complete"}
        if ident.startswith("sharpen-"):
            number=int(ident[8:]) if ident[8:].isdigit() else 0
            e=STORE.get_episode(number)
            if payload.get("scenes") and not e.get("render") and not e.get("approval") and not (remote_queue and number in remote_queue.busy_episodes()):
                jarvis.apply_polish(STORE,edit_queue,number,payload["scenes"],str(payload.get("title") or "")[:140] or None)
                return {"status":"complete"}
            return {"status":"kept"}
        if ident.startswith("polish-"):
            number=int(ident[7:]) if ident[7:].isdigit() else 0
            e=STORE.get_episode(number)
            if _own(e) and not payload.get("scenes"):
                STORE.log("writer","script_polish","blocked",str(payload.get("error") or "No script yet.")[:300],number)
                edit_queue.failed(number)
                return {"status":"waiting"}
            jarvis.apply_polish(STORE,edit_queue,number,payload.get("scenes") or e["storyboard"]["scenes"],str(payload.get("title") or "")[:140] if _own(e) else None)
            return {"status":"complete"}
        spec=edit_queue.take(ident)
        if payload.get("error"):
            STORE.log("writer","change_requested","blocked",str(payload["error"])[:300],spec["episode_id"])
            if spec.get("picked"):notes.failed(STORE,spec["picked"],payload["error"])
            return {"status":"failed"}
        if spec.get("picked"):
            try:return {"status":"complete","episode_id":notes.revised(STORE,spec,payload.get("scenes"),jarvis.apply_edit)}
            except (WorkflowError,ValueError) as exc:
                notes.failed(STORE,spec["picked"],exc)
                STORE.log("writer","change_requested","blocked",str(exc)[:300],spec["episode_id"])
                return {"status":"failed"}
        return {"status":"complete","episode_id":jarvis.apply_edit(STORE,spec["episode_id"],payload.get("title"),payload.get("scenes"),spec["request"])}

@app.get("/api/kit")
def kit_list():return {"items":kit.items(STORE)}

@app.get("/api/kit/{ident}/preview.png")
def kit_preview(ident:int):
    data=kit.preview(STORE,ident)
    if not data:raise HTTPException(404,"No preview yet.")
    return Response(data,media_type="image/png")

@app.post("/api/kit/{ident}")
def kit_decide(ident:int,payload:dict):return kit.decide(STORE,ident,payload.get("status"))

@app.get("/api/worker/preview")
def worker_preview():return {"job":kit.preview_job(STORE)}

@app.post("/api/worker/preview/{ident}")
def worker_preview_done(ident:int,payload:dict):return kit.save_preview(STORE,ident,payload.get("png"))

from studio import walk
@app.get("/api/walk")
def walk_view():return walk.view(STORE)
@app.post("/api/walk/done")
def walk_done(payload:dict):return walk.finish(STORE,payload.get("character"),payload.get("job"))
@app.post("/api/walk/save")
def walk_save(payload:dict):return walk.save(STORE,payload.get("save"))

@app.post("/api/ideas/own")
def idea_own(payload:dict):
    if style.read().get("world_story_enabled"):
        with lock:
            item=world_pipeline.enqueue_brief({"text":payload.get("idea"),"request_id":payload.get("request_id")})
            return {"brief_id":item["id"],"queued":True,"say":item["say"]}
    return kit.own_idea(STORE,payload.get("idea"))

@app.get("/api/episodes/{episode_id}/post")
def post_info(episode_id:int):return kit.post_view(STORE,episode_id)

@app.post("/api/episodes/{episode_id}/caption")
def post_caption(episode_id:int,payload:dict):return kit.save_caption(STORE,episode_id,payload)

@app.get("/api/episodes/{episode_id}/delivery.zip")
def delivery_packet(episode_id:int):
    from studio import delivery
    packet=delivery.create_packet(STORE,episode_id)
    return Response(packet,media_type="application/zip",headers={"Content-Disposition":f'attachment; filename="storyline-{episode_id}-delivery.zip"',"Cache-Control":"no-store"})


@app.post("/api/episodes/{episode_id}/posted")
def post_done(episode_id:int,payload:dict):return kit.mark_posted(STORE,episode_id,payload.get("platform"),payload.get("url"),payload.get("views"))

@app.post("/api/episodes/{episode_id}/retry")
def episode_retry(episode_id:int):
    with lock:
        e=STORE.get_episode(episode_id)
        if world_story.plan_for(e):return world_render_retry(episode_id,{})
        out=kit.retry(STORE,episode_id)
        if remote_queue and (remote_queue.jobs.get(episode_id) or {}).get("status")=="failed":remote_queue.jobs.pop(episode_id,None)
        if _awaiting_writer(e):return {**out,"say":"Wren is writing this one again first. It comes back to you to read."}
        style.green(episode_id,e)
        busy=remote_queue.busy_episodes() if remote_queue else set()
        return {**out,"say":"It's next. Your PC will film it when it finishes the one it is on." if busy else "On it. Your PC starts filming it in a minute." if _worker_online() else "Your PC will film it as soon as it is on."}

@app.get("/api/episodes/{episode_id}/edit")
def edit_window(episode_id:int):return notes.view(STORE,episode_id)

@app.post("/api/episodes/{episode_id}/notes")
def note_add(episode_id:int,payload:dict):
    with lock:return notes.add(STORE,episode_id,payload)

@app.post("/api/episodes/{episode_id}/send-back")
def note_send(episode_id:int):
    with lock:
        ep=STORE.get_episode(episode_id)
        if world_story.plan_for(ep):
            notes.init(STORE)
            rows=[n for n in notes.rows(STORE,notes.family(STORE,episode_id)[0]) if n["status"]=="open" and n["episode_id"]==episode_id]
            if not rows:raise WorkflowError("Add a note first.")
            text="; ".join(f"At {n['at']}s: {n['text'] or json.dumps(n['change'])}"+(f" (marked {notes.where(n['marks'])})" if n.get("marks") else "") for n in rows)[:1200]
            moments=[n["at"] for n in rows] if ep.get("render") else None
            world_pipeline.request_revision(episode_id,text,moments=moments,note_ids=[n["id"] for n in rows])
            notes._mark(STORE,rows,"working")
            return {"status":"sent","notes":len(rows)}
        return notes.send_back(STORE,edit_queue,episode_id,jarvis.apply_edit)

@app.post("/api/episodes/{episode_id}/tell")
def tell_jarvis(episode_id:int,payload:dict):
    from studio import point
    with lock:
        ep=STORE.get_episode(episode_id)
        if world_story.plan_for(ep):
            notes.add(STORE,episode_id,{"at":payload.get("at",0),"text":payload.get("text"),"marks":payload.get("marks",[])})
            if payload.get("now",True):note_send(episode_id)
            return {"say":"Saved the exact frame note. A new World Story version will return for your approval.","episode_id":episode_id}
        return point.tell(STORE,edit_queue,jarvis.apply_edit,episode_id,payload,_worker_online())

@app.post("/api/notes/{note_id}/remove")
def note_remove(note_id:int):return notes.remove(STORE,note_id)

@app.post("/api/notes/{note_id}/check")
def note_check(note_id:int,payload:dict):return notes.check(STORE,note_id,payload.get("verdict"))

@app.post("/api/stations/{station}/tell")
def station_tell(station:str,payload:dict):
    """The writers' room remembers instructions; every other agent acts on the video in front of it."""
    if station not in notes.AGENTS:raise HTTPException(404,"No such station.")
    if notes.AGENTS[station] in notes.WRITERS_ROOM and not payload.get("episode_id"):return notes.give_order(STORE,station,payload.get("text"))
    with lock:return {**jarvis.handle(STORE,edit_queue,payload.get("text"),payload.get("episode_id"),_worker_online(),_facts()),"orders":notes.orders(STORE)}

@app.post("/api/episodes/{episode_id}/post-day")
def post_day(episode_id:int,payload:dict):return notes.plan(STORE,episode_id,payload.get("day"))

@app.get("/api/reference")
def reference_sheets():
    from studio.profiles import CHARACTERS,PLACES
    have=lambda kind,key:(ROOT/"docs"/"reference"/f"{kind}-{key}.jpg").is_file()
    return {"sheets":[{"file":f"cast-{k}.jpg","kind":"cast","name":v["name"],"about":v["use"]} for k,v in CHARACTERS.items() if have("cast",k)]
        +[{"file":f"place-{k}.jpg","kind":"place","name":k.capitalize(),"about":v} for k,v in PLACES.items() if have("place",k)]}

@app.get("/api/reference/{name}")
def reference_sheet(name:str):
    path=ROOT/"docs"/"reference"/name
    if not re.fullmatch(r"(cast|place)-[a-z]+[.]jpg",name) or not path.is_file():raise HTTPException(404,"No such sheet.")
    return FileResponse(path,media_type="image/jpeg",headers={"Cache-Control":"private, max-age=3600"})

@app.post("/api/orders/{ident}/remove")
def order_remove(ident:int):return notes.drop_order(STORE,ident)

@app.get("/api/factory")
def factory_floor(all:bool=False):
    jobs_now=_workflow_state(floor_only=True)["render_jobs"]
    floor=factory.view(STORE,jobs_now,worker_seen=remote_queue.last_seen_seconds() if remote_queue else 0,limit=500 if all else 25,
        # Old pre-written scripts and ideas the writer gave up on are not work in progress.
        hidden=lambda e:not e["render"] and not e["approval"] and (production.parked(e) or edit_queue.stuck(e["id"])),
        unwritten=lambda e:_own(e) and (not edit_queue.polished(e["id"]) or production.stand_in(e)),needs_ok=style.needs_ok)
    for e in floor["episodes"]:
        e["writing_now"]=e["id"]==WRITING["id"] and time.time()-WRITING["at"]<1800
    return floor|{
        "desk":remote_queue.at_desk() if remote_queue else {},"bank":bank.fresh([x["title"] for x in STORE.state()["episodes"]][-60:])[:12]}

@app.get("/api/game-state")
def studio_game_state():
    from studio.game_progression import progression
    raw=_workflow_state(floor_only=True)
    state=_project_floor_state(raw)
    state["progression"]=progression(raw,game=raw.get("game"))
    state["references"]=[_floor_fields(r,("id","title","kind","observed_at")) for r in raw.get("sources",[])]
    by_id={e["id"]:e for e in raw.get("episodes",[])}
    for episode in state["episodes"]:
        origin=by_id[episode["id"]]
        episode["format"]="world" if world_story.plan_for(origin) else "clay"
        episode["premise"]=origin.get("premise")
        from studio.render_techniques import graphics_plan
        if episode.get("storyboard"):
            for scene in episode["storyboard"]["scenes"]:scene["graphics_plan"]=graphics_plan(scene)
        episode["source_ids"]=origin.get("source_ids",[])
        episode["schedule"]=_floor_fields(origin.get("schedule"),("when","platforms","mode")) or None
    state["release_jobs"]=[_floor_fields(x,("episode_id","platform","status","updated_at")) for x in raw.get("social_jobs",[])]
    state["capabilities"]["render_styles"]=["legacy","low_poly"] if (ROOT/"studio"/"poly_scene.py").is_file() and (ROOT/"assets"/"poly-cast"/"Merv_lowpoly.blend").is_file() else ["legacy"]
    state["capabilities"]["narration_providers"]=narration_providers()
    if remote_queue:state["capabilities"].update(pc_worker_last_seen_seconds=remote_queue.last_seen_seconds(),render_preview=bool(remote_queue.providers()),render_full=bool(remote_queue.providers()))
    with STORE.connect() as c:
        if c.execute("SELECT 1 FROM sqlite_master WHERE name='episode_cast'").fetchone():
            casts={r["episode_id"]:r["character_id"] for r in c.execute("SELECT episode_id,character_id FROM episode_cast")}
            for episode in state["episodes"]:episode["cast_character_id"]=casts.get(episode["id"])
    state["missions"]=missions.board(STORE,worker_seen=remote_queue.last_seen_seconds() if remote_queue else 0,social_on=social_queue.enabled())
    state["capabilities"]["continuous_production"]=production.enabled()
    state["production_alerts"]=world_pipeline.alerts()
    state["version"]="1.2.0"
    return state

@app.get("/api/admin/health")
def admin_health():
    if not SECRET:raise HTTPException(403,"Configure STUDIO_PASSWORD for owner-only Admin.")
    from studio.admin_health import build_admin_health
    return build_admin_health(STORE,authenticated=True,workflow=_workflow_state(floor_only=True),scheduler_running=bool(scheduler_task and not scheduler_task.done()))

@app.get("/api/characters")
def characters():return character_library.list_characters(STORE)

@app.post("/api/characters/build")
def build_character(payload:dict):
    if not SECRET:raise HTTPException(403,"Configure STUDIO_PASSWORD for owner character creation.")
    return character_library.create_character(STORE,payload)

@app.get("/api/characters/{identifier}/reference")
def character_reference(identifier:str):
    character_library.record(identifier)
    return FileResponse(character_library.ROOT/identifier/"reference.png",media_type="image/png")

@app.post("/api/characters/{identifier}/approve")
def character_approve(identifier:str,payload:dict):
    if not SECRET:raise HTTPException(403,"Configure STUDIO_PASSWORD for owner approval.")
    return character_library.approve(STORE,identifier,payload)

@app.post("/api/episodes/{episode_id}/cast")
def character_cast(episode_id:int,payload:dict):
    if not SECRET:raise HTTPException(403,"Configure STUDIO_PASSWORD for owner casting.")
    with lock:return character_library.assign(STORE,episode_id,payload.get("character_id"))

@app.post("/api/episodes/{episode_id}/cast/recommend")
def recommend_cast(episode_id:int):
    if not SECRET:raise HTTPException(403,"Configure STUDIO_PASSWORD for owner casting.")
    with lock:
        candidate=character_library.recommend(STORE,episode_id)
        return character_library.assign(STORE,episode_id,candidate["id"])

@app.get("/api/social/accounts")
def social_accounts():
    return {"accounts":social_queue.account_list(),"note":"Provider-verified eligibility; live writes require explicit host opt-in and approved finished video."}

@app.get("/api/social/queue")
def social_jobs():return {"jobs":social_queue.list_jobs(STORE),"enabled":social_queue.enabled()}

@app.post("/api/social/queue")
def queue_social(payload:dict):return social_queue.queue(STORE,payload)

@app.post("/api/social/queue/{job_id}/cancel")
def cancel_social(job_id:int):return social_queue.cancel(STORE,job_id)

@app.post("/api/social/run")
def run_social():return social_queue.run(STORE,poll=True)

@app.get("/api/research/growth")
def growth_dashboard():
    from studio.research_growth import dashboard
    return dashboard(STORE)

@app.post("/api/research/observation")
def growth_observation(payload:dict):
    from studio.research_growth import record_observation
    return record_observation(STORE,payload)

@app.post("/api/research/youtube")
def growth_youtube(payload:dict):
    from studio.research_growth import refresh_youtube
    with STORE.track_external_job("research","official_youtube_metadata"):
        return refresh_youtube(STORE,payload.get("video_ids",[]),payload.get("include_baselines",True))

@app.post("/api/sources")
def add_source(payload:dict):return STORE.add_source(payload)

@app.post("/api/discover")
def discover(payload:dict):
    with STORE.track_external_job("research","official_metadata_search"):
        return STORE.discover_youtube(payload.get("query"),payload.get("limit",5))

@app.post("/api/reference-file")
async def reference_file(file:UploadFile=File(...),title:str=Form("Uploaded reference"),url:str=Form(""),notes:str=Form(""),authorised:bool=Form(False)):
    if not authorised:raise HTTPException(400,"Confirm you may analyse this video.")
    suffix=Path(file.filename or "").suffix.lower()
    if suffix not in (".mp4",".mov",".webm",".mkv"):raise HTTPException(400,"Upload a local video.")
    folder=DATA/"references";folder.mkdir(exist_ok=True)
    dest=folder/(secrets.token_hex(16)+suffix)
    try:
        count=0
        with dest.open("xb") as f:
            while chunk:=await file.read(1024*1024):
                count+=len(chunk)
                if count>50*1024*1024:raise HTTPException(413,"Reference file exceeds 50 MB.")
                f.write(chunk)
        with STORE.track_external_job("research","reference_video_analysis"):
            info=await asyncio.to_thread(analyze_local,dest)
        # Retain observations and metadata only, not third-party source files.
        desc=("User-authorised uploaded reference; local technical analysis, not a full semantic watch. "+
              json.dumps(info,ensure_ascii=False)+"\nReviewer notes: "+notes)[:3900]
        h=hashlib.sha256()
        with dest.open("rb") as fh:
            for chunk in iter(lambda:fh.read(1024*1024),b""):h.update(chunk)
        if url:desc=("Associated public source: "+url+"\n"+desc)[:3900]
        receipt=STORE.add_local_observation(h.hexdigest(),title,desc)
        return {"analysis":info,"source":receipt}
    finally:
        dest.unlink(missing_ok=True)
        await file.close()

@app.post("/api/episodes")
def create_episode(payload:dict):return STORE.create_episode(payload)

@app.post("/api/ideas")
def ideas(payload:dict):
    if not hasattr(STORE,"generate_ideas"):raise HTTPException(503,"Idea generation is not ready.")
    return STORE.generate_ideas(payload.get("source_ids",[]),payload.get("limit",5))

@app.post("/api/episodes/{episode_id}/advance")
def advance(episode_id:int,payload:dict):return STORE.advance(episode_id,payload.get("stage"))

@app.post("/api/episodes/{episode_id}/revise")
def revise(episode_id:int,payload:dict):return STORE.revise_episode(episode_id,payload)

@app.get("/api/demo")
def demo():return FileResponse(ROOT/"assets"/"encore"/"Encore-Six-Shot-Animation-Test.mp4",media_type="video/mp4")

@app.post("/api/episodes/{episode_id}/plan")
def plan(episode_id:int):
    # Independent actual Python agents invoke the shared engine, no fake busy status.
    for stage in ("research","script","storyboard","review","render_handoff"):
        e=STORE.advance(episode_id,stage)
        if stage=="review" and not e["review"]["passed"]:break
    return e

def do_render(episode_id,preview,voice_provider,attempt_id,style_profile="legacy"):
    try:
        from studio.render_job import build_story,render_story
        e=STORE.get_episode(episode_id)
        path=STORE.render_root/f"episode-{episode_id}-{secrets.token_hex(6)}"
        path.mkdir(parents=True,exist_ok=True)
        with lock:job_paths[episode_id]=path
        cast=character_library.cast_for(STORE,episode_id)
        if cast and style_profile not in ("low_poly","world_story"):raise WorkflowError("Pinned cast requires low-poly renderer.")
        video,meta=render_story(kit.dress(STORE,build_story(e,cast,style_profile),episode_id),path,preview=preview,voice_provider=voice_provider,checkpoint_root=STORE.render_root/".checkpoints"/f"episode-{episode_id}",style_profile=style_profile)
        STORE.record_render(episode_id,video,meta)
        STORE.finish_render_job(attempt_id,"complete")
        with lock:
            jobs[episode_id]={"status":"complete","quality":meta["quality"]};job_paths.pop(episode_id,None)
    except Exception as exc:
        from subprocess import SubprocessError
        message=str(exc)[:450] if isinstance(exc,(ValueError,WorkflowError,ImportError)) and not isinstance(exc,SubprocessError) else "Local video render failed; check Blender/FFmpeg and the configured narration engine."
        STORE.log("renderer","render","error",message,episode_id)
        STORE.finish_render_job(attempt_id,"failed")
        with lock:
            jobs[episode_id]={"status":"failed","error":message};job_paths.pop(episode_id,None)

@app.post("/api/episodes/{episode_id}/render")
def render(episode_id:int,payload:dict):
    e=STORE.get_episode(episode_id)
    preview=payload.get("preview",True) is not False
    provider=payload.get("voice_provider","local")
    style_profile=payload.get("style_profile","legacy")
    world=world_story.plan_for(e)
    if world:
        if style.needs_ok(e):raise WorkflowError("Read and approve this exact World Story script before filming.")
        style_profile="world_story";provider="world_edge"
        if not remote_queue:raise WorkflowError("World Story filming requires the updated PC worker.")
        if not world_pipeline.status()["worker"]["renderer"]:raise WorkflowError("The free World Story renderer is not connected.")
        if world_story.needs_current_renderer(world) and remote_queue.look()<remote_render.WARDROBE_LOOK:raise WorkflowError("Update the PC worker to film this script’s selected wardrobe or shared studio set.")
    elif style_profile=="world_story" or provider=="world_edge":raise WorkflowError("Choose a World Story script first.")
    if style_profile not in ("legacy","low_poly","world_story"):raise WorkflowError("Choose a supported render style.")
    if provider not in ("local","elevenlabs","kokoro","pocket","world_edge"):raise WorkflowError("Choose a narration provider.")
    if remote_queue and provider not in remote_queue.providers():raise WorkflowError("Start the PC render worker with this voice installed first.")
    if provider=="elevenlabs" and not voice_configured():raise WorkflowError("Configure and authorise ElevenLabs first. No credits used.")
    if not remote_queue and provider=="pocket" and not pocket_status().get("configured"):raise WorkflowError("Install local Pocket TTS voice assets first; no paid calls made.")
    if not remote_queue and provider=="kokoro" and not kokoro_status()["configured"]:raise WorkflowError("Install local Kokoro voice assets first; no paid calls made.")
    if e["render"] and (preview or e["approval"] or e["render"].get("metadata",{}).get("quality")!="preview"):raise WorkflowError("This episode already has a render. Create a revised episode to render again.")
    cast=character_library.cast_for(STORE,episode_id)
    if cast and style_profile not in ("low_poly","world_story"):raise WorkflowError("Pinned cast requires low-poly renderer.")
    if style_profile=="low_poly":
        from studio.render import normalise_storyboard
        if not e.get("storyboard"):raise WorkflowError("Plan an episode first.")
        from studio.render_job import build_story
        normalise_storyboard(build_story(e,cast,"low_poly"),style_profile="low_poly")
    STORE.advance(episode_id,"render_handoff")
    with lock:
        if any(j["status"]=="running" for j in jobs.values()):raise WorkflowError("A rendering job is already running.")
        quality="preview" if preview else "full"
        attempt_id=STORE.start_render_job(episode_id,quality,provider)
        jobs[episode_id]={"status":"running","quality":quality,"voice_provider":provider}
    if remote_queue:
        remote_queue.add(attempt_id,episode_id,preview,provider,style_profile)
        return {"status":"running","quality":quality,"style_profile":style_profile,"waiting_for":"pc_worker"}
    try:
        thread=threading.Thread(target=do_render,args=(episode_id,preview,provider,attempt_id,style_profile),daemon=True)
        thread.start()
    except RuntimeError:
        STORE.finish_render_job(attempt_id,"failed")
        with lock:jobs[episode_id]={"status":"failed","quality":quality,"error":"Could not start local rendering thread."}
        raise WorkflowError("Could not start local rendering thread; retry when ready.") from None
    return {"status":"running","quality":quality,"style_profile":style_profile}

@app.get("/api/episodes/{episode_id}/video")
def video(episode_id:int):
    e=STORE.get_episode(episode_id);r=e.get("render")
    if not r:raise HTTPException(404,"No rendered video.")
    path=(STORE.render_root/r["path"]).resolve()
    if not path.is_relative_to(STORE.render_root) or not path.is_file() or path.stat().st_size!=r["bytes"]:raise HTTPException(404,"Render unavailable.")
    return FileResponse(path,media_type="video/mp4")

media_derivative_slots=threading.BoundedSemaphore(2)
media_derivative_lock=threading.RLock()
media_derivative_active=set()

def _video_duration(episode_id):
    r=STORE.get_episode(episode_id).get("render") or {}
    duration=(r.get("video_probe") or {}).get("duration_seconds")
    if type(duration) not in (int,float) or not math.isfinite(duration) or not 0<duration<=600:
        raise HTTPException(404,"Verified video duration unavailable.")
    return float(duration)

def _made_from(episode_id,name,*options):
    """Verified video derivatives, bounded native threads, exact artifact cache and duplicate-request protection."""
    e=STORE.get_episode(episode_id);r=e.get("render")
    if not r:raise HTTPException(404,"No rendered video.")
    path=(STORE.render_root/r["path"]).resolve()
    if not path.is_relative_to(STORE.render_root) or not path.is_file() or path.stat().st_size!=r["bytes"]:raise HTTPException(404,"Render unavailable.")
    sha=str(r.get("sha256",""))
    if not re.fullmatch(r"[a-f0-9]{64}",sha):raise HTTPException(404,"Video verification receipt unavailable.")
    out=path.with_name(sha[:16]+"-"+name)
    if out.is_file() and out.stat().st_size>0:return out
    key=str(out)
    with media_derivative_lock:
        if key in media_derivative_active:raise HTTPException(503,"This video preview is being prepared.",headers={"Retry-After":"2"})
        media_derivative_active.add(key)
    acquired=False;part=path.with_name(f"part-{secrets.token_hex(4)}-{name}")
    try:
        acquired=media_derivative_slots.acquire(timeout=3)
        if not acquired:raise HTTPException(503,"Video preview processor busy.",headers={"Retry-After":"3"})
        if out.is_file() and out.stat().st_size>0:return out
        fmt=["-pix_fmt","yuvj420p"] if name.endswith(".jpg") else []
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-threads","1","-filter_threads","1","-filter_complex_threads","1","-i",str(path),*options,*fmt,"-threads","1",str(part)],timeout=90,check=True,capture_output=True)
        if not part.is_file() or not part.stat().st_size:raise OSError("No preview bytes generated.")
        part.replace(out);return out
    except (OSError,subprocess.SubprocessError):
        raise HTTPException(404,"Not available for this video.") from None
    finally:
        part.unlink(missing_ok=True)
        if acquired:media_derivative_slots.release()
        with media_derivative_lock:media_derivative_active.discard(key)

def _derived(path,media_type):
    # The URL may remain the same when a preview is replaced by a full version.
    return FileResponse(path,media_type=media_type,headers={"Cache-Control":"private, max-age=60"})

@app.get("/api/episodes/{episode_id}/poster.jpg")
def poster(episode_id:int):
    duration=_video_duration(episode_id)
    return _derived(_made_from(episode_id,"poster.jpg","-ss",f"{min(1.,duration*.3):.3f}","-frames:v","1","-vf","scale=360:-2","-q:v","4"),"image/jpeg")

@app.get("/api/episodes/{episode_id}/clip.mp4")
def clip(episode_id:int):
    return _derived(_made_from(episode_id,"clip.mp4","-an","-vf","fps=12,scale=240:-2","-c:v","libx264","-preset","veryfast","-crf","30","-pix_fmt","yuv420p","-movflags","+faststart"),"video/mp4")

@app.get("/api/episodes/{episode_id}/strip.jpg")
def filmstrip(episode_id:int):
    length=_video_duration(episode_id)
    return _derived(_made_from(episode_id,"strip.jpg","-vf",f"fps={20/length:.5f},scale=72:-2,tile=20x1","-frames:v","1","-q:v","5"),"image/jpeg")

@app.get("/api/episodes/{episode_id}/still.jpg")
def still(episode_id:int,at:float=0):
    length=_video_duration(episode_id)
    tenth=int(max(0,min(max(0,length-.05),at if math.isfinite(at) else 0))*2)*5
    return _derived(_made_from(episode_id,f"still-{tenth}.jpg","-ss",f"{tenth/10:.1f}","-frames:v","1","-vf","scale=300:-2","-q:v","4"),"image/jpeg")

@app.get("/api/episodes/{episode_id}/wave.png")
def waveform(episode_id:int):
    return _derived(_made_from(episode_id,"wave.png","-filter_complex","[0:a]aformat=channel_layouts=mono,showwavespic=s=1440x72:colors=#ff3d9a:scale=sqrt[out]","-map","[out]","-frames:v","1"),"image/png")

@app.post("/api/episodes/{episode_id}/approve")
def approve(episode_id:int,payload:dict):return STORE.approve(episode_id,payload.get("decision"),payload.get("notes",""))

@app.post("/api/episodes/{episode_id}/reopen")
def reopen(episode_id:int):
    """Change your mind after approving or binning."""
    STORE.reopen(episode_id)
    return {"status":"waiting_for_you"}

@app.post("/api/episodes/{episode_id}/schedule")
def schedule(episode_id:int,payload:dict):return STORE.schedule(episode_id,payload.get("when"),payload.get("platforms"))

@app.post("/api/metrics")
def metrics(payload:dict):
    # The UI cannot grant itself authenticated platform status or earn fake milestone XP.
    safe={k:payload[k] for k in ("platform","external_post_id","episode_id","observed_at","views","likes","comments","shares") if k in payload}
    safe["source"]="manual"
    return STORE.record_metrics(safe)

@app.post("/api/autopilot")
def autopilot_settings(payload:dict):return autopilot.configure(STORE,payload)

def run_daily(force=False):
    if style.read().get("world_story_enabled"):
        return {"status":"world_story_selected","say":"World Story uses the PC writer and approved scripts. No clay draft was created."}
    with daily_lock:
        result=autopilot.run(STORE,force)
    if result and result.get("status")=="ready":
        ident=result["episode_id"];e=STORE.get_episode(ident)
        if not e["render"]:
            try:
                from studio.render_job import build_story,DEX_ASSET
                cast=character_library.cast_for(STORE,ident)
                if not cast:
                    # Cast only if a real approved version exists and the planned
                    # scene vocabulary is compatible with the native renderer.
                    if any(x["status"]=="approved" for x in character_library.list_characters(STORE)["characters"]):
                        from studio.render import normalise_storyboard
                        preferred=character_library.recommend(STORE,ident)
                        normalise_storyboard(build_story(e,{"character_id":preferred["id"]},"low_poly"),style_profile="low_poly")
                        with lock:cast=character_library.assign(STORE,ident,preferred["id"])
                if result.get("render_preview"):
                    available=narration_providers()
                    provider=next((p for p in ("pocket","kokoro") if p in available),None)
                    if not provider:raise WorkflowError("Natural local narration unavailable; draft remains ready for review.")
                    render(ident,{"preview":True,"voice_provider":provider,"style_profile":"low_poly" if cast or not DEX_ASSET.is_file() else "legacy"})
                    autopilot._record(STORE,result["day"],"render_started",ident,"Preview render queued for owner review.")
            except (WorkflowError,ValueError) as exc:
                STORE.log("renderer","daily_preview","blocked",str(exc)[:400],ident)
                result["preview_blocker"]=str(exc)[:400]
    return result or {"status":"no_due_work"}

@app.post("/api/run-daily")
def daily():return run_daily(force=True)

@app.get("/api/episodes/{episode_id}/publication-plan")
def publication_plan(episode_id:int):return publishing.plan(STORE.get_episode(episode_id))

@app.post("/api/run-due")
def run_due():return STORE.run_due()

def _dispatch_world():
    if not remote_queue or "world_edge" not in remote_queue.providers() or not world_pipeline.status()["worker"]["renderer"]:
        return "Waiting for the free PC renderer."
    ident=world_story.eligible(STORE,style,wardrobe_ready=remote_queue.look()>=remote_render.WARDROBE_LOOK)
    if not ident:return "No approved World Story is waiting for the render slot."
    try:render(ident,{"preview":False,"voice_provider":"world_edge","style_profile":"world_story"})
    except WorkflowError as exc:
        STORE.log("renderer","world_story_queue","blocked",str(exc)[:240],ident)
        raise
    return "Approved World Story queued."

def _legacy_production():
    if style.read().get("world_story_enabled"):
        return "Clay automation paused while World Story is selected; existing records preserved."
    if production.enabled():
        return production.tick(STORE,narration_providers() if os.getenv("STUDIO_FILM")=="worker" else [],render,lambda e:bool(world_story.plan_for(e)) or _awaiting_writer(e) or style.needs_ok(e))
    run_daily()
    return "Clay daily workflow checked."

async def scheduler():
    n=0
    while True:
        # A failed research/render step must not suppress unrelated checks.
        for name,work in (("due",STORE.run_due),("goal",world_pipeline.goal_receipt),
                          ("world_dispatch",_dispatch_world),("legacy_production",_legacy_production),
                          ("publishing",lambda:social_queue.run(STORE,poll=n%30==1))):
            await asyncio.to_thread(runtime_checks.call,name,work)
        n+=1
        await asyncio.sleep(30)

if remote_queue:remote_queue.mount(app)

def _push_tick():
    if not SECRET or not push.available():return "Phone notifications unavailable."
    if not push_store.has_devices():return "No opted-in notification device."
    push_store.tick(world_pipeline.alerts())
    return "Notification queue checked."

async def push_loop():
    while True:
        await asyncio.to_thread(runtime_checks.call,"phone_push",_push_tick)
        await asyncio.sleep(30)

@app.on_event("startup")
async def start():
    global scheduler_task,push_task
    # One local Storyline host owns the render slot. Persisted unfinished work
    # is an interrupted attempt unless its artifact was already registered.
    if not any(j.get("status")=="running" for j in jobs.values()):
        await asyncio.to_thread(remote_queue.restore if remote_queue else STORE.recover_render_jobs)
    scheduler_task=asyncio.create_task(scheduler())
    if SECRET:push_task=asyncio.create_task(push_loop())

@app.on_event("shutdown")
async def stop():
    if scheduler_task:scheduler_task.cancel()
    if push_task:push_task.cancel()

if __name__=="__main__":
    import uvicorn
    host=os.getenv("STUDIO_HOST","127.0.0.1")
    if host not in ("127.0.0.1","localhost","::1") and len(SECRET)<16:
        raise SystemExit("Set STUDIO_PASSWORD (at least 16 characters) and use TLS before exposing Studio beyond localhost.")
    uvicorn.run(app,host=host,port=int(os.getenv("STUDIO_PORT","8765")),access_log=False)
