from copy import deepcopy
from datetime import datetime,timezone
import unittest

from studio.game_progression import progression
NOW=datetime(2026,12,30,tzinfo=timezone.utc)
STAMP="2026-12-29T10:00:00Z"

def state():
    return {"xp":{"total":490},"sources":[{"url":f"https://example.com/{i}"} for i in range(26)],
            "episodes":[{"id":4,"research":{"x":1},"script":{"x":1},"storyboard":{"scenes":[{}]},"review":{"passed":True}}],
            "agents":[{"name":"research","xp":210,"label":"Researcher","workflow_xp":210},
                      {"name":"writer","xp":120,"label":"Writer","workflow_xp":120,"is_working":True},
                      {"name":"analytics","xp":0},{"name":"publisher","xp":0}],
            "events":[],"metrics":[],"milestones":[],"social_jobs":[]}

def receipt(**kw):
    return {"platform":"instagram_reels","external_post_id":"real1","verified":True,
            "provenance":"authorized_owner_analytics","achievement_use_permitted":True,
            "metric":"views","views":50000,"observed_at":STAMP,**kw}

class ProgressTests(unittest.TestCase):
    def test_actual_xp_rank_and_caps_without_mutation(self):
        s=state()
        original=deepcopy(s)
        p=progression(s,now=NOW)
        self.assertEqual(s,original)
        self.assertEqual(p["studio"]["xp"],490)
        self.assertEqual(p["studio"]["level"],5)
        self.assertEqual(p["studio"]["level_xp"],90)
        self.assertEqual(p["studio"]["next_level_xp"],10)
        self.assertEqual(p["campaign"][0]["observed_count"],26)
        self.assertEqual(p["campaign"][0]["progress"],10)
        self.assertEqual(p["campaign"][0]["percent"],100)
        self.assertEqual(p["next_objective"]["id"],"first_cut")
        self.assertEqual(p["selected_episode"]["stage"],"render")
        self.assertEqual([w["rank"] for w in p["workers"]],[1,2,3,3])
        self.assertEqual(p["workers"][1]["status"],"working")
        self.assertFalse(p["audience"]["available"])

    def test_preview_or_fabricated_full_do_not_unlock(self):
        s=state()
        e=s["episodes"][0]
        for artifact in [{"metadata":{"quality":"preview"}},{"metadata":{"quality":"full"}}]:
            e["render"]=artifact
            p=progression(s,now=NOW)
            self.assertEqual(p["next_objective"]["id"],"first_cut")
        e["render"]={"metadata":{"quality":"full"},"sha256":"a"*64,"bytes":5000,"video_probe":{"width":1080,"height":1920}}
        p=progression(s,now=NOW)
        self.assertEqual(p["next_objective"]["id"],"first_review")
        self.assertEqual(p["selected_episode"]["stage"],"approval")
        e["approval"]={"decision":"approved"}
        self.assertEqual(progression(s,now=NOW)["selected_episode"]["stage"],"schedule")
        s["social_jobs"]=[{"episode_id":4,"status":"sent","platform":"instagram_reels","remote_id":"remote","external_url":"https://www.instagram.com/reel/1/"}]
        self.assertEqual(progression(s,now=NOW)["next_objective"]["id"],"first_schedule")

    def test_manual_public_and_unlinked_receipts_never_unlock(self):
        s=state()
        s["metrics"]=[receipt(views=9999999)]
        s["milestones"]=[{"active":True,"verified":False,"platform":"instagram_reels","external_post_id":"real1","threshold":50000}]
        p=progression(s,eligible_audience_receipts=[receipt()],now=NOW)
        self.assertFalse(p["audience"]["available"])
        self.assertEqual(p["audience"]["pending_manual_count"],1)
        self.assertTrue(all(not m["unlocked"] and m["progress"] is None for m in p["audience"]["milestones"]))
        s["social_jobs"]=[{"status":"published","platform":"instagram_reels","remote_id":"real1","external_url":"https://www.instagram.com/reel/1/"}]
        for invalid in [receipt(verified=False),receipt(provenance="public_api"),receipt(achievement_use_permitted=False),
                        receipt(views=True),receipt(observed_at="2027-01-01T00:00:00Z"),receipt(metric="likes")]:
            self.assertFalse(progression(s,eligible_audience_receipts=[invalid],now=NOW)["audience"]["available"])

    def test_verified_post_milestones_threshold_and_correction(self):
        s=state()
        s["social_jobs"]=[{"status":"published","platform":"instagram_reels","remote_id":"real1","external_url":"https://www.instagram.com/reel/1/"},
                          {"status":"published","platform":"instagram_reels","remote_id":"real2","external_url":"https://www.instagram.com/reel/2/"}]
        rows=[receipt(views=25000),receipt(external_post_id="real2",views=26000)]
        p=progression(s,eligible_audience_receipts=rows,now=NOW)
        self.assertEqual(p["audience"]["highest_verified_views"],26000)
        self.assertTrue(p["audience"]["milestones"][0]["unlocked"])
        self.assertFalse(p["audience"]["milestones"][1]["unlocked"])
        p=progression(s,eligible_audience_receipts=rows+[receipt(views=50000,observed_at="2026-12-29T11:00:00Z")],now=NOW)
        self.assertTrue(p["audience"]["milestones"][1]["unlocked"])
        self.assertEqual(p["studio"]["xp"],490)
        self.assertEqual(p["audience"]["milestones"][1]["progress"],50000)
        p=progression(s,eligible_audience_receipts=rows+[receipt(views=50000),receipt(views=100)],now=NOW)
        self.assertEqual(p["audience"]["highest_verified_views"],26000)
        self.assertFalse(p["audience"]["milestones"][1]["unlocked"])

    def test_render_job_and_empty(self):
        s=state()
        s["render_jobs"]={"4":{"status":"running"}}
        self.assertEqual(progression(s,now=NOW)["selected_episode"]["status"],"working")
        p=progression({},now=NOW)
        self.assertEqual(p["studio"]["xp"],0)
        self.assertIsNone(p["selected_episode"])

if __name__=="__main__":unittest.main()
