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
            checks 3 frames of a small copy of the 13 s around it, then downloads it and checks again: all clean (no added graphics or
            logos), third person, clearly the theme and at the reel's time of day (the same for all 3 panels), or that moment is thrown out and the next one is tried. Then the 3 clips are stacked under the
            wordmark with music, uploaded to the repo's "evolution" release and listed in data/evo_stock.json (only the Mac writes
            that file, so it never conflicts with the pipeline). Scores are saved, so later runs mostly just download clips.
            Travel-proof: no internet means it waits and carries on; the stock is pushed to GitHub after every reel; a Telegram
            message when the run stops.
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
import socket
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
YT = ["--cookies-from-browser", "chrome", "--js-runtimes", "deno", "--no-warnings"]
FMT = "bv*[height<=1080][dynamic_range=SDR][ext=mp4]/bv*[height<=1080][dynamic_range=SDR]/bv*[height<=1080]"
GAMES = [("GTA 6", "VI", "2026"), ("GTA 5", "V", "2013"), ("GTA 4", "IV", "2008")]
ROMAN = {"GTA 6": "GTA VI", "GTA 5": "GTA V", "GTA 4": "GTA IV"}
# the title must name its game (Dec 24: San Andreas, Vice City 2002, Assetto Corsa, SimCity... slipped in) and no other game or map
NAME = {"GTA 6": r"\b(gta ?(6|vi)|grand theft auto (6|vi))\b",
        "GTA 5": r"\b(gta ?(5|v)|grand theft auto (5|v)|gta online)\b",
        "GTA 4": r"\b(gta ?(4|iv)|grand theft auto (4|iv))\b"}
PLACES = {"GTA 6": r"los santos|liberty city|san andreas", "GTA 5": r"liberty city|vice city|leonida",
          "GTA 4": r"los santos|vice city|leonida|san andreas"}
BAD = re.compile(r"mod|reshade|ray ?trac|remaster|realistic|enb|naturalvision|graphics|rtx|redux|enhanced|next gen|ps5|xbox series|"
                 r"trailer|leak|vs|comparison|walkthrough|mission|story|ending|kill|shoot|rampage|gun|war|murder|pov|first person|cockpit|"
                 r"\bsa\b|san andreas|ps2|definitive|trilogy|\brp\b|roleplay|fivem|lspdfr|assetto|forza|beamng|minecraft|simcity|"
                 r"skylines|cyberpunk|red dead|rdr|watch ?dogs|mafia|saints row|countdown|top \d|best cars|every car|tested|review|tier|"
                 r"rank|lap time|speed test|stunt|compilation|challenge|without|can you|explained|essay|\blying|forgot|still (fun|worth)|"
                 r"best way|things|restored|removed|secret|easter egg|chaos|zombie|flood|lore|\bi (solo|finished|beat)|natural ?vision|evolved|"
                 r"fusion|lemming|simulator|tutorial|guide|how to|\btry\b|lspd|glitch|funny|fails|moments|\bmy\b|\byn\b", re.I)
# and it must look like a plain gameplay video
PLAIN = re.compile(r"no commentary|no talking|gameplay|free ?roam|ambien|relax|driv|walk|ride|riding|cruise|4k|60 ?fps|asmr|tour|explor|"
                   r"showcase|flight|flying|sail", re.I)
EVERY, SPAN, CLIP, FIRST = 40, 20 * 60, 13.0, 5 * 60     # frame step, minutes scanned, clip length, the quick first look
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


# ---------- travel-proof: no internet means wait, never a burnt moment or a dead theme ----------
def online():
    for host in ("www.youtube.com", "api.github.com"):
        try:
            socket.create_connection((host, 443), timeout=5).close()
            return True
        except OSError:
            continue
    return False


def wait_online():
    if online():
        return
    print("      no internet, waiting (it carries on by itself)...", flush=True)
    while not online():
        time.sleep(30)
    print("      back online", flush=True)


def net(cmd, **kw):
    """Runs a download command; if it fails because the internet is gone, waits for it and runs it again."""
    while True:
        wait_online()
        try:
            return subprocess.run(cmd, check=True, **kw)
        except subprocess.CalledProcessError:
            if online():
                raise
            wait_online()


def sh(*a):
    return net(list(a), text=True, capture_output=True).stdout


def push_stock():
    """Saves data/evo_stock.json to GitHub after every reel, so nothing is lost if the laptop closes. Skipped quietly when offline."""
    if not online():
        return
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    git("add", "data/evo_stock.json")
    if git("diff", "--cached", "--quiet").returncode == 0:
        return
    git("commit", "-m", "evolution stock")
    r = git("pull", "--rebase", "--autostash")
    r = r if r.returncode else git("push")
    if r.returncode:
        print(f"      stock not pushed yet ({(r.stderr or '').strip()[:120]}), next reel tries again")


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
    return [r for r in load_stock()["made"] if r["file"] not in used and not r.get("bad")]


# Dec 24 review: a GTA IV panel from an edited car-review video, a GTA V panel with a bird instead of a motorcycle
BANNED = {"evo_sportscar_1_202612240147.mp4", "evo_motorcycle_1_202612240901.mp4"}


def clean_up(st):
    """Once per run: bans the reels above, then checks every video already used against today's title rules (San Andreas, Vice City
    2002, mods, car reviews...). Bad videos leave the pools and free their scan slot; a made reel with one is marked bad (never posts)."""
    titles = st.setdefault("titles", {})
    vids = {m["vid"] for t in st["pool"].values() for p in t.values() for m in p}
    vids |= {s["video"] for r in st["made"] for s in r.get("sources", [])}
    vids |= {v for t in st["scanned"].values() for p in t.values() for v in p if not v.startswith("none")}
    todo = sorted(v for v in vids if v not in titles)
    for i in range(0, len(todo), 40):
        wait_online()
        r = subprocess.run(["yt-dlp", *YT, "--ignore-errors", "--skip-download", "--print", "%(id)s\t%(title)s",
                            *[f"https://www.youtube.com/watch?v={v}" for v in todo[i:i + 40]]], text=True, capture_output=True)
        for line in r.stdout.splitlines():
            v, _, t = line.partition("\t")
            titles[v] = t
    bad_vids = set()
    for topic, per in st["pool"].items():
        for g, pool in per.items():
            keep = [m for m in pool if ok_title(g, titles.get(m["vid"], m.get("title", "")))]
            bad_vids |= {m["vid"] for m in pool} - {m["vid"] for m in keep}
            per[g] = keep
    for per in st["scanned"].values():
        for g, seen in per.items():
            gone = [v for v in seen if not v.startswith("none") and v in titles and not ok_title(g, titles[v])]
            bad_vids |= set(gone)
            per[g] = [v for v in seen if v not in gone]
    n = 0
    for r in st["made"]:
        if not r.get("bad") and (r["file"] in BANNED or any(not ok_title(s["game"], titles.get(s["video"], "")) for s in r.get("sources", []))):
            r["bad"] = True
            n += 1
    print(f"   clean-up: {len(bad_vids)} wrong videos dropped, {n} reels marked bad (never post)")


# ---------- the Mac side: finding and scoring moments ----------
def ok_title(game, title):
    """Names its game, no other game, map, mod or edited format."""
    others = [NAME[g] for g in NAME if g != game]
    return bool(re.search(NAME[game], title, re.I)) and not any(re.search(o, title, re.I) for o in others) \
        and not re.search(PLACES[game], title, re.I) and not BAD.search(title) and bool(PLAIN.search(title))


def find_video(game, topic, skip=()):
    """The first clean long video over a few searches. (id, duration, title, channel) or None."""
    base = TOPICS[topic][2]
    short = base.split(" no ")[0]
    for q in (f"{game} {base}", f"{ROMAN[game]} {base}", f"{game} {short} no commentary", f"{game} {short}"):
        out = sh("yt-dlp", *YT, "--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(channel)s\t%(title)s", f"ytsearch20:{q}")
        for line in out.splitlines():
            vid, dur, ch, title = (line.split("\t") + ["", "", "", ""])[:4]
            if vid in skip or dur in ("", "NA") or float(dur) < 6 * 60 or not ok_title(game, title):
                continue
            return vid, float(dur), title, ch
    return None


LOW_FMT = "bv*[height<=360][ext=mp4]/bv*[height<=360]/wv*"


def low_copy(vid, a, b, out):
    net(["yt-dlp", *YT, "-q", "-f", LOW_FMT, "--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts",
                    "-o", str(out), f"https://www.youtube.com/watch?v={vid}"])


def frames(vid, a, b, tag):
    """A small 360p copy of seconds a to b, then a frame every EVERY seconds from it."""
    low = WORK / f"{tag}_low.mp4"
    low_copy(vid, a, b, low)
    out = []
    for t in range(0, b - a - 15, EVERY):
        f = WORK / f"{tag}_{t}.jpg"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(low), "-frames:v", "1", "-vf", "scale=-2:360", str(f)])
        if r.returncode == 0 and f.exists():
            out.append((a + t, f))
    low.unlink(missing_ok=True)
    if not out:
        raise RuntimeError("no frames came down: open youtube.com in Chrome (logged in) and run again")
    return out


def ask_scores(images, topic):
    """[(score 0-10, "day"/"night", "1st"/"3rd", "clean"/"edit")] for jpg paths, one call. Stops at once if the AI gives no scores."""
    import anthropic
    content = []
    for k, f in enumerate(images):
        content += [{"type": "text", "text": f"frame {k}"},
                    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(Path(f).read_bytes()).decode()}}]
    content.append({"type": "text", "text": f"For each frame: a score 0 to 10 for how clearly and beautifully it shows: {TOPICS[topic][3]}. "
                    "Be strict: at most 2 if that is not clearly the main subject of the frame. "
                    "Plain gameplay only: 0 for menus, maps, loading or black screens, cutscene subtitles, big text, webcams, guns, "
                    "blood or violence. Also day or night, the camera: 1st (first person or inside the car) or 3rd (behind or "
                    "around the character or car), and clean or edit: edit if the video maker added anything on screen (titles, stats, "
                    "lap times, speed, split screen, picture in picture, borders, a channel logo or watermark in a corner); the game's "
                    'own minimap and HUD are fine. Answer with one JSON object only, e.g. '
                    '{"0": [7, "day", "3rd", "clean"], "1": [0, "night", "1st", "edit"]}.'})
    while True:
        wait_online()
        try:
            r = anthropic.Anthropic().messages.create(model=CLAUDE_FAST, max_tokens=2000, messages=[{"role": "user", "content": content}])
            break
        except (anthropic.APIConnectionError, anthropic.APITimeoutError):
            if online():
                raise
            wait_online()
    txt = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        raise RuntimeError(f"the AI gave no scores (stop: {r.stop_reason}, text: {txt[:200]!r})")
    got = {re.sub(r"\D", "", str(k)): v for k, v in json.loads(m.group(0)).items()}
    out = []
    for k in range(len(images)):
        v = got.get(str(k)) or [0, "day", "1st", "edit"]
        try:
            out.append((float(v[0] or 0), str(v[1]).lower(), str(v[2]).lower(), str(v[3]).lower()))
        except (TypeError, ValueError, IndexError):
            out.append((0.0, "day", "1st", "edit"))
    return out


def good(s, cam, clean):
    return s >= 5 and "3" in cam and clean.startswith("clean")


def scan(st, topic, game):
    """Scans one more video for this theme and game; adds its good, clean, third-person moments (5+) to the pool. A quick look at the
    first 5 minutes first: nothing close to the theme there (all under 3) and the rest is skipped. False if none left to scan."""
    seen = st["scanned"].setdefault(topic, {}).setdefault(game, [])
    if len(seen) >= MAX_VIDEOS:
        return False
    found = find_video(game, topic, seen)
    if not found:
        seen.append(f"none{len(seen)}")                   # count the empty search so it isn't retried forever
        return False
    vid, dur, title, ch = found
    end = int(min(dur, SPAN))
    tag = f"{topic}_{game[-1]}"
    shots, scores = [], []
    for a, b in ((0, min(end, FIRST)), (FIRST, end)):
        if a >= b - 30:
            continue
        try:
            got = frames(vid, a, b, tag)
        except subprocess.CalledProcessError:          # age-restricted, private, removed...: skip this video, next one
            print(f"      {game}: can't download \"{title[:50]}\", skipped")
            seen.append(vid)
            return True
        for i in range(0, len(got), 8):
            scores += ask_scores([f for _, f in got[i:i + 8]], topic)
        for _, f in got:
            f.unlink(missing_ok=True)
        shots += got
        if a == 0 and max((s for s, *_ in scores), default=0) < 3:
            break                                         # nothing close to the theme in the first 5 minutes
    seen.append(vid)                                      # counted only once it really came down
    pool = st["pool"].setdefault(topic, {}).setdefault(game, [])
    ok = [{"vid": vid, "t": t, "s": s, "tod": tod, "ch": ch, "title": title}
          for (t, _), (s, tod, cam, clean) in zip(shots, scores) if good(s, cam, clean)]
    pool += ok
    print(f"      {game}: scanned \"{title[:50]}\": {len(ok)} good moments (best {max([g['s'] for g in ok], default=0):.0f}/10)")
    return True


def is_spent(st, m):
    return any(abs(t - m["t"]) < NEAR for t in st["spent"].get(m["vid"], []))


def spend(st, m):
    st["spent"].setdefault(m["vid"], []).append(m["t"])


def fresh(st, topic, game):
    return sorted((m for m in st["pool"].get(topic, {}).get(game, []) if not is_spent(st, m)), key=lambda m: -m["s"])


def at(st, topic, game, tod):
    return [m for m in fresh(st, topic, game) if tod in m["tod"]]


def tod_order(st, topic):
    """Day or night first: the one where the weakest game's best moment is strongest."""
    def key(tod):
        return min((at(st, topic, g, tod) or [{"s": 0}])[0]["s"] for g, _, _ in GAMES)
    return sorted(("day", "night"), key=key, reverse=True)


# ---------- the Mac side: making a reel ----------
def window(m):
    """The clip is centered on the scored frame."""
    a = max(0, int(m["t"] - CLIP / 2))
    return a, a + int(CLIP) + 1


def precheck(m, topic, tod):
    """The 3 check frames from a small 360p copy of the window first: a bad moment costs seconds, not a full-quality download."""
    a, b = window(m)
    low = WORK / "pre_low.mp4"
    low_copy(m["vid"], a, b, low)
    try:
        return verify(low, topic, tod)
    finally:
        low.unlink(missing_ok=True)


def clip(m, out):
    raw = WORK / f"{out.stem}_raw.mp4"
    a, b = window(m)
    net(["yt-dlp", *YT, "-q", "-f", FMT, "--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts",
         "-o", str(raw), f"https://www.youtube.com/watch?v={m['vid']}"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-t", str(CLIP), "-an", "-vf",
                    f"scale={W}:{PH}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{PH},setsar=1,fps=30",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out)], check=True)
    raw.unlink(missing_ok=True)


def verify(part, topic, tod):
    """The AI checks 3 frames of the clip: all clean, third person and clearly the theme (5+), at least 2 at the reel's time of day."""
    shots = []
    for i, t in enumerate((0.5, CLIP / 2, CLIP - 0.6)):
        f = WORK / f"{part.stem}_v{i}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(part), "-frames:v", "1", "-vf", "scale=-2:360", str(f)], check=True)
        shots.append(f)
    sc = ask_scores(shots, topic)
    for f in shots:
        f.unlink(missing_ok=True)
    ok = all(good(s, cam, clean) for s, _, cam, clean in sc) and sum(tod in t for _, t, _, _ in sc) >= 2
    return ok, sc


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


def try_tod(st, topic, tod):
    """A clip per game, all at this time of day. (parts, moments) or None."""
    parts, chosen = [], []
    for gi, (g, roman, _) in enumerate(GAMES):
        part = WORK / f"{topic}_{roman}.mp4"
        for _ in range(8):                                   # moments to try for this game
            while not at(st, topic, g, tod) and scan(st, topic, g):
                save_stock(st)
            pool = at(st, topic, g, tod)
            if not pool:
                print(f"      {topic}: no {tod} {g} moment left")
                break
            m = pool[0]
            spend(st, m)                                     # spent whatever happens: never tried twice
            try:
                ok, sc = precheck(m, topic, tod)
                if ok:
                    clip(m, part)
                    ok, sc = verify(part, topic, tod)
            except subprocess.CalledProcessError:
                continue
            if ok:
                chosen.append(m)
                parts.append(part)
                break
            print(f"      {g}: clip failed the check {[(int(s), t, c, e) for s, t, c, e in sc]}, next moment")
        if len(chosen) <= gi:                                # this game found nothing at this time of day
            for p in parts:
                p.unlink(missing_ok=True)
            return None
    return parts, chosen


def make_one(st, topic):
    """One reel for this theme (the same time of day in all 3 panels), or None when no time of day works for all 3 games."""
    label, emoji, _, _ = TOPICS[topic]
    for g, _, _ in GAMES:                                    # every game's pool first, so day or night is picked on all 3
        while len(fresh(st, topic, g)) < 2 and scan(st, topic, g):
            save_stock(st)
        if not fresh(st, topic, g):
            print(f"      {topic}: no usable {g} moment left")
            return None
    for tod in tod_order(st, topic):
        got = try_tod(st, topic, tod)
        if got:
            break
    else:
        return None
    parts, chosen = got
    track, start = music()
    n = sum(1 for r in st["made"] if r["key"] == topic and not r.get("bad")) + 1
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
    made, why = 0, "every theme is used up for now"
    try:
        clean_up(st)
        save_stock(st)
        dead = set()                                         # themes with no usable moment left this run
        while made < n:
            counts = Counter(r["key"] for r in st["made"] if not r.get("bad"))
            todo = [k for k in (only or TOPICS) if k not in dead]
            if not todo:
                break
            topic = min(todo, key=lambda k: (counts[k], random.random()))      # the theme with the fewest reels goes next
            print(f"\n   {topic.upper()} #{counts[topic] + 1}")
            try:
                r = make_one(st, topic)
            except RuntimeError as e:
                if "no scores" in str(e) or "no frames" in str(e):
                    raise
                print(f"      {topic} failed: {str(e)[:300]}")
                r = None
            except (KeyboardInterrupt, SystemExit):
                raise
            except Exception as e:
                print(f"      {topic} failed: {str(e)[:300]}")
                r = None
            if r:
                st["made"].append(r)
                made += 1
                print(f"      -> {r['file']} (scores {r['scores']}, {r['tod']})  [{made}/{n} this run]")
            else:
                dead.add(topic)
            save_stock(st)
            if r:
                push_stock()
        if made >= n:
            why = f"it made the {n} asked for"
    except KeyboardInterrupt:
        why = "you stopped it"
    except Exception as e:
        why = f"it crashed: {str(e)[:200]}"
    finally:
        save_stock(st)
        push_stock()
        left = len(waiting())
        msg = f"GTA Evolution run stopped ({why}): {made} new reels, {left} waiting to post."
        print(f"\n   {msg}")
        from engine.texts import warn
        warn(("🎬 " if made else "⚠️ ") + msg)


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
        "platforms": ["youtube", "tiktok", "instagram"],          # Dec 25: not on Facebook (stitched clips count as unoriginal there)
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
