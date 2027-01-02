import copy
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import world_story as W
from studio.engine import Store,WorkflowError,utc_now
from studio.style import Style
from tests.test_world_story import plan_fixture

class WorldBriefTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name);self.store=Store(root/"studio.sqlite3");self.style=Style(root)
        self.pipeline=W.Pipeline(self.store,self.style)
    def submit(self,task,title="Brief fixture",alignment=8):
        p=plan_fixture();p["title"]=title
        if task.get("brief"):p["writer_review"]["brief_alignment"]=alignment
        return self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"plan":p})
    def test_owner_queue_priority_capability_and_exact_approval(self):
        item=self.pipeline.enqueue_brief({"title":"Coin chair","brief":"Coins enlarge a chair.","request_id":"request-1"})
        self.assertEqual(item["state"],"queued");self.assertEqual(item["status"],"queued")
        self.assertEqual(self.pipeline.enqueue_brief({"title":"Coin chair","text":"Coins enlarge a chair.","request_id":"request-1"})["id"],item["id"])
        with self.assertRaises(WorkflowError):self.pipeline.enqueue_brief({"title":"Coin chair","text":"Different text","request_id":"request-1"})
        self.assertIsNone(self.pipeline.claim(True,True)) # old worker; auto disabled
        self.assertEqual(self.pipeline.briefs()["counts"]["queued"],1)
        # Explicit owner brief is not blocked by autonomous-mode or daily target.
        task=self.pipeline.claim(True,True,briefs=True)
        self.assertEqual(task["brief"]["id"],item["id"]);self.assertEqual(task["brief"]["text"],item["text"])
        self.assertEqual(self.pipeline.briefs()["counts"]["writing"],1)
        self.assertIsNone(self.pipeline.claim(True,True,briefs=True))
        result=self.submit(task)
        self.assertEqual(result,self.submit(task))
        self.assertEqual(self.pipeline.briefs()["counts"]["complete"],1)
        linked=self.pipeline.briefs()["items"][0]
        self.assertEqual(linked["episode_id"],result["episode_id"])
        self.assertEqual(linked["attempts"],1)
        self.assertNotIn("token",linked)
        ep=self.store.get_episode(result["episode_id"])
        self.assertEqual(ep["premise"],item["text"])
        self.assertTrue(self.style.needs_ok(ep))
        self.assertIsNone(W.eligible(self.store,self.style))
        self.assertEqual(len(self.store.state()["episodes"]),1)
    def test_master_mode_blocks_old_autonomous_worker_only(self):
        self.style.choose({"world_story_enabled":True})
        self.assertIsNone(self.pipeline.claim(True,True,require_topics=True))
        self.assertFalse(self.pipeline.status()["ready"])
        new=self.pipeline.claim(True,True,briefs=True,topics=True,require_topics=True)
        self.assertTrue(new["shortlist_required"])
        self.assertTrue(self.pipeline.status()["ready"])
    def test_old_worker_automatic_generation_does_not_consume_brief(self):
        item=self.pipeline.enqueue_brief({"text":"Original owner request."})
        self.style.choose({"world_story_enabled":True})
        auto=self.pipeline.claim(True,True)
        self.assertNotIn("brief",auto)
        self.submit(auto,"Auto fixture")
        task=self.pipeline.claim(True,True,briefs=True)
        self.assertEqual(task["brief"]["id"],item["id"])
    def test_failed_review_retry_keeps_history_and_new_writer_lease(self):
        row=self.pipeline.enqueue_brief({"text":"A chair grows from coins."})
        first=self.pipeline.claim(True,True,briefs=True)
        failed=self.submit(first,alignment=3)
        self.assertEqual(failed["status"],"failed")
        self.assertEqual(self.pipeline.briefs()["items"][0]["state"],"failed")
        self.pipeline.retry_brief(row["id"])
        second=self.pipeline.claim(True,True,briefs=True)
        self.assertNotEqual(first["token"],second["token"])
        self.assertNotEqual(first["lease_id"],second["lease_id"])
        with self.assertRaises(WorkflowError):self.submit(first,alignment=8)
        result=self.submit(second,alignment=8)
        self.assertTrue(result["episode_id"])
        self.assertEqual(self.pipeline.briefs()["items"][0]["attempts"],2)
        with self.store.connect() as c:self.assertEqual(c.execute("SELECT COUNT(*) FROM world_writer_jobs WHERE brief_id=?",(row["id"],)).fetchone()[0],2)
        with self.assertRaises(WorkflowError):self.pipeline.retry_brief(row["id"])
    def test_expired_brief_recover_partial_exact_episode(self):
        row=self.pipeline.enqueue_brief({"text":"A coin makes a chair grow."})
        task=self.pipeline.claim(True,True,briefs=True)
        plan=W.validate(plan_fixture());s=W.scenes(plan)
        ep=self.store.create_episode({"title":plan["title"],"premise":row["text"],"idempotency_key":"world-brief-"+str(row["id"]),
            "script":{"scenes":s},"storyboard":{"scenes":s,"world_plan":plan}})
        digest=W.digest(W.plan_for(ep))
        with self.store.connect(True) as c:c.execute("UPDATE world_writer_jobs SET issued=? WHERE token=?",(time.time()-1300,task["token"]))
        failed=self.pipeline.briefs()["items"][0];self.assertEqual(failed["state"],"failed");self.assertEqual(failed["episode_id"],ep["id"])
        self.pipeline.retry_brief(row["id"])
        self.assertIsNone(self.pipeline.claim(True,True,briefs=True)) # server resumes exact existing stages
        complete=self.pipeline.briefs()["items"][0]
        self.assertEqual(complete["state"],"complete");self.assertEqual(complete["episode_id"],ep["id"])
        ready=self.store.get_episode(ep["id"]);self.assertTrue(ready["render_handoff"])
        self.assertEqual(W.digest(W.plan_for(ready)),digest)
        self.assertEqual(len(self.store.state()["episodes"]),1)
    def test_revision_precedes_brief_and_cancel_is_safe(self):
        self.style.choose({"world_story_enabled":True})
        old=self.pipeline.claim(True,True);ep=self.submit(old,"Existing world")["episode_id"]
        revision=self.pipeline.request_revision(ep,"Make last reaction stronger.")
        item=self.pipeline.enqueue_brief({"text":"Another owner story."})
        task=self.pipeline.claim(True,True,briefs=True)
        self.assertEqual(task["token"],revision)
        self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"error":"fixture blocked"})
        cancelled=self.pipeline.cancel_brief(item["id"]);self.assertEqual(cancelled["state"],"cancelled")
        with self.assertRaises(WorkflowError):self.pipeline.retry_brief(item["id"])
    def test_owner_learning_uses_real_decisions_not_metrics_or_replacements(self):
        def fake(ident,title,decision,quality="full",notes=""):
            return {"id":ident,"title":title,"premise":"Original premise","storyboard":{"world_plan":W.validate(plan_fixture())},
                    "approval":{"decision":decision,"notes":notes,"at":utc_now()},"render":{"metadata":{"quality":quality}}}
        episodes=[fake(1,"Like","approved",notes="Good reveal"),fake(2,"Bin","rejected",notes="Too predictable"),
                  fake(3,"Draft","approved","preview"),fake(4,"Replacement","rejected",notes="Replaced by episode 5"),
                  {"id":6,"title":"No decision","premise":"Other","storyboard":{"world_plan":W.validate(plan_fixture())}}]
        feedback=self.pipeline.learning(episodes)
        self.assertEqual({x["episode_id"] for x in feedback},{1,2})
        prompt=W.prompt([],brief={"title":"Requested","text":"A chair grows."},learning=feedback)
        self.assertIn("Too predictable",prompt);self.assertIn("A chair grows.",prompt);self.assertIn("not views",prompt)
    def test_generation_includes_brief_alignment_review(self):
        candidate=plan_fixture()
        called=[]
        def ask(prompt):called.append(prompt);return copy.deepcopy(candidate)
        def review(prompt):called.append(prompt);return {"coherence":8,"visual_coverage":8,"payoff":9,"brief_alignment":8,"reason":"Matches request"}
        result=W.generate(ask,[],review,[],brief={"title":"Chair","text":"A coin makes a chair grow."},learning=[])
        self.assertEqual(result["writer_review"]["brief_alignment"],8)
        self.assertIn("A coin makes a chair grow.",called[0]);self.assertIn("brief_alignment",called[1])
    def test_worker_briefs_migration_and_update_blocker(self):
        with self.store.connect(True) as c:
            c.execute("DROP TABLE world_worker")
            c.execute("CREATE TABLE world_worker(id INTEGER PRIMARY KEY,seen REAL NOT NULL,writer INTEGER NOT NULL,renderer INTEGER NOT NULL)")
            c.execute("INSERT INTO world_worker VALUES(1,?,1,1)",(time.time(),))
        pipeline=W.Pipeline(self.store,self.style)
        pipeline.enqueue_brief({"text":"Original request."})
        status=pipeline.status()
        self.assertFalse(status["worker"]["briefs"])
        self.assertTrue(any("Update the connected PC worker" in x for x in status["blockers"]))
        task=pipeline.claim(True,True,briefs=True)
        self.assertTrue(task["brief"]);self.assertTrue(pipeline.status()["worker"]["briefs"])
        pipeline.heartbeat(True,True)
        self.assertFalse(pipeline.status()["worker"]["briefs"])
    def test_only_real_fresh_public_receipt_topics_are_exposed(self):
        from datetime import datetime,timezone,timedelta
        now=datetime.now(timezone.utc);fresh=(now-timedelta(hours=1)).isoformat();old=(now-timedelta(days=4)).isoformat()
        with self.store.connect(True) as c:
            for url,title,when,kind in [
              ("https://www.youtube.com/watch?v=AbCdEfG1234","Unquoted supermarket title SECRET ALPHA",fresh,"youtube_metadata"),
              ("https://www.youtube.com/watch?v=AbCdEfG1235","Airport SECRET STALE",old,"youtube_metadata"),
              ("https://www.youtube.com/watch?v=AbCdEfG1236","Pet SECRET MANUAL",fresh,"manual_observation"),
              ("https://notyoutube.example/watch?v=AbCdEfG1237","Office spoofed",fresh,"youtube_metadata"),
            ]:
                c.execute("INSERT INTO sources(url,title,notes,observed_at,kind,created_at) VALUES(?,?,?,?,?,?)",(url,title,"fixture",when,kind,when))
            c.execute("INSERT INTO events(agent,action,status,message,details,created_at) VALUES('research','trend_search','complete','fixture',?,?)",
                      (json.dumps({"videos":[{"title":"Supermarket duplicated","views":12345,"url":"AbCdEfG1234"},
                                            {"title":"Kitchen coffee SECRET BETA","views":45678,"url":"Zyxwvut4321"}]}),fresh))
        evidence=W.research_context(self.store,now=now)
        self.assertEqual(evidence["fresh_unique_videos"],2)
        self.assertEqual(evidence["sources"],{"official_metadata":1,"pc_observed_metadata":1})
        self.assertEqual(evidence["stale_receipts"],1)
        self.assertEqual(evidence["unknown_or_invalid_receipts"],1)
        serialized=json.dumps(evidence);self.assertNotIn("SECRET",serialized);self.assertNotIn("12345",serialized);self.assertNotIn("youtube.com",serialized)
        self.assertIn("shopping and queues",serialized);self.assertIn("food and drink",serialized)
        item=self.pipeline.enqueue_brief({"text":"An original shopping rule."})
        task=self.pipeline.claim(True,True,briefs=True)
        self.assertEqual(task["research"]["fresh_unique_videos"],2)
        prompt=W.prompt([],brief=task["brief"],research=task["research"])
        self.assertNotIn("SECRET",prompt);self.assertIn("Local public metadata topic evidence",prompt)
    def test_interrupted_attempt_requires_explicit_retry(self):
        self.style.choose({"world_story_enabled":True})
        ep=self.submit(self.pipeline.claim(True,True),"Interrupted fixture")["episode_id"]
        self.style.green(ep,self.store.get_episode(ep))
        attempt=self.store.start_render_job(ep,"full","world_edge")
        self.assertIsNone(W.eligible(self.store,self.style))
        self.store.finish_render_job(attempt,"interrupted")
        self.assertIsNone(W.eligible(self.store,self.style))
        status=self.pipeline.status()
        self.assertEqual(status["interrupted"],1)
        item=status["recent"][0];self.assertEqual(item["status"],"interrupted");self.assertTrue(item["retryable"])
    def test_status_aliases_and_invalid_input(self):
        with self.assertRaises(WorkflowError):self.pipeline.enqueue_brief({"brief":"A","text":"B"})
        with self.assertRaises(WorkflowError):self.pipeline.enqueue_brief({"text":"x"*1201})
        item=self.pipeline.enqueue_brief({"text":"Queued."})
        self.assertEqual(self.pipeline.briefs()["briefs"],self.pipeline.briefs()["items"])
        with self.assertRaises(WorkflowError):self.pipeline.retry_brief(item["id"])
        self.assertIsInstance(self.pipeline.status(recent_limit=500)["recent"],list)

if __name__=="__main__":unittest.main()

class WorldTopicTests(WorldBriefTests):
    # Reuse only the setup and helper; inherited tests remain valid with legacy workers.
    def topics(self):
        rules=[
            "Every paid debt doubles the size of shoes",
            "Any doorbell rings whenever someone tells a lie",
            "Dropped birthday cakes become tiny floating clouds",
            "Each sincere compliment makes a house glow brighter",
            "Umbrellas shrink when their owner complains about rain",
            "Mirrors turn silent apologies into visible hearts",
            "A forgotten grocery bag floats towards the moon",
            "Grandad's chair grows taller during any loud sneeze",
            "Every unanswered phone call fills a cup",
            "Cats become smaller when neighbours exchange gifts",
        ]
        return {"topics":[{"title":"Fixture only" if i==0 else "Idea "+str(i),"rule":rule,"exception":"I cannot obey the unusual effect.","climax":"The narrator makes a brave choice.","hook":"A visible surprise has a human payoff."} for i,rule in enumerate(rules)],"selected":0,"selection_reason":"Clear physical comedy with a compassionate payoff."}
    def test_shortlist_generation_and_exact_selected_script(self):
        calls=[];receipt={}
        def ask(prompt):
            calls.append(prompt)
            return self.topics() if "PHASE 1:" in prompt else plan_fixture()
        def review(prompt):
            calls.append(prompt);return {"coherence":8,"visual_coverage":8,"payoff":8,"reason":"Matches selected rule"}
        result=W.generate(ask,[],review,[],shortlist=receipt)
        self.assertEqual(len(receipt["topics"]),10)
        self.assertEqual(result["title"],receipt["topics"][0]["title"])
        self.assertEqual(len(calls),3)
        self.assertIn("SELECTED PHASE ONE CONCEPT",calls[2])
    def test_server_persists_validated_receipt_separate_from_approval(self):
        self.style.choose({"world_story_enabled":True})
        task=self.pipeline.claim(True,True,briefs=True,topics=True)
        self.assertTrue(task["shortlist_required"])
        self.assertTrue(self.pipeline.status()["worker"]["topics"])
        result=self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"shortlist":self.topics(),"plan":plan_fixture()})
        self.assertEqual(result["status"],"complete")
        status=self.pipeline.status();self.assertEqual(len(status["topics"]),10)
        self.assertEqual(sum(t["selected"] for t in status["topics"]),1)
        self.assertEqual(status["topic_receipt"]["episode_id"],result["episode_id"])
        ep=self.store.get_episode(result["episode_id"]);self.assertTrue(self.style.needs_ok(ep));self.assertNotIn("shortlist",W.plan_for(ep))
    def test_shortlist_rejects_duplicate_and_fabricated_selection(self):
        t=self.topics();t["topics"][1]["rule"]=t["topics"][0]["rule"]
        with self.assertRaises(WorkflowError):W.topic_receipt(t)
        t=self.topics();t["selected"]=True
        with self.assertRaises(WorkflowError):W.topic_receipt(t)
        with self.assertRaises(WorkflowError):W.topic_receipt(self.topics(),[{"title":"Fixture only"}])
        self.style.choose({"world_story_enabled":True});task=self.pipeline.claim(True,True,topics=True)
        result=self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"plan":plan_fixture()})
        self.assertEqual(result["status"],"failed");self.assertEqual(self.pipeline.status()["topics"],[])
    def test_valid_shortlist_preserved_when_script_does_not_match(self):
        self.style.choose({"world_story_enabled":True});task=self.pipeline.claim(True,True,topics=True)
        t=self.topics();t["selected"]=1
        result=self.pipeline.submit(task["token"],{"lease_id":task["lease_id"],"shortlist":t,"plan":plan_fixture()})
        self.assertEqual(result["status"],"failed")
        self.assertEqual(self.pipeline.status()["topic_receipt"]["status"],"failed")
        self.assertEqual(self.pipeline.status()["topics"][1]["selected"],True)
        self.assertEqual(self.store.state()["episodes"],[])
    def test_owner_brief_bypasses_shortlist_even_new_worker(self):
        self.pipeline.enqueue_brief({"text":"Coin chair story"})
        task=self.pipeline.claim(True,True,briefs=True,topics=True)
        self.assertNotIn("shortlist_required",task)
        self.assertEqual(self.submit(task)["status"],"complete")
        self.assertEqual(self.pipeline.status()["topics"],[])
