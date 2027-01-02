"""Hand render jobs to the owner's PC when the host has no Blender.

Enabled with STUDIO_REMOTE_RENDER=1. The PC worker signs in with the same
studio password, polls for the single pending job, renders it, and uploads
the finished MP4. Nothing here publishes anything.
"""
import base64, binascii, hashlib, json, os, re, secrets, shutil, threading, time
from pathlib import Path

from fastapi import File, Form, HTTPException, Response, UploadFile

from studio import kit, style
from studio import character_library
from studio.engine import WorkflowError
from studio.render_job import build_story

PROVIDERS = ("pocket", "kokoro", "local", "world_edge")
MAX_VIDEO = 300 * 1024 * 1024
RESULT_PATH = re.compile(r"/api/worker/job/\d+/result")


AGENTS = ("research", "writer", "storyboard", "reviewer", "renderer", "scheduler", "publisher", "analytics")


def enabled():
    return os.getenv("STUDIO_REMOTE_RENDER", "0") == "1"


LOOK = 2  # legacy renderer compatibility
WORLD_LOOK = 3  # verified upload receipts and resumable transport
WARDROBE_LOOK = 4  # wardrobe-enabled renderer


class Queue:
    def __init__(self, store, data, jobs, lock):
        self.store, self.jobs, self.lock = store, jobs, lock
        self.upload_lock=threading.RLock()
        self.folder = Path(data) / "remote-jobs"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.frames = {}  # pictures filmed so far per episode, in memory only: [(frame number, jpeg)]
        self.pace = {}
        self.desk = {}  # what each agent on the PC is doing: {agent: (words, when)}

    def _worker(self):
        try:
            return json.loads((self.folder / "worker.json").read_text())
        except (OSError, ValueError):
            return {}

    def providers(self):
        """Voices the PC last reported. Jobs may queue while the PC is off."""
        return [p for p in self._worker().get("providers", []) if p in PROVIDERS]

    def last_seen_seconds(self):
        seen = self._worker().get("seen")
        return None if not seen else max(0, int(time.time() - seen))

    def look(self):
        value=self._worker().get("look",0)
        return value if type(value) is int else 0

    def heartbeat(self, providers, look=None):
        with self.lock:
            current=self.look() if look is None else look
            path=self.folder/"worker.json"; part=path.with_suffix(".part")
            part.write_text(json.dumps({"seen": time.time(), "providers": providers,"look":current}))
            os.replace(part,path)

    def doing(self, agent, words):
        if agent in AGENTS and isinstance(words, str):
            self.desk[agent] = (" ".join(words.split())[:60], time.time())

    def at_desk(self, within=240):
        """Only what was reported in the last few minutes; an old report is not work."""
        return {a: {"doing": w, "seconds": int(time.time() - t)} for a, (w, t) in self.desk.items() if time.time() - t < within}

    def add(self, attempt_id, episode_id, preview, provider, style_profile):
        spec = {"attempt_id": attempt_id, "episode_id": episode_id, "preview": preview,
                "voice_provider": provider, "style_profile": style_profile}
        path=self.folder/f"job-{attempt_id}.json"
        part=path.with_suffix(".part")
        part.write_text(json.dumps(spec))
        os.replace(part,path)

    def busy_episodes(self):
        return {ident for ident, job in self.jobs.items() if job.get("status") == "running"}

    def pending(self):
        """Specs still claimed in the database; stale files are removed."""
        with self.store.connect() as c:
            running={(r["id"],r["episode_id"]) for r in c.execute("SELECT id,episode_id FROM render_job_attempts WHERE status='running'")}
        found = []
        for path in sorted(self.folder.glob("job-*.json")):
            spec = json.loads(path.read_text())
            if (spec["attempt_id"],spec["episode_id"]) in running:
                found.append(spec)
            else:
                path.unlink(missing_ok=True)
        return found

    def restore(self):
        """After a restart, keep queued jobs; interrupt any others."""
        specs = self.pending()
        if specs:
            for spec in specs:
                self.jobs[spec["episode_id"]] = {"status": "running", "voice_provider": spec["voice_provider"],
                                                 "quality": "preview" if spec["preview"] else "full"}
        else:
            self.store.recover_render_jobs()

    def _spec(self, attempt_id):
        for spec in self.pending():
            if spec["attempt_id"] == attempt_id:
                return spec
        raise HTTPException(404, "No such pending render job.")

    def _done(self, spec, status, error=None):
        if not self.store.finish_render_job(spec["attempt_id"], status):return
        (self.folder / f"job-{spec['attempt_id']}.json").unlink(missing_ok=True)
        with self.lock:
            self.frames.pop(spec["episode_id"],None)
            self.pace.pop(spec["episode_id"],None)
            self.jobs[spec["episode_id"]] = {"status": status, "quality": "preview" if spec["preview"] else "full",
                                             **({"error": error} if error else {})}

    def _attempt_status(self, attempt_id):
        """Exact durable attempt lookup; reconcile a committed artifact after a lost ACK."""
        with self.store.connect() as c:
            row=c.execute("SELECT * FROM render_job_attempts WHERE id=?",(attempt_id,)).fetchone()
        if not row:raise HTTPException(404,"Unknown render attempt.")
        info={"attempt_id":row["id"],"episode_id":row["episode_id"],"status":row["status"],"registered_sha256":None}
        if row["status"] not in ("running","complete"):return info
        episode=self.store.get_episode(row["episode_id"])
        artifact=episode.get("render") or {};metadata=artifact.get("metadata") or {}
        received=metadata.get("upload_receipt")
        if isinstance(received,dict) and received:
            matches=(received.get("attempt_id")==row["id"] and received.get("sha256")==artifact.get("sha256")
                     and received.get("bytes")==artifact.get("bytes") and metadata.get("quality")==row["quality"])
        else:
            # Older legacy workers did not send an attempt receipt.
            at=artifact.get("registered_at","")
            matches=(row["voice_provider"]!="world_edge" and metadata.get("quality")==row["quality"] and at>=row["started_at"]
                     and (row["status"]=="running" or at<=row["updated_at"]))
        if not matches:return info
        try:
            path=(self.store.render_root/artifact["path"]).resolve()
            if not path.is_relative_to(self.store.render_root) or not path.is_file() or path.stat().st_size!=artifact["bytes"]:
                return info
            if self.store._hash(path)!=artifact["sha256"]:return info
        except (OSError,TypeError,KeyError,ValueError):return info
        info["registered_sha256"]=artifact["sha256"]
        if row["status"]=="running":
            self._done({"attempt_id":row["id"],"episode_id":row["episode_id"],"preview":row["quality"]=="preview"},"complete")
            info["status"]="complete"
        return info

    def mount(self, app):
        @app.get("/api/worker/job")
        def next_job(providers: str = "", look: int = 1):
            compatible=[p for p in providers.split(",") if p in PROVIDERS and (p!="world_edge" or look>=WORLD_LOOK)]
            self.heartbeat(compatible,look)
            if look < LOOK:
                return {"job": None}  # this PC still films the old way; wait until it has been updated
            from studio import production
            for spec in self.pending():
                if spec["voice_provider"] not in compatible:continue
                if spec["style_profile"]=="world_story" and look<WORLD_LOOK:continue
                episode = self.store.get_episode(spec["episode_id"])
                from studio.world_story import plan_for,needs_current_renderer
                plan=plan_for(episode)
                if plan and needs_current_renderer(plan) and look<WARDROBE_LOOK:continue
                if not production.parked(episode) and not production.stand_in(episode):
                    if style.Style(self.folder.parent).needs_ok(episode):
                        continue  # the owner has not read this one yet
                    break
                self._done(spec, "failed", "Skipped: this was only a placeholder script. The agents write it properly first.")
            else:
                return {"job": None}
            from studio.world_story import plan_for
            world=plan_for(episode)
            if world:
                if spec["style_profile"]!="world_story":raise WorkflowError("World Story cannot be filmed with the legacy renderer.")
                return {"job":{**spec,"story":{"title":episode["title"],"world_plan":world,"scenes":episode["storyboard"]["scenes"]}}}
            cast = character_library.cast_for(self.store, spec["episode_id"])
            story = build_story(episode, cast, spec["style_profile"])
            story = kit.dress(self.store, story, spec["episode_id"])
            story["scenes"] = style.start(story["scenes"], style.Style(self.folder.parent).read()["opener"])
            return {"job": {**spec, "story": story}}

        @app.post("/api/worker/alive")
        def alive(payload: dict | None = None):
            """The PC is busy writing, which can take minutes, and is still there."""
            self.heartbeat(self.providers())
            if payload:
                self.doing(payload.get("agent"), payload.get("doing"))
            return {"ok": True}

        @app.get("/api/worker/job/{attempt_id}/status")
        def status(attempt_id:int):
            with self.upload_lock:return self._attempt_status(attempt_id)

        @app.post("/api/worker/job/{attempt_id}/result")
        def result(attempt_id: int, meta: str = Form(...), video: UploadFile = File(...)):
            with self.upload_lock:
                state=self._attempt_status(attempt_id)
                if state["status"]=="complete":
                    try:claimed=json.loads(meta).get("upload_receipt",{}).get("sha256")
                    except (ValueError,AttributeError,TypeError):claimed=None
                    if claimed and claimed==state["registered_sha256"]:return state
                    raise HTTPException(409,"Render attempt already completed.")
                spec=self._spec(attempt_id)
                try:return receive(spec,meta,video)
                except (WorkflowError,ValueError,TypeError,KeyError,AttributeError) as exc:
                    # Reject an invalid result once rather than repeatedly
                    # queuing an expensive render loop. No files retrieved.
                    message=str(exc)[:450] if isinstance(exc,WorkflowError) else "Invalid render upload metadata."
                    self.store.log("renderer","render","error",message,spec["episode_id"])
                    self._done(spec,"failed",message)
                    raise WorkflowError(message) from None

        def receive(spec,meta,video):
            details = json.loads(meta)
            if not isinstance(details, dict) or details.get("quality") != ("preview" if spec["preview"] else "full"):
                raise WorkflowError("Uploaded render does not match the requested quality.")
            claimed=details.get("upload_receipt")
            if claimed is not None or spec["style_profile"]=="world_story":
                if (not isinstance(claimed,dict) or type(claimed.get("attempt_id")) is not int or claimed.get("attempt_id")!=spec["attempt_id"]
                    or not isinstance(claimed.get("sha256"),str) or not re.fullmatch(r"[a-f0-9]{64}",claimed["sha256"])
                    or type(claimed.get("bytes")) is not int or not 0<claimed["bytes"]<=MAX_VIDEO):
                    raise WorkflowError("Missing or invalid attempt upload receipt.")
            if spec["style_profile"]=="world_story":
                from studio.world_story import plan_for,digest,CAST,needs_wardrobe,shared_set
                episode=self.store.get_episode(spec["episode_id"]);plan=plan_for(episode)
                report=details.get("renderer",{})
                shots=sum(len(l["shots"]) for l in plan["lines"]) if plan else 0
                if (not plan or style.Style(self.folder.parent).needs_ok(episode) or details.get("voice_provider")!="world_edge"
                    or not isinstance(report,dict) or report.get("name")!="world-story" or report.get("approved_plan_sha256")!=digest(plan)
                    or report.get("qa",{}).get("status")!="passed" or report.get("qa",{}).get("issues")!=0
                    or report.get("shots")!=shots or len(report.get("shot_timing",[]))!=shots
                    or report.get("voice",{}).get("timing")!="provider-aligned" or set(report.get("cast",[]))!=set(CAST)
                    or report.get("music") is not False or report.get("cut_sounds") is not False):
                    raise WorkflowError("World Story evidence is missing or does not match the approved script.")
                if needs_wardrobe(plan):
                    expected={k:v.get("outfit",0) for k,v in plan["cast"].items()}
                    if report.get("wardrobe")!=expected:raise WorkflowError("Rendered wardrobe receipt does not match the approved cast.")
                if shared_set(plan):
                    source=Path(__file__).resolve().parents[1]/"game-ui/src/factory-world.glb"
                    if not source.is_file() or report.get("shared_studio_sha256")!=self.store._hash(source):
                        raise WorkflowError("Shared studio set asset does not match the walkable world.")
                loud=report.get("loudness",{})
                if not (-13<=float(loud.get("integrated_lufs",-99))<=-5 and float(loud.get("true_peak_dbfs",99))<=-.5):
                    raise WorkflowError("World Story master did not pass the audio quality gate.")
            where = details.pop("where", None)
            folder = self.store.render_root / f"episode-{spec['episode_id']}-{secrets.token_hex(6)}"
            folder.mkdir(parents=True, exist_ok=True)
            target, size = folder / "episode.mp4", 0
            hash_video=hashlib.sha256()
            try:
                with target.open("wb") as out:
                    while chunk := video.file.read(1024 * 1024):
                        size += len(chunk)
                        if size > MAX_VIDEO:
                            raise WorkflowError("Uploaded video is too large.")
                        out.write(chunk);hash_video.update(chunk)
                if claimed and (size!=claimed["bytes"] or hash_video.hexdigest()!=claimed["sha256"]):
                    raise WorkflowError("Uploaded file does not match its local verification receipt.")
                if spec["style_profile"]=="world_story":
                    from studio.reference import ffprobe
                    info=ffprobe(target); expected=(360,640) if spec["preview"] else (1080,1920)
                    if (info["width"],info["height"])!=expected or not info["audio_present"] or not 30<=info["duration_seconds"]<=75:
                        raise WorkflowError("World Story output failed actual vertical video, audio or runtime check.")
                if isinstance(where, list) and len(where) <= 12:
                    (folder / "where.json").write_text(json.dumps(where))
                registered=self.store.record_render(spec["episode_id"], target, details)
            except Exception:
                shutil.rmtree(folder, ignore_errors=True)
                raise
            self._done(spec, "complete")
            return {"status": "complete","registered_sha256":registered["render"]["sha256"],"attempt_id":spec["attempt_id"],"episode_id":spec["episode_id"]}

        @app.post("/api/worker/job/{attempt_id}/progress")
        def progress(attempt_id: int, payload: dict):
            spec = self._spec(attempt_id)
            done, total = payload.get("frames_rendered"), payload.get("frames_total")
            if type(done) is not int or type(total) is not int or not 0 <= done <= total <= 5000:
                raise WorkflowError("Invalid progress report.")
            stage, frame = str(payload.get("stage") or "")[:80], payload.get("frame")
            # World Story setup and QA count tasks, not filmed frames. Never
            # display contact sheets as the latest recorded picture.
            if spec["style_profile"]=="world_story" and stage!="picture":
                previous=self.jobs.get(spec["episode_id"],{})
                done,total=int(previous.get("frames_rendered") or 0),int(previous.get("frames_total") or 0)
                frame=None
            if isinstance(frame, str) and len(frame) <= 160000 and done>0:
                try:
                    picture = base64.b64decode(frame, validate=True)
                except (binascii.Error, ValueError):
                    raise WorkflowError("Invalid progress picture.") from None
                if picture.startswith(b"\xff\xd8"):
                    reel = self.frames.setdefault(spec["episode_id"], [])
                    if reel and done < reel[-1][0]:
                        reel.clear()  # filming started again
                    # One picture every few frames plays back as a rough cut of the video.
                    if len(reel) > 1 and done - reel[-2][0] < 5 or len(reel) >= 150:
                        reel[-1] = (done, picture)
                    else:
                        reel.append((done, picture))
            self.heartbeat(self.providers())
            # Time left, from how fast this video is really filming.
            began = self.pace.get(spec["episode_id"])
            if spec["style_profile"]=="world_story" and stage!="picture":began=None
            if not began or done < began[1]:
                began = self.pace[spec["episode_id"]] = (time.time(), done)
            left = round((time.time() - began[0]) / (done - began[1]) * (total - done)) if done - began[1] >= 12 else None
            with self.lock:
                self.jobs[spec["episode_id"]] = {**self.jobs.get(spec["episode_id"], {}), "status": "running",
                                                 "stage": stage, "frames_rendered": done, "frames_total": total, "seconds_left": left,
                                                 "pictures": len(self.frames.get(spec["episode_id"], [])),"progress_at":time.time()}
            return {"ok": True}

        @app.get("/api/episodes/{episode_id}/live.jpg")
        def live(episode_id: int, n: int = -1):
            reel = self.frames.get(episode_id)
            if not reel or n >= len(reel):
                raise HTTPException(404, "No picture yet.")
            return Response(reel[n if n >= 0 else -1][1], media_type="image/jpeg")

        @app.post("/api/worker/job/{attempt_id}/fail")
        def fail(attempt_id: int, payload: dict):
            with self.upload_lock:
                state=self._attempt_status(attempt_id)
                if state["status"]!="running":return state
                spec = self._spec(attempt_id)
                message = str(payload.get("error", "Render failed on the PC."))[:450]
                self.store.log("renderer", "render", "error", message, spec["episode_id"])
                self._done(spec, "failed", message)
                return {"status": "failed"}
