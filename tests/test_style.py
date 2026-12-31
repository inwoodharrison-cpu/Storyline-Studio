import tempfile
import unittest

from studio import ideas, style, things
from studio.engine import WorkflowError


class StyleTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.s = style.Style(self.dir.name)
        self.addCleanup(ideas.STYLE.update, dict(ideas.STYLE))

    def test_agents_best_is_used_until_the_owner_picks(self):
        self.assertTrue(self.s.read()["wanted"])
        self.s.found([{"text": "Round our way", "mark": 7}, {"text": "On Pudding Lane", "mark": 9}, {"text": "In this town", "mark": 10}, {"text": "on pudding lane,", "mark": 3}])
        now = self.s.read()
        self.assertEqual((now["opener"], now["picked"], len(now["options"]), now["wanted"]), ("On Pudding Lane,", False, 2, False))
        self.assertEqual(self.s.choose({"opener": "Round our way,"})["opener"], "Round our way,")
        self.s.found([{"text": "At number nine", "mark": 10}])
        self.assertEqual(self.s.read()["opener"], "Round our way,")
        self.assertEqual(self.s.choose({"opener": ""})["opener"], "")
        self.assertTrue(self.s.choose({"more": True})["wanted"])
        for bad in ({"opener": "In this town"}, {"opener": "x"}, {"language": "filthy"}, {}):
            with self.assertRaises(WorkflowError):
                self.s.choose(bad)

    def test_it_leads_into_the_story(self):
        scenes = [{"narration": "If you slam the fridge door and it starts crying, that's your week gone."}, {"narration": "Don't."}]
        out = style.start(scenes, "Round our way,")
        self.assertEqual(out[0]["narration"], "Round our way, if you slam the fridge door and it starts crying, that's your week gone.")
        self.assertEqual(style.start(out, "Round our way,"), out)
        self.assertEqual(things.headline(out[0]["narration"][len(out[0]["opener"]):].strip()), "YOUR FRIDGE\nWON'T STOP CRYING")
        self.assertEqual(style.start(scenes, ""), scenes)

    def test_swearing_follows_the_setting(self):
        lines = ["If you slam it", "Don't, you'll look a prat.", "Instead, pick the bloody thing up.", "She says, 'Shit.'"]
        for level, wrong in (("sweary", set()), ("cheeky", {3}), ("clean", {1, 2, 3})):
            ideas.STYLE["language"] = level
            self.assertEqual(set(ideas.swearing(lines)), wrong)
        ideas.STYLE["language"] = "sweary"
        self.assertEqual(set(ideas.swearing(["If you leave it the fuck alone"])), {0})

    def test_the_agents_write_it(self):
        replies = iter([{"openers": ["Round our way", "In this town", "Our Kev reckons"]}, {"marks": [6, 9]}])
        rows = ideas.openers(lambda *a, **k: next(replies))
        self.assertEqual([r["text"] for r in rows], ["Our Kev reckons,", "Round our way,"])

    def test_screens_are_written_for_shots_that_show_one(self):
        scenes = [{"props": ["phone"], "narration": "a"}, {"props": ["fridge"], "narration": "b"}, {"props": ["phone"], "narration": "She says, 'Is it the phone again?'"}]
        reply = {"screens": [{"line": 1, "app": "chat", "name": "Sam", "messages": [{"from": "me", "text": "You up?"}]}, {"line": 2, "app": "chat", "messages": [{"text": "no"}]}]}
        out = ideas.screens(lambda *a, **k: reply, ["a", "b", scenes[2]["narration"]], scenes, "phone")
        self.assertEqual(out[0]["screen"]["messages"][0]["text"], "You up?")
        self.assertNotIn("screen", out[1])
        self.assertIn("Is it the phone again?", out[2]["screen"]["messages"][0]["text"])

    def test_an_opening_line_must_make_sense_before_if_you(self):
        for good in ("On Pudding Lane,", "Our Kev reckons,", "House rules,", "Down the allotment", "My nan told me"):
            self.assertTrue(ideas.fits(good), good)
        for bad in ("If the queue forgets you,", "If the till accuses you", "When the postcode moves out", "The queue", "On your street", ""):
            self.assertFalse(ideas.fits(bad), bad)
        self.s.found([{"text": "If the queue forgets you", "mark": 8}])
        self.assertEqual((self.s.read()["options"], self.s.read()["wanted"]), ([], True))


if __name__ == "__main__":
    unittest.main()
