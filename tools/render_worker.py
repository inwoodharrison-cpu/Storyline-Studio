"""Run on the owner's PC: render jobs queued on the hosted Storyline site.

Usage: python tools/render_worker.py  (reads worker-config.json beside server.py)
"""
import re
import base64, json, os, shutil, subprocess, sys, tempfile, threading, time, traceback, urllib.error, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CONFIG = ROOT / "worker-config.json"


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
    return found


def multipart(meta, video):
    boundary = uuid.uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="meta"\r\n\r\n{json.dumps(meta)}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="video"; filename="episode.mp4"\r\n'
            f'Content-Type: video/mp4\r\n\r\n').encode()
    return head + video.read_bytes() + f"\r\n--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def run_job(url, password, job):
    from studio.render_job import render_story
    work = ROOT / "data" / "worker"
    out = work / f"job-{job['attempt_id']}"
    out.mkdir(parents=True, exist_ok=True)
    print(f"Rendering episode {job['episode_id']}...", flush=True)
    finished = threading.Event()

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
                found = next(out.glob(".episode-work-*/render.json"), None)
                if not found:
                    send("Recording the voice and matching the mouths")
                    continue
                task = json.loads(found.read_text(encoding="utf8"))
                frames = sorted(Path(task["frames_dir"]).glob("frame_*.png"))
                total = sum(int(s["frames"]) for s in task["scenes"])
                if len(frames) >= total:
                    send("Adding sound and captions, then checking the video", total, total)
                    continue
                scene, seen = 1, 0
                for s in task["scenes"]:
                    seen += int(s["frames"])
                    if seen > len(frames):
                        break
                    scene += 1
                # The second newest frame is certainly finished being written.
                send(f"Filming scene {scene} of {len(task['scenes'])}", len(frames), total,
                     thumbnail(frames[-2]) if len(frames) > 1 else None)
            except Exception:
                pass

    threading.Thread(target=report, daemon=True).start()
    os.environ["STORYLINE_SCENE_STORE"] = str(work / "scene-store")
    try:
        video, meta = render_story(job["story"], out, preview=job["preview"], voice_provider=job["voice_provider"],
                                   checkpoint_root=work / "checkpoints" / str(job["attempt_id"]),
                                   style_profile=job["style_profile"])
    except Exception as exc:
        traceback.print_exc()
        body = json.dumps({"error": f"PC render failed: {exc}"[:450]}).encode()
        request(f"{url}/api/worker/job/{job['attempt_id']}/fail", password, body, "application/json")
        return
    finally:
        finished.set()
    send("Uploading to the site")
    body, content_type = multipart(meta, video)
    request(f"{url}/api/worker/job/{job['attempt_id']}/result", password, body, content_type, timeout=900)
    print("Uploaded. It is ready to review on the site.", flush=True)
    keep_copy(job, video)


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


def run_edit(url, password):
    """Write or change something, telling the site every minute that this PC is still at it."""
    finished = threading.Event()

    def still_here():
        while not finished.wait(45):
            try:
                request(f"{url}/api/worker/alive", password, b"{}", "application/json")
            except Exception:
                pass
    threading.Thread(target=still_here, daemon=True).start()
    try:
        _edit(url, password)
    finally:
        finished.set()


def _edit(url, password):
    from studio import ideas
    ideas.note = writers_log
    from studio.ollama_edit import model, rewrite
    try:
        writer = 2 if model() else 0
    except Exception:
        writer = 0
    edit = request(f"{url}/api/worker/edit?writer={writer}", password)["edit"]
    if not edit:
        return
    if edit["id"] == "ideas":
        from studio.ollama_edit import brainstorm
        try:
            print("Thinking of the next video...", flush=True)
            idea = brainstorm(edit["used"], edit.get("learned"))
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
    missing = [t for t in ("blender", "ffmpeg", "ffprobe") if not shutil.which(t)]
    if missing:
        raise SystemExit("Missing on this PC: " + ", ".join(missing) + ". Run Setup-Render-Worker.bat again.")
    voices = ",".join(providers())
    if not voices:
        raise SystemExit("No narration voice is installed. Run Setup-Render-Worker.bat again.")
    print(f"Connected worker for {url} (voices: {voices}). Leave this window open.", flush=True)
    while True:
        try:
            run_edit(url, password)
            job = request(f"{url}/api/worker/job?providers={voices}", password)["job"]
            if job:
                from studio.ollama_edit import rest
                rest()
                run_job(url, password, job)
            else:
                try:
                    run_preview(url, password)
                except subprocess.SubprocessError:
                    print("Could not picture a new set; will try again later.", flush=True)
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise SystemExit("Wrong password. Run Setup-Render-Worker.bat again.")
            print(f"Site returned {exc.code}; retrying.", flush=True)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            print(f"Cannot reach the site ({exc}); retrying.", flush=True)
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
