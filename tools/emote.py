"""Reads lines with emotion: Chatterbox (Resemble AI, MIT, free, offline). Runs in its own Python so it never touches the pipeline's packages:

    python -m uv run --no-project --python 3.11 --with chatterbox-tts --with "setuptools<81" python tools/emote.py jobs.json

jobs.json: [{"text", "ref": a wav of the voice to copy, "ex": 0.25 calm to 1.0 dramatic, "expect": seconds, "out": wav}, ...]
Three takes per line, the one closest to the expected length wins (short lines sometimes get extra noises)."""
import json
import sys
import warnings

warnings.filterwarnings("ignore")
import soundfile as sf              # noqa: E402
import torch                        # noqa: E402
from chatterbox.tts import ChatterboxTTS   # noqa: E402

jobs = json.load(open(sys.argv[1]))
torch.set_num_threads(max(1, torch.get_num_threads()))
model = ChatterboxTTS.from_pretrained(device="cpu")
for n, j in enumerate(jobs):
    best = None
    for take in range(3):
        torch.manual_seed(100 * n + take)
        w = model.generate(j["text"], audio_prompt_path=j["ref"], exaggeration=j["ex"], cfg_weight=0.35, temperature=0.8).squeeze(0).detach().cpu().numpy()
        loud = [i for i in range(0, len(w), 240) if abs(w[i:i + 240]).max() > 0.02]
        size = (loud[-1] - loud[0]) / model.sr if loud else 99
        off = abs(size - j["expect"]) / j["expect"]
        if best is None or off < best[0]:
            best = (off, w)
        if off < 0.25:
            break
    sf.write(j["out"], best[1], model.sr)
    print(f"      voice {n + 1}/{len(jobs)}: {j['text']}", flush=True)
