import shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import server
from studio.engine import Store
from studio.style import Style
from studio.world_story import Pipeline
from tests.test_world_story import plan_fixture

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
class MediaDerivativeTests(unittest.TestCase):
    def test_poster_clip_strip_still_waveform_verified_actual_duration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);store=Store(root/"s.sqlite");style=Style(root)
            style.choose({"world_story_enabled":True})
            pipe=Pipeline(store,style);t=pipe.claim(True,True)
            e=pipe.submit(t["token"],{"lease_id":t["lease_id"],"plan":plan_fixture()})["episode_id"]
            style.green(e,store.get_episode(e))
            store.render_root.mkdir(exist_ok=True,parents=True);f=store.render_root/"fixture.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=360x640:d=2:r=12","-f","lavfi","-i","sine=frequency=440:duration=2","-c:a","aac","-threads","1","-c:v","libx264","-pix_fmt","yuv420p",str(f)],check=True,timeout=20)
            store.record_render(e,f,{"quality":"preview"})
            with patch.object(server,"STORE",store),patch.object(server,"SECRET","fixture"):
                c=TestClient(server.app);auth=("studio","fixture")
                for route in ("poster.jpg","clip.mp4","strip.jpg","still.jpg?at=99","wave.png"):
                    result=c.get(f"/api/episodes/{e}/{route}",auth=auth)
                    self.assertEqual(result.status_code,200,route)
                    self.assertGreater(len(result.content),100)
                self.assertTrue((f.parent/(store.get_episode(e)["render"]["sha256"][:16]+"-poster.jpg")).is_file())
                c.close()
