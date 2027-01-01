import importlib.util
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from studio.engine import WorkflowError
from studio.style import Style

spec = importlib.util.spec_from_file_location("worker_for_test", Path(__file__).resolve().parents[1] / "tools" / "render_worker.py")
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


class Effort(unittest.TestCase):
    def test_it_waits_while_the_pc_is_used(self):
        self.assertTrue(worker.must_wait("away", 10))
        self.assertFalse(worker.must_wait("away", 400))
        self.assertFalse(worker.must_wait("gentle", 0))
        self.assertFalse(worker.must_wait("full", 0))
        self.assertTrue(worker.must_wait("off", 9999))

    def test_the_choice_is_kept_and_nonsense_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            style = Style(folder)
            self.assertEqual(style.read()["effort"], "away")
            self.assertEqual(style.choose({"effort": "gentle"})["effort"], "gentle")
            self.assertEqual(Style(folder).read()["effort"], "gentle")
            with self.assertRaises(WorkflowError):
                style.choose({"effort": "melt"})

    def test_the_guard_stops_and_starts_the_cameras(self):
        import threading
        with tempfile.TemporaryDirectory() as folder:
            idle = {"s": 0}
            stop = Path(folder) / "deep" / "paused"
            real = time.sleep
            with mock.patch.object(worker, "PAUSE", stop), mock.patch.object(worker, "request", lambda *a, **k: {"effort": "away"}), \
                    mock.patch.object(worker, "untouched", lambda: idle["s"]), mock.patch.object(worker.time, "sleep", lambda s: real(.01)):
                threading.Thread(target=worker.guard, args=("u", "p"), daemon=True).start()
                real(.15)
                self.assertTrue(stop.exists())
                idle["s"] = 1000
                real(.15)
                self.assertFalse(stop.exists())


if __name__ == "__main__":
    unittest.main()
