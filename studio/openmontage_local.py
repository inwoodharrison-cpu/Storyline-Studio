"""Opt-in subprocess boundary for an external, pinned OpenMontage checkout.

This is an original adapter, not a copy/import of AGPL code into Storyline's
runtime. It invokes only a fixed upstream pipeline validation or FFmpeg trim
entry point in a separate, credential-free Python process. No model, web
research, stock media, music, API provider, or publishing operation is exposed.

This checkout is deliberately optional and source-only. See OPENMONTAGE_LOCAL.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

STUDIO = Path(__file__).resolve().parents[1]
VENDOR = STUDIO / "vendor" / "openmontage"
UPSTREAM = "https://github.com/OpenMontageInc/OpenMontage"
PIN = "cdf36a075870201b164c1d865c00dbf7243c9ac0"
MAX_FILE_BYTES = 200 * 1024 * 1024
MAX_CLIP_SECONDS = 300


class OpenMontageUnavailable(RuntimeError):
    pass


# Fixed code for the independent child process. Its only input is JSON
# specifying an allowlisted operation, local paths, or numeric parameters.
_CHILD = r"""
import json, os, sys
sys.path.insert(0, os.getcwd())
data=json.load(sys.stdin)
if data.get("operation")=="catalog":
    from lib.pipeline_loader import list_pipelines, load_pipeline
    rows=[]
    for name in sorted(list_pipelines()):
        manifest=load_pipeline(name)
        rows.append({"name":name,"stage_count":len(manifest["stages"]),
                     "declared_approval_gates":sum(bool(s.get("human_approval_default")) for s in manifest["stages"])})
    print(json.dumps({"pipelines":rows}, separators=(",",":")))
elif data.get("operation")=="trim":
    from tools.video.video_trimmer import VideoTrimmer
    result=VideoTrimmer().execute({
        "operation":"cut",
        "input_path":data["input_path"],
        "output_path":data["output_path"],
        "start_seconds":data["start_seconds"],
        "end_seconds":data["end_seconds"],
        "codec":"libx264"
    })
    if not result.success:
        raise RuntimeError("OpenMontage local trim was unsuccessful")
    print(json.dumps({"ok":True,"cost_usd":result.cost_usd,"duration_seconds":result.duration_seconds},
                     separators=(",",":")))
else:
    raise ValueError("Operation unavailable")
"""


def _env(home: Path) -> dict[str,str]:
    # No inherited provider tokens, arbitrary Python/npm paths, or proxy env.
    # This is a local operation contract, not an OS-level network firewall.
    return {"PATH":os.defpath,"HOME":str(home),"TMPDIR":str(home),"LANG":"C.UTF-8",
            "LC_ALL":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}


def _python() -> Path:
    return VENDOR / ".venv-local" / ("Scripts/python.exe" if os.name=="nt" else "bin/python")


def status() -> dict:
    blockers=[]
    try:
        revision=(VENDOR/".git"/"HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        revision=None
    if revision!=PIN:
        blockers.append("Pinned source-only checkout unavailable or revision changed.")
    if not _python().is_file():
        blockers.append("Local validation virtual environment is not installed.")
    if (VENDOR/".env").exists():
        blockers.append("Remove external provider .env from this local-only checkout before use.")
    for item in ("LICENSE", "lib/pipeline_loader.py", "schemas/pipelines/pipeline_manifest.schema.json",
                 "tools/video/video_trimmer.py"):
        if not (VENDOR/item).is_file():
            blockers.append("Required upstream source missing: "+item)
    for executable in ("git","ffmpeg","ffprobe"):
        if not shutil.which(executable,path=os.defpath):
            blockers.append("Required local executable missing: "+executable)
    return {"available":not blockers,"upstream":UPSTREAM,"revision":revision,"license":"AGPL-3.0",
            "operations":["catalog","trim"] if not blockers else [],"blockers":blockers,
            "publishing":False,"provider_api":False}


def _run_child(payload:dict, timeout:float) -> dict:
    state=status()
    if not state["available"]:
        raise OpenMontageUnavailable("; ".join(state["blockers"]))
    with tempfile.TemporaryDirectory(prefix="studio-om-child-") as home:
        env=_env(Path(home))
        # Refuse modifications to tracked vendor source. The checkout is
        # detached at the reviewed commit and intentionally excludes media.
        git=subprocess.run(["git","-C",str(VENDOR),"diff","--quiet","HEAD","--"],
                           env=env,capture_output=True,timeout=10)
        if git.returncode:
            raise OpenMontageUnavailable("External checkout has changed; re-review the pinned source.")
        try:
            proc=subprocess.run([str(_python()),"-I","-B","-c",_CHILD],cwd=str(VENDOR),env=env,
                input=json.dumps(payload),text=True,capture_output=True,timeout=timeout)
        except (OSError,subprocess.TimeoutExpired):
            raise OpenMontageUnavailable("Local OpenMontage operation unavailable or timed out.") from None
        if proc.returncode:
            raise OpenMontageUnavailable("Local OpenMontage operation failed; no fallback provider was called.")
        try:
            obj=json.loads(proc.stdout.strip())
        except ValueError:
            raise OpenMontageUnavailable("External local operation returned invalid JSON.") from None
        if not isinstance(obj,dict):
            raise OpenMontageUnavailable("Invalid external operation response.")
        return obj


def catalog() -> dict:
    """Validate all installed upstream YAML manifests against upstream schema."""
    data=_run_child({"operation":"catalog"},30)
    if not isinstance(data.get("pipelines"),list) or not data["pipelines"]:
        raise OpenMontageUnavailable("No validated local pipeline manifests.")
    return {"source":UPSTREAM,"revision":PIN,**data}


def _owned_root(folder: str | Path) -> Path:
    try:
        p=Path(folder).resolve(strict=True)
        allowed=tuple((STUDIO/d).resolve(strict=True) for d in ("data","assets") if (STUDIO/d).is_dir())
    except OSError:
        raise ValueError("Select an existing Storyline local asset/job directory.") from None
    if not p.is_dir() or not any(p==base or base in p.parents for base in allowed):
        raise ValueError("Only explicitly reviewed Storyline data/assets directories are allowed.")
    return p


def _asset(folder:Path, name:str | Path, *, output:bool) -> Path:
    path=Path(name)
    raw=folder/path if not path.is_absolute() else path
    if output and raw.is_symlink():
        raise ValueError("Do not use a symlink as an output path.")
    path=raw.resolve()
    if folder not in path.parents or path.suffix.lower()!=".mp4":
        raise ValueError("Use a local MP4 contained in the reviewed job directory.")
    if output:
        if path.exists() or not path.parent.is_dir():
            raise ValueError("Select a fresh output MP4 in an existing job directory.")
    elif not path.is_file() or not 0<path.stat().st_size<=MAX_FILE_BYTES:
        raise ValueError("Input MP4 is unavailable, empty, or exceeds 200 MiB.")
    return path


def _probe(file: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="studio-om-probe-") as home:
        p=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(file)],
                         env=_env(Path(home)),capture_output=True,text=True,timeout=15,check=True)
    obj=json.loads(p.stdout)
    streams=obj.get("streams") or []
    videos=[s for s in streams if s.get("codec_type")=="video"]
    if len(videos)!=1:
        raise ValueError("Exactly one local video stream is required.")
    duration=float(obj["format"]["duration"])
    if not math.isfinite(duration) or not 0<duration<=MAX_CLIP_SECONDS:
        raise ValueError("Local clip duration must be between 0 and 300 seconds.")
    return {"width":videos[0]["width"],"height":videos[0]["height"],"codec":videos[0]["codec_name"],
            "duration":duration,"has_audio":any(s.get("codec_type")=="audio" for s in streams)}


def trim_reviewed_clip(folder: str | Path, input_file: str | Path, output_file: str | Path,
                       start:float,end:float, *, approved_original:bool=False) -> dict:
    """Cut a reviewed, authorized local clip; never overwrite or use a network source.

    The explicit flag refers to creator-owned/or otherwise authorized material,
    not to an assertion that an arbitrary external link or sample may be used.
    """
    if approved_original is not True:
        raise ValueError("Confirm the input is a reviewed, creator-owned or otherwise authorized local video.")
    root=_owned_root(folder)
    source=_asset(root,input_file,output=False)
    output=_asset(root,output_file,output=True)
    if any(type(q) not in (float,int) or not math.isfinite(q) for q in (start,end)):
        raise ValueError("Invalid time values.")
    old=_probe(source)
    if not 0<=start<end<=old["duration"] or end-start<0.15:
        raise ValueError("Choose a valid in/out range within this local clip.")
    with tempfile.TemporaryDirectory(prefix=".om-trim-",dir=output.parent) as tmp:
        intermediate=Path(tmp)/"trim.mp4"
        result=_run_child({"operation":"trim","input_path":str(source),"output_path":str(intermediate),
                           "start_seconds":start,"end_seconds":end},180)
        actual=_probe(intermediate)
        if result.get("ok") is not True or result.get("cost_usd")!=0.0:
            raise OpenMontageUnavailable("Unexpected local trim result or nonzero cost.")
        if (abs(actual["duration"]-(end-start))>0.15 or actual["codec"]!="h264" or
                (actual["width"],actual["height"],actual["has_audio"])!=(old["width"],old["height"],old["has_audio"])):
            raise OpenMontageUnavailable("Trim failed independent ffprobe verification.")
        # Publish the local file atomically and exclusively. Never overwrite
        # user files even if a concurrent run uses the same output name.
        os.link(intermediate,output)
    sha=hashlib.sha256()
    with output.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            sha.update(block)
    return {"path":str(output),"source":UPSTREAM,"revision":PIN,"tool":"VideoTrimmer",
            "cost_usd":0.0,"sha256":sha.hexdigest(),"input":old,"output":actual}


def main() -> None:
    p=argparse.ArgumentParser(description="Opt-in free local OpenMontage tools (not a publishing integration).")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("status")
    sub.add_parser("catalog")
    t=sub.add_parser("trim")
    t.add_argument("folder");t.add_argument("input");t.add_argument("output")
    t.add_argument("start",type=float);t.add_argument("end",type=float)
    t.add_argument("--approved-original",action="store_true")
    a=p.parse_args()
    data=status() if a.command=="status" else catalog() if a.command=="catalog" else trim_reviewed_clip(
        a.folder,a.input,a.output,a.start,a.end,approved_original=a.approved_original)
    print(json.dumps(data,indent=2))


if __name__=="__main__":
    main()
