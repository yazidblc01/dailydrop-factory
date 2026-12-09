"""Free voiceover for the explainers and Leonida vs Real Life: Kokoro (open source, Apache 2.0), offline, no key, no cost.

Voice: am_fenrir (picked by ear from tools/voicesamples.py, Dec 9 2026), a touch faster than default for Shorts.
Each beat is read on its own and the takes are joined with a short breath, so every beat starts exactly where its words do.
The file starts with LEAD seconds of silence (the map draws first), matching mapx.timeline's lead-in.
The model (about 330 MB) downloads once to ~/.cache/kokoro (cached on the GitHub runner).
"""
from pathlib import Path

import numpy as np

CACHE = Path.home() / ".cache" / "kokoro"
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ["kokoro-v1.0.onnx", "voices-v1.0.bin"]
VOICE = "am_fenrir"
SPEED = 1.1
LEAD = 1.0                 # silence before the first word (mapx.timeline's lead)
BREATH = 0.28              # between beats
CARD = 0.6                 # extra after a beat with a stat card, so the number can land
_model = None

# words the voice gets wrong, respelled for the voice only (captions keep the real word)
SAY_FIXES = [
    (r"\blive\b(?!\s+(?:show|stream|music|tv|event|broadcast|feed|on air|performance|concert))", "liv"),   # the verb: where would you rather live
]


def sayable(text):
    import re
    from engine.voice import speakable
    text = speakable(text)
    for pat, rep in SAY_FIXES:
        text = re.sub(pat, rep, text, flags=re.I)
    return text


def model():
    global _model
    if _model is None:
        import urllib.request
        CACHE.mkdir(parents=True, exist_ok=True)
        for f in FILES:
            if not (CACHE / f).exists():
                print(f"      downloading the voice model: {f} (once)")
                urllib.request.urlretrieve(URL + f, CACHE / f)
        from kokoro_onnx import Kokoro
        _model = Kokoro(str(CACHE / FILES[0]), str(CACHE / FILES[1]))
    return _model


def take(beats, name):
    """Reads every beat. Returns (starts, total, path): each beat's start in seconds after the lead-in, the length of the
    narration after the lead-in, and the audio's path under video/public."""
    import soundfile as sf
    from engine.mapx import PUBLIC
    k = model()
    parts, starts, pos, sr = [], [], 0.0, 24000
    for i, b in enumerate(beats):
        a, sr = k.create(sayable(b["say"]), voice=VOICE, speed=SPEED, lang="en-us")
        a = np.asarray(a, dtype=np.float32)
        if i:
            gap = BREATH + (CARD if beats[i - 1].get("card") else 0)
            parts.append(np.zeros(int(sr * gap), dtype=np.float32))
            pos += gap
        starts.append(round(pos, 3))
        parts.append(a)
        pos += len(a) / sr
    audio = np.concatenate([np.zeros(int(sr * LEAD), dtype=np.float32)] + parts)
    dst = PUBLIC / "mapvoice"
    dst.mkdir(parents=True, exist_ok=True)
    sf.write(dst / f"{name}.wav", audio, sr)
    print(f"      voice: {VOICE}, {pos:.1f}s")
    return starts, pos, f"mapvoice/{name}.wav"


def speak(text):
    """One line read aloud: (audio, sample rate)."""
    a, sr = model().create(sayable(text), voice=VOICE, speed=SPEED, lang="en-us")
    return np.asarray(a, dtype=np.float32), sr


def place(clips, total, name):
    """Lays (start second, audio) clips on one track of total seconds; writes video/public/mapvoice/<name>.wav. Returns its path for the video."""
    import soundfile as sf
    from engine.mapx import PUBLIC
    sr = 24000
    buf = np.zeros(int((total + 0.5) * sr), dtype=np.float32)
    for t, a in clips:
        i = int(t * sr)
        n = min(len(a), len(buf) - i)
        if n > 0:
            buf[i:i + n] += a[:n]
    dst = PUBLIC / "mapvoice"
    dst.mkdir(parents=True, exist_ok=True)
    sf.write(dst / f"{name}.wav", np.clip(buf, -1, 1), sr)
    return f"mapvoice/{name}.wav"
