"""GTA Evolution (Dec 24 2026): GTA VI vs GTA V vs GTA IV, the same kind of scene stacked in 3 panels (VI 2026 on top).
The most viewed GTA Shorts format on YouTube right now (28M, 18M, 5M, 4M views for side-by-side comparisons).

Made ahead on the Mac (YouTube blocks downloads from GitHub's servers), posted from the stock by the pipeline:

  Mac:      python -m engine.evolution --make 30
            for each new topic and each game: finds a no-commentary YouTube video likely to show it (graphics mods filtered out),
            takes a 360p copy of its first 20 minutes, the AI scores a frame every 40 s (topic fit, day or night, first or third
            person), keeps third-person frames only and one time of day for all 3 panels, downloads 9 s around the best moment,
            stacks the 3 games with labels and music, uploads the reel to the repo's "evolution" release and lists it in
            data/evo_stock.json (only the Mac writes that file, so it never conflicts with the pipeline).
  Pipeline: make() takes the oldest reel not posted yet (data/evolution.json "used", only the pipeline writes it), downloads it,
            writes its upload files and saves its subject. Under 7 left: one Telegram warning a day.

    python -m engine.evolution --make 30          make 30 new reels (about 3 to 5 cents each)
    python -m engine.evolution --make 1 --only rain   one topic
    python -m engine.evolution --left             how many reels are waiting
"""
import argparse
import base64
import json
import random
import re
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

from config import CLAUDE_FAST, DATA_DIR, MEDIA_DIR

ROOT = Path(__file__).resolve().parent.parent
STOCK = DATA_DIR / "evo_stock.json"          # written by the Mac only: {"made": [reel, ...]}
STATE = DATA_DIR / "evolution.json"          # written by the pipeline only: {"used": [key, ...], "warned": date}
WORK = MEDIA_DIR / "evolution"
REPO, TAG = "yazidblc01/dailydrop-factory", "evolution"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{{}}"
LOW = 7
YT = ["--cookies-from-browser", "chrome", "--js-runtimes", "deno"]
FMT = "bv*[height<=1080][dynamic_range=SDR][ext=mp4]/bv*[height<=1080][dynamic_range=SDR]/bv*[height<=1080]"
GAMES = [("GTA 6", "VI", "2026"), ("GTA 5", "V", "2013"), ("GTA 4", "IV", "2008")]
ROMAN = {"GTA 6": "GTA VI", "GTA 5": "GTA V", "GTA 4": "GTA IV"}
OTHER = {"GTA 4": r"\b(5|v|6|vi)\b", "GTA 5": r"\b(4|iv|6|vi)\b", "GTA 6": r"\b(4|iv|5|v)\b"}
BAD = re.compile(r"mod|reshade|ray ?trac|remaster|realistic|enb|naturalvision|graphics|rtx|redux|enhanced|next gen|ps5|xbox series|"
                 r"trailer|leak|vs|comparison|walkthrough|mission|story|ending|kill|shoot|rampage|gun|war|murder", re.I)
EVERY, SPAN, CLIP = 40, 20 * 60, 9.0
PW, PH = 1080, 640
FONTS = ROOT / "video" / "public" / "fonts"

# key: (label for the title, emoji, search words, what the frame must show). Only scenes all 3 games have, no violence.
TOPICS = {
    "rain": ("Rain", "🌧️", "rain storm drive no commentary", "it is raining: wet roads, rain drops or puddles clearly visible"),
    "night": ("Night City", "🌃", "night city drive no commentary", "the city at night: lit streets, neon, headlights, skyline lights"),
    "ocean": ("Ocean", "🌊", "boat ocean no commentary", "open water or ocean fills a big part of the frame, waves visible"),
    "sunset": ("Sunset", "🌅", "sunset drive no commentary", "a sunset or golden hour sky, the sun low and orange light"),
    "fog": ("Fog", "🌫️", "foggy weather no commentary", "thick fog or mist, buildings or roads fading into it"),
    "thunder": ("Thunderstorm", "⛈️", "thunderstorm lightning no commentary", "a storm: dark heavy clouds, lightning or a violent downpour"),
    "skyline": ("Skyline", "🏙️", "city skyline view no commentary", "a wide view of the city skyline, many tall buildings"),
    "downtown": ("Downtown", "🏢", "downtown walk no commentary", "a busy downtown street at ground level, tall buildings both sides"),
    "traffic": ("Traffic", "🚦", "traffic driving no commentary", "a street full of cars, traffic around the player"),
    "highway": ("Highway", "🛣️", "highway drive no commentary", "a highway or freeway with several lanes"),
    "bridge": ("Bridges", "🌉", "bridge drive no commentary", "driving on or looking at a big bridge"),
    "tunnel": ("Tunnels", "🚇", "tunnel drive no commentary", "inside a road tunnel, tunnel lights"),
    "police": ("Police Cars", "🚓", "police car patrol no commentary", "a police car clearly visible, ideally with lights on (no shooting)"),
    "ambulance": ("Ambulances", "🚑", "ambulance no commentary", "an ambulance clearly visible"),
    "firetruck": ("Fire Trucks", "🚒", "fire truck no commentary", "a fire truck clearly visible"),
    "taxi": ("Taxis", "🚕", "taxi ride no commentary", "a taxi cab clearly visible, or riding in a taxi"),
    "bus": ("Buses", "🚌", "bus ride no commentary", "a city bus clearly visible"),
    "helicopter": ("Helicopters", "🚁", "helicopter flight no commentary", "flying a helicopter, or a helicopter clearly visible in the air"),
    "plane": ("Planes", "✈️", "plane flight no commentary", "an airplane flying, or the city seen from a plane"),
    "airport": ("Airports", "🛫", "airport no commentary", "an airport: runway, terminal or parked planes"),
    "boat": ("Boats", "🚤", "speedboat ride no commentary", "riding a boat on the water, the boat clearly visible"),
    "motorcycle": ("Motorcycles", "🏍️", "motorcycle ride no commentary", "riding a motorcycle, the bike clearly visible"),
    "sportscar": ("Sports Cars", "🏎️", "supercar drive no commentary", "a sports car or supercar clearly visible"),
    "headlights": ("Headlights at Night", "🔦", "night driving no commentary", "a car at night with its headlights shining on the road"),
    "reflections": ("Wet Road Reflections", "✨", "rain night drive no commentary", "lights reflecting on a wet road"),
    "beach": ("Beaches", "🏖️", "beach no commentary", "a beach: sand and water"),
    "docks": ("Docks", "⚓", "docks port no commentary", "docks or a port: containers, cranes, ships"),
    "industrial": ("Industrial Zone", "🏭", "industrial area drive no commentary", "an industrial area: factories, warehouses, smokestacks"),
    "park": ("Parks", "🌳", "park walk no commentary", "a park with trees and grass"),
    "river": ("Rivers", "🏞️", "river no commentary", "a river or canal clearly visible"),
    "rooftop": ("Rooftops", "🌆", "rooftop view no commentary", "standing on a rooftop looking over the city"),
    "alley": ("Back Alleys", "🧱", "alley walk no commentary", "a narrow back alley between buildings"),
    "neon": ("Neon Signs", "💡", "neon night walk no commentary", "neon signs glowing at night"),
    "crowd": ("Crowds", "🚶", "busy street walk no commentary", "many pedestrians walking on a sidewalk"),
    "walking": ("Walking", "👟", "walking around city no commentary", "the character walking on a sidewalk, seen from behind"),
    "running": ("Running", "🏃", "running around city no commentary", "the character running, seen from behind"),
    "swimming": ("Swimming", "🏊", "swimming no commentary", "the character swimming in water"),
    "clouds": ("Clouds", "☁️", "sky clouds drive no commentary", "big clouds filling the sky"),
    "sunrise": ("Sunrise", "🌄", "sunrise morning drive no commentary", "early morning: the sun rising, soft light"),
    "crash": ("Car Crashes", "💥", "car crash no commentary", "two cars colliding or a car crashing (no people hurt)"),
}


def sh(*a):
    return subprocess.run(list(a), check=True, text=True, capture_output=True).stdout


def load_stock():
    return json.loads(STOCK.read_text()) if STOCK.exists() else {"made": []}


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"used": []}


def waiting():
    used = set(load_state()["used"])
    return [r for r in load_stock()["made"] if r["key"] not in used]


# ---------- the Mac side ----------
def find_video(game, topic, skip=()):
    """The first clean long video over a few searches (plain and roman game name, then a looser query). (id, duration, title, channel)"""
    base = TOPICS[topic][2]
    for q in (f"{game} {base}", f"{ROMAN[game]} {base}", f"{game} {base.split(' no ')[0]}"):
        out = sh("yt-dlp", *YT, "--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(channel)s\t%(title)s", f"ytsearch15:{q}")
        for line in out.splitlines():
            vid, dur, ch, title = (line.split("\t") + ["", "", "", ""])[:4]
            if vid in skip or dur in ("", "NA") or float(dur) < 6 * 60 or BAD.search(title) or re.search(OTHER[game], title, re.I):
                continue
            return vid, float(dur), title, ch
    return None


def frames(vid, dur, tag):
    """A small 360p copy of the first 20 minutes, then a frame every EVERY seconds from it."""
    low = WORK / f"{tag}_low.mp4"
    end = int(min(dur, SPAN))
    subprocess.run(["yt-dlp", *YT, "-q", "-f", "bv*[height<=360][ext=mp4]/bv*[height<=360]/wv*", "--download-sections", f"*0-{end}",
                    "--force-keyframes-at-cuts", "-o", str(low), f"https://www.youtube.com/watch?v={vid}"], check=True)
    out = []
    for t in range(30, end - 15, EVERY):
        f = WORK / f"{tag}_{t}.jpg"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(low), "-frames:v", "1", "-vf", "scale=-2:360", str(f)])
        if r.returncode == 0 and f.exists():
            out.append((t, f))
    low.unlink(missing_ok=True)
    return out


def score(shots, topic):
    """{t: (score 0-10, "day"/"night", "1st"/"3rd")}. One call per 8 frames; stops at once if the AI gives no scores."""
    import anthropic
    client, got_all = anthropic.Anthropic(), {}
    for i in range(0, len(shots), 8):
        batch = shots[i:i + 8]
        content = []
        for k, (t, f) in enumerate(batch):
            content += [{"type": "text", "text": f"frame {k}"},
                        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(f.read_bytes()).decode()}}]
        content.append({"type": "text", "text": f"For each frame: a score 0 to 10 for how clearly and beautifully it shows: {TOPICS[topic][3]}. "
                        "Plain gameplay only: 0 for menus, maps, loading or black screens, cutscene subtitles, big text, webcams, guns, "
                        "blood or violence. Also day or night, and the camera: 1st (first person or inside the car) or 3rd (behind or "
                        'around the character or car). Answer with one JSON object only, e.g. {"0": [7, "day", "3rd"], "1": [0, "night", "1st"]}.'})
        r = client.messages.create(model=CLAUDE_FAST, max_tokens=2000, messages=[{"role": "user", "content": content}])
        txt = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
        m = re.search(r"\{.*\}", txt, re.S)
        if not m:
            raise RuntimeError(f"the AI gave no scores (stop: {r.stop_reason}, text: {txt[:200]!r})")
        got = {re.sub(r"\D", "", str(k)): v for k, v in json.loads(m.group(0)).items()}
        for k, (t, f) in enumerate(batch):
            v = got.get(str(k)) or [0, "day", "1st"]
            try:
                got_all[t] = (float(v[0] or 0), str(v[1]).lower(), str(v[2]).lower())
            except (TypeError, ValueError, IndexError):
                got_all[t] = (0.0, "day", "1st")
    return got_all


def candidates(game, topic):
    """Scored third-person frames for one game, over up to 3 videos (stops once one video has a 6+ frame).
    [(score, tod, vid, t, channel)]"""
    tried, cands = [], []
    for _ in range(3):
        found = find_video(game, topic, tried)
        if not found:
            break
        vid, dur, title, ch = found
        tried.append(vid)
        shots = frames(vid, dur, f"{topic}_{game[-1]}")
        sc = score(shots, topic) if shots else {}
        for f in WORK.glob(f"{topic}_{game[-1]}_*.jpg"):
            f.unlink()
        mine = [(s, tod, vid, t, ch) for t, (s, tod, cam) in sc.items() if "3" in cam]
        best = max(mine, default=None)
        print(f"      {game}: {len(shots)} frames, best {best[0]:.0f}/10 ({best[1]}) in \"{title[:50]}\"" if best else
              f"      {game}: nothing third-person in \"{title[:50]}\"")
        cands += mine
        if best and best[0] >= 6:
            break
    return cands


def pick_slot(per_game, good=5):
    """One time of day for all 3 panels when possible: for each of day and night, each game takes its best frame at that time if
    it scores 5+, else its best frame at any time. The time whose weakest panel is best wins."""
    def best(c, tod=None):
        return max([x for x in c if tod is None or tod in x[1]], default=None)
    options = []
    for tod in ("day", "night"):
        picks = []
        for c in per_game:
            p = best(c, tod)
            picks.append(p if p and p[0] >= good else best(c))
        if all(picks):
            options.append((min(p[0] for p in picks), sum(p[1] == picks[0][1] for p in picks), picks))
    if not options:
        return [None] * len(per_game), 0
    low, _, picks = max(options, key=lambda o: (o[0], o[1]))
    return picks, low


def clip(vid, t, out):
    raw = WORK / f"{out.stem}_raw.mp4"
    a, b = max(0, t - 2), t + CLIP + 1
    subprocess.run(["yt-dlp", *YT, "-q", "-f", FMT, "--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts",
                    "-o", str(raw), f"https://www.youtube.com/watch?v={vid}"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-t", str(CLIP), "-an", "-vf",
                    f"scale=-2:{PH}:flags=lanczos,crop={PW}:{PH},setsar=1,fps=30", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", str(out)], check=True)
    raw.unlink(missing_ok=True)


def font(size):
    from PIL import ImageFont
    for f in [FONTS / "bricolage-grotesque-latin-800-normal.woff", Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")]:
        try:
            return ImageFont.truetype(str(f), size)
        except OSError:
            continue
    return ImageFont.load_default()


def labels(out):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (PW, PH * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, (_, roman, year) in enumerate(GAMES):
        y = i * PH
        d.text((44, y + 30), roman, font=font(120), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
        d.text((48, y + 168), year, font=font(52), fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
        if i:
            d.rectangle((0, y - 3, PW, y + 3), fill=(255, 255, 255))
    im.save(out)


def music():
    """A track with its credit (the free license needs the credit in the description)."""
    from engine.render import load_music_lib
    lib = load_music_lib()
    have = {f.name for f in (ROOT / "video" / "public" / "music").glob("*.mp3")}
    pool = [k for k, v in lib.items() if k in have and set(v.get("pool", [])) & {"gta", "hype"}] or [k for k in lib if k in have]
    name = random.choice(pool)
    return name, float(lib[name].get("start", 0))


def stack(parts, track, start, out):
    lab = WORK / "labels.png"
    labels(lab)
    fc = "[0:v][1:v][2:v]vstack=inputs=3[s];[s][3:v]overlay=0:0[v];[4:a]volume=0.5,afade=t=out:st=%.1f:d=1[a]" % (CLIP - 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *sum([["-i", str(p)] for p in parts], []), "-i", str(lab),
                    "-ss", str(start), "-i", str(ROOT / "video" / "public" / "music" / track),
                    "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(CLIP), "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(out)], check=True)


def upload_asset(f):
    if subprocess.run(["gh", "release", "view", TAG, "-R", REPO], capture_output=True).returncode:
        sh("gh", "release", "create", TAG, "-R", REPO, "--title", "GTA Evolution reels", "--notes", "Made by engine/evolution.py on the Mac.")
    for i in range(4):
        try:
            sh("gh", "release", "upload", TAG, str(f), "-R", REPO, "--clobber")
            return
        except subprocess.CalledProcessError as e:
            print(f"      upload failed ({(e.stderr or '').strip()[:120]}), retry {i + 1}/4")
            time.sleep(15 * (i + 1))
    raise RuntimeError("upload failed 4 times")


def make_one(topic):
    """Builds, uploads and lists one reel. Returns the stock entry, "weak" when the matches are too weak (under 5/10, never retried),
    or None when the subject was already used (retried next run)."""
    label, emoji, _, _ = TOPICS[topic]
    from engine import subjects
    subject = f"what {label.lower()} looks like in GTA IV vs GTA V vs GTA VI"   # the topic first: the checker compares topics, not the format
    if subjects.repeat(subject, "evo"):
        print(f"      {topic}: subject already used, skipped (tried again next run)")
        return None
    per_game = [candidates(g, topic) for g, _, _ in GAMES]
    picks, low = pick_slot(per_game)
    if low < 5:
        print(f"      {topic}: weakest match {low:.0f}/10, skipped")
        return "weak"
    parts = []
    for (g, roman, _), (s, tod, vid, t, ch) in zip(GAMES, picks):
        part = WORK / f"{topic}_{roman}.mp4"
        clip(vid, t, part)
        parts.append(part)
    track, start = music()
    name = f"evo_{topic}_{datetime.now():%Y%m%d}.mp4"
    final = WORK / name
    stack(parts, track, start, final)
    for p in parts:
        p.unlink(missing_ok=True)
    upload_asset(final)
    credits = ", ".join(dict.fromkeys(f"{p[4].strip()} on YouTube" for p in picks if p[4]))
    tod = picks[0][1]
    return {"key": topic, "file": name, "label": label, "emoji": emoji, "subject": subject, "music": track, "credits": credits,
            "tod": tod, "low": low, "made": date.today().isoformat(),
            "sources": [{"game": g, "video": p[2], "t": p[3], "score": p[0]} for (g, _, _), p in zip(GAMES, picks)]}


def make_many(n, only=None):
    WORK.mkdir(parents=True, exist_ok=True)
    stock = load_stock()
    stock.pop("skipped", None)                   # Dec 24: the first run's false "same subject" skips are retried
    stock.pop("weak", None)                      # Dec 24: weak topics are retried (the first slot logic skipped good ones)
    done = {r["key"] for r in stock["made"]}
    todo = [k for k in (only or TOPICS) if k not in done]
    made = 0
    for topic in todo:
        if made >= n:
            break
        print(f"\n   {topic.upper()}")
        try:
            r = make_one(topic)
        except Exception as e:
            print(f"      {topic} failed: {str(e)[:300]}")
            if "no scores" in str(e):
                raise
            continue
        if r == "weak":
            stock.setdefault("weak", []).append(topic)
        elif r:
            stock["made"].append(r)
            made += 1
            print(f"      -> {r['file']} (weakest panel {r['low']:.0f}/10, {r['tod']})")
        STOCK.write_text(json.dumps(stock, indent=2, ensure_ascii=False) + "\n")
    print(f"\n   {made} new reels, {len(waiting())} waiting to post, {len([k for k in TOPICS if k not in done]) - made} topics left untried")


# ---------- the pipeline side ----------
def make(dry=False, today=None):
    """The oldest reel not posted yet, ready to post: media/evo__<key>/final.mp4 plus its upload files."""
    import requests
    left = waiting()
    if not left:
        raise RuntimeError("no GTA Evolution reels in stock (run python -m engine.evolution --make 30 on the Mac)")
    r = left[0]
    topic = f"evo__{r['key']}"
    title = f"GTA 6 vs GTA 5 vs GTA 4: {r['label']} {r['emoji']}"
    print(f"      GTA EVOLUTION: {title} ({len(left) - 1} more in stock)")
    if dry:
        return topic, None
    out = MEDIA_DIR / topic
    out.mkdir(parents=True, exist_ok=True)
    final = out / "final.mp4"
    got = requests.get(URL.format(r["file"]), timeout=180)
    got.raise_for_status()
    final.write_bytes(got.content)
    (out / "props.json").write_text(json.dumps({"headA": f"{r['label']}: 2008 vs 2013 vs 2026", "pal": "vice", "gpCredit": r["credits"]},
                                               indent=2, ensure_ascii=False))
    (out / "render.json").write_text(json.dumps({"music": r["music"]}))
    (out / "upload.json").write_text(json.dumps({
        "topic": topic, "title": title, "file": str(final),
        "pinned_comment": "Which one looks the best to you? 👀",
        "description": f"{r['label']} in GTA IV (2008), GTA V (2013) and GTA VI (2026), side by side.\n#GTA6 #GTAVI #GTA5 #GTA4 #gaming"},
        indent=2, ensure_ascii=False))
    st = load_state()
    st["used"] = st["used"] + [r["key"]]
    if len(left) - 1 < LOW and st.get("warned") != date.today().isoformat():
        from engine.texts import warn
        warn(f"⚠️ Only {len(left) - 1} GTA Evolution reels left. On the Mac: python -m engine.evolution --make 30")
        st["warned"] = date.today().isoformat()
    STATE.write_text(json.dumps(st, indent=2) + "\n")
    from engine import subjects
    subjects.add("evo", r["subject"])
    return topic, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--make", type=int, help="make this many new reels (on the Mac)")
    ap.add_argument("--only", nargs="*", choices=list(TOPICS))
    ap.add_argument("--left", action="store_true")
    a = ap.parse_args()
    if a.make:
        make_many(a.make, a.only)
    else:
        print(f"{len(waiting())} GTA Evolution reels waiting to post")
