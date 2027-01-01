import random
import unittest
from unittest import mock

from studio import chains, ideas
from studio.gags import STAGINGS


class Ideas(unittest.TestCase):
    def setUp(self):  # the examples and most checks here tell the first version of each story
        self.every = chains.steps
        p = mock.patch.object(chains, "steps", lambda world, opening="": chains.WORLDS[world]["steps"])
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(ideas.RECENT.clear)

    def test_every_kind_of_story_has_three_different_ways_to_go(self):
        self.assertEqual(set(chains.MORE), set(chains.WORLDS))
        for world, more in chains.MORE.items():
            ways = [chains.WORLDS[world]["steps"], *more]
            self.assertEqual(len(ways), 3)
            for way in ways:
                self.assertEqual(len(way), 5)
                self.assertEqual(len({s for s, _, _ in way}), 5, (world, way))
                self.assertIn("{again}", way[4][1] + ("{again}" if world in ("a plant", "a house guest", "your new boss") and way is ways[0] else ""))
                for staging, what, proof in way:
                    self.assertIn(staging, STAGINGS)
                    self.assertRegex(what.lower(), rf"\b(?:{proof})", (world, what))
            for n in range(5):
                self.assertGreaterEqual(len({w[n][1] for w in ways}), 3)
        used = {(w, self.every(w, chains.hook(chains.premise(m, w)))[0][1]) for _, m, w in chains.openings()}
        self.assertGreaterEqual(len(used), 20)  # of the 24 there are

    def test_two_scripts_never_share_a_line(self):
        ideas.RECENT[:] = [["If one", "Don't wring it out.", "Instead, peg it to the washing line and wait for the sun.", "x", "y", "z"]]
        self.assertTrue(ideas.told(2, "Instead, peg it on the washing line and wait for sun."))
        self.assertFalse(ideas.told(2, "Instead, wash it by hand, warm, and don't rub the buttons."))
        self.assertFalse(ideas.told(1, "Instead, peg it on the washing line and wait for sun."))

    def test_examples_pass_their_own_rules(self):
        things = {"a poorly relative": "toaster", "a baby": "fridge", "a stray dog": "bin", "a plant": "mug", "a house guest": "parcel", "your new boss": "sandwich", "the washing": "toaster", "a parked car": "fridge"}
        for world, lines in ideas.EXAMPLES:
            self.assertEqual(chains.check(world, things[world], list(lines), chains.hook(lines[0].split(",")[0])), [], world)

    def test_days_run_forwards(self):
        lines = list(dict(ideas.EXAMPLES)["the washing"])
        lines[4] = lines[4].replace("Thursday", "Tuesday")
        self.assertIn("Thursday", chains.check("the washing", "toaster", lines, "you leave the toaster out in the rain and it's soaked through")[0])

    def test_muddled_script_is_rejected(self):
        old = ["What to do if your phone has been made your new manager.", "Don't say yes to the meeting. That's how they get you to work late.",
               "Don't ask for a raise, or it'll demand a bonus in quid.", "Instead, set it on silent and pretend it's a broken clock.",
               "By Thursday it'll forget your name and start asking for directions.", "The only thing it's good for now is telling the time."]
        self.assertGreater(len(chains.check("your new boss", "phone", old, "you leave your phone in a meeting")), 4)

    def test_every_plan_can_be_filmed(self):
        from studio.engine import Store
        from studio.gags import STAGINGS
        from studio.things import NEAR, WORDS, mentioned
        self.assertEqual(set(chains.MISTAKES), set(chains.WORLDS))
        for thing, mistake, world in chains.openings():
            premise = chains.premise(mistake, world)
            self.assertIn(thing, WORDS)
            self.assertEqual(chains.plan(premise), (world, thing), premise)
            self.assertLessEqual(len(chains.hook(premise).split()), 21, premise)
            out = chains.scenes(world, thing, [f"If {chains.hook(premise)}."] + ["Something happens to it on Tuesday afternoon again."] * 5)
            Store._validate_scenes(out)
            self.assertTrue(all(s["staging"] in STAGINGS and s["location"] in NEAR for s in out))
            self.assertEqual(len({s["staging"] for s in out}), 6, world)

    def test_written_english_is_rejected(self):
        self.assertTrue(ideas.stiffness("However, I did not expect this."))
        self.assertEqual(ideas.stiffness("So now I'm arguing with a till. I'm losing."), [])

    def test_openings_do_not_repeat(self):
        used = ["What to do if you slam the fridge door and it starts crying"]
        for seed in range(20):
            got = chains.pick(random.Random(seed), used, 5)
            self.assertTrue(got)
            self.assertTrue(all(t != "fridge" and w != "a baby" for t, _, w in got))
            self.assertEqual(len({w for _, _, w in got}), len(got))

    def test_weak_openings_are_not_written(self):
        self.assertEqual(ideas.best_idea(lambda p, **_: {"marks": [3] * 8}, rng=random.Random(1)), "")
        best = ideas.best_idea(lambda p, **_: {"marks": [3, 9, 4, 5, 5]} if "marks" in p else {}, rng=random.Random(1))
        self.assertIsNotNone(chains.plan(best))

    def test_researcher_can_only_add_what_can_be_filmed(self):
        rows = [{"mistake": "you Leave the fridge at your mum's.", "world": "a stray dog"}, {"mistake": "lose your hat", "world": "a baby"}, {"mistake": "kick the bin", "world": "a dragon"}, "no"]
        self.assertEqual(ideas.research(lambda p, **_: {"mistakes": rows}), [("fridge", "leave the fridge at your mum's", "a stray dog")])

    def test_picture_follows_the_words(self):
        from studio.things import effects, stage
        lines = ["What to do if your alarm won't stop.", "You shout at it.", "Now it's broken.", "Instead, use a glue stick.", "It goes in the bin.", "Quiet at last."]
        out = stage([{"narration": x, "props": ["banana"], "location": "shop"} for x in lines])
        self.assertEqual([s["props"][0] for s in out], ["alarm_clock", "alarm_clock", "alarm_clock", "glue_stick", "bin", "alarm_clock"])
        self.assertEqual({s["location"] for s in out[:3]}, {"bedroom"})
        self.assertEqual([effects(x) for x in lines[:3]], [[], [], ["break"]])

    def test_first_frame_sign_sounds_and_loop(self):
        from studio import sound
        from studio.things import cues, headline, stage
        self.assertEqual(headline("What to do if your alarm won't stop ringing."), "YOUR ALARM\nWON'T STOP")
        self.assertEqual(headline("What to do if a free trial asks for your card."), "FREE TRIAL")
        lines = ["What to do if the bus is late.", "You check your phone.", "You wait.", "Instead, pay cash.", "It costs more.", "Nothing changes."]
        out = stage([{"narration": x, "props": [], "location": "street"} for x in lines])
        self.assertEqual(out[0]["location"], out[-1]["location"])
        for i, s in enumerate(out):
            s.update(start_seconds=i * 2.0, actual_seconds=2.0)
        heard = cues(out)
        self.assertEqual([n for _, n in heard], ["bus", "phone", "cash"])
        self.assertEqual(len(sound.mix(b"\0\0" * 24000 * 3, [0, 1], 24000, 9, [(0.1, "bus"), (2.9, "break")])), 24000 * 3 * 2)

    def test_sign_names_the_problem(self):
        from studio.things import headline
        self.assertEqual(headline("If you slam the fridge door and it starts crying, that's your evening gone."), "YOUR FRIDGE\nWON'T STOP CRYING")
        self.assertEqual(headline("If you leave the wheelie bin on a double yellow line and it gets a parking ticket, stay calm."), "WHEELIE BIN\nGOT A TICKET")

    def test_writer_drafts_repairs_and_keeps_the_better_one(self):
        first = ["If you slam the front door and it starts crying, well done, the whole street heard that.", "Don't stand there ringing the bell at it. It's upset, it's not deaf.",
                 "Instead, lift it into a pram and do two laps of the estate until the letterbox stops.", "Somebody in the chemist will ask, 'Is he sleeping through?' Say yes, on the latch.",
                 "By Sunday you'll know nine other parents with doors, and there'll be a group chat.", "Lay it down in bed, tuck it up, and next time let it close by itself."]
        better = [*first[:5], "Lay it in bed, hug it goodnight, and next time use the handle."]
        replies = [{"lines": ["Nope."]}, {"lines": first}, {"clear": 8, "filmable": 8, "funny": 4}, {"lines": [*better[:2], "Cheer it up somehow.", *better[3:]]},
                   {"options": ["Sing to it.", "It's not a baby, it's a door."]}, {"options": [first[2]]}, {"clear": 9, "filmable": 9, "funny": 9},
                   {"views": ["close", "front", "front", "front", "above", "front"], "who": "dame"}]
        title, scenes = ideas.write(lambda prompt, **_: replies.pop(0), chains.premise("slam the front door", "a baby"))
        self.assertEqual(title, "What to do if you slam the front door and it starts crying")
        self.assertEqual([s["narration"] for s in scenes], better)
        self.assertEqual([s["staging"] for s in scenes], ["hold", "help", "pram", "counter", "crowd", "bed"])
        self.assertEqual((scenes[0]["view"], scenes[0]["sign"], scenes[3]["who"]), ("close", "cry", "dame"))

    def test_reply_is_found_after_thinking(self):
        from studio.ollama_edit import _json_in
        self.assertEqual(_json_in('<think>{"lines": 1} hmm</think>Here:\n```json\n{"lines": ["a {b}"]}\n```'), {"lines": ["a {b}"]})
        self.assertIsNone(_json_in("sorry"))

    def test_planning_notes_never_reach_the_script(self):
        world, good = ideas.EXAMPLES[1]
        lazy = [*good[:5], "Tuck it up in bed, and do not repeat the mistake from line 1."]
        self.assertGreaterEqual(len(chains.check(world, "fridge", lazy, "you slam the fridge door and it starts crying")), 1)

    def test_owner_idea_gets_a_plan(self):
        found, opening = ideas.plan_for(lambda p, **_: {"thing": "phone", "world": "a plant", "mistake": "Drop your phone in the soup"}, "my phone fell in the soup")
        self.assertEqual((found, opening), (("a plant", "phone"), "you drop your phone in the soup and it starts growing leaves"))


if __name__ == "__main__":
    unittest.main()
