import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import world_render as W

# Original short supported example, not the owner's approved demo.
PLAN={"title":"Receipt Shock","narrator":"narrator","places":{"shop":{"kind":"shop","extras":0}},
      "lines":[{"say":"At this shop, every receipt costs one hundred pounds.",
                "shots":[{"who":["ginger"],"cam":"close","frame":1.35,"place":"shop","face":"shock","do":"hold",
                          "hold":{"thing":"note","text":"£100"}},
                         {"who":["ginger"],"cam":"insert","thing":{"thing":"note","text":"£100"},"on":"receipt"}]}]}

class WorldRendererTests(unittest.TestCase):
    def test_exact_cast_and_free_voice(self):
        p={**PLAN,"cast":{"ears":{"existing":"stranger"}},"music":"paid","voice":{"provider":"paid"}}
        fixed=W.normalized_plan(p)
        self.assertEqual(fixed["cast"]["ears"]["existing"],"big-ears")
        self.assertEqual(set(fixed["cast"]),set(W.CAST))
        self.assertEqual(fixed["music"],"none")
        self.assertEqual(fixed["voice"]["provider"],"free")
        self.assertEqual(p["music"],"paid")
    def test_bad_plan(self):
        for p in ({},{"lines":[{"say":"Nothing"}],"places":{"shop":{"kind":"shop"}}}):
            with self.assertRaises(ValueError):W.normalized_plan(p)
    def test_missing_dependencies(self):
        with patch.object(W.shutil,"which",return_value=None):
            self.assertFalse(W.available())
    def test_pause(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"pause"
            p.touch()
            with self.assertRaisesRegex(RuntimeError,"paused"):
                W._run(["does-not-run"],{},p)
    def test_checkpoint_retained_on_pause_and_deleted_after_success(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaisesRegex(RuntimeError,"paused"):
                with W.checkpoint_dir(root,PLAN,True) as work:
                    (work/"retained.jpg").write_bytes(b"fixture")
                    raise RuntimeError("paused")
            with W.checkpoint_dir(root,PLAN,True) as resumed:
                self.assertEqual((resumed/"retained.jpg").read_bytes(),b"fixture")
                self.assertTrue((resumed/"elapsed.json").is_file())
            self.assertFalse(resumed.exists())
    def test_qa_failure_stops_before_picture_and_preserves_previous(self):
        stages=[]
        def fake_run(cmd,env,pause,progress,stage,timeout):
            stages.append(stage)
            if stage=="voice":
                root=Path(cmd[-1]);(root/"voice").mkdir()
                (root/"voice/words.json").write_text(json.dumps({"provider":"free","words":[{}],"duration":4.0}))
            elif stage=="contact-sheet":
                root=Path(cmd[-2]);(root/"out").mkdir()
                (root/"out/sheet.jpg").write_bytes(b"fixture image")
            elif stage=="qa":
                root=Path(cmd[-3]);(root/"out/qa.json").write_text(json.dumps([{"kind":"hand over face"}]))
                (root/"out/plan.json").write_text(json.dumps({"duration":4.0,"shots":[]}))
            return ""
        with tempfile.TemporaryDirectory() as d, patch.object(W,"available",return_value=True), patch.object(W,"browser_path",return_value="chrome"), patch.object(W,"_run",side_effect=fake_run):
            path=Path(d)/"previous.mp4";path.write_bytes(b"prior finished file")
            with self.assertRaisesRegex(RuntimeError,"QA failed"):
                W.render_world(PLAN,path,preview=True)
            self.assertEqual(path.read_bytes(),b"prior finished file")
        self.assertEqual(stages,["check","voice","contact-sheet","qa"])
    def test_camera_repair_changes_only_frame_and_uses_source_id(self):
        import copy
        authored=copy.deepcopy(PLAN)
        authored["lines"][0]["shots"][0].pop("frame",None)
        before=copy.deepcopy(authored)
        receipt={"shots":[{"i":7,"source":0,"cam":"close"}]}
        edits=W.widen_camera(authored,[{"shot":7,"kind":"face low in frame (61%)"}],receipt)
        self.assertEqual(edits,[{"source":0,"from":1.0,"to":1.35}])
        self.assertEqual(authored["lines"][0]["shots"][0].pop("frame"),1.35)
        self.assertEqual(authored,before)
        self.assertFalse(W.widen_camera(authored,[{"shot":7,"kind":"hand over face"}],receipt))
    def test_framing_recovery_reruns_sheet_and_qa_then_stops_if_still_bad(self):
        stages=[]; frames=[]
        def fake_run(cmd,env,pause,progress,stage,timeout):
            stages.append(stage)
            if stage=="voice":
                root=Path(cmd[-1]);(root/"voice").mkdir()
                (root/"voice/words.json").write_text(json.dumps({"provider":"free","words":[{}],"duration":4.0}))
            if stage=="contact-sheet":
                root=Path(cmd[-2]);(root/"out").mkdir(exist_ok=True)
                (root/"out/sheet.jpg").write_bytes(b"fixture")
            elif stage=="qa":
                root=Path(cmd[-3])
                frames.append(json.loads((root/"story.json").read_text())["lines"][0]["shots"][0]["frame"])
                (root/"out/qa.json").write_text(json.dumps([{"shot":0,"kind":"face low in frame"}]))
                (root/"out/plan.json").write_text(json.dumps({"duration":4.0,"shots":[{"i":0,"source":0,"cam":"close"}]}))
                raise W.StageError("qa",2,"framing")
            return ""
        with tempfile.TemporaryDirectory() as d, patch.object(W,"available",return_value=True), patch.object(W,"browser_path",return_value="chrome"), patch.object(W,"_run",side_effect=fake_run):
            with self.assertRaisesRegex(RuntimeError,"QA failed"):
                W.render_world(PLAN,Path(d),preview=True)
        self.assertEqual(stages,["check","voice","contact-sheet","qa","contact-sheet","qa"])
        self.assertEqual(frames,[1.35,1.65])
    @unittest.skipUnless(os.environ.get("STORYLINE_WORLD_INTEGRATION")=="1","opt-in: real free TTS and browser")
    def test_real_render(self):
        self.assertTrue(W.available())
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"episode.mp4"
            stages=[]
            import copy
            authored=copy.deepcopy(PLAN); authored["lines"][0]["shots"][0].update(sfx="shake",sfxAt=.3)
            out,meta=W.render_world(authored,Path(d),preview=True,progress=lambda *args:stages.append(args[:3]))
            self.assertEqual(out,path)
            self.assertTrue(path.is_file())
            self.assertEqual(meta["media"]["width"],360)
            self.assertEqual(meta["media"]["height"],640)
            self.assertTrue(meta["media"]["audio_present"])
            self.assertEqual(meta["renderer"]["qa"]["issues"],0)
            self.assertIn(("qa",0,3),stages)
            self.assertLessEqual(meta["renderer"]["loudness"]["true_peak_dbfs"],-.5)
            self.assertGreaterEqual(meta["renderer"]["voice"]["word_boundaries"],8)
            self.assertEqual(len(meta["renderer"]["shot_timing"]),2)
            self.assertEqual(len(meta["renderer"]["action_sound_cues"]),1)
            self.assertEqual(meta["voice_provider"],"world_edge")
