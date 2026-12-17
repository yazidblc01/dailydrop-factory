"""One music picker for every format: the least recently used track that fits the mood, so the whole library rotates.

The library is data/music.json (one entry per file in video/public/music: pool tags, intro seconds to skip, credit line).
Pool tags: gta (anything for the GTA channel), hype (races, fast edits), fun (comedy, the Vice City Story), tense,
invest and wb (the older finance formats). data/music_used.json remembers when each track was last used.

    from engine import music
    name = music.pick("hype", topic)          # a file name in video/public/music, or None if the folder is empty
    name, start = music.pick_start("gta", topic)
"""
import hashlib
import json
import os
from datetime import datetime, timezone

from config import DATA_DIR
from engine.render import PUBLIC, load_music_lib

USED = DATA_DIR / "music_used.json"


def pick(mood=None, seed=""):
    folder = PUBLIC / "music"
    files = sorted(f.name for f in folder.glob("*.mp3")) if folder.exists() else []
    if not files:
        return None
    lib = load_music_lib()
    pool = [f for f in files if mood in lib.get(f, {}).get("pool", [])] if mood else []
    pool = pool or files
    try:
        used = json.loads(USED.read_text()) if USED.exists() else {}
    except Exception:
        used = {}
    # never used first, then the oldest; ties broken by the seed so two runs on the same day don't all take one track
    pool.sort(key=lambda f: (used.get(f, ""), hashlib.md5(f"{seed}{f}".encode()).hexdigest()))
    name = pool[0]
    if not os.environ.get("GITHUB_ACTIONS"):
        return name  # tests on the Mac don't touch the rotation (only the posting runs do), so pulls never conflict
    used[name] = datetime.now(timezone.utc).isoformat()
    try:
        USED.write_text(json.dumps(used, indent=2, sort_keys=True))
    except Exception:
        pass
    return name


def pick_start(mood=None, seed=""):
    name = pick(mood, seed)
    return name, float(load_music_lib().get(name, {}).get("start", 0)) if name else 0
