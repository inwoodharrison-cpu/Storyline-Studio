"""Provider contract and safety tests: no network, no credentials, no actual posts."""
from __future__ import annotations

import datetime as dt
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import social_transport as transport


class SocialTransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"approved.mp4"
        self.raw=b"\x00\x00\x00\x18ftypisom"+"example".encode()
        self.path.write_bytes(self.raw)
        self.when=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(days=2)).isoformat(timespec="milliseconds").replace("+00:00","Z")
        self.manifest={"platform":transport.YOUTUBE,"account_id":"UCtest","title":"Original: a talking traffic cone",
                       "caption":"Exact approved caption", "when":self.when, "sha256":hashlib.sha256(self.raw).hexdigest(),
                       "made_for_kids":False}
        self.youtube_credentials={"STUDIO_YOUTUBE_CLIENT_ID":"test-id","STUDIO_YOUTUBE_CLIENT_SECRET":"test-secret",
                                  "STUDIO_YOUTUBE_REFRESH_TOKEN":"test-refresh"}
        self.buffer_credentials={"STUDIO_BUFFER_API_KEY":"test-key","STUDIO_BUFFER_ORGANIZATION_ID":"org-test"}

    def tearDown(self):
        self.tmp.cleanup()

    def youtube_response(self, *, public=False, channel="UCtest"):
        return {"id":"vid-test", "snippet":{"channelId":channel},
                "status":{"privacyStatus":"public" if public else "private","publishAt":self.when,
                          "uploadStatus":"processed" if public else "uploaded"}}

    def youtube_mocks(self, *, location="https://www.googleapis.com/upload/youtube/v3/videos?upload_id=test"):
        return [
            ({"access_token":"test-access"},{}),
            ({"items":[{"id":"UCtest","snippet":{"title":"Harrison"}}]},{}),
            ({},{"Location":location}),
            (self.youtube_response(),{}),
        ]

    def buffer_channel(self, platform="instagram", **kwargs):
        return {"id":"channel-ig","name":"@harrison","service":platform,"type":"business","organizationId":"org-test",
                "metadata":{"defaultToReminders":False},
                "isDisconnected":False,"isLocked":False,"isQueuePaused":False,**kwargs}

    def buffer_manifest(self, platform=transport.INSTAGRAM):
        return {**self.manifest,"platform":platform,"account_id":"channel-ig"}

    def test_unconfigured_accounts_do_not_network(self):
        with patch.dict(os.environ,{},clear=True),patch.object(transport,"_request") as req:
            rows=transport.accounts()
            self.assertEqual({r["platform"] for r in rows},{transport.YOUTUBE,transport.INSTAGRAM,transport.TIKTOK})
            self.assertTrue(all(not r["ready"] and r["account_id"] is None for r in rows))
            req.assert_not_called()

    def test_youtube_native_schedule_and_ai_flag(self):
        with patch.dict(os.environ,self.youtube_credentials,clear=True),patch.object(transport,"_request",side_effect=self.youtube_mocks()) as req:
            rec=transport.submit(self.path,self.manifest)
            self.assertEqual(rec,{"provider":"youtube_data_api","remote_id":"vid-test","status":"scheduled"})
            meta=req.call_args_list[2].kwargs["obj"]
            self.assertEqual(meta["status"],{"privacyStatus":"private","publishAt":self.when,
                                             "containsSyntheticMedia":True,"selfDeclaredMadeForKids":False})
            self.assertEqual(meta["snippet"]["description"],self.manifest["caption"])
            self.assertEqual(meta["snippet"]["title"],self.manifest["title"])
            upload=req.call_args_list[3]
            self.assertEqual(upload.args[0],"PUT")
            self.assertEqual(upload.kwargs["data"],self.raw)
            self.assertTrue(upload.kwargs["write"])
            self.assertEqual(req.call_count,4)

    def test_bad_destination_refuses_youtube_upload(self):
        with patch.dict(os.environ,self.youtube_credentials,clear=True),patch.object(transport,"_request",side_effect=self.youtube_mocks()) as req:
            with self.assertRaisesRegex(transport.TransportError,"no longer matches"):
                transport.submit(self.path,{**self.manifest,"account_id":"UCdifferent"})
            self.assertEqual(req.call_count,2)

    def test_bad_resumable_url_never_receives_bytes(self):
        cases=["https://bad.example/upload/youtube/v3/videos?upload_id=test",
               "https://www.googleapis.com.evil.example/upload/youtube/v3/videos?upload_id=test",
               "http://www.googleapis.com/upload/youtube/v3/videos?upload_id=test",
               "https://www.googleapis.com/drive/v3/files?upload_id=test",
               "https://www.googleapis.com/upload/youtube/v3/videos"]
        for url in cases:
            with self.subTest(url=url),patch.dict(os.environ,self.youtube_credentials,clear=True),patch.object(transport,"_request",side_effect=self.youtube_mocks(location=url)) as req:
                with self.assertRaisesRegex(transport.TransportError,"resumable-upload URL"):
                    transport.submit(self.path,self.manifest)
                self.assertEqual(req.call_count,3)

    def test_wrong_hash_and_past_schedule_are_local_rejections(self):
        with patch.object(transport,"_request") as req:
            for m in [{**self.manifest,"sha256":"0"*64},{**self.manifest,"when":"2024-01-01T01:00:00Z"},
                      {**self.manifest,"when":"2028-01-01T01:00:00+01:00"}]:
                with self.subTest(manifest=m),self.assertRaises(transport.TransportError):
                    transport.submit(self.path,m)
            req.assert_not_called()

    def test_requires_audience_and_five_minute_lead(self):
        no_audience={k:v for k,v in self.manifest.items() if k!="made_for_kids"}
        imminent=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=30)).isoformat()
        with patch.object(transport,"_request") as req:
            with self.assertRaisesRegex(transport.TransportError,"made-for-kids"):
                transport.submit(self.path,no_audience)
            with self.assertRaisesRegex(transport.TransportError,"too close"):
                transport.submit(self.path,{**self.manifest,"when":imminent})
            req.assert_not_called()

    def test_youtube_check_confirms_public(self):
        receipt={"provider":"youtube_data_api","remote_id":"vid-test","status":"scheduled"}
        mocks=self.youtube_mocks()[:2]+[({"items":[self.youtube_response(public=True)]},{})]
        with patch.dict(os.environ,self.youtube_credentials,clear=True),patch.object(transport,"_request",side_effect=mocks) as req:
            result=transport.check(self.manifest,receipt)
            self.assertEqual(result["status"],"published")
            self.assertEqual(result["external_url"],"https://www.youtube.com/watch?v=vid-test")
            self.assertEqual(req.call_args_list[-1].args[0],"GET")

    def test_buffer_instagram_and_tiktok_native_ai_metadata(self):
        for pf,service in [(transport.INSTAGRAM,"instagram"),(transport.TIKTOK,"tiktok")]:
            with self.subTest(pf=pf):
                channel=self.buffer_channel(platform=service)
                remote={"id":"buffer-post","channelId":"channel-ig","dueAt":self.when,"status":"scheduled","schedulingType":"automatic"}
                mocks=[({"data":{"channels":[channel]}},{}),
                       ({"status":"ready","type":"video","id":"asset-test"},{}),
                       ({"data":{"createPost":{"post":remote}}},{})]
                with patch.dict(os.environ,self.buffer_credentials,clear=True),patch.object(transport,"_request",side_effect=mocks) as req:
                    rec=transport.submit(self.path,self.buffer_manifest(pf))
                    self.assertEqual(rec,{"provider":"buffer","remote_id":"buffer-post","status":"scheduled"})
                    upload=req.call_args_list[1]
                    self.assertEqual(upload.args[1],"https://uploads.buffer.com/uploads")
                    self.assertEqual(upload.kwargs["data"],self.raw)
                    self.assertEqual(upload.kwargs["headers"]["Tus-Resumable"],"1.0.0")
                    self.assertTrue(upload.kwargs["headers"]["Upload-Metadata"].startswith("filename "))
                    inp=req.call_args_list[2].kwargs["obj"]["variables"]["input"]
                    self.assertTrue(inp["metadata"][service]["isAiGenerated"])
                    self.assertTrue(inp["aiAssisted"])
                    self.assertEqual(inp["schedulingType"],"automatic")
                    self.assertEqual(inp["dueAt"],self.when)
                    self.assertEqual(inp["assets"],[{"video":{"id":"asset-test"}}])
                    self.assertEqual(inp["text"],self.manifest["caption"])
                    if service=="instagram":
                        self.assertEqual(inp["metadata"][service]["type"],"reel")
                    self.assertEqual(req.call_count,3)

    def test_buffer_rejects_reminders_personal_and_paused_before_upload(self):
        channels=[self.buffer_channel(type="profile"),self.buffer_channel(metadata={"defaultToReminders":True}),
                  self.buffer_channel(isQueuePaused=True),self.buffer_channel(isDisconnected=True),
                  self.buffer_channel(organizationId="another-org")]
        for row in channels:
            with self.subTest(row=row),patch.dict(os.environ,self.buffer_credentials,clear=True),patch.object(transport,"_request",return_value=({"data":{"channels":[row]}},{})) as req:
                with self.assertRaisesRegex(transport.TransportError,"not connected and eligible"):
                    transport.submit(self.path,self.buffer_manifest())
                self.assertEqual(req.call_count,1)

    def test_buffer_upload_rejection_does_not_schedule(self):
        mocks=[({"data":{"channels":[self.buffer_channel()]}},{}),({"status":"processing","id":"asset-x","type":"video"},{})]
        with patch.dict(os.environ,self.buffer_credentials,clear=True),patch.object(transport,"_request",side_effect=mocks) as req:
            with self.assertRaisesRegex(transport.TransportError,"Nothing was scheduled"):
                transport.submit(self.path,self.buffer_manifest())
            self.assertEqual(req.call_count,2)

    def test_ambiguous_provider_write_not_resubmitted(self):
        mocks=[({"data":{"channels":[self.buffer_channel()]}},{}),
               ({"status":"ready","type":"video","id":"asset-test"},{}),
               ({"data":None,"errors":[{"message":"Field resolve failed"}]}, {})]
        with patch.dict(os.environ,self.buffer_credentials,clear=True),patch.object(transport,"_request",side_effect=mocks) as req:
            with self.assertRaises(transport.TransportError) as ctx:
                transport.submit(self.path,self.buffer_manifest())
            self.assertTrue(ctx.exception.ambiguous)
            self.assertEqual(req.call_count,3)

    def test_typed_rejection_not_ambiguous(self):
        mocks=[({"data":{"channels":[self.buffer_channel()]}},{}),
               ({"status":"ready","type":"video","id":"asset-test"},{}),
               ({"data":{"createPost":{"message":"quota"}}},{})]
        with patch.dict(os.environ,self.buffer_credentials,clear=True),patch.object(transport,"_request",side_effect=mocks) as req:
            with self.assertRaises(transport.TransportError) as ctx:
                transport.submit(self.path,self.buffer_manifest())
            self.assertFalse(ctx.exception.ambiguous)
            self.assertEqual(req.call_count,3)

    def test_buffer_check_requires_correct_receipt_and_automatic_sent(self):
        receipt={"provider":"buffer","remote_id":"buffer-post","status":"scheduled"}
        base={"id":"buffer-post","channelId":"channel-ig","dueAt":self.when,"status":"sent","schedulingType":"automatic",
              "externalLink":"https://www.instagram.com/reel/abc/"}
        for post, expected in [(base,"published"),({**base,"schedulingType":"notification"},"submitted_needs_review"),
                               ({**base,"channelId":"wrong-destination"},"submitted_needs_review")]:
            with self.subTest(post=post),patch.dict(os.environ,self.buffer_credentials,clear=True),patch.object(transport,"_request",side_effect=[({"data":{"channels":[self.buffer_channel()]}},{}),({"data":{"post":post}},{})]):
                result=transport.check(self.buffer_manifest(),receipt)
                self.assertEqual(result["status"],expected)
                if expected=="published":
                    self.assertEqual(result["external_url"],base["externalLink"])


if __name__=="__main__":
    unittest.main()
