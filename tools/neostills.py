"""Stills of the new explainer look (no video render): a map, a grid, a Leonida episode.
python -m tools.neostills            -> media/neostills/*.png
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import autoexplain as ax, leonida, mapx  # noqa: E402

OUT = ROOT / "media" / "neostills"
VIDEO = ROOT / "video"

GRID = {"canvas": "grid", "topic": "t", "title": "t", "description": "d", "pinned": "p",
        "data": {"row_title": "You save", "col_title": "Market", "rows": ["$100 a month", "$500 a month"], "cols": ["Bad years", "Good years"],
                 "cells": [[{"top": "$12K", "bottom": "IN 10 YEARS"}, {"top": "$21K", "bottom": "IN 10 YEARS"}],
                           [{"top": "$62K", "bottom": "IN 10 YEARS"}, {"top": "$103K", "bottom": "IN 10 YEARS"}]]},
        "beats": [{"say": "Two things decide how rich you get.", "head": ["TWO THINGS ", "MATTER", ""], "show": ["labels"]},
                  {"say": "How much you save, and how the market does.", "head": ["SAVE ", "MORE", ""], "show": ["cell:00", "cell:01", "cell:10", "cell:11"]},
                  {"say": "Saving more beats a good market, every time.", "head": ["SAVING ", "WINS", ""], "show": ["hl:10"],
                   "card": {"big": "$62K", "line": "saving $500 a month in bad years", "src": "calculated"}},
                  {"say": "Four.", "head": ["", "FOUR", ""]}, {"say": "Five.", "head": ["", "FIVE", ""]},
                  {"say": "How much do you save a month?", "head": ["HOW MUCH DO ", "YOU", " SAVE?"], "ask": True}]}


def props_of(spec, series=None):
    p = ax.to_props(spec)
    end = mapx.timeline(p["beats"])
    p.update(voice=None, music=None, outroAt=round(end, 2), duration=round(end + 1.6, 2))
    if series:
        p["series"] = series
    return p


def still(name, props, beat):
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{name}.json"
    f.write_text(json.dumps(props, ensure_ascii=False))
    b = props["beats"][beat]
    frame = int((b["start"] + min(2.2, (b["end"] - b["start"]) * 0.8)) * 30)
    extra = sys.argv[1:]          # e.g. --browser-executable=...
    subprocess.run(["npx", "remotion", "still", "src/index.ts", "EdExplain", str(OUT / f"{name}.png"), f"--props={f}", f"--frame={frame}", "--log=error", *extra],
                   cwd=VIDEO, check=True)
    print(f"      {OUT / f'{name}.png'}")


if __name__ == "__main__":
    still("1_map", props_of(ax.TESTS["map"]), 3)
    still("2_grid", props_of(GRID), 2)
    e = next(x for x in leonida.EPISODES if x["ep"] == 3)
    spec = {"canvas": "map", **{k: e[k] for k in ("topic", "title", "description", "data", "beats", "facts")}, "pinned": e["pinned"]}
    still("3_leonida", props_of(spec, f"{leonida.SERIES} · EP 3"), 0)
