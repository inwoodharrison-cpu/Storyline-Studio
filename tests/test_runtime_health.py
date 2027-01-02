import tempfile, unittest
from pathlib import Path
from studio import runtime_health as H

class RuntimeHealthTests(unittest.TestCase):
    def test_one_failed_step_does_not_block_next_and_recovers(self):
        now=[10.]
        c=H.RuntimeChecks(clock=lambda:now[0])
        def fail():raise RuntimeError("sensitive private token must never be returned")
        self.assertFalse(c.call("due",fail))
        now[0]+=1
        self.assertTrue(c.call("goal",lambda:"Goal checked"))
        rows={a["id"]:a for a in c.snapshot()}
        self.assertEqual(rows["due"]["state"],"error")
        self.assertEqual(rows["due"]["error"],"RuntimeError")
        self.assertNotIn("sensitive",str(rows))
        self.assertEqual(rows["goal"]["state"],"ok")
        self.assertEqual(rows["world_dispatch"]["state"],"not_run")
        self.assertTrue(c.call("due",lambda:None))
        self.assertEqual({a["id"]:a for a in c.snapshot()}["due"]["failures"],0)
    def test_capacity_estimates_only_verified_present_full_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"test.mp4").write_bytes(b"fixture")
            def ep(n,quality="full",path="test.mp4"):
                return {"render":{"metadata":{"quality":quality,"renderer":{"name":"world-story","render_elapsed_seconds":n}},"path":path,"bytes":7}}
            self.assertIsNone(H.throughput([ep(20),ep(100)],root)["median_seconds"])
            self.assertEqual(H.throughput([ep(10),ep(30),ep(60),ep(999,"preview"),ep(999,path="missing.mp4"),ep(float('nan'))],root),{"samples":3,"median_seconds":30,"scope":"Actual full World Story render elapsed time, including any pauses; estimate available after at least three films."})
