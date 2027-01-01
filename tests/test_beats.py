import unittest

from studio import acts, beats, chains, ideas, notes, things
from studio.gags import STAGINGS

CRISPS = ("If you share your crisps with a vending machine and it follows you home, it'll start barking at the kettle.", "Don't try to carry it back. It knows the way.",
          "Instead, walk it round the block every morning.", "Take it to the vet. She'll say, 'What have you been feeding him?'",
          "By Wednesday it'll be chasing the postman down the street.", "It'll sleep on your bed, so take the floor.")


def film(lines=CRISPS, thing="vending_machine", world="a stray dog", fps=24):
    out, start = [], 0.
    for s in chains.scenes(world, thing, list(lines)):
        words = s["narration"].split()
        frames = len(words) * 8 + 10
        out.append({**s, "words": [[w, i * 8, i * 8 + 8] for i, w in enumerate(words)], "frames": frames, "actual_seconds": frames / fps, "speech_seconds": frames / fps, "start_seconds": start})
        start += frames / fps
    return out


class Beats(unittest.TestCase):
    def test_the_words_are_shown_literally(self):
        first = beats.fill(film())[0]["beats"]
        self.assertEqual([b["staging"] for b in first], ["feed", "follow", "bark"])
        self.assertEqual((first[0]["with"], first[2]["with"]), ("crisps", "kettle"))
        self.assertTrue(first[0]["plain"])  # it is only a machine until it follows him home
        self.assertNotIn("plain", first[1])

    def test_somebodys_words_are_shown_being_said(self):
        shown = beats.fill(film())[3]["beats"]
        self.assertEqual(shown[0]["staging"], "counter")
        self.assertEqual((shown[-1]["staging"], shown[-1]["quote"]), ("says", "What have you been feeding him?"))

    def test_expanding_keeps_every_frame_and_every_word(self):
        lines = film()
        shots = beats.expand([dict(s) for s in lines], 24)
        self.assertEqual(sum(s["frames"] for s in shots), sum(s["frames"] for s in lines))
        self.assertGreater(len(shots), len(lines) + 4)
        self.assertEqual(" ".join(s["narration"] for s in shots), " ".join(s["narration"] for s in lines))
        self.assertGreaterEqual(min(s["frames"] for s in shots), 16)
        for a, b in zip(shots, shots[1:]):
            self.assertAlmostEqual(a["start_seconds"] + a["actual_seconds"], b["start_seconds"], places=4)
        for s in shots:
            self.assertEqual(s["props"][0], "vending_machine")
            self.assertTrue(all(0 <= a < b <= s["frames"] for _, a, b in s["words"]), s["words"])

    def test_every_picture_has_its_own_sound_inside_it(self):
        shots = beats.expand(film(), 24)
        heard = [s for s in shots if s["sounds"]]
        self.assertGreater(len(heard), len(shots) * .6)
        for s in heard:
            for at, _ in s["sounds"]:
                self.assertTrue(s["start_seconds"] - 1e-6 <= at < s["start_seconds"] + s["actual_seconds"])
        bark = next(s for s in shots if s["staging"] == "bark")
        self.assertEqual({n for _, n in bark["sounds"]}, {"bark"})
        self.assertEqual({n for _, n in shots[0]["sounds"]}, {"crunch"})

    def test_every_action_can_be_chosen_and_heard(self):
        for name in acts.ACTS:
            self.assertIn(name, STAGINGS)
            self.assertTrue(beats.SOUNDS[name], name)
            self.assertIn(name, notes.STAGED)  # and picked in the editor

    def test_bad_choices_are_dropped(self):
        line = CRISPS[0]
        self.assertEqual(beats.clean([{"from": 0, "staging": "feed", "with": "rocket"}, {"from": 5, "staging": "teleport"}, {"from": 99, "staging": "hold"}], line), [{"from": 0, "staging": "feed"}])

    def test_the_star_is_the_thing_the_story_is_about(self):
        staged = things.stage(chains.scenes("a stray dog", "vending_machine", list(CRISPS)))
        self.assertEqual({s["props"][0] for s in staged}, {"vending_machine"})

    def test_a_tapped_moment_changes_only_that_picture(self):
        scenes = beats.fill(chains.scenes("a stray dog", "vending_machine", list(CRISPS)))
        new = notes.apply_changes(scenes, [{"scene": 0, "change": {"staging": "giant"}, "part": .5}])
        self.assertEqual([b["staging"] for b in new[0]["beats"]], ["feed", "giant", "bark"])

    def test_the_storyboard_artist_chooses_and_nonsense_falls_back(self):
        scenes = chains.scenes("a stray dog", "vending_machine", list(CRISPS))
        answers = {"1a": "hug", "1b": "chase", "1c": "warp"}
        def generate(prompt, **_):
            return {"pictures": [{"piece": k, "picture": v} for k, v in answers.items()]}
        out = ideas.pictures(generate, list(CRISPS), scenes, "vending_machine")
        self.assertEqual([b["staging"] for b in out[0]["beats"]], ["feed", "follow", "bark"])  # the words come first; the artist only fills in where they name nothing
        self.assertTrue(all(s["beats"] for s in out))


    def test_it_makes_sense(self):
        """Dropping something, asking for something and being tucked in are three different pictures."""
        def shown(line):
            return [(b["staging"], b.get("with")) for b in beats.plan({"narration": line, "props": ["vending_machine"], "location": "street", "sign": "collar"})]
        self.assertEqual(shown("It'll drop a bag of chips and pretend it's a lost dog.")[0], ("drop", "crisps"))
        self.assertEqual(shown("By Wednesday it'll be chasing the postman and asking for a bag of salt and vinegar."), [("chase", None), ("wants", "crisps")])
        self.assertEqual(shown("Tuck it in with a blanket.")[0][0], "sick")
        self.assertEqual(shown("It'll dig up your garden.")[0][0], "dig")
        self.assertEqual([beats.plan({"narration": "It'll dig up your garden.", "props": ["bin"], "location": "street"})[0][k] for k in ("staging", "location")], ["dig", "field"])
        self.assertEqual(shown("Don't let it near the kettle.")[0], ("show", "kettle"))
        self.assertEqual(shown("By Friday seven of them are in the queue, all wearing hats.")[-1], ("wear", "hat"))
        self.assertEqual(ideas.unseen("bin", "It digs up the garden and steals your cake."), [])
        self.assertTrue(ideas.unseen("bin", "You never really know where you stand with these things, and that's just how it goes sometimes."))
        from studio import acts
        self.assertEqual(acts.wanted({"narration": "and asking for a bag of salt and vinegar."}), "A bag of salt and vinegar!")


if __name__ == "__main__":
    unittest.main()
