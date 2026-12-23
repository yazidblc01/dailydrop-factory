"""Test reels with bank gameplay behind the other formats (Dec 23 2026). Runs on the Mac; posts nothing, changes no state.

For each format it builds a real reel the normal way (real data, voice, music), then renders it 3 times with gameplay
behind it: A = heavy blur, C = sharp (the panels act as cards), D = light blur, darker. Output: media/gp_mock/<format>_<style>.mp4

    python -m tools.gp_mock                     all 5 formats x 3 styles (about 15 renders)
    python -m tools.gp_mock --only podium map   just those formats
"""
import argparse
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import requests

from config import DATA_DIR, MEDIA_DIR

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / "video"
PUB = VIDEO / "public" / "gp"
OUT = MEDIA_DIR / "gp_mock"
REL = "https://github.com/yazidblc01/dailydrop-factory/releases/download/gameplay/"
STYLES = ["D", "A", "C"]
FORMATS = ["podium", "cards", "money", "map", "chart"]
_run = subprocess.run
CUR = {"fmt": None}


def pieces(n, seed):
    """n calm bank pieces from different videos, downloaded under video/public/gp/."""
    from engine.vicestory import VIOLENT
    bank = json.loads((DATA_DIR / "gameplay.json").read_text())["pieces"]
    calm = [p for p in bank if not VIOLENT.search(p.get("scene", ""))]
    random.Random(seed).shuffle(calm)
    pick, vids = [], set()
    for p in calm:
        if p["video"] in vids:
            continue
        pick.append(p); vids.add(p["video"])
        if len(pick) == n:
            break
    PUB.mkdir(parents=True, exist_ok=True)
    for p in pick:
        f = PUB / p["name"]
        if not f.exists():
            r = requests.get(REL + p["name"], timeout=120); r.raise_for_status(); f.write_bytes(r.content)
    return [f"gp/{p['name']}" for p in pick], sorted({p["channel"] for p in pick})


def fake_run(args, *a, **kw):
    """Catches the engine's Remotion render: renders the 3 gameplay versions instead (D also lands where the engine expects it)."""
    if not (isinstance(args, list) and "remotion" in args and "render" in args):
        return _run(args, *a, **kw)
    i = args.index("src/index.ts")
    comp, final = args[i + 1], Path(args[i + 2])
    pi = next(k for k, x in enumerate(args) if str(x).startswith("--props="))
    props = json.loads(Path(str(args[pi]).split("=", 1)[1]).read_text())
    gp, who = pieces(int(props.get("duration", 30) // 17) + 2, CUR["fmt"])
    OUT.mkdir(parents=True, exist_ok=True)
    res = None
    for st in STYLES:
        pf = OUT / f"{CUR['fmt']}_{st}.json"
        pf.write_text(json.dumps({**props, "gp": gp, "gpStyle": st}, ensure_ascii=False))
        mp4 = OUT / f"{CUR['fmt']}_{st}.mp4"
        cmd = list(args); cmd[i + 2] = str(mp4); cmd[pi] = f"--props={pf}"
        print(f"   rendering {CUR['fmt']} style {st} ({comp}, gameplay: {', '.join(who)})", flush=True)
        r = _run(cmd, *a, **kw)
        if st == "D":
            res = r
            if mp4.exists():
                final.parent.mkdir(parents=True, exist_ok=True); shutil.copy(mp4, final)
    return res


def build(fmt):
    if fmt == "podium":
        from engine import barrace; barrace.make()
    elif fmt == "cards":
        from engine import stockrace; stockrace.make()
    elif fmt == "money":
        from engine import moneyx; moneyx.make(kind="famous")
    elif fmt == "map":
        from engine import leonida; leonida.build("leonida", 7, check=False)      # Leonida ep 7 (Vice City), a map episode
    elif fmt == "chart":
        from engine import leonida; leonida.build("years", 4, check=False)        # Through the Years ep 4 (GTA prices), a chart episode


def main():
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=FORMATS)
    a = ap.parse_args()
    snap = Path(tempfile.mkdtemp()) / "data"
    shutil.copytree(DATA_DIR, snap)                          # the engines mark themes as used: put data/ back afterwards
    subprocess.run = fake_run
    done = []
    try:
        for fmt in a.only or FORMATS:
            CUR["fmt"] = fmt
            print(f"== {fmt}", flush=True)
            try:
                build(fmt)
                done.append(fmt)
            except Exception as e:
                print(f"   {fmt} failed: {e}", flush=True)
    finally:
        subprocess.run = _run
        shutil.rmtree(DATA_DIR); shutil.copytree(snap, DATA_DIR)
    print(f"done: {', '.join(done) or 'nothing'}. Open: open {OUT}")


if __name__ == "__main__":
    sys.exit(main())
