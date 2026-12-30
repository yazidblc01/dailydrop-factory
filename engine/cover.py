"""The cover of a reel: media/<topic>/cover.jpg, made right before posting (engine/upload.py).

Instagram and Facebook get it as the reel's cover; TikTok can only pick a frame, so it gets the time of the frame the
cover is built from (or 1 s in, where every reel's hook is fully on screen). YouTube doesn't let apps set a Shorts cover.

    skits and texts (the scene sells them)   still: the title over a frame of the reel
    reels with a start card (Dec 30)          that card: the picture at 0.6 s
    everything else (data and money reels)   text:  the title and one big number on the palette's backdrop

    python -m engine.cover <topic>     make the cover of a rendered reel and print its path
"""
import json
from config import DATA_DIR
import re
import subprocess
import sys

from config import MEDIA_DIR
from engine.render import PUBLIC, VIDEO_DIR

STILL = ("gtamath__", "texts__")
# Dec 20: the VHS tape cover for these formats: (series on the label, ink colour, what goes under the label)
VHS = {"story__": ("A Vice City Story", "#C82878"), "clip__": ("GTA 6 Moments", "#1E6EC8"), "series__": ("Leonida Explained", "#14827A"),
       "auto__": ("Explained", "#14827A"), "race__": ("Money Race", "#C87814"), "bars__": ("Country Race", "#BE1E2D"), "mx__": ("Money to Scale", "#6E3CBE"),
       "evo__": ("GTA Evolution", "#D49A12")}
SHORT = {"USA": "USA", "GBR": "UK", "ARE": "UAE", "KOR": "S. KOREA", "RUS": "RUSSIA", "SAU": "SAUDI", "COD": "DR CONGO"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")


def clean(s):
    return re.sub(r"\s+", " ", EMOJI.sub("", s or "")).strip(" .")


def duration(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout)


def words(props, meta, topic):
    """(a, b, big): the title in two parts (b in italics) and an optional big number."""
    a, b, big = props.get("headA") or props.get("hookA") or props.get("hook"), props.get("headB") or props.get("hookB"), None
    if not a:
        a, b = clean(meta.get("title")), ""
    if topic.startswith("ms__"):
        big = topic.split("__")[2]
    elif topic.startswith("waited__"):
        big = "13 YEARS"
    return clean(a), clean(b), big


def make(out):
    """Returns (cover path, TikTok cover time in ms), or (None, 1000) if anything fails: posting never waits on it."""
    topic = out.name
    try:
        props = json.loads((out / "props.json").read_text())
        meta = json.loads((out / "upload.json").read_text())
        a, b, big = words(props, meta, topic)
        pal = props.get("pal") if props.get("pal") in ("paper", "green", "night", "vice") else "paper"
        cp = {"kind": "text", "pal": pal, "a": a, "b": b or "", "big": big or ""}   # every key set: the defaults never leak in
        ms = 1000
        if props.get("wrap"):                                      # Dec 30: the start card is the cover (the title, the games or the faces)
            dst = out / "cover.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.6", "-i", str(out / "final.mp4"), "-frames:v", "1", "-vf", "scale=1080:1920", "-q:v", "2", str(dst)],
                           check=True, capture_output=True)
            return dst, 600
        kind = next((k for k in VHS if topic.startswith(k)), None)
        if kind:
            series, ink = VHS[kind]
            try:
                n = sum(1 for t in json.loads((DATA_DIR / "posts.json").read_text()) if t.startswith(kind)) + 1
            except Exception:
                n = 1
            foot, big = f"TAPE {n}  ·  GTA 6", ""
            if kind == "race__" and props.get("lines"):
                a = f"$1,000 since {props.get('since', '')}"
                big = f"${max(l['final'] for l in props['lines']):,.0f}"
                foot = f"TAPE {n}  ·  WHICH STOCK WON?"
            elif kind == "bars__" and len(props.get("countries") or []) >= 2:
                fin = sorted(props["countries"], key=lambda c: -c["v"][-1])[:2]
                if sum(map(ord, topic)) % 2:                      # the winner isn't always first: no spoiler
                    fin = fin[::-1]
                a = clean(f"{props.get('titleA', '')}{props.get('titleEm', '')}").rstrip("?") + "?"
                big = " vs ".join(SHORT.get(c["iso3"], c["name"]).upper() for c in fin)
                ys = props.get("years") or []
                foot = f"TAPE {n}  ·  {ys[0]} TO {ys[-1]}" if ys else f"TAPE {n}"
            elif kind in ("mx__", "auto__", "evo__"):
                foot = f"TAPE {n}"
            elif kind == "series__":                                # each show is its own tape series, numbered by episode
                tag = props.get("series") or ""
                if " · EP " in tag:
                    show, ep = tag.split(" · EP ", 1)
                    cp_series = {"LEONIDA VS REAL LIFE": "Leonida vs Real Life", "GTA THROUGH THE YEARS": "GTA Through the Years",
                                 "FLORIDA & MIAMI EXPLAINED": "Florida & Miami", "GAMING RECORDS": "Gaming Records"}.get(show, show.title())
                    series, n = cp_series, ep
                foot = f"TAPE {n}  ·  GTA 6"
            cp = {"kind": "vhs", "pal": "vice", "a": (a + (" " + b if b else "")).strip(), "series": series, "ink": ink, "foot": foot, "big": big}
            if kind == "clip__":                                   # the moment itself on the label
                at = round(duration(out / "final.mp4") * 0.4, 2)
                pub = PUBLIC / "covers"
                pub.mkdir(parents=True, exist_ok=True)
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(at), "-i", str(out / "final.mp4"), "-frames:v", "1",
                                "-vf", "crop=iw:ih*0.32:0:ih*0.34", str(pub / f"{topic}.png")], check=True, capture_output=True)
                cp["shot"] = f"covers/{topic}.png"
                ms = int(at * 1000)
        elif topic.startswith(STILL):
            at = round(duration(out / "final.mp4") * 0.4, 2)       # mid-skit: the bubbles and characters are on screen
            pub = PUBLIC / "covers"
            pub.mkdir(parents=True, exist_ok=True)
            frame = pub / f"{topic}.png"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(at), "-i", str(out / "final.mp4"), "-frames:v", "1", str(frame)],
                           check=True, capture_output=True)
            cp.update({"kind": "still", "bg": f"covers/{topic}.png", "cropTop": 330 if topic.startswith("texts__") else 560})
            ms = int(at * 1000)
        (out / "cover.json").write_text(json.dumps(cp, indent=2, ensure_ascii=False))
        dst = out / "cover.jpg"
        cmd = ["npx", "remotion", "still", "src/index.ts", "Cover", str(dst), f"--props={out / 'cover.json'}",
               "--image-format=jpeg", "--jpeg-quality=90"]
        r = subprocess.run(cmd, cwd=VIDEO_DIR, capture_output=True, text=True, timeout=300)
        if r.returncode != 0 or not dst.exists():
            raise RuntimeError((r.stderr or r.stdout)[-300:])
        return dst, ms
    except Exception as e:
        print(f"      cover skipped ({e})")
        return None, 1000
    finally:
        (PUBLIC / "covers" / f"{topic}.png").unlink(missing_ok=True)   # don't let frames pile up in public/


if __name__ == "__main__":
    print(make(MEDIA_DIR / sys.argv[1]))
