"""The new story look as an MP4 (Dec 30 2026), to watch before anything changes on the live reels. Posts nothing, saves no state.

    python -m tools.story_mock                    Google Gemini, with the characters' own voices (free tier, GEMINI_API_KEY in .env)
    python -m tools.story_mock --voices free      video A: Chatterbox      (eleven: video B, plain: the first mock's flat voices)
    python -m tools.story_mock --voices plain --props      only the timing (no render)
"""
import argparse
import base64
import json
import os
import subprocess
import sys

import numpy as np

from config import MEDIA_DIR, ROOT
from engine import narrate

VIDEO = ROOT / "video"
PUBLIC = VIDEO / "public"
OUT = MEDIA_DIR / "story_mock"
SR = 24000
KOKORO = {"me": ("am_puck", 1.05), "them": ("af_bella", 1.05), "host": ("am_fenrir", 1.1)}          # the voices he liked (Dec 30)
SAMPLE = {"me": "Wait, what? No way! I'm telling you, somebody was in my kitchen last night. I heard him! He took everything, and he left the light on.",
          "them": "Oh my god, are you serious right now? No. Absolutely not! You always do this, and then I have to fix it. Honestly, I love you, but why?",
          "host": "You won't believe what happened next. This is the craziest story in Vice City! And it all started last night. Are you ready?"}
ELEVEN = {"me": ["Liam", "Will", "Charlie"], "them": ["Jessica", "Laura", "Sarah"], "host": ["Brian", "Adam", "George"]}   # the first one in the account wins
VOICE = {"me": "Jason 3", "them": "Lucia 2"}                                  # his picks (Dec 30), made by tools/voices.py
GEMINI = {"host": "Fenrir"}
BGS = ["gp_SzqxC2w8ock_00390.mp4", "gp_SzqxC2w8ock_00165.mp4"]                # two calm gameplay pieces from the bank
HOOK, END = ["who stole", "jason's", "chips?"], ["who steals", "chips at", "your house?"]
# (from Jason's phone, the text on screen, big moment, how it's said, how strong 0.25 to 1, the direction for ElevenLabs)
SCENES = [
    [(1, "I caught the chip thief", 0, "I caught the chip thief!", .7, "[proud] I caught the chip thief!"),
     (0, "who is it", 0, "Who is it?", .55, "[curious] Who is it?"),
     (1, "no idea. he left footprints", 0, "No idea. But he left... footprints.", .55, "[mysterious] No idea. He left... footprints."),
     (0, "ok?", 0, "Okay...?", .4, "[confused] Okay...?"),
     (1, "and he STOLE MY FEET", 1, "And he stole my FEET!", 1.0, "[shocked] [shouting] And he STOLE my FEET!"),
     (0, "Jason", 0, "Jason.", .3, "[flat, tired] Jason."),
     (1, "they go to MY BED", 0, "They go to... my bed!", .85, "[scared] They go to... MY BED!"),
     (0, "look at your feet", 0, "Look at your feet.", .3, "[slowly, deadpan] Look. At your. Feet."),
     (1, "they're covered in flour", 0, "They're covered in flour!", .8, "[gasps] They're covered in flour!"),
     (1, "HE'S FRAMING ME", 1, "He's framing me!", 1.0, "[outraged] [shouting] HE'S FRAMING ME!")],
    [(1, "I put up a camera", 0, "I put up a camera.", .5, "[whispers] I put up a camera."),
     (0, "and?", 0, "And?", .5, "[impatient] And?"),
     (1, "a man is eating my chips", 0, "A man is eating my chips!", .85, "[horrified] A man is eating my chips!"),
     (0, "what does he look like", 0, "What does he look like?", .5, "[curious] What does he look like?"),
     (1, "handsome", 0, "Handsome.", .5, "[smug] Handsome."),
     (0, "Jason that's YOU", 1, "Jason, that's you!", .95, "[exasperated] Jason. That's YOU!"),
     (1, "so I'm robbing MYSELF?", 0, "So I'm robbing... myself?", .7, "[confused] So I'm robbing... MYSELF?"),
     (0, "every night", 0, "Every night.", .3, "[sighs] Every. Night."),
     (1, "does he know I'm onto him 🤫", 1, "Does he know I'm onto him?", .45, "[whispers] Does he know... I'm onto him?")],
]
HOST = [("Who stole Jason's chips?", .8, "[dramatic] Who stole Jason's chips?"), ("Who steals chips at your house?", .7, "[playful] Who steals chips at YOUR house?")]
STAMPS, UNREAD = ["Mon 2:14 AM", "Tue 2:31 AM"], "3"
CUT = 0.94                       # one stripes transition (ViceStory2.tsx: in 0.24, hold 0.46, out 0.24)
GAP, GAP_HIT = 0.32, 0.85        # silence after a line, and after a big moment (Dec 30: slower)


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


def script():
    """Every spoken line in order: (who, how it's said, strength, ElevenLabs direction)."""
    lines = [("host", HOST[0][0], HOST[0][1], HOST[0][2])]
    lines += [("me" if x[0] else "them", x[3], x[4], x[5]) for s in SCENES for x in s]
    return lines + [("host", HOST[1][0], HOST[1][1], HOST[1][2])]


def plain(text, who):
    a, _ = narrate.model().create(narrate.sayable(text), voice=KOKORO[who][0], speed=KOKORO[who][1], lang="en-us")
    return trim(a)


def free():
    """The same voices as the first mock, copied by Chatterbox, which can act."""
    import soundfile as sf
    d = OUT / "free"
    d.mkdir(parents=True, exist_ok=True)
    for who, text in SAMPLE.items():
        sf.write(d / f"ref_{who}.wav", plain(text, who), SR)
    jobs = [{"text": t, "ref": str(d / f"ref_{w}.wav"), "ex": ex, "expect": round(len(plain(t, w)) / SR * 1.1, 2), "out": str(d / f"{i}.wav")}
            for i, (w, t, ex, _) in enumerate(script())]
    (d / "jobs.json").write_text(json.dumps(jobs))
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
    print("      free voices: the first run downloads about 5 GB once, then each line takes a few seconds")
    subprocess.run([sys.executable, "-m", "uv", "run", "--no-project", "--python", "3.11", "--with", "chatterbox-tts", "--with", "setuptools<81",
                    "python", str(ROOT / "tools" / "emote.py"), str(d / "jobs.json")], check=True)
    out = []
    for j in jobs:
        a, sr = sf.read(j["out"], dtype="float32")
        out.append(trim(a if sr == SR else np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a)))
    return out


def eleven():
    """ElevenLabs text to dialogue: the whole conversation acted in one go, then cut back into lines."""
    import requests
    api, h = "https://api.elevenlabs.io/v1", {"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}
    r = requests.get(f"{api}/voices", headers=h, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"voices: {r.status_code} {r.text[:300]}")
    have = {v["name"].split(" ")[0].split("-")[0].strip(): v["voice_id"] for v in reversed(r.json()["voices"])}
    ids = {}
    for who, names in ELEVEN.items():
        ids[who] = next((have[n] for n in names if n in have), None) or next(v for v in have.values() if v not in ids.values())
    lines = script()
    print(f"      ElevenLabs: {sum(len(x[3]) for x in lines)} credits for this story")
    err = ""
    for model in ("eleven_v4", "eleven_v3"):
        r = requests.post(f"{api}/text-to-dialogue/with-timestamps", params={"output_format": "mp3_44100_128"}, headers=h, timeout=300,
                          json={"model_id": model, "inputs": [{"text": x[3], "voice_id": ids[x[0]]} for x in lines]})
        if r.status_code < 400:
            break
        err += f"{model}: {r.status_code} {r.text[:300]}\n"
    else:
        raise RuntimeError(err)
    j = r.json()
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], input=base64.b64decode(j["audio_base64"]), capture_output=True, check=True).stdout
    a = np.frombuffer(pcm, dtype=np.float32)
    span = {}
    for s in j["voice_segments"]:
        i = s["dialogue_input_index"]
        lo, hi = span.get(i, (1e9, 0))
        span[i] = (min(lo, s["start_time_seconds"]), max(hi, s["end_time_seconds"]))
    if len(span) < len(lines):
        raise RuntimeError(f"only {len(span)} of {len(lines)} lines came back")
    return [trim(a[int(span[i][0] * SR):int(span[i][1] * SR)]) for i in range(len(lines))]


def gemini_key():
    """The key from .env. Cleans a key that was pasted several times in a row, and asks again (hidden) if Google refuses it. Never printed."""
    import getpass
    import re
    import requests
    env = ROOT / ".env"
    lines = env.read_text().split("\n") if env.exists() else []
    raw = next((x.split("=", 1)[1] for x in reversed(lines) if x.startswith("GEMINI_API_KEY=")), "")
    for _ in range(4):
        k = re.sub(r"[^\w.-]", "", raw)
        k = next((k[:n] for n in range(1, len(k) + 1) if len(k) % n == 0 and k[:n] * (len(k) // n) == k), "")
        if len(k) > 20:
            r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", headers={"x-goog-api-key": k}, timeout=30)
            if r.status_code == 200:
                keep = [x for x in lines if not x.startswith("GEMINI_API_KEY=")]
                env.write_text("\n".join(keep).rstrip("\n") + f"\nGEMINI_API_KEY={k}\n")
                print("      Gemini key: works" + (" (cleaned the extra pastes)" if k != raw else ""))
                return k
        raw = getpass.getpass("      The saved key doesn't work. Paste it ONCE with Cmd+V, then press Enter: ")
    raise RuntimeError("no working Gemini key")


def directed(line):
    """An ElevenLabs direction turned into Gemini's: the words, and how to say them (Gemini reads anything in the text aloud)."""
    import re
    tags = re.findall(r"\[([^\]]+)\]", line)
    text = re.sub(r"\[[^\]]+\]\s*", "", line).strip()
    for t, mark in (("gasps", "<gasp> "), ("sighs", "<sigh> ")):
        if t in tags:
            text = mark + text
    return text, ", ".join(t for t in tags if t not in ("gasps", "sighs")) or "natural, reacting to the last line"


def split(a, expect):
    """Cuts one recording of a conversation back into its lines: the pauses that fit both the silence and how long each line should take."""
    hop = 240
    env = np.array([np.abs(a[i:i + hop]).max() for i in range(0, len(a) - hop, hop)])
    quiet = env < max(0.01, np.percentile(env, 95) * 0.06)
    gaps, i = [], 0
    while i < len(quiet):
        j = i
        while j < len(quiet) and quiet[j]:
            j += 1
        if j - i >= 9:                                                        # 0.09 s or more
            gaps.append((i * hop / SR, j * hop / SR))
        i = max(j, i + 1)
    total = len(a) / SR
    start = gaps.pop(0)[1] if gaps and gaps[0][0] == 0 else 0.0
    stop = gaps.pop()[0] if gaps and gaps[-1][1] > total - 0.03 else total
    n = len(expect)
    if len(gaps) < n - 1:
        raise RuntimeError(f"only {len(gaps) + 1} pauses for {n} lines")
    speed = (stop - start - sum(sorted((e - s for s, e in gaps), reverse=True)[:n - 1])) / sum(expect)
    best = {(-1): (0.0, None)}                                                # last cut used -> (cost, path)
    layers = [best]
    for k in range(n):
        new = {}
        ends = range(len(gaps)) if k < n - 1 else [len(gaps)]
        for g in ends:
            e = gaps[g][0] if g < len(gaps) else stop
            for p, (cost, path) in layers[-1].items():
                if p >= g:
                    continue
                s = gaps[p][1] if p >= 0 else start
                d = max(0.05, e - s)
                c = cost + 3 * np.log(d / (expect[k] * speed)) ** 2 - (4 * min(0.8, gaps[g][1] - gaps[g][0]) if g < len(gaps) else 0)
                if g not in new or c < new[g][0]:
                    new[g] = (c, (path, (s, e)))
        layers.append(new)
    path, cuts = layers[-1][len(gaps)][1], []
    while path:
        cuts.append(path[1])
        path = path[0]
    return [a[max(0, int((s - 0.05) * SR)):int((e + 0.08) * SR)] for s, e in reversed(cuts)]


def gemini():
    """Google Gemini text to speech: one request per character with all its lines, one for the narrator, cut back into lines."""
    import time
    import requests
    h, lines = {"x-goog-api-key": gemini_key()}, script()

    def ask(parts, speech):
        err = ""
        for model in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
            for turn in range(2):
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", headers=h, timeout=300,
                                  json={"contents": [{"role": "user", "parts": parts}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": speech}})
                if r.status_code == 200:
                    got = [q["inlineData"] for c in r.json().get("candidates", []) for q in c.get("content", {}).get("parts", []) if "inlineData" in q]
                    if got:
                        raw = b"".join(base64.b64decode(q["data"]) for q in got)
                        fmt = [] if raw[:4] == b"RIFF" else ["-f", "s16le", "-ar", str(SR), "-ac", "1"]
                        pcm = subprocess.run(["ffmpeg", "-v", "error", *fmt, "-i", "-", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], input=raw, capture_output=True, check=True).stdout
                        print(f"      {model}: {len(pcm) / 4 / SR:.0f} s of voice")
                        return np.frombuffer(pcm, dtype=np.float32)
                err += f"{model}: {r.status_code} {r.text[:400]}\n"
                if r.status_code not in (429, 500, 503) or turn:
                    break
                time.sleep(35)
        raise RuntimeError(err)

    from tools import voices
    have = voices.load()
    expect = [len(plain(t, w)) / SR for w, t, _, _ in lines]
    import soundfile as sf
    out = {}
    for who in ("me", "them"):                                                # each character's own designed voice says all its lines in one request
        name = VOICE[who]
        if name not in have:
            raise RuntimeError(f"no voice called {name} yet: python -m tools.voices --redo \"{name}\"")
        mine = [i for i, x in enumerate(lines) if x[0] == who]
        parts = []
        for i in mine:
            text, style = directed(lines[i][3])
            parts.append({"text": text + " <long pause>", "speech_metadata": {"style": style}})
        a = ask(parts, {"voiceConfig": {"voice": have[name]["id"]}})
        sf.write(OUT / f"gemini_{who}.wav", a, SR)                            # kept: if a line is cut wrong, this shows why
        out.update(zip(mine, split(a, [expect[i] for i in mine])))
    host = [i for i, x in enumerate(lines) if x[0] == "host"]
    said = [directed(lines[i][3])[0] for i in host]
    b = ask([{"text": " <long pause> ".join(said), "speech_metadata": {"style": "dramatic, playful storyteller"}}], {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI["host"]}}})
    out.update(zip(host, split(b, [expect[i] for i in host])))
    for i, x in enumerate(lines):
        print(f"      {len(out[i]) / SR:4.1f} s  {x[1]}")
    return [trim(out[i]) for i in range(len(lines))]


def build(takes, tag):
    clips, msgs, takes = [], [], list(takes)
    t = 0.08
    a = takes.pop(0)
    clips.append((t, a))
    chat = round(t + len(a) / SR + 0.12, 2)
    t, cuts, like = chat + 0.4, [], None
    for s, scene in enumerate(SCENES):
        if s:
            cuts.append({"at": round(t, 2), "label": f"Night {s + 1}"})
            t += CUT + 0.1
        for me, text, hit, *_ in scene:
            a = takes.pop(0)
            n = len(a) / SR
            msgs.append({"me": bool(me), "text": text, "hit": bool(hit), "at": round(t, 2), "len": round(n, 2), "scene": s})
            clips.append((t + 0.05, a))
            t += n + 0.05 + (GAP_HIT if hit else GAP)
            if hit and like is None:
                like = round(t - 0.4, 2)                                      # right after the first big joke
    end = round(t + 0.1, 2)
    a = takes.pop(0)
    clips.append((end + 0.15, a))
    dur = round(end + max(2.8, len(a) / SR + 0.9), 2)
    swap = [0.0] + [round(c["at"] + 0.47, 2) for c in cuts]
    return {"hook": HOOK, "cast": ["avatars/lucia.png", "avatars/jason.png"], "chatAt": chat, "end": END, "endAt": end, "contact": "Lucia ❤️", "avThem": "avatars/lucia.png",
            "unread": UNREAD, "stamps": STAMPS, "msgs": msgs, "cuts": cuts, "likeAt": like, "music": None,
            "voice": narrate.place(clips, dur, f"story_mock_{tag}"), "duration": dur, "bgs": [{"src": f"clips/story_mock_{i}.mp4", "at": x} for i, x in enumerate(swap)]}


def backgrounds(p):
    import requests
    from engine.vicestory import GP_URL
    (PUBLIC / "clips").mkdir(parents=True, exist_ok=True)
    ends = [b["at"] for b in p["bgs"][1:]] + [p["duration"]]
    for name, b, e in zip(BGS, p["bgs"], ends):
        raw = OUT / name
        if not raw.exists():
            r = requests.get(GP_URL.format(name), timeout=120)
            r.raise_for_status()
            raw.write_bytes(r.content)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(raw), "-t", f"{e - b['at'] + 0.5:.2f}", "-vf",
                        "scale=-2:1920:flags=lanczos,crop=1080:1920,setsar=1,fps=30", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                        str(PUBLIC / b["src"])], check=True)


def one(tag, name, takes, props_only):
    p = build(takes, tag)
    print(f"      {name}: {p['duration']:.0f} seconds")
    backgrounds(p)
    from engine import music
    try:
        lib = music.load_music_lib()
        fun = sorted(f for f, v in lib.items() if "fun" in v.get("pool", []) and (PUBLIC / "music" / f).exists())   # any fun track; not marked as used
        p["music"] = f"music/{fun[0]}" if fun else None
    except Exception as e:
        print(f"      no music ({e})")
    props = OUT / f"props_{tag}.json"
    props.write_text(json.dumps(p, indent=1, ensure_ascii=False))
    if props_only:
        return None
    final = OUT / f"{name}.mp4"
    try:
        subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdViceStory2", str(final), f"--props={props}", "--codec=h264", "--crf=18", "--image-format=jpeg", "--log=error"],
                       cwd=VIDEO, check=True)
    finally:
        for b in p["bgs"]:
            (PUBLIC / b["src"]).unlink(missing_ok=True)
    print(f"      done: {final}")
    if sys.platform == "darwin":
        subprocess.run(["open", str(final)])
    return final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--voices", choices=["gemini", "free", "eleven", "plain"], default="gemini")
    ap.add_argument("--props", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    names = {"free": "A_free_voices", "eleven": "B_elevenlabs", "plain": "plain_voices", "gemini": "D_final_voices"}
    get = {"free": free, "eleven": eleven, "gemini": gemini, "plain": lambda: [plain(t, w) for w, t, _, _ in script()]}
    for k in [a.voices]:
        print(f"      {names[k]}...")
        try:
            one(k, names[k], get[k](), a.props)
        except Exception as e:
            print(f"      ❌ {names[k]} failed: {e}")
