"""Tonight's story exactly as it will post, to watch first. Posts nothing, saves no state. Also makes the voices the waiting stories still need.

    python -m tools.story_test            the next story      (--n 2: the one after)
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime

from config import MEDIA_DIR

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--find", nargs="+", default=[], help="the stories with these words in the title, one video each")
    a = ap.parse_args()
    from tools.story_mock import gemini_key
    os.environ["GEMINI_API_KEY"] = gemini_key()
    from engine import norepeat, story2
    from engine import vicestory as V
    left = [c for c in json.loads(V.READY.read_text()) if not norepeat.seen("vicestory", c["title"])]
    for who in dict.fromkeys(n for c in left for n in story2.people(V.cast_of(c))):
        try:
            story2.ensure([who])
        except Exception as e:
            print(f"      no voice for {who} yet, it gets made when its story posts ({str(e)[:160]})")
    for c in [c for w in a.find for c in left if w.lower() in c["title"].lower()] or [left[a.n - 1]]:
        _, final = V.make(mock=True, story=c, cast=V.cast_of(c), name=f"story__test_{datetime.now():%H%M%S}")
        print(f"      done: {final}")
        if sys.platform == "darwin":
            subprocess.run(["open", str(final or MEDIA_DIR)])
