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
        "Grandad smiles and walks away. He just wanted a bigger chair."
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
        result=self.pipeline.submit(task["token"],{"plan":plan_fixture()})
        self.assertEqual(result,self.pipeline.submit(task["token"],{"plan":plan_fixture()}))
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
        self.assertEqual(self.pipeline.status()["queued_scripts"],1)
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
        ep_id=self.pipeline.submit(orig["token"],{"plan":plan_fixture()})["episode_id"]
        ep=self.store.get_episode(ep_id);self.style.green(ep_id,ep)
        token=self.pipeline.request_revision(ep_id,"Make the last reaction more surprised.")
        task=self.pipeline.claim(True,True)
        self.assertEqual(task["token"],token);self.assertEqual(task["revision"]["instruction"],"Make the last reaction more surprised.")
        changed=copy.deepcopy(task["revision"]["plan"])
        changed["lines"][-1]["shots"][0]["face"]="shock" if changed["lines"][-1]["shots"][0]["face"]!="shock" else "confused"
        changed["writer_review"]={"coherence":8,"visual_coverage":8,"payoff":8,"reason":"Synthetic revision receipt"}
        new=self.pipeline.submit(token,{"plan":changed})["episode_id"]
        self.assertNotEqual(new,ep_id)
        self.assertTrue(self.style.needs_ok(self.store.get_episode(new)))
        self.assertEqual(world_story.digest(world_story.plan_for(self.store.get_episode(ep_id))),world_story.digest(world_story.plan_for(ep)))
    def test_old_clay_never_dispatched_as_world(self):
        self.style.choose({"world_story_enabled":True})
        e=self.store.create_episode({"title":"Original clay","premise":"A funny ordinary occurrence"})
        self.assertIsNone(world_story.plan_for(e));self.assertIsNone(world_story.eligible(self.store,self.style))
    def test_worker_failure_no_fake_draft(self):
        self.style.choose({"world_story_enabled":True});task=self.pipeline.claim(True,True)
        self.pipeline.submit(task["token"],{"error":"No local model response"})
        self.assertEqual(self.store.state()["episodes"],[]);self.assertIsNone(self.pipeline.claim(True,True))
