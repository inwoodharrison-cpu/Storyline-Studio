"""Real local SQLite workflow and dry-run regression. No external requests."""
import datetime as dt
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from studio.engine import Store,WorkflowError,utc_now,SCENE_TYPES

class Engine(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.renders=self.root/"renders";self.renders.mkdir()
        self.env=patch.dict(os.environ,{"STUDIO_RENDER_ROOT":str(self.renders),"YOUTUBE_API_KEY":"",
           "STUDIO_OLLAMA_URL":"","STUDIO_OLLAMA_MODEL":""})
        self.env.start();self.addCleanup(self.env.stop)
        self.s=Store(self.root/"studio.sqlite")

    def source(self):
        return self.s.add_source({"url":"https://www.youtube.com/watch?v=abcdefghijk","title":"Observed source notes",
            "notes":"Creator observed deadpan practical advice, three escalating steps, unexpected punchline."})

    def draft(self):
        sid=self.source()["id"]
        return self.s.create_episode({"title":"How to give your kettle a performance review",
            "premise":"A kettle attends its annual performance review.","source_ids":[sid]})

    def advance_to_handoff(self,e):
        for stage in ("research","script","storyboard","review","render_handoff"):e=self.s.advance(e["id"],stage)
        return e

    def test_directed_cast_continuity(self):
        e=self.s.create_episode({"title":"Never shout encore on a plane","premise":"An overeager passenger causes endless landings."})
        e=self.advance_to_handoff(e)
        scenes=e["storyboard"]["scenes"]
        self.assertEqual([s["character"] for s in scenes],["milo","captain","none","clerk","milo","none"])
        self.assertEqual(len({s["location"] for s in scenes}),5)
        self.assertTrue(e["review"]["passed"])
    def test_barry_original_story_pacing_and_cast(self):
        e=self.s.create_episode({"title":"Why do self checkouts hate you?","premise":"Barry argues with a checkout and ends up classified as produce."})
        e=self.advance_to_handoff(e)
        self.assertTrue(e["review"]["passed"])
        self.assertEqual({x["character"] for x in e["storyboard"]["scenes"]},{"barry"})
        self.assertEqual(len({x["location"] for x in e["storyboard"]["scenes"]}),3)
        self.assertEqual(e["storyboard"]["duration_seconds"],42)
    def test_sources_ideas_and_revision(self):
        source=self.source();self.assertEqual(self.source()["id"],source["id"])
        ideas=self.s.generate_ideas([source["id"]],limit=5)
        self.assertEqual(len(ideas["ideas"]),5);self.assertIn("deadpan",ideas["observed_cues"])
        self.assertEqual(ideas["generation_mode"],"deterministic_original_bank")
        e=self.draft();e=self.s.advance(e["id"],"research");e=self.s.advance(e["id"],"script")
        self.assertEqual(e["script"]["generation_mode"],"deterministic_original_template")
        self.assertIn("tiny clipboard",e["script"]["narration"])
        self.assertNotIn("changes the story",e["script"]["narration"])
        self.assertTrue(all(x["scene_type"] in SCENE_TYPES for x in e["script"]["scenes"]))
        self.assertNotIn(e["title"],[x["title"] for x in self.s.generate_ideas([source["id"]],limit=10)["ideas"]])
        xp=self.s.state()["xp"]["workflow"]
        e=self.s.revise_episode(e["id"],{"custom_script":"If your kettle refuses to work, issue a tiny notice. Place a clipboard nearby, inspect the handle, and offer the kettle a promotion to manager."})
        self.assertEqual(e["status"],"draft");self.assertIsNone(e["script"])
        e=self.s.advance(e["id"],"research");e=self.s.advance(e["id"],"script")
        self.assertEqual(e["script"]["generation_mode"],"creator_supplied")
        self.assertEqual(self.s.state()["xp"]["workflow"],xp)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"local FFmpeg/ffprobe required")
    def test_actual_render_approval_schedule_dry_run_and_persistence(self):
        e=self.draft()
        with self.assertRaises(WorkflowError):self.s.advance(e["id"],"script")
        e=self.advance_to_handoff(e)
        self.assertTrue(e["review"]["passed"]);self.assertEqual(e["storyboard"]["duration_seconds"],41)
        self.assertIsNone(e["render"]);self.assertEqual(e["render_handoff"]["status"],"handoff_ready")
        with self.assertRaises(WorkflowError):self.s.approve(e["id"],"approved")
        fake=self.renders/"fake.mp4";fake.write_bytes(b"not a video")
        with self.assertRaises(WorkflowError):self.s.record_render(e["id"],fake)
        video=self.renders/"sample.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=96x160:d=1","-an","-c:v","libx264","-pix_fmt","yuv420p","-y",str(video)],check=True,timeout=20)
        e=self.s.record_render(e["id"],video,{"fixture":"silent generated test video"})
        self.assertGreater(e["render"]["bytes"],0);self.assertEqual(e["render"]["video_probe"]["width"],96)
        e=self.s.approve(e["id"],"approved","reviewed fixture")
        e=self.s.schedule(e["id"],utc_now(),["YouTube Shorts","TikTok"])
        e=self.s.advance(e["id"],"publish_dry_run")
        self.assertFalse(e["publication"]["live_posted"])
        self.assertIsNone(e["publication"]["external_post_id"])
        xp=self.s.state()["xp"]["total"]
        self.assertEqual(self.s.advance(e["id"],"publish_dry_run")["publication"],e["publication"])
        self.assertEqual(self.s.state()["xp"]["total"],xp)
        other=Store(self.root/"studio.sqlite")
        self.assertEqual(other.get_episode(e["id"])["status"],"dry_run_complete")
        self.assertEqual(other.state()["xp"]["total"],xp)
        self.assertFalse(other.state()["metrics"])

    def test_manual_metrics_pending_and_corrections(self):
        e=self.advance_to_handoff(self.draft());before=self.s.state()["xp"]["total"]
        stamp=utc_now()
        data={"platform":"TikTok","external_post_id":"manual-receipt-id","episode_id":e["id"],
              "observed_at":stamp,"views":12000,"likes":20,"source":"manual","verified":True}
        r=self.s.record_metrics(data);self.assertFalse(r["verified"])
        self.assertTrue(self.s.record_metrics(data)["deduplicated"])
        state=self.s.state();self.assertEqual(len(state["metrics"]),1)
        self.assertEqual(state["xp"]["total"],before);self.assertEqual(state["xp"]["milestones"],0)
        self.assertEqual(state["xp"]["pending_milestone_points"],100)
        self.assertEqual(state["milestones"][0]["status"],"pending_verification")
        self.assertIn("writer",state["milestones"][0]["participants"])
        self.s.record_metrics({**data,"views":9000})
        self.assertEqual(self.s.state()["xp"]["pending_milestone_points"],0)
        self.s.record_metrics({**data,"views":51000})
        state=self.s.state()
        self.assertEqual(state["xp"]["pending_milestone_points"],350)
        self.assertEqual(len(state["milestones"]),2)
        self.assertEqual(state["xp"]["total"],before)
        with self.assertRaises(WorkflowError):self.s.record_metrics({**data,"source":"connected_platform"})

    def test_validation_and_no_provider(self):
        with self.assertRaises(WorkflowError):self.s.discover_youtube("absurd comedy")
        self.assertEqual(self.s.state()["events"][0]["status"],"blocked")
        with self.assertRaises(WorkflowError):self.s.add_source({"url":"javascript:alert(1)","notes":"bad"})
        payload={"title":"Demo","premise":"A doorstop seeks office work.","idempotency_key":"sample"}
        e=self.s.create_episode(payload);self.assertEqual(self.s.create_episode(payload)["id"],e["id"])
        with self.assertRaises(WorkflowError):self.s.create_episode({**payload,"premise":"different"})
        with self.assertRaises(WorkflowError):self.s.schedule(e["id"],utc_now(),["TikTok"])
        with self.assertRaises(WorkflowError):self.s.record_metrics({"platform":"TikTok","external_post_id":"x","views":True})

if __name__=="__main__":unittest.main()

