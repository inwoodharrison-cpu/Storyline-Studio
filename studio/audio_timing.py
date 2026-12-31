"""Offline narration pause and music-beat analysis (optional librosa dependency).

No fetching, fingerprinting, generation, transcription, or destructive edits.
Source kind is explicitly selected; rhythmic speech is never identified as music.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

SR = 22050
HOP = 256
FRAME = 1024
MAX_SECONDS = 180
MAX_SNAP = .25


def _seconds(value):
    return round(float(value), 4)


def _validate_cuts(cuts, duration):
    result = []
    for cut in cuts:
        if isinstance(cut, bool) or not isinstance(cut, (int, float)) or not math.isfinite(cut):
            raise ValueError("Cut times must be finite seconds")
        if not 0 < cut < duration:
            raise ValueError("Cut times must be inside audio duration")
        result.append(float(cut))
    if result != sorted(set(result)):
        raise ValueError("Cut times must be strictly increasing")
    return result


def propose_cuts(cuts, *, duration, pauses=(), beats=(), kind, snap_window=MAX_SNAP):
    """Return advisory cut timing. Adjacent cuts or episode edges cannot be crossed."""
    if kind not in ("narration", "music"):
        raise ValueError("Select narration or music")
    if not 0 <= snap_window <= MAX_SNAP:
        raise ValueError("Snap window must be 0–0.25 seconds")
    cuts = _validate_cuts(cuts, duration)
    suggestions = []
    for i, cut in enumerate(cuts):
        lo = cuts[i-1] if i else 0.
        hi = cuts[i+1] if i+1 < len(cuts) else duration
        candidates = []
        if kind == "narration":
            for start, end in pauses:
                # Prefer an interior point with room either side of the edit.
                start, end = start + .04, end - .04
                if start <= end:
                    candidates.append(min(max(cut, start), end))
        else:
            candidates = list(beats)
        eligible = [p for p in candidates if lo < p < hi and abs(p-cut)<=snap_window+1e-9]
        candidate = min(eligible, key=lambda t: (abs(t-cut), t), default=None)
        suggestions.append({
            "original_seconds": _seconds(cut),
            "suggested_seconds": None if candidate is None else _seconds(candidate),
            "delta_seconds": None if candidate is None else _seconds(candidate-cut),
            "reason": ("No eligible nearby pause" if kind == "narration" else "No reliable nearby beat") if candidate is None
                      else ("Low-energy interval; check speech alignment" if kind=="narration" else "Nearest tracked beat"),
        })
    # A single beat can be suggested for two closely spaced cuts, or independent
    # snaps may cross. Suppress conflicting suggestions instead of rewriting.
    for i in range(len(suggestions)-1):
        a,b = suggestions[i:i+2]
        at = a["suggested_seconds"] if a["suggested_seconds"] is not None else a["original_seconds"]
        bt = b["suggested_seconds"] if b["suggested_seconds"] is not None else b["original_seconds"]
        if at >= bt:
            for row in (a,b):
                if row["suggested_seconds"] is not None:
                    row.update(suggested_seconds=None, delta_seconds=None, reason="Conflicting neighbouring cut; keep original")
    return suggestions


def _intervals(mask, times, duration, minimum=.12):
    import numpy as np
    edges = np.diff(np.r_[False, mask, False].astype(int))
    starts, ends = np.flatnonzero(edges==1), np.flatnonzero(edges==-1)
    step = HOP/SR
    return [(_seconds(max(0, times[a]-step/2)), _seconds(min(duration, times[b-1]+step/2)))
            for a,b in zip(starts,ends) if (b-a)*step >= minimum]


def analyze_samples(samples, sample_rate, *, kind, cuts=()):
    import librosa
    import numpy as np
    if kind not in ("narration","music"):
        raise ValueError("Select narration or music")
    y = np.asarray(samples, dtype=np.float32)
    if y.ndim != 1 or not y.size or not np.isfinite(y).all():
        raise ValueError("Expected non-empty finite mono audio")
    if not isinstance(sample_rate,int) or isinstance(sample_rate,bool) or not 8000<=sample_rate<=192000:
        raise ValueError("Unsupported sample rate")
    duration = len(y)/sample_rate
    if not .25<=duration<=MAX_SECONDS:
        raise ValueError("Audio duration must be 0.25–180 seconds")
    cuts = _validate_cuts(cuts,duration)
    y = librosa.resample(y,orig_sr=sample_rate,target_sr=SR) if sample_rate!=SR else y
    rms = librosa.feature.rms(y=y,frame_length=FRAME,hop_length=HOP)[0]
    peak = float(np.max(np.abs(y)))
    times = librosa.frames_to_time(np.arange(len(rms)),sr=SR,hop_length=HOP)
    rms_top = float(np.percentile(rms,95))
    threshold = max(.001, rms_top*10**(-30/20))
    silent = peak<.001 or float(np.max(rms))<.0005
    pauses = [] if silent else _intervals(rms<threshold,times,duration)
    onset_times, beat_times, tempo = [], [], None
    rhythm_state = "not_applicable" if kind=="narration" else "uncertain"
    rhythm_diagnostics = {}
    if not silent:
        onset_env = librosa.onset.onset_strength(y=y,sr=SR,hop_length=HOP)
        onset_frames = librosa.onset.onset_detect(onset_envelope=onset_env,sr=SR,hop_length=HOP)
        onset_times = librosa.frames_to_time(onset_frames, sr=SR, hop_length=HOP).tolist()
        if kind=="music" and duration>=5 and len(onset_times)>=6:
            estimate, frames = librosa.beat.beat_track(onset_envelope=onset_env,sr=SR,hop_length=HOP,trim=True)
            tracked = librosa.frames_to_time(frames,sr=SR,hop_length=HOP)
            if len(tracked)>=5:
                intervals = np.diff(tracked)
                typical = float(np.median(intervals))
                interval_cv = float(np.std(intervals)/max(typical,1e-8))
                onsets = np.array(onset_times)
                matched = float(np.mean([np.min(np.abs(onsets-b))<=.09 for b in tracked]))
                bpm = float(np.asarray(estimate).reshape(-1)[0])
                coverage = float((tracked[-1]-tracked[0])/duration)
                rhythm_diagnostics = {"tracked_candidates": len(tracked), "interval_cv": _seconds(interval_cv), "near_onset_fraction": _seconds(matched), "coverage": _seconds(coverage)}
                # Conservative consistency screening, not proof of musical meter.
                if 40<=bpm<=240 and interval_cv<=.12 and matched>=.60 and coverage>=.50:
                    tempo = round(bpm,2)
                    beat_times = tracked.tolist()
                    rhythm_state = "consistent_candidate"
    if silent:
        rhythm_state = "silent"
    report = {
        "version":"storyline-audio-timing-v1", "analyzer":"librosa "+librosa.__version__,
        "source_kind":kind, "duration_seconds":_seconds(duration),
        "analysis_state":"silent_or_below_signal_floor" if silent else "analyzed",
        "peak_dbfs":round(20*math.log10(max(peak,1e-12)),2),
        "pause_threshold_dbfs":round(20*math.log10(threshold),2),
        "low_energy_intervals_seconds":[list(p) for p in pauses],
        "onset_seconds":[_seconds(t) for t in onset_times],
        "rhythm_state":rhythm_state, "tempo_bpm":tempo,
        "beat_seconds":[_seconds(t) for t in beat_times], "rhythm_diagnostics":rhythm_diagnostics,
        "cut_suggestions":propose_cuts(cuts,duration=duration,pauses=pauses,
                                       beats=beat_times,kind=kind) if not silent else propose_cuts(cuts,duration=duration,kind=kind),
        "edits_applied":False,
        "limitations":["Low energy is not guaranteed speech silence; this does not identify words or phonemes.",
                       "Use a separate narrator or music stem, not a mixed master, for source-specific timing.",
                       "Beat candidates screen for timing consistency; no prediction of viewer engagement.",
                       "Review suggestions against the storyboard and word alignment; no cuts or captions are changed."],
    }
    return report


def analyze_file(path, *, kind, cuts=()):
    import soundfile as sf
    import numpy as np
    path = Path(path)
    if not path.is_file() or path.suffix.lower() not in (".wav",".flac",".ogg",".mp3",".aiff",".aif"):
        raise ValueError("Provide an existing authorized local WAV/FLAC/OGG/MP3/AIFF file")
    with sf.SoundFile(path) as f:
        if not 0 < len(f)/f.samplerate <= MAX_SECONDS or f.channels>8:
            raise ValueError("File exceeds duration or channel limit")
        rate = f.samplerate
        samples = f.read(dtype="float32",always_2d=True)
    # Analyze original channel energy via downmix; do not alter the source.
    y = np.mean(samples,axis=1)
    result = analyze_samples(y,rate,kind=kind,cuts=cuts)
    with path.open("rb") as f:
        result["source_sha256"] = hashlib.file_digest(f,"sha256").hexdigest()
    result["source_name"] = path.name
    return result


def analyze_render(directory):
    """Optional post-render report. Never edits metadata, captions or video."""
    directory=Path(directory)
    meta=json.loads((directory/"metadata.json").read_text())
    if meta.get("music") is not False:
        raise ValueError("Render must be confirmed narration-only; analyze separate stems instead")
    cuts=[scene["start_seconds"] for scene in meta["scenes"][1:]]
    wav=directory/"episode.wav"
    if wav.is_file():
        return analyze_file(wav,kind="narration",cuts=cuts)
    video=directory/"episode.mp4"
    if not video.is_file():
        raise ValueError("Render directory has no episode audio or video")
    with tempfile.TemporaryDirectory(prefix="storyline-audio-") as temp:
        extracted=Path(temp)/"narration.wav"
        subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(video.resolve()),"-vn","-t","181","-ac","1","-ar",str(SR),"-c:a","pcm_s16le",str(extracted)],check=True,timeout=120)
        result=analyze_file(extracted,kind="narration",cuts=cuts)
    result["source_name"]=video.name+" (decoded narration track)"
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--audio",type=Path)
    group.add_argument("--render-dir",type=Path)
    parser.add_argument("--kind",choices=["narration","music"])
    parser.add_argument("--cut",action="append",type=float,default=[])
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.audio and not args.kind:
        parser.error("--audio requires explicit --kind")
    if args.render_dir and (args.kind or args.cut):
        parser.error("--render-dir derives narration mode/cut times from render metadata")
    if args.out.exists():
        parser.error("Output already exists; choose a new report path")
    result=analyze_render(args.render_dir) if args.render_dir else analyze_file(args.audio,kind=args.kind,cuts=args.cut)
    with args.out.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print(f"Saved {args.out} ({result['rhythm_state']}; no edits applied)")


if __name__=="__main__":
    main()
