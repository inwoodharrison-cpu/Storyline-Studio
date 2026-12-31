"""Read-only floor UI integration tests. No providers, renders or public posts."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import server
from studio.engine import Store
from studio import autopilot, social_queue

class FloorBackend(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.store=Store(self.root/"studio.sqlite3")
        autopilot.init(self.store)
        social_queue.init(self.store)
        self.patches=[
            patch.object(server,"STORE",self.store),
            patch.object(server,"FLOOR",self.root/"floor"),
            patch.object(server,"SECRET",""),
            patch.object(server,"jobs",{}),
            patch.object(server,"job_paths",{}),
            patch.object(server,"pocket_status",return_value={"configured":False}),
            patch.object(server.social_queue,"enabled",return_value=False)
        ]
        for p in self.patches:p.start()
        self.client=TestClient(server.app)

    def tearDown(self):
        self.client.close()
        for p in reversed(self.patches):p.stop()
        self.temp.cleanup()

    def test_build_and_assets_are_scoped(self):
        self.assertEqual(self.client.get("/floor").status_code,503)
        floor=self.root/"floor";assets=floor/"assets";assets.mkdir(parents=True)
        (floor/"index.html").write_text("<!doctype html><title>Local floor</title><script src='/floor-assets/assets/index-123.js'></script>")
        (assets/"index-123.js").write_text("console.log('built');")
        response=self.client.get("/floor")
        self.assertEqual(response.status_code,200)
        self.assertIn("Local floor",response.text)
        self.assertIn("frame-ancestors 'none'",response.headers["content-security-policy"])
        js=self.client.get("/floor-assets/assets/index-123.js")
        self.assertEqual(js.status_code,200)
        self.assertIn("text/javascript",js.headers["content-type"])
        self.assertEqual(js.headers["cache-control"],"no-store")
        (assets/"config.json").write_text('{"secret":"fixture"}')
        (assets/"test.js.map").write_text("fixture source map")
        (self.root/"private.js").write_text("private-fixture")
        (assets/"link.js").symlink_to(self.root/"private.js")
        for path in ("assets/config.json","assets/test.js.map","assets/link.js","index.html","assets/%2e%2e/private.js","assets/nested/sub.js"):
            self.assertEqual(self.client.get("/floor-assets/"+path).status_code,404,path)

    def test_floor_honors_existing_password(self):
        with patch.object(server,"SECRET","local-test-secret"):
            self.assertEqual(self.client.get("/api/floor-state").status_code,401)
            self.assertEqual(self.client.get("/floor").status_code,401)
            self.assertEqual(self.client.get("/floor-assets/assets/a.js").status_code,401)
            self.assertEqual(self.client.get("/api/floor-state",auth=("studio","local-test-secret")).status_code,200)

    def test_real_state_and_active_job_are_sanitized(self):
        self.store.add_source({"title":"USABLE", "url":"https://private.example.test/receipt", "notes":"source-secret-fixture"})
        e=self.store.create_episode({"title":"Original local fixture","premise":"A shop worker objects to absurd trolley traffic regulations."})
        self.assertIsInstance(e["id"],int)
        self.store.log("renderer","fixture","error","private-error-fixture",e["id"])
        path=self.root/"job";work=path/".episode-work-test";frames=path/"frames";work.mkdir(parents=True);frames.mkdir()
        (work/"render.json").write_text(json.dumps({"scenes":[{"frames":10}],"frames_dir":str(frames)}))
        (frames/"frame_0001.png").write_bytes(b"x")
        server.jobs[e["id"]]={"status":"running","quality":"preview","error":"private-path-fixture"}
        server.job_paths[e["id"]]=path
        with self.store.track_external_job("research","reference_video_analysis",e["id"]):
            response=self.client.get("/api/floor-state")
        self.assertEqual(response.status_code,200,response.text)
        s=response.json();self.assertEqual(s["source"],"local_store")
        self.assertEqual(s["source_count"],1)
        self.assertEqual(len(s["agents"]),9)
        renderer=next(a for a in s["agents"] if a["name"]=="renderer")
        self.assertTrue(renderer["is_working"])
        self.assertEqual(renderer["active_jobs"][0]["frames_total"],10)
        self.assertEqual(renderer["active_jobs"][0]["frames_rendered"],1)
        self.assertTrue(next(a for a in s["agents"] if a["name"]=="research")["is_working"])
        self.assertEqual(s["game"]["active_workers"],2)
        episode=next(x for x in s["episodes"] if x["id"]==e["id"])
        self.assertEqual(episode["render_job"]["status"],"running")
        self.assertIsNone(episode["render"])
        self.assertFalse(s["capabilities"]["social_write"])
        self.assertFalse(s["capabilities"]["render_preview"])
        for secret in ("private.example.test","source-secret-fixture","private-error-fixture","private-path-fixture",str(self.root)):
            self.assertNotIn(secret,response.text)

    def test_read_only_no_xp_award_or_backend_mutation(self):
        before=self.store.state()["xp"]["total"]
        for i in range(2):self.assertEqual(self.client.get("/api/floor-state").status_code,200)
        self.assertEqual(self.store.state()["xp"]["total"],before)
        self.assertEqual(self.client.post("/api/floor-state",json={}).status_code,405)
        self.assertEqual(self.client.post("/api/episodes",json={"title":"fixture"},headers={"Origin":"https://unknown.example.test"}).status_code,403)

if __name__=="__main__":unittest.main()
