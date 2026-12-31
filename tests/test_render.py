"""Actual local episode media smoke test plus storyboard contract checks."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image, ImageChops, ImageStat
from studio.render import normalise_storyboard, render_episode, RenderError, _caption_word

STORY={"title":"The Unexpected Permit","scenes":[
    {"title":"Kiosk","scene_type":"hook","seconds":1.5,"visual":"A vending machine and cloud",
     "narration":"Weather vending.","props":["vending_machine","cloud"]},
    {"title":"Rain","scene_type":"turn","seconds":1.5,"visual":"A storm cloud rises",
     "narration":"Surprise storm.","props":["vending_machine","storm_cloud"]},
]}

class RendererContract(unittest.TestCase):
    def test_aliases_and_explicit_props(self):
        r=normalise_storyboard(STORY)
        self.assertEqual([x["scene_type"] for x in r["scenes"]],["intro","escalation"])
        self.assertEqual(r["scenes"][1]["props"],["vending_machine","storm_cloud"])
        self.assertFalse(r["scenes"][0]["warnings"])
    def test_directed_scene_validates_location_and_action(self):
        scene={"title":"Passenger","seconds":2,"scene_type":"intro","props":[],"location":"aircraft_cabin","action":"clap"}
        r=normalise_storyboard({"title":"Encore","scenes":[scene]})["scenes"][0]
        self.assertEqual((r["location"],r["action"],r["props"],r["warnings"]),("aircraft_cabin","clap",[],[]))
        with self.assertRaises(ValueError):normalise_storyboard({"title":"Bad","scenes":[dict(scene,action="unknown")]})
    def test_fallback_and_narration_partition(self):
        r=normalise_storyboard({"title":"Original","narration":"One two three four","scenes":[
            {"title":"First","seconds":1,"scene_type":"unknown","visual":"unrecognised scene"},
            {"title":"Second","seconds":1,"scene_type":"close","props":["not_installed"]}]})
        self.assertEqual(r["scenes"][0]["scene_type"],"reaction")
        self.assertEqual(r["scenes"][1]["scene_type"],"resolution")
        self.assertEqual(r["scenes"][0]["narration"],"One two")
        self.assertEqual(r["scenes"][1]["narration"],"three four")
        self.assertTrue(r["scenes"][0]["warnings"] and r["scenes"][1]["warnings"])
    def test_invalid_duration_and_caption_markup(self):
        for value in (False,float("nan"),0,31,"5"):
            with self.assertRaises(ValueError):
                normalise_storyboard({"title":"Bad","scenes":[{"seconds":value}]})
        self.assertNotIn("{",_caption_word(r"{\pos(300,10)}word"))
        self.assertNotIn("\\",_caption_word(r"{\pos(300,10)}word"))
    @unittest.skipUnless(all(shutil.which(x) for x in ("ffmpeg","ffprobe","blender")),"Local renderer dependencies not installed")
    def test_rejects_nonportrait_and_unavailable_narration(self):
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(ValueError):
                render_episode(STORY,out,resolution=(640,360))
            with patch("studio.render._has_flite",return_value=False):
                with self.assertRaisesRegex(RenderError,"original WAV"):
                    render_episode(STORY,out)
    @unittest.skipUnless(all(shutil.which(x) for x in ("ffmpeg","ffprobe","blender")),"Local renderer dependencies not installed")
    def test_actual_video_has_distinct_motion_and_audio(self):
        filters=subprocess.run(["ffmpeg","-hide_banner","-filters"],capture_output=True,text=True,check=True).stdout
        if "flite" not in filters:self.skipTest("Local Flite narration filter unavailable")
        with tempfile.TemporaryDirectory() as out:
            r=render_episode(STORY,out,resolution=(180,320),sample_fps=3)
            info=json.loads(Path(r["metadata"]).read_text())
            self.assertEqual((info["width"],info["height"]),(180,320))
            self.assertEqual((info["video_codec"],info["audio_codec"]),("h264","aac"))
            self.assertEqual(info["fps"],"24/1")
            self.assertEqual(info["caption_events"],4)
            self.assertFalse(info["music"])
            self.assertGreaterEqual(info["rendered_3d_frames"],9)
            self.assertGreaterEqual(info["duration_seconds"],3.0)
            self.assertEqual(info["narration"],"local_flite_kal16_preview_voice")
            self.assertTrue(Path(r["preview"]).is_file())
            # Compare upper frame region, away from the lower captions. A
            # changed scene AND genuine movement within the scene must exist.
            paths=[]
            for i,time in enumerate((.05,.75,info["scenes"][1]["start_seconds"]+.4)):
                p=Path(out)/f"frame_{i}.png"
                subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-ss",str(time),"-i",r["video"],
                                "-frames:v","1",str(p)],check=True,capture_output=True)
                paths.append(p)
            images=[Image.open(p).convert("RGB").crop((0,0,180,210)) for p in paths]
            motion=ImageStat.Stat(ImageChops.difference(images[0],images[1])).mean
            cut=ImageStat.Stat(ImageChops.difference(images[0],images[2])).mean
            self.assertGreater(sum(motion)/3,.25,motion)
            self.assertGreater(sum(cut)/3,1.0,cut)
            pcm=subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-i",r["video"],"-vn","-ac","1","-ar","24000",
                                "-f","s16le","-"],check=True,capture_output=True).stdout
            self.assertGreater(max(abs(int.from_bytes(pcm[i:i+2],"little",signed=True)) for i in range(0,len(pcm)-1,2)),300)

if __name__=="__main__":unittest.main()

