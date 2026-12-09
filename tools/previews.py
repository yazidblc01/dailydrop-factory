"""Preview videos of the new formats, rendered on this Mac: nothing posted, nothing saved (no music pick, no no-repeat mark).
    python -m tools.previews                 all of them -> media/previews/*.mp4, then the folder opens
    python -m tools.previews cards story     only some: explainer, leonida, cards, podium, story, money (money = all 4 versions)
Real data where it's free (Yahoo, World Bank, recent clips); the story uses a fixed sample chat (no API cost).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import music  # noqa: E402

music.pick = lambda *a, **k: None          # previews leave the music rotation alone
OUT = ROOT / "media" / "previews"
ALL = ["explainer", "leonida", "cards", "podium", "story", "money"]


def a_track():
    """A music track for the narrated previews (to hear voice over music), without touching the rotation."""
    fs = sorted((ROOT / "video" / "public" / "music").glob("*.mp3"))
    return f"music/{fs[0].name}" if fs else None


def render(comp, props, name, extra):
    f = OUT / f"{name}.json"
    f.write_text(json.dumps(props, ensure_ascii=False))
    out = OUT / f"{name}.mp4"
    print(f"      rendering {name}...")
    subprocess.run(["npx", "remotion", "render", "src/index.ts", comp, str(out), f"--props={f}", "--codec=h264", "--crf=20", "--log=error", *extra],
                   cwd=ROOT / "video", check=True)
    f.unlink()
    print(f"      {out}")


def explainer(extra):
    from engine import autoexplain as ax
    from tools.neostills import props_of
    render("EdExplain", props_of(ax.TESTS["map"]), "explainer", extra)


def leonida(extra):
    from engine import leonida as lo
    from tools.neostills import props_of
    e = next(x for x in lo.EPISODES if x["ep"] == 3)
    spec = {"canvas": "map", **{k: e[k] for k in ("topic", "title", "description", "data", "beats", "facts")}, "pinned": e["pinned"]}
    render("EdExplain", props_of(spec, f"{lo.SERIES} · EP 3"), "leonida", extra)


def cards(extra):
    from engine import stockrace
    from tools.cardstills import sample
    from engine import racevoice
    lines, years, d0, d1 = sample()
    p = stockrace.build_props("tech", lines, years, d0, d1)
    p["music"] = a_track()
    racevoice.cards(p, sorted(lines, key=lambda x: -x["final"]), d0, d1, "preview_cards")
    racevoice.show(p)
    render("EdCards", p, "stock_cards", extra)


def podium(extra):
    from tools.podiumstills import sample
    from engine import barrace, racevoice
    p = sample()
    p["music"] = a_track()
    racevoice.podium(p, sorted(p["countries"], key=lambda c: -c["v"][-1]), p["years"][0], p["years"][-1],
                     lambda v: barrace.money(v, p["unit"]), "preview_podium")
    racevoice.show(p)
    render("EdPodium", p, "country_podium", extra)


def story(extra):
    from engine import vicestory
    from engine.render import PUBLIC
    from tools import storystills as ss
    msgs, end = vicestory.timed([{"me": bool(m[0]), "text": m[1], "hit": len(m) > 2} for m in ss.SAMPLE])
    ss.OUT.mkdir(parents=True, exist_ok=True)
    bg = ss.bg_video(end + 1)
    rel = "clips/_preview_bg.mp4"
    (PUBLIC / "clips").mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", str(bg), str(PUBLIC / rel)], check=True)
    try:
        render("EdViceStory", {"top": "Jason & Lucia", "sub": "A VICE CITY STORY", "contact": "Lucia", "msgs": msgs, "bg": rel, "music": None,
                               "duration": end, "outroAt": end}, "vice_story", extra)
    finally:
        (PUBLIC / rel).unlink(missing_ok=True)
        subprocess.run(["rm", "-rf", str(ss.OUT)])


def money(extra):
    from engine import moneyx
    for k in moneyx.KINDS:
        got = moneyx.build_next(k)
        if got:
            p = got[1]
            p["music"] = a_track()
            moneyx.narrate(p, f"preview_money_{k}")
            render("EdMoney", p, f"money_{k}", extra)


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")] or ALL
    extra = [a for a in sys.argv[1:] if a.startswith("--")]
    OUT.mkdir(parents=True, exist_ok=True)
    for w in want:
        try:
            globals()[w](extra)
        except Exception as e:                     # one format failing never stops the others
            print(f"      {w} failed: {str(e)[:200]}")
    if sys.platform == "darwin":
        subprocess.run(["open", str(OUT)])
