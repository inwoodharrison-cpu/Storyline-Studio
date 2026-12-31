"""Assemble only verified native frames; never register the result for publishing."""
from pathlib import Path
import argparse, hashlib, json, subprocess
p=argparse.ArgumentParser()
p.add_argument('--frames',type=Path,default=Path(__file__).parent/'frames-216x384-8s-1step')
p.add_argument('--width',type=int,default=432)
p.add_argument('--output',type=Path,default=Path(__file__).parent/'Storyline-Toaster-Ticket-Preview.mp4')
a=p.parse_args();root=Path(__file__).resolve().parent
frames=a.frames.resolve();recipe=json.loads((frames/'recipe.json').read_text())
assert recipe['scene_sha256']==hashlib.sha256((root/'toaster-ticket.blend').read_bytes()).hexdigest()
if recipe['frame_step']!=1 or recipe['source_frames']!=list(range(1,182)):raise SystemExit('The motion benchmark requires all 181 native frames')
for i in range(181):
 f=frames/f'frame-{i:04}.png'
 if not f.is_file() or f.stat().st_size<100:raise SystemExit(f'Frame {i+1} missing')
if a.width%18:raise SystemExit('Output width must be divisible by 18')
out=a.output.resolve()
vf=f'hqdn3d=10:7:10:7,nlmeans=s=8:p=5:r=9,tpad=stop_mode=clone:stop_duration=0.083333,scale={a.width}:{a.width*16//9}:flags=lanczos,ass=captions.ass'
subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-i',str(frames/'frame-%04d.png'),'-i',str(root/'edited-narration-foley.wav'),'-vf',vf,'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(out)],cwd=root,check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames','-of','json',str(out)]))
receipt={'source_recipe':recipe,'native_samples':181,'terminal_hold_frames':2,'encoding':probe,'render_quality':'motion preview; not approved or publication-ready','postprocess':'FFmpeg spatial/temporal noise reduction, scaling, clause-timed captions; no motion interpolation','file_sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
(root/'benchmark-verification.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({k:receipt[k] for k in ['native_samples','terminal_hold_frames','encoding','render_quality']}))
