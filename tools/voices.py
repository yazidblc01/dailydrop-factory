"""A voice for every character (Dec 30 2026): Google's Voice design makes each one from a description of how the character sounds in the game
(age, tone, accent). They're new voices with the same feel, never a copy of a real actor's voice. Opens a page to listen to them all.

    python -m tools.voices             makes the missing ones (stops nicely at Google's free limit: run it again later), opens the page
    python -m tools.voices --page      only the page
    python -m tools.voices --redo Cal "Shirley"     new takes for these, and only these

The ids go in data/voices.json (they only work with our key). Google keeps a voice for a year after its last use.
"""
import argparse
import base64
import html
import json
import re
import subprocess
import sys
import time

import requests

from config import DATA_DIR, MEDIA_DIR

FILE = DATA_DIR / "voices.json"
OUT = MEDIA_DIR / "voices"
API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-3.8-flash-tts"
# name (a number = another option of the same character): man or woman, how they sound
CAST = {
    "Jason": ("male", "A man in his early 30s with a very deep, low chest voice and a neutral General American accent, relaxed, a little mumbled, deadpan and cool."),
    "Jason 2": ("male", "A calm ex soldier around 32 with an extremely deep, slightly rough bass voice and a plain American accent with no regional twang, quiet, dry and unbothered."),
    "Jason 3": ("male", "A laid back, muscular man in his 30s with a deep, warm, gravelly voice and a standard American accent with only the faintest hint of Florida, understated and dry."),
    "Lucia": ("female", "A playful, confident Latina woman in her late 20s from Miami, with a bright, slightly raspy voice, a light Spanish accent and a teasing, flirty rhythm."),
    "Lucia 2": ("female", "A young Puerto Rican American woman around 27 with a warm mid pitched voice, a New York Latina accent, quick, sassy and full of attitude."),
    "Lucia 3": ("female", "A mischievous Latina woman in her 20s with a smooth, smiling voice, a noticeable Spanish accent, lively ups and downs and a sarcastic edge."),
    "Cal": ("male", "A nervous, chubby man in his 30s with a slightly high, nasal, breathy voice, always a bit panicked, rambling and suspicious of everything."),
    "Brian": ("male", "A leathery old Florida beach bum in his 60s with a raspy, folksy, easygoing voice and a sly Southern charm."),
    "Shirley": ("female", "A loud, cheerful Southern woman around 70 with a smoky, scratchy voice and a big laugh, warm and a little tipsy."),
    "Andy": ("female", "An upbeat, loyal young woman in her late 20s with a light, quick, casual American voice, eager and slightly chaotic."),
    "Mandy": ("female", "A sweet but unsettling woman in her 30s with a soft, breathy, overly cheerful voice that lingers on words, with a hint of Florida."),
    "Mia": ("female", "A dramatic Latina mother in her 50s with a rich, strong voice, a clear Spanish accent, worried, proud and always a bit offended."),
    "Nate": ("male", "A huge, friendly bodybuilder in his late 20s with a loud, dumb, enthusiastic gym bro voice, booming and always smiling."),
    "Lori": ("female", "A friendly woman around 55 with a warm, smooth, cheerful voice and a soft Southern American accent, calm, chatty and confident."),
    "Ms. Sharleen": ("female", "A blunt, funny Black Southern woman in her 60s with a deep, unbothered voice and perfect comic timing."),
    "Peggy": ("female", "A gloomy older woman around 72 with a thin, tired, shaky voice, dry and suspicious, slow to answer."),
    "Raul": ("male", "A smooth, dangerous Latino man in his 50s with a velvety low voice and a Dominican accent, charming and thrilled by risk."),
    "Boobie": ("male", "A confident Black Miami businessman in his 40s with a big, smooth, rich voice, proud, persuasive and larger than life."),
    "Dre'Quan": ("male", "A sharp young Black music producer in his late 20s from Miami with a smooth, medium low voice, cool and slightly stressed."),
    "Bae-Luxe": ("female", "A high energy young Black rapper in her 20s from Miami with a loud, brash, funny voice, talking fast and hyping herself up."),
    "Roxy": ("female", "A calm young Black rapper in her 20s from Miami with a low, cool, unimpressed voice, dry and all business."),
    "Donnie": ("male", "A cocky seaplane pilot in his 40s with a scratchy, grinning Southern voice, flirty and full of excuses."),
    "Vicki": ("female", "A tough, funny woman in her 40s with a husky smoker's voice and a rural Southern accent, tired but kind."),
    "Kenton": ("male", "A lively Trinidadian treasure hunter in his 40s with a musical Caribbean accent and a warm, excited storyteller voice."),
    "Kat": ("female", "A glamorous woman in her 30s with a silky, bored, expensive sounding voice, purring and always up to something."),
    "Stefanie": ("female", "A kind counselor in her 40s with a gentle, upbeat, careful American voice, like a kindergarten teacher."),
    "DWNPLY": ("male", "An arrogant famous rapper in his late 20s from Miami with a lazy, low, slurred cool voice, bored by everyone."),
    "Wyman": ("male", "An eccentric old mechanic in his 60s with a creaky backwoods Southern voice, fast, excited and a little crazy."),
    "Linda": ("female", "A worn out motel manager around 60 with a flat, gravelly voice, zero patience and a long sigh in every sentence."),
    "Yolanda": ("female", "A streetwise Latina woman in her 40s with a hushed, raspy gossip voice and a Miami Spanish accent."),
    "Mo": ("male", "A picky, grumpy mechanic in his 50s with a rough, growling voice, never happy with anything."),
    "Randy": ("male", "A pushy used car salesman in his 40s with a fast, bright, slippery voice and a fake friendly laugh."),
    "Yasmani": ("male", "A charming Cuban shop owner in his 40s with a warm, playful voice and a strong Cuban accent, always selling a story."),
    "Unknown": ("male", "A very polite, soft spoken bank manager around 60 with a gentle, precise, friendly American voice, calm and helpful no matter what."),
    "Evelyn": ("female", "A snobby antiques dealer in her 60s with an elegant, precise, old money American voice, faintly disgusted."),
}
# one request with three lines acted three ways: tells us if a designed voice can do a whole story in one go
ACT = {"Jason": [("Somebody stole my chips.", "deadpan"), ("I followed the footprints. They go to my bed.", "whispering, scared"), ("He's trying to frame me!", "shouting, outraged")],
       "Lucia": [("Jason. Look at your feet.", "slow, unimpressed"), ("Baby, that's you on the camera!", "laughing, amazed"), ("Every single night, mi amor.", "sighing, playful")]}


class Limit(Exception):
    pass


def load():
    return json.loads(FILE.read_text()) if FILE.exists() else {}


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def find(j, *keys):
    """The first value under one of these names, anywhere in the answer."""
    if isinstance(j, dict):
        for k in keys:
            if j.get(k):
                return j[k]
        j = list(j.values())
    for v in j if isinstance(j, list) else []:
        got = find(v, *keys) if isinstance(v, (dict, list)) else None
        if got:
            return got
    return None


def post(path, key, body):
    for turn in range(4):
        r = requests.post(f"{API}/{path}", headers={"x-goog-api-key": key}, json=body, timeout=300)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 429:
            if "perday" in r.text.lower().replace(" ", "") or turn == 3:
                raise Limit(r.text[:700])
            wait = re.search(r'"retryDelay":\s*"(\d+)', r.text)
            time.sleep(min(70, int(wait.group(1)) + 2 if wait else 30))
        elif r.status_code >= 500:
            time.sleep(8)
        else:
            break
    raise RuntimeError(f"{r.status_code} {r.text[:500]}")


def wav(data, dst):
    raw = base64.b64decode(data)
    fmt = [] if raw[:4] == b"RIFF" else ["-f", "s16le", "-ar", "24000", "-ac", "1"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *fmt, "-i", "-", str(dst)], input=raw, check=True)


def design(name, key, v):
    sex, text = CAST[name]
    plain = f"A friendly adult {'woman' if sex == 'female' else 'man'} with a warm, clear, lively American voice."
    for turn, text in enumerate((text, text, plain)):                     # Jan 1: Google flagged a harmless description (Lori): ask again, then a plainer one
        try:
            j = post("voices", key, {"store": True, "voice": {"model": MODEL, "type": "prompted", "display_name": f"Vice Stories {name}", "gender": sex,
                                                              "language_code": "en-US", "prompted": {"input": text}}})
            break
        except RuntimeError as e:
            if "flagged" not in str(e) or turn == 2:
                raise
    vid, sample = find(j, "id", "voice_id", "voiceId"), find(j, "sample_audio", "sampleAudio")
    if not vid:
        raise RuntimeError(f"no voice id in the answer: {str({k: type(x).__name__ for k, x in j.items()})}")
    v[name] = {"id": vid, "how": text}
    FILE.write_text(json.dumps(v, indent=1, ensure_ascii=False) + "\n")
    if sample and sample.get("data"):
        wav(sample["data"], OUT / f"{slug(name)}.wav")


def act(name, key, v):
    parts = [{"text": t + " <long pause>", "speech_metadata": {"style": s}} for t, s in ACT[name]]
    j = post(f"models/{MODEL}:generateContent", key, {"contents": [{"role": "user", "parts": parts}], "generationConfig": {
        "responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": v[name]["id"]}}}})
    wav(find(j, "inlineData", "inline_data")["data"], OUT / f"{slug(name)}_acting.wav")


def page(v, only=None):
    from engine.vicestory import avatar
    from config import ROOT
    rows = ""
    for name in only or CAST:
        clips = [(lab, OUT / f"{slug(name)}{x}.wav") for lab, x in (("voice", ""), ("acting a story", "_acting"))]
        clips = [(lab, f) for lab, f in clips if f.exists()]
        if not clips:
            continue
        a = avatar(name.split(" ")[0] if name[-1].isdigit() else name)
        pic = ""
        if a:
            f = ROOT / "video" / "public" / a
            pic = f'<img src="data:image/{f.suffix[1:].replace("jpg", "jpeg")};base64,{base64.b64encode(f.read_bytes()).decode()}">'
        players = "".join(f'<p>{lab}</p><audio controls preload="none" src="data:audio/wav;base64,{base64.b64encode(f.read_bytes()).decode()}"></audio>' for lab, f in clips)
        rows += f"<div>{pic}<section><h2>{html.escape(name)}</h2>{players}</section></div>"
    f = OUT / "voices.html"
    f.write_text("<meta charset=utf-8><title>Vice Stories voices</title><style>body{background:#1a0a22;color:#fff;font:16px system-ui;margin:30px}main{display:grid;"
                 "grid-template-columns:repeat(auto-fill,minmax(400px,1fr));gap:16px}div{background:#2c1238;border-radius:18px;padding:16px;display:flex;gap:16px;align-items:center}"
                 "img{width:84px;height:84px;border-radius:50%;object-fit:cover}h2{margin:0}p{margin:8px 0 2px;color:#ffc83c;font-size:13px}audio{height:34px;width:270px}</style>"
                 f"<h1>Vice Stories voices</h1><main>{rows}</main>")
    print(f"      page: {f}")
    if sys.platform == "darwin":
        subprocess.run(["open", str(f)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", action="store_true")
    ap.add_argument("--redo", nargs="+", default=[])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    v = load()
    for n in a.redo:
        v.pop(n, None)
        for x in ("", "_acting"):
            (OUT / f"{slug(n)}{x}.wav").unlink(missing_ok=True)
    if not a.page:
        from tools.story_mock import gemini_key
        key = gemini_key()
        try:
            for i, name in enumerate(a.redo or CAST, 1):
                try:
                    if name not in v or not (OUT / f"{slug(name)}.wav").exists():
                        design(name, key, v)
                        print(f"      {i}/{len(a.redo or CAST)} {name}: done", flush=True)
                    if name in ACT and not (OUT / f"{slug(name)}_acting.wav").exists():
                        act(name, key, v)
                        print(f"      {name}: acting done", flush=True)
                except RuntimeError as e:
                    print(f"      ❌ {name}: {e}", flush=True)
                    if name == "Jason" and name not in v:
                        raise SystemExit("      stopped: the first voice didn't work")
        except Limit as e:
            print(f"      Google's free limit is reached, {len(v)} voices made. Run the same command again tomorrow for the rest.\n      {e}")
    if any(OUT.glob("*.wav")):
        page(v, a.redo)
