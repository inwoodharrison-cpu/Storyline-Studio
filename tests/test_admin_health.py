"""Private admin diagnostics: owner gate, real state, no provider calls/writes."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from studio.engine import Store,AGENTS
from studio import autopilot,social_queue
from studio.admin_health import build_admin_health

class AdminHealth(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.tmp.name)/"studio.sqlite3")
        autopilot.init(self.store);social_queue.init(self.store)
    def tearDown(self):self.tmp.cleanup()
    def test_explicit_owner_auth_gate(self):
        with self.assertRaises(PermissionError):
            build_admin_health(None,authenticated=False)
        with self.assertRaises(PermissionError):
            build_admin_health(None,authenticated="true")
    def test_actual_state_no_mutation_network_or_secret_fields(self):
        s=self.store
        source=s.add_source({"title":"Reference private title","url":"https://secret.example/a","notes":"super-private notes"})
        e=s.create_episode({"title":"Private draft","premise":"Original absurd comedy","source_ids":[source["id"]]})
        s.start_render_job(e["id"],"preview","local")
        s.log("renderer","render","error","private error diagnostic",e["id"],{"filepath":"private path"})
        before=s.state()["xp"]["total"]
        with patch.dict(os.environ,{"STUDIO_ENABLE_SOCIAL_POSTING":"1","STUDIO_BUFFER_API_KEY":"token-private", "STUDIO_BUFFER_ORGANIZATION_ID":"organization-private"}),patch("studio.social_transport.accounts",side_effect=AssertionError("No provider checks")):
            with s.track_external_job("research","reference_video_analysis",e["id"]):
                out=build_admin_health(s,authenticated=True,scheduler_running=True)
            self.assertEqual(out["health"]["scheduler"],"running")
            self.assertEqual(out["counts"]["episodes"],1)
            self.assertEqual(out["counts"]["distinct_references"],1)
            self.assertEqual(out["counts"]["active_workers"],2)
            self.assertEqual(len(out["workers"]),len(AGENTS))
            self.assertTrue({"research","writer","storyboard","reviewer","renderer","scheduler","publisher","analytics"}.issubset({w["id"] for w in out["workers"]}))
            self.assertEqual(out["jobs"]["render"][0]["status"],"running")
            self.assertEqual(out["counts"]["verified_publications"],0)
            self.assertEqual(out["providers"][1]["status"],"configured_unverified")
            self.assertEqual(out["providers"][3]["status"],"unavailable")
            self.assertTrue(out["read_only"])
            payload=json.dumps(out)
            for secret in ("secret.example","super-private","private error","private path","token-private","organization-private","Private draft",str(self.tmp.name)):
                self.assertNotIn(secret,payload)
        self.assertEqual(s.state()["xp"]["total"],before)
        self.assertEqual(s.render_job_state()[str(e["id"])]["status"],"running")
        self.assertIsNone(s.get_episode(e["id"])["render"])
    def test_missing_optional_tables_are_honest_not_created(self):
        # A bare Store should not be modified by a diagnostic poll.
        other=Store(Path(self.tmp.name)/"bare.sqlite3")
        with other.connect() as c:before={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        out=build_admin_health(other,authenticated=True)
        self.assertIsNone(out["jobs"]["autopilot"])
        self.assertEqual(out["jobs"]["publishing"],[])
        with other.connect() as c:after={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertEqual(before,after)

if __name__=="__main__":unittest.main()
