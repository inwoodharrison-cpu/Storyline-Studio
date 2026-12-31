from pathlib import Path
from tempfile import TemporaryDirectory
import array, math, os, unittest, wave
from unittest.mock import patch
from studio import pocket_voice as p

class PocketVoiceTests(unittest.TestCase):
    def test_unapproved_voice_rejected(self):
        for name in ("other","../voice.wav","https://remote/voice",""):
            with self.assertRaises(p.PocketUnavailable):p._config(name)
    def test_platform_binary_pins(self):
        with patch("studio.pocket_voice.platform.system",return_value="Windows"), patch("studio.pocket_voice.platform.machine",return_value="AMD64"):
            path,digest,host=p._platform_binary()
            self.assertEqual(path.name,"pocket-tts.exe")
            self.assertEqual(digest,"76f7ce5a9721bcabb9301f72df861e25afc1aadf40cb205cbe123082350279e3")
            self.assertIn("Windows",host)
        with patch("studio.pocket_voice.platform.system",return_value="Linux"), patch("studio.pocket_voice.platform.machine",return_value="x86_64"):
            self.assertEqual(p._platform_binary()[1],p.BINARY_SHA256)
        with patch("studio.pocket_voice.platform.system",return_value="Windows"), patch("studio.pocket_voice.platform.machine",return_value="ARM64"):
            with self.assertRaises(p.PocketUnavailable):p._platform_binary()
    @unittest.skipUnless(p.WINDOWS_BINARY.exists(),"Windows release not present on verification host")
    def test_actual_windows_pe_pin(self):
        p._verify(p.WINDOWS_BINARY,p.WINDOWS_BINARY_SHA256,"Windows release")
        data=p.WINDOWS_BINARY.read_bytes()[:512]
        self.assertEqual(data[:2],b"MZ")
        off=int.from_bytes(data[0x3c:0x40],"little")
        self.assertEqual(data[off:off+4],b"PE\x00\x00")
        self.assertEqual(int.from_bytes(data[off+4:off+6],"little"),0x8664)
    def test_missing_binary_fails_closed(self):
        with patch.dict(os.environ,{"STUDIO_POCKET_BINARY":"/missing/pocket"}):
            self.assertFalse(p.status()["configured"])
    def test_asset_hash(self):
        with TemporaryDirectory() as root:
            f=Path(root)/"asset";f.write_bytes(b"wrong")
            with self.assertRaises(p.PocketUnavailable):p._verify(f,"0"*64,"test")
    def test_normalise_and_reject_silent_or_wrong_rate(self):
        with TemporaryDirectory() as root:
            src=Path(root)/"from.wav";dst=Path(root)/"to.wav"
            def save(rate,signal):
                with wave.open(str(src),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(signal)
            save(24000,array.array("h",[round(15000*math.sin(i*.2)) for i in range(24000)]).tobytes())
            self.assertEqual(p._normalise(src,dst),1)
            with wave.open(str(dst),"rb") as w:
                self.assertEqual((w.getnchannels(),w.getsampwidth(),w.getframerate()),(1,2,24000))
            save(24000,b"\x00"*48000)
            with self.assertRaises(p.PocketUnavailable):p._normalise(src,dst)
            save(16000,b"\x00"*48000)
            with self.assertRaises(p.PocketUnavailable):p._normalise(src,dst)
    @unittest.skipUnless(p.status()["configured"],"Pinned local Pocket TTS assets absent")
    def test_actual_local_synthesis(self):
        with TemporaryDirectory() as root:
            for i,voice in enumerate(p.VOICES):
                wav,meta=p.pocket_scene("Breakfast has been cancelled. The toaster needs a holiday.",root,i,voice)
                self.assertTrue(wav.is_file())
                self.assertEqual(meta["voice"],voice)
                self.assertEqual(meta["voice_license"],"CC0")
                self.assertEqual(meta["timing_mode"],"scene_only")
                self.assertGreater(meta["duration_seconds"],1)
                self.assertEqual(meta["provider"],p.PROVIDER)
