"""LEONIDA VS REAL LIFE: a series of map explainers, GTA 6's Leonida next to the real Florida (Nov 30 2026).

100% our own reels (real map data, our graphics, checked facts), one episode a day in the 3:07 PM explainer slot until the
series is done; then that slot goes back to the automatic explainers. Each episode is a hand-written spec for the map canvas
of engine/autoexplain.py, with a series tag on the masthead. Before posting, Haiku checks the facts with web search (a few
cents); an episode that fails is skipped that day and retried the next.

Place pairings come from Rockstar's official region list and the big GTA sites (GTABase, PC Gamer, GTA Boom), which agree.

    python -m engine.leonida --ep 1      render one episode (no posting) and open it
"""
import argparse
import json
from datetime import date

from config import DATA_DIR, MEDIA_DIR

STATE = DATA_DIR / "leonida.json"
SERIES = "LEONIDA VS REAL LIFE"

FLORIDA = [-87.7, 24.4, -79.8, 31.1]
PINS = {"vc": {"id": "vc", "name": "Vice City", "lon": -80.19, "lat": 25.77},
        "keys": {"id": "keys", "name": "Leonida Keys", "lon": -81.09, "lat": 24.71},
        "glades": {"id": "glades", "name": "Grassrivers", "lon": -80.90, "lat": 25.60},
        "amb": {"id": "amb", "name": "Ambrosia", "lon": -80.93, "lat": 26.75},
        "pg": {"id": "pg", "name": "Port Gellhorn", "lon": -85.66, "lat": 30.16},
        "hill": {"id": "hill", "name": "Britton Hill", "lon": -86.28, "lat": 30.99}}

EPISODES = [
    {"ep": 1, "topic": "leonida_map",
     "title": "GTA 6's Map Is Real Florida: Every Region Explained 🌴",
     "description": "Every region of GTA 6's Leonida and the real Florida place it copies, from Vice City to the Keys. "
                    "Leonida vs Real Life, episode 1. #gta6 #gta6map #leonida #vicecity #florida",
     "pinned": "Which region are you driving to first? 👇",
     "data": {"focus": "USA", "bbox": FLORIDA, "cities": 0, "city_labels": 0, "areas": [], "pins": list(PINS.values())},
     "facts": [{"claim": "The Overseas Highway through the Florida Keys is about 113 miles long", "source": "Florida Keys official site"},
               {"claim": "Britton Hill, Florida's highest point, is 345 feet high, the lowest state high point in the US", "source": "USGS"}],
     "beats": [
        {"say": "GTA 6's map, Leonida, is Florida. Here's where its regions are in real life.", "head": ["LEONIDA IS ", "FLORIDA", ""], "focus": "all", "tilt": 10},
        {"say": "Vice City is Miami, from South Beach to the cruise port.", "head": ["VICE CITY = ", "MIAMI", ""], "show": ["pin:vc"], "focus": "pin:vc"},
        {"say": "The Leonida Keys are the Florida Keys, a long chain of islands and bridges.", "head": ["LEONIDA KEYS = ", "FLORIDA KEYS", ""],
         "show": ["pin:keys"], "focus": "pin:keys", "card": {"big": "113 mi", "line": "Overseas Highway through the real Keys", "src": "Florida Keys official site"}},
        {"say": "Grassrivers is the Everglades: swamps, airboats and gators.", "head": ["GRASSRIVERS = ", "EVERGLADES", ""], "show": ["pin:glades"], "focus": "pin:glades"},
        {"say": "Ambrosia is the sugar country around Lake Okeechobee.", "head": ["AMBROSIA = ", "SUGAR TOWN", ""], "show": ["pin:amb"], "focus": "pin:amb"},
        {"say": "Port Gellhorn is the worn-out Gulf coast, like Panama City.", "head": ["PORT GELLHORN = ", "PANHANDLE", ""], "show": ["pin:pg"], "focus": "pin:pg"},
        {"say": "Then Mount Kalaga. But real Florida's highest point is a hill.", "head": ["FLORIDA HAS ", "NO MOUNTAINS", ""], "show": ["pin:hill"], "focus": "pin:hill",
         "card": {"big": "345 ft", "line": "Florida's highest point, the lowest of any state", "src": "USGS"}},
        {"say": "Which region are you driving to first?", "head": ["WHICH REGION ", "FIRST", "?"], "ask": True, "focus": "pin:amb"}]},
    {"ep": 2, "topic": "leonida_keys",
     "title": "GTA 6's Leonida Keys vs the Real Florida Keys 🏝️",
     "description": "Key Lento is Key Largo, and the road ends closer to Cuba than to Miami. Leonida vs Real Life, episode 2. "
                    "#gta6 #gta6map #leonidakeys #floridakeys #keywest",
     "pinned": "Would you drive the Seven Mile Bridge in GTA 6? 👇",
     "data": {"focus": "USA", "bbox": [-82.0, 24.4, -80.0, 25.9], "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "largo", "name": "Key Largo", "lon": -80.45, "lat": 25.09},
                       {"id": "bridge", "name": "Seven Mile Bridge", "lon": -81.17, "lat": 24.70},
                       {"id": "kw", "name": "Key West", "lon": -81.78, "lat": 24.555},
                       {"id": "mia", "name": "Miami", "lon": -80.19, "lat": 25.77}]},
     "facts": [{"claim": "The Overseas Highway in the Florida Keys is about 113 miles long", "source": "Florida Keys official site"},
               {"claim": "Key West is about 90 miles from Cuba", "source": "Florida Keys official site"}],
     "beats": [
        {"say": "GTA 6's Leonida Keys are the real Florida Keys. Let's drive them.", "head": ["THE KEYS ARE ", "REAL", ""], "focus": "all", "tilt": 10},
        {"say": "The game's Key Lento is Key Largo, the first big island.", "head": ["KEY LENTO = ", "KEY LARGO", ""], "show": ["pin:largo"], "focus": "pin:largo"},
        {"say": "One road links them all: the Overseas Highway.", "head": ["ONE ROAD, ", "113 MILES", ""], "focus": "all",
         "card": {"big": "113 mi", "line": "the Overseas Highway, island to island", "src": "Florida Keys official site"}},
        {"say": "Its most famous part is a bridge almost 7 miles long.", "head": ["A ", "7-MILE", " BRIDGE"], "show": ["pin:bridge"], "focus": "pin:bridge"},
        {"say": "The road ends in Key West, at the bottom of the US.", "head": ["THE END: ", "KEY WEST", ""], "show": ["pin:kw"], "focus": "pin:kw"},
        {"say": "From there, Cuba is closer than Miami.", "head": ["CLOSER TO ", "CUBA", ""], "show": ["pin:mia"], "focus": "all",
         "card": {"big": "90 mi", "line": "from Key West to Cuba", "src": "Florida Keys official site"}},
        {"say": "Would you drive the whole Keys in GTA 6?", "head": ["DRIVE IT ", "ALL", "?"], "ask": True, "focus": "all"}]},
    {"ep": 3, "topic": "leonida_grassrivers",
     "title": "GTA 6's Grassrivers vs the Real Everglades 🐊",
     "description": "Grassrivers is the Everglades, where gators and crocodiles live side by side, and giant pythons too. "
                    "Leonida vs Real Life, episode 3. #gta6 #gta6map #grassrivers #everglades #florida",
     "pinned": "Gator or python: which one scares you more? 👇",
     "data": {"focus": "USA", "bbox": [-81.7, 24.9, -80.1, 26.4], "cities": 0, "city_labels": 0,
              "areas": [{"id": "park", "kind": "circle", "lon": -80.90, "lat": 25.40, "km": 45, "label": "Everglades National Park"}],
              "pins": [{"id": "flam", "name": "Flamingo", "lon": -80.92, "lat": 25.14},
                       {"id": "shark", "name": "Shark Valley", "lon": -80.77, "lat": 25.76},
                       {"id": "mia", "name": "Miami", "lon": -80.19, "lat": 25.77}]},
     "facts": [{"claim": "Everglades National Park covers about 1.5 million acres", "source": "National Park Service"},
               {"claim": "The Everglades is the only place in the world where alligators and crocodiles live side by side", "source": "National Park Service"},
               {"claim": "Burmese pythons are an invasive species established in the Everglades", "source": "National Park Service"}],
     "beats": [
        {"say": "GTA 6's Grassrivers is the real Everglades, right next to Miami.", "head": ["GRASSRIVERS = ", "EVERGLADES", ""], "show": ["pin:mia"], "focus": "all", "tilt": 10},
        {"say": "The real park is huge: a river of grass across the tip of Florida.", "head": ["A ", "RIVER", " OF GRASS"], "show": ["area:park"], "focus": "area:park",
         "card": {"big": "1.5M", "line": "acres in Everglades National Park", "src": "National Park Service"}},
        {"say": "It's the only place on Earth where gators and crocodiles live together.", "head": ["GATORS + ", "CROCS", ""], "show": ["pin:flam"], "focus": "pin:flam"},
        {"say": "Airboats run the shallow water, just like in the game.", "head": ["AIRBOATS ", "EVERYWHERE", ""], "show": ["pin:shark"], "focus": "pin:shark"},
        {"say": "And there's a monster the game skipped: giant pythons.", "head": ["THE REAL ", "MONSTER", ""], "focus": "area:park"},
        {"say": "Pet pythons got loose, and now they live wild in the swamp.", "head": ["PYTHONS ", "GONE WILD", ""], "focus": "area:park"},
        {"say": "Gator or python: which one scares you more?", "head": ["GATOR OR ", "PYTHON", "?"], "ask": True, "focus": "area:park"}]},
    {"ep": 4, "topic": "leonida_ambrosia",
     "title": "GTA 6's Ambrosia vs Real Florida Sugar Country 🍬",
     "description": "Ambrosia and Lake Leonida copy Clewiston and Lake Okeechobee, Florida's biggest lake. "
                    "Leonida vs Real Life, episode 4. #gta6 #gta6map #ambrosia #lakeokeechobee #florida",
     "pinned": "Would you live in Ambrosia? 👇",
     "data": {"focus": "USA", "bbox": [-82.4, 25.6, -79.9, 27.9], "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "amb", "name": "Clewiston", "lon": -80.93, "lat": 26.754},
                       {"id": "lake", "name": "Lake Okeechobee", "lon": -80.83, "lat": 26.95}]},
     "facts": [{"claim": "Lake Okeechobee covers about 730 square miles and is the largest freshwater lake in Florida", "source": "South Florida Water Management District"},
               {"claim": "Clewiston, Florida calls itself America's Sweetest Town because of its sugar industry", "source": "City of Clewiston"}],
     "beats": [
        {"say": "GTA 6's Ambrosia is real. It's Florida's sugar country.", "head": ["AMBROSIA IS ", "REAL", ""], "focus": "all", "tilt": 10},
        {"say": "Lake Leonida in the game is Lake Okeechobee.", "head": ["LAKE LEONIDA = ", "OKEECHOBEE", ""], "show": ["pin:lake"], "focus": "pin:lake"},
        {"say": "It's the biggest lake in Florida by far.", "head": ["FLORIDA'S ", "BIGGEST", " LAKE"], "focus": "all",
         "card": {"big": "730 sq mi", "line": "Lake Okeechobee, Florida's largest lake", "src": "South Florida Water Management District"}},
        {"say": "Ambrosia's sugar refinery copies the town of Clewiston.", "head": ["AMBROSIA = ", "CLEWISTON", ""], "show": ["pin:amb"], "focus": "pin:amb"},
        {"say": "Clewiston's real nickname: America's Sweetest Town.", "head": ["AMERICA'S ", "SWEETEST", " TOWN"], "focus": "pin:amb"},
        {"say": "Sugar cane fields cover the land around the lake.", "head": ["ALL ", "SUGAR", " CANE"], "focus": "pin:lake"},
        {"say": "Would you live in Ambrosia?", "head": ["LIVE IN ", "AMBROSIA", "?"], "ask": True, "focus": "pin:amb"}]},
    {"ep": 5, "topic": "leonida_gellhorn",
     "title": "GTA 6's Port Gellhorn vs the Real Florida Panhandle 🏖️",
     "description": "Port Gellhorn copies Florida's Panhandle coast, the part of Florida that runs on a different clock. "
                    "Leonida vs Real Life, episode 5. #gta6 #gta6map #portgellhorn #panamacitybeach #florida",
     "pinned": "Did you know Florida has two time zones? 👇",
     "data": {"focus": "USA", "bbox": [-87.7, 29.4, -84.0, 31.1], "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "pcb", "name": "Panama City Beach", "lon": -85.80, "lat": 30.18},
                       {"id": "pen", "name": "Pensacola", "lon": -87.22, "lat": 30.42},
                       {"id": "tz", "name": "Time zone line", "lon": -84.98, "lat": 30.45}]},
     "facts": [{"claim": "Most of the Florida Panhandle, west of the Apalachicola River, is in the Central Time Zone", "source": "US Department of Transportation"},
               {"claim": "Panama City Beach has about 27 miles of beaches", "source": "Visit Panama City Beach"}],
     "beats": [
        {"say": "GTA 6's Port Gellhorn is Florida's forgotten coast: the Panhandle.", "head": ["PORT GELLHORN = ", "PANHANDLE", ""], "focus": "all", "tilt": 10},
        {"say": "It looks a lot like Panama City Beach, with cheap motels and strip malls.", "head": ["LOOKS LIKE ", "PANAMA CITY", ""], "show": ["pin:pcb"], "focus": "pin:pcb"},
        {"say": "The real one has miles and miles of white sand.", "head": ["MILES OF ", "SAND", ""], "focus": "pin:pcb",
         "card": {"big": "27 mi", "line": "of beaches in Panama City Beach", "src": "Visit Panama City Beach"}},
        {"say": "Now the weird part: this river splits Florida in two.", "head": ["ONE RIVER, ", "TWO CLOCKS", ""], "show": ["pin:tz"], "focus": "pin:tz"},
        {"say": "West of it, most of the Panhandle runs one hour behind Miami.", "head": ["ONE HOUR ", "BEHIND", ""], "show": ["pin:pen"], "focus": "all",
         "card": {"big": "1 hour", "line": "the Panhandle's clock vs Miami's", "src": "US Department of Transportation"}},
        {"say": "Same state, two time zones.", "head": ["SAME STATE, ", "2 CLOCKS", ""], "focus": "pin:tz"},
        {"say": "Did you know Florida had two time zones?", "head": ["DID YOU ", "KNOW", "?"], "ask": True, "focus": "pin:tz"}]},
    {"ep": 6, "topic": "leonida_wildlife",
     "title": "GTA 6's Wild Animals vs Real Florida's 🐊🐍",
     "description": "GTA 6 is full of gators. Real Florida has more than a million, plus pythons, crocodiles and rare panthers. "
                    "Leonida vs Real Life, episode 6. #gta6 #gta6animals #florida #alligator #everglades",
     "pinned": "Which animal are you running from first? 👇",
     "data": {"focus": "USA", "bbox": FLORIDA, "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "pan", "name": "Panthers", "lon": -81.35, "lat": 26.15},
                       {"id": "croc", "name": "Crocodiles", "lon": -80.75, "lat": 25.15},
                       {"id": "py", "name": "Pythons", "lon": -80.75, "lat": 25.65}]},
     "facts": [{"claim": "Florida has about 1.3 million wild alligators, found in all 67 counties", "source": "Florida Fish and Wildlife Conservation Commission"},
               {"claim": "There are about 120 to 230 adult Florida panthers in the wild", "source": "Florida Fish and Wildlife Conservation Commission"}],
     "beats": [
        {"say": "GTA 6 is full of gators. Real Florida has way more than you think.", "head": ["REAL FLORIDA ", "GATORS", ""], "focus": "all", "tilt": 10},
        {"say": "There are over a million wild alligators, in every county of the state.", "head": ["OVER A ", "MILLION", ""], "focus": "all",
         "card": {"big": "1.3M", "line": "wild alligators in Florida", "src": "Florida Fish and Wildlife Conservation Commission"}},
        {"say": "Crocodiles live here too, but only at the very southern tip.", "head": ["CROCS AT ", "THE TIP", ""], "show": ["pin:croc"], "focus": "pin:croc"},
        {"say": "Giant pythons live wild in the Everglades.", "head": ["PYTHONS ", "IN THE SWAMP", ""], "show": ["pin:py"], "focus": "pin:py"},
        {"say": "And the rarest: the Florida panther, hiding in the southwest.", "head": ["THE ", "PANTHER", ""], "show": ["pin:pan"], "focus": "pin:pan"},
        {"say": "Only a couple hundred are left in the wild.", "head": ["ONLY ", "~200", " LEFT"], "focus": "pin:pan",
         "card": {"big": "120-230", "line": "adult Florida panthers in the wild", "src": "Florida Fish and Wildlife Conservation Commission"}},
        {"say": "Which one are you running from first?", "head": ["RUN FROM ", "WHICH", "?"], "ask": True, "focus": "pin:py"}]},
]


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {"done": [], "last": None}


def build(ep, check=True):
    """Fact check, props, render. Returns (name, final) or raises."""
    from engine import autoexplain as ax
    e = next(x for x in EPISODES if x["ep"] == ep)
    spec = {"canvas": "map", **{k: e[k] for k in ("topic", "title", "description", "data", "beats", "facts")}, "pinned": e["pinned"]}
    if check:
        ok, info = ax.factcheck(ax.Meter(), spec)
        if not ok:
            raise ValueError(f"facts did not pass: {info}")
    props = ax.to_props(spec)
    props["series"] = f"{SERIES} · EP {ep}"
    name = f"series__{e['topic']}"
    out = MEDIA_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    final, _ = ax.render(props, out, name)
    (out / "upload.json").write_text(json.dumps({"topic": name, "title": e["title"], "description": e["description"],
                                                 "pinned_comment": e["pinned"], "file": str(final)}, indent=2, ensure_ascii=False))
    return name, final


def next_episode(dry=False, today=None):
    """Today's episode (one a day), or (None, None) when the series is done, already ran today, or failed."""
    from engine.texts import warn
    today = (today or date.today()).isoformat()
    st = load()
    left = [e["ep"] for e in EPISODES if e["ep"] not in st["done"]]
    if not left or st.get("last") == today:
        return None, None
    try:
        name, final = build(left[0])
    except Exception as e:
        if not dry:
            warn(f"🌴 {SERIES} EP {left[0]} skipped today: {str(e)[:300]}")
        print(f"      series failed: {e}")
        return None, None
    if not dry:
        st["done"].append(left[0])
        st["last"] = today
        STATE.write_text(json.dumps(st, indent=2))
    return name, final


if __name__ == "__main__":
    import subprocess
    import time
    from dotenv import load_dotenv
    load_dotenv(".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, default=1)
    ap.add_argument("--nocheck", action="store_true", help="skip the fact check")
    a = ap.parse_args()
    name, final = build(a.ep, not a.nocheck)
    print(f"      rendered: {final}")
    subprocess.run(["osascript", "-e", 'quit app "QuickTime Player"'])
    time.sleep(2)                                     # QuickTime needs a moment to close before open works
    subprocess.run(["open", str(final)])
