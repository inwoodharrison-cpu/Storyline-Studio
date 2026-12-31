import random
import unittest

from studio import ideas

GOOD = ["What to do if the self checkout says unexpected item.",
        "Don't move the banana. Don't argue with the checkout either.",
        "Because now the item is you, and it wants you weighed.",
        "Instead, climb on the scales and accept eighty nine pence a kilo.",
        "Your wife gets charged nine pounds for taking the item home.",
        "She gets a refund. The unexpected item is still on the shelf."]


class Ideas(unittest.TestCase):
    def test_good_script_passes(self):
        self.assertEqual(ideas.check_script(GOOD), [])

    def test_filler_is_rejected(self):
        self.assertTrue(ideas.check_premise("Meet Bob, whose toaster comes alive one morning and hilarious chaos ensues for everyone."))
        self.assertTrue(ideas.check_script(["Ever wondered what happens next?"] * 6))

    def test_written_english_is_rejected(self):
        self.assertTrue(ideas.stiffness("However, I did not expect this."))
        self.assertEqual(ideas.stiffness("So now I'm arguing with a till. I'm losing."), [])

    def test_repeat_is_rejected(self):
        premise = "The self checkout accuses a man of being an unexpected item and charges his wife for him."
        self.assertIn("too close to an earlier video", ideas.check_premise(premise, [premise]))

    def test_nothing_weak_is_made(self):
        def model(prompt):
            if "Score this" in prompt:
                return {"relatable": 3, "surprising": 3, "easy_to_picture": 3, "would_send_to_a_friend": 3}
            return {"idea": "A parcel marked delivered starts paying rent on the doorstep and asks for its own front door key."}
        self.assertEqual(ideas.best_idea(model, rng=random.Random(1)), "")

    def test_examples_pass_their_own_rules(self):
        for lines in ideas.EXAMPLES:
            self.assertEqual(ideas.check_script(list(lines)), [])

    def test_same_moment_is_not_filmed_twice(self):
        old = ["What to do if the group chat decides who pays the bill"]
        self.assertTrue(ideas.check_premise("What to do if the group chat decides who pays the bill. You suggest a completely different game and everyone leaves the country.", old))
        self.assertEqual(ideas.check_premise("What to do if the fridge is empty again. You close it, wait a minute, and open it as if it owes you money.", old), [])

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
        self.assertEqual([n for _, n in heard], ["bus", "phone", "slam", "cash"])
        self.assertEqual(len(sound.mix(b"\0\0" * 24000 * 3, [0, 1], 24000, 9, [(0.1, "bus"), (2.9, "break")])), 24000 * 3 * 2)

    def test_every_line_is_staged_differently(self):
        from studio.gags import STAGINGS, choose
        from studio.things import stage
        out = choose(stage([{"narration": x, "props": [], "location": "kitchen"} for x in ideas.EXAMPLES[1]]))
        kinds = [s["staging"] for s in out]
        self.assertEqual(len(set(kinds)), 6)
        self.assertTrue(set(kinds) <= set(STAGINGS))
        self.assertEqual(kinds[0], "legs")
        self.assertEqual(len(ideas.situations(random.Random(1), ["What to do if your fridge has grown legs"], 6)), 6)

    def test_missing_opening_line_is_restored(self):
        hook = "What to do if the bill arrives."
        rows = [{"n": i} for i in range(5)]
        lines, new = ideas._open_with(hook + " You pay.", ["a", "b", "Instead, c", "d", "e"], rows)
        self.assertEqual((lines[0], len(lines), len(new)), (hook, 6, 6))
        self.assertEqual(ideas._open_with(hook, [hook, "b"], rows[:2])[0], [hook, "b"])

    def test_writer_retries_then_returns_six_beats(self):
        replies = [{"thoughts": ["Oh no."]}, {"scenes": []}, {"title": "Unexpected item", "scenes": [
            {"narration": line, "location": "shop", "props": ["checkout", "dragon"], "action": "fly"} for line in GOOD]}, {"makes_sense": 9}, {"shots": []}]
        title, scenes = ideas.write(lambda prompt: replies.pop(0), "self checkout")
        self.assertEqual(len(scenes), 6)
        self.assertEqual(scenes[0]["props"], ["checkout"])
        self.assertGreaterEqual(sum(s["seconds"] for s in scenes), 20)
        from studio.engine import Store
        Store._validate_scenes(scenes)


if __name__ == "__main__":
    unittest.main()
