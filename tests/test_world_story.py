import copy
import tempfile
import unittest
from pathlib import Path
from studio.engine import Store, WorkflowError
from studio.style import Style
from studio import world_story, gamefilm, factory

def plan_fixture():
    lines=[
        "Right, get this. Every time someone clears a debt, their shoes double in size.",
        "Big Ears pays one coin and suddenly he needs a larger doorway.",
        "Ginger Man pays two coins and his shoes are taller than his table.",
        "Wide Head runs towards the shop but he cannot fit through the door.",
        "Pineapple Man tries to help and brings a chair for him to wait.",
        "Me? I keep my coins because I prefer shoes that fit.",
        "Then Grandad finds a bag of coins under the old kitchen table.",
        "He pays the shopkeeper and grows until he reaches the ceiling.",
        "Everyone gives him another coin so he can rescue the trapped shoppers.",
        "He floats above the street with the chair balanced underneath him.",
        "The shopkeeper says he has made enough money for a larger shop.",
        "Grandad smiles and walks away. He just wanted a bigger chair, so Grandma could finally sit beside him in comfort."
    ]
    cast=["ears","ginger","wide","pine","grandad"]
    out=[]
    for i,line in enumerate(lines):
        p="shop" if i<6 else "street"; who=[cast[i%5]]
        shots=[{"on":0,"who":who,"cam":"close" if i%2 else "medium","place":p,"face":"shock","do":"point"},{"on":4,"who":who,"cam":"insert","place":p,"thing":"coin" if i<8 else "chair"}]
        out.append({"say":line,"shots":shots})
    return {"writer_review":{"coherence":8,"visual_coverage":8,"payoff":8,"reason":"Synthetic test receipt"},"title":"Fixture only","places":{"shop":{"kind":"shop"},"street":{"kind":"street"}},"lines":out,"keys":["coin","chair"]}

class WorldStoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name)
        self.store=Store(base/"episode.sqlite")
        self.style=Style(base)
        self.pipeline=world_story.Pipeline(self.store,self.style)
    def test_lease_approval_and_idempotent_episode(self):
        self.assertIsNone(self.pipeline.claim(True,True))
        self.style.choose({"world_story_enabled":True,"ask":False})
        self.assertIsNone(self.pipeline.claim(False,True))
        task=self.pipeline.claim(True,True);self.assertTrue(task)
        self.assertIsNone(self.pipeline.claim(True,True))
        result=self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"plan":plan_fixture()})
        self.assertEqual(result,self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"plan":plan_fixture()}))
        self.assertEqual(len(self.store.state()["episodes"]),1)
        e=self.store.get_episode(result["episode_id"])
        self.assertTrue(e["review"]["passed"]);self.assertTrue(world_story.plan_for(e))
        self.assertTrue(self.style.needs_ok(e)) # global ask=False must not bypass World Story approval
        self.assertIsNone(world_story.eligible(self.store,self.style))
        self.assertEqual(self.pipeline.status()["awaiting_approval"],1)
        self.assertEqual(gamefilm.queue(self.store,self.style,lambda e:False),[])
        with self.assertRaises(WorkflowError):gamefilm.check(self.store,self.style,e["id"])
        self.style.green(e["id"],e)
        self.assertEqual(world_story.eligible(self.store,self.style),e["id"])
        attempt=self.store.start_render_job(e["id"],"full","world_edge")
        self.assertTrue(attempt>0)
        self.store.finish_render_job(attempt,"interrupted")
        with self.assertRaises(WorkflowError):self.store.start_render_job(e["id"],"full","kokoro")
        self.assertEqual(self.pipeline.status()["interrupted"],1)
        self.assertTrue(self.pipeline.status()["recent"][0]["retryable"])
        self.assertIsNone(world_story.eligible(self.store,self.style))
        f=factory.view(self.store,{},needs_ok=self.style.needs_ok)
        self.assertEqual(f["episodes"][0]["format"],"world");self.assertFalse(f["episodes"][0]["needs_ok"])
        # Attempt to use old script-only editor is refused, not silently converted.
        changed=copy.deepcopy(e["storyboard"]["scenes"]);changed[0]["narration"]="Different narration."
        with self.assertRaises(WorkflowError):self.store.revise_episode(e["id"],{"storyboard":{"scenes":changed},"script":{"scenes":changed}})
        self.assertEqual(world_story.digest(world_story.plan_for(self.store.get_episode(e["id"]))),world_story.digest(world_story.plan_for(e)))
    def test_validation_drops_untrusted_fields_and_rejects_bad_shots(self):
        p=plan_fixture();p["voice"]={"provider":"paid"};p["music"]="copied";p["cast"]={"ears":{"existing":"../../../secret"}}
        good=world_story.validate(p);self.assertEqual(good["voice"]["provider"],"free");self.assertEqual(good["music"],"none");self.assertEqual(good["cast"]["ears"]["existing"],"big-ears")
        p["lines"][0]["shots"][0]["who"]=["unknown"]
        with self.assertRaises(WorkflowError):world_story.validate(p)
    def test_approval_is_bound_to_exact_plan(self):
        p=world_story.validate(plan_fixture());e={"id":2,"storyboard":{"world_plan":p}}
        self.style.green(2,e);self.assertFalse(self.style.needs_ok(e))
        e["storyboard"]["world_plan"]["title"]="Changed";self.assertTrue(self.style.needs_ok(e))
    def test_revision_uses_new_version_and_requires_new_approval(self):
        self.style.choose({"world_story_enabled":True})
        orig=self.pipeline.claim(True,True)
        ep_id=self.pipeline.submit(orig["token"],{"lease_id":orig["lease_id"],"plan":plan_fixture()})["episode_id"]
        ep=self.store.get_episode(ep_id);self.style.green(ep_id,ep)
        token=self.pipeline.request_revision(ep_id,"Make the last reaction more surprised.")
        task=self.pipeline.claim(True,True)
        self.assertEqual(task["token"],token);self.assertEqual(task["revision"]["instruction"],"Make the last reaction more surprised.")
        changed=copy.deepcopy(task["revision"]["plan"])
        changed["lines"][-1]["shots"][0]["face"]="shock" if changed["lines"][-1]["shots"][0]["face"]!="shock" else "confused"
        changed["writer_review"]={"coherence":8,"visual_coverage":8,"payoff":8,"reason":"Synthetic revision receipt"}
        new=self.pipeline.submit(token,{"lease_id":task["lease_id"],"plan":changed})["episode_id"]
        self.assertNotEqual(new,ep_id)
        self.assertTrue(self.style.needs_ok(self.store.get_episode(new)))
        self.assertEqual(world_story.digest(world_story.plan_for(self.store.get_episode(ep_id))),world_story.digest(world_story.plan_for(ep)))
    def test_visual_revision_preserves_other_shots_and_words(self):
        self.style.choose({"world_story_enabled":True})
        t=self.pipeline.claim(True,True)
        e=self.pipeline.submit(t["token"],{"lease_id":t["lease_id"],"plan":plan_fixture()})["episode_id"]
        self.pipeline.request_revision(e,"Make this reaction confused.",shot_idx=0,visual_only=True)
        revision=self.pipeline.claim(True,True)
        p=copy.deepcopy(revision["revision"]["plan"])
        p["lines"][0]["shots"][0]["face"]="confused"
        p["writer_review"]={"coherence":8,"visual_coverage":8,"payoff":8,"reason":"Synthetic receipt"}
        # Even a valid overall script must not silently edit another shot.
        invalid=copy.deepcopy(p);invalid["lines"][0]["shots"][1]["thing"]="chair"
        self.assertEqual(self.pipeline.submit(revision["token"],{"lease_id":revision["lease_id"],"plan":invalid})["status"],"failed")
        self.pipeline.request_revision(e,"Make this reaction confused.",shot_idx=0,visual_only=True)
        revision=self.pipeline.claim(True,True)
        result=self.pipeline.submit(revision["token"],{"lease_id":revision["lease_id"],"plan":p})
        self.assertEqual(result["status"],"complete")
        new=world_story.plan_for(self.store.get_episode(result["episode_id"]))
        old=world_story.plan_for(self.store.get_episode(e))
        self.assertEqual(new["lines"][0]["say"],old["lines"][0]["say"])
        self.assertEqual(new["lines"][0]["shots"][1],old["lines"][0]["shots"][1])
    def test_old_clay_never_dispatched_as_world(self):
        self.style.choose({"world_story_enabled":True})
        e=self.store.create_episode({"title":"Original clay","premise":"A funny ordinary occurrence"})
        self.assertIsNone(world_story.plan_for(e));self.assertIsNone(world_story.eligible(self.store,self.style))
    def test_batch_target_and_actual_writer_receipts(self):
        self.style.choose({"world_story_enabled":True,"world_daily_target":7})
        with self.assertRaises(WorkflowError):self.style.choose({"world_daily_target":20})
        task=self.pipeline.claim(True,True)
        rejected={"title":"Bad candidate","status":"rejected","scores":{"coherence":3,"visual_coverage":5,"payoff":1},"reason":"No consequence"}
        accepted={"title":"Fixture only","status":"accepted","scores":{"coherence":8,"visual_coverage":8,"payoff":8},"reason":"Synthetic review receipt"}
        p={"lease_id":task["lease_id"],"plan":plan_fixture(),"history":[rejected,accepted]}
        result=self.pipeline.submit(task["token"],p)
        self.assertEqual(result,self.pipeline.submit(task["token"],p))
        s=self.pipeline.status()
        self.assertEqual(s["daily"]["target"],7)
        self.assertEqual(s["daily"]["scripted"],1)
        self.assertEqual(s["daily"]["approved"],0)
        self.assertEqual(s["daily"]["remaining"],7)
        self.assertEqual(len(s["writer_history"]),2)
        self.assertEqual({x["status"] for x in s["writer_history"]},{"accepted","rejected"})
    def test_london_day_bounds_across_dst(self):
        from datetime import datetime,timezone
        from studio.missions import uk_day_bounds
        self.assertEqual(uk_day_bounds(datetime(2027,3,28,12,tzinfo=timezone.utc)),("2027-03-28T00:00:00Z","2027-03-28T23:00:00Z"))
        self.assertEqual(uk_day_bounds(datetime(2027,10,31,12,tzinfo=timezone.utc)),("2027-10-30T23:00:00Z","2027-11-01T00:00:00Z"))
    def test_revision_reclaim_rejects_stale_lease(self):
        import time
        self.style.choose({"world_story_enabled":True})
        t=self.pipeline.claim(True,True)
        e=self.pipeline.submit(t["token"],{"lease_id":t["lease_id"],"plan":plan_fixture()})["episode_id"]
        self.pipeline.request_revision(e,"Change the face.",shot_idx=0,visual_only=True)
        r=self.pipeline.claim(True,True)
        self.assertTrue(self.pipeline.renew(r["token"],r["lease_id"]))
        with self.store.connect(True) as c:
            c.execute("UPDATE world_writer_jobs SET issued=? WHERE token=?",(time.time()-1300,r["token"]))
        renewed=self.pipeline.claim(True,True)
        self.assertEqual(renewed["token"],r["token"])
        self.assertNotEqual(renewed["lease_id"],r["lease_id"])
        self.assertFalse(self.pipeline.renew(r["token"],r["lease_id"]))
        with self.assertRaises(WorkflowError):
            self.pipeline.submit(r["token"],{"lease_id":r["lease_id"],"plan":plan_fixture()})
        self.assertTrue(self.pipeline.renew(renewed["token"],renewed["lease_id"]))
    def test_wardrobe_is_part_of_exact_approval_and_legacy_unchanged(self):
        from studio.world_render import normalized_plan
        original=world_story.validate(plan_fixture())
        self.assertEqual(world_story.validate(original),original)
        dressed=plan_fixture();dressed["cast"]={"ears":{"outfit":1,"existing":"wrong.glb"},"grandad":{"outfit":3}}
        plan=world_story.validate(dressed)
        self.assertEqual(plan["cast"]["ears"],{"existing":"big-ears","kind":"adult","outfit":1})
        self.assertEqual(normalized_plan(plan)["cast"],plan["cast"])
        self.assertTrue(world_story.needs_wardrobe(plan))
        self.assertNotEqual(world_story.digest(plan),world_story.digest(original))
        self.style.green(1,{"storyboard":{"world_plan":original}})
        self.assertTrue(self.style.needs_ok({"id":1,"storyboard":{"world_plan":plan}}))
        for bad in (-1,4,True,"2"):
            dressed["cast"]["ears"]["outfit"]=bad
            with self.assertRaises(WorkflowError):world_story.validate(dressed)
    def test_shared_hq_uses_current_renderer_and_does_not_change_old_plans(self):
        p=plan_fixture();p["places"]["shop"]["kind"]="studio_hq"
        checked=world_story.validate(p)
        self.assertTrue(world_story.shared_set(checked))
        self.assertTrue(world_story.needs_current_renderer(checked))
        self.assertFalse(world_story.shared_set(world_story.validate(plan_fixture())))
    def test_queued_worker_paused_active_stale_and_wardrobe_state(self):
        import time
        self.style.choose({"world_story_enabled":True})
        t=self.pipeline.claim(True,True);p=plan_fixture();p["cast"]={"ears":{"outfit":2}}
        e=self.pipeline.submit(t["token"],{"lease_id":t["lease_id"],"plan":p})["episode_id"]
        self.style.green(e,self.store.get_episode(e))
        self.assertIsNone(world_story.eligible(self.store,self.style,wardrobe_ready=False))
        self.assertEqual(self.pipeline.status(wardrobe_ready=False)["recent"][0]["status"],"worker_update")
        self.store.start_render_job(e,"full","world_edge")
        self.assertEqual(self.pipeline.status()["recent"][0]["status"],"queued_pc")
        live={e:{"status":"running","stage":"Paused while using PC","progress_at":time.time()}}
        self.assertEqual(self.pipeline.status(live)["paused"],1)
        self.assertFalse(self.pipeline.status(live)["batch"]["running"])
        live[e].update(stage="Encoding",progress_at=time.time())
        self.assertEqual(self.pipeline.status(live)["in_render"],1)
        self.assertTrue(self.pipeline.status(live)["batch"]["running"])
        live[e]["progress_at"]=time.time()-100
        self.assertEqual(self.pipeline.status(live)["in_render"],0)
    def test_full_render_alerts_exclude_preview_and_missing_and_batch_once(self):
        import shutil,subprocess
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):self.skipTest("FFmpeg unavailable")
        from unittest.mock import patch
        self.style.choose({"world_story_enabled":True})
        t=self.pipeline.claim(True,True);e=self.pipeline.submit(t["token"],{"lease_id":t["lease_id"],"plan":plan_fixture()})["episode_id"]
        self.style.green(e,self.store.get_episode(e))
        self.store.render_root.mkdir(parents=True,exist_ok=True)
        path=self.store.render_root/"preview.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=red:s=360x640:d=0.1:r=10","-c:v","libx264","-pix_fmt","yuv420p",str(path)],check=True,timeout=20)
        self.store.record_render(e,path,{"quality":"preview"})
        self.assertEqual(self.pipeline.alerts(),[])
        self.assertEqual(self.pipeline.daily()["filmed"],0)
        self.assertEqual(self.pipeline.daily()["previews"],1)
        self.assertEqual(self.pipeline.status()["recent"][0]["status"],"preview_ready")
        full=self.store.render_root/"full.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=1080x1920:d=0.1:r=10","-threads","1","-c:v","libx264","-pix_fmt","yuv420p",str(full)],check=True,timeout=20)
        self.store.record_render(e,full,{"quality":"full"})
        a=self.pipeline.alerts()
        self.assertEqual(len(a),1);self.assertEqual(a[0]["kind"],"review")
        self.assertEqual(self.pipeline.daily()["filmed"],1)
        self.assertEqual(self.pipeline.status()["awaiting_video_review"],1)
        full.unlink()
        self.assertEqual(self.pipeline.alerts(),[])
        self.assertEqual(self.pipeline.status()["missing_artifacts"],1)
        self.assertEqual(self.pipeline.status()["completed"],0)
        with patch.object(self.pipeline,"daily",return_value={"date":"2027-01-02","approved":5,"target":5,"goal_met":True}):
            self.pipeline.goal_receipt();self.pipeline.goal_receipt()
        self.assertEqual([x["kind"] for x in self.pipeline.alerts()],["batch"])
    def test_worker_failure_no_fake_draft(self):
        self.style.choose({"world_story_enabled":True});task=self.pipeline.claim(True,True)
        self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"error":"No local model response"})
        self.assertEqual(self.store.state()["episodes"],[]);self.assertIsNone(self.pipeline.claim(True,True))
