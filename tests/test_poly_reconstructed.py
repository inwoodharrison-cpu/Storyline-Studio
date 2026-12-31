import unittest,array,math
from studio.poly_timing import derive_scene_performance,validate_performance
from studio.poly_graphics_manifest import validate_graphics_report,EFFECTS,VERSION
from studio.render import normalise_storyboard
class Reconstructed(unittest.TestCase):
    def setUp(self):self.spec={"location":"shop","scene_type":"inspection","action":"scan","props":["checkout","lemon"],"character":"merv","frames":12,"seconds":1.}
    def test_pcm(self):
        p=derive_scene_performance(self.spec,b"\0"*48000,fps=12);self.assertEqual(max(p["jaw"]),0)
        audio=array.array("h",(int(10000*math.sin(i/8)) if i>12000 else 0 for i in range(24000))).tobytes()
        q=derive_scene_performance(self.spec,audio,fps=12);self.assertEqual(q["jaw"][0],0);self.assertGreater(q["jaw"][-1],.5);self.assertNotEqual(q["audio_sha256"],p["audio_sha256"]);self.assertFalse(q["phoneme_lip_sync"])
    def test_dc(self):
        q=derive_scene_performance(self.spec,array.array("h",[1200]*24000).tobytes(),fps=12);self.assertEqual(max(q["jaw"]),0)
    def test_invalid_channels(self):
        p=derive_scene_performance(self.spec,b"",fps=12);p["jaw"][0]=float("nan")
        with self.assertRaises(ValueError):validate_performance(p,12)
    def test_low_poly_contract(self):
        a=normalise_storyboard({"title":"Test","scenes":[self.spec]},style_profile="low_poly");self.assertEqual(a["scenes"][0]["character"],"merv")
        for k,v in (("character","dex"),("action","walk"),("props",["unavailable"]),("location","runway")):
            with self.assertRaises(ValueError):normalise_storyboard({"title":"Bad","scenes":[dict(self.spec,**{k:v})]},style_profile="low_poly")
        row=normalise_storyboard({"title":"Empty","scenes":[dict(self.spec,props=[])]},style_profile="low_poly")["scenes"][0];self.assertEqual(row["props"],[])
    def test_graphics_11(self):
        r={"location":"shop","version":VERSION,"effects":{k:{"status":"Not applicable","detail":"No appropriate surface"} for k in EFFECTS}}
        self.assertEqual(len(validate_graphics_report(r,"shop")["effects"]),11);del r["effects"]["bloom"]
        with self.assertRaises(ValueError):validate_graphics_report(r,"shop")
if __name__=="__main__":unittest.main()
