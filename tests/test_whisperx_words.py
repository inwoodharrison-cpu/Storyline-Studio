from pathlib import Path
import math,os,tempfile,unittest,wave
from unittest.mock import patch
from studio import whisperx_words as w

ROOT=Path(__file__).resolve().parents[1]
AUDITION=ROOT/"assets/voice-auditions/Pocket-Marius-Narrator.wav"
SCRIPT="The toaster has issued a parking ticket. Apparently, breakfast was in a loading bay. He appealed the fine. It asked for two forms of bread."

class WhisperXWordTests(unittest.TestCase):
    def test_validate_real_rows(self):
        rows=[{"word":"One","start":.2,"end":.4,"score":.8},{"word":"two.","start":.6,"end":1.0,"score":.9}]
        good,q=w._check_alignment(rows,"One two.",1.1)
        self.assertEqual(q["coverage"],1.0)
        self.assertEqual(good[1]["start"],.6)
        for altered in (
          rows[:-1],
          [dict(rows[0],word="Other"),rows[1]],
          [dict(rows[0],score=.03),rows[1]],
          [dict(rows[0],start=float("nan")),rows[1]],
          [dict(rows[0],end=1.2),rows[1]],
          [rows[0],dict(rows[1],start=.3)],
          [rows[0],{k:v for k,v in rows[1].items() if k!="score"}],
        ):
            with self.assertRaises(w.WhisperXUnavailable):w._check_alignment(altered,"One two.",1.1)
    def test_spelled_numbers_required(self):
        with self.assertRaises(w.WhisperXUnavailable):w._clean("There are 42 boxes.")
        self.assertEqual(w._clean("There are forty two boxes."),"There are forty two boxes.")
    def test_missing_assets_fallback(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"test.wav"
            with wave.open(str(p),"wb") as out:
                out.setnchannels(1);out.setsampwidth(2);out.setframerate(24000);out.writeframes(b"\x00"*48000)
            with patch.dict(os.environ,{"STUDIO_WHISPERX_MODELS":root}):
                self.assertFalse(w.status()["configured"])
                result=w.align_scene("Original narration.",p)
                self.assertEqual(result["mode"],"estimated")
                self.assertEqual(result["words"],[])
    @unittest.skipUnless(w.status()["configured"] and AUDITION.is_file(),"Pinned local model/worker or original audition absent")
    def test_actual_original_marius_alignment(self):
        result=w.align_scene(SCRIPT,AUDITION)
        self.assertEqual(result["mode"],"whisperx_forced_alignment",result)
        self.assertEqual(len(result["words"]),25)
        self.assertEqual(result["quality"]["coverage"],1.0)
        self.assertGreater(result["quality"]["mean_score"],.5)
        self.assertLessEqual(result["words"][-1]["end"],w._duration(AUDITION))
        # Audible pause after the original narration's first sentence.
        self.assertGreater(result["words"][7]["start"]-result["words"][6]["end"],.4)
