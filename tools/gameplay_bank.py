"""Builds the clean gameplay bank for the Vice City Story backgrounds (Dec 23 2026). Runs on the Mac (YouTube blocks GitHub's servers).

1. finds long no-commentary GTA 6 free-roam videos on YouTube (yt-dlp search), skipping story walkthroughs (no spoilers)
2. downloads each at 1080p, video only
3. cuts 18 s pieces spread through the video (skipping the first and last 2 minutes)
4. a quick look at each piece (Haiku, one frame): only clean gameplay passes (no subtitles, menus, webcam, text, cutscene dialogue)
5. uploads the pieces to the repo's "gameplay" release and lists them in data/gameplay.json (the story job downloads them from there)

    python -m tools.gameplay_bank                     search, cut, check, upload (about 3 hours of footage)
    python -m tools.gameplay_bank --url URL [--url URL]   only these videos
    python -m tools.gameplay_bank --dry               search and list the videos, nothing else
"""
import argparse
import base64
import json
import time
import re
import subprocess
import sys
from pathlib import Path

from config import DATA_DIR, MEDIA_DIR

BANK = DATA_DIR / "gameplay.json"
WORK = MEDIA_DIR / "gameplay_bank"
REPO = "yazidblc01/dailydrop-factory"
TAG = "gameplay"
SEG = 18
EVERY = 45                    # one piece every 45 s of video: spread out, so pieces don't look alike
QUERIES = ["GTA 6 free roam no commentary 4K", "GTA 6 driving no commentary", "GTA 6 Vice City exploring no commentary",
           "GTA 6 relaxing drive no commentary", "GTA 6 Leonida free roam 4K no commentary", "GTA 6 night drive Vice City no commentary"]
SPOILER = re.compile(r"walkthrough|mission|ending|story|part \d|chapter|full game|cutscene|final|boss|raid|robber|shootout|stealth|aggressive|crash|kill|chase", re.I)
CALM = re.compile(r"no hud|relax|cruis|drive|driving|ambien|scenic|night|road trip", re.I)   # calm footage first
YT = ["--cookies-from-browser", "chrome", "--js-runtimes", "deno"]
PER_VIDEO = 30              # at most 30 pieces from one video, so the bank mixes many
GOOD = re.compile(r"no commentary|free ?roam|driving|drive|explor|relax|ambient|4k", re.I)
LOOK = ("One frame from a GTA 6 video we want as a muted story background. Answer with one JSON object only: "
        '{"clean": true only if it is plain gameplay: no subtitles or captions, no menus, no pause/map screen, no webcam or real person, '
        'no stream overlay, no big text, not a black or loading screen, not a dialogue cutscene, no guns, weapons, robbery, fighting, blood, injured people or violence; the game\'s small HUD is fine, '
        '"scene": "3-6 words, what it shows"}')


def sh(*a, **kw):
    return subprocess.run(list(a), check=True, text=True, capture_output=True, **kw).stdout


def search(n=12):
    seen, out = set(), []
    for q in QUERIES:
        for line in sh("yt-dlp", "--flat-playlist", "--print", "%(id)s\t%(duration)s\t%(channel)s\t%(title)s", f"ytsearch{n}:{q}").splitlines():
            vid, dur, ch, title = (line.split("\t") + ["", "", "", ""])[:4]
            if vid in seen or not dur or dur == "NA":
                continue
            seen.add(vid)
            d = float(dur)
            if 15 * 60 <= d <= 4 * 3600 and GOOD.search(title) and not SPOILER.search(title):
                out.append({"id": vid, "dur": d, "channel": ch, "title": title})
    out.sort(key=lambda v: (not CALM.search(v["title"]), -v["dur"]))
    return out


def upload(piece):
    """GitHub uploads sometimes drop: try 4 times with a pause, then skip the piece instead of crashing."""
    for i in range(4):
        try:
            sh("gh", "release", "upload", TAG, str(piece), "-R", REPO, "--clobber")
            return True
        except subprocess.CalledProcessError as e:
            print(f"    upload failed ({(e.stderr or '').strip()[:120]}), retry {i + 1}/4", flush=True)
            time.sleep(15 * (i + 1))
    return False


def look(jpg):
    import anthropic
    from config import CLAUDE_FAST
    r = anthropic.Anthropic().messages.create(model=CLAUDE_FAST, max_tokens=300, messages=[{"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(jpg.read_bytes()).decode()}},
        {"type": "text", "text": LOOK}]}])
    txt = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0)) if m else {"clean": False}


def main():
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", action="append")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--hours", type=float, default=8.0, help="stop after this much source footage")
    a = ap.parse_args()
    bank = json.loads(BANK.read_text()) if BANK.exists() else {"pieces": [], "videos": []}
    vids = [{"id": re.search(r"(?:v=|youtu\.be/)([\w-]{11})", u).group(1), "dur": None, "channel": "", "title": u} for u in (a.url or [])] or search()
    vids = [v for v in vids if v["id"] not in bank["videos"]]
    for v in vids:
        print(f"  {v['id']}  {int((v['dur'] or 0) // 60):4} min  {v['channel'][:24]:24}  {v['title'][:70]}")
    if a.dry or not vids:
        return
    try:
        sh("gh", "release", "view", TAG, "-R", REPO)
    except subprocess.CalledProcessError:
        sh("gh", "release", "create", TAG, "-R", REPO, "-t", "Gameplay bank", "-n", "Clean GTA 6 gameplay pieces for story backgrounds")
    WORK.mkdir(parents=True, exist_ok=True)
    budget = a.hours * 3600
    for v in vids:
        if budget <= 0:
            break
        src = WORK / f"{v['id']}.mp4"
        if not src.exists():
            print(f"  downloading {v['title'][:60]}")
            url = f"https://www.youtube.com/watch?v={v['id']}"
            try:   # YouTube asks home IPs to prove they're not a bot: borrow the signed-in Chrome session
                subprocess.run(["yt-dlp", *YT, "-f", "bv*[height<=1080][dynamic_range=SDR][ext=mp4]/bv*[height<=1080][dynamic_range=SDR]/bv*[height<=1080]", "-o", str(src), url], check=True)
                meta = json.loads(sh("yt-dlp", *YT, "-J", "--skip-download", url))
            except Exception as e:
                print(f"  skipped (download failed): {e}")
                src.unlink(missing_ok=True)
                continue
            v["channel"], v["title"], v["dur"] = meta.get("channel", v["channel"]), meta.get("title", v["title"]), meta.get("duration") or v["dur"]
        dur = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)).strip())
        budget -= min(dur, PER_VIDEO * EVERY * 1.6)
        kept = 0
        t = 120.0
        while t + SEG < dur - 120 and kept < PER_VIDEO:
            name = f"gp_{v['id']}_{int(t):05d}.mp4"
            piece, jpg = WORK / name, WORK / "look.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t + SEG / 2:.1f}", "-i", str(src), "-frames:v", "1", "-vf", "scale=640:-2", str(jpg)], check=True)
            verdict = look(jpg)
            print(f"    {int(t) // 60:3d} min  {'kept' if verdict.get('clean') else 'skip'}  {verdict.get('scene', '')[:60]}", flush=True)
            if verdict.get("clean"):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.1f}", "-i", str(src), "-t", str(SEG), "-an", "-vf", "scale=1920:-2,fps=30",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", str(piece)], check=True)
                if not upload(piece):
                    piece.unlink(missing_ok=True)
                    t += EVERY
                    continue
                bank["pieces"].append({"name": name, "video": v["id"], "channel": v["channel"], "at": int(t), "scene": verdict.get("scene", "")})
                piece.unlink()
                kept += 1
            t += EVERY
        bank["videos"].append(v["id"])
        BANK.write_text(json.dumps(bank, indent=1, ensure_ascii=False))
        print(f"  {v['channel']}: {kept} pieces kept   (bank: {len(bank['pieces'])} pieces)")
        src.unlink()
    print(f"done: {len(bank['pieces'])} pieces in the bank. Push data/gameplay.json so the story job sees them.")


if __name__ == "__main__":
    sys.exit(main())
