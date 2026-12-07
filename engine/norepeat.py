"""Never repeat a reel (Dec 7, 2026, a hard rule).

Every format names what makes one of its reels "the same reel" (its key), and nothing renders a key that was already used:
    stockrace   the theme ("car stocks" is one reel, whatever the start year: a later start year is the same race)
    barrace     the theme ("the biggest economies" is one reel; World Bank data barely moves in a year)
    moneyscale  the hero company (the same stock stacked again is the same reel)
    vicestory   the story's title and its secret (the writer also gets the last 30 premises to avoid)
    explainers, Leonida episodes and stream clips already never repeat (they keep their own lists of what was made)
Coins, flip, pawn and higher or lower are out of the rotation (they could only ever make 1 to 9 different reels).

When a format runs out of new keys it simply can't make a reel: the slot falls through to the next format, and Telegram
gets a warning once so the bank gets refilled. data/norepeat.json is kept in the repo by the workflows.

    python -m engine.norepeat          what each format has used and has left
"""
import json
import re

from config import DATA_DIR

FILE = DATA_DIR / "norepeat.json"


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def load():
    if FILE.exists():
        return json.loads(FILE.read_text())
    return seed()


def seed():
    """The first time: what already posted counts as used."""
    st = {}
    try:
        from engine import stockrace
        st["stockrace"] = sorted({u.split("__")[0] for u in stockrace.load_state().get("used", [])})
    except Exception:
        st["stockrace"] = []
    try:
        from engine import barrace
        n = barrace.load_state().get("count", 0)
        keys = list(barrace.THEMES)
        st["barrace"] = keys[:n]
    except Exception:
        st["barrace"] = []
    try:
        from engine import moneyscale
        st["moneyscale"] = sorted({t.split("__")[1] for t in moneyscale.done_list()})
    except Exception:
        st["moneyscale"] = []
    st["vicestory"] = []
    return st


def used(fmt):
    return set(load().get(fmt, []))


def seen(fmt, key):
    return norm(key) in {norm(k) for k in used(fmt)}


def mark(fmt, *keys):
    st = load()
    st.setdefault(fmt, [])
    for k in keys:
        if k and not seen(fmt, k):
            st[fmt].append(str(k))
    FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n")


def exhausted(fmt, what):
    """A format with nothing new left: one Telegram warning, then the slot falls through to another format."""
    try:
        from engine.texts import warn
        warn(f"⚠️ {fmt}: no new {what} left, so it made nothing (never repeat). Add more to its bank.")
    except Exception:
        pass
    raise RuntimeError(f"{fmt}: every {what} has been used (never repeat)")


if __name__ == "__main__":
    st = load()
    for k, v in st.items():
        print(f"{k:<12} {len(v)} used: {', '.join(v[-12:])}")
    try:
        from engine import stockrace, barrace
        print(f"stockrace left: {sorted(set(stockrace.THEMES) - set(st.get('stockrace', [])))}")
        print(f"barrace left:   {sorted(set(barrace.THEMES) - set(st.get('barrace', [])))}")
    except Exception as e:
        print(e)
