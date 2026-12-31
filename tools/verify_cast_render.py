"""Clean, native Cycles still for art-direction inspection; not a finished reel."""
import sys,os
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"studio"))
from poly_scene import setup,pose_frame
from poly_timing import derive_scene_performance
spec={"location":"portrait","scene_type":"reaction","action":"react","character":"arthur-v1","props":[],"frames":24,"seconds":1.}
spec["performance"]=derive_scene_performance(spec,b"",fps=24)
os.environ["STORYLINE_RENDER_ENGINE"]="CYCLES"
os.environ["STORYLINE_RENDER_SAMPLES"]="96"
shot=setup(spec,540,960,4,fps=24,graphics="1");pose_frame(shot,12)
shot["scene"].render.filepath=sys.argv[sys.argv.index("--")+1]
bpy.ops.render.render(write_still=True)
