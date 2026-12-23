"""Test reels for the versus redesign (Dec 23 2026): Through the Years EP 4 (GTA prices) rendered twice, as V3 (leaderboard)
and V4 (face-off), with the same bank gameplay behind (style C). Runs on the Mac; posts nothing, changes no state.

    python -m tools.versus_mock          -> media/versus_mock/versus_v3.mp4, versus_v4.mp4
"""
import shutil
import sys
import tempfile
from pathlib import Path

from config import DATA_DIR, MEDIA_DIR

ROOT = Path(__file__).resolve().parent.parent
OUT = MEDIA_DIR / "versus_mock"


def main():
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    from engine import autoexplain as ax, leonida
    snap = Path(tempfile.mkdtemp()) / "data"
    shutil.copytree(DATA_DIR, snap)                    # rendering marks bank pieces as used: put data/ back afterwards
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        for tag, lay in (("v3", "leaderboard"), ("v4", "faceoff")):
            print(f"== {tag} ({lay})", flush=True)
            ax.VERSUS_LAYOUT = lay
            name, final = leonida.build("years", 4, check=False)   # same name both times: same gameplay pieces
            shutil.copy(final, OUT / f"versus_{tag}.mp4")
    finally:
        shutil.rmtree(DATA_DIR); shutil.copytree(snap, DATA_DIR)
    print(f"done. open {OUT}")


if __name__ == "__main__":
    sys.exit(main())
