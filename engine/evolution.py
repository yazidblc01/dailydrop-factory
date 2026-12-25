"""GTA Evolution (Dec 24 2026): GTA VI vs GTA V vs GTA IV, the same kind of scene stacked in 3 panels (VI 2026 on top) under the
brand wordmark ("GTA Evolution" in brush script on the sunset stripes, like A Vice City Story). The most viewed GTA Shorts format
on YouTube right now (28M, 18M, 5M, 4M views for side-by-side comparisons).

v2 (Dec 24): many reels per theme. Watching the graphics jump never gets old, so a theme comes back with new moments, never the
same clip moment twice and never the same theme within 7 days.

Made ahead on the Mac (YouTube blocks downloads from GitHub's servers), posted from the stock by the pipeline:

  Mac:      python -m engine.evolution --make 120      (runs until it has made 120 reels or every theme is used up)
            v3 (Dec 25), the fast way. To find moments it no longer downloads videos: it reads YouTube's own preview pictures (the
            tiny images on the seek bar, one small file for the whole video), and the AI tags up to 60 of them with ALL the themes
            they show, so one video feeds many themes. Themes take turns (the one with the fewest reels goes next). A reel takes the
            best unused moment per game, all 3 at the same time of day, the 3 games searched at the same time. Each 13 s clip is
            downloaded once, and 3 of its frames are checked (no added graphics or logos, third person, clearly the theme, right
            time of day), or the next moment is tried. Then the clips are stacked under the wordmark with music, uploaded to the
            repo's "evolution" release and listed in data/evo_stock.json (only the Mac writes that file).
            Nothing can hang: every download has a time limit. No internet means it waits and carries on. The stock is pushed to
            GitHub after every reel, and Telegram says when the run stops.
  Pipeline: make() posts a waiting reel whose theme hasn't posted in 7 days (matching day or night first, then the 13 s ones) (data/evolution.json, only the pipeline writes
            it). Under 4 reels left: one Telegram warning a day.

    python -m engine.evolution --make 120                 make up to 120 reels
    python -m engine.evolution --make 2 --only rain       just that theme
    python -m engine.evolution --left                     how many reels are waiting
"""
import argparse
import base64
import io
import json
import os
import random
import re
import signal
import socket
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

from config import CLAUDE_FAST, DATA_DIR, MEDIA_DIR

ROOT = Path(__file__).resolve().parent.parent
STOCK = DATA_DIR / "evo_stock.json"          # written by the Mac only
STATE = DATA_DIR / "evolution.json"          # written by the pipeline only: {"used": [file, ...], "last": {theme: date}, "warned": date}
WORK = MEDIA_DIR / "evolution"
REPO, TAG = "yazidblc01/dailydrop-factory", "evolution"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{{}}"
LOW, GAP_DAYS, MAX_VIDEOS, NEAR = 4, 7, 5, 60     # warning level, days between two reels of a theme, searches per game per theme, seconds
YT = ["--js-runtimes", "deno", "--no-warnings"]
COOKIES = ["--cookies-from-browser", "chrome"]    # only when YouTube asks "are you a bot?"
FMT = "bv*[height<=1080][dynamic_range=SDR][ext=mp4]/bv*[height<=1080][dynamic_range=SDR]/bv*[height<=1080]"
GAMES = [("GTA 6", "VI", "2026"), ("GTA 5", "V", "2013"), ("GTA 4", "IV", "2008")]
ROMAN = {"GTA 6": "GTA VI", "GTA 5": "GTA V", "GTA 4": "GTA IV"}
# the title must name its game (Dec 24: San Andreas, Vice City 2002, Assetto Corsa, SimCity... slipped in) and no other game or map
NAME = {"GTA 6": r"\b(gta ?(6|vi)|grand theft auto (6|vi))\b",
        "GTA 5": r"\b(gta ?(5|v)|grand theft auto (5|v)|gta online)\b",
        "GTA 4": r"\b(gta ?(4|iv)|grand theft auto (4|iv))\b"}
PLACES = {"GTA 6": r"los santos|liberty city|san andreas", "GTA 5": r"liberty city|vice city|leonida",
          "GTA 4": r"los santos|vice city|leonida|san andreas"}
# whole words only (Dec 25: "rank" was blocking FRANKfort Avenue Bus Route, "lore" explore, "war" towards, "mod" modern...)
BAD = re.compile(r"\b(mod|mods|modded|modding|reshade|ray ?trac\w*|remaster\w*|realistic|realism|enb|natural ?vision|graphics?|rtx|redux|enhanced|"
                 r"evolved|next.?gen|ps5|ps2|xbox series|trailers?|leak\w*|vs|versus|comparison|compared|walkt\w*|missions?|story|endings?|"
                 r"kill\w*|shoot\w*|shot|rampage|guns?|gunfight|war|wars|murder\w*|pov|first.?person|cockpit|sa|san andreas|definitive|trilogy|"
                 r"rp|roleplay\w*|fivem|lspd\w*|assetto|forza|beamng|minecraft|simcity|skylines|cyberpunk|red dead|rdr\d?|watch ?dogs|mafia|"
                 r"saints row|countdown|top \d+|best cars|every car|tested|reviews?|tier|rank|ranks|ranked|ranking|lap times?|speed test|stunts?|"
                 r"compilation|challenge|without|can you|explained|essay|lying|forgot|still fun|still worth|best way|things|restored|removed|"
                 r"secrets?|easter eggs?|chaos|zombies?|flood\w*|lore|i solo|i finished|i beat|fusion|lemmings?|simulator|tutorial|guide|"
                 r"how to|try|heists?|livestream|live stream|glitch\w*|funny|fails?|yn|reaction|news|rumou?rs?|podcast|theory)\b", re.I)
# these words mean a plain gameplay video: such titles go first (the AI looks at the pictures anyway, so it is not a must)
PLAIN = re.compile(r"no commentary|no talking|gameplay|free ?roam|ambien|relax|driv|walk|ride|riding|cruise|4k|60 ?fps|asmr|tour|explor|"
                   r"showcase|flight|flying|sail", re.I)
CLIP, STEP, PICS, BATCH = 13.0, 20, 60, 15     # clip length, seconds between two preview pictures, pictures per video, pictures per AI call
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


# what a title says when the video really is about the theme (default: the theme's own name). The first one is also searched on its own.
WORDS = {"night": "night", "sky": "sky|flying", "lighting": "sunny|lighting", "shadows": "sunny|day", "reflections": "rain|wet", "thunder": "thunder|storm|lightning",
         "skyscrapers": "skyscraper|downtown", "buildings": "city|building", "streets": "street", "trees": "nature|tree", "grass": "nature|grass|field",
         "docks": "docks|port|harbor|harbour", "industrial": "industrial|factory", "headlights": "night driv|night", "alley": "alley",
         "rooftop": "rooftop|roof", "sand": "beach|desert|sand", "mountains": "mountain|chiliad|kalaga|hill", "police": "police|cop",
         "firetruck": "fire truck|firetruck|fire engine|firefighter", "taxi": "taxi|cab", "bus": "bus", "helicopter": "helicopter|heli|chopper",
         "plane": "plane|jet|flight|airplane", "boat": "boat|jet ski|yacht", "motorcycle": "motorcycle|motorbike|bike|biker", "sportscar": "supercar|sports car",
         "cars": "car|driving", "crash": "crash", "crowd": "busy street|crowd|walk", "walking": "walking|walk", "running": "running|run|jog",
         "swimming": "swimming|swim|diving", "waves": "waves|surf|beach", "sunrise": "sunrise|morning|dawn", "sunset": "sunset|dusk|golden hour",
         "fog": "fog|mist", "clouds": "cloud", "water": "water|boat", "bridge": "bridge", "traffic": "traffic", "beach": "beach"}


def words(topic):
    return WORDS.get(topic, topic.rstrip("s")).split("|")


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


class Skip(Exception):
    """This video or moment can't be used: go on with the next one."""


class Stop(Exception):
    """Nothing will work until someone looks at it: end the run cleanly."""


STOPPING = threading.Event()
PROCS, LOCK = set(), threading.RLock()


def kill(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)              # the whole family: yt-dlp leaves its ffmpeg running otherwise
    except (ProcessLookupError, PermissionError):
        pass


def run(cmd, timeout):
    """Runs a command with a hard time limit. (code, stdout, stderr); code None = too slow, killed."""
    if STOPPING.is_set():
        raise KeyboardInterrupt
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True, errors="replace",
                         start_new_session=True)
    with LOCK:
        PROCS.add(p)
    try:
        out, err = p.communicate(timeout=timeout)
        if STOPPING.is_set():
            raise KeyboardInterrupt
        return p.returncode, out, err
    except subprocess.TimeoutExpired:
        kill(p)
        p.communicate()
        return None, "", "too slow"
    except BaseException:
        kill(p)
        raise
    finally:
        with LOCK:
            PROCS.discard(p)


BLOCKED = re.compile(r"not a bot|HTTP Error 429|too many requests|rate.?limit", re.I)


def ytdl(*args, timeout=120):
    """yt-dlp's output. No internet: waits and tries again. Blocked by YouTube: rests, then tries with the Chrome login."""
    blocks = 0
    while True:
        wait_online()
        code, out, err = run(["yt-dlp", *YT, *(COOKIES if blocks else []), *args], timeout)
        if code == 0:
            return out
        if BLOCKED.search(err):
            blocks += 1
            if blocks > 3:
                raise Stop("YouTube is blocking downloads for now, run it again in a few hours")
            print(f"      YouTube asks to slow down, resting {10 * blocks} min...", flush=True)
            if STOPPING.wait(600 * blocks):
                raise KeyboardInterrupt
            continue
        if not online():
            continue
        raise Skip(err.strip().splitlines()[-1][:120] if err.strip() else "download failed")


def ffmpeg(*args, timeout=180):
    code, _, err = run(["ffmpeg", "-v", "error", "-y", *map(str, args)], timeout)
    if code != 0:
        raise Skip("too slow" if code is None else f"ffmpeg: {' '.join(err.split())[:140]}")


def push_stock():
    """Saves data/evo_stock.json to GitHub after every reel, so nothing is lost if the laptop closes. Skipped quietly when offline."""
    if not online():
        return
    def git(*a):
        try:
            return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(a, 1, "", "git was too slow")
    git("add", "data/evo_stock.json")
    if git("diff", "--cached", "--quiet").returncode == 0:
        return
    git("commit", "-m", "evolution stock")
    r = git("pull", "--rebase", "--autostash")
    r = r if r.returncode else git("push")
    if r.returncode:
        print(f"      stock not pushed yet ({(r.stderr or '').strip()[:120]}), next reel tries again")


# what stays on this Mac (moments found, videos looked at): big, and only useful here, so it never goes to GitHub
POOL = WORK / "pool.json"
LOCAL = ("pool", "scanned", "looked", "tries", "titles", "branded")


def load_stock():
    st = json.loads(STOCK.read_text()) if STOCK.exists() else {}
    if POOL.exists():
        st.update(json.loads(POOL.read_text()))
    st["made"] = [r for r in st.get("made", []) if r.get("v") == 2]      # v1 reels (old design) never post
    for k in ("spent", *LOCAL):
        st.setdefault(k, {})
    return st


def save_stock(st):
    with LOCK:                                            # written aside then swapped in, so a kill never leaves half a file
        WORK.mkdir(parents=True, exist_ok=True)
        for f, d in ((POOL, {k: st[k] for k in LOCAL}), (STOCK, {k: v for k, v in st.items() if k not in LOCAL})):
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
            tmp.replace(f)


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
        _, out, _ = run(["yt-dlp", *YT, "--ignore-errors", "--skip-download", "--print", "%(id)s\t%(title)s",
                         *[f"https://www.youtube.com/watch?v={v}" for v in todo[i:i + 40]]], 400)
        for line in out.splitlines():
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
        if not r.get("bad") and (r["file"] in BANNED or any(titles.get(s["video"]) and not ok_title(s["game"], titles[s["video"]]) for s in r.get("sources", []))):
            r["bad"] = True
            n += 1
    print(f"   clean-up: {len(bad_vids)} wrong videos dropped, {n} reels marked bad (never post)")


# ---------- the Mac side: finding and scoring moments ----------
def ok_title(game, title):
    """Names its game, no other game, map, mod or edited format."""
    others = [NAME[g] for g in NAME if g != game]
    return bool(re.search(NAME[game], title, re.I)) and not any(re.search(o, title, re.I) for o in others) \
        and not re.search(PLACES[game], title, re.I) and not BAD.search(title)


SEARCHES = {}


def find_video(game, topic, skip=()):
    """The best video for this theme over a few searches: titles that name the theme first ("Bus Route | GTA IV"), then plain
    gameplay ones. (id, duration, title, channel) or None."""
    base = TOPICS[topic][2]
    short, word = base.split(" no ")[0], words(topic)[0]
    qs = list(dict.fromkeys((f"{game} {word}", f"{ROMAN[game]} {word}", f"{ROMAN[game]} {word} gameplay", f"{game} {short}", f"{game} {base}", f"{ROMAN[game]} {base}")))

    def search(q):
        if q not in SEARCHES:
            SEARCHES[q] = ytdl("--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(channel)s\t%(title)s", f"ytsearch25:{q}")
        return SEARCHES[q].splitlines()
    with ThreadPoolExecutor(2) as ex:
        lists = list(ex.map(search, qs))
    names = re.compile(r"\b(" + "|".join(words(topic)) + ")", re.I)
    best = None
    for lines in lists:
        for place, line in enumerate(lines):
            vid, dur, ch, title = (line.split("\t") + ["", "", "", ""])[:4]
            if vid in skip or dur in ("", "NA") or not 120 <= float(dur) <= 6 * 3600 or not ok_title(game, title):
                continue
            key = (bool(names.search(title)), bool(PLAIN.search(title)), -place)
            if not best or key > best[0]:
                best = (key, (vid, float(dur), title, ch))
    return best[1] if best else None


INFO = {}


def info(vid):
    """One YouTube lookup per video (kept 3 hours): its preview pictures, a small stream for checking and the sharp one for the clip."""
    got = INFO.get(vid)
    if got and time.time() - got["at"] < 3 * 3600:
        return got
    j = json.loads(ytdl("-j", f"https://www.youtube.com/watch?v={vid}", timeout=60))
    vs = [f for f in j.get("formats", []) if f.get("url") and f.get("vcodec") not in (None, "none") and f.get("height")
          and (f.get("dynamic_range") or "SDR") == "SDR" and str(f.get("protocol", "")).startswith(("http", "m3u8"))]

    def pick(top, fast):
        ok = [f for f in vs if f["height"] <= top] or vs
        return max(ok, key=lambda f: (f["height"], str(f["protocol"]).startswith("http"), str(f["vcodec"]).startswith("avc"), f.get("tbr") or 0)) if ok else None
    small = {k: (f or {}).get(k) for f in [pick(480, True)] for k in ("url", "http_headers", "height")}
    sharp = {k: (f or {}).get(k) for f in [pick(1080, False)] for k in ("url", "http_headers", "height")}
    sb = next((f for f in j.get("formats", []) if f.get("format_id") == "sb0"), None)
    got = {"at": time.time(), "dur": float(j.get("duration") or 0), "small": small, "sharp": sharp, "sb": sb}
    INFO[vid] = got
    return got


DIRECT = {"ok": 0, "bad": 0}                      # reading the streams directly: given up for the run if it only ever fails


def source(stream, t):
    head = "".join(f"{k}: {v}\r\n" for k, v in (stream.get("http_headers") or {}).items())
    return ["-rw_timeout", "20000000", "-headers", head, "-ss", f"{max(0, t):.2f}", "-i", stream["url"]]


def still(vid, t, out):
    """One frame of a video, read straight from YouTube's small stream (a couple of seconds, no download)."""
    ffmpeg(*source(info(vid)["small"], t), "-frames:v", "1", "-vf", "scale=-2:360", out, timeout=30)
    if not out.exists():
        raise Skip("no frame")
    return out


def stills(vid, times, tag_):
    if DIRECT["bad"] >= 4 and not DIRECT["ok"]:
        return None
    with ThreadPoolExecutor(3) as ex:
        jobs = [ex.submit(still, vid, t, WORK / f"{tag_}_s{i}.jpg") for i, t in enumerate(times)]
        try:
            out = [j.result() for j in jobs]
            DIRECT["ok"] += 1
            return out
        except Skip as e:
            DIRECT["bad"] += 1
            if DIRECT["bad"] in (1, 4):
                print(f"      quick frames did not work ({str(e)[:110]}), using the slower way")
            return None


def previews(vid):
    """YouTube's seek bar pictures for the whole video: [(seconds, jpeg bytes)], at least STEP s apart, at most PICS of them."""
    import requests
    from PIL import Image
    j, dur = info(vid)["sb"], info(vid)["dur"]
    if not j or not dur:
        raise Skip("no preview pictures")
    cols, rows = j["columns"], j["rows"]
    each = 1 / j["fps"] if j.get("fps") else j["fragments"][0]["duration"] / (cols * rows)
    total = min(int(dur / each), len(j["fragments"]) * cols * rows)
    want = [k for k in range(total) if 10 <= k * each <= dur - 15]
    gap = max(1, round(STEP / each), -(-len(want) // PICS))
    want = want[::gap]
    sheets = {}

    def get(n):
        for i in range(3):
            try:
                r = requests.get(j["fragments"][n]["url"], timeout=20)
                r.raise_for_status()
                return n, Image.open(io.BytesIO(r.content)).convert("RGB")
            except Exception:
                wait_online()
                time.sleep(1 + i)
        return n, None
    with ThreadPoolExecutor(6) as ex:
        sheets = dict(ex.map(get, sorted({k // (cols * rows) for k in want})))
    out = []
    w, h = j["width"], j["height"]
    for k in want:
        im = sheets.get(k // (cols * rows))
        x, y = (k % (cols * rows)) % cols * w, (k % (cols * rows)) // cols * h
        if im is None or x + w > im.width or y + h > im.height:
            continue
        b = io.BytesIO()
        im.crop((x, y, x + w, y + h)).save(b, "JPEG", quality=88)
        out.append((round(k * each), b.getvalue()))
    if not out:
        raise Skip("no preview pictures")
    return out


def ai(content, max_tokens):
    """The AI's answer as one JSON object (None if it isn't one). Waits when offline; a refused key or no credit ends the run."""
    import anthropic
    while True:
        if STOPPING.is_set():
            raise KeyboardInterrupt
        wait_online()
        try:
            r = anthropic.Anthropic(timeout=90, max_retries=4).messages.create(model=CLAUDE_FAST, max_tokens=max_tokens,
                                                                              messages=[{"role": "user", "content": content}])
            break
        except anthropic.APIConnectionError:
            if online():
                raise Skip("the AI did not answer")
        except anthropic.APIStatusError as e:
            if e.status_code in (400, 401, 403, 404):
                raise Stop(f"the AI refused the request: {str(e)[:160]}")
            raise Skip(f"the AI is busy ({e.status_code})")
    txt = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
    m = re.search(r"\{.*\}", txt, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def picture(data):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(data).decode()}}


def tag(pics):
    """Every theme each preview picture shows: [(seconds, "day"/"night", {theme: score})], only clean third-person gameplay."""
    themes = "\n".join(f"{k}: {v[3]}" for k, v in TOPICS.items())

    def one(part):
        content = []
        for k, (_, data) in enumerate(part):
            content += [{"type": "text", "text": f"frame {k}"}, picture(data)]
        content.append({"type": "text", "text": "These are small frames from a GTA gameplay video. Themes (key: what the frame must show):\n"
                        f"{themes}\n\nFor each frame, list the themes that are clearly a main subject of it, with a score 5 to 10 for how "
                        "clearly and beautifully it shows (at most 6 themes, be strict, only what you really see). "
                        "Leave a frame out completely if it is a menu, map, loading or black screen, cutscene with subtitles, first person or "
                        "inside a car, has a webcam, guns, blood or violence, or anything the video maker added (titles, stats, split screen, "
                        "borders, a logo). The game's own minimap and HUD are fine. d = day (sunrise and sunset too), n = night. "
                        'Answer with one JSON object only, e.g. {"0": ["d", {"beach": 8, "waves": 6}], "3": ["n", {"traffic": 7}]}. '
                        "{} if no frame is usable."})
        try:
            got = ai(content, 3000)
        except Skip:
            got = None
        if got is None:
            return None
        out = []
        for k, v in got.items():
            try:
                t = part[int(re.sub(r"\D", "", str(k)))][0]
                sc = {a: float(b) for a, b in v[1].items() if a in TOPICS and float(b) >= 5}
                if sc:
                    out.append((t, "night" if str(v[0]).lower().startswith("n") else "day", sc))
            except (ValueError, IndexError, TypeError, AttributeError, KeyError):
                continue
        return out
    parts = [pics[i:i + BATCH] for i in range(0, len(pics), BATCH)]
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, parts))
    if all(r is None for r in res):
        raise Skip("the AI gave no answer")
    return [x for r in res if r for x in r]


def ask_scores(images, topic):
    """[(score 0-10, "day"/"night", "1st"/"3rd", "clean"/"edit")] for jpg paths, one call."""
    content = []
    for k, f in enumerate(images):
        content += [{"type": "text", "text": f"frame {k}"},
                    picture(Path(f).read_bytes())]
    content.append({"type": "text", "text": f"For each frame: a score 0 to 10 for how clearly and beautifully it shows: {TOPICS[topic][3]}. "
                    "0 to 2 if you can't see it, 5 or 6 if it is clearly there, 8 to 10 if it is the main subject and looks great. "
                    "Plain gameplay only: 0 for menus, maps, loading or black screens, cutscene subtitles, big text, webcams, guns, "
                    "blood or violence. Also day or night, the camera: 1st (first person or inside the car) or 3rd (behind or "
                    "around the character or car), and clean or edit: edit if the video maker added anything on screen (titles, stats, "
                    "lap times, speed, split screen, picture in picture, borders, a channel logo or watermark in a corner); the game's "
                    'own minimap and HUD are fine. Answer with one JSON object only, e.g. '
                    '{"0": [7, "day", "3rd", "clean"], "1": [0, "night", "1st", "edit"]}.'})
    raw = ai(content, 2000)
    if raw is None:
        raise Skip("the AI gave no scores")
    got = {re.sub(r"\D", "", str(k)): v for k, v in raw.items()}
    out = []
    for k in range(len(images)):
        v = got.get(str(k)) or [0, "day", "1st", "edit"]
        try:
            out.append((float(v[0] or 0), str(v[1]).lower(), str(v[2]).lower(), str(v[3]).lower()))
        except (TypeError, ValueError, IndexError):
            out.append((0.0, "day", "1st", "edit"))
    return out


def branded(vid, game):
    """True when the video maker's logo, text or frame sits on the video (checked on 3 frames before anything else)."""
    dur = info(vid)["dur"]
    shots = stills(vid, [dur * x for x in (0.3, 0.5, 0.7)], f"b{game[-1]}")
    if not shots:
        return False
    content = []
    for k, f in enumerate(shots):
        content += [{"type": "text", "text": f"frame {k}"}, picture(f.read_bytes())]
        f.unlink(missing_ok=True)
    content.append({"type": "text", "text": "3 frames of one GTA gameplay video. Did the video maker add something that stays on screen: a channel logo or "
                    "watermark, a title, a webcam, borders, stats? The game's own HUD, minimap, money, wanted stars, subtitles and button hints do NOT "
                    'count. Answer with one JSON object only: {"added": true} or {"added": false}.'})
    return bool((ai(content, 100) or {}).get("added"))


def look(st, topic, game):
    """Looks through one more video (searched for this theme) and adds its moments to the pools of EVERY theme it shows.
    False when this theme and game are out of searches."""
    with LOCK:
        looked = st["looked"].setdefault(game, [])
        tries = st["tries"].setdefault(topic, {})
        if tries.get(game, 0) >= MAX_VIDEOS:
            return False
        tries[game] = tries.get(game, 0) + 1
    try:
        found = find_video(game, topic, looked)
    except Skip as e:
        print(f"      {game}: search failed ({e})")
        return True
    if not found:
        tries[game] = MAX_VIDEOS
        return False
    vid, _, title, ch = found
    t0 = time.time()
    try:
        if branded(vid, game):
            raise Skip("the video maker's logo or text is on it")
        tagged = tag(previews(vid))
    except Skip as e:
        looked.append(vid)
        print(f"      {game}: skipped \"{title[:45]}\" ({e})")
        return True
    with LOCK:
        looked.append(vid)
        st.setdefault("titles", {})[vid] = title
        n = Counter()
        for key in TOPICS:                                   # the 12 best of this video per theme are plenty
            best = sorted(((sc[key], t, tod) for t, tod, sc in tagged if key in sc), reverse=True)[:12]
            if best:
                st["pool"].setdefault(key, {}).setdefault(game, []).extend({"vid": vid, "t": t, "s": s, "tod": tod, "ch": ch} for s, t, tod in best)
                n[key] = len(best)
        save_stock(st)
    print(f"      {game}: \"{title[:45]}\": {sum(n.values())} moments for {len(n)} themes, {n[topic]} for {topic} ({time.time() - t0:.0f} s)", flush=True)
    return True


def is_spent(st, m):
    return m["vid"] in st["branded"] or any(abs(t - m["t"]) < NEAR for t in st["spent"].get(m["vid"], []))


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


PANEL = ("-an", "-vf", f"scale={W}:{PH}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{PH},setsar=1,fps=30",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p")


def clip(m, out):
    """The sharp 13 s clip, already cut to its panel: read straight from the stream, or through yt-dlp if that fails."""
    a, b = window(m)
    if DIRECT["ok"]:
        try:
            ffmpeg(*source(info(m["vid"])["sharp"], a), "-t", CLIP, *PANEL, out, timeout=90)
            if length(out) > CLIP - 0.5:
                return
        except Skip:
            pass
    raw = WORK / f"{out.stem}_raw.mp4"
    raw.unlink(missing_ok=True)
    try:
        ytdl("-q", "-f", FMT, "--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts", "--force-overwrites",
             "-o", str(raw), f"https://www.youtube.com/watch?v={m['vid']}", timeout=150)
        ffmpeg("-i", raw, "-t", CLIP, *PANEL, out)
    finally:
        for f in WORK.glob(f"{raw.stem}*"):
            f.unlink(missing_ok=True)


def length(f):
    code, out, _ = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], 20)
    try:
        return float(out)
    except ValueError:
        return 0.0


def judge(shots, topic, tod):
    """(verdict, scores) for 3 frames of a clip: "ok", "no", or "branded" (added graphics on at least 2 of the 3)."""
    sc = ask_scores(shots, topic)
    for f in shots:
        f.unlink(missing_ok=True)
    s = [x[0] for x in sc]
    if sum(x[3].startswith("edit") for x in sc) >= 2:
        return "branded", sc
    ok = (sum(s) / 3 >= 5 and min(s) >= 3 and sum(x >= 5 for x in s) >= 2      # the theme is there the whole time, clearly in most of it
          and all("3" in x[2] for x in sc) and sum(tod in x[1] for x in sc) >= 2)
    return "ok" if ok else "no", sc


def check_first(m, topic, tod, name):
    """The 3 frames read straight from YouTube, before any clip is downloaded. (verdict, scores), or None if that doesn't work here."""
    a, _ = window(m)
    shots = stills(m["vid"], [a + 0.5, a + CLIP / 2, a + CLIP - 0.6], name)
    return judge(shots, topic, tod) if shots else None


def verify(part, topic, tod):
    """The same check on a downloaded clip."""
    shots = []
    for i, t in enumerate((0.5, CLIP / 2, CLIP - 0.6)):
        f = WORK / f"{part.stem}_v{i}.jpg"
        ffmpeg("-ss", t, "-i", part, "-frames:v", "1", "-vf", "scale=-2:360", f)
        if not f.exists():
            raise Skip("the clip came out too short")
        shots.append(f)
    return judge(shots, topic, tod)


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
    ffmpeg(*sum([["-i", str(p)] for p in parts], []), "-i", str(lab),
                    "-ss", str(start), "-i", str(ROOT / "video" / "public" / "music" / track),
                    "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(CLIP), "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(out), timeout=300)


def upload_asset(f):
    err = ""
    for i in range(5):
        wait_online()
        if run(["gh", "release", "view", TAG, "-R", REPO], 60)[0]:
            run(["gh", "release", "create", TAG, "-R", REPO, "--title", "GTA Evolution reels", "--notes", "Made by engine/evolution.py on the Mac."], 60)
        code, _, err = run(["gh", "release", "upload", TAG, str(f), "-R", REPO, "--clobber"], 300)
        if code == 0:
            return
        print(f"      upload failed ({err.strip()[:120]}), retry {i + 1}/5")
        if STOPPING.wait(15 * (i + 1)):
            raise KeyboardInterrupt
    raise Stop(f"upload to GitHub failed 5 times: {err.strip()[:120]}")


def games_at_once(fn):
    """fn(game index) for the 3 games at the same time; the 3 results."""
    with ThreadPoolExecutor(3) as ex:
        jobs = [ex.submit(fn, i) for i in range(3)]
        try:
            return [j.result() for j in jobs]
        except BaseException as e:
            if isinstance(e, (KeyboardInterrupt, Stop)):
                stop_all()
            raise


def stop_all():
    STOPPING.set()
    with LOCK:
        for p in list(PROCS):
            kill(p)


def get_clip(st, topic, tod, gi):
    """The best unused moment of one game that passes the check: (file, moment) or None."""
    g, roman, _ = GAMES[gi]
    part = WORK / f"{topic}_{roman}.mp4"
    for _ in range(12):                                      # moments to try for this game
        while not at(st, topic, g, tod):
            if not look(st, topic, g):
                print(f"      {topic}: no {tod} {g} moment left")
                return None
        with LOCK:
            m = at(st, topic, g, tod)[0]
            spend(st, m)                                     # spent whatever happens: never tried twice
        t0 = time.time()
        try:
            got = check_first(m, topic, tod, part.stem)
            if not got or got[0] == "ok":
                clip(m, part)
                got = got or verify(part, topic, tod)
        except Skip as e:
            print(f"      {g}: moment skipped ({e}, {time.time() - t0:.0f} s)")
            continue
        verdict, sc = got
        if verdict == "ok":
            print(f"      {g}: clip ready ({time.time() - t0:.0f} s)", flush=True)
            return part, m
        if verdict == "branded":                             # a logo is on the whole video: none of its moments get tried again
            with LOCK:
                st["branded"][m["vid"]] = True
        print(f"      {g}: {'has added graphics, video dropped' if verdict == 'branded' else 'no good'} "
              f"{[(int(s), t, c, e) for s, t, c, e in sc]}, next moment ({time.time() - t0:.0f} s)", flush=True)
    return None


def fill(st, topic):
    """Looks for videos until every game has 2 moments at the same time of day. False when some game has none at either."""
    def short(tod, need):
        return [i for i, (g, _, _) in enumerate(GAMES) if len(at(st, topic, g, tod)) < need]
    out = set()
    while True:
        tod = min(("day", "night"), key=lambda t: (len(short(t, 2)), -sum(len(at(st, topic, g, t)) for g, _, _ in GAMES)))
        todo = [i for i in short(tod, 2) if i not in out]
        if not todo:
            break
        got = games_at_once(lambda i: look(st, topic, GAMES[i][0]) if i in todo else True)
        out |= {i for i in todo if not got[i]}
    return any(not short(t, 1) for t in ("day", "night"))


def make_one(st, topic):
    """One reel for this theme (the same time of day in all 3 panels), or None when no time of day works for all 3 games."""
    label, emoji, _, _ = TOPICS[topic]
    if not fill(st, topic):
        print(f"      {topic}: no time of day where all 3 games have a moment")
        return None
    got = None
    for tod in tod_order(st, topic):
        if not all(at(st, topic, g, tod) for g, _, _ in GAMES):
            continue
        res = games_at_once(lambda i: get_clip(st, topic, tod, i))
        if all(res):
            got = [r[0] for r in res], [r[1] for r in res]
            break
        for r in res:                                        # the good clips of the other games go back in the pool
            if r:
                r[0].unlink(missing_ok=True)
                st["spent"][r[1]["vid"]].remove(r[1]["t"])
    if not got:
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
    return {"v": 2, "sec": CLIP, "key": topic, "n": n, "file": name, "label": label, "emoji": emoji, "music": track,
            "credits": ", ".join(dict.fromkeys(f"{m['ch'].strip()} on YouTube" for m in chosen if m.get("ch"))),
            "tod": [m["tod"] for m in chosen], "scores": [m["s"] for m in chosen], "made": date.today().isoformat(),
            "sources": [{"game": g, "video": m["vid"], "t": m["t"]} for (g, _, _), m in zip(GAMES, chosen)]}


def make_many(n, only=None):
    WORK.mkdir(parents=True, exist_ok=True)
    st = load_stock()
    made, why = 0, "every theme is used up for now"
    try:
        clean_up(st)
        st["tries"] = {}                                     # a theme that found nothing last time gets new searches
        save_stock(st)
        dead = set()                                         # themes with no usable moment left this run
        while made < n:
            counts = Counter(r["key"] for r in st["made"] if not r.get("bad"))
            todo = [k for k in (only or TOPICS) if k not in dead]
            if not todo:
                break
            topic = min(todo, key=lambda k: (counts[k], random.random()))      # the theme with the fewest reels goes next
            print(f"\n   {topic.upper()} #{counts[topic] + 1}")
            t0 = time.time()
            try:
                r = make_one(st, topic)
            except (Skip, OSError, ValueError, KeyError) as e:
                print(f"      {topic} failed: {type(e).__name__} {str(e)[:300]}")
                r = None
            if r:
                st["made"].append(r)
                made += 1
                print(f"      -> {r['file']} (scores {r['scores']}, {r['tod']})  [{made}/{n} this run, {(time.time() - t0) / 60:.1f} min]", flush=True)
            else:
                dead.add(topic)
            save_stock(st)
            if r:
                push_stock()
        if made >= n:
            why = f"it made the {n} asked for"
    except KeyboardInterrupt:
        why = "you stopped it"
    except Stop as e:
        why = str(e)
    except Exception as e:
        why = f"it crashed: {type(e).__name__} {str(e)[:200]}"
    finally:
        stop_all()
        print("\n   saving, don't press anything...", flush=True)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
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
        raise RuntimeError("no GTA Evolution reels in stock (run python -m engine.evolution --make 120 on the Mac)")
    cutoff = (today - timedelta(days=GAP_DAYS)).isoformat()
    ready = [r for r in left if st["last"].get(r["key"], "0000") <= cutoff]
    if not ready:
        raise RuntimeError(f"every waiting GTA Evolution reel's theme posted in the last {GAP_DAYS} days")
    r = min(ready, key=lambda r: (len(set(r.get("tod") or [])) != 1, r.get("sec", 9) < CLIP))   # matching day or night, then the 13 s ones; oldest first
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
        warn(f"⚠️ Only {len(left) - 1} GTA Evolution reels left. On the Mac: python -m engine.evolution --make 120")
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
