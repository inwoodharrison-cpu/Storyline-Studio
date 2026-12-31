import importlib.util
import tempfile
import unittest
from pathlib import Path

from studio.audio_timing import analyze_file, analyze_samples, propose_cuts

AVAILABLE = all(importlib.util.find_spec(name) is not None for name in ("librosa","numpy","soundfile"))


class CutTests(unittest.TestCase):
    def test_narration_and_music_snap(self):
        rows = propose_cuts([2,4,6],duration=8,kind="narration",pauses=[(1.75,1.98),(4.1,4.5)])
        self.assertAlmostEqual(rows[0]["suggested_seconds"],1.94)
        self.assertAlmostEqual(rows[1]["suggested_seconds"],4.14)
        self.assertIsNone(rows[2]["suggested_seconds"])
        rows = propose_cuts([2,4],duration=8,kind="music",beats=[2.1,4.3])
        self.assertEqual(rows[0]["suggested_seconds"],2.1)
        self.assertIsNone(rows[1]["suggested_seconds"])

    def test_duplicate_neighbouring_targets_suppressed(self):
        rows = propose_cuts([1.9,2.1],duration=8,kind="music",beats=[2.0])
        self.assertTrue(all(r["suggested_seconds"] is None for r in rows))

    def test_reject_invalid_inputs(self):
        for cuts in [[2,2],[3,2],[-1],[8],[float("nan")],[True]]:
            with self.assertRaises(ValueError):
                propose_cuts(cuts,duration=8,kind="music")
        with self.assertRaises(ValueError):
            propose_cuts([2],duration=8,kind="music",snap_window=.251)

@unittest.skipUnless(AVAILABLE,"Install optional audio-analysis requirements")
class SignalTests(unittest.TestCase):
    def test_real_click_metronome_and_narration_mode(self):
        import numpy as np
        import soundfile as sf
        # Original synthetic metronome, not a song or protected recording.
        sr=22050
        y=np.zeros(sr*12,dtype=np.float32)
        n=sr//30
        burst=.8*np.sin(np.linspace(0,2*np.pi*30,n))*np.exp(-np.arange(n)/100)
        for t in np.arange(.25,12,.5):
            at=int(sr*t)
            y[at:at+n]=burst
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"metronome.wav"
            sf.write(path,y,sr)
            r=analyze_file(path,kind="music",cuts=[2.15,5.40,7.40])
        self.assertEqual(r["rhythm_state"],"consistent_candidate",r)
        self.assertAlmostEqual(r["tempo_bpm"],120,delta=5)
        self.assertGreater(len(r["beat_seconds"]),15)
        self.assertTrue(all(abs(x["delta_seconds"])<=.25 for x in r["cut_suggestions"] if x["delta_seconds"] is not None))
        self.assertFalse(r["edits_applied"])
        n=analyze_samples(y,sr,kind="narration",cuts=[2.1])
        self.assertIsNone(n["tempo_bpm"])
        self.assertEqual(n["beat_seconds"],[])
        self.assertGreater(len(n["low_energy_intervals_seconds"]),0)

    def test_silent_and_uncertain(self):
        import numpy as np
        sr=22050
        for val in [0,.00001]:
            r=analyze_samples(np.full(sr*6,val,dtype=np.float32),sr,kind="music",cuts=[2])
            self.assertEqual(r["rhythm_state"],"silent")
            self.assertIsNone(r["cut_suggestions"][0]["suggested_seconds"])
        r=analyze_samples(np.sin(np.arange(sr*2)*.03).astype(np.float32),sr,kind="music",cuts=[1])
        self.assertEqual(r["rhythm_state"],"uncertain")
        self.assertIsNone(r["tempo_bpm"])

    def test_original_pocket_narrator(self):
        path=Path(__file__).resolve().parents[1]/"assets/voice-auditions/Pocket-Javert-Narrator.wav"
        if not path.exists():
            self.skipTest("Optional audition voice asset not installed")
        r=analyze_file(path,kind="narration",cuts=[2,4])
        self.assertEqual(r["analysis_state"],"analyzed")
        self.assertEqual(r["beat_seconds"],[])
        self.assertIsNone(r["tempo_bpm"])
        self.assertGreater(len(r["low_energy_intervals_seconds"]),0)
        self.assertGreater(len(r["onset_seconds"]),0)

if __name__=="__main__":
    unittest.main()
