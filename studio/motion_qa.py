"""Project-local, offline motion QA for original or authorized *local* video.

This is a manual production/review gate, not a publisher or autonomous
creative approval: factual measurements cannot certify design quality.
Upstream tools are vendored at exact public revisions. No URL inputs or
remote capture, downloading, paid services, music reconstruction or copying
of third-party website assets take place in this workflow.
"""
from __future__ import annotations
import argparse
from fractions import Fraction
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor" / "motion-tools"
CINETIC = VENDOR / "cinetic" / "skills" / "cinetic-studio" / "scripts" / "review.py"
MOTIONMAXXING = VENDOR / "motionmaxxing" / "scripts" / "look.py"
REANIMATE = VENDOR / "reanimate" / "skills" / "reanimate" / "scripts"
MAX_SECONDS = 180
SHARED_COMPARE_MAX_FRAMES = 600
SOURCE_COMMITS = {
    "cinetic": "07e41b240ad41e3831732b2257e491882b6c4ef3",
    "reanimate": "3f7a55a2986a84ca2173e86ee9127eefe31d046d",
    "motionmaxxing": "8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c",
}

def local_media(value: str | Path) -> Path:
    text = str(value)
    if "://" in text: raise ValueError("Only local original or authorized files are accepted.")
    p = Path(text).expanduser().resolve()
    if not p.is_file() or p.suffix.lower() not in {".mp4", ".mov", ".webm", ".mkv", ".gif"}:
        raise ValueError("Choose a local supported video file.")
    if p.stat().st_size > 1_000_000_000: raise ValueError("Video exceeds the local review limit (1 GB).")
    return p

def run_capture(cmd, *, timeout=360) -> subprocess.CompletedProcess:
    return subprocess.run([str(x) for x in cmd], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=timeout,
                          encoding="utf-8", errors="replace")

def video_info(path: Path) -> dict:
    proc = run_capture(["ffprobe","-v","error","-show_streams","-show_format","-of","json",path], timeout=30)
    if proc.returncode: raise ValueError("FFprobe could not decode the media header.")
    raw=json.loads(proc.stdout)
    v=next((s for s in raw["streams"] if s["codec_type"]=="video"),None)
    if not v: raise ValueError("No video stream found.")
    duration=float(v.get("duration") or raw.get("format",{}).get("duration") or 0)
    if not 0<duration<=MAX_SECONDS: raise ValueError(f"Expected a finite local video of at most {MAX_SECONDS}s.")
    w,h=int(v["width"]),int(v["height"])
    if not (1<=w<=4096 and 1<=h<=4096): raise ValueError("Video dimensions exceed review limits.")
    fps=float(Fraction(v.get("avg_frame_rate","0/1")))
    if not 1<=fps<=120: raise ValueError("Unrecognized video frame rate.")
    return {"width":w,"height":h,"fps":fps,"duration":duration,
            "codec":v.get("codec_name"),"pixel_format":v.get("pix_fmt"),
            "audio":any(s["codec_type"]=="audio" for s in raw["streams"])}

def record_tool(name, command, folder, required_report=None, accept=(0,)):
    """Keep raw command results and failure evidence, never synthesize missing reports."""
    folder.mkdir(parents=True, exist_ok=True)
    try:
        p=run_capture(command)
        (folder/f"{name}.stdout.log").write_text(p.stdout, encoding="utf8")
        (folder/f"{name}.stderr.log").write_text(p.stderr, encoding="utf8")
        report=None
        if required_report is not None and required_report.is_file():
            report=json.loads(required_report.read_text(encoding="utf8"))
        return {"status":"pass" if p.returncode in accept and (required_report is None or report is not None) else "fail",
                "exit_code":p.returncode,"report":str(required_report.relative_to(folder)) if report is not None else None},report
    except (FileNotFoundError,subprocess.TimeoutExpired,ValueError,OSError) as exc:
        return {"status":"error","reason":str(exc)},None

def file_hash(p):
    sha=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):sha.update(chunk)
    return sha.hexdigest()

def audit(input_path,out_dir,*,authorized=False,expect_seconds=None,expect_fps=None,
          expect_size=None,silent=False,reference=None,compare_fps=12,
          compare_width=360,pixel_threshold=.05,motion_threshold=.08):
    if authorized is not True: raise ValueError("Confirm this is original or authorized local footage with --authorized.")
    video=local_media(input_path); info=video_info(video)
    reference_path=local_media(reference) if reference else None
    reference_info=video_info(reference_path) if reference_path else None
    if reference_path:
        if not 1<=compare_fps<=60 or not 64<=compare_width<=720:
            raise ValueError("Use comparison fps 1..60 and width 64..720.")
        if max(info["duration"],reference_info["duration"])*compare_fps>SHARED_COMPARE_MAX_FRAMES:
            raise ValueError(f"Comparison exceeds {SHARED_COMPARE_MAX_FRAMES} frames; export a shorter authorized excerpt.")
        if not (0<=pixel_threshold<=1 and 0<=motion_threshold<=1):
            raise ValueError("Invalid comparison threshold.")
    out=Path(out_dir).expanduser().resolve()
    if out.exists():raise ValueError("Choose a new output directory; prior evidence will not be overwritten.")
    out.mkdir(parents=True)
    result={"input":{"name":video.name,"sha256":file_hash(video),**info},
            "scope":"Technical motion and decode review only. Human creative review remains mandatory.",
            "provenance":SOURCE_COMMITS,"checks":{},"warnings":[]}
    metadata_checks=[]
    if expect_seconds is not None:metadata_checks.append(abs(info["duration"]-expect_seconds)<=max(.15,1/info["fps"]))
    if expect_fps is not None:metadata_checks.append(abs(info["fps"]-expect_fps)<=.02)
    if expect_size is not None:metadata_checks.append((info["width"],info["height"])==tuple(expect_size))
    if not silent:metadata_checks.append(info["audio"])
    if silent and info["audio"]:result["warnings"].append("Silent mode requested but source includes audio; not assessed by Cinetic.")
    result["checks"]["declared_delivery"]={"status":"pass" if all(metadata_checks) else "fail",
       "expected_seconds":expect_seconds,"expected_fps":expect_fps,"expected_size":expect_size,
       "audio_required":not silent}
    cin=out/"cinetic"
    cin_cmd=[sys.executable,CINETIC,video,"--out",cin,"--strict-cadence","--auto"]
    if silent or not info["audio"]:cin_cmd.append("--silent")
    if expect_seconds is not None:cin_cmd.extend(["--seconds",expect_seconds])
    if expect_fps is not None:cin_cmd.extend(["--fps",expect_fps])
    if expect_size is not None:cin_cmd.extend(["--size",f"{expect_size[0]}x{expect_size[1]}"])
    r,report=record_tool("cinetic",cin_cmd,cin,cin/"report.json")
    if report is not None:r["reported_errors"]=report.get("errors",[])
    result["checks"]["cinetic_render"]=r
    look=out/"motionmaxxing"
    look_cmd=[sys.executable,MOTIONMAXXING,video,"--out",look,"--strict"]
    if expect_seconds is not None:look_cmd.extend(["--expect",expect_seconds])
    if not silent:look_cmd.append("--expect-audio")
    r,gates=record_tool("motionmaxxing",look_cmd,look,look/"gates.json")
    if gates is not None:r["gates"]=gates
    result["checks"]["motionmaxxing_look"]=r
    result["checks"]["reanimate_compare"]={"status":"not_requested","reason":"Only compare two original revisions or authorized motion references; no claim of matching a third-party asset."}
    if reference_path is not None:
        cmp=out/"reanimate";cmp.mkdir()
        node=shutil.which("node")
        if not node or not (REANIMATE/"node_modules"/"pixelmatch").is_dir():
            result["checks"]["reanimate_compare"]={"status":"unavailable","reason":"Install project-local pinned Node dependencies; see MOTION_TOOLS.md"}
        else:
            paths=[]
            for label,path in [("reference",reference_path),("candidate",video)]:
                d=cmp/label;paths.append(d)
                r,meta=record_tool(label,[node,"--experimental-strip-types",REANIMATE/"frames.ts","--in",path,"--out",d,
                            "--fps",compare_fps,"--width",compare_width],d,d/"frames.json")
                result["checks"][f"reanimate_{label}_frames"]=r
            if all(result["checks"][f"reanimate_{x}_frames"]["status"]=="pass" for x in ("reference","candidate")):
                dest=cmp/"comparison"
                # No automatic offset or fuzzy alignment; delays are measured and not hidden.
                r,report=record_tool("compare",[node,"--experimental-strip-types",REANIMATE/"compare.ts","--ref",paths[0],
                    "--clone",paths[1],"--out",dest,"--offset",0,"--fps",compare_fps,
                    "--threshold",pixel_threshold,"--motion-threshold",motion_threshold],dest,dest/"report.json")
                if report is not None:
                    ref_count=json.loads((paths[0]/"frames.json").read_text())["count"]
                    candidate_count=json.loads((paths[1]/"frames.json").read_text())["count"]
                    # Upstream compare reports PASS even when extra candidate frames
                    # are unpaired, so enforce equal counts and full comparison ourselves.
                    full=ref_count==candidate_count==report["frames"]==report["compared"]
                    same_size=info["width"]==reference_info["width"] and info["height"]==reference_info["height"]
                    same_fps=abs(info["fps"]-reference_info["fps"])<=.02
                    same_setup=not report.get("setupWarnings") and same_size and same_fps
                    passed=bool(report["pass"]["pixels"] and report["pass"]["timing"] and full and same_setup)
                    r.update({"status":"pass" if r["status"]=="pass" and passed else "fail",
                        "mean_mismatch":report["meanMismatch"],"motion_error":report["motion"]["timingError"],
                        "frames_compared":report["compared"],"reference_frames":ref_count,"candidate_frames":candidate_count,
                        "full_coverage":full,"same_source_size_fps":same_setup,
                        "upstream_pass":report["pass"]})
                result["checks"]["reanimate_compare"]=r
            else:result["checks"]["reanimate_compare"]={"status":"error","reason":"Frame extraction failed; inspect logs."}
        result["reference"]={"name":reference_path.name,"sha256":file_hash(reference_path),**reference_info}
    result["technical_checks_passed"]=all(v.get("status") in {"pass","not_requested"} for v in result["checks"].values())
    result["creative_review_required"]=True
    result["publish_approved"]=False
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input");parser.add_argument("--out",required=True)
    parser.add_argument("--authorized",action="store_true",help="Only original or authorized local material")
    parser.add_argument("--seconds",type=float);parser.add_argument("--fps",type=float)
    parser.add_argument("--size",help="Expected width x height e.g. 1080x1920")
    parser.add_argument("--silent",action="store_true",help="Visual proof intentionally contains no required speech/audio")
    parser.add_argument("--reference",help="Optional matching original/authorized local prior revision")
    parser.add_argument("--compare-fps",type=int,default=12);parser.add_argument("--compare-width",type=int,default=360)
    parser.add_argument("--mismatch-threshold",type=float,default=.05)
    parser.add_argument("--motion-threshold",type=float,default=.08)
    a=parser.parse_args()
    try:
        size=tuple(int(x) for x in a.size.lower().split("x")) if a.size else None
        if size is not None and (len(size)!=2 or min(size)<1):raise ValueError("Expected size must be WIDTHxHEIGHT.")
        result=audit(a.input,a.out,authorized=a.authorized,expect_seconds=a.seconds,expect_fps=a.fps,
                expect_size=size,silent=a.silent,reference=a.reference,compare_fps=a.compare_fps,
                compare_width=a.compare_width,pixel_threshold=a.mismatch_threshold,motion_threshold=a.motion_threshold)
    except (ValueError,OSError,subprocess.TimeoutExpired) as exc:
        print(f"Motion QA could not run: {exc}",file=sys.stderr);return 2
    print(json.dumps(result,indent=2))
    return 0 if result["technical_checks_passed"] else 1
if __name__=="__main__":raise SystemExit(main())
