import os,tempfile,unittest,datetime as dt,sys,types
from pathlib import Path
from unittest.mock import patch
from studio.engine import Store,WorkflowError
from studio import social_queue
class SocialQueueTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.tmp.name)/"studio.sqlite3")
        self.ep=self.store.create_episode({"title":"A test episode","premise":"A test of the publish queue without any external post.","source_ids":[]})
        self.future=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(days=1)).isoformat()
        self.payload={"episode_id":self.ep["id"],"platform":"tiktok","account_id":"test-account","title":"Test","caption":"Original animation","when":self.future,"confirm":True}
        self.fake=types.SimpleNamespace(accounts=lambda:[{"platform":"tiktok","account_id":"test-account","label":"Test account","provider":"Buffer","ready":True}],submit=lambda p,m:{"remote_id":"mock-only","status":"scheduled","provider":"Buffer"},check=lambda m,r:r)
    def tearDown(self):self.tmp.cleanup()
    def test_disabled_never_sends(self):
        with patch.dict(os.environ,{"STUDIO_ENABLE_SOCIAL_POSTING":"0"}):
            with self.assertRaises(WorkflowError):social_queue.queue(self.store,self.payload)
            self.assertEqual(social_queue.run(self.store)["status"],"disabled")
    def test_requires_exact_approval_and_full_quality(self):
        with patch.dict(os.environ,{"STUDIO_ENABLE_SOCIAL_POSTING":"1"}),patch("studio.social_queue.account_list",self.fake.accounts):
            with self.assertRaises(WorkflowError):social_queue.queue(self.store,{**self.payload,"confirm":False})
            with self.assertRaises(WorkflowError):social_queue.queue(self.store,self.payload)
    def test_mock_submission_dedup_and_receipt(self):
        with patch.dict(os.environ,{"STUDIO_ENABLE_SOCIAL_POSTING":"1"}),patch("studio.social_queue.account_list",self.fake.accounts),patch("studio.social_queue.checked_path",return_value=(Path(self.tmp.name)/"test.mp4","abc")),patch("studio.social_transport",self.fake,create=True):
            job=social_queue.queue(self.store,self.payload)
            self.assertEqual(job["status"],"queued")
            with self.assertRaises(WorkflowError):social_queue.queue(self.store,self.payload)
            jobs=social_queue.run(self.store)["jobs"]
            self.assertEqual(jobs[0]["remote_id"],"mock-only")
            self.assertEqual(jobs[0]["status"],"scheduled")
            self.assertEqual(social_queue.run(self.store)["jobs"][0]["status"],"scheduled")
    def test_interrupted_request_not_repeated(self):
        with patch.dict(os.environ,{"STUDIO_ENABLE_SOCIAL_POSTING":"1"}),patch("studio.social_queue.account_list",self.fake.accounts),patch("studio.social_queue.checked_path",return_value=(Path(self.tmp.name)/"test.mp4","abc")),patch("studio.social_transport",self.fake,create=True):
            job=social_queue.queue(self.store,self.payload)
            with self.store.connect(True) as c:c.execute("UPDATE social_jobs SET status='submitting' WHERE id=?",(job["id"],))
            self.assertEqual(social_queue.run(self.store)["jobs"][0]["status"],"needs_review")
