"""Prepare, render, and assemble a restartable original Barry pilot.

The local renderer produces real 24fps source frames. Work can be resumed in
small batches after an interrupted process. No provider or posting calls.
Usage:
  python -m studio.pilot_checkpoint prepare STORYBOARD OUTPUT --width 540
  python -m studio.pilot_checkpoint step OUTPUT --count 24
  python -m studio.pilot_checkpoint assemble OUTPUT
"""
from pathlib import Path
import argparse,json,math,os,subprocess,sys,hashlib,wave,shutil
from studio.render import normalise_storyboard,RATE,_captions,_wav_samples,_wav_write
from studio.kokoro_voice import kokoro_scene
FPS=24
def prepare(path,out,width):
 out.mkdir(parents=True,exist_ok=True);data=normalise_storyboard(json.loads(path.read_text()));pieces=[];offset=0
 for i,r in enumerate(data["scenes"]):
  wav,m=kokoro_scene(r["narration"],out,i);pcm=_wav_samples(wav);speech=len(pcm)/(RATE*2)
  # Give every punchline a deliberate pause rather than empty stage holds.
  r["frames"]=max(24,math.ceil((speech+(.45 if i==len(data["scenes"])-1 else .27))*FPS))
  r["speech_seconds"]=speech;r["actual_seconds"]=r["frames"]/FPS;r["start_seconds"]=offset;offset+=r["actual_seconds"]
  pad=max(0,round(r["actual_seconds"]*RATE)*2-len(pcm));pieces.append(pcm+b"\0"*pad)
 h=width*16//9
 job={"width":width,"height":h,"threads":4,"scenes":data["scenes"],"resume":True,"frames_dir":str((out/"frames").resolve()),"total":sum(r["frames"] for r in data["scenes"]),"fps":FPS}
 source=Path(__file__).with_name("blender_scene.py")
 job["renderer_hash"]=hashlib.sha256(source.read_bytes()).hexdigest()
 (out/"job.json").write_text(json.dumps(job,indent=2))
 (out/"frames").mkdir(exist_ok=True)
 _wav_write(out/"episode.wav",b"".join(pieces));_captions(out/"captions.ass",data["scenes"],width,h)
 print(json.dumps({"frames":job["total"],"duration_seconds":offset,"scenes":[{"location":r["location"],"frames":r["frames"]} for r in data["scenes"]]}),flush=True)
def step(out,count):
 job=json.loads((out/"job.json").read_text());source=Path(__file__).with_name("blender_scene.py")
 if hashlib.sha256(source.read_bytes()).hexdigest()!=job["renderer_hash"]:raise RuntimeError("Scene renderer changed; use a new checkpoint folder.")
 frames=Path(job["frames_dir"]);remaining=[i for i in range(job["total"]) if not (frames/f"frame_{i:06d}.png").is_file()]
 if not remaining:print("COMPLETE",job["total"]);return
 selected=remaining[:count];j=dict(job,frame_start=selected[0],frame_end=selected[-1]+1,frame_indices=selected)
 temp=out/"step.json";temp.write_text(json.dumps(j))
 subprocess.run(["blender","-b","-t","4","-P",str(source),"--",str(temp)],check=True,timeout=175)
 print("CHECKPOINT",len(list(frames.glob("frame_*.png"))),"/",job["total"],flush=True)
def assemble(out):
 job=json.loads((out/"job.json").read_text());frames=Path(job["frames_dir"]);files=sorted(frames.glob("frame_*.png"))
 if len(files)!=job["total"]:raise RuntimeError(f"Incomplete render: {len(files)}/{job['total']}")
 hashes={hashlib.sha256(x.read_bytes()).hexdigest() for x in files}
 if len(hashes)<len(files)*.95:raise RuntimeError("Unexpected repeated frames")
 # Use true source frames and light temporal denoising, no interpolated frames.
 subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-y","-threads","3","-framerate","24",
  "-i",str(frames/"frame_%06d.png"),"-i",str(out/"episode.wav"),"-vf","hqdn3d=1.2:1.0:2.0:1.5,subtitles=captions.ass",
  "-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",
  str(out/"episode.mp4")],cwd=out,check=True,timeout=240)
 print("ASSEMBLED",out/"episode.mp4",len(hashes),"unique source frames",flush=True)
def main():
 a=argparse.ArgumentParser();sub=a.add_subparsers(dest="cmd",required=True)
 p=sub.add_parser("prepare");p.add_argument("storyboard",type=Path);p.add_argument("output",type=Path);p.add_argument("--width",type=int,default=540)
 p=sub.add_parser("step");p.add_argument("output",type=Path);p.add_argument("--count",type=int,default=24)
 p=sub.add_parser("assemble");p.add_argument("output",type=Path)
 x=a.parse_args()
 if x.cmd=="prepare":prepare(x.storyboard.resolve(),x.output.resolve(),x.width)
 elif x.cmd=="step":step(x.output.resolve(),x.count)
 else:assemble(x.output.resolve())
if __name__=="__main__":main()
