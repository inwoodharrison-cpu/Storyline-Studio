"""The studio's storyteller: an invented voice the owner chose, spoken by Qwen3-TTS (Apache 2.0) on the PC.

It was designed from a written description, so it is nobody's real voice. It needs its own Python
(Get-Voice.bat makes it); without that, videos use the Kokoro voice instead.
"""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".voice-env"
SAMPLE = ROOT / "assets" / "voice" / "storyteller.wav"
SAID = "If you shout at the toaster and it starts crying, that's your morning gone. Don't shout back. It'll only start screaming, and demand a cup of tea."


def _python():
    return ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ready():
    return _python().is_file() and (ENV / "ready.txt").is_file() and SAMPLE.is_file()


def speak(lines, folder, timeout=900):
    """One 24 kHz mono WAV per line, in the same voice. Raises if any line is missing."""
    folder = Path(folder)
    spec = folder / "storyteller.json"
    spec.write_text(json.dumps({"lines": list(lines), "out": str(folder), "sample": str(SAMPLE), "said": SAID}), encoding="utf8")
    done = subprocess.run([str(_python()), str(ROOT / "tools" / "storyteller.py"), str(spec)], capture_output=True, text=True, timeout=timeout, cwd=str(folder))
    made = [folder / f"storyteller_{i:02d}.wav" for i in range(len(lines))]
    if done.returncode or not all(p.is_file() and p.stat().st_size > 2000 for p in made):
        raise RuntimeError("The storyteller voice stopped: " + (done.stderr or done.stdout)[-300:])
    return made
