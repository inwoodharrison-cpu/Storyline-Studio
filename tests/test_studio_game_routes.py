"""Scope the game build, projection & state to the existing local auth boundary."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import server
from studio.engine import Store
from studio import autopilot,social_queue

class GameRoutes(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.store=Store(self.root/"studio.sqlite3");autopilot.init(self.store);social_queue.init(self.store)
        self.patches=[patch.object(server,"STORE",self.store),patch.object(server,"GAME",self.root/"game"),patch.object(server,"SECRET",""),patch.object(server,"jobs",{}),patch.object(server,"job_paths",{}),patch.object(server,"pocket_status",return_value={"configured":False}),patch.object(server.social_queue,"enabled",return_value=False)]
        for p in self.patches:p.start()
        self.client=TestClient(server.app)
    def tearDown(self):
        self.client.close()
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()
    def test_auth_scoping_build(self):
        self.assertEqual(self.client.get("/game").status_code,503)
        root=self.root/"game";assets=root/"assets";assets.mkdir(parents=True)
        (root/"index.html").write_text("<title>Game</title>")
        (assets/"world.glb").write_bytes(b"glTF")
        (assets/"secret.json").write_text("SECRET")
        (self.root/"other.js").write_text("private")
        (assets/"outside.js").symlink_to(self.root/"other.js")
        self.assertEqual(self.client.get("/game").status_code,200)
        self.assertEqual(self.client.get("/game-assets/assets/world.glb").headers["content-type"],"model/gltf-binary")
        for path in ("assets/secret.json","assets/outside.js","assets/%2e%2e/index.html","index.html"):
            self.assertEqual(self.client.get("/game-assets/"+path).status_code,404)
        with patch.object(server,"SECRET","local-secret"):
            self.assertEqual(self.client.get("/game").status_code,401)
            self.assertEqual(self.client.get("/api/game-state").status_code,401)
            self.assertEqual(self.client.get("/api/game-state",auth=("studio","local-secret")).status_code,200)
    def test_jarvis_story_room_and_independent_worker_routes(self):
        result=self.client.post("/api/ideas",json={"source_ids":[],"limit":3})
        self.assertEqual(result.status_code,200,result.text)
        ideas=result.json()["ideas"]
        self.assertTrue(ideas)
        idea=ideas[0]
        payload={"title":idea["title"],"premise":idea["premise"],"source_ids":[],"idempotency_key":"jarvis-story-room:"+idea["id"]}
        first=self.client.post("/api/episodes",json=payload)
        self.assertEqual(first.status_code,200,first.text)
        ident=first.json()["id"]
        self.assertEqual(self.client.post("/api/episodes",json=payload).json()["id"],ident)
        for stage in ("research","script","storyboard","review"):
            result=self.client.post(f"/api/episodes/{ident}/advance",json={"stage":stage})
            self.assertEqual(result.status_code,200,result.text)
            self.assertTrue(result.json()[stage])
        xp=self.store.state()["xp"]["total"]
        self.assertTrue(self.client.post(f"/api/episodes/{ident}/advance",json={"stage":"script"}).json()["script"])
        self.assertEqual(self.store.state()["xp"]["total"],xp)
        state=self.client.get("/api/game-state").json()
        self.assertEqual(state["version"],"1.2.0")
        self.assertTrue(any(e["id"]==ident for e in state["episodes"]))
        self.assertEqual(state["verified_publications"],0)

    def test_real_snapshot_no_side_effect_or_private_receipts(self):
        self.store.add_source({"title":"Evidence label","url":"https://private.example.test/r","notes":"private-source-notes"})
        self.store.create_episode({"title":"Local original","premise":"An absurd ordinary object creates an over-the-top dilemma."})
        initial=self.store.state()["xp"]["total"]
        with self.store.track_external_job("research","job"):
            r=self.client.get("/api/game-state")
        self.assertEqual(r.status_code,200,r.text)
        s=r.json()
        self.assertEqual(s["source"],"local_store")
        self.assertEqual(s["progression"]["studio"]["xp"],initial)
        self.assertEqual(len(s["progression"]["workers"]),9)
        self.assertTrue(next(a for a in s["agents"] if a["name"]=="research")["is_working"])
        self.assertFalse(s["progression"]["audience"]["available"])
        self.assertEqual(s["references"][0]["title"],"Evidence label")
        self.assertNotIn("private-source-notes",r.text);self.assertNotIn("private.example.test",r.text)
        self.assertEqual(self.store.state()["xp"]["total"],initial)
        self.assertEqual(self.client.post("/api/game-state",json={}).status_code,405)
        self.assertFalse(s["capabilities"]["social_write"])
if __name__=="__main__":unittest.main()
