import unittest
from studio.creative_review import review_story, rank_references, check_hook
class CreativeReviewTest(unittest.TestCase):
    def test_hook_flags_greeting(self):
        self.assertTrue(check_hook("Hey guys, today I want to show you how.")["flags"])
        a=review_story([{"narration":"My toaster charged me two pounds for breakfast."},{"narration":"It called itself a restaurant. I left a one-star review."}])
        self.assertIn("hook",a)
        self.assertIn("style",a)
        self.assertIn("not a virality prediction",a["note"])
    def test_ranking_requires_real_baseline(self):
        self.assertEqual(rank_references([{"account":"a","views":100,"median":10},{"account":"b","views":500,"median":250}])["ranked"][0]["account"],"a")
        with self.assertRaises(ValueError):rank_references([{"account":"a","views":100}])
