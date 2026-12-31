"""Verify original curated story contracts, pacing, and actual local review."""
import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from studio.engine import Store, IDEA_BANK
from studio.render import normalise_storyboard
from studio.story_room import STORIES, MODE, list_ideas, script_for, episode_payload

class StoryRoomTests(unittest.TestCase):
    def test_all_are_distinct_from_legacy_and_each_other(self):
        self.assertGreaterEqual(len(STORIES),10)
        unique=lambda values:len(set(values))==len(values)
        for field in ("id","title","premise","comic_mechanism","first_frame"):
            self.assertTrue(unique([s[field] for s in STORIES]),field)
        self.assertTrue(unique([s["scenes"][0]["narration"] for s in STORIES]))
        self.assertTrue(unique([s["scenes"][-1]["narration"] for s in STORIES]))
        self.assertTrue(unique([tuple((b["location"],b["action"],tuple(b["props"])) for b in s["scenes"]) for s in STORIES]))
        legacy_titles={s[0].casefold() for s in IDEA_BANK}
        legacy_premises={s[1].casefold() for s in IDEA_BANK}
        self.assertFalse({x["title"].casefold() for x in STORIES}&legacy_titles)
        self.assertFalse({x["premise"].casefold() for x in STORIES}&legacy_premises)
        self.assertTrue(all("clipboard" not in b["props"] for s in STORIES for b in s["scenes"]))
        self.assertTrue(all("no audience prediction" in script_for(s["title"])["note"] for s in STORIES))
    def test_duration_cast_pacing_and_typed_render_contract(self):
        for s in STORIES:
            with self.subTest(story=s["id"]):
                scenes=Store._validate_scenes(s["scenes"])
                self.assertEqual(sum(b["seconds"] for b in scenes),s["duration_seconds"])
                self.assertTrue(20<=s["duration_seconds"]<=45)
                self.assertTrue(3<=len({b["location"] for b in scenes}))
                self.assertGreaterEqual(len({b["action"] for b in scenes}),3)
                self.assertLessEqual(len(scenes[0]["narration"].split()),12)
                self.assertEqual(scenes[0]["scene_type"],"intro")
                self.assertEqual(scenes[-1]["scene_type"],"resolution")
                self.assertEqual({b["character"] for b in scenes if b["character"]!="none"},{"dex"})
                self.assertTrue(all(len(b["narration"].split())<=b["seconds"]*3+2 for b in scenes))
                self.assertTrue(all(b["visual"] and b["props"] for b in scenes))
                self.assertTrue(s["render_note"])
                rendered=normalise_storyboard({"title":s["title"],"scenes":scenes})
                self.assertEqual(len(rendered["scenes"]),len(scenes))
                self.assertFalse(any(r["warnings"] for r in rendered["scenes"]))
    def test_picker_and_payload_are_detached_and_honest(self):
        ideas=list_ideas([4,4,5],used=[STORIES[0]["title"]],limit=10)
        self.assertEqual(len(ideas),10)
        self.assertTrue(all(i["source_ids"]==[4,5] and i["generation_mode"]==MODE for i in ideas))
        self.assertNotIn(STORIES[0]["title"],[i["title"] for i in ideas])
        s=STORIES[0]
        script=script_for(s["title"],s["premise"])
        script["scenes"][0]["narration"]="modified"
        self.assertNotEqual(script_for(s["title"])["scenes"][0]["narration"],"modified")
        self.assertIsNone(script_for(s["title"],"This premise has been changed by the creator."))
        self.assertIsNone(script_for("Unknown story"))
        payload=episode_payload(s["id"],[1,2])
        self.assertEqual(payload["custom_storyboard"]["scenes"],s["scenes"])
    def test_all_storyboards_pass_local_structural_review_not_render(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"STUDIO_RENDER_ROOT":str(Path(d)/"renders")}):
            store=Store(Path(d)/"studio.sqlite")
            for story in STORIES:
                e=store.create_episode(episode_payload(story["id"]))
                for stage in ("research","script","storyboard","review"):
                    e=store.advance(e["id"],stage)
                checks=e["review"]["checks"]
                self.assertTrue(all(c["passed"] for c in checks),story["id"])
                self.assertTrue(e["review"]["passed"])
                self.assertIsNone(e["render"])
                self.assertIsNone(e["approval"])

if __name__=="__main__":unittest.main()
