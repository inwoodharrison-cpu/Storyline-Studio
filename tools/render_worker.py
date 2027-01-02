"""Run on the owner's PC: render jobs queued on the hosted Storyline site.

Usage: python tools/render_worker.py  (reads worker-config.json beside server.py)
"""
import re
import base64, hashlib, importlib, json, os, shutil, subprocess, sys, tempfile, threading, time, traceback, urllib.error, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CONFIG = ROOT / "worker-config.json"
LOOK = 4  # World Story verified upload + renewable writer lease protocol


def load_config():
    config = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    url = config["url"].rstrip("/")
    if not url.startswith("https://") and not url.startswith("http://127.0.0.1"):
        raise SystemExit("The site address must start with https://")
    return url, config["password"], config.get("path", [])


def request(url, password, data=None, content_type=None, timeout=60):
    headers = {"Authorization": "Basic " + base64.b64encode(f"studio:{password}".encode()).decode()}
    if content_type:
        headers["Content-Type"] = content_type
    if hasattr(data,"content_length"):
        headers["Content-Length"]=str(data.content_length)
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=timeout) as response:
        return json.load(response)


def providers():
    found = []
    from studio.render import _has_flite
    for name, module in (("pocket", "studio.pocket_voice"), ("kokoro", "studio.kokoro_voice")):
        try:
            if __import__(module, fromlist=["status"]).status().get("configured"):
                found.append(name)
        except Exception:
            pass
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg and _has_flite(ffmpeg):
        found.append("local")
    if not shutil.which("blender"):found=[]
    try:
        from studio.world_render import available
        if available():found.append("world_edge")
    except Exception:pass
    return found


def world_capabilities():
    try:
        from studio.world_render import available
        renderer=bool(available())
    except Exception:renderer=False
    try:
        from studio.ollama_edit import model
        writer=bool(model())
    except Exception:writer=False
    return {"writer":writer,"renderer":renderer,"protocol":2,"briefs":True,"topics":True}


def world_heartbeat(url,password):
    while True:
        try:request(f"{url}/api/worker/world-story/heartbeat",password,json.dumps(world_capabilities()).encode(),"application/json",timeout=20)
        except Exception:pass
        time.sleep(45)


def run_world_writer(url,password):
    caps=world_capabilities()
    try:info=request(f"{url}/api/worker/world-story/claim",password,json.dumps(caps).encode(),"application/json")
    except urllib.error.HTTPError as exc:
        if exc.code==404:return False # older server
        raise
    task=info.get("task")
    if not task:return False
    history=[];shortlist={}
    lease=task.get("lease_id")
    stop_renew,expired=threading.Event(),threading.Event()
    def renew():
        while not stop_renew.wait(60):
            try:
                state=request(f"{url}/api/worker/world-story/{task['token']}/renew",password,json.dumps({"lease_id":lease}).encode(),"application/json",timeout=20)
                if state.get("ok") is not True:expired.set();return
            except urllib.error.HTTPError as exc:
                if 400<=exc.code<500 and exc.code not in (408,429):expired.set();return
            except (urllib.error.URLError,TimeoutError,OSError,ValueError):
                pass  # transient loss; server will ultimately decide lease validity
    if lease:threading.Thread(target=renew,daemon=True).start()
    try:
        from studio.world_story import generate,generate_revision
        from studio.ollama_edit import _generate
        tell(url,password)("writer","Writing a World Story")
        writers_log("Developing owner’s original World Story brief." if task.get("brief") else "Writing a new rule-based World Story and word-timed shots.")
        ask=lambda p:_generate(p,think=True,temperature=.65,num_predict=6500)
        review=lambda p:_generate(p,think=False,temperature=.2,num_predict=550)
        plan=generate_revision(ask,task["revision"],review) if task.get("revision") else generate(ask,task.get("recent",[]),review,history,brief=task.get("brief"),learning=task.get("learning",[]),research=task.get("research",{}),shortlist=shortlist if task.get("shortlist_required") else None)
        payload={"plan":plan,"history":history,"shortlist":shortlist}
    except Exception as exc:
        payload={"error":f"World Story writer: {str(exc)[:190]}","history":history,"shortlist":shortlist}
    try:
        if expired.is_set():
            writers_log("World Story writer lease expired; old result not submitted.")
        else:
            if lease:payload["lease_id"]=lease
            request(f"{url}/api/worker/world-story/{task['token']}",password,json.dumps(payload).encode(),"application/json")
    except urllib.error.HTTPError as exc:
        writers_log(f"World Story submission rejected ({exc.code}); no script accepted.")
    finally:stop_renew.set()
    WROTE[0]+=1
    return True


class MultipartBody:
    """Re-open the finished video for each HTTP retry; never hold it all in RAM."""
    def __init__(self,head,video,tail):
        self.head,self.video,self.tail=head,Path(video),tail
        self.content_length=len(head)+self.video.stat().st_size+len(tail)
    def __iter__(self):
        yield self.head
        with self.video.open("rb") as f:
            for chunk in iter(lambda:f.read(1024*1024),b""):yield chunk
        yield self.tail


def multipart(meta, video):
    boundary=uuid.uuid4().hex
    head=(f'--{boundary}\r\nContent-Disposition: form-data; name="meta"\r\n\r\n{json.dumps(meta)}\r\n'
          f'--{boundary}\r\nContent-Disposition: form-data; name="video"; filename="episode.mp4"\r\n'
          f'Content-Type: video/mp4\r\n\r\n').encode()
    return MultipartBody(head,video,f"\r\n--{boundary}--\r\n".encode()),f"multipart/form-data; boundary={boundary}"


UPLOAD_FILE="upload-ready.json"
MAX_UPLOAD_RETRIES=6


def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()


def job_signature(job):
    return hashlib.sha256(json.dumps({k:job.get(k) for k in ("attempt_id","episode_id","preview","style_profile","voice_provider","story")},sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()


def save_upload(out,receipt):
    p=Path(out)/UPLOAD_FILE
    temp=p.with_suffix(".part")
    with temp.open("w",encoding="utf8") as f:
        json.dump(receipt,f,allow_nan=False);f.flush();os.fsync(f.fileno())
    os.replace(temp,p)


def prepare_upload(job,out,video,meta):
    out=Path(out).resolve();video=Path(video).resolve()
    if not video.is_relative_to(out) or not video.is_file():raise ValueError("Finished video is not in its attempt folder")
    meta=dict(meta)
    sha=file_sha(video);size=video.stat().st_size
    meta["upload_receipt"]={"attempt_id":job["attempt_id"],"sha256":sha,"bytes":size}
    receipt={"version":1,"signature":job_signature(job),"attempt_id":job["attempt_id"],"episode_id":job["episode_id"],
             "filename":str(video.relative_to(out)),"sha256":sha,"bytes":size,"meta":meta,"retries":0,"next_retry_at":0}
    save_upload(out,receipt)
    return receipt


def load_upload(job,out):
    out=Path(out).resolve()
    p=out/UPLOAD_FILE
    if not p.exists():return None
    receipt=json.loads(p.read_text(encoding="utf8"))
    if receipt.get("signature")!=job_signature(job) or receipt.get("attempt_id")!=job["attempt_id"]:
        raise ValueError("Saved output belongs to a different approved attempt; retained locally")
    video=(out/receipt["filename"]).resolve()
    if not video.is_relative_to(out) or not video.is_file() or video.stat().st_size!=receipt["bytes"] or (receipt.get("next_retry_at",0)<=time.time() and file_sha(video)!=receipt["sha256"]):
        raise ValueError("Saved output is missing or changed; retained evidence, no automatic rerender")
    if receipt.get("meta",{}).get("upload_receipt")!={"attempt_id":job["attempt_id"],"sha256":receipt["sha256"],"bytes":receipt["bytes"]}:
        raise ValueError("Saved upload receipt is inconsistent")
    return receipt


def attempt_status(url,password,job):
    try:return request(f"{url}/api/worker/job/{job['attempt_id']}/status",password,timeout=40)
    except urllib.error.HTTPError as exc:
        if exc.code==404:return {"status":"unknown"}
        raise


def deferred(out,receipt):
    receipt["retries"]=int(receipt.get("retries",0))+1
    receipt["next_retry_at"]=time.time()+min(300,15*2**min(5,receipt["retries"]-1))
    save_upload(out,receipt)
    return False


def upload_saved(url,password,job,out,receipt):
    """Retry transport only. Reconcile a lost acknowledgement using the exact hash."""
    video=Path(out)/receipt["filename"]
    if receipt.get("next_retry_at",0)>time.time():return False
    base=f"{url}/api/worker/job/{job['attempt_id']}"
    def accept(state):
        if state.get("status")=="complete":
            if state.get("registered_sha256")==receipt["sha256"]:
                print("Verified uploaded video on the site.",flush=True);keep_copy(job,video);return True
            print("Site completed a different or missing artifact; local file retained for review.",flush=True);return True
        if state.get("status") in ("failed","interrupted"):
            print("Site attempt is no longer running; completed local video retained.",flush=True);return True
        return None
    try:
        status=attempt_status(url,password,job)
        done=accept(status)
        if done is not None:return done
        if status.get("status")!="running":
            print("Cannot reconcile pending upload yet; local video retained.",flush=True)
            return deferred(out,receipt)
        if receipt.get("retries",0)>=MAX_UPLOAD_RETRIES:
            request(base+"/fail",password,json.dumps({"error":"Verified output retained on PC; upload retries exhausted. Review before retry."}).encode(),"application/json")
            return True
        body,ctype=multipart(receipt["meta"],video)
        result=request(base+"/result",password,body,ctype,timeout=900)
        done=accept(result)
        if done is not None:return done
        return deferred(out,receipt)
    except urllib.error.HTTPError as exc:
        if exc.code==401:raise
        try:
            status=attempt_status(url,password,job);done=accept(status)
            if done is not None:return done
            if 400<=exc.code<500 and exc.code not in (404,408,429) and status.get("status")=="running":
                request(base+"/fail",password,json.dumps({"error":f"Upload rejected ({exc.code}); verified local output retained."}).encode(),"application/json")
                print(f"Upload rejected ({exc.code}); retained local video.",flush=True)
                return True
        except urllib.error.HTTPError as check:
            if check.code==401:raise
        except (urllib.error.URLError,TimeoutError,OSError,ValueError):pass
        return deferred(out,receipt)
    except (urllib.error.URLError,TimeoutError,OSError,ValueError):
        # The server might have committed while the response was lost.
        try:
            done=accept(attempt_status(url,password,job))
            if done is not None:return done
        except urllib.error.HTTPError as exc:
            if exc.code==401:raise
        except (urllib.error.URLError,TimeoutError,OSError,ValueError):pass
        return deferred(out,receipt)


def run_job(url, password, job):
    from studio.render_job import render_story
    work = ROOT / "data" / "worker"
    out = work / f"job-{job['attempt_id']}"
    out.mkdir(parents=True, exist_ok=True)
    try:receipt=load_upload(job,out)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        request(f"{url}/api/worker/job/{job['attempt_id']}/fail",password,json.dumps({"error":str(exc)[:450]}).encode(),"application/json")
        return True
    if receipt is not None:return upload_saved(url,password,job,out,receipt)
    print(f"Rendering episode {job['episode_id']}...", flush=True)
    finished, begun = threading.Event(), time.time() - 2

    def send(stage, done=0, total=0, picture=None):
        try:
            payload = {"stage": stage, "frames_rendered": done, "frames_total": total}
            if picture:
                payload["frame"] = picture
            request(f"{url}/api/worker/job/{job['attempt_id']}/progress", password,
                    json.dumps(payload).encode(), "application/json")
        except Exception:
            pass  # progress is cosmetic; the render carries on

    def report():
        while not finished.wait(8):
            try:
                found = max((f for f in out.glob(".episode-work-*/render.json") if f.stat().st_mtime > begun), key=lambda f: f.stat().st_mtime, default=None)  # not one left by an attempt that was stopped
                if not found:
                    send("Recording the voice and matching the mouths")
                    continue
                task = json.loads(found.read_text(encoding="utf8"))
                frames = sorted(Path(task["frames_dir"]).glob("frame_*.png"))
                if PAUSE.exists():
                    send("Paused while you use your PC" if EFFORT["now"] == "away" else "Paused", len(frames), sum(int(s["frames"]) for s in task["scenes"]))
                    continue
                total = sum(int(s["frames"]) for s in task["scenes"])
                if len(frames) >= total:
                    send("Adding sound and captions, then checking the video", total, total)
                    continue
                # The second newest frame is certainly finished being written.
                newest = sorted(frames[-400:], key=lambda f: f.stat().st_mtime)
                send(f"Filming {len(task['scenes'])} pictures" if len(task["scenes"]) > 7 else "Filming", len(frames), total, thumbnail(newest[-2]) if len(frames) > 1 else None)
            except Exception:
                pass

    if job.get("style_profile")!="world_story":threading.Thread(target=report, daemon=True).start()
    os.environ["STORYLINE_SCENE_STORE"] = str(work / "scene-store")
    os.environ.update(STORYLINE_CREWS=CREWS.get(EFFORT["now"], "1"), STORYLINE_REST=REST.get(EFFORT["now"], "0"), STORYLINE_PAUSE=str(PAUSE), STORYLINE_RENDER_TIMEOUT="172800")
    try:
        if job.get("style_profile")=="world_story":
            from studio.world_render import render_world
            def on_progress(stage,done,total,picture_path=None):
                send(stage,done,total,thumbnail(Path(picture_path)) if picture_path else None)
            while True:
                while PAUSE.exists():
                    send("Paused while you use your PC");time.sleep(5)
                try:
                    video,meta=render_world(job["story"]["world_plan"],out,preview=job["preview"],progress=on_progress,pause=PAUSE)
                    from studio.world_story import digest
                    meta["renderer"]["approved_plan_sha256"]=digest(job["story"]["world_plan"])
                    break
                except RuntimeError as exc:
                    if "paused" not in str(exc).lower() and not PAUSE.exists():raise
                    send("Paused while you use your PC")
        else:
            video, meta = render_story(job["story"], out, preview=job["preview"], voice_provider=job["voice_provider"],
                                       checkpoint_root=work / "checkpoints" / str(job["attempt_id"]),
                                       style_profile=job["style_profile"])
        receipt=prepare_upload(job,out,video,meta)
    except Exception as exc:
        traceback.print_exc()
        body = json.dumps({"error": f"PC render failed: {exc}"[:450]}).encode()
        request(f"{url}/api/worker/job/{job['attempt_id']}/fail", password, body, "application/json")
        return True
    finally:
        finished.set()
    send("Uploading to the site")
    return upload_saved(url,password,job,out,receipt)


def thumbnail(frame):
    """A small picture of the newest frame, so the site can show filming live."""
    try:
        data = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-vf", "scale=270:-2",
                               "-frames:v", "1", "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "5", "-"],
                              capture_output=True, timeout=30, check=True).stdout
        return base64.b64encode(data).decode() if 0 < len(data) < 120000 else None
    except (OSError, subprocess.SubprocessError):
        return None


def keep_copy(job, video):
    """A copy in an easy place, to open in a video editor if you want to tweak it."""
    try:
        title = re.sub(r"[^A-Za-z0-9 ]+", "", str(job["story"].get("title") or ""))[:50].strip()
        folder = ROOT / "Finished videos"
        folder.mkdir(exist_ok=True)
        shutil.copy2(video, folder / f"Video {job['episode_id']} {title}.mp4")
    except OSError as exc:
        print(f"Could not keep a copy: {exc}", flush=True)


def writers_log(message):
    """Show and keep what the writer and reviewer are doing."""
    line = f"{time.strftime('%H:%M')} {message}"
    print(line, flush=True)
    path = ROOT / "data" / "worker" / "writers-room.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_text(encoding="utf8").splitlines()[-300:] if path.is_file() else []
    path.write_text("\n".join([*old, line]) + "\n", encoding="utf8")


PAUSE = ROOT / "data" / "worker" / "paused"  # while this file is there every camera stops between two frames
EFFORT = {"now": "away"}  # the owner's choice on the site
CREWS, REST = {"away": "2", "gentle": "1", "full": "3"}, {"gentle": ".6"}  # three cameras film 828 frames in about 12 minutes
AWAY = 300  # seconds without a touch before the PC counts as free


def untouched():
    """Seconds since anybody used this PC. A game or a film filling the screen counts as using it, pad or no pad."""
    if os.name != "nt":
        return 1e9
    import ctypes
    from ctypes import wintypes

    class Last(ctypes.Structure):
        _fields_ = [("size", wintypes.UINT), ("time", wintypes.DWORD)]
    last, state = Last(ctypes.sizeof(Last), 0), ctypes.c_int(0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(last))
    if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0 and state.value in (2, 3, 4):
        return 0
    ctypes.windll.kernel32.GetTickCount.restype = wintypes.DWORD
    return ((ctypes.windll.kernel32.GetTickCount() - last.time) & 0xFFFFFFFF) / 1000


def must_wait(effort, idle):
    return effort == "off" or effort == "away" and idle < AWAY


def guard(url, password):
    """Watches whether the owner is at the PC, and stops or starts everything heavy within a few seconds."""
    asked = 0
    while True:
        try:
            if time.time() - asked > 20:
                asked = time.time()
                EFFORT["now"] = request(f"{url}/api/worker/effort", password)["effort"]
        except Exception:
            pass
        try:
            wait = must_wait(EFFORT["now"], untouched())
            if wait and not PAUSE.exists():
                PAUSE.parent.mkdir(parents=True, exist_ok=True)
                PAUSE.write_text("paused")
                print("Paused: you are using this PC." if EFFORT["now"] == "away" else "Paused from the site.", flush=True)
            elif not wait and PAUSE.exists():
                PAUSE.unlink(missing_ok=True)
                print("Carrying on.", flush=True)
        except OSError:
            pass
        time.sleep(3)


CARD = threading.Lock()  # one job at a time on the graphics card: filming, or writing with the big model
WROTE = [0]  # scripts and changes finished since this window opened
IDLE = {"since": 0.}
RESTING = threading.Event()  # set while the writer has nothing in front of them
CAMERA = threading.Event()  # set while filming wants or has the card
NOW = {}  # what the agents on this PC are doing, sent to the factory floor


def tell(url, password):
    """A way for the agents to say what they are doing the moment it changes."""
    def at(agent, doing):
        NOW.update(agent=agent, doing=doing)
        try:
            request(f"{url}/api/worker/alive", password, json.dumps(NOW).encode(), "application/json", timeout=20)
        except Exception:
            pass  # only a sign on the floor
    return at


def run_edit(url, password):
    """Write or change something, telling the site every minute that this PC is still at it."""
    finished = threading.Event()

    def still_here():
        while not finished.wait(45):
            try:
                request(f"{url}/api/worker/alive", password, json.dumps(NOW).encode(), "application/json")
            except Exception:
                pass
    threading.Thread(target=still_here, daemon=True).start()
    try:
        _edit(url, password)
    finally:
        finished.set()
        NOW.clear()


def desk_work(url, password, turn):
    """The researcher never stops: a new search and new ideas while the camera has the graphics card."""
    from studio import ideas, trends
    from studio.ollama_edit import quick, _taste
    ideas.note, ideas.at = writers_log, tell(url, password)
    job = request(f"{url}/api/worker/research", password)
    _taste({"orders": job.get("orders"), "style": job.get("style")})
    ideas.at("research", "Watching what is popular")
    try:
        query, seen = trends.browse(turn)
    except Exception as exc:
        query, seen = "", []
        print(f"Research search failed: {exc}", flush=True)
    ideas.at("analytics", "Comparing views")
    words = trends.popular(trends.look())
    if not CAMERA.is_set():
        found = []  # the card is free again, so go back to writing
    else:
        found = ideas.research(quick, seen[:8], job["used"], words)
        options = found + [(r["thing"], r["mistake"], r["world"]) for r in job["unmarked"]]
        marks = ideas.reason(quick, options, think=False) if options and CAMERA.is_set() else [None] * len(options)
        found = [{"thing": t, "mistake": m, "world": w, "mark": mark} for (t, m, w), mark in zip(options, marks)]
    body = json.dumps({"ideas": found, "videos": seen[:5], "search": query}).encode()
    new = request(f"{url}/api/worker/research", password, body, "application/json")["new"]
    writers_log(f"Research: searched '{query}', {len(seen)} videos seen, {new} new ideas banked.")


WRITERS = ("things", "steps", "chains", "ideas", "trends", "ollama_edit")  # reloaded in this order


def newest():
    return max((p.stat().st_mtime for n in WRITERS if (p := ROOT / "studio" / f"{n}.py").exists()), default=0)


def fresh_rules(since):
    """Pick up changed writing rules without stopping a film that is being made."""
    now = newest()
    if now > since:
        for name in WRITERS:
            if module := sys.modules.get(f"studio.{name}"):
                importlib.reload(module)
        writers_log("The writers have picked up their new instructions.")
    return now


def answer_questions(url, password):
    """Jarvis passes on what he cannot answer himself. Light enough to run while a film is being made."""
    from studio.ollama_edit import quick
    while True:
        try:
            for q in request(f"{url}/api/worker/questions", password)["questions"]:
                say = quick(q["prompt"], temperature=.3).get("say")
                request(f"{url}/api/worker/questions/{q['id']}", password, json.dumps({"say": say}).encode(), "application/json")
        except Exception:
            time.sleep(10)
        time.sleep(4)


def office(url, password, once=False):
    """Everyone who is not behind the camera, round the clock."""
    turn, rules = int(time.time() // 600), newest()
    while True:
        try:
            rules = fresh_rules(rules)
            if PAUSE.exists():
                time.sleep(5)
                continue
            if CAMERA.is_set() and EFFORT["now"] != "full":
                time.sleep(5)  # one heavy job at a time
                continue
            if RESTING.is_set() and time.time() - IDLE["since"] < 120:
                time.sleep(5)  # nothing to write: look again in two minutes, with the writer's memory given back
                continue
            if not CAMERA.is_set() and CARD.acquire(timeout=1):
                try:
                    run_edit(url, password)
                finally:
                    CARD.release()
            else:
                turn += 1
                desk_work(url, password, turn)
        except Exception as exc:
            print(f"The writers' room will try again shortly ({exc}).", flush=True)
            time.sleep(20)
        if once:
            return
        time.sleep(4)


def writers_turn(most=3, minutes=12):
    """Between two films the writer gets a proper go at the pile, so scripts do not queue up behind the camera."""
    RESTING.clear()
    start, stop = WROTE[0], time.time() + minutes * 60
    while time.time() < stop and WROTE[0] - start < most and not RESTING.wait(5):
        pass


def opening_line(url, password):
    """When the owner has no opening line yet, or asks for more, finding one comes before anything else."""
    job = request(f"{url}/api/worker/research", password)
    if job.get("openers") is None:
        return
    from studio import ideas
    from studio.ollama_edit import _taste, ask
    _taste({"orders": job.get("orders"), "style": job.get("style")})
    rows = ideas.openers(ask, job["openers"])
    if rows:
        request(f"{url}/api/worker/openers", password, json.dumps({"openers": rows}).encode(), "application/json")


def _edit(url, password):
    if run_world_writer(url,password):return
    from studio import ideas
    ideas.note, ideas.at = writers_log, tell(url, password)
    try:
        opening_line(url, password)
    except Exception as exc:
        print(f"No opening line yet: {exc}", flush=True)
    from studio.ollama_edit import model, rewrite
    try:
        writer = 2 if model() else 0
    except Exception:
        writer = 0
    edit = request(f"{url}/api/worker/edit?writer={writer}", password)["edit"]
    RESTING.clear() if edit and edit["id"] != "ideas" and not str(edit["id"]).startswith("sharpen-") else RESTING.set()
    if not edit:
        from studio.ollama_edit import rest
        if time.time() - IDLE["since"] > 110:
            rest()
        IDLE["since"] = time.time()
        return
    if edit["id"] == "ideas":
        from studio.ollama_edit import brainstorm
        try:
            print("Thinking of the next video...", flush=True)
            idea = brainstorm(edit["used"], edit.get("learned"), edit.get("bank") or ())
            from studio.trends import look
            body = json.dumps({"idea": idea, "research": look()[:5]}).encode()
            request(f"{url}/api/worker/edit/ideas", password, body, "application/json")
        except Exception as exc:
            print(f"Could not think of a new idea yet: {exc}", flush=True)
        return
    print(f"Changing episode {edit['episode_id']}: {edit['request']}", flush=True)
    try:
        if edit.get("idea"):
            from studio.ollama_edit import write
            title, scenes = write(edit["idea"], edit["scenes"], edit.get("learned"))
            if edit["id"].startswith("sharpen-"):
                from studio.ollama_edit import ask
                old, new = (ideas.retell(ask, [s["narration"] for s in x])[0] for x in (edit["scenes"], scenes))
                writers_log(f"Script {edit['episode_id']}: the old one got {old:.1f}, the new one {new:.1f}.")
                if new < old + .4:
                    title, scenes = "", []
        elif edit.get("notes"):
            from studio.ollama_edit import revise
            title, scenes = revise(edit["title"], edit["scenes"], edit["notes"])
        else:
            title, scenes = rewrite(edit["title"], edit["scenes"], edit["request"])
        payload = {"title": title, "scenes": scenes}
    except Exception as exc:
        payload = {"error": f"Jarvis could not make that change (is Ollama running?): {exc}"[:300]}
    try:
        request(f"{url}/api/worker/edit/{edit['id']}", password, json.dumps(payload).encode(), "application/json")
    except urllib.error.HTTPError as exc:
        print(f"The change was rejected ({exc.code}).", flush=True)
    WROTE[0] += 1


def run_preview(url, password):
    """Picture a new character or set so the owner can approve it on the site."""
    item = request(f"{url}/api/worker/preview", password)["job"]
    if not item:
        return
    with tempfile.TemporaryDirectory() as folder:
        spec, png = Path(folder) / "item.json", Path(folder) / "preview.png"
        spec.write_text(json.dumps(item), encoding="utf8")
        subprocess.run([shutil.which("blender"), "-b", "--factory-startup", "--python", str(ROOT / "studio" / "preview.py"),
                        "--", str(spec), str(png)], timeout=600, check=True, capture_output=True)
        body = json.dumps({"png": base64.b64encode(png.read_bytes()).decode()}).encode()
    request(f"{url}/api/worker/preview/{item['id']}", password, body, "application/json")


def main(once=False):
    url, password, extra = load_config()
    os.environ["PATH"] = os.pathsep.join([*extra, os.environ.get("PATH", "")])
    missing = [t for t in ("ffmpeg", "ffprobe") if not shutil.which(t)]
    if missing:
        raise SystemExit("Missing on this PC: " + ", ".join(missing) + ". Run Setup-Render-Worker.bat again.")
    voices = ",".join(providers())
    if not shutil.which("blender") and "world_edge" not in voices:raise SystemExit("No configured renderer. Install Blender or run Setup-World-Story.bat.")
    if not voices:
        raise SystemExit("No narration voice is installed. Run Setup-Render-Worker.bat again.")
    print(f"Connected worker for {url} (voices: {voices}). Leave this window open.", flush=True)
    if once:
        office(url, password, True)
    else:
        threading.Thread(target=guard, args=(url, password), daemon=True).start()
        time.sleep(4)
        threading.Thread(target=office, args=(url, password), daemon=True).start()
        threading.Thread(target=answer_questions, args=(url, password), daemon=True).start()
        threading.Thread(target=world_heartbeat,args=(url,password),daemon=True).start()
    while True:
        try:
            voices=",".join(providers())
            job = request(f"{url}/api/worker/job?providers={voices}&look={LOOK}", password)["job"]
            if job and PAUSE.exists():
                job = None  # it keeps its place; the PC is being used
            if job:
                from studio.ollama_edit import rest
                CAMERA.set()  # the writer finishes the script in hand, then the camera has the card
                with CARD:
                    rest()
                    resolved=run_job(url, password, job)
                CAMERA.clear()
                if resolved:writers_turn()
            else:
                try:
                    if shutil.which("blender") and CARD.acquire(blocking=False):
                        try:
                            run_preview(url, password)
                        finally:
                            CARD.release()
                except subprocess.SubprocessError:
                    print("Could not picture a new set; will try again later.", flush=True)
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise SystemExit("Wrong password. Run Setup-Render-Worker.bat again.")
            print(f"Site returned {exc.code}; retrying.", flush=True)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            print(f"Cannot reach the site ({exc}); retrying.", flush=True)
        finally:
            CAMERA.clear()
        if once:
            return
        time.sleep(15)


if __name__ == "__main__":
    try:
        main("--once" in sys.argv)
    except SystemExit as stop:
        # Something you need to fix, so do not keep restarting.
        print(stop, flush=True)
        raise SystemExit(2 if stop.code else 0) from None
