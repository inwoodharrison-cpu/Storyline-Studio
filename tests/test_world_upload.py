import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from studio.engine import Store,WorkflowError,utc_now
from studio.remote_render import Queue
from tools import render_worker as W

class WorkerUploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.out=Path(self.tmp.name)
        self.video=self.out/"episode.mp4";self.video.write_bytes(b"verified fixture video bytes")
        self.job={"attempt_id":1,"episode_id":2,"preview":False,"style_profile":"world_story","voice_provider":"world_edge","story":{"world_plan":{"title":"Test"}}}
        self.meta={"quality":"full","renderer":{"approved_plan_sha256":"a"*64}}
        self.receipt=W.prepare_upload(self.job,self.out,self.video,self.meta)
    def tearDown(self):self.tmp.cleanup()
    def test_streaming_multipart_is_iterable_with_exact_length(self):
        body,ctype=W.multipart(self.receipt["meta"],self.video)
        self.assertIsInstance(body,W.MultipartBody);self.assertEqual(len(b"".join(body)),body.content_length)
        self.assertIn(self.video.read_bytes(),b"".join(body))
    def test_transient_failure_retains_receipt_and_retries_same_bytes(self):
        posted=[]
        def req(url,password,data=None,content_type=None,timeout=60):
            if url.endswith("/result"):
                posted.append(b"".join(data));raise urllib.error.URLError("disconnected")
            self.fail(url)
        with patch.object(W,"attempt_status",return_value={"status":"running"}),patch.object(W,"request",side_effect=req):
            self.assertFalse(W.upload_saved("https://test.invalid","password",self.job,self.out,self.receipt))
        self.assertTrue(self.video.is_file());saved=W.load_upload(self.job,self.out)
        self.assertEqual(saved["sha256"],self.receipt["sha256"]);self.assertEqual(saved["retries"],1)
        self.assertIn(self.video.read_bytes(),posted[0])
        saved["next_retry_at"]=0;W.save_upload(self.out,saved)
        with patch.object(W,"attempt_status",return_value={"status":"running"}),patch.object(W,"request",return_value={"status":"complete","registered_sha256":saved["sha256"]}) as post,patch.object(W,"keep_copy"):
            self.assertTrue(W.upload_saved("https://test.invalid","password",self.job,self.out,saved))
            self.assertIn(self.video.read_bytes(),b"".join(post.call_args.args[2]))
    def test_lost_ack_reconciles_exact_hash_without_duplicate(self):
        with patch.object(W,"attempt_status",side_effect=[{"status":"running"},{"status":"complete","registered_sha256":self.receipt["sha256"]}]),patch.object(W,"request",side_effect=urllib.error.URLError("lost ACK")) as post,patch.object(W,"keep_copy") as keep:
            self.assertTrue(W.upload_saved("https://test.invalid","password",self.job,self.out,self.receipt))
            self.assertEqual(post.call_count,1);keep.assert_called_once()
    def test_deterministic_rejection_finalizes_attempt_and_retains_output(self):
        response=urllib.error.HTTPError("https://test.invalid",400,"bad output",None,None)
        with patch.object(W,"attempt_status",return_value={"status":"running"}),patch.object(W,"request",side_effect=[response,{"status":"failed"}]) as request:
            self.assertTrue(W.upload_saved("https://test.invalid","password",self.job,self.out,self.receipt))
            self.assertTrue(request.call_args.args[0].endswith("/fail"))
        self.assertTrue(self.video.exists())
    def test_request_streaming_content_length_on_local_http(self):
        from http.server import BaseHTTPRequestHandler,HTTPServer
        received=[]
        class Handler(BaseHTTPRequestHandler):
            def do_POST(s):
                received.append(s.rfile.read(int(s.headers["Content-Length"])))
                s.send_response(200);s.send_header("Content-Type","application/json");s.end_headers();s.wfile.write(b'{"ok":true}')
            def log_message(self,*args):pass
        with HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.handle_request,daemon=True);thread.start()
            body,ctype=W.multipart(self.receipt["meta"],self.video)
            expected=b"".join(body)
            self.assertEqual(W.request(f"http://127.0.0.1:{server.server_port}/upload","fixture",body,ctype),{"ok":True})
            thread.join(timeout=3)
        self.assertEqual(received,[expected])
    def test_writer_renews_and_submits_lease(self):
        class FakeEvent:
            def __init__(self):self.set_value=False;self.calls=0
            def wait(self,seconds):self.calls+=1;return self.calls>1
            def set(self):self.set_value=True
            def is_set(self):return self.set_value
        class ImmediateThread:
            def __init__(self,target,daemon=False):self.target=target
            def start(self):self.target()
        calls=[]
        def req(url,password,data=None,*args,**kwargs):
            calls.append((url,json.loads(data) if data else None))
            if url.endswith("/claim"):return {"task":{"token":"a"*32,"lease_id":"lease123","recent":[]}}
            if url.endswith("/renew"):return {"ok":True}
            return {"status":"complete"}
        with patch.object(W.threading,"Event",FakeEvent),patch.object(W.threading,"Thread",ImmediateThread),patch.object(W,"world_capabilities",return_value={"writer":True,"renderer":True,"protocol":2}),patch.object(W,"request",side_effect=req),patch.object(W,"tell",return_value=lambda *args:None),patch.object(W,"writers_log"),patch("studio.world_story.generate",return_value={"title":"Test"}):
            self.assertTrue(W.run_world_writer("https://test.invalid","password"))
        self.assertTrue(calls[1][0].endswith("/renew"));self.assertEqual(calls[1][1],{"lease_id":"lease123"})
        self.assertEqual(calls[2][1]["lease_id"],"lease123")
    def test_changed_cached_video_fails_closed(self):
        self.video.write_bytes(b"replacement")
        with self.assertRaisesRegex(ValueError,"changed"):W.load_upload(self.job,self.out)
    def test_saved_output_bypasses_renderer_on_next_poll(self):
        root=self.out/"root";folder=root/"data"/"worker"/"job-1";folder.mkdir(parents=True)
        video=folder/"episode.mp4";video.write_bytes(self.video.read_bytes())
        W.prepare_upload(self.job,folder,video,self.meta)
        with patch.object(W,"ROOT",root),patch.object(W,"upload_saved",return_value=False) as upload,patch("studio.world_render.render_world") as render:
            self.assertFalse(W.run_job("https://test.invalid","password",self.job))
            render.assert_not_called();upload.assert_called_once()

class ServerUploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        with patch.dict(os.environ,{"STUDIO_RENDER_ROOT":str(self.root/"renders")}):self.store=Store(self.root/"studio.sqlite3")
        self.store.render_root.mkdir()
        with self.store.connect(True) as c:
            self.ident=c.execute("INSERT INTO episodes(title,premise,source_ids,status,created_at,updated_at) VALUES('Original','Premise','[]','draft',?,?)",(utc_now(),utc_now())).lastrowid
        self.attempt=self.store.start_render_job(self.ident,"full","local")
        self.jobs={self.ident:{"status":"running"}}
        self.queue=Queue(self.store,self.root,self.jobs,threading.RLock())
        self.queue.add(self.attempt,self.ident,False,"local","legacy")
        app=FastAPI()
        @app.exception_handler(WorkflowError)
        async def error(req,exc):return JSONResponse({"error":str(exc)},status_code=400)
        self.queue.mount(app);self.client=TestClient(app)
        self.base=f"/api/worker/job/{self.attempt}"
    def tearDown(self):self.tmp.cleanup()
    def test_invalid_upload_is_finalized_once_without_delete_previous_data(self):
        response=self.client.post(self.base+"/result",data={"meta":json.dumps({"quality":"preview"})},files={"video":("episode.mp4",b"bad","video/mp4")})
        self.assertEqual(response.status_code,400)
        status=self.client.get(self.base+"/status").json()
        self.assertEqual(status["status"],"failed")
        self.assertEqual(self.jobs[self.ident]["status"],"failed")
        self.assertEqual(self.queue.pending(),[])
    def test_status_recovers_commit_before_ack_and_duplicate_is_idempotent(self):
        local=self.store.render_root/"episode.mp4";local.write_bytes(b"registered bytes")
        sha=hashlib.sha256(local.read_bytes()).hexdigest();size=local.stat().st_size
        meta={"quality":"full","upload_receipt":{"attempt_id":self.attempt,"sha256":sha,"bytes":size}}
        artifact={"path":"episode.mp4","bytes":size,"sha256":sha,"registered_at":utc_now(),"metadata":meta}
        with self.store.connect(True) as c:c.execute("UPDATE episodes SET render=? WHERE id=?",(json.dumps(artifact),self.ident))
        status=self.client.get(self.base+"/status").json()
        self.assertEqual(status["status"],"complete");self.assertEqual(status["registered_sha256"],sha)
        self.assertTrue(local.is_file());self.assertEqual(self.queue.pending(),[])
        response=self.client.post(self.base+"/result",data={"meta":json.dumps(meta)},files={"video":("episode.mp4",b"not uploaded twice","video/mp4")})
        self.assertEqual(response.status_code,200);self.assertEqual(response.json()["registered_sha256"],sha)
        self.assertEqual(local.read_bytes(),b"registered bytes")
        failed=self.client.post(self.base+"/fail",json={"error":"lost ACK"}).json()
        self.assertEqual(failed["status"],"complete")
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires local FFmpeg")
    def test_real_legacy_mp4_upload_with_receipt(self):
        local=self.root/"fixture.mp4"
        subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","color=black:s=64x64:d=0.2","-c:v","libx264","-pix_fmt","yuv420p",str(local)],check=True)
        with self.store.connect(True) as c:
            c.execute("UPDATE episodes SET render_handoff=? WHERE id=?",(json.dumps({"fixture":True}),self.ident))
        data=local.read_bytes();sha=hashlib.sha256(data).hexdigest()
        meta={"quality":"full","upload_receipt":{"attempt_id":self.attempt,"sha256":sha,"bytes":len(data)}}
        response=self.client.post(self.base+"/result",data={"meta":json.dumps(meta)},files={"video":("episode.mp4",data,"video/mp4")})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["registered_sha256"],sha)
        self.assertEqual(self.client.get(self.base+"/status").json()["registered_sha256"],sha)
    def test_world_progress_never_counts_qa_as_filmed_frames(self):
        import base64
        self.queue.add(self.attempt,self.ident,False,"local","world_story")
        pic=base64.b64encode(b"\xff\xd8fixture").decode()
        self.assertEqual(self.client.post(self.base+"/progress",json={"stage":"contact-sheet","frames_rendered":2,"frames_total":3,"frame":pic}).status_code,200)
        self.assertEqual(self.jobs[self.ident]["frames_total"],0)
        self.assertEqual(self.jobs[self.ident]["pictures"],0)
        self.assertEqual(self.client.post(self.base+"/progress",json={"stage":"picture","frames_rendered":12,"frames_total":100,"frame":pic}).status_code,200)
        self.assertEqual(self.jobs[self.ident]["frames_rendered"],12)
        self.assertEqual(self.jobs[self.ident]["pictures"],1)
        self.assertEqual(self.client.post(self.base+"/progress",json={"stage":"Paused","frames_rendered":0,"frames_total":0}).status_code,200)
        self.assertEqual(self.jobs[self.ident]["frames_rendered"],12)
        self.assertEqual(self.jobs[self.ident]["frames_total"],100)
    def test_progress_frame_cache_clears_on_completion(self):
        self.queue.frames[self.ident]=[(1,b"fixture")]
        self.queue.pace[self.ident]=(0,0)
        self.client.post(self.base+"/fail",json={"error":"fixture"})
        self.assertNotIn(self.ident,self.queue.frames)
        self.assertNotIn(self.ident,self.queue.pace)
    def test_worker_look_retained_during_alive(self):
        self.client.get("/api/worker/job?providers=world_edge&look=4")
        self.client.post("/api/worker/alive",json={})
        self.assertEqual(self.queue.look(),4)
    def test_old_world_worker_not_advertised(self):
        self.client.get("/api/worker/job?providers=world_edge&look=2")
        self.assertNotIn("world_edge",self.queue.providers())
    def test_receipt_hash_mismatch_fails_before_registration(self):
        meta={"quality":"full","upload_receipt":{"attempt_id":self.attempt,"sha256":"a"*64,"bytes":3}}
        response=self.client.post(self.base+"/result",data={"meta":json.dumps(meta)},files={"video":("episode.mp4",b"bad","video/mp4")})
        self.assertEqual(response.status_code,400)
        self.assertEqual(self.client.get(self.base+"/status").json()["status"],"failed")
        self.assertIsNone(self.store.get_episode(self.ident)["render"])

if __name__=="__main__":unittest.main()
