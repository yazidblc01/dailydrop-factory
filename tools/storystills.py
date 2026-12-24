"""Stills of A Vice City Story's floating-bubbles look (no video render, no API cost, no state saved):
the opener, typing dots, a reveal, a scrolled late moment.  A fixed sample story over a real recent clip.
python -m tools.storystills            -> media/storystills/*.png  (then opens the folder)
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import vicestory  # noqa: E402
from engine.render import PUBLIC  # noqa: E402

OUT = ROOT / "media" / "storystills"
SAMPLE = [(0, "did you move the car last night"), (1, "what car"), (0, "the one with the bag in the trunk"), (1, "define move"),
          (0, "JASON", True), (1, "ok so funny story"), (1, "i drove it to the beach"), (0, "why would you drive a car with a bag in it to the beach"),
          (1, "to hide it"), (0, "from who"), (1, "you"), (0, "what's in the bag jason", True), (1, "your birthday present"),
          (0, "my birthday was in march"), (1, "early for next year"), (0, "it's ticking", True)]


def bg_video(dur):
    """A real recent clip (same picker as the pipeline); a still of the Miami scene if no clip can be had."""
    try:
        bg, credits, _ = vicestory.background(OUT, dur, vicestory.load_state())
        print(f"      background: {', '.join(c for c in credits if c)}")
        return bg
    except Exception as e:
        print(f"      no clip ({str(e)[:60]}): the Miami scene instead")
        f = OUT / "bg.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(ROOT / "video/public/neo/miami.png"), "-t", f"{dur:.1f}", "-r", "30",
                        "-vf", "scale=1080:1920", "-pix_fmt", "yuv420p", str(f)], check=True)
        return f


if __name__ == "__main__":
    subprocess.run(["rm", "-rf", str(OUT)])
    OUT.mkdir(parents=True)
    msgs, end = vicestory.timed([{"me": bool(m[0]), "text": m[1], "hit": len(m) > 2} for m in SAMPLE])
    bg = bg_video(end + 1)
    rel = "clips/_storystills_bg.mp4"
    (PUBLIC / "clips").mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", str(bg), str(PUBLIC / rel)], check=True)
    props = {"top": "Jason & Lucia", "sub": "A VICE CITY STORY", "contact": "Lucia", "msgs": msgs, "bg": rel, "music": None, "duration": end, "outroAt": end,
             "avMe": vicestory.avatar("Jason"), "avThem": vicestory.avatar("Lucia")}
    f = OUT / "props.json"
    f.write_text(json.dumps(props, ensure_ascii=False))
    typing = next(m["at"] for i, m in enumerate(msgs) if i and not m["me"] and msgs[i - 1]["at"] + 0.9 < m["at"]) - 0.25
    hit = next(m["at"] for m in msgs if m["hit"]) + 0.12
    shots = {"0_open": msgs[2]["at"] + 0.4, "1_typing": typing, "2_reveal": hit, "3_late": msgs[-1]["at"] + 0.5}
    try:
        for name, s in shots.items():
            subprocess.run(["npx", "remotion", "still", "src/index.ts", "EdViceStory", str(OUT / f"{name}.png"), f"--props={f}", f"--frame={int(s * 30)}",
                            "--log=error", *sys.argv[1:]], cwd=ROOT / "video", check=True)
            print(f"      {OUT / f'{name}.png'}")
    finally:
        (PUBLIC / rel).unlink(missing_ok=True)
    if sys.platform == "darwin":
        subprocess.run(["open", str(OUT)])
