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
    from dotenv import load_dotenv
    load_dotenv(".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, default=1)
    ap.add_argument("--nocheck", action="store_true", help="skip the fact check")
    a = ap.parse_args()
    name, final = build(a.ep, not a.nocheck)
    print(f"      rendered: {final}")
    subprocess.run(["osascript", "-e", 'quit app "QuickTime Player"'])
    subprocess.run(["open", str(final)])
