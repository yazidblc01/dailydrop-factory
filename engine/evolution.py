"""GTA Evolution: GTA VI (2026) on top, and under it 2 older games (or 1), newest first, showing the same kind of thing, under the brand
wordmark ("GTA Evolution" in brush script on the sunset stripes, like A Vice City Story). The most viewed GTA Shorts format on
YouTube right now (28M, 18M, 5M, 4M views for side-by-side comparisons).

v4 (Dec 25): the older games take turns: V (2013), IV (2008), San Andreas (2004), Vice City (2002), III (2001), originals only, never
the 2021 remasters. A game without a good clip is replaced by another one. If only one works it's a 2 game reel. The clips share a
theme but don't have to match; the same time of day is preferred, not required. A theme that finds nothing becomes a plain driving
reel. A theme comes back with new moments, never the same moment twice and never the same theme within 7 days.

v5 (Dec 25): action themes (chases, explosions, shootouts, rampages, blood...) are made and posted first; the bloodiest ones (HEAVY)
post at most once every 7 days. v6: action reels are 20 s; a 32 s piece is downloaded and the AI looks at a frame every 2 s, so the cut
always holds the shot AND what comes after it (Dec 25: a rocket reel ended right as the rocket left the tube). Lowest quality: 720p for GTA 6 and 5, 480p for the older games, sharper videos first.

Made ahead on the Mac (YouTube blocks downloads from GitHub's servers), posted from the stock by the pipeline:

  Mac:      python -m engine.evolution --make 120      (runs until it has made 120 reels or every theme is used up)
            v3 (Dec 25), the fast way. To find moments it no longer downloads videos: it reads YouTube's own preview pictures (the
            tiny images on the seek bar, one small file for the whole video), and the AI tags up to 60 of them with ALL the themes
            they show, so one video feeds many themes. Themes take turns (the one with the fewest reels goes next). A reel takes the
            best unused moment per game, the games searched at the same time. 3 frames of each moment are checked before anything is
            downloaded (quality, no added graphics or logos, third person, the theme there), or the next moment is tried. Black bars are
            cropped off. Then the clips are stacked under the wordmark with music, uploaded to the repo's "evolution" release and
            listed in data/evo_stock.json (only the Mac writes that file).
            Dec 30: a reel is stored as its clean clips (pack); titles, stripes and music go on when it posts (finish).
            Nothing can hang: every download has a time limit. No internet means it waits and carries on. The stock is pushed to
            GitHub after every reel, and Telegram says when the run stops.
  Pipeline: make() posts a waiting reel whose theme hasn't posted in 7 days (action first, then matching day or night, then the 13 s ones) (data/evolution.json, only the pipeline writes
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
import shutil
import signal
import socket
import subprocess
import sys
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
LOW, GAP_DAYS, NEAR, SPARE = 4, 7, 60, 15     # warning level, days between two reels of a theme, seconds, driving reels in stock at most
YT = ["--js-runtimes", "deno", "--no-warnings"]
LEAST = {"GTA 6": 720, "GTA 5": 720}            # lowest quality allowed (older games: 480), the sharpest one goes first
FMT = "bv*[height<=1080][dynamic_range=SDR][ext=mp4]/bv*[height<=1080][dynamic_range=SDR]/bv*[height<=1080]"
# key (also the search words), the other way people write it, short name in titles, name on the panel, year
GAMES = {"GTA 6": ("GTA VI", "GTA 6", "VI", "2026"), "GTA 5": ("GTA V", "GTA 5", "V", "2013"), "GTA 4": ("GTA IV", "GTA 4", "IV", "2008"),
         "GTA San Andreas": ("GTA SA", "San Andreas", "San Andreas", "2004"), "GTA Vice City": ("GTA VC", "Vice City", "Vice City", "2002"),
         "GTA 3": ("GTA III", "GTA 3", "III", "2001")}
TOP, OLD = "GTA 6", [g for g in GAMES if g != "GTA 6"]
RETRO = ("GTA San Andreas", "GTA Vice City", "GTA 3")
# the title must name its game (Dec 24: Assetto Corsa, SimCity... slipped in) and no other game or map
NAME = {"GTA 6": r"\b(gta ?(6|vi)|grand theft auto:? (6|vi))\b",
        "GTA 5": r"\b(gta ?(5|v)|grand theft auto:? (5|v)|gta online)\b",
        "GTA 4": r"\b(gta ?(4|iv)|grand theft auto:? (4|iv))\b",
        "GTA San Andreas": r"\b(gta:? ?-? ?(sa|san ?andreas)|grand theft auto:? ?-? ?san andreas)\b",
        "GTA Vice City": r"\b(gta:? ?-? ?(vc|vice ?city)|grand theft auto:? ?-? ?vice city)\b",
        "GTA 3": r"\b(gta ?(3|iii)|grand theft auto:? (3|iii))\b"}
PLACES = {"GTA 6": r"los santos|liberty city|san andreas", "GTA 5": r"liberty city|vice city|leonida",
          "GTA 4": r"los santos|vice city|leonida|san andreas", "GTA San Andreas": r"vice city|liberty city|leonida|online",
          "GTA Vice City": r"los santos|san andreas|liberty city|leonida|lucia|jason|2026|gta ?6", "GTA 3": r"los santos|vice city|leonida|san andreas"}
# violence in a title: only allowed when looking for an action theme (a calm theme wants a calm video)
ROUGH = re.compile(r"\b(kill\w*|shoot\w*|shot|rampage|guns?|gunfight|war|wars|murder\w*|stunts?|chaos|heists?|cheats?|funny|fails?|compilation)\b", re.I)
# whole words only (Dec 25: "rank" was blocking FRANKfort Avenue Bus Route, "lore" explore, "war" towards, "mod" modern...)
BAD = re.compile(r"\b(mod|mods|modded|modding|reshade|ray ?trac\w*|remaster\w*|remake|realistic|realism|enb|natural ?vision|graphics?|rtx|redux|enhanced|"
                 r"evolved|mountains v|map expansion|next.?gen|ps5|xbox series|switch|mobile|android|ios|ipad|netflix|unreal|ue[45]|anniversary|definitive|trilogy|de|"
                 r"trailers?|leak\w*|vs|versus|comparison|compared|walkt\w*|missions?|story|stories|endings?|"
                 r"pov|first.?person|cockpit|deathmatch|"
                 r"rp|roleplay\w*|fivem|samp|sa ?[:-] ?mp|mta|multiplayer|l[cs]pd\w*|assetto|forza|beamng|minecraft|simcity|skylines|cyberpunk|red dead|rdr\d?|watch ?dogs|mafia|"
                 r"saints row|countdown|top \d+|best cars|every car|tested|reviews?|tier|rank|ranks|ranked|ranking|lap times?|speed test|"
                 r"challenge|without|can you|explained|essay|lying|forgot|still fun|still worth|best way|things|restored|removed|"
                 r"secrets?|easter eggs?|zombies?|flood\w*|lore|i solo|i finished|i beat|i robbed|fusion|lemmings?|simulator|tutorial|guide|"
                 r"how to|try|livestream|live stream|glitch\w*|speedruns?|beta|cut content|yn|reaction|news|rumou?rs?|podcast|theory)\b", re.I)
# these words mean a plain gameplay video: such titles go first (the AI looks at the pictures anyway, so it is not a must)
PLAIN = re.compile(r"no commentary|no talking|gameplay|free ?roam|ambien|relax|driv|walk|ride|riding|cruise|4k|60 ?fps|asmr|tour|explor|"
                   r"showcase|flight|flying|sail", re.I)
LONG, RAW, AFTER = 20.0, 32.0, 5.0            # action reels: length, piece downloaded to choose from, seconds kept after the big moment
CLIP, STEP, PICS, BATCH = 13.0, 20, 60, 15     # clip length, seconds between two preview pictures, pictures per video, pictures per AI call
W, HB = 1080, 252                             # the frame; HB only sets TALL
TALL = (1920 - HB) // 2                       # 834: the height every clip is saved at
LOOK = 3                                       # the design of the finished reels (Dec 26: title in the header); --restyle brings older ones to it
PANELS = (250, 1750)                           # the games: from under the phone's search bar to behind the app's caption
FONTS = ROOT / "video" / "public" / "fonts"
STRIPES = [(255, 200, 60), (255, 120, 70), (240, 60, 120)]
PURPLE, BAND = (60, 10, 70), (20, 8, 30)

# the action themes (Dec 25, asked for): first in line, both made and posted. Same shape as TOPICS below.
ACTION = {
    "chase": ("Police Chases", "🚔", "police chase escape", "a police chase: cop cars right behind or around the player's car, lights on"),
    "explosion": ("Explosions", "💥", "explosions gameplay", "an explosion: a fireball, or cars blowing up or burning"),
    "shootout": ("Shootouts", "🔫", "police shootout gameplay", "a gunfight: the character shooting or being shot at, muzzle flashes, enemies or cops"),
    "fivestar": ("Max Wanted Level", "⭐", "5 star wanted level gameplay", "a big police response: several cop cars, SWAT, army or a police helicopter after the player"),
    "rocket": ("Rocket Launchers", "🚀", "rocket launcher gameplay", "a rocket launcher being fired, its rocket flying or its explosion (only holding or aiming it: 4 at most)"),
    "tank": ("Tanks", "🛡️", "tank rampage gameplay", "a tank driving, crushing cars or firing"),
    "stunt": ("Stunt Jumps", "🪂", "stunt jumps", "a car or motorcycle high in the air during a jump or a flip"),
    "fistfight": ("Fist Fights", "👊", "fist fight", "a hand to hand fight: the character punching or kicking someone"),
    "pileup": ("Pile Ups", "🚙", "car crash pile up chaos", "a big car crash: several wrecked cars, smoke, parts flying"),
    "carjack": ("Stealing Cars", "🔑", "stealing cars gameplay", "the character pulling a driver out of a car or breaking into one"),
    "grenade": ("Grenades", "💣", "grenades gameplay", "a grenade being thrown or blowing up"),
    "c4": ("C4 Bombs", "🧨", "sticky bomb c4 explosion", "a sticky bomb, C4 or car bomb being planted or blowing up"),
    "driveby": ("Drive-Bys", "🚘", "drive by shooting", "someone shooting out of a moving car or off a motorcycle"),
    "gunship": ("Attack Helicopters", "🚁", "attack helicopter rampage", "an armed helicopter shooting or firing rockets, or being shot at"),
    "sniper": ("Snipers", "🎯", "sniper rifle gameplay", "a sniper rifle being used: aiming from far away, the scope view or the hit"),
    "gangwar": ("Gang Fights", "🔫", "gang war shootout", "a gunfight against a gang, several armed people shooting"),
    "gasstation": ("Gas Station Explosions", "⛽", "blowing up gas station", "a gas station or fuel tanks blowing up or on fire"),
    "army": ("Fighting the Army", "🪖", "military base army fight", "fighting the army or a military base: soldiers, tanks, jets"),
    "melee": ("Bats and Knives", "🏏", "melee weapon bat gameplay", "the character hitting someone with a bat, a knife or another hand weapon"),
    "minigun": ("Miniguns", "🔥", "minigun rampage", "the character firing a minigun or a big machine gun"),
    "molotov": ("Fire", "🔥", "molotov flamethrower gameplay", "fire spreading: a molotov, a flamethrower, burning cars or people"),
    "rampage": ("Rampage", "😈", "rampage gameplay", "the character attacking people in the street, crowds running away, bodies on the ground"),
    "roadkill": ("Running People Over", "🚗", "running over pedestrians", "a car hitting or running over pedestrians"),
    "massacre": ("Total Chaos", "☠️", "killing spree gameplay", "a massacre: many bodies on the ground, shooting or explosions around"),
    "blood": ("Blood Physics", "🩸", "blood gore kills", "blood: blood on the ground, on a body or spraying from a hit"),
}
IN_A_ROW = 3                                                 # reels of one theme made in a row while it has good moments (never the same moment)
HEAVY = ("rampage", "roadkill", "massacre", "blood")        # adults-only risk on the platforms: at most one of these posts every 7 days
# key: (label for the title, emoji, search words, what the frame must show). Scenes all 3 games can show, no violence.
# GTA IV is all city (no forest, desert or mountains): themes it can't match get skipped by the scores, nothing breaks.
TOPICS = {
    **ACTION,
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
    "driving": ("Just Driving", "🚗", "driving around no commentary", "driving a car around the city or countryside, the car seen from behind"),
    "swimming": ("Swimming", "🏊", "swimming no commentary", "the character swimming in water"),
}


# what a title says when the video really is about the theme (default: the theme's own name). The first one is also searched on its own.
WORDS = {"grenade": "grenade", "c4": "c4|sticky bomb|car bomb|bomb", "driveby": "drive by|driveby|drive-by", "gunship": "attack helicopter|hunter|buzzard|helicopter",
         "sniper": "sniper", "gangwar": "gang war|gang fight|gang|ballas", "gasstation": "gas station|petrol station|explosion", "army": "military base|army|military|fort zancudo",
         "melee": "melee|baseball bat|knife|chainsaw|katana", "chase": "police chase|chase|cops|escape|pursuit", "explosion": "explosion|explosive|blow", "shootout": "shootout|gunfight|shooting|cops",
         "fivestar": "5 star|five star|6 star|six star|wanted level|wanted", "rocket": "rocket launcher|rocket|rpg|bazooka", "tank": "tank|rhino",
         "stunt": "stunt|jump", "fistfight": "fist fight|street fight|fight|brawl|punch", "pileup": "car crash|pile up|crash|chaos", "carjack": "stealing car|steal|carjack",
         "minigun": "minigun|machine gun", "molotov": "molotov|flamethrower|fire", "rampage": "rampage|chaos|killing", "roadkill": "running over|run over|pedestrian",
         "massacre": "killing spree|massacre|rampage|chaos", "blood": "blood|gore|brutal",
         "driving": "driving|drive|cruise|cruising", "night": "night", "sky": "sky|flying", "lighting": "sunny|lighting", "shadows": "sunny|day", "reflections": "rain|wet", "thunder": "thunder|storm|lightning",
         "skyscrapers": "skyscraper|downtown", "buildings": "city|building", "streets": "street", "trees": "nature|tree", "grass": "nature|grass|field",
         "docks": "docks|port|harbor|harbour", "industrial": "industrial|factory", "headlights": "night driv|night", "alley": "alley",
         "rooftop": "rooftop|roof", "sand": "beach|desert|sand", "mountains": "mountain|chiliad|kalaga|hill", "police": "police|cop",
         "firetruck": "fire truck|firetruck|fire engine|firefighter", "taxi": "taxi|cab", "bus": "bus", "helicopter": "helicopter|heli|chopper",
         "plane": "plane|jet|flight|airplane", "boat": "boat|jet ski|yacht", "motorcycle": "motorcycle|motorbike|bike|biker", "sportscar": "supercar|sports car",
         "cars": "car|driving", "crash": "crash", "crowd": "busy street|crowd|walk", "walking": "walking|walk", "running": "running|run|jog",
         "swimming": "swimming|swim|diving", "waves": "waves|surf|beach", "sunrise": "sunrise|morning|dawn", "sunset": "sunset|dusk|golden hour",
         "fog": "fog|mist", "clouds": "cloud", "water": "water|boat", "bridge": "bridge", "traffic": "traffic", "beach": "beach"}


# The small preview pictures show a gunfight or a fireball, never which weapon it is (Dec 25: 14 minigun videos, 0 minigun moments).
# So when a video's title names the weapon, its gunfight or explosion moments count for that theme too. The big frames still get checked.
COUSINS = {"minigun": (r"mini ?gun|machine ?gun|\blmg", ("shootout", "gangwar", "massacre", "rampage", "fivestar", "driveby", "army")),
           "gasstation": (r"(gas|petrol|fuel) ?station", ("explosion", "molotov")),
           "chase": (r"chase|escape|pursuit|getaway|police|cops", ("fivestar", "police", "driveby")),
           "rocket": (r"rocket|\brpg\b|bazooka", ("explosion", "shootout")), "grenade": (r"grenade", ("explosion", "shootout")),
           "c4": (r"\bc4\b|sticky ?bomb|car ?bomb|\bbombs?\b", ("explosion",)), "molotov": (r"molotov|flame ?thrower|\bfire\b", ("explosion", "rampage")),
           "driveby": (r"drive[- ]?by", ("shootout", "chase", "gangwar")), "sniper": (r"sniper|sniping", ("shootout", "gangwar", "massacre")),
           "gunship": (r"attack helicopter|\bhunter\b|buzzard|gunship", ("helicopter", "explosion", "army")),
           "gangwar": (r"\bgangs?\b|ballas", ("shootout", "driveby")), "army": (r"military|\barmy\b|zancudo", ("shootout", "tank", "explosion", "fivestar")),
           "melee": (r"melee|baseball|\bbat\b|knife|chainsaw|katana", ("fistfight", "rampage", "blood")), "tank": (r"\btanks?\b|rhino", ("explosion", "army"))}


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


PACE = {"next": 0.0, "slow": 1.0}


def ytdl(*args, timeout=120):
    """yt-dlp's output. No internet: waits and tries again. Told to slow down: rests, then carries on slower.
    Never signed in: the Chrome login is the channel's own account, and it could get blocked (Dec 25)."""
    blocks = 0
    while True:
        wait_online()
        with LOCK:                                        # Dec 25: YouTube allows about 300 videos an hour without a login, so a video every 11 to 16 s
            now = time.time()
            turn = max(now, PACE["next"])
            PACE["next"] = turn + PACE["slow"] * (random.uniform(3, 5) if "--flat-playlist" in args else random.uniform(11, 16))
        if turn > now and STOPPING.wait(turn - now):
            raise KeyboardInterrupt
        code, out, err = run(["yt-dlp", *YT, *args], timeout)
        if code == 0:
            return out
        if BLOCKED.search(err):
            blocks += 1
            if blocks > 3:
                raise Stop("YouTube is blocking downloads for now, run it again in a few hours")
            print(f"      YouTube asks to slow down, resting {20 * blocks} min...", flush=True)
            with LOCK:                                    # everyone rests, not just this search
                PACE["next"] = max(PACE["next"], time.time() + 1200 * blocks)
                PACE["slow"] = min(2.0, PACE["slow"] + 0.25)
            if STOPPING.wait(1200 * blocks):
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
LOCAL = ("pool", "scanned", "looked", "tries", "titles", "branded", "crop", "redo")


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


# Dec 25: the clouds reel with a YouTuber's "REALITY IV" title in it, the rocket reel that ends as the rocket is fired. Dec 24 review: a GTA IV panel from an edited car-review video, a GTA V panel with a bird instead of a motorcycle
BANNED = {"evo_clouds_1_20261225120723.mp4", "evo_rocket_1_20261225122831.mp4", "evo_sportscar_1_202612240147.mp4", "evo_motorcycle_1_202612240901.mp4"}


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
    if "quality" not in st["redo"]:                          # once: videos skipped under the old 1080p only rule are looked at again
        st["redo"]["quality"] = 1
        back = 0
        for g, seen in st["looked"].items():
            keep = [v for v in seen if v in titles]
            back += len(seen) - len(keep)
            st["looked"][g] = keep
        print(f"   {back} videos skipped before get a second chance (720p for GTA 6 and 5, 480p for the older ones)")
    n = 0
    for r in st["made"]:
        if not r.get("bad") and (r["file"] in BANNED or any(titles.get(s["video"]) and not ok_title(s["game"], titles[s["video"]]) for s in r.get("sources", []))):
            r["bad"] = True
            n += 1
    print(f"   clean-up: {len(bad_vids)} wrong videos dropped, {n} reels marked bad (never post)")


# ---------- the Mac side: finding and scoring moments ----------
def ok_title(game, title, rough=True):
    """Names its game, no other game, map, mod or edited format. rough=False: no violence in the title either."""
    others = [NAME[g] for g in NAME if g != game]
    return bool(re.search(NAME[game], title, re.I)) and not any(re.search(o, title, re.I) for o in others) \
        and not re.search(PLACES[game], title, re.I) and not BAD.search(title) \
        and (rough or not ROUGH.search(title))


SEARCHES = {}                                     # kept on this Mac for 7 days: a search done once is not asked again
SAVED = WORK / "searches.json"


def find_video(game, topic, skip=()):
    """The best video for this theme over a few searches: titles that name the theme first ("Bus Route | GTA IV"), then plain
    gameplay ones. (id, duration, title, channel, names the theme) or None."""
    base = TOPICS[topic][2]
    short, word = base.split(" no ")[0], words(topic)[0]
    qs = list(dict.fromkeys((*(f"{game} {w}" for w in words(topic)[:4]), f"{GAMES[game][0]} {word}", f"{game} {short}", f"{GAMES[game][0]} {short}", f"{game} {word} no commentary",
                             f"{game} {words(topic)[-1]} gameplay") if topic in ACTION else (f"{game} {word}", f"{GAMES[game][0]} {word}", f"{GAMES[game][0]} {word} gameplay", f"{game} {short}", f"{game} {base}", f"{GAMES[game][0]} {base}")))

    def search(q):
        if q not in SEARCHES:
            old = json.loads(SAVED.read_text()) if SAVED.exists() else {}
            if q in old and time.time() - old[q][0] < 7 * 86400:
                SEARCHES[q] = old[q][1]
                return SEARCHES[q].splitlines()
            SEARCHES[q] = ytdl("--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(channel)s\t%(title)s", f"ytsearch25:{q}")
            with LOCK:
                old = json.loads(SAVED.read_text()) if SAVED.exists() else {}
                old = {k: v for k, v in old.items() if time.time() - v[0] < 7 * 86400}
                old[q] = [time.time(), SEARCHES[q]]
                tmp = SAVED.with_suffix(".tmp")
                tmp.write_text(json.dumps(old, ensure_ascii=False))
                tmp.replace(SAVED)
        return SEARCHES[q].splitlines()
    with ThreadPoolExecutor(2) as ex:
        lists = list(ex.map(search, qs))
    names = re.compile(r"\b(" + "|".join(words(topic)) + ")", re.I)
    best = None
    for lines in lists:
        for place, line in enumerate(lines):
            vid, dur, ch, title = (line.split("\t") + ["", "", "", ""])[:4]
            if vid in skip or not re.fullmatch(r"\d+(\.\d+)?", dur) or not 120 <= float(dur) <= 6 * 3600 or not ok_title(game, title, topic in ACTION):
                continue
            key = (bool(names.search(title)), bool(PLAIN.search(title)), -place)
            if not best or key > best[0]:
                best = (key, (vid, float(dur), title, ch, key[0]))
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
    small = {k: (f or {}).get(k) for f in [pick(480, True)] for k in ("url", "http_headers", "height", "width")}
    sharp = {k: (f or {}).get(k) for f in [pick(1080, False)] for k in ("url", "http_headers", "height", "width")}
    sb = next((f for f in j.get("formats", []) if f.get("format_id") == "sb0"), None)
    au = [f for f in j.get("formats", []) if f.get("url") and f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none")
          and str(f.get("protocol", "")).startswith(("http", "m3u8"))]                      # Dec 30: the original language first, never a dub
    au = max(au, key=lambda f: (f.get("language_preference") or 0, f.get("abr") or f.get("tbr") or 0)) if au else {}
    got = {"at": time.time(), "dur": float(j.get("duration") or 0), "small": small, "sharp": sharp, "sb": sb, "audio": {k: au.get(k) for k in ("url", "http_headers")}}
    INFO[vid] = got
    return got


CROP = {}                                         # black bars: {video: [left, right, top, bottom]}, shares of the picture


def bars(shots):
    """The black bars around the picture (old games are square), the same on all frames: shares of the width and height, or None."""
    import numpy as np
    from PIL import Image
    a = np.max([np.asarray(Image.open(f).convert("L").resize((640, 360))) for f in shots], axis=0)
    out = []
    for lines in (np.percentile(a, 97, axis=0), np.percentile(a, 97, axis=1)):
        lit = np.where(lines > 24)[0]
        n = len(lines)
        if not len(lit):
            return None
        out += [x if x > 0.015 else 0.0 for x in (lit[0] / n, (n - 1 - lit[-1]) / n)]
    return [round(x + 0.004, 4) if x else 0.0 for x in out] if any(out) else None


def crop_of(vid):
    c = CROP.get(vid)
    return f"crop=iw*{1 - c[0] - c[1]:.4f}:ih*{1 - c[2] - c[3]:.4f}:iw*{c[0]:.4f}:ih*{c[2]:.4f}," if c else ""


DIRECT = {"ok": 0, "bad": 0}                      # reading the streams directly: given up for the run if it only ever fails


def source(stream, t):
    head = "".join(f"{k}: {v}\r\n" for k, v in (stream.get("http_headers") or {}).items())
    return ["-rw_timeout", "20000000", "-headers", head, "-ss", f"{max(0, t):.2f}", "-i", stream["url"]]


def still(vid, t, out):
    """One frame of a video, read straight from YouTube's small stream (a couple of seconds, no download)."""
    ffmpeg(*source(info(vid)["small"], t), "-frames:v", "1", "-vf", crop_of(vid) + "scale=-2:360", out, timeout=30)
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


def previews(vid, action=False):
    """YouTube's seek bar pictures for the whole video: [(seconds, jpeg bytes)], at least STEP s apart, at most PICS of them
    (action: twice as many, it goes by fast)."""
    import requests
    from PIL import Image
    j, dur = info(vid)["sb"], info(vid)["dur"]
    if not j or not dur:
        raise Skip("no preview pictures")
    cols, rows = j["columns"], j["rows"]
    each = 1 / j["fps"] if j.get("fps") else j["fragments"][0]["duration"] / (cols * rows)
    total = min(int(dur / each), len(j["fragments"]) * cols * rows)
    want = [k for k in range(total) if 10 <= k * each <= dur - 15]
    k = 2 if action else 1
    gap = max(1, round(STEP / k / each), -(-len(want) // (PICS * k)))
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
                        "clearly and beautifully it shows (at most 8 themes, be strict, only what you really see). "
                        f"If a frame shows shooting, blood or people hurt, list only these themes for it: {', '.join(ACTION)}. "
                        "Leave a frame out completely if it is a menu, map, loading or black screen, cutscene with subtitles, first person or "
                        "inside a car, has a webcam, or anything the video maker added (titles, stats, split screen, "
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
    rough = topic in ACTION
    content.append({"type": "text", "text": f"For each frame: a score 0 to 10 for how clearly and beautifully it shows: {TOPICS[topic][3]}. "
                    "0 to 2 if you can't see it, 5 or 6 if it is clearly there, 8 to 10 if it is the main subject and looks great. "
                    "Plain gameplay only: 0 for menus, maps, loading or black screens, cutscene subtitles, big text, webcams"
                    + (". This is a video game, its violence is fine here. " if rough else ", guns, blood or violence. ") + "Also day or night, the camera: 1st (first person or inside the car) or 3rd (behind or "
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


def quality(vid):
    """The sharpest version up to 1080p, in the usual sense: a wide 1280x544 video counts as 720p."""
    s = info(vid)["sharp"]
    return max(s.get("height") or 0, round((s.get("width") or 0) * 9 / 16))


def too_blurry(vid, game):
    q, least = quality(vid), LEAST.get(game, 480)
    return f"only {q}p, {game} needs {least}p" if q < least - 12 else ""


def unusable(vid, game):
    """Why a video can't be used (""): too blurry, the video maker's logo on it, too much black, or not really the original game.
    Checked on 3 frames before anything else."""
    i = info(vid)
    if (i["sharp"].get("width") or 1920) < (i["sharp"].get("height") or 0):
        return "a vertical video"
    if too_blurry(vid, game):
        return too_blurry(vid, game)
    shots = stills(vid, [i["dur"] * x for x in (0.3, 0.5, 0.7)], f"b{GAMES[game][3]}")
    if not shots:
        return ""
    c = bars(shots)
    if c:
        if c[0] + c[1] > 0.36 or c[2] + c[3] > 0.3:
            return "too much black around it"
        from PIL import Image
        CROP[vid] = c
        for f in shots:
            im = Image.open(f).convert("RGB")
            im.crop((round(im.width * c[0]), round(im.height * c[2]), round(im.width * (1 - c[1])), round(im.height * (1 - c[3])))).save(f)
    content = []
    for k, f in enumerate(shots):
        content += [{"type": "text", "text": f"frame {k}"}, picture(f.read_bytes())]
        f.unlink(missing_ok=True)
    year = GAMES[game][3]
    which = (f"the original {game} from {year} (simple low-detail models and textures; false if it looks like the smooth, glossy 2021 remaster, a "
             "graphics mod or a different game)") if game in RETRO else f"{game} ({year}), not a different game"
    content.append({"type": "text", "text": "3 frames of one GTA gameplay video. added: did the video maker add something that stays on screen (a channel "
                    "logo or watermark, a title, a webcam, borders, a blurred frame, stats)? The game's own HUD, minimap, money, wanted stars, subtitles "
                    f"and button hints do NOT count. right: does it look like {which}? Answer with one JSON object only, e.g. "
                    '{"added": false, "right": true}.'})
    got = ai(content, 100) or {}
    return "the video maker's logo or text is on it" if got.get("added") else "not the original game" if got.get("right") is False else ""


def look(st, topic, game):
    """Looks through one more video (searched for this theme) and adds its moments to the pools of EVERY theme it shows.
    False when this theme and game are out of searches."""
    with LOCK:
        looked = st["looked"].setdefault(game, [])
        tries = st["tries"].setdefault(topic, {})
        if tries.get(game, 0) >= (3 if game == TOP else 2) * (2 if topic in ACTION else 1):   # another old game can take over, so no long search
            return False
        tries[game] = tries.get(game, 0) + 1
    try:
        found = find_video(game, topic, looked)
    except Skip as e:
        print(f"      {game}: search failed ({e})")
        return True
    if not found:
        tries[game] = 9
        return False
    vid, _, title, ch, _ = found
    t0 = time.time()
    try:
        why = unusable(vid, game)
        if why:
            raise Skip(why)
        q = quality(vid)
        tagged = tag(previews(vid, topic in ACTION))
    except Skip as e:
        looked.append(vid)
        with LOCK:
            tries[game] = round(tries[game] - 0.6, 1)     # an unusable video barely counts: the next one gets its chance
        print(f"      {game}: skipped \"{title[:45]}\" ({e})")
        return True
    with LOCK:
        looked.append(vid)
        st.setdefault("titles", {})[vid] = title
        n = Counter()
        for key in TOPICS:                                   # the 12 best of this video per theme are plenty
            best = sorted(((sc[key], t, tod) for t, tod, sc in tagged if key in sc), reverse=True)[:12]
            if best:
                st["pool"].setdefault(key, {}).setdefault(game, []).extend({"vid": vid, "t": t, "s": s, "tod": tod, "ch": ch, "q": q} for s, t, tod in best)
                n[key] = len(best)
        save_stock(st)
    print(f"      {game}: \"{title[:45]}\": {sum(n.values())} moments for {len(n)} themes, {sum(m["vid"] == vid for m in fresh(st, topic, game))} for {topic} ({time.time() - t0:.0f} s)", flush=True)
    return True


def is_spent(st, m):
    return m["vid"] in st["branded"] or any(abs(t - m["t"]) < NEAR for t in st["spent"].get(m["vid"], []))


def spend(st, m):
    st["spent"].setdefault(m["vid"], []).append(m["t"])


def fresh(st, topic, game):
    own = [m for m in st["pool"].get(topic, {}).get(game, []) if not is_spent(st, m)]
    if topic in COUSINS:                                     # the title names the weapon: its fight moments count, a bit lower
        name, near = COUSINS[topic]
        seen = {(m["vid"], m["t"]) for m in own}
        for k in near:
            for m in st["pool"].get(k, {}).get(game, []):
                if (m["vid"], m["t"]) not in seen and re.search(name, st["titles"].get(m["vid"], ""), re.I) and not is_spent(st, m):
                    seen.add((m["vid"], m["t"]))
                    own.append({**m, "s": m["s"] - 1.5})
    return sorted(own, key=lambda m: -m["s"])


def ready(st, topic):
    """GTA 6 and an older game already have a moment for this theme: no searching needed."""
    return bool(fresh(st, topic, TOP)) and any(fresh(st, topic, g) for g in OLD)


# ---------- the Mac side: making a reel ----------
def window(m):
    """The clip is centered on the scored frame."""
    a = max(0, int(m["t"] - CLIP / 2))
    return a, a + int(CLIP) + 1


# kept a bit bigger than its panel: the same clip fits a 2 or a 3 game reel
KEEP = ("-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p")


def framed(vid):
    return ("-an", "-vf", f"{crop_of(vid)}scale={W}:{TALL}:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos,setsar=1,fps=30", *KEEP)


def clip(m, out, a=None, sec=CLIP):
    """The sharp clip (13 s), already cut to its panel: read straight from the stream, or through yt-dlp if that fails."""
    a = window(m)[0] if a is None else a
    b = a + int(sec) + 1
    if DIRECT["ok"]:
        try:
            ffmpeg(*source(info(m["vid"])["sharp"], a), "-t", sec, *framed(m["vid"]), out, timeout=90 if sec == CLIP else 150)
            if length(out) > sec - 0.5:
                return
        except Skip:
            pass
    raw = WORK / f"{out.stem}_raw.mp4"
    raw.unlink(missing_ok=True)
    try:
        ytdl("-q", "-f", FMT, "--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts", "--force-overwrites",
             "-o", str(raw), f"https://www.youtube.com/watch?v={m['vid']}", timeout=150 if sec == CLIP else 240)
        ffmpeg("-i", raw, "-t", sec, *framed(m["vid"]), out)
    finally:
        for f in WORK.glob(f"{raw.stem}*"):
            f.unlink(missing_ok=True)


def length(f):
    code, out, _ = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], 20)
    try:
        return float(out)
    except ValueError:
        return 0.0


def judge(shots, topic):
    """(verdict, scores) for 3 frames of a clip: "ok", "no", or "branded" (added graphics on at least 2 of the 3)."""
    sc = ask_scores(shots, topic)
    for f in shots:
        f.unlink(missing_ok=True)
    s = [x[0] for x in sc]
    if sum(x[3].startswith("edit") for x in sc) >= 2:
        return "branded", sc
    seen = max(s) >= 6 and sum(s) / 3 >= 2.5 if topic in ACTION else sum(s) / 3 >= 4 and sum(x >= 4 for x in s) >= 2
    ok = (seen                    # calm: the theme is there most of the time. Action goes by fast: one great frame of the 3 is enough
          and sum("3" in x[2] for x in sc) >= 2)
    return "ok" if ok else "no", sc


def check_first(m, topic, name):
    """The 3 frames read straight from YouTube, before any clip is downloaded. (verdict, scores), or None if that doesn't work here."""
    a, _ = window(m)
    shots = stills(m["vid"], [a + 0.5, a + CLIP / 2, a + CLIP - 0.6], name)
    return judge(shots, topic) if shots else None


def verify(part, topic):
    """The same check on a downloaded clip."""
    shots = []
    for i, t in enumerate((0.5, CLIP / 2, CLIP - 0.6)):
        f = WORK / f"{part.stem}_v{i}.jpg"
        ffmpeg("-ss", t, "-i", part, "-frames:v", "1", "-vf", "scale=-2:360", f)
        if not f.exists():
            raise Skip("the clip came out too short")
        shots.append(f)
    return judge(shots, topic)


def best_cut(sc, end):
    """Where an action clip starts: sc = [(second, score)]. The window with the most action that holds a big moment (6 or more) at
    least 2 s after its start and AFTER s before its end, and doesn't stop in the middle of another one. None if there's none."""
    best = None
    for a in range(0, int(end - LONG) + 1):
        inside = [(t - a, s) for t, s in sc if a <= t <= a + LONG]
        if not any(s >= 6 and 2 <= t <= LONG - AFTER for t, s in inside):
            continue
        late = max((s for t, s in inside if t > LONG - 2.5), default=0)
        value = sum(s for _, s in inside) - (8 if late >= 7 else 0)
        if best is None or value > best[0]:
            best = (value, a, sum(s for _, s in inside) / len(inside))
    return best[1] if best and best[2] >= 1.8 else None


def action_clip(m, part, topic):
    """Downloads 32 s around the moment, scores a frame every 2 s and keeps the best 20 s. (verdict, scores) like judge()."""
    raw = part.with_name(f"{part.stem}_long.mp4")
    a = max(0, min(int(m["t"] - RAW / 2), int(info(m["vid"])["dur"] - RAW - 1)))
    try:
        clip(m, raw, a, RAW)
        end = length(raw)
        if end < LONG + 0.5:
            raise Skip("the clip came out too short")
        times, shots = [t + 1.0 for t in range(0, int(end) - 1, 2)], []
        for i, t in enumerate(times):
            f = WORK / f"{part.stem}_a{i}.jpg"
            f.unlink(missing_ok=True)
            ffmpeg("-ss", t, "-i", raw, "-frames:v", "1", "-vf", "scale=-2:360", f)
            if not f.exists():
                raise Skip("the clip came out too short")
            shots.append(f)
        sc = ask_scores(shots, topic)
        if sum(x[3].startswith("edit") for x in sc) >= len(sc) / 2:
            return "branded", sc
        good = [(t, x[0] if x[3].startswith("clean") else 0.0) for t, x in zip(times, sc)]
        s = best_cut(good, end) if sum("3" in x[2] for x in sc) >= len(sc) * 0.6 or topic == "sniper" else None
        if s is None:
            return "no", sc
        ffmpeg("-ss", s, "-i", raw, "-t", LONG, "-an", "-r", "30", *KEEP, part)
        m["at"] = round(a + s, 2)                                # where it starts in the video, for its sound
        return "ok", sc
    finally:
        for f in [raw, *WORK.glob(f"{part.stem}_a*.jpg")]:
            f.unlink(missing_ok=True)


def font(name, size):
    from PIL import ImageFont
    for f in [FONTS / name, Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")]:
        try:
            return ImageFont.truetype(str(f), size)
        except OSError:
            continue
    return ImageFont.load_default()


def layout(n):
    """Where each game goes: [(top on screen, height)]: equal panels from right under the phone's search bar (Dec 26: the title sits
    where the header fades into the GTA 6 picture, so nothing covers the gameplay)."""
    return [(PANELS[0] + i * ((PANELS[1] - PANELS[0]) // n), (PANELS[1] - PANELS[0]) // n) for i in range(n)]


def overlay(games, out):
    """The new look (Dec 26): the title in the header, just under the phone's search bar; names clear of the cut-off left edge;
    dark top and bottom where the apps put their own text; stripes between the games."""
    from PIL import Image, ImageDraw
    shade = Image.new("L", (1, 1920))
    for y in range(1920):
        shade.putpixel((0, y), int(max(0, min(255, 255 - (y - 285) * 2.6 if y < 400 else (y - 1560) * 1.35))))
    im = Image.new("RGBA", (W, 1920), BAND + (0,))
    im.putalpha(shade.resize((W, 1920)))
    d = ImageDraw.Draw(im)
    size = 74
    brush = font("kaushan-script-latin-400-normal.ttf", size)
    t, cx, cy = "GTA Evolution", W // 2, 306
    for k, c in enumerate(STRIPES):
        d.rounded_rectangle((cx - 226, cy + 8 + k * 12, cx + 226, cy + 16 + k * 12), 4, fill=c + (255,))
    x, y = cx - d.textlength(t, font=brush) / 2, cy - size * 0.72
    d.text((x + 6, y + 6), t, font=brush, fill=PURPLE + (255,), stroke_width=2, stroke_fill=PURPLE + (255,))
    d.text((x, y), t, font=brush, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(255, 255, 255, 255))
    year = font("bebas-neue-latin-400-normal.ttf", 54)
    for i, (g, (top, _)) in enumerate(zip(games, layout(len(games)))):
        _, _, name, yr = GAMES[g]
        size = 112 if len(name) < 4 else 84
        num = font("kaushan-script-latin-400-normal.ttf", size)
        if i:
            for k, c in enumerate(STRIPES):
                d.rectangle((0, top - 9 + k * 6, W, top - 4 + k * 6), fill=c + (255,))
        y = PANELS[0] + 125 if i == 0 else top + 26                                 # the first name sits under the title
        d.text((90, y + 6), name, font=num, fill=PURPLE + (255,), stroke_width=2, stroke_fill=PURPLE + (255,))
        d.text((84, y), name, font=num, fill=(255, 255, 255, 255))
        d.text((90, y + int(size * 1.28)), yr, font=year, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255))
    im.save(out)


def music():
    from engine.render import load_music_lib
    lib = load_music_lib()
    have = {f.name for f in (ROOT / "video" / "public" / "music").glob("*.mp3")}
    pool = [k for k, v in lib.items() if k in have and set(v.get("pool", [])) & {"gta", "hype"}] or [k for k in lib if k in have]
    name = random.choice(pool)
    return name, float(lib[name].get("start", 0))


def stack(parts, games, track, start, out, sec=CLIP, sound=None):
    lab = WORK / "overlay.png"
    overlay(games, lab)
    n = len(parts)
    fc = f"color=c=0x14081E:s={W}x1920:r=30:d={sec}[b0];"
    for i, (top, h) in enumerate(layout(n)):
        fc += (f"[{i}:v]scale={W}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{h},setsar=1[p{i}];"
               f"[b{i}][p{i}]overlay=0:{top}[b{i + 1}];")
    fc += f"[b{n}][{n}:v]overlay=0:0[v]"
    if sound:                                                # a finished reel getting the new look: its own sound, untouched
        ffmpeg(*sum([["-i", str(p)] for p in parts], []), "-i", str(lab), "-i", str(sound), "-filter_complex", fc, "-map", "[v]", "-map", f"{n + 1}:a",
               "-t", str(sec), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
               str(out), timeout=300)
        return
    fc += f";[{n + 1}:a]volume=0.5,afade=t=out:st={sec - 1:.1f}:d=1[a]"
    ffmpeg(*sum([["-i", str(p)] for p in parts], []), "-i", str(lab), "-ss", str(start), "-i", str(ROOT / "video" / "public" / "music" / track),
           "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(sec), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(out), timeout=300)


def pack(parts, out, sounds=()):
    """The clean clips of a reel in one file, one video track per game, untouched: no text, no music. The design is added when it posts
    (Dec 30), so a new design never means making the stock again. sounds: the games' own sound, one audio track each."""
    ffmpeg(*sum([["-i", str(p)] for p in [*parts, *sounds]], []), *sum([["-map", f"{i}:v:0"] for i in range(len(parts))], []),
           *sum([["-map", f"{len(parts) + i}:a:0"] for i in range(len(sounds))], []), "-c:v", "copy", *(["-c:a", "aac", "-b:a", "192k"] if sounds else []), "-movflags", "+faststart", str(out))


def finish(r, raw, out):
    """A packed reel in today's design, with its music."""
    WORK.mkdir(parents=True, exist_ok=True)
    parts = [WORK / f"track_{i}.mp4" for i in range(len(r["games"]))]
    try:
        for i, p in enumerate(parts):
            ffmpeg("-i", str(raw), "-map", f"0:v:{i}", "-c", "copy", str(p))
        if r.get("sound"):                                       # the panels whose own sound is good (engine/gamesound.py)
            try:
                from engine import gamesound
                wavs = {i: WORK / f"track_{i}.wav" for i in r["sound"] if i not in r.get("mute", [])}
                for j, i in enumerate(r["sound"]):
                    if i in r.get("mute", []):                    # found out later: not clean after all
                        continue
                    ffmpeg("-i", str(raw), "-map", f"0:a:{j}", str(wavs[i]))
                gamesound.reel(parts, r["games"], wavs, r["music"], r["start"], out, r["sec"])
                return
            except (Skip, OSError, ValueError, KeyError) as e:
                print(f"      the games' sound did not work ({str(e)[:160]}), music only")
        stack(parts, r["games"], r["music"], r["start"], out, r["sec"])
    finally:
        for p in [*parts, *WORK.glob("track_*.wav")]:
            p.unlink(missing_ok=True)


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


def stop_all():
    STOPPING.set()
    with LOCK:
        for p in list(PROCS):
            kill(p)


def get_clip(st, topic, g):
    """The best unused moment of one game that passes the check: (file, moment) or None. GTA 6's usual time of day goes first."""
    part = WORK / f"{topic}_{GAMES[g][3]}.mp4"
    for _ in range(8 if g == TOP else 6):                    # moments to try for this game
        while not fresh(st, topic, g):
            if not look(st, topic, g):
                print(f"      {g}: nothing for {topic}", flush=True)
                return None
        with LOCK:
            six = fresh(st, topic, TOP)
            tod = six[0]["tod"] if six and g != TOP else ""
            seen = {s["video"] for r in st["made"] if r["key"] == topic for s in r.get("sources", [])}      # number 2 and 3 of a theme come from other videos when there are any
            m = max(fresh(st, topic, g), key=lambda m: (m.get("q", 1080) >= 700, m["vid"] not in seen, m["tod"] == tod, m["s"]))
            spend(st, m)                                     # spent whatever happens: never tried twice
        t0 = time.time()
        try:
            if too_blurry(m["vid"], g):
                with LOCK:
                    st["branded"][m["vid"]] = True
                raise Skip(too_blurry(m["vid"], g))
            if topic in ACTION:
                got = action_clip(m, part, topic)
            else:
                got = check_first(m, topic, part.stem)
            if not got or (got[0] == "ok" and topic not in ACTION):
                clip(m, part)
                m["at"] = window(m)[0]
                got = got or verify(part, topic)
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
              f"{[int(x[0]) for x in sc] if len(sc) > 3 else [(int(s), t, c, e) for s, t, c, e in sc]}, next moment ({time.time() - t0:.0f} s)", flush=True)
    return None


def turns(st):
    """The older games, the least shown so far first."""
    n = Counter(s["game"] for r in st["made"] if r.get("games") and not r.get("bad") for s in r["sources"])
    return sorted(OLD, key=lambda g: (n[g], random.random()))


def gather(st, topic):
    """{game: (file, moment)} with GTA 6 and 2 older games (1 if no other one works out), all searched at the same time. {} if it can't."""
    queue, got = turns(st), {}

    def old():
        while True:
            with LOCK:
                if not queue or got.get(TOP) is False:
                    return
                g = queue.pop(0)
            r = get_clip(st, topic, g)
            if r:
                got[g] = r
                return

    def top():
        got[TOP] = get_clip(st, topic, TOP) or False
    with ThreadPoolExecutor(3) as ex:
        jobs = [ex.submit(f) for f in (top, old, old)]
        try:
            for j in jobs:
                j.result()
        except (KeyboardInterrupt, Stop):
            stop_all()
            raise
    if got[TOP] and len(got) > 1:
        return {g: got[g] for g in GAMES if g in got}        # newest first
    for r in got.values():                                   # no reel: the good clips go back in the pool
        if r:
            r[0].unlink(missing_ok=True)
            st["spent"][r[1]["vid"]].remove(r[1]["t"])
    return {}


def make_one(st, topic):
    """One reel for this theme, or None when GTA 6 or every older game has nothing for it."""
    label, emoji, _, _ = TOPICS[topic]
    got = gather(st, topic)
    if not got:
        return None
    games, parts, chosen = list(got), [r[0] for r in got.values()], [r[1] for r in got.values()]
    track, start = music()
    n = sum(1 for r in st["made"] if r["key"] == topic and not r.get("bad")) + 1
    name = f"evo_{topic}_{n}_{datetime.now():%Y%m%d%H%M%S}.mp4"
    final = WORK / name
    sec = LONG if topic in ACTION else CLIP
    from engine import gamesound                             # Dec 30: the sound of each game, when it has no song and nobody talking
    sounds, checked = {}, True
    for i, (g, m) in enumerate(zip(games, chosen)):
        wav = WORK / f"sound_{i}.wav"
        try:
            ok, how = gamesound.listen(gamesound.fetch(m["vid"], m["at"], sec, wav))
        except (Skip, OSError, KeyError, ValueError) as e:
            ok, how = None, str(e)[:120]
        print(f"      {g} sound: {how}", flush=True)
        checked = checked and ok is not None
        if ok:
            sounds[i] = wav
    pack(parts, final, list(sounds.values()))
    for p in [*parts, *WORK.glob("sound_*.wav")]:
        p.unlink(missing_ok=True)
    upload_asset(final)
    final.unlink(missing_ok=True)
    return {"v": 2, "raw": True, "start": start, "look": LOOK, "sec": sec, "sound": list(sounds), "checked": checked, "twice": True, "key": topic, "n": n, "file": name, "label": label, "emoji": emoji, "music": track, "games": games,
            "credits": ", ".join(dict.fromkeys(f"{m['ch'].strip()} on YouTube" for m in chosen if m.get("ch"))),
            "tod": [m["tod"] for m in chosen], "scores": [m["s"] for m in chosen], "made": date.today().isoformat(),
            "sources": [{"game": g, "video": m["vid"], "t": m["t"], "at": m.get("at")} for g, m in zip(games, chosen)]}


def make_many(n, only=None):
    WORK.mkdir(parents=True, exist_ok=True)
    st = load_stock()
    made, why = 0, "every theme is used up for now"
    try:
        CROP.update(st["crop"])
        st["crop"] = CROP
        clean_up(st)
        st["tries"] = {}                                     # a theme that found nothing last time gets new searches
        save_stock(st)
        dead = set()                                         # themes with no usable moment left this run
        last, row = None, 0                                  # the theme of the last reel, and how many of it in a row
        while made < n:
            counts = Counter(r["key"] for r in st["made"] if not r.get("bad"))
            todo = [k for k in (only or TOPICS) if k not in dead and (k != "driving" or only)]
            if not todo:
                break
            if last in todo and row < IN_A_ROW and last not in HEAVY and ready(st, last):
                topic = last                                 # good moments left: another one right away, no new search
            else:       # fewest reels first, action themes 4 reels ahead, then the ones that need no search
                topic = min(todo, key=lambda k: (counts[k] - 4 * (k in ACTION), not ready(st, k), random.random()))
            print(f"\n   {topic.upper()} #{counts[topic] + 1}")
            t0 = time.time()
            try:
                r = make_one(st, topic)
                if not r:
                    dead.add(topic)
                    spare = sum(r["key"] == "driving" for r in waiting())
                    if not only and topic not in ACTION and "driving" not in dead and spare < SPARE:
                        print(f"      nothing for {topic}, a driving reel instead", flush=True)
                        topic = "driving"
                        r = make_one(st, topic)
            except (Skip, OSError, ValueError, KeyError) as e:
                print(f"      {topic} failed: {type(e).__name__} {str(e)[:300]}")
                r = None
            if r:
                st["made"].append(r)
                made += 1
                last, row = r["key"], row + 1 if r["key"] == last else 1
                print(f"      -> {r['file']} ({' + '.join(GAMES[g][1] for g in r['games'])})  [{made}/{n} this run, {(time.time() - t0) / 60:.1f} min]", flush=True)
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
    if any(st["last"].get(k, "0000") > cutoff for k in HEAVY):
        ready = [r for r in ready if r["key"] not in HEAVY]
    if not ready:
        raise RuntimeError(f"every waiting GTA Evolution reel's theme posted in the last {GAP_DAYS} days")
    # Dec 26: one calm, one action, each in the order they were made
    was_action = bool(st["used"]) and st["used"][-1].split("_")[1] in ACTION
    r = next((r for r in ready if (r["key"] in ACTION) != was_action), ready[0])
    topic = f"evo__{r['key']}_{r['n']}"
    games = r.get("games") or ["GTA 6", "GTA 5", "GTA 4"]
    pt = 1 + sum(x["key"] == r["key"] and x["file"] in st["used"] for x in load_stock()["made"])      # counted by what was posted
    title = f"{' vs '.join(GAMES[g][1] for g in games)}: {r['label']} {r['emoji']}" + (f" Pt. {pt}" if pt > 1 else "")
    print(f"      GTA EVOLUTION: {title} ({len(left) - 1} more in stock)")
    if dry:
        return topic, None
    out = MEDIA_DIR / topic
    out.mkdir(parents=True, exist_ok=True)
    final = out / "final.mp4"
    got = requests.get(URL.format(r["file"]), timeout=180)
    got.raise_for_status()
    if r.get("raw"):                                          # clean clips: the design goes on now
        raw = out / "raw.mp4"
        raw.write_bytes(got.content)
        finish(r, raw, final)
        raw.unlink()
    else:
        final.write_bytes(got.content)
    more = {}
    try:                                                       # Dec 30: the start, the end and the like button (never blocks the post)
        from engine import wrap
        body, plain = out / "body.mp4", out / "final_facebook.mp4"
        final.rename(body)
        wrap.evo(body, final, r["key"], r["label"], games, plain=plain)
        more = {"file_facebook": str(plain)}
    except Exception as e:
        print(f"      no start and end this time ({str(e)[:300]})")
        shutil.copy(body, final)
    (out / "props.json").write_text(json.dumps({"wrap": bool(more), "headA": f"{r['label']}: {' vs '.join(GAMES[g][3] for g in reversed(games))}", "pal": "vice", "gpCredit": r["credits"]},
                                               indent=2, ensure_ascii=False))
    (out / "render.json").write_text(json.dumps({"music": r["music"]}))
    (out / "upload.json").write_text(json.dumps({
        "topic": topic, "title": title, "file": str(final), **more,
        "platforms": ["youtube", "facebook", "tiktok", "instagram"],      # Dec 26: Facebook too (it can hold back stitched clips: watch its views)
        "pinned_comment": "Which one looks the best to you? 👀",
        "description": f"{r['label']} in {' and '.join(f'{GAMES[g][1]} ({GAMES[g][3]})' for g in games)}, side by side.\n#GTA6 #GTAVI "
                       + " ".join("#" + GAMES[g][1].replace(" ", "") for g in games[1:]) + " #gaming"},
        indent=2, ensure_ascii=False))
    st["used"] = st["used"] + [r["file"]]
    st["last"][r["key"]] = today.isoformat()
    if len(left) - 1 < LOW and st.get("warned") != today.isoformat():
        from engine.texts import warn
        warn(f"⚠️ Only {len(left) - 1} GTA Evolution reels left. On the Mac: python -m engine.evolution --make 120")
        st["warned"] = today.isoformat()
    STATE.write_text(json.dumps(st, indent=2) + "\n")
    from engine import subjects
    subjects.add("evo", f"what {r['label'].lower()} looks like across the GTA games")
    return topic, final


# ---------- finished reels get the new look (Dec 26): same clips to the frame, same sound, only the design changes ----------
def old_panels(file, n):
    """How the earlier designs placed game i of n: [(top on screen, height, the filter that cuts it from the clip)]."""
    at = file[:-4].split("_")[-1].ljust(14, "0")
    cover = lambda h: f"scale={W}:{h}:force_original_aspect_ratio=increase,crop={W}:{h}"
    if at < "20261225234600":                                # the wordmark band on top, equal panels under it
        h = (1920 - HB) // n
        return [(HB + i * h, h, cover(h)) for i in range(n)]
    if n == 3 and at >= "20261226001200":
        return [(90 + i * 570, 570, cover(570)) for i in range(3)]
    if n == 3:
        return [(58, 642, f"{cover(TALL)},crop={W}:642:0:0"), (700, 450, f"{cover(TALL)},crop={W}:450:0:192"), (1150, 642, f"{cover(TALL)},crop={W}:642:0:192")]
    cut = (0, 80) if at < "20261226001200" else (40, 40)
    return [(170 + i * 754, 754, f"{cover(TALL)},crop={W}:754:0:{cut[i]}") for i in range(2)]


def tiny(src, vf):
    """Every frame at 30 a second as a small grey picture, brightness evened out, to compare two videos."""
    import numpy as np
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-an", "-vf", f"fps=30,{vf},scale=48:27:flags=area,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, timeout=180).stdout
    a = np.frombuffer(out, np.uint8)[:len(out) // 1296 * 1296].reshape(-1, 1296).astype(np.float32)
    a = a - a.mean(1, keepdims=True)
    return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-3)


def find_in(raw, final, panel):
    """(seconds into raw where the finished reel's clip starts, how sure 0 to 1), from the part of the panel with no text on it."""
    import numpy as np
    top, h, vf = panel
    y0, y1 = max(int(h * 0.3), 420 - top), min(int(h * 0.85), 1880 - top)
    spot = f"crop={int(W * 0.4)}:{(y1 - y0) // 2 * 2}:{int(W * 0.42)}:"
    a, b = tiny(final, f"{spot}{top + y0}"), tiny(raw, f"{vf},{spot}{y0}")
    pick = np.arange(3, len(a) - 3, 10)
    if len(b) < len(a) or not len(pick):
        return 0.0, 0.0
    sure = [float((a[pick] * b[pick + o]).sum(1).mean()) for o in range(len(b) - len(a) + 1)]
    o = int(np.argmax(sure))
    return o / 30, sure[o]


def restyle_one(r, old):
    """Downloads the same moments again, finds the exact frame each clip starts at, and builds the reel in the new look. Returns its file."""
    sec, games = round(length(old), 2), r.get("games") or ["GTA 6", "GTA 5", "GTA 4"]
    where = old_panels(r["file"], len(games))

    def one(i):
        m, part = r["sources"][i], WORK / f"re_{i}.mp4"
        raw = WORK / f"re_{i}_long.mp4"
        clip({"vid": m["video"], "t": m["t"]}, raw, max(0, min(int(m["t"] - RAW / 2), int(info(m["video"])["dur"] - RAW - 1))), RAW)
        at, sure = find_in(raw, old, where[i])
        if sure < 0.6:                                       # the right clip gives 0.8 to 1, a wrong one 0.1 at most
            raise Skip(f"{games[i]}: could not find the same clip again ({sure:.2f})")
        ffmpeg("-ss", f"{at:.4f}", "-i", raw, "-t", sec, "-an", "-r", "30", *KEEP, part)
        if length(part) < sec - 0.2:
            raise Skip(f"{games[i]}: the clip came out too short")
        return part
    try:
        with ThreadPoolExecutor(3) as ex:
            parts = list(ex.map(one, range(len(games))))
        new = WORK / f"{r['file'][:-4]}t.mp4"
        stack(parts, games, None, 0, new, sec, sound=old)
        return new
    finally:
        for f in WORK.glob("re_*"):
            f.unlink(missing_ok=True)


def restyle():
    """Every waiting reel made with an older design. One that can't be redone stays as it is. True when it went through the whole list."""
    import requests
    WORK.mkdir(parents=True, exist_ok=True)
    st = load_stock()
    CROP.update(st["crop"])
    names = {r["file"] for r in waiting()}
    todo = [r for r in st["made"] if r["file"] in names and not r.get("raw") and r.get("look") != LOOK]
    print(f"\n   NEW LOOK for {len(todo)} finished reels", flush=True)
    done = 0
    try:
        for k, r in enumerate(todo, 1):
            t0, old, new = time.time(), WORK / f"old_{r['file']}", None
            try:
                wait_online()
                got = requests.get(URL.format(r["file"]), timeout=180)
                got.raise_for_status()
                old.write_bytes(got.content)
                new = restyle_one(r, old)
                upload_asset(new)
                subprocess.run(["git", "pull", "--rebase", "--autostash"], cwd=ROOT, capture_output=True, timeout=90)
                if r["file"] in load_state()["used"]:        # it posted in the meantime: swapping it now would post it twice
                    print(f"      {k}/{len(todo)} {r['label']}: just posted, left alone", flush=True)
                    continue
                r["file"], r["look"] = new.name, LOOK
                save_stock(st)
                push_stock()
                done += 1
                print(f"      {k}/{len(todo)} {r['label']}: done ({time.time() - t0:.0f} s)", flush=True)
            except (Skip, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
                print(f"      {k}/{len(todo)} {r['label']}: kept the old look ({str(e)[:140]})", flush=True)
            finally:
                for f in (old, new):
                    if f:
                        f.unlink(missing_ok=True)
        print(f"\n   {done} of {len(todo)} reels have the new look", flush=True)
        return True
    except (KeyboardInterrupt, Stop) as e:
        stop_all()
        save_stock(st)
        print(f"\n   stopped ({str(e) or 'you stopped it'}): {done} of {len(todo)} reels have the new look, the rest are untouched", flush=True)
        return False


def sounds():
    """Tries again the game sounds that Google never got to check, in the waiting clean reels."""
    import requests
    from engine import gamesound
    WORK.mkdir(parents=True, exist_ok=True)
    st = load_stock()
    CROP.update(st["crop"])
    names = {r["file"] for r in waiting()}
    todo = [r for r in st["made"] if r["file"] in names and r.get("raw") and not r.get("checked")]
    print(f"      {len(todo)} reels with sounds to check again", flush=True)
    for r in todo:
        print(f"   {r['label']} {r['n']}", flush=True)
        old, new = WORK / f"sound_{r['file']}", None
        try:
            got = requests.get(URL.format(r["file"]), timeout=300)
            got.raise_for_status()
            old.write_bytes(got.content)
            new, have, done = gamesound.rescue(r, old)
            if new and len(have) >= len(r.get("sound") or []):
                upload_asset(new)
                subprocess.run(["git", "pull", "--rebase", "--autostash"], cwd=ROOT, capture_output=True, timeout=90)
                if r["file"] in load_state()["used"]:        # it posted in the meantime: swapping it now would post it twice
                    print("      just posted, left alone")
                    continue
                r["file"], r["sound"], r["twice"] = new.name, have, True
                r.pop("mute", None)
            r["checked"] = done
            save_stock(st)
            push_stock()
        except (Skip, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
            print(f"      left as it is ({str(e)[:160]})", flush=True)
        finally:
            for f in (old, new):
                if f:
                    f.unlink(missing_ok=True)


DOUBT = {"evo_shootout_2_20261231150909s.mp4": [2]}          # Google said "a song in it" once: stays muted


def recheck():
    """The sounds saved after one check only (before Dec 31, 4 PM) are listened to again, from the saved reel. Not clean: muted."""
    import requests
    from engine import gamesound
    WORK.mkdir(parents=True, exist_ok=True)
    st = load_stock()
    names = {r["file"] for r in waiting()}
    todo = [r for r in st["made"] if r["file"] in names and r.get("sound") and not r.get("twice")]
    if todo:
        print(f"      {len(todo)} reels with sounds to check twice", flush=True)
    for r in todo:
        print(f"   {r['label']} {r['n']}", flush=True)
        f = WORK / f"twice_{r['file']}"
        mute, done = set(r.get("mute", [])) | set(DOUBT.get(r["file"], [])), True
        try:
            got = requests.get(URL.format(r["file"]), timeout=300)
            got.raise_for_status()
            f.write_bytes(got.content)
            for j, i in enumerate(r["sound"]):
                if i in mute:
                    print(f"      {r['games'][i]} sound: muted (Google was not sure)", flush=True)
                    continue
                wav = WORK / f"twice_{j}.wav"
                ffmpeg("-i", f, "-map", f"0:a:{j}", wav)
                ok, how = gamesound.listen(wav)
                wav.unlink(missing_ok=True)
                print(f"      {r['games'][i]} sound: {how}", flush=True)
                done = done and ok is not None
                if ok is False:
                    mute.add(i)
            r["mute"], r["twice"] = sorted(mute), done
            save_stock(st)
            push_stock()
        except (Skip, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
            print(f"      left as it is ({str(e)[:160]})", flush=True)
        finally:
            f.unlink(missing_ok=True)


def watch():
    """The newest clean reel as it will post (without the start and end)."""
    import requests
    r = next((r for r in reversed(load_stock()["made"]) if r.get("raw") and not r.get("bad")), None)
    if not r:
        return print("      no new reel yet: python -m engine.evolution --make 1")
    WORK.mkdir(parents=True, exist_ok=True)
    raw, out = WORK / "watch_raw.mp4", MEDIA_DIR / "evolution_newest.mp4"
    got = requests.get(URL.format(r["file"]), timeout=300)
    got.raise_for_status()
    raw.write_bytes(got.content)
    finish(r, raw, out)
    raw.unlink()
    print(f"      {r['label']}: you hear {', '.join(r['games'][i] for i in reversed(r.get('sound') or []) if i not in r.get('mute', [])) or 'only the music (no good game sound)'}\n      {out}")
    if sys.platform == "darwin":
        subprocess.run(["open", str(out)])


def running():
    """The process number of the run in progress on this Mac (terminal or background), or None."""
    try:
        pid = int((WORK / "run.pid").read_text())
        cmd = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
        return pid if "engine.evolution" in cmd or "evolution.py" in cmd else None
    except (OSError, ValueError):
        return None


def background(a):
    """--background starts the run in its own session (closing the terminal doesn't matter), --status shows it, --stop ends it cleanly."""
    log, pid = WORK / "background.log", running()
    if a.stop:
        if not pid:
            return print("      nothing is running")
        os.kill(pid, signal.SIGINT)
        print("      stopping, it saves first...", flush=True)
        for _ in range(180):
            time.sleep(1)
            if not running():
                return print(f"      stopped. {len(waiting())} reels waiting to post.")
        return print("      still saving, check again with --status")
    if a.background:
        if pid:
            return print("      already running, nothing started")
        WORK.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-u", "-m", "engine.evolution", "--make", str(a.make or 30), *(["--restyle"] if a.restyle else []), *(["--only", *a.only] if a.only else [])]
        with open(log, "w") as f:
            p = subprocess.Popen(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        (WORK / "run.pid").write_text(str(p.pid))
        if shutil.which("caffeinate"):                       # keeps the Mac awake until the run ends
            subprocess.Popen(["caffeinate", "-i", "-w", str(p.pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return print(f"      started in the background: up to {a.make or 30} new reels. You can close the terminal, but keep the laptop open.")
    print("      RUNNING" if pid else "      NOT RUNNING", f"({len(waiting())} reels waiting to post)")
    if log.exists():
        print("\n".join(log.read_text(errors="replace").splitlines()[-15:]))


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--make", type=int, help="make up to this many new reels (on the Mac)")
    ap.add_argument("--only", nargs="*", choices=list(TOPICS))
    ap.add_argument("--left", action="store_true")
    ap.add_argument("--restyle", action="store_true", help="the waiting reels get the newest design, same clips (before --make)")
    ap.add_argument("--sounds", action="store_true", help="tries again the game sounds that could not be checked, in the reels already made")
    ap.add_argument("--watch", action="store_true", help="the newest reel with the design and the sounds on it, opened here; posts nothing")
    ap.add_argument("--background", action="store_true", help="with --make: keeps going with the terminal closed")
    ap.add_argument("--status", action="store_true", help="is it running, and its last lines")
    ap.add_argument("--stop", action="store_true", help="stops the background run cleanly")
    a = ap.parse_args()
    if a.sounds or a.watch:
        if a.sounds and running() not in (None, os.getpid()):
            raise SystemExit("      already running in the background. Stop it first: python -m engine.evolution --stop")
        if a.sounds:
            sounds()
            recheck()
        if a.watch:
            watch()
    elif a.background or a.status or a.stop:
        background(a)
    elif a.make or a.restyle:
        if running() not in (None, os.getpid()):             # two runs at once would overwrite each other's list
            raise SystemExit("      already running in the background. Stop it first: python -m engine.evolution --stop")
        WORK.mkdir(parents=True, exist_ok=True)
        (WORK / "run.pid").write_text(str(os.getpid()))
        if (not a.restyle or restyle()) and a.make:
            make_many(a.make, a.only)
    else:
        print(f"{len(waiting())} GTA Evolution reels waiting to post")
