"""Free voiceover samples: Kokoro (open source, Apache 2.0, runs offline on a Mac or the GitHub runner, no key, no cost).

Reads the Leonida ep 7 script in 6 voices so the voice is picked by ear, then opens the folder.

    pip install kokoro-onnx soundfile
    python -m tools.voicesamples

The model (about 330 MB) downloads once to ~/.cache/kokoro.
"""
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

from config import MEDIA_DIR
from engine.leonida import EPISODES

CACHE = Path.home() / ".cache" / "kokoro"
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ["kokoro-v1.0.onnx", "voices-v1.0.bin"]
VOICES = [("am_michael", "male, warm"), ("am_fenrir", "male, punchy"), ("am_puck", "male, upbeat"),
          ("af_heart", "female, warm"), ("af_bella", "female, energetic"), ("bm_george", "male, British")]
SPEED = 1.1                       # a touch faster than default: Shorts pace
PAUSE = 0.35                      # seconds between beats


def model():
    CACHE.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        if not (CACHE / f).exists():
            print(f"      downloading {f} (once)")
            urllib.request.urlretrieve(URL + f, CACHE / f)
    from kokoro_onnx import Kokoro
    return Kokoro(str(CACHE / FILES[0]), str(CACHE / FILES[1]))


def main():
    k = model()
    lines = [b["say"] for b in next(e for e in EPISODES if e["ep"] == 7)["beats"]]
    out = MEDIA_DIR / "voices"
    out.mkdir(parents=True, exist_ok=True)
    for i, (v, desc) in enumerate(VOICES, 1):
        parts, sr = [], 24000
        for line in lines:
            a, sr = k.create(line, voice=v, speed=SPEED, lang="en-gb" if v.startswith("b") else "en-us")
            parts += [a, np.zeros(int(sr * PAUSE), dtype=a.dtype)]
        f = out / f"{i}_{v}.wav"
        sf.write(f, np.concatenate(parts), sr)
        print(f"      {i}. {v:<11} {desc:<18} {len(np.concatenate(parts)) / sr:.1f} s  {f.name}")
    subprocess.run(["open", str(out)])


if __name__ == "__main__":
    main()
