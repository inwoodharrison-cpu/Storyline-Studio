"""Pure Python contract: typed native cast remains explicit and fails closed when absent."""
import unittest
from studio.render import normalise_storyboard, CHARACTERS
from studio.engine import CHARACTERS as ENGINE_CAST
class RigContract(unittest.TestCase):
    def test_native_cast_is_explicit_in_both_schemas(self):
        self.assertIn("dex",CHARACTERS);self.assertIn("dex",ENGINE_CAST)
        story=normalise_storyboard({"title":"A deadpan reaction","scenes":[{"title":"Reaction","seconds":1,"character":"dex","scene_type":"reaction","location":"portrait","action":"react"}]})
        self.assertEqual(story["scenes"][0]["character"],"dex")
    def test_legacy_auto_is_not_reinterpreted(self):
        story=normalise_storyboard({"title":"Legacy","scenes":[{"title":"Old","seconds":1}]})
        self.assertEqual(story["scenes"][0]["character"],"auto")
