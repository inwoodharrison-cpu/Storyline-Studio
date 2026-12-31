"""The non-stop loop, changing your mind, and using everyone you approved."""
import json, tempfile, unittest
from pathlib import Path

from studio import kit, missions, notes, production, trends
from studio.engine import Store, WorkflowError
from studio.idea_bank import Bank
from studio.people import NEWCOMERS


class Cycle(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.store = Store(Path(self.dir.name) / "s.sqlite3")
        kit.init(self.store)

    def test_a_shared_ending_does_not_make_two_ideas_the_same(self):
        from studio import chains
        from studio.ideas import _same_subject
        cold, dog = "a poorly relative", "a stray dog"
        self.assertFalse(_same_subject(chains.premise("leave the toaster out in the rain", cold), chains.premise("leave the kettle by an open window", cold)))
        self.assertFalse(_same_subject(chains.premise("leave your phone in the fridge", cold), chains.premise("leave your phone out in the rain", cold)))
        self.assertFalse(_same_subject(chains.premise("argue with a vending machine", dog), chains.premise("kick a vending machine", dog)))
        self.assertTrue(_same_subject(chains.premise("shout at the toaster", dog), chains.premise("shout at a vending machine", dog)))
        self.assertFalse(_same_subject(chains.premise("forget the sandwich on the bus", dog), chains.premise("wave at the wrong bus", dog)))
        self.assertTrue(_same_subject(chains.premise("leave the toaster by an open window", cold), chains.premise("leave the toaster near an open window", dog)))
        bank = Bank(self.dir.name)
        found = [{"thing": t, "mistake": m, "world": cold, "mark": 7} for t, m in
                 (("toaster", "leave the toaster out in the rain"), ("fridge", "leave the fridge door open all night"), ("bus", "miss the last bus in January"))]
        self.assertEqual(bank.add(found), 3)

    def test_researcher_keeps_new_mistakes(self):
        from studio import chains, ideas
        rows = [{"mistake": "You leave the bin at a bus stop", "world": "Stray dog"}, {"mistake": "leave your phone in the fridge, and it shivers", "world": "a poorly relative"},
                {"mistake": "leave a kettle on", "world": "a baby"}, {"mistake": "leave the toaster near an open window", "world": "a poorly relative"}]
        used = [chains.premise(m, w) for _, m, w in chains.openings()]
        self.assertEqual(ideas.research(lambda *a, **k: {"mistakes": rows}, (), used),
                         [("bin", "leave the bin at a bus stop", "a stray dog"), ("phone", "leave your phone in the fridge", "a poorly relative")])

    def test_stand_in_scripts_are_never_filmed(self):
        from unittest import mock
        import server
        old = {"id": 1, "idempotency_key": "mine", "storyboard": {"scenes": [{"title": "Deadpan problem"}]}}
        with mock.patch.object(server.production, "agents_write", return_value=True), mock.patch.object(server.edit_queue, "polished", return_value=False):
            self.assertTrue(server._awaiting_writer(old))
        with mock.patch.object(server.production, "agents_write", return_value=True):
            self.assertFalse(server._own({**old, "storyboard": {"scenes": [{"title": "Hook"}]}}))

    def test_outcomes_are_understood(self):
        from studio import ideas
        for said, world in ((1, "a baby"), ("2", "a poorly relative"), ("it catches a cold", "a poorly relative"), ("Follows you home", "a stray dog"), ("house guest", "a house guest"),
                            ("gets a parking ticket", "a parked car"), ("it is soaked", "the washing"), (99, None), ("explodes", None), ("", None)):
            self.assertEqual(ideas._outcome(said), world)

    def test_an_opening_is_said_once(self):
        from studio import ideas
        for said, kept in (("You leave the fridge door open, and the baby starts crying", "leave the fridge door open"), ("if you throw the onion in the bin and it starts crying", "throw the onion in the bin")):
            self.assertEqual(ideas.tidy(said), kept)

    def test_bank_keeps_the_best_new_ideas(self):
        bank = Bank(self.dir.name)
        found = [{"thing": "toaster", "mistake": "leave the toaster out in the rain", "world": "the washing", "mark": 8},
                 {"thing": "fridge", "mistake": "slam the fridge door", "world": "a baby", "mark": None},
                 {"thing": "mug", "mistake": "forget your mug at work", "world": "your new boss", "mark": 2},
                 {"thing": "rocket", "mistake": "launch the rocket too soon", "world": "a baby"}]
        self.assertEqual(bank.add(found), 3)
        self.assertEqual(bank.add(found[:1]), 0)
        rows = bank.fresh([])
        self.assertEqual([r["thing"] for r in rows], ["toaster", "fridge"])
        self.assertEqual([r["thing"] for r in bank.fresh([rows[0]["idea"]])], ["fridge"])

    def test_popular_words_need_two_videos(self):
        rows = [{"title": "My kettle exploded", "views": 900}, {"title": "The kettle returns", "views": 500}, {"title": "Toaster once", "views": 9999}]
        self.assertEqual(trends.popular(rows), ["kettle"])

    def test_browse_adds_to_what_is_known(self):
        cache = Path(self.dir.name) / "t.json"
        rows = lambda q: [{"title": q, "view_count": 5, "duration": 20, "url": "u"}, {"title": "long", "view_count": 5, "duration": 600}]
        one, two = trends.browse(0, rows, cache)[0], trends.browse(1, rows, cache)[0]
        self.assertEqual({r["title"] for r in json.loads(cache.read_text())["rows"]}, {one, two})

    def test_every_approved_character_gets_a_turn(self):
        with self.store.connect(True) as c:
            c.execute("UPDATE kit_items SET status='approved' WHERE key IN ('cast:writer','cast:reviewer','cast:renderer','cast:analytics')")
        story = {"scenes": [{"location": "shop", "who": "dame"}]}
        ids = []
        for n in range(4 + len(NEWCOMERS)):
            e = self.store.create_episode({"title": f"Video {n}", "premise": f"Something happens to thing number {n}.", "source_ids": [], "idempotency_key": f"auto-own-{n}"})
            ids.append(kit.dress(self.store, story, e["id"])["scenes"][0])
        self.assertEqual({s["lead"] for s in ids}, {"writer", "reviewer", "renderer", "analytics", *NEWCOMERS})
        self.assertTrue(all(s["lead"] not in s["crew"] and s["lead"] != s["who"] for s in ids))
        self.assertEqual(sum(s["who"] == "dame" for s in ids), len(ids) // 2)

    def test_change_your_mind(self):
        e = self.store.create_episode({"title": "T", "premise": "A kettle moves in with a suitcase.", "source_ids": [], "idempotency_key": "auto-own-x"})
        with self.store.connect(True) as c:
            c.execute("UPDATE episodes SET review=?,render=? WHERE id=?", (json.dumps({"passed": True}), json.dumps({"path": "x"}), e["id"]))
        def xp():
            with self.store.connect() as c:
                return c.execute("SELECT SUM(xp) FROM events").fetchone()[0] or 0
        before = xp()
        self.store.approve(e["id"], "approved")
        with self.store.connect() as c:
            self.assertEqual(missions.approved_today(c), 1)
        self.assertIsNone(self.store.reopen(e["id"])["approval"])
        self.assertEqual(xp(), before)
        with self.store.connect() as c:
            self.assertEqual(missions.approved_today(c), 0)
        self.store.approve(e["id"], "rejected")
        self.store.reopen(e["id"])
        self.assertEqual(xp(), before)
        self.store.approve(e["id"], "approved")
        self.assertEqual(xp(), before + 20)
        self.assertEqual(missions.counts(self.store)["scheduler"], 0)
        notes.plan(self.store, e["id"], "2027-01-02")
        self.assertEqual(missions.counts(self.store)["scheduler"], 1)
        kit.mark_posted(self.store, e["id"], "tiktok", "")
        self.assertEqual([missions.counts(self.store)[k] for k in ("scheduler", "publisher", "analytics")], [1, 1, 0])
        kit.mark_posted(self.store, e["id"], "tiktok", "", 1200)
        self.assertEqual(missions.counts(self.store)["analytics"], 1)
        self.assertEqual(missions.label("writer", 1), "Write a script")
        with self.assertRaises(WorkflowError):
            self.store.reopen(e["id"])

    def test_scripts_run_ahead_and_filming_waits_for_the_owner(self):
        made = [{"id": i, "render": {"a": 1}, "approval": None} for i in range(production.BACKLOG)]
        self.assertEqual(production.unwatched(made), production.BACKLOG)
        self.assertEqual(production.ahead([*made, {"id": 99, "premise": "x"}]), 1)


if __name__ == "__main__":
    unittest.main()
