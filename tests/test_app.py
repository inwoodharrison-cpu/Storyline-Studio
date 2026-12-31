import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from studio.engine import Store,WorkflowError
from studio import autopilot,publishing
from studio.reference import analyze_local
ROOT=Path(__file__).resolve().parents[1]
class AppWorkflow(unittest.TestCase):
    def test_daily_idempotence_and_review_gate(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as d:
            s=Store(Path(d)/"s.sqlite");autopilot.init(s)
            s.add_source({"title":"Observed fictional format","url":"https://example.test/reference","notes":"Reviewed hook and deadpan everyday object escalation."})
            autopilot.configure(s,{"enabled":True,"hour":9,"minute":0,"render_preview":False})
            now=dt.datetime(2027,1,6,12,tzinfo=dt.timezone.utc)
            r=autopilot.run(s,now=now);self.assertEqual(r["status"],"ready");self.assertEqual(len(s.state()["episodes"]),1)
            self.assertIsNone(autopilot.run(s,now=now));autopilot.run(s,force=True,now=now);self.assertEqual(len(s.state()["episodes"]),1)
            with self.assertRaises(WorkflowError):s.schedule(r["episode_id"],"2027-01-07T12:00:00Z",["tiktok"])
    def test_actual_reference_analysis(self):
        a=analyze_local(ROOT/"assets"/"encore"/"Encore-Six-Shot-Animation-Test.mp4")
        self.assertEqual((a["width"],a["height"]),(360,640));self.assertFalse(a["audio_present"]);self.assertGreater(a["estimated_shots"],0)
    def test_publication_request_has_native_ai_disclosure_and_no_ids(self):
        q={"title":"Original test","approval":{"decision":"approved"},"render":{"bytes":123},"schedule":{"platforms":["instagram_reels","tiktok","youtube_shorts"],"when":"2027-01-07T12:00:00Z"}}
        p=publishing.plan(q);self.assertFalse(p["live_posted"]);self.assertEqual(len(p["drafts"]),3)
        for d in p["drafts"]:
            self.assertIsNone(d["input"]["channelId"]);self.assertTrue(d["input"]["saveToDraft"]);self.assertTrue(next(iter(d["input"]["metadata"].values()))["isAiGenerated"])
        with self.assertRaises(ValueError):publishing.plan({**q,"approval":None})
