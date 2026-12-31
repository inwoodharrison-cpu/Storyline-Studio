"""Bounded native frame rendering; 8 independently rendered positions per second.
Atomic commits, exact scene hash and settings; no render claims on interrupted frames.
"""
import bpy,os,json,struct,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
src=D/'toaster-ticket.blend';bpy.ops.wm.open_mainfile(filepath=str(src));s=bpy.context.scene
W=int(os.getenv('BENCH_WIDTH','216'));H=W*16//9
samples=int(os.getenv('BENCH_SAMPLES','8'));step=int(os.getenv('BENCH_STEP','3'))
if W*16!=H*9 or 24%step:raise ValueError('exact portrait and integer frame cadence required')
s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.cycles.samples=samples
frames=D/f'frames-{W}x{H}-{samples}s-{step}step';frames.mkdir(exist_ok=True)
recipe={'scene_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'width':W,'height':H,'samples':samples,'native_fps':24,'frame_step':step,'source_frames':list(range(1,182,step))}
p=frames/'recipe.json'
if p.is_file() and json.loads(p.read_text())!=recipe:raise ValueError('checkpoint mismatch')
p.write_text(json.dumps(recipe,indent=2))
def valid(p):
    try:
      with p.open('rb') as fh:h=fh.read(24);fh.seek(-12,2);e=fh.read(12)
      return h[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',h[16:24])==(W,H) and e==b'\0\0\0\0IEND\xaeB\x60\x82'
    except (OSError,struct.error):return False
selected=os.getenv('BENCH_ONLY','')
only=set(map(int,selected.split(','))) if selected else None
for index,f in enumerate(recipe['source_frames']):
    if only is not None and f not in only:continue
    p=frames/f'frame-{index:04}.png'
    if valid(p):print('RESUMED',f,flush=True);continue
    temp=frames/f'.frame-{index:04}.png';s.frame_set(f);s.render.filepath=str(temp);bpy.ops.render.render(write_still=True)
    if not valid(temp):raise RuntimeError(f'invalid native frame {f}')
    os.replace(temp,p);print('COMMITTED',f,flush=True)
print('BENCHMARK_COMMITTED_COUNT',sum(valid(frames/f'frame-{i:04}.png') for i in range(len(recipe['source_frames']))),flush=True)
