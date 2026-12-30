"""One or two real GTA Evolution reels with the sound of the games. Posts nothing, saves no state. Opens the videos.

    python -m tools.sound_mock            the first 2 action reels in stock that have at least 2 good sounds
"""
import subprocess
import sys

import requests

from config import MEDIA_DIR, ROOT
from engine import evolution as E
from engine import gamesound as G

OUT = MEDIA_DIR / "sound_mock"


def one(r):
    old, sec, tmp = OUT / f"old_{r['file']}", None, []
    try:
        got = requests.get(E.URL.format(r["file"]), timeout=300)
        got.raise_for_status()
        old.write_bytes(got.content)
        sec, games = round(E.length(old), 2), r["games"]
        where, sounds, spots = E.old_panels(r["file"], len(games)), {}, {}
        for i, s in enumerate(r["sources"]):                        # the sounds first: a reel without them is dropped before the slow part
            wav = OUT / f"long_{i}.wav"
            tmp.append(wav)
            a = max(0, min(int(s["t"] - E.RAW / 2), int(E.info(s["video"])["dur"] - E.RAW - 1)))
            spots[i] = a
            try:
                G.fetch(s["video"], a, E.RAW - 1, wav)
                ok, why = G.listen(wav)
            except E.Skip as e:
                ok, why = False, str(e)
            print(f"      {games[i]} sound: {why}", flush=True)
            if ok:
                sounds[i] = wav
        if len(sounds) < 2:
            return None
        parts = []
        for i, s in enumerate(r["sources"]):                        # the same clips again, to the frame
            raw, part = OUT / f"raw_{i}.mp4", OUT / f"part_{i}.mp4"
            tmp += [raw, part]
            E.clip({"vid": s["video"], "t": s["t"]}, raw, spots[i], E.RAW)
            at, sure = E.find_in(raw, old, where[i])
            if sure < 0.6:
                raise E.Skip(f"{games[i]}: could not find the same clip again ({sure:.2f})")
            E.ffmpeg("-ss", f"{at:.4f}", "-i", raw, "-t", sec, "-an", "-r", "30", *E.KEEP, part)
            parts.append(part)
            if i in sounds:
                cut = OUT / f"cut_{i}.wav"
                tmp.append(cut)
                E.ffmpeg("-ss", f"{at:.4f}", "-i", sounds[i], "-t", sec, cut)
                sounds[i] = cut
        out = OUT / f"sound_{r['key']}.mp4"
        t = G.reel(parts, games, sounds, r["music"], E.music()[1], out, sec)
        print("      you hear: " + ", ".join(f"{games[i]} ({a:.0f} to {b:.0f} s)" for i, a, b in t))
        return out
    finally:
        for f in [old, *tmp]:
            f.unlink(missing_ok=True)


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=True)
    OUT.mkdir(parents=True, exist_ok=True)
    E.WORK.mkdir(parents=True, exist_ok=True)
    st = E.load_stock()
    E.CROP.update(st["crop"])
    first = ("explosion", "shootout", "carchase", "army")
    todo = sorted((r for r in E.waiting() if r.get("sources") and r["key"] in E.ACTION and not r.get("raw")), key=lambda r: first.index(r["key"]) if r["key"] in first else 9)
    done = 0
    for r in todo[:8]:
        print(f"   {r['label']} {r['n']}", flush=True)
        try:
            f = one(r)
        except (E.Skip, OSError, ValueError, KeyError, requests.RequestException, subprocess.TimeoutExpired) as e:
            print(f"      skipped ({str(e)[:200]})")
            continue
        if not f:
            print("      not enough good sounds, next reel")
            continue
        print(f"      done: {f}")
        done += 1
        if sys.platform == "darwin":
            subprocess.run(["open", str(f)])
        if done == 2:
            break
    print(f"   {done} videos made")
