"""The real sound of each game in a GTA Evolution reel (Dec 30 2026). The games take turns, oldest first and GTA 6 last (the longest, it has the
big moment), and a speaker next to the name shows which one you hear. Google listens to every sound first: songs (copyright) and people
talking over the game are never used. No good sound for a game: the music plays there."""
import base64
import json
import os
import time

from engine import evolution as E

MODELS = ("gemini-3.8-flash", "gemini-3.8-flash", "gemini-3.5-flash")
ASK = ("This is the sound of a short piece of GTA gameplay. Answer in JSON with three true or false values. "
       "music: any song, radio station, soundtrack or background music can be heard, even quietly. "
       "person: a YouTuber, streamer or narrator talks over the game (voices of characters and people inside the game do not count). "
       "game: clear game sounds can be heard (guns, engines, crashes, explosions, rain, steps, crowds, sirens).")


def fetch(vid, at, sec, out):
    """The sound of a video from `at` on, at a normal loudness."""
    norm = ("-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2")
    s = E.info(vid).get("audio") or {}
    if s.get("url"):                                         # straight from the stream, no extra visit to YouTube
        try:
            E.ffmpeg(*E.source(s, at), "-t", sec, *norm, out, timeout=90)
            if E.length(out) > sec - 0.5:
                return out
        except E.Skip:
            pass
    raw = out.with_name(out.stem + "_dl")
    a = max(0, int(at) - 1)
    try:
        E.ytdl("-q", "-f", "ba[language_preference>=0]/ba/b", "--download-sections", f"*{a}-{int(at + sec) + 2}", "--force-keyframes-at-cuts", "--force-overwrites",
               "-x", "--audio-format", "wav", "-o", f"{raw}.%(ext)s", f"https://www.youtube.com/watch?v={vid}", timeout=240)
        E.ffmpeg("-ss", f"{at - a:.3f}", "-i", f"{raw}.wav", "-t", sec, *norm, out)
    finally:
        for f in out.parent.glob(f"{raw.name}*"):
            f.unlink(missing_ok=True)
    if E.length(out) < sec - 0.5:
        raise E.Skip("the sound came out too short")
    return out


def listen(wav):
    """(can it be used, why). None instead of False: Google never answered, so it can be asked again later. Never used without having been checked."""
    import requests
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        return None, "could not check it (no GEMINI_API_KEY)"
    small, why = wav.with_suffix(".mp3"), ""
    try:
        E.ffmpeg("-i", wav, "-ac", "1", "-b:a", "64k", small)
        body = {"contents": [{"role": "user", "parts": [{"text": ASK}, {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(small.read_bytes()).decode()}}]}],
                "generationConfig": {"thinkingConfig": {"thinkingLevel": "low"}, "responseMimeType": "application/json", "responseSchema": {
                    "type": "OBJECT", "properties": {k: {"type": "BOOLEAN"} for k in ("music", "person", "game")}, "required": ["music", "person", "game"]}}}
        for turn in range(6):                                # Dec 31: it was asked once and two good sounds were lost to a slow answer
            if turn:
                time.sleep((0, 5, 15, 30, 60, 90)[turn])
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{MODELS[turn % len(MODELS)]}:generateContent", headers={"x-goog-api-key": key}, timeout=60, json=body)
                if r.status_code != 200:
                    why = f"{r.status_code} {' '.join(r.text.split())[:140]}"
                    continue
                v = json.loads("".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")))
                bad = [w for k, w in (("music", "a song in it"), ("person", "someone talking over it")) if v[k]] + ([] if v["game"] else ["no game sounds"])
                return not bad, ", ".join(bad) or "good"
            except (requests.RequestException, KeyError, IndexError, ValueError, TypeError) as e:
                why = str(e)[:140]
    finally:
        small.unlink(missing_ok=True)
    return None, f"could not check it ({why})"


def rescue(r, file):
    """A clean reel whose sounds were never checked: finds the frame each clip starts at in its video and tries the sounds again.
    Returns (new file with the sounds or None, panels with a good sound, everything checked)."""
    import numpy as np
    parts, sounds, done = [], {}, True
    for i, s in enumerate(r["sources"]):
        part, long, wav = E.WORK / f"sr_part{i}.mp4", E.WORK / f"sr_long{i}.mp4", E.WORK / f"sr_sound{i}.wav"
        E.ffmpeg("-i", file, "-map", f"0:v:{i}", "-c", "copy", part)
        parts.append(part)
        try:
            at = s.get("at")
            if at is None:
                a = max(0, min(int(s["t"] - E.RAW / 2), int(E.info(s["video"])["dur"] - E.RAW - 1)))
                E.clip({"vid": s["video"], "t": s["t"]}, long, a, E.RAW)
                x, y = E.tiny(part, "null"), E.tiny(long, "null")
                pick = np.arange(3, len(x) - 3, 10)
                sure = [float((x[pick] * y[pick + o]).sum(1).mean()) for o in range(max(0, len(y) - len(x) + 1))]
                if not sure or max(sure) < 0.6:
                    raise E.Skip(f"could not find the same moment again ({max(sure or [0]):.2f})")
                at = s["at"] = round(a + int(np.argmax(sure)) / 30, 2)
            ok, how = listen(fetch(s["video"], at, r["sec"], wav))
        except (E.Skip, OSError, KeyError, ValueError) as e:
            ok, how = None, str(e)[:160]
        print(f"      {s['game']} sound: {how}", flush=True)
        done = done and ok is not None
        if ok:
            sounds[i] = wav
    new = None
    if sounds:
        new = E.WORK / f"{r['file'][:-4]}s.mp4"
        E.pack(parts, new, [sounds[i] for i in sorted(sounds)])
    for f in E.WORK.glob("sr_*"):
        f.unlink(missing_ok=True)
    return new, sorted(sounds), done


def turns(have, sec):
    """have: the panels with a good sound (0 = GTA 6). -> [(panel, from, to)], oldest game first, the newest gets twice the time."""
    order = sorted(have, reverse=True)
    if not order:
        return []
    w = [1.0] * (len(order) - 1) + [2.0 if len(order) > 1 else 1.0]
    t, out = 0.0, []
    for i, x in zip(order, w):
        out.append((i, round(t, 2), round(t + sec * x / sum(w), 2)))
        t += sec * x / sum(w)
    return out


def speaker(game, top, first, out):
    """The game you hear: a speaker after its name."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (E.W * 2, 1920 * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    name = E.GAMES[game][2]
    size = 112 if len(name) < 4 else 84
    x = 84 + d.textlength(name, font=E.font("kaushan-script-latin-400-normal.ttf", size)) + 46
    y = (E.PANELS[0] + 125 if first else top + 26) + size * 0.72
    s = lambda *v: [q * 2 for q in v]
    d.ellipse(s(x, y - 42, x + 84, y + 42), fill=(255, 255, 255, 255))
    pink = (255, 45, 120, 255)
    d.polygon(s(x + 18, y - 10, x + 29, y - 10, x + 43, y - 23, x + 43, y + 23, x + 29, y + 10, x + 18, y + 10), fill=pink)
    for r in (12, 23):
        d.arc(s(x + 45 - r, y - r, x + 45 + r, y + r), -48, 48, fill=pink, width=11)
    im.resize((E.W, 1920), Image.LANCZOS).save(out)


def mix(sounds, sec, track, start, out):
    """sounds: {panel: wav}. The turns with short crossfades, the music quiet under them, normal where nothing else plays."""
    t = turns(sounds, sec)
    music = E.ROOT / "video" / "public" / "music" / track
    fc = f"[0:a]atrim=0:{sec},volume={0.07 if t else 0.5},afade=t=out:st={sec - 1:.1f}:d=1[m];"
    for k, (i, a, b) in enumerate(t):
        a2, b2 = max(0, a - 0.12), min(sec, b + 0.12)
        fc += (f"[{k + 1}:a]atrim={a2:.2f}:{b2:.2f},asetpts=PTS-STARTPTS,afade=t=in:d={0.24 if a else 0.05},afade=t=out:st={b2 - a2 - 0.24:.2f}:d=0.24,"
               f"adelay={int(a2 * 1000)}:all=1[s{k}];")
    fc += "[m]" + "".join(f"[s{k}]" for k in range(len(t))) + f"amix=inputs={len(t) + 1}:normalize=0:duration=first,alimiter=limit=0.93:level=0[a]"
    E.ffmpeg("-ss", start, "-i", music, *sum([["-i", str(sounds[i])] for i, _, _ in t], []), "-filter_complex", fc, "-map", "[a]", "-t", sec, "-c:a", "aac", "-b:a", "192k", out)
    return t


def reel(parts, games, sounds, track, start, out, sec):
    """The stacked reel with the games' own sounds and the speaker moving from game to game."""
    aud, quiet = E.WORK / f"{out.stem}_mix.m4a", E.WORK / f"{out.stem}_plain.mp4"
    pics = []
    try:
        t = mix(sounds, sec, track, start, aud)
        E.stack(parts, games, None, 0, quiet if t else out, sec, sound=aud)
        if not t:
            return t
        fc, last = "", "0:v"
        for k, (i, a, b) in enumerate(t):
            p = E.WORK / f"{out.stem}_sp{k}.png"
            speaker(games[i], E.layout(len(games))[i][0], i == 0, p)
            pics.append(p)
            fc += f"[{last}][{k + 1}:v]overlay=0:0:enable='gte(t,{a})*lt(t,{b})'[o{k}];"
            last = f"o{k}"
        E.ffmpeg("-i", quiet, *sum([["-i", str(p)] for p in pics], []), "-filter_complex", fc.rstrip(";"), "-map", f"[{last}]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out, timeout=300)
        return t
    finally:
        for f in (aud, quiet, *pics):
            f.unlink(missing_ok=True)
