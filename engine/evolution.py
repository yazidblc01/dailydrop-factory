"""GTA Evolution (Dec 24 2026): GTA VI vs GTA V vs GTA IV, the same kind of scene stacked in 3 panels (VI 2026 on top) under the
brand wordmark ("GTA Evolution" in brush script on the sunset stripes, like A Vice City Story). The most viewed GTA Shorts format
on YouTube right now (28M, 18M, 5M, 4M views for side-by-side comparisons).

v2 (Dec 24): many reels per theme. Watching the graphics jump never gets old, so a theme comes back with new moments, never the
same clip moment twice and never the same theme within 7 days.

Made ahead on the Mac (YouTube blocks downloads from GitHub's servers), posted from the stock by the pipeline:

  Mac:      python -m engine.evolution --make 300      (runs until it has made 300 reels or every theme is used up)
            Themes take turns (the one with the fewest reels goes next). For each theme and game it keeps a pool of scored moments:
            when the pool runs low it scans one more no-commentary YouTube video (graphics mods filtered out, up to 5 videos per
            game per theme): a 360p copy of its first 20 minutes, the AI scores a frame every 40 s (theme fit, day or night, first
            or third person). A reel takes the best unused third-person moment per game (one time of day for all 3 when possible),
            downloads 9 s around each, and the AI checks 3 frames of every downloaded clip (start, middle, end): all third person
            and clearly the theme, or that moment is thrown out and the next one is tried. Then the 3 clips are stacked under the
            wordmark with music, uploaded to the repo's "evolution" release and listed in data/evo_stock.json (only the Mac writes
            that file, so it never conflicts with the pipeline). Scores are saved, so later runs mostly just download clips.
  Pipeline: make() posts the oldest waiting reel whose theme hasn't posted in 7 days (data/evolution.json, only the pipeline writes
            it). Under 7 reels left: one Telegram warning a day.

    python -m engine.evolution --make 300                 make up to 300 reels (about 3 cents each)
    python -m engine.evolution --make 2 --only rain       just that theme
    python -m engine.evolution --left                     how many reels are waiting
"""
import argparse
import base64
import json
import random
import re
import subprocess
import time
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from config import CLAUDE_FAST, DATA_DIR, MEDIA_DIR

ROOT = Path(__file__).resolve().parent.parent
STOCK = DATA_DIR / "evo_stock.json"          # written by the Mac only
STATE = DATA_DIR / "evolution.json"          # written by the pipeline only: {"used": [file, ...], "last": {theme: date}, "warned": date}
WORK = MEDIA_DIR / "evolution"
REPO, TAG = "yazidblc01/dailydrop-factory", "evolution"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{{}}"
LOW, GAP_DAYS, MAX_VIDEOS, NEAR = 7, 7, 5, 60     # warning level, days between two reels of a theme, videos per game per theme, seconds
YT = ["--cookies-from-browser", "chrome", "--js-runtimes", "deno"]
FMT = "bv*[height<=1080][dynamic_range=SDR][ext=mp4]/bv*[height<=1080][dynamic_range=SDR]/bv*[height<=1080]"
GAMES = [("GTA 6", "VI", "2026"), ("GTA 5", "V", "2013"), ("GTA 4", "IV", "2008")]
ROMAN = {"GTA 6": "GTA VI", "GTA 5": "GTA V", "GTA 4": "GTA IV"}
OTHER = {"GTA 4": r"\b(5|v|6|vi)\b", "GTA 5": r"\b(4|iv|6|vi)\b", "GTA 6": r"\b(4|iv|5|v)\b"}
BAD = re.compile(r"mod|reshade|ray ?trac|remaster|realistic|enb|naturalvision|graphics|rtx|redux|enhanced|next gen|ps5|xbox series|"
                 r"trailer|leak|vs|comparison|walkthrough|mission|story|ending|kill|shoot|rampage|gun|war|murder|pov|first person|cockpit", re.I)
EVERY, SPAN, CLIP = 40, 20 * 60, 9.0
W, HB = 1080, 252                             # the frame, the wordmark band
PH = (1920 - HB) // 3                         # 556: each game's panel
FONTS = ROOT / "video" / "public" / "fonts"
STRIPES = [(255, 200, 60), (255, 120, 70), (240, 60, 120)]
PURPLE, BAND = (60, 10, 70), (20, 8, 30)

# key: (label for the title, emoji, search words, what the frame must show). Scenes all 3 games can show, no violence.
# GTA IV is all city (no forest, desert or mountains): themes it can't match get skipped by the scores, nothing breaks.
TOPICS = {
    "rain": ("Rain", "🌧️", "rain storm drive no commentary", "it is raining: wet roads, rain drops or puddles clearly visible"),
    "night": ("Night City", "🌃", "night city drive no commentary", "the city at night: lit streets, neon, headlights, skyline lights"),
    "ocean": ("Ocean", "🌊", "boat ocean no commentary", "open water or ocean fills a big part of the frame, waves visible"),
    "water": ("Water", "💧", "water boat ride no commentary", "water up close: its surface, reflections, ripples or waves"),
    "waves": ("Waves", "🌊", "beach waves no commentary", "waves breaking on a shore or crashing"),
    "sunset": ("Sunset", "🌅", "sunset drive no commentary", "a sunset or golden hour sky, the sun low and orange light"),
    "sunrise": ("Sunrise", "🌄", "sunrise morning drive no commentary", "early morning: the sun rising, soft light"),
    "fog": ("Fog", "🌫️", "foggy weather no commentary", "thick fog or mist, buildings or roads fading into it"),
    "thunder": ("Thunderstorm", "⛈️", "thunderstorm lightning no commentary", "a storm: dark heavy clouds, lightning or a violent downpour"),
    "clouds": ("Clouds", "☁️", "sky clouds drive no commentary", "big clouds filling the sky"),
    "sky": ("The Sky", "🌤️", "flying sky view no commentary", "the sky takes most of the frame: color, clouds, light"),
    "lighting": ("Lighting", "💡", "free roam lighting no commentary", "beautiful light: sun rays, glare, long shadows or glowing lights"),
    "shadows": ("Shadows", "🌗", "sunny day walk no commentary", "strong sunlight and sharp shadows on streets and buildings"),
    "reflections": ("Reflections", "✨", "rain night drive no commentary", "reflections: lights or buildings mirrored on wet roads, glass or water"),
    "skyline": ("Skyline", "🏙️", "city skyline view no commentary", "a wide view of the city skyline, many tall buildings"),
    "skyscrapers": ("Skyscrapers", "🏢", "downtown skyscrapers no commentary", "looking up at or past very tall skyscrapers"),
    "buildings": ("Buildings", "🏛️", "city walk buildings no commentary", "building details up close: walls, windows, signs, textures"),
    "downtown": ("Downtown", "🌆", "downtown walk no commentary", "a busy downtown street at ground level, tall buildings both sides"),
    "streets": ("Streets", "🛣️", "street walk no commentary", "a city street from the sidewalk: road, cars, shops"),
    "traffic": ("Traffic", "🚦", "traffic driving no commentary", "a street full of cars, traffic around the player"),
    "highway": ("Highway", "🛣️", "highway drive no commentary", "a highway or freeway with several lanes"),
    "bridge": ("Bridges", "🌉", "bridge drive no commentary", "driving on or looking at a big bridge"),
    "tunnel": ("Tunnels", "🚇", "tunnel drive no commentary", "inside a road tunnel, tunnel lights"),
    "neon": ("Neon Signs", "🔮", "neon night walk no commentary", "neon signs glowing at night"),
    "headlights": ("Headlights at Night", "🔦", "night driving no commentary", "a car at night with its headlights shining on the road"),
    "alley": ("Back Alleys", "🧱", "alley walk no commentary", "a narrow back alley between buildings"),
    "rooftop": ("Rooftops", "🌇", "rooftop view no commentary", "standing on a rooftop looking over the city"),
    "docks": ("Docks", "⚓", "docks port no commentary", "docks or a port: containers, cranes, ships"),
    "industrial": ("Industrial Zone", "🏭", "industrial area drive no commentary", "an industrial area: factories, warehouses, smokestacks"),
    "airport": ("Airports", "🛫", "airport no commentary", "an airport: runway, terminal or parked planes"),
    "park": ("Parks", "🌳", "park walk no commentary", "a park with trees and grass"),
    "trees": ("Trees", "🌴", "trees nature drive no commentary", "trees up close: leaves, branches, palm trees"),
    "grass": ("Grass", "🌿", "grass field nature no commentary", "grass or plants up close, a field or a lawn"),
    "forest": ("Forest", "🌲", "forest nature drive no commentary", "a forest or dense woods"),
    "swamp": ("Swamps", "🐊", "swamp no commentary", "a swamp or wetland: murky water, reeds, mangroves"),
    "river": ("Rivers", "🏞️", "river no commentary", "a river or canal clearly visible"),
    "beach": ("Beaches", "🏖️", "beach no commentary", "a beach: sand and water"),
    "sand": ("Sand", "🏜️", "beach sand dunes no commentary", "sand up close: beach sand or dunes"),
    "mountains": ("Mountains", "⛰️", "mountain drive no commentary", "mountains or big hills on the horizon"),
    "countryside": ("Countryside", "🌾", "countryside drive no commentary", "open countryside: fields, farms, small roads"),
    "police": ("Police Cars", "🚓", "police car patrol no commentary", "a police car clearly visible, ideally with lights on (no shooting)"),
    "ambulance": ("Ambulances", "🚑", "ambulance no commentary", "an ambulance clearly visible"),
    "firetruck": ("Fire Trucks", "🚒", "fire truck no commentary", "a fire truck clearly visible"),
    "taxi": ("Taxis", "🚕", "taxi ride no commentary", "a taxi cab clearly visible, or riding in a taxi"),
    "bus": ("Buses", "🚌", "bus ride no commentary", "a city bus clearly visible"),
    "helicopter": ("Helicopters", "🚁", "helicopter flight no commentary", "flying a helicopter, or a helicopter clearly visible in the air"),
    "plane": ("Planes", "✈️", "plane flight no commentary", "an airplane flying, or the city seen from a plane"),
    "boat": ("Boats", "🚤", "speedboat ride no commentary", "riding a boat on the water, the boat clearly visible"),
    "motorcycle": ("Motorcycles", "🏍️", "motorcycle ride no commentary", "riding a motorcycle, the bike clearly visible"),
    "sportscar": ("Sports Cars", "🏎️", "supercar drive no commentary", "a sports car or supercar clearly visible"),
    "cars": ("Car Details", "🚗", "car drive no commentary", "a car up close: paint, reflections, wheels, lights"),
    "crash": ("Car Crashes", "💥", "car crash no commentary", "two cars colliding or a car crashing (no people hurt)"),
    "crowd": ("Crowds", "🚶", "busy street walk no commentary", "many pedestrians walking on a sidewalk"),
    "walking": ("Walking", "👟", "walking around city no commentary", "the character walking on a sidewalk, seen from behind"),
    "running": ("Running", "🏃", "running around city no commentary", "the character running, seen from behind"),
    "swimming": ("Swimming", "🏊", "swimming no commentary", "the character swimming in water"),
}


def sh(*a):
    return subprocess.run(list(a), check=True, text=True, capture_output=True).stdout


def load_stock():
    st = json.loads(STOCK.read_text()) if STOCK.exists() else {}
    st["made"] = [r for r in st.get("made", []) if r.get("v") == 2]      # v1 reels (old design) never post
    for k in ("pool", "scanned", "spent"):
        st.setdefault(k, {})
    return st


def save_stock(st):
    STOCK.write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n")


def load_state():
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    st.setdefault("used", [])
    st.setdefault("last", {})
    return st


def waiting():
    used = set(load_state()["used"])
    return [r for r in load_stock()["made"] if r["file"] not in used]


# ---------- the Mac side: finding and scoring moments ----------
def find_video(game, topic, skip=()):
    """The first clean long video over a few searches. (id, duration, title, channel) or None."""
    base = TOPICS[topic][2]
    short = base.split(" no ")[0]
    for q in (f"{game} {base}", f"{ROMAN[game]} {base}", f"{game} {short} no commentary", f"{game} {short}"):
        out = sh("yt-dlp", *YT, "--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(channel)s\t%(title)s", f"ytsearch20:{q}")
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


def ask_scores(images, topic):
    """[(score 0-10, "day"/"night", "1st"/"3rd")] for jpg paths, one call. Stops at once if the AI gives no scores."""
    import anthropic
    content = []
    for k, f in enumerate(images):
        content += [{"type": "text", "text": f"frame {k}"},
                    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(Path(f).read_bytes()).decode()}}]
    content.append({"type": "text", "text": f"For each frame: a score 0 to 10 for how clearly and beautifully it shows: {TOPICS[topic][3]}. "
                    "Plain gameplay only: 0 for menus, maps, loading or black screens, cutscene subtitles, big text, webcams, guns, "
                    "blood or violence. Also day or night, and the camera: 1st (first person or inside the car) or 3rd (behind or "
                    'around the character or car). Answer with one JSON object only, e.g. {"0": [7, "day", "3rd"], "1": [0, "night", "1st"]}.'})
    r = anthropic.Anthropic().messages.create(model=CLAUDE_FAST, max_tokens=2000, messages=[{"role": "user", "content": content}])
    txt = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        raise RuntimeError(f"the AI gave no scores (stop: {r.stop_reason}, text: {txt[:200]!r})")
    got = {re.sub(r"\D", "", str(k)): v for k, v in json.loads(m.group(0)).items()}
    out = []
    for k in range(len(images)):
        v = got.get(str(k)) or [0, "day", "1st"]
        try:
            out.append((float(v[0] or 0), str(v[1]).lower(), str(v[2]).lower()))
        except (TypeError, ValueError, IndexError):
            out.append((0.0, "day", "1st"))
    return out


def scan(st, topic, game):
    """Scans one more video for this theme and game; adds its good third-person moments (5+) to the pool. False if none left to scan."""
    seen = st["scanned"].setdefault(topic, {}).setdefault(game, [])
    if len(seen) >= MAX_VIDEOS:
        return False
    found = find_video(game, topic, seen)
    if not found:
        seen.append(f"none{len(seen)}")                   # count the empty search so it isn't retried forever
        return False
    vid, dur, title, ch = found
    seen.append(vid)
    shots = frames(vid, dur, f"{topic}_{game[-1]}")
    scores = []
    for i in range(0, len(shots), 8):
        scores += ask_scores([f for _, f in shots[i:i + 8]], topic)
    for _, f in shots:
        f.unlink(missing_ok=True)
    pool = st["pool"].setdefault(topic, {}).setdefault(game, [])
    good = [{"vid": vid, "t": t, "s": s, "tod": tod, "ch": ch} for (t, _), (s, tod, cam) in zip(shots, scores) if s >= 5 and "3" in cam]
    pool += good
    print(f"      {game}: scanned \"{title[:50]}\": {len(good)} good moments (best {max([g['s'] for g in good], default=0):.0f}/10)")
    return True


def is_spent(st, m):
    return any(abs(t - m["t"]) < NEAR for t in st["spent"].get(m["vid"], []))


def spend(st, m):
    st["spent"].setdefault(m["vid"], []).append(m["t"])


def fresh(st, topic, game):
    return sorted((m for m in st["pool"].get(topic, {}).get(game, []) if not is_spent(st, m)), key=lambda m: -m["s"])


def pick(st, topic):
    """One unused moment per game, one time of day for all 3 when each has a 6+ moment at that time. None if a game has nothing."""
    pools = [fresh(st, topic, g) for g, _, _ in GAMES]
    if not all(pools):
        return None
    best = None
    for tod in ("day", "night"):
        picks = [next((m for m in p if tod in m["tod"] and m["s"] >= 6), p[0]) for p in pools]
        key = (sum(tod in m["tod"] for m in picks), min(m["s"] for m in picks))
        if not best or key > best[0]:
            best = (key, picks)
    return best[1]


# ---------- the Mac side: making a reel ----------
def clip(m, out):
    raw = WORK / f"{out.stem}_raw.mp4"
    a, b = max(0, m["t"] - 2), m["t"] + CLIP + 1
    subprocess.run(["yt-dlp", *YT, "-q", "-f", FMT, "--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts",
                    "-o", str(raw), f"https://www.youtube.com/watch?v={m['vid']}"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-t", str(CLIP), "-an", "-vf",
                    f"scale={W}:{PH}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{PH},setsar=1,fps=30",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out)], check=True)
    raw.unlink(missing_ok=True)


def verify(part, topic):
    """The AI checks 3 frames of the downloaded clip: all third person and clearly the theme (5+)."""
    shots = []
    for i, t in enumerate((0.5, CLIP / 2, CLIP - 0.6)):
        f = WORK / f"{part.stem}_v{i}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(part), "-frames:v", "1", "-vf", "scale=-2:360", str(f)], check=True)
        shots.append(f)
    sc = ask_scores(shots, topic)
    for f in shots:
        f.unlink(missing_ok=True)
    return all(s >= 5 and "3" in cam for s, _, cam in sc), sc


def font(name, size):
    from PIL import ImageFont
    for f in [FONTS / name, Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")]:
        try:
            return ImageFont.truetype(str(f), size)
        except OSError:
            continue
    return ImageFont.load_default()


def overlay(out):
    """Design 1 (approved Dec 24): the brand wordmark band on top, brush numerals and Bebas years, sunset stripes between panels."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, HB), fill=BAND + (255,))
    size = 112
    brush = font("kaushan-script-latin-400-normal.ttf", size)
    t, cx, cy = "GTA Evolution", W // 2, 140
    for k, c in enumerate(STRIPES):
        d.rounded_rectangle((cx - 360, cy + 14 + k * 18, cx + 360, cy + 26 + k * 18), 6, fill=c + (255,))
    x, y = cx - d.textlength(t, font=brush) / 2, cy - size * 0.72
    d.text((x + 8, y + 8), t, font=brush, fill=PURPLE + (255,), stroke_width=2, stroke_fill=PURPLE + (255,))
    d.text((x, y), t, font=brush, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(255, 255, 255, 255))
    num, year = font("kaushan-script-latin-400-normal.ttf", 120), font("bebas-neue-latin-400-normal.ttf", 58)
    for i, (_, roman, yr) in enumerate(GAMES):
        top = HB + i * PH
        if i:
            for k, c in enumerate(STRIPES):
                d.rectangle((0, top - 6 + k * 4, W, top - 2 + k * 4), fill=c + (255,))
        d.text((42 + 6, top + 16 + 6), roman, font=num, fill=PURPLE + (255,))
        d.text((42, top + 16), roman, font=num, fill=(255, 255, 255, 255))
        d.text((50, top + 170), yr, font=year, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255))
    im.save(out)


def music():
    from engine.render import load_music_lib
    lib = load_music_lib()
    have = {f.name for f in (ROOT / "video" / "public" / "music").glob("*.mp3")}
    pool = [k for k, v in lib.items() if k in have and set(v.get("pool", [])) & {"gta", "hype"}] or [k for k in lib if k in have]
    name = random.choice(pool)
    return name, float(lib[name].get("start", 0))


def stack(parts, track, start, out):
    lab = WORK / "overlay.png"
    overlay(lab)
    fc = (f"color=c=0x14081E:s={W}x1920:r=30:d={CLIP}[bg];[0:v][1:v][2:v]vstack=inputs=3[s];[bg][s]overlay=0:{HB}[b];"
          f"[b][3:v]overlay=0:0[v];[4:a]volume=0.5,afade=t=out:st={CLIP - 1:.1f}:d=1[a]")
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


def make_one(st, topic):
    """One reel for this theme, or None when a game has no usable moment left (after scanning more videos)."""
    label, emoji, _, _ = TOPICS[topic]
    parts, chosen = [], []
    for g, _, _ in GAMES:                                    # every game's pool first: the first pick looks at all 3
        while len(fresh(st, topic, g)) < 2 and scan(st, topic, g):
            save_stock(st)
        if not fresh(st, topic, g):
            print(f"      {topic}: no usable {g} moment left")
            return None
    for gi, (g, roman, _) in enumerate(GAMES):
        part = WORK / f"{topic}_{roman}.mp4"
        for _ in range(8):                                   # moments to try for this game
            while len(fresh(st, topic, g)) < 2 and scan(st, topic, g):
                save_stock(st)
            if gi == 0:                                      # the first game sets the time of day (pick looks at all 3 pools)
                mine = pick(st, topic)
                m = mine[0] if mine else None
            else:                                            # the others match it when they have a 6+ moment at that time
                pool = fresh(st, topic, g)
                m = next((x for x in pool if chosen[0]["tod"] in x["tod"] and x["s"] >= 6), pool[0] if pool else None)
            if not m:
                print(f"      {topic}: no usable {g} moment left")
                return None
            spend(st, m)                                     # spent whatever happens: never tried twice
            try:
                clip(m, part)
            except subprocess.CalledProcessError:
                continue
            ok, sc = verify(part, topic)
            if ok:
                chosen.append(m)
                parts.append(part)
                break
            print(f"      {g}: clip failed the check {[(int(s), c) for s, _, c in sc]}, next moment")
        else:
            return None
    track, start = music()
    n = sum(1 for r in st["made"] if r["key"] == topic) + 1
    name = f"evo_{topic}_{n}_{datetime.now():%Y%m%d%H%M}.mp4"
    final = WORK / name
    stack(parts, track, start, final)
    for p in parts:
        p.unlink(missing_ok=True)
    upload_asset(final)
    final.unlink(missing_ok=True)
    return {"v": 2, "key": topic, "n": n, "file": name, "label": label, "emoji": emoji, "music": track,
            "credits": ", ".join(dict.fromkeys(f"{m['ch'].strip()} on YouTube" for m in chosen if m.get("ch"))),
            "tod": [m["tod"] for m in chosen], "scores": [m["s"] for m in chosen], "made": date.today().isoformat(),
            "sources": [{"game": g, "video": m["vid"], "t": m["t"]} for (g, _, _), m in zip(GAMES, chosen)]}


def make_many(n, only=None):
    WORK.mkdir(parents=True, exist_ok=True)
    st = load_stock()
    dead = set()                                             # themes with no usable moment left this run
    made = 0
    while made < n:
        counts = Counter(r["key"] for r in st["made"])
        todo = [k for k in (only or TOPICS) if k not in dead]
        if not todo:
            break
        topic = min(todo, key=lambda k: (counts[k], random.random()))       # the theme with the fewest reels goes next
        print(f"\n   {topic.upper()} #{counts[topic] + 1}")
        try:
            r = make_one(st, topic)
        except RuntimeError as e:
            if "no scores" in str(e):
                save_stock(st)
                raise
            print(f"      {topic} failed: {str(e)[:300]}")
            r = None
        except Exception as e:
            print(f"      {topic} failed: {str(e)[:300]}")
            r = None
        if r:
            st["made"].append(r)
            made += 1
            print(f"      -> {r['file']} (scores {r['scores']}, {r['tod']})  [{made}/{n} this run, {len(st['made'])} in stock]")
        else:
            dead.add(topic)
        save_stock(st)
    print(f"\n   {made} new reels this run, {len(st['made'])} made in total, {len(waiting())} waiting to post")


# ---------- the pipeline side ----------
def make(dry=False, today=None):
    """The oldest waiting reel whose theme hasn't posted in GAP_DAYS days: media/evo__<theme>_<n>/final.mp4 plus its upload files."""
    import requests
    today = today or date.today()
    st = load_state()
    left = waiting()
    if not left:
        raise RuntimeError("no GTA Evolution reels in stock (run python -m engine.evolution --make 300 on the Mac)")
    cutoff = (today - timedelta(days=GAP_DAYS)).isoformat()
    ready = [r for r in left if st["last"].get(r["key"], "0000") <= cutoff]
    if not ready:
        raise RuntimeError(f"every waiting GTA Evolution reel's theme posted in the last {GAP_DAYS} days")
    r = ready[0]
    topic = f"evo__{r['key']}_{r['n']}"
    title = f"GTA 6 vs GTA 5 vs GTA 4: {r['label']} {r['emoji']}" + (f" Pt. {r['n']}" if r["n"] > 1 else "")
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
    st["used"] = st["used"] + [r["file"]]
    st["last"][r["key"]] = today.isoformat()
    if len(left) - 1 < LOW and st.get("warned") != today.isoformat():
        from engine.texts import warn
        warn(f"⚠️ Only {len(left) - 1} GTA Evolution reels left. On the Mac: python -m engine.evolution --make 300")
        st["warned"] = today.isoformat()
    STATE.write_text(json.dumps(st, indent=2) + "\n")
    from engine import subjects
    subjects.add("evo", f"what {r['label'].lower()} looks like in GTA IV vs GTA V vs GTA VI")
    return topic, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--make", type=int, help="make up to this many new reels (on the Mac)")
    ap.add_argument("--only", nargs="*", choices=list(TOPICS))
    ap.add_argument("--left", action="store_true")
    a = ap.parse_args()
    if a.make:
        make_many(a.make, a.only)
    else:
        print(f"{len(waiting())} GTA Evolution reels waiting to post")
