"""Durable claim, failure/restart recovery and no invented completion."""
import tempfile
import unittest
from pathlib import Path
from studio.engine import Store, WorkflowError

class RenderLifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"studio.sqlite3"
        self.store=Store(self.path)
        self.episode=self.store.create_episode({"title":"Original test","premise":"An absurd original episode."})["id"]

    def tearDown(self):
        self.tmp.cleanup()

    def test_durable_render_slot_recovers_and_can_retry(self):
        before=self.store.state()["xp"]["total"]
        old=self.store.start_render_job(self.episode,"preview","local")
        reopened=Store(self.path)
        self.assertEqual(reopened.render_job_state()[str(self.episode)]["status"],"running")
        with self.assertRaisesRegex(WorkflowError,"already running"):
            reopened.start_render_job(self.episode,"full","local")
        with self.assertRaisesRegex(WorkflowError,"matching registered artifact"):
            reopened.finish_render_job(old,"complete")
        self.assertEqual(reopened.recover_render_jobs(),1)
        self.assertEqual(reopened.render_job_state()[str(self.episode)]["status"],"interrupted")
        self.assertEqual(reopened.recover_render_jobs(),0)
        retry=reopened.start_render_job(self.episode,"preview","local")
        self.assertNotEqual(retry,old)
        self.assertFalse(reopened.finish_render_job(old,"failed"))
        self.assertTrue(reopened.finish_render_job(retry,"failed"))
        self.assertEqual(Store(self.path).render_job_state()[str(self.episode)]["status"],"failed")
        self.assertEqual(reopened.state()["xp"]["total"],before)
        self.assertIsNone(reopened.get_episode(self.episode)["render"])

if __name__ == "__main__":
    unittest.main()
