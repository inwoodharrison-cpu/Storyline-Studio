import base64,json,os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from studio import voice
from studio.render import render_episode,RenderError
class VoiceTests(unittest.TestCase):
    def test_alignment_strict_and_real_word_intervals(self):
        t="Hello there"
        a={"characters":list(t),"character_start_times_seconds":[i*.10 for i in range(len(t))],"character_end_times_seconds":[(i+1)*.1 for i in range(len(t))]}
        x=voice.words_from_alignment(a,t);self.assertEqual([r["word"] for r in x],["Hello","there"]);self.assertAlmostEqual(x[0]["end"],.5);self.assertAlmostEqual(x[1]["start"],.6)
        with self.assertRaises(voice.VoiceError):voice.words_from_alignment(a,"Wrong words")
        a["character_end_times_seconds"][-1]=-1
        with self.assertRaises(voice.VoiceError):voice.words_from_alignment(a,t)
    def test_missing_authorisation_fails_before_render(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"STUDIO_ELEVENLABS_AUTHORIZED":"0"}):
            with self.assertRaises(RenderError):render_episode({"title":"Test","scenes":[{"title":"Test","visual":"cloud","seconds":2,"narration":"Hello","scene_type":"intro"}]},d,voice_provider="elevenlabs")
    def test_mock_provider_audio_and_cache_no_second_request(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);mp3=root/"source.mp3"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=1.5","-y",str(mp3)],check=True)
            text="Hi there";alignment={"characters":list(text),"character_start_times_seconds":[i*.1 for i in range(len(text))],"character_end_times_seconds":[(i+1)*.1 for i in range(len(text))]}
            body=json.dumps({"alignment":alignment,"audio_base64":base64.b64encode(mp3.read_bytes()).decode()}).encode()
            class Answer:
                def __enter__(self):return self
                def __exit__(self,*a):pass
                def geturl(self):return "https://api.elevenlabs.io/v1/text-to-speech/TestVoice123/with-timestamps?output_format=mp3_44100_128"
                def read(self,n):return body
            class Opener:
                count=0
                def open(self,*a,**k):self.count+=1;return Answer()
            opener=Opener()
            with patch.dict(os.environ,{"ELEVENLABS_API_KEY":"synthetic","ELEVENLABS_VOICE_ID":"TestVoice123","STUDIO_ELEVENLABS_AUTHORIZED":"1","STUDIO_VOICE_CACHE":str(root/"cache")}),patch.object(voice.urllib.request,"build_opener",return_value=opener):
                wav,timing,cached=voice.eleven_scene(text,root,0);self.assertTrue(wav.is_file());self.assertFalse(cached);self.assertEqual(len(timing),2)
                wav2,timing2,cached2=voice.eleven_scene(text,root,1);self.assertTrue(cached2);self.assertEqual(opener.count,1);self.assertEqual(timing,timing2)
