"""Resumable original-scene render; run inside Blender with --disable-autoexec.
Environment: STORYLINE_WIDTH, STORYLINE_HEIGHT, STORYLINE_SAMPLES, STORYLINE_START, STORYLINE_END.
Default full delivery: 1080×1920 / 24 fps; call FFmpeg only when all 72 frames validate.
This does not publish, award XP or touch application data.
"""
from pathlib import Path
import bpy, os, struct, json, hashlib
D=Path(__file__).resolve().parent
src=D/'merv-parking-receipt.blend'
w=int(os.getenv('STORYLINE_WIDTH','1080'));h=int(os.getenv('STORYLINE_HEIGHT','1920'))
n=int(os.getenv('STORYLINE_SAMPLES','64'));start=int(os.getenv('STORYLINE_START','1'));end=int(os.getenv('STORYLINE_END','72'))
if not (1<=start<=end<=72):raise ValueError('frame range 1–72')
out=D/f'motion-frames-{w}x{h}-{n}s';out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src));s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=n;s.cycles.use_denoising=False
s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
s.render.threads_mode='FIXED';s.render.threads=min(6,os.cpu_count() or 2)
s.render.image_settings.file_format='PNG';s.render.use_file_extension=True
signature={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'width':w,'height':h,'samples':n,'fps':s.render.fps}
manifest=out/'render-manifest.json'
if manifest.is_file():
    if json.loads(manifest.read_text())!=signature:raise ValueError('Checkpoint source/render settings changed; choose a new output folder')
else:manifest.write_text(json.dumps(signature,indent=2))
def valid(p):
    if not p.is_file() or p.stat().st_size < 200:return False
    with p.open('rb') as f:head=f.read(24)
    return len(head)==24 and head[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',head[16:24])==(w,h)
# Native camera cuts are loaded from timeline markers. Render every source
# frame once. Temporary name and atomic replacement preserve completed frames.
for f in range(start,end+1):
    p=out/f'frame-{f:04}.png'
    if valid(p):print('CHECKPOINT_REUSED',f,flush=True);continue
    temp=out/f'.frame-{f:04}.tmp.png';s.frame_set(f);s.render.filepath=str(temp)
    bpy.ops.render.render(write_still=True)
    if not valid(temp):raise RuntimeError(f'Invalid frame {f}')
    os.replace(temp,p);print('CHECKPOINT_RENDERED',f,flush=True)
print('CHECKPOINT_COUNT',sum(valid(out/f'frame-{f:04}.png') for f in range(1,73)),flush=True)
