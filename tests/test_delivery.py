"""Private metadata export and exact approved-render caption persistence."""
import csv
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from studio.engine import Store, WorkflowError
from studio.style import Style
from studio import delivery, kit, world_story
from tests.test_world_story import plan_fixture


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"Local ffmpeg/ffprobe required")
class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.root=self.base/"renders";self.root.mkdir()
        env=patch.dict(os.environ,{"STUDIO_RENDER_ROOT":str(self.root),"STUDIO_OLLAMA_URL":"","STUDIO_OLLAMA_MODEL":""})
        env.start();self.addCleanup(env.stop)
        self.store=Store(self.base/"studio.sqlite")
        self.style=Style(self.base);self.pipeline=world_story.Pipeline(self.store,self.style)
        self.style.choose({"world_story_enabled":True})
        job=self.pipeline.claim(True,True)
        self.id=self.pipeline.submit(job["token"],{"lease_id":job["lease_id"],"plan":plan_fixture()})["episode_id"]
        self.style.green(self.id,self.store.get_episode(self.id))
        self.path=self.root/"fixture.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=96x160:d=2","-an","-c:v","libx264","-threads","1","-pix_fmt","yuv420p","-y",str(self.path)],check=True,timeout=15)
        self.store.record_render(self.id,self.path,{"quality":"full","renderer":{"shot_timing":[
           {"idx":10,"source":0,"line":1,"start":0.0,"end":0.5},
           {"idx":11,"source":1,"line":1,"start":0.5,"end":1.0},
           {"idx":12,"source":1,"line":1,"start":1.0,"end":1.2},
           {"idx":2,"line":7,"start":1.2,"end":2.0}],"private_token":"DO-NOT-EXPORT"}})
        self.sha=self.store.get_episode(self.id)["render"]["sha256"]

    def approve(self):
        self.store.approve(self.id,"approved")

    def save(self,platform="tiktok",caption="A real owner caption",sha=None):
        return kit.save_caption(self.store,self.id,{"platform":platform,"caption":caption,"render_sha256":self.sha if sha is None else sha})

    def test_requires_approved_exact_full_render(self):
        self.assertFalse(kit.post_view(self.store,self.id)["delivery_ready"])
        with self.assertRaises(WorkflowError):self.save()
        with self.assertRaises(WorkflowError):delivery.create_packet(self.store,self.id)
        self.approve()
        with self.assertRaises(WorkflowError):self.save(sha="0"*64)
        with self.assertRaises(WorkflowError):self.save(platform="unknown")
        with self.assertRaises(WorkflowError):self.save(caption="")
        with self.assertRaises(WorkflowError):self.save(caption="x"*1801)
        self.assertTrue(kit.post_view(self.store,self.id)["delivery_ready"])

    def test_saved_captions_are_per_platform_and_durable(self):
        self.approve();self.save(caption="TikTok copy");self.save("instagram_reels","Instagram copy")
        other=Store(self.base/"studio.sqlite");info=kit.post_view(other,self.id)
        self.assertEqual(info["captions"]["tiktok"]["caption"],"TikTok copy")
        self.assertEqual(info["captions"]["instagram_reels"]["caption"],"Instagram copy")
        self.assertFalse(info["captions"]["youtube_shorts"]["saved"])
        self.assertEqual(info["render_sha256"],self.sha)
        self.assertFalse(info["metrics_verified"])
        # Legacy renderer string does not crash suggested captions.
        self.assertIsInstance(kit.caption({"id":1,"premise":"A kettle talks.","render":{"metadata":{"renderer":"game_studio"}}}),str)

    def test_packet_verified_hash_metadata_only_and_unambiguous_times(self):
        self.approve();self.save(caption="TikTok copy")
        with zipfile.ZipFile(io.BytesIO(delivery.create_packet(self.store,self.id))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","script.txt","shots.json","shots.csv","caption-tiktok.txt","caption-instagram_reels.txt","caption-youtube_shorts.txt","six-act-plan.json","character-bible.json"})
            m=json.loads(z.read("manifest.json"));self.assertEqual(m["video"]["sha256"],self.sha);self.assertEqual(m["video"]["bytes"],self.path.stat().st_size)
            self.assertEqual(z.read("caption-tiktok.txt").decode(),"TikTok copy")
            self.assertEqual(z.read("script.txt").decode().splitlines()[0],plan_fixture()["lines"][0]["say"])
            data=json.loads(z.read("shots.json"));shots=data["shots"]
            self.assertEqual(shots[0]["start"],0.0);self.assertEqual(shots[0]["end"],0.5)
            self.assertIsNone(shots[1]["start"]);self.assertIsNone(shots[2]["start"])
            self.assertFalse(any(b"DO-NOT-EXPORT" in z.read(n) for n in z.namelist()))
            rows=list(csv.DictReader(io.StringIO(z.read("shots.csv").decode())))
            self.assertEqual(rows[0]["start"],"0.0");self.assertEqual(rows[1]["start"],"")
        # Same size, altered bytes: cheap availability alone is insufficient.
        content=self.path.read_bytes();self.path.write_bytes(content[:-1]+bytes([content[-1]^1]))
        with self.assertRaises(WorkflowError):self.save()
        with self.assertRaises(WorkflowError):delivery.create_packet(self.store,self.id)

    def test_reopened_approval_cannot_deliver(self):
        self.approve();self.save()
        self.store.reopen(self.id)
        with self.assertRaises(WorkflowError):delivery.create_packet(self.store,self.id)
        with self.assertRaises(WorkflowError):self.save()
