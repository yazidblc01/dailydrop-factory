"""The new start and end on one real GTA Evolution reel and one real streamer clip. Posts nothing, saves no state. Opens both videos.

    python -m tools.format_mock            both     (--only evo or --only clip)
"""
import argparse
import json
import subprocess
import sys

import requests

from config import MEDIA_DIR, ROOT
from engine import wrap

OUT = MEDIA_DIR / "format_mock"
# real clips with a webcam, the first one that still exists: (streamer, title of the clip on Twitch, our title, our question, language)
CLIPS = [("carmen", "dragged by a dog", ["dragged", "by a dog?!"], ["what would", "you do?"]), ("IlloJuan", "PERRO EN LANCHA", ["a dog", "on a boat?!"], ["what would", "you do?"]),
         ("DizzyKitten", "NOT AGAIN", ["oh no", "not again"], ["what would", "you do?"])]


def evo():
    from engine import evolution as E
    r = next(r for r in E.load_stock()["made"] if r["key"] == "explosion" and not r.get("bad") and not r.get("raw"))
    body = OUT / "evo_body.mp4"
    got = requests.get(E.URL.format(r["file"]), timeout=300)
    got.raise_for_status()
    body.write_bytes(got.content)
    out = OUT / "evolution_new.mp4"
    n = wrap.evo(body, out, r["key"], r["label"], r["games"])
    print(f"      Evolution: {n:.0f} seconds")
    return out


def clip():
    from engine import render, webcam
    from engine import streamclips as sc
    from engine.render import VIDEO_DIR
    seen = sc.load_state()["seen"]
    for who, name, title, end in CLIPS:
        hit = next(((k, v) for k, v in seen.items() if v.get("name") == who and v.get("title") == name), None)
        if not hit:
            continue
        key, v = hit
        try:
            src = OUT / f"{key[:40]}.mp4"
            if not src.exists():
                subprocess.run(["yt-dlp", "-q", "--no-warnings", "-S", "res,fps,br", "-f", "b", "-o", str(src), v["url"]], check=True, timeout=300)
            info = sc.media_info(src, v.get("language"))
            peak = float(v.get("peak") or info["dur"] / 2)
            s = max(0.0, min(peak - 9, info["dur"] - 15))
            e = min(info["dur"], s + 15)                                     # 15 seconds are enough for a mock
            spot = webcam.plan(webcam.frames(src, s, e, OUT), v)
            if not spot or not spot["card"]:
                raise RuntimeError("no webcam found")
            v = {**v, "layout": "w2", "card": spot["card"], "view": spot["view"], "peak": min(max(peak, s), e)}
            rel = sc.publish_src(info, "mock", 0)
            body, props = OUT / "clip_body.mp4", OUT / "clip_body.json"
            try:
                g = sc.seg(info, v, rel, f"{v['name']} on Twitch", s, e)
                props.write_text(json.dumps({"segs": [g], "hook": "", "badge": "", "duration": g["dur"]}))
                subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdClip", str(body), f"--props={props}", "--codec=h264", "--crf=16", "--image-format=jpeg",
                                "--jpeg-quality=95", "--log=error"], cwd=VIDEO_DIR, check=True)
            finally:
                (render.PUBLIC / rel).unlink(missing_ok=True)
            c, face = spot["card"], OUT / "face.jpg"
            wrap.ff("-ss", f"{v['peak']:.2f}", "-i", src, "-frames:v", "1", "-vf", f"crop=iw*{c['w']}:ih*{c['h']}:iw*{c['x']}:ih*{c['y']},scale=480:480", "-q:v", "3", face)
            out = OUT / "streamer_new.mp4"
            n = wrap.wrap(body, out, "Grand Theft Auto 6", 790, title, end, face=face, credit=f"{v['name']} on Twitch", like_x=520, like_y=1435, tag="mock_clip")
            print(f"      streamer clip ({who}): {n:.0f} seconds")
            return out
        except Exception as ex:
            print(f"      {who}: skipped ({str(ex)[:200]})")
    raise RuntimeError("no clip worked")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["evo", "clip"])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, go in (("evo", evo), ("clip", clip)):                           # one failing never stops the other
        if a.only in (None, name):
            print(f"      {name}...", flush=True)
            try:
                f = go()
                print(f"      done: {f}")
                if sys.platform == "darwin":
                    subprocess.run(["open", str(f)])
            except Exception as e:
                print(f"      ❌ {name} failed: {str(e)[:400]}")
