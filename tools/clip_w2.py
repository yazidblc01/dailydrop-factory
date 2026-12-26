"""Real pictures of the new clip look on real clips, one per streamer: the same webcam finder and the same design as the real reel.
Nothing is posted, no state file is touched, no video is rendered.

    python -m tools.clip_w2            8 clips -> media/previews/clip_look.jpg"""
import argparse
import json
import subprocess

from PIL import Image, ImageDraw, ImageFont

from config import MEDIA_DIR
from engine import render, webcam
from engine import streamclips as sc
from engine.render import VIDEO_DIR

WORK, PREV = MEDIA_DIR / "clip_look", MEDIA_DIR / "previews"


def choose(n):
    """The newest good clips, one per streamer: 2 where the AI saw no face, the rest with one, plus spares for deleted clips."""
    seen = sorted((kv for kv in sc.load_state()["seen"].items() if kv[1].get("url", "").startswith("https://www.twitch.tv") and kv[1].get("use")
                   and not kv[1].get("nudity") and kv[1].get("start") is not None and kv[1].get("name")), key=lambda kv: kv[1].get("at", ""), reverse=True)
    names, some = set(), {True: [], False: []}
    for key, v in seen:
        if v["name"] not in names:
            names.add(v["name"])
            some[bool(v.get("face_visible"))].append((key, v))
    return some[True][:n - 2] + some[False][:2] + some[True][n - 2:n + 6] + some[False][2:6]


def one(key, v):
    """(picture or None, what happened)"""
    src = WORK / f"{key[:40]}.mp4"
    if not src.exists():
        subprocess.run(["yt-dlp", "-q", "--no-warnings", "-S", "res,fps,br", "-f", "b", "-o", str(src), v["url"]], check=True, timeout=300)
    info = sc.media_info(src, v.get("language"))
    s, e = float(v.get("start") or 0), min(float(v.get("end") or info["dur"]), info["dur"])
    spot = webcam.plan(webcam.frames(src, s, e, WORK), v)
    if not spot:
        return None, "clip skipped: mostly the streamer"
    v = {**v, "layout": "w2", "card": spot["card"], "view": spot["view"], "peak": min(max(float(v.get("peak") or s), s), e)}
    rel = sc.publish_src(info, "look", 0)
    try:
        g = sc.seg(info, v, rel, f"{v['name']} on Twitch", s, e)
        near = min(g["words"], key=lambda w: abs(w["start"] - (g["peak"] or g["dur"] / 2)), default=None)      # a moment where someone talks
        t = (near["start"] + near["end"]) / 2 if near else g["dur"] / 2
        (WORK / "props.json").write_text(json.dumps({"segs": [g], "hook": "", "badge": "", "duration": g["dur"] + 2}))
        jpg = WORK / f"{key[:40]}.jpg"
        subprocess.run(["npx", "remotion", "still", "src/index.ts", "EdClip", str(jpg.resolve()), f"--props={(WORK / 'props.json').resolve()}",
                        f"--frame={int(t * 30)}", "--image-format=jpeg", "--scale=0.5"], cwd=VIDEO_DIR, check=True, capture_output=True)
    finally:
        (render.PUBLIC / rel).unlink(missing_ok=True)
    return Image.open(jpg).convert("RGB"), spot["how"] + ("" if g["words"] else ", no words" if not v.get("captioned") else ", has its own subtitles")


def main(n):
    WORK.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    cells = []
    for key, v in choose(n):
        if len(cells) == n:
            break
        try:
            im, how = one(key, v)
        except Exception as ex:
            err = getattr(ex, "stderr", None)
            print(f"      {v['name']}: could not do it ({str(err[-200:] if err else ex)[:200]})", flush=True)
            continue
        print(f"      {len(cells) + 1}/{n} {v['name']}: {how}", flush=True)
        cells.append((im or Image.new("RGB", (540, 960), (60, 20, 30)), v["name"], how))
    if not cells:
        raise SystemExit("      no clip worked")
    tw, th = 432, 768
    fn = lambda name, size: ImageFont.truetype(str(render.PUBLIC / "fonts" / name), size)
    sheet = Image.new("RGB", (4 * (tw + 20) + 20, -(-len(cells) // 4) * (th + 90) + 10), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    for i, (im, a, b) in enumerate(cells):
        x, y = 20 + i % 4 * (tw + 20), 10 + i // 4 * (th + 90)
        d.text((x, y), a[:22], font=fn("inter-latin-800-normal.woff", 26), fill=(255, 200, 60))
        d.text((x, y + 34), b[:48], font=fn("inter-latin-600-normal.woff", 17), fill="white")
        sheet.paste(im.resize((tw, th)), (x, y + 68))
    sheet.save(PREV / "clip_look.jpg", quality=90)
    print(f"      saved: {PREV / 'clip_look.jpg'}")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=8)
    main(ap.parse_args().n)
