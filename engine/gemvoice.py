"""Google Gemini voices (free tier): lines acted in one request, cut back into single lines. Key: GEMINI_API_KEY in .env or in the environment."""
import base64
import os
import subprocess
import time

import numpy as np

SR = 24000
MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
HOST = {"prebuiltVoiceConfig": {"voiceName": "Fenrir"}}                       # the narrator of every format


def trim(a):
    """No dead air around a line, a tiny fade at both ends, every line equally loud."""
    a = np.asarray(a, dtype=np.float32)
    n = len(a) // 240
    env = np.array([np.abs(a[i * 240:(i + 1) * 240]).max() for i in range(n)]) if n else np.zeros(1)
    loud = np.where(env > max(0.012, env.max() * 0.05))[0]
    if len(loud):
        a = a[max(0, (loud[0] - 2) * 240):(loud[-1] + 6) * 240].copy()
    f = min(240, len(a) // 4)
    a[:f] *= np.linspace(0, 1, f)
    a[-f:] *= np.linspace(1, 0, f)
    return a * min(6.0, 0.8 / max(1e-4, np.abs(a).max()))


def split(a, expect):
    """Cuts one recording back into its lines: the pauses that fit both the silence and how long each line should take."""
    hop = 240
    env = np.array([np.abs(a[i:i + hop]).max() for i in range(0, len(a) - hop, hop)])
    quiet = env < max(0.01, np.percentile(env, 95) * 0.06)
    gaps, i = [], 0
    while i < len(quiet):
        j = i
        while j < len(quiet) and quiet[j]:
            j += 1
        if j - i >= 9:
            gaps.append((i * hop / SR, j * hop / SR))
        i = max(j, i + 1)
    total = len(a) / SR
    start = gaps.pop(0)[1] if gaps and gaps[0][0] == 0 else 0.0
    stop = gaps.pop()[0] if gaps and gaps[-1][1] > total - 0.03 else total
    n = len(expect)
    if len(gaps) < n - 1:
        raise RuntimeError(f"only {len(gaps) + 1} pauses for {n} lines")
    speed = (stop - start - sum(sorted((e - s for s, e in gaps), reverse=True)[:n - 1])) / sum(expect)
    layers = [{-1: (0.0, None)}]                                              # last cut used -> (cost, path)
    for k in range(n):
        new = {}
        for g in range(len(gaps)) if k < n - 1 else [len(gaps)]:
            e = gaps[g][0] if g < len(gaps) else stop
            for p, (cost, path) in layers[-1].items():
                if p >= g:
                    continue
                s = gaps[p][1] if p >= 0 else start
                c = cost + 3 * np.log(max(0.05, e - s) / (expect[k] * speed)) ** 2 - (4 * min(0.8, gaps[g][1] - gaps[g][0]) if g < len(gaps) else 0)
                if g not in new or c < new[g][0]:
                    new[g] = (c, (path, (s, e)))
        layers.append(new)
    path, cuts = layers[-1][len(gaps)][1], []
    while path:
        cuts.append(path[1])
        path = path[0]
    return [a[max(0, int((s - 0.05) * SR)):int((e + 0.08) * SR)] for s, e in reversed(cuts)]


def ask(parts, voice):
    """One request: parts [(text, how to say it)], one voice. Returns the recording."""
    import requests
    key, err = os.environ.get("GEMINI_API_KEY", ""), ""
    if not key:
        raise RuntimeError("no GEMINI_API_KEY")
    body = {"contents": [{"role": "user", "parts": [{"text": t, "speech_metadata": {"style": s}} for t, s in parts]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": voice}}}
    for model in MODELS:
        for turn in range(2):
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", headers={"x-goog-api-key": key}, json=body, timeout=300)
            if r.status_code == 200:
                got = [q["inlineData"]["data"] for c in r.json().get("candidates", []) for q in c.get("content", {}).get("parts", []) if "inlineData" in q]
                if got:
                    raw = b"".join(base64.b64decode(x) for x in got)
                    fmt = [] if raw[:4] == b"RIFF" else ["-f", "s16le", "-ar", str(SR), "-ac", "1"]
                    pcm = subprocess.run(["ffmpeg", "-v", "error", *fmt, "-i", "-", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], input=raw, capture_output=True, check=True).stdout
                    return np.frombuffer(pcm, dtype=np.float32)
            err += f"{model}: {r.status_code} {r.text[:300]}\n"
            if r.status_code not in (429, 500, 503) or turn:
                break
            time.sleep(35)
    raise RuntimeError(err)


def read(lines, voice=HOST):
    """[(text, how)] -> one recording per line."""
    from engine import narrate
    expect = [len(trim(narrate.speak(t)[0])) / SR for t, _ in lines]
    a = ask([(t + (" <long pause>" if i < len(lines) - 1 else ""), s) for i, (t, s) in enumerate(lines)], voice)
    return [trim(x) for x in split(a, expect)]


def fit(a, most):
    """At most this many seconds: a little faster if it has to be (1.35 times at most), same pitch."""
    k = min(1.35, len(a) / SR / most)
    if k <= 1.02:
        return a
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={k:.3f}", "-f", "f32le", "-"],
                         input=np.asarray(a, dtype=np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32)
