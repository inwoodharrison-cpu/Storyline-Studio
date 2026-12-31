"""Real external scopes must clear on success/failure and never mint XP."""
import tempfile
import unittest
from pathlib import Path
from studio.engine import Store, WorkflowError

class ExternalJobTracking(unittest.TestCase):
    def test_nested_job_cleanup_and_xp_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "isolated.sqlite3")
            def status():
                return next(w for w in store.state()["agents"] if w["name"] == "research")
            before = store.state()["xp"]["total"]
            with store.track_external_job("research", "first"):
                self.assertTrue(status()["is_working"])
                with self.assertRaises(RuntimeError):
                    with store.track_external_job("research", "second"):
                        self.assertEqual(len(status()["active_jobs"]), 2)
                        raise RuntimeError("test failure")
                self.assertEqual(len(status()["active_jobs"]), 1)
            self.assertFalse(status()["is_working"])
            self.assertEqual(status()["active_jobs"], [])
            self.assertEqual(store.state()["xp"]["total"], before)
            with self.assertRaises(WorkflowError):
                with store.track_external_job("not_a_worker", "invalid"):
                    self.fail("Unknown worker should never execute")

if __name__ == "__main__":
    unittest.main()
