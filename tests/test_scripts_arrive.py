"""What went wrong on 31 December: good scripts were refused and the placeholder was shown as finished."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from studio import chains, jarvis, kit, production
from studio.engine import Store

LINES = ("If you slam the fridge door and it starts crying, you've only got yourself to blame.", "Don't turn its light off and leave it to cry.",
         "Instead, put it in a pram and push it round the block until it nods off.", "Somebody in the chemist will ask, 'Aww, how old?'",
         "By Sunday you'll have met eleven other parents, all pushing fridges.", "Tuck it up in bed, and close the door quietly this time.")


class ScriptsArrive(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = mock.patch.dict("os.environ", {"STUDIO_REMOTE_RENDER": "1"})
        env.start()
        self.addCleanup(env.stop)
        self.store = Store(Path(folder.name) / "s.sqlite3")
        self.edits = jarvis.Edits(Path(folder.name))
        self.id = kit.own_idea(self.store, chains.premise("slam the fridge door", "a baby"))["episode_id"]
        for stage in jarvis.STAGES:
            self.store.advance(self.id, stage)
        self.board = self.store.get_episode(self.id)["storyboard"]["scenes"]
        self.assertTrue(production.stand_in(self.store.get_episode(self.id)))

    def test_a_script_still_carrying_the_old_cast_is_kept(self):
        new = [{**self.board[min(i, len(self.board) - 1)], **s} for i, s in enumerate(chains.scenes("a baby", "fridge", LINES))]
        self.assertEqual(new[0]["character"], "dex")
        jarvis.apply_polish(self.store, self.edits, self.id, new)
        now = self.store.get_episode(self.id)
        self.assertEqual([s["narration"] for s in now["storyboard"]["scenes"]], list(LINES))
        self.assertFalse(production.stand_in(now))
        self.assertTrue(self.edits.polished(self.id))

    def test_a_refused_script_never_leaves_a_placeholder_marked_as_finished(self):
        jarvis.apply_polish(self.store, self.edits, self.id, [{"title": "x", "narration": "too short"}])
        self.assertFalse(self.edits.polished(self.id))
        self.assertEqual(self.edits.tries(self.id), 1)

    def test_ideas_binned_because_they_showed_the_placeholder_come_back_once(self):
        (self.edits.folder / f"polished-{self.id}").write_text("done")
        self.store.approve(self.id, "rejected", "")
        self.assertEqual(self.edits.rescue(self.store), 1)
        self.assertFalse(self.store.get_episode(self.id)["approval"])
        self.assertFalse(self.edits.polished(self.id))
        self.store.approve(self.id, "rejected", "")
        self.assertEqual(self.edits.rescue(self.store), 0)

    def test_try_again_clears_a_failed_film(self):
        attempt = self.store.start_render_job(self.id, "full", "kokoro")
        self.store.finish_render_job(attempt, "failed")
        self.assertEqual(kit.retry(self.store, self.id), {"cleared": 1})
        self.assertEqual(production.next_render(self.store), self.id)


if __name__ == "__main__":
    unittest.main()
