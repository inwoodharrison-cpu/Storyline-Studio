"""Optional phoneme-aware jaw animation using the free Rhubarb Lip Sync CLI.

The cast rigs have a jaw bone only, so Rhubarb's mouth shapes become jaw
openings. Without Rhubarb the renderer keeps its audio-amplitude jaw.
"""
import json, os, shutil, subprocess
from pathlib import Path

# Rhubarb shapes: A closed (P/B/M), B slightly open, C open, D wide open,
# E rounded, F puckered, G teeth on lip (F/V), H tongue up (L), X rest.
OPENING = {"A": 0.0, "B": 0.22, "C": 0.58, "D": 1.0, "E": 0.45, "F": 0.26, "G": 0.14, "H": 0.42, "X": 0.0}


def executable():
    configured = os.getenv("STORYLINE_RHUBARB", "")
    if configured and Path(configured).is_file():
        return configured
    return shutil.which("rhubarb")


def mouth_cues(wav, dialog, work, index):
    """Return [(start, end, shape)] for one narration file, or [] if unavailable."""
    tool = executable()
    if not tool or not dialog:
        return []
    text = Path(work) / f"dialog_{index:02d}.txt"
    out = Path(work) / f"mouth_{index:02d}.json"
    text.write_text(dialog, encoding="utf8")
    try:
        subprocess.run([tool, "-f", "json", "-d", str(text), "-o", str(out), str(wav)],
                       check=True, capture_output=True, timeout=300)
        rows = json.loads(out.read_text(encoding="utf8"))["mouthCues"]
        return [(float(r["start"]), float(r["end"]), str(r["value"])) for r in rows if r["value"] in OPENING]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return []


def jaw_track(cues, frames, fps):
    """Sample cues at frame centres and soften transitions; closures stay closed."""
    raw, closed = [], []
    for i in range(frames):
        t = (i + 0.5) / fps
        shape = next((v for a, b, v in cues if a <= t < b), "X")
        raw.append(OPENING[shape])
        closed.append(shape in ("A", "X"))
    out = []
    for i, value in enumerate(raw):
        if closed[i]:
            out.append(0.0)
            continue
        before = raw[i - 1] if i else value
        after = raw[i + 1] if i + 1 < frames else value
        out.append(round(0.2 * before + 0.6 * value + 0.2 * after, 5))
    return out
