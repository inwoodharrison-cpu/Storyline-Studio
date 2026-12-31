"""Local benchmark and redacted official API contract tests."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio.engine import Store
from studio.research_growth import (dashboard, record_observation, refresh_youtube,
                                    source_status)
UTC=dt.timezone.utc
NOW=dt.datetime(2026,12,30,12,tzinfo=UTC)
CHANNEL="UC"+"a"*22

class GrowthTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store=Store(Path(self.tmp.name)/"studio.sqlite3")
        self.source=self.store.add_source({"url":"https://www.instagram.com/example/","title":"Example reference",
            "notes":"Instagram requires sign-in; contents not verified."})
    def payload(self,id,older=10,views=100,age=24,**kwargs):
        pub=NOW-dt.timedelta(days=older)
        return {"platform":"instagram_reels","account":"@Example","external_post_id":id,
                "published_at":pub.isoformat(),"observed_at":(pub+dt.timedelta(hours=age)).isoformat(),
                "views":views,"metric":"public_views","format":"short_form","role":"baseline",
                "source_id":self.source["id"],**kwargs}
    def put(self,*args,**kwargs):
        return record_observation(self.store,self.payload(*args,**kwargs),now=NOW)
    def test_real_age_matched_unique_historical_baseline(self):
        for i,v in enumerate([100,200,300,400,500]):
            self.put("prior"+str(i),older=10+i,views=v)
        self.put("prior0",older=10,views=100,age=25)   # same post, not a sixth baseline
        self.put("prior_bad_age",older=15,views=2_000_000,age=71)
        self.put("other_platform",older=8,views=99_999_999,platform="tiktok")
        self.put("other_account",older=8,views=99_999_999,account="Other")
        self.put("other_metric",older=8,views=99_999_999,metric="plays")
        self.put("not_short",older=8,views=99_999_999,format="long_form")
        self.put("future_baseline",older=1,age=18,views=99_999_999)
        self.put("too_old",older=100,views=99_999_999)
        r=self.put("new",older=3,views=900,role="candidate",verified=True,
                   eligible_for_audience_xp=True)
        self.assertFalse(r["verified"]);self.assertFalse(r["eligible_for_audience_xp"])
        report=dashboard(self.store,now=NOW)
        results=report["benchmarks"]["cohorts"][0]["ranked"]
        self.assertEqual(len(results),1)
        self.assertEqual(results[0]["baseline_n"],5);self.assertEqual(results[0]["median"],300)
        self.assertEqual(results[0]["multiple"],3);self.assertEqual(report["source_total"],1)
        self.assertEqual(self.store.state()["xp"]["milestones"],0)
    def test_pending_and_correction_no_fabricated_ratio(self):
        for i in range(4):self.put("prior"+str(i),older=10+i)
        self.put("one",older=3,views=11000,role="candidate")
        self.put("one",older=3,views=51000,role="candidate")
        self.put("other",older=3,views=1,role="candidate",age=30)
        x=dashboard(self.store,now=NOW)
        self.assertFalse(x["benchmarks"]["cohorts"])
        self.assertEqual(len(x["benchmarks"]["pending"]),2)
        self.assertEqual(len([r for r in x["manual_observations"] if r["external_post_id"]=="one"]),1)
        self.assertEqual(x["sources"][0]["evidence_status"],"restricted_or_playback_unverified")
    def test_manual_rejects_fake_provenance_or_invalid_times(self):
        with self.assertRaises(ValueError): self.put("one",source="youtube_api")
        with self.assertRaises(ValueError): self.put("one",views=True)
        with self.assertRaises(ValueError): self.put("one",older=0)
        with self.assertRaises(ValueError): self.put("one",published_at="2026-12-23T00:00:00")
        self.put("one")
        with self.assertRaises(ValueError): self.put("one",account="changed")
    def test_no_config_no_network(self):
        with patch.dict(os.environ,{"YOUTUBE_API_KEY":""}), patch("studio.research_growth._api_get") as req:
            r=refresh_youtube(self.store,["https://youtube.com/shorts/abcDEFGHIJK"])
        self.assertEqual(r["status"],"not_configured");req.assert_not_called()
    def test_official_mock_raw_counts_only_and_expiry(self):
        def yt(id,public=True,views="12000"):
            return {"id":id,"snippet":{"channelId":CHANNEL,"channelTitle":"Creator",
                         "publishedAt":"2026-12-27T12:00:00Z","title":"Independent reference"},
                         "statistics":{"viewCount":views},"contentDetails":{"duration":"PT30S"},
                         "status":{"privacyStatus":"public" if public else "private"}}
        responses=[[yt("abcDEFGHIJK"),yt("abcDEFGHIJL",public=False)],
                   [{"id":CHANNEL,"contentDetails":{"relatedPlaylists":{"uploads":"UU"+"a"*22}}}],
                   [{"contentDetails":{"videoId":"abcDEFGHIJM"}}],
                   [yt("abcDEFGHIJM",views="44")]]
        with patch.dict(os.environ,{"YOUTUBE_API_KEY":"secret-test-only"}),patch("studio.research_growth._api_get",side_effect=responses) as req:
            r=refresh_youtube(self.store,["abcDEFGHIJK","abcDEFGHIJL"],now=NOW)
        self.assertEqual([a.args[0] for a in req.call_args_list],["videos","channels","playlistItems","videos"])
        self.assertEqual(r["missing"],["abcDEFGHIJL"])
        self.assertEqual(r["observations"][0]["viewCount"],12000)
        self.assertIsNone(r["observations"][0]["likeCount"])
        self.assertFalse(any("multiple" in q for q in r["observations"]))
        report=dashboard(self.store,now=NOW)
        self.assertEqual(len(report["youtube_raw"]),2);self.assertFalse(report["benchmarks"]["cohorts"])
        self.assertFalse(report["manual_observations"]);self.assertEqual(self.store.state()["xp"]["milestones"],0)
        self.assertFalse(dashboard(self.store,now=NOW+dt.timedelta(days=30))["youtube_raw"])
    def test_status_does_not_conflate_sources(self):
        self.assertEqual(source_status({"notes":"Public caption viewed; exact video/audio not verified."}),"recorded_text_or_metadata")
        self.assertEqual(source_status({"notes":"Public reel visually reviewed muted; exact audio unverified."}),"recorded_visual_review")
        self.assertEqual(source_status({"notes":"No known source observation."}),"owner_notes_only")

if __name__=="__main__":unittest.main()
