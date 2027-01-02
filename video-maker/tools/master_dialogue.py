"""Private mobile dialogue mastering, keeping the entire approved mix.

Uses a smoothed speaking-level envelope, soft knee and a verified encoded
true-peak ceiling. It never changes shot timing or re-renders video.
Callable by the future Storyline worker; no remote services or publishing.
"""
from __future__ import annotations
import json
import re
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy.io import wavfile

def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(args, check=True, capture_output=True)

def measure(path: Path) -> dict:
    log = run("ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af",
              "ebur128=peak=true", "-f", "null", "-").stderr.decode(errors="replace")
    last = log.rsplit("Integrated loudness:", 1)[1]
    i = float(re.search(r"I:\s*([-\d.]+) LUFS", last).group(1))
    peak = float(re.search(r"Peak:\s*([-\d.]+) dBFS", last).group(1))
    return {"integrated_lufs": i, "true_peak_dbfs": peak}

def master(picture: Path, mix: Path, output: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="storyline-master-") as temp:
        temp = Path(temp)
        raw, wav = temp/"mix.f32", temp/"master.wav"
        run("ffmpeg", "-y", "-v", "error", "-i", str(mix), "-af",
            "highpass=f=75,equalizer=f=2400:t=q:w=1.4:g=2.5", "-ac", "1",
            "-ar", "48000", "-f", "f32le", str(raw))
        x = np.fromfile(raw, dtype="<f4").astype(np.float64)
        if not len(x) or not np.all(np.isfinite(x)) or np.max(np.abs(x)) < 1e-4:
            raise ValueError("Mastering requires an audible, finite mix.")
        rms = np.sqrt(np.maximum(0, uniform_filter1d(x*x, 1440, mode="nearest")) + 1e-10)
        gain = gaussian_filter1d(np.clip(.56 / np.maximum(rms, .012), 1, 15), 170, truncate=3)
        y = .70 * np.tanh(x * gain / .70)
        wavfile.write(wav, 48000, (np.stack([y,y], axis=1) * 32767).astype(np.int16))
        gain = .76
        for _ in range(4):
            run("ffmpeg", "-y", "-v", "error", "-i", str(picture), "-i", str(wav),
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", f"volume={gain:.5f},apad",
                "-c:a", "aac", "-b:a", "192k", "-aac_ms", "0", "-aac_is", "0",
                "-aac_pns", "0", "-shortest", "-movflags", "+faststart", str(output))
            report = measure(output)
            if report["true_peak_dbfs"] <= -.5:
                if report["integrated_lufs"] < -13:
                    raise ValueError("Master failed to achieve phone-friendly dialogue loudness.")
                run("ffmpeg", "-v", "error", "-i", str(output), "-f", "null", "-")
                return report
            gain *= 10**((-.9 - report["true_peak_dbfs"])/20)
        raise ValueError("Master failed encoded true-peak ceiling; don't publish.")
if __name__ == "__main__":
    import sys
    print(json.dumps(master(*[Path(p) for p in sys.argv[1:4]])))
