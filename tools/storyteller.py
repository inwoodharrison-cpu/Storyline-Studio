"""Runs inside .voice-env: reads a list of lines aloud in the studio's own voice."""
import json
import sys
from pathlib import Path

MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"


def main(path):
    import numpy as np
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel
    job = json.loads(Path(path).read_text(encoding="utf8"))
    card = torch.cuda.is_available()
    model = Qwen3TTSModel.from_pretrained(MODEL, device_map="cuda:0" if card else "cpu", dtype=torch.bfloat16)
    voice = model.create_voice_clone_prompt(ref_audio=job["sample"], ref_text=job["said"])
    for i, line in enumerate(job["lines"]):
        words, best = max(1, len(line.split())), None
        for attempt in range(4):
            torch.manual_seed(40 + attempt)
            waves, rate = model.generate_voice_clone(text=line, language="English", voice_clone_prompt=voice, max_new_tokens=min(600, 60 + words * 12))
            a = np.asarray(waves[0], dtype=np.float32)
            loud = np.flatnonzero(np.abs(a) > .012)
            if not len(loud):
                continue
            a = a[max(0, loud[0] - rate // 50):loud[-1] + rate // 12]
            pace = len(a) / rate / words
            off = abs(pace - .33)  # a line that is far too quick or slow has gone wrong
            if best is None or off < best[0]:
                best = (off, a)
            if .2 <= pace <= .52:
                break
        if best is None:
            raise RuntimeError(f"Line {i + 1} came out silent.")
        a = best[1] / max(1e-6, float(np.abs(best[1]).max())) * .82
        if rate != 24000:
            a = np.interp(np.arange(int(len(a) * 24000 / rate)) * rate / 24000, np.arange(len(a)), a)
        sf.write(str(Path(job["out"]) / f"storyteller_{i:02d}.wav"), a, 24000, subtype="PCM_16")
        print("SAID", i, round(len(a) / 24000, 1), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
