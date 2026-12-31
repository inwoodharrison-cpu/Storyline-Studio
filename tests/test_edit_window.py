"""The edit window from end to end: notes, sending back, versions, checking fixes, orders and scene reuse."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from studio import jarvis, kit, notes, scene_store
from studio.render_job import as_filmed
from studio.engine import Store, WorkflowError

LINES = ("What to do if your fridge has grown legs and left.", "Don't chase it, a fridge can smell panic.", "Don't put up posters or strangers bring three fridges.",
         "Instead, leave the back door open tonight.", "It'll be home by midnight with two smaller fridges.", "Buy more milk and never ask the fridge about it.")
KINDS = ("intro", "object", "reaction", "inspection", "escalation", "resolution")


def scenes():
    return [{"title": f"Line {i}", "narration": n, "visual": n, "seconds": 5, "scene_type": k, "location": "kitchen", "action": "point", "props": ["fridge"], "staging": s}
            for i, (n, k, s) in enumerate(zip(LINES, KINDS, ("hold", "carry", "crowd", "legs", "swarm", "giant")))]


class EditWindow(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.folder.name) / "studio.sqlite")
        self.edits = jarvis.Edits(self.folder.name)
        e = self.store.create_episode({"title": "The fridge left", "premise": "What to do if your fridge has left.", "source_ids": [], "custom_storyboard": {"scenes": scenes()}})
        for stage in jarvis.STAGES:
            self.store.advance(e["id"], stage)
        self.id = e["id"]

    def tearDown(self):
        self.folder.cleanup()

    def lines(self, ident):
        return self.store.get_episode(ident)["storyboard"]["scenes"]

    def test_note_lands_on_the_line_being_spoken(self):
        v = notes.add(self.store, self.id, {"at": 12.4, "text": "closer"})
        self.assertEqual((v["notes"][0]["scene"], v["notes"][0]["status"]), (2, "open"))
        for bad in ({"at": 1}, {"at": "x", "text": "a"}, {"at": 1, "change": {"staging": "rocket"}}):
            with self.assertRaises(WorkflowError):
                notes.add(self.store, self.id, bad)

    def test_picked_options_change_only_that_line(self):
        notes.add(self.store, self.id, {"at": 6, "change": {"staging": "giant", "view": "low", "who": "dame", "location": "street", "thing": "clock", "line": "Don't chase it, it knows a short cut."}})
        out = notes.send_back(self.store, self.edits, self.id, jarvis.apply_edit)
        new, old = self.lines(out["episode_id"]), as_filmed(self.store.get_episode(self.id))
        self.assertEqual({k: new[1][k] for k in ("staging", "view", "who", "location", "props", "narration")},
                         {"staging": "giant", "view": "low", "who": "dame", "location": "street", "props": ["clock"], "narration": "Don't chase it, it knows a short cut."})
        self.assertEqual([new[i] for i in (0, 2, 3, 4, 5)], [old[i] for i in (0, 2, 3, 4, 5)])
        v = notes.view(self.store, out["episode_id"])
        self.assertEqual([(x["n"], x["approval"]) for x in v["versions"]], [(1, "rejected"), (2, None)])
        self.assertEqual((v["notes"][0]["status"], v["notes"][0]["fixed_in"]), ("check", out["episode_id"]))
        self.assertEqual(notes.summary(self.store)[out["episode_id"]], {"version": 2, "notes_open": 0, "notes_working": 0, "notes_check": 1})

    def test_asking_for_someone_puts_them_in_the_shot(self):
        notes.add(self.store, self.id, {"at": 1, "change": {"who": "grump"}})
        out = notes.send_back(self.store, self.edits, self.id, jarvis.apply_edit)
        self.assertEqual(self.lines(out["episode_id"])[0]["staging"], "help")

    def test_words_go_to_the_writer_and_cannot_touch_other_lines(self):
        notes.add(self.store, self.id, {"at": 11, "text": "show it from above"})
        notes.add(self.store, self.id, {"at": 21, "change": {"view": "close"}})
        self.assertEqual(notes.send_back(self.store, self.edits, self.id, jarvis.apply_edit)["status"], "sent")
        with self.assertRaises(WorkflowError):
            notes.send_back(self.store, self.edits, self.id, jarvis.apply_edit)
        self.assertEqual(notes.summary(self.store)[self.id]["notes_working"], 2)
        spec = self.edits.take(self.edits.next()["id"])
        reply = [{**s, "narration": "Ruined.", "location": "field"} for s in scenes()]
        reply[2] = {**scenes()[2], "view": "above"}
        new = self.lines(notes.revised(self.store, spec, reply, jarvis.apply_edit))
        self.assertEqual((new[2]["view"], new[4]["view"]), ("above", "close"))
        self.assertEqual([s["narration"] for s in new], list(LINES))
        self.assertEqual([s["location"] for s in new], [s["location"] for s in as_filmed(self.store.get_episode(self.id))])

    def test_a_reply_that_changes_nothing_reopens_the_note(self):
        notes.add(self.store, self.id, {"at": 11, "text": "better"})
        notes.send_back(self.store, self.edits, self.id, jarvis.apply_edit)
        spec = self.edits.take(self.edits.next()["id"])
        with self.assertRaises(WorkflowError) as why:
            notes.revised(self.store, spec, scenes(), jarvis.apply_edit)
        notes.failed(self.store, spec["picked"], why.exception)
        self.assertEqual(notes.view(self.store, self.id)["notes"][0]["status"], "open")

    def test_checking_a_fix(self):
        for at in (1, 6):
            notes.add(self.store, self.id, {"at": at, "change": {"view": "low"}})
        new = notes.send_back(self.store, self.edits, self.id, jarvis.apply_edit)["episode_id"]
        a, b = (n["id"] for n in notes.view(self.store, new)["notes"])
        notes.check(self.store, a, "fixed")
        notes.check(self.store, b, "not_yet")
        found = [(n["status"], n["episode_id"]) for n in notes.view(self.store, new)["notes"]]
        self.assertCountEqual(found, [("fixed", self.id), ("not_yet", self.id), ("open", new)])
        self.assertEqual(notes.family(self.store, new), (self.id, [self.id, new]))

    def test_versions_keep_the_same_set(self):
        new = notes.add(self.store, self.id, {"at": 1, "change": {"view": "low"}}) and notes.send_back(self.store, self.edits, self.id, jarvis.apply_edit)["episode_id"]
        story = {"scenes": scenes()}
        self.assertEqual(kit.dress(self.store, story, self.id), kit.dress(self.store, story, new))

    def test_orders_reach_the_right_agent(self):
        from studio import ideas, ollama_edit
        notes.give_order(self.store, "script", "Mention Yorkshire now and then")
        self.assertEqual(notes.for_prompts(self.store), {"writer": ["Mention Yorkshire now and then"]})
        ollama_edit._taste({"orders": notes.for_prompts(self.store)})
        self.assertIn("Yorkshire", ideas.brief("writer"))
        self.assertNotIn("Yorkshire", ideas.brief("reviewer"))
        ideas.ORDERS = {}
        self.assertEqual(notes.drop_order(self.store, notes.orders(self.store)[0]["id"])["orders"], [])
        with self.assertRaises(WorkflowError):
            notes.give_order(self.store, "render", "Faster")

    def test_the_writer_only_rewords_when_the_note_is_about_words(self):
        from studio import ollama_edit
        for about, line in ((False, LINES[1]), (True, "Don't chase it, it's faster than you.")):
            with mock.patch.object(ollama_edit, "_generate", return_value={"narration": "Don't chase it, it is faster than you.", "view": "low", "who": None, "about_words": about}):
                _, out = ollama_edit.revise("t", scenes(), [{"scene": 1, "text": "x"}])
            self.assertEqual((out[1]["narration"], out[1]["view"], out[0]), (line, "low", scenes()[0]))

    def test_a_note_about_words_always_gets_new_words(self):
        from studio import ollama_edit
        first = {"narration": LINES[4], "view": "front", "about_words": False}
        with mock.patch.object(ollama_edit, "_generate", side_effect=[first, {"options": [LINES[4], "It'll be home by midnight wearing somebody else's magnets."]}]):
            _, out = ollama_edit.revise("t", scenes(), [{"scene": 4, "text": "make this line funnier"}])
        self.assertEqual(out[4], {**scenes()[4], "narration": "It'll be home by midnight wearing somebody else's magnets."})

    def test_old_scripts_are_rewritten_once(self):
        own = self.store.create_episode({"title": "Old", "premise": "My toaster wants carrying.", "source_ids": [], "custom_storyboard": {"scenes": scenes()}, "idempotency_key": "auto-own-1"})
        for stage in jarvis.STAGES:
            self.store.advance(own["id"], stage)
        mark = self.edits.folder / f"polished-{own['id']}"
        mark.write_text("done")
        self.assertEqual((self.edits.rewrite_old(self.store.state()["episodes"]), mark.exists()), (1, False))
        jarvis.apply_polish(self.store, self.edits, own["id"], [{**s, "sign": "cry"} for s in scenes()], "What to do if it cries")
        done = self.store.get_episode(own["id"])
        self.assertEqual((done["title"], done["storyboard"]["scenes"][0]["sign"]), ("What to do if it cries", "cry"))
        self.assertEqual(self.edits.rewrite_old(self.store.state()["episodes"]), 0)

    def test_unchanged_scenes_are_reused(self):
        root = Path(self.folder.name)
        recipe = {"width": 540, "scenes": [{"narration": n, "frames": 3} for n in "abc"], "poly_scene_performance_sha256": ["1", "2", "3"]}
        names, frames = scene_store.keys(recipe), root / "frames"
        frames.mkdir()
        for i in range(9):
            (frames / f"frame_{i:06d}.png").write_bytes(bytes([i]))
        for i in (0, 3, 6):
            (frames / f"graphics_{i:06d}.json").write_text(json.dumps(i))
        scene_store.save(root / "store", names, [3, 3, 3], frames)
        recipe["scenes"][1] = {"narration": "changed", "frames": 5}
        after, again = scene_store.keys(recipe), root / "again"
        again.mkdir()
        self.assertEqual([a == b for a, b in zip(names, after)], [True, False, True])
        self.assertEqual(scene_store.reuse(root / "store", after, [3, 5, 3], again), 2)
        self.assertEqual(sorted(int(p.stem[-6:]) for p in again.glob("frame_*")), [0, 1, 2, 8, 9, 10])
        self.assertEqual((again / "frame_000008.png").read_bytes(), bytes([6]))


if __name__ == "__main__":
    unittest.main()
