import tempfile,unittest
from pathlib import Path
from studio.engine import Store,WorkflowError
from studio import character_library as lib
class CastTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name)/"test.sqlite3")
        self.e=self.store.create_episode({"title":"Courier error","premise":"A courier delivers the wrong door."})
    def tearDown(self):self.tmp.cleanup()
    def test_real_assets_approval_pin_and_recommend(self):
        rows=lib.list_characters(self.store)["characters"];self.assertTrue({"arthur-v1","nina-v1"}.issubset({r["id"] for r in rows}))
        master=next(r for r in rows if r["id"]=="arthur-v1")
        other=next(r for r in rows if r["id"]=="nina-v1")
        with self.assertRaises(WorkflowError):lib.assign(self.store,self.e["id"],master["id"])
        with self.assertRaises(WorkflowError):lib.approve(self.store,other["id"],{"confirm":True,"master":True,"fingerprint":other["fingerprint"]})
        with self.assertRaises(WorkflowError):lib.approve(self.store,master["id"],{"confirm":True,"master":True,"fingerprint":"bad"})
        lib.approve(self.store,master["id"],{"confirm":True,"master":True,"fingerprint":master["fingerprint"]})
        lib.approve(self.store,other["id"],{"confirm":True,"master":False,"fingerprint":other["fingerprint"]})
        self.assertEqual(lib.recommend(self.store,self.e["id"])["id"],master["id"])
        first=lib.assign(self.store,self.e["id"],master["id"]);self.assertEqual(first,lib.assign(self.store,self.e["id"],master["id"]))
        self.assertEqual(lib.cast_for(Store(self.store.path),self.e["id"])["fingerprint"],master["fingerprint"])
        self.assertEqual(next(a for a in self.store.state()["agents"] if a["name"]==lib.AGENT)["xp"],5)
        with self.assertRaises(WorkflowError):lib.record("../outside")
    def test_locked_after_durable_render_started(self):
        row=lib.record("arthur-v1");lib.approve(self.store,row["id"],{"confirm":True,"master":True,"fingerprint":row["fingerprint"]})
        with self.store.connect(True) as c:c.execute("INSERT INTO render_job_attempts(episode_id,quality,voice_provider,status,started_at,updated_at) VALUES(?,?,?,?,?,?)",(self.e["id"],"preview","local","running","2026-12-31","2026-12-31"))
        with self.assertRaises(WorkflowError):lib.assign(self.store,self.e["id"],row["id"])
if __name__=="__main__":unittest.main()
