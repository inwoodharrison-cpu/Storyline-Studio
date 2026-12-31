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
