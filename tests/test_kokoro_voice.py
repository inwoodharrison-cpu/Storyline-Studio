"""Adapter validation and mock worker contract (no model/network in unit tests)."""
import json
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from studio import kokoro_voice as K

class KokoroTests(unittest.TestCase):
    def test_missing_and_untrusted_assets_fail_closed(self):
        with patch.dict(os.environ,{"STUDIO_KOKORO_MODEL":"/missing-kokoro-file.onnx"}):
            self.assertFalse(K.configured())
            self.assertIn("not installed",K.status()["reason"])
        with self.assertRaises(K.KokoroUnavailable):
            K._verify_asset(Path(__file__),"model")

    def test_pcm_and_model_timing_validation(self):
        samples=np.tile(np.array([.15,-.1],dtype=np.float32),12000)
        pcm,duration=K._pcm(samples,24000)
        self.assertEqual(duration,1.0);self.assertEqual(len(pcm),48000)
        for bad in (np.zeros(5),np.array([float("nan"),.1]),np.array([[.1,.2]])):
            with self.assertRaises(K.KokoroUnavailable):K._pcm(bad,24000)
        with self.assertRaises(K.KokoroUnavailable):K._pcm(samples,16000)
        good=[SimpleNamespace(phoneme="h",start=.01,end=.09),SimpleNamespace(phoneme="ɛ",start=.09,end=.16)]
        self.assertEqual(K._validated_timings(good,1)[1],{"phoneme":"ɛ","start":.09,"end":.16})
        self.assertEqual(K._validated_timings([SimpleNamespace(phoneme="h",start=2,end=3)],1),[])
        self.assertEqual(K._validated_timings(list(reversed(good)),1),[])

    def test_known_incompatible_int8_is_not_ready(self):
        model=SimpleNamespace(stat=lambda:SimpleNamespace(st_size=K.ASSETS["kokoro-v1.0.int8.onnx"][0]))
        config=K.Config(sys.executable,model,Path("voices"),"bm_george",1.)
        with patch.object(K,"_config",return_value=config),patch.object(K,"_verify_asset"),patch.object(K,"_package_ready",return_value=True):
            self.assertFalse(K.configured())
            self.assertIn("INT8 export failed ConvInteger",K.status()["reason"])

    def test_mock_model_contract_and_disclosure(self):
        class Fake:
            has_timings=True
            def __init__(self,model,voices):pass
            def create_timed(self,text,voice,speed,lang):
                self_args=(text,voice,speed,lang)
                assert self_args==("Original narration","bm_george",1.0,"en-gb")
                return np.tile(np.array([.1,-.1],dtype=np.float32),12000),24000,[SimpleNamespace(phoneme="o",start=0.,end=.2)]
        with patch.dict(sys.modules,{"kokoro_onnx":SimpleNamespace(Kokoro=Fake)}),patch.object(K,"_verify_asset"),patch.object(K.importlib.metadata,"version",return_value=K.PACKAGE_VERSION),patch.dict(os.environ,{}):
            pcm,meta=K._synthesize("Original narration","model","voices","bm_george",1.)
        self.assertEqual(len(pcm),48000);self.assertEqual(meta["timing_mode"],"model_phonemes")
        self.assertEqual(meta["provider"],"kokoro_onnx_local_cpu");self.assertEqual(meta["language"],"en-gb")
        class NoTiming(Fake):
            has_timings=False
            def create(self,text,voice,speed,lang):return np.array([.1,-.1],dtype=np.float32),24000
        with patch.dict(sys.modules,{"kokoro_onnx":SimpleNamespace(Kokoro=NoTiming)}),patch.object(K,"_verify_asset"),patch.object(K.importlib.metadata,"version",return_value=K.PACKAGE_VERSION),patch.dict(os.environ,{}):
            _,meta=K._synthesize("Original narration","model","voices","bm_george",1.)
        self.assertEqual(meta["timing_mode"],"scene_only");self.assertEqual(meta["phonemes"],[])

    def test_parent_worker_validates_actual_wav(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);cfg=K.Config(sys.executable,root/"model",root/"voices","bm_george",1.)
            def worker(argv,**kwargs):
                self.assertIn("--worker",argv)
                data=json.loads(kwargs["input"])
                K._write_wave(data["output"],b"\x01\x00"*24000)
                meta={"provider":"kokoro_onnx_local_cpu","voice":"bm_george","duration_seconds":1.,
                      "timing_mode":"scene_only","phonemes":[],"sample_rate":24000,"channels":1}
                return SimpleNamespace(returncode=0,stdout=K.MARKER+json.dumps(meta)+"\n",stderr="")
            with patch.object(K,"status",return_value={"configured":True}),patch.object(K,"_config",return_value=cfg),patch.object(K.subprocess,"run",side_effect=worker):
                path,meta=K.kokoro_scene("Original narration",root,2)
                self.assertTrue(path.is_file());self.assertEqual(meta["duration_seconds"],1.)
                with wave.open(str(path)) as f:self.assertEqual((f.getframerate(),f.getnchannels(),f.getsampwidth()),(24000,1,2))
            # Existing stale artifact is not returned on a worker failure.
            with patch.object(K,"status",return_value={"configured":True}),patch.object(K,"_config",return_value=cfg),patch.object(K.subprocess,"run",return_value=SimpleNamespace(returncode=1,stdout="",stderr="")):
                with self.assertRaises(K.KokoroUnavailable):K.kokoro_scene("Original narration",root,2)

if __name__=="__main__":unittest.main()

