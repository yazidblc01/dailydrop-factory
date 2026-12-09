"""Money to scale: $10,000 (or $100,000) in a stock that grew a lot, stacked in $100 bills next to real things.

Uses the same Yahoo data as the invest reels (groups and years in recipes.py). No voice and no Claude:
the numbers and the text are all built here, so a video costs nothing.

    python -m engine.moneyscale --list          which hero/year combos qualify (needs internet)
    python -m engine.moneyscale --dry           pick the next one and write props only
    python -m engine.moneyscale                 full render to media/ms__<TICKER>__<YEAR>/final.mp4
    python -m engine.moneyscale big_tech 2015   a specific group and year
"""
import argparse
import json
import subprocess
import sys
from datetime import date

from config import DATA_DIR, MEDIA_DIR
from engine import recipes, topics
from engine.render import PUBLIC, VIDEO_DIR, load_music_lib

PREFIX = "ms__"
STARTS = (10_000, 100_000)   # $10,000 when that stacks tall enough, else $100,000
BILL_MM = 0.109
MIN_CM = 80          # taller than a fire hydrant, so it passes at least 3 things (can, cat, hydrant)
RECENT = 3           # the same company is not the hero twice in this many videos
YEAR_ORDER = [2015, 2012, 2013, 2010, 2018, 2020, 2008, 2005, 2021, 2022]
OBJECT_CM = [12.2, 30, 76, 178, 305, 550, 800]  # must match OBJECTS in video/src/MoneyScale.tsx
POOL = DATA_DIR / "topic_pool.json"


def cm(value):
    return value / 100 * BILL_MM / 10


def height(c):
    return f"{c / 100:.2f} m" if c >= 100 else f"{c:.1f} cm" if c >= 1 else f"{c * 10:.1f} mm"


def money(v):
    return f"${v:,.0f}"


def ticker_of(group, name):
    return next(t for t, n, _ in recipes.INVEST_GROUPS[group][1] if n == name)


def done_list():
    return [t for t in topics.load_history()["done"] if t.startswith(PREFIX)]


def bad_invest():
    """Invest topics the weekly audit found broken (missing data), skipped without downloading."""
    if not POOL.exists():
        return set()
    return {t for t, r in json.loads(POOL.read_text())["topics"].items() if r["status"] == "data"}


GAMING_GROUPS = ["gamer_gear", "gaming"]


def candidates(groups=None):
    for year in YEAR_ORDER:
        for group in groups or recipes.INVEST_GROUPS:
            yield group, year


def start_for(end_per_1000):
    """The starting amount: $10,000 when that stacks at least MIN_CM tall by now, else $100,000 (about 7x needed), else None."""
    for start in STARTS:
        if cm(end_per_1000 * start / 1000) >= MIN_CM:
            return start
    return None


def build(group, year):
    """Every qualifying hero of one group/year: [(topic, props, meta)], tallest first. Any stock of the group can be the hero
    (not only the #1), as long as its stack reaches MIN_CM from $10,000 or $100,000; the group's worst stock is the comparison."""
    payload = recipes.build_invest(f"invest__{group}__{year}")
    items = sorted(payload["items"], key=lambda it: it["end"])
    loser = items[0]
    out = []
    for hero in reversed(items[1:]):
        start = start_for(hero["end"])
        if start:
            out.append(one(group, year, payload, hero, loser, start))
    return out


def one(group, year, payload, hero, loser, start):
    """Props + texts for one hero, bought for start dollars in year, against the group's worst stock."""
    hero_v, loser_v = hero["end"] * start / 1000, loser["end"] * start / 1000
    hero_cm = cm(hero_v)
    passes = sum(1 for h in OBJECT_CM if cm(start) < h < hero_cm)
    grow_start = 2.6
    grow_end = grow_start + min(15.0, 2.3 * (passes + 1))
    compare_at = grow_end + 1.2
    s = hero["series"]
    t0, t1 = s[0][0], s[-1][0]
    series = [[round((t - t0) / (t1 - t0), 4), round(v * start / 1000, 2)] for t, v in s]
    as_of = date.fromisoformat(payload["data_as_of"])
    amt = money(start)
    props = {
        "theme": "money",
        "start": start,
        "duration": round(compare_at + 4.4, 2),
        "kicker": f"{amt} IN {hero['label'].upper()} IN {year}",
        "question": "How tall is it now, in $100 bills?",
        "hero": {"label": hero["label"], "value": round(hero_v)},
        "loser": {"label": loser["label"], "value": round(loser_v)},
        "years": [year, as_of.year],
        "series": series,
        "sourceLabel": f"Source: Yahoo Finance, adjusted close, {year} to {as_of:%b %Y}. A $100 bill is 0.109 mm thick.",
        "growStart": grow_start,
        "growEnd": round(grow_end, 2),
        "compareAt": round(compare_at, 2),
        # editorial design (EdScale 3D, EdScaleFlat backup); the fields above feed the old MoneyScale last resort
        "pal": "paper",
        "label": "MONEY TO SCALE",
        "hookA": f"{amt} of {hero['label']}, bought in {year}.",
        "hookB": "Stacked in $100 bills, how tall is it now?",
        "edDuration": round(grow_end + 7.6, 2),
    }
    h, l = hero["label"], loser["label"]
    meta = {
        "title": f"{amt} in {h} in {year}, stacked in $100 bills 💵",
        "description": (f"{amt} put into {h} at the start of {year} is worth {money(hero_v)} today "
                        f"(adjusted close, {as_of:%b %Y}). Stacked in $100 bills, that is {height(hero_cm)} tall. "
                        f"The same {amt} in {l} is {money(loser_v)}, a stack of {height(cm(loser_v))}. "
                        f"Not financial advice."),
        "pinned_comment": f"What would you have put {amt} into in {year}? 👇",
    }
    topic = f"{PREFIX}{ticker_of(group, h).replace('-USD', '').replace('=F', '')}__{year}"
    return topic, props, meta


def used(topic):
    """Never repeat: one reel per hero company, whatever the year or the amount."""
    from engine import norepeat
    return topic in done_list() or norepeat.seen("moneyscale", topic.split("__")[1])


def pick(groups=None, recent=RECENT):
    """The next qualifying video: a hero company never stacked before, and not the same hero as the last few."""
    done = done_list()
    recent_heroes = {t.split("__")[1] for t in done[-recent:]} if recent else set()
    skip = bad_invest()
    for group, year in candidates(groups):
        if f"invest__{group}__{year}" in skip:
            continue
        try:
            got = build(group, year)
        except Exception as e:  # a data hiccup on one group never stops the day
            print(f"      skipped {group} {year}: {e}")
            continue
        for g in got:
            if g[0].split("__")[1] in recent_heroes or used(g[0]):
                continue
            return g
    from engine import norepeat
    norepeat.exhausted("moneyscale", "hero company")


def pick_music(topic):
    folder = PUBLIC / "music"
    files = sorted(f.name for f in folder.glob("*.mp3")) if folder.exists() else []
    if not files:
        return None, 0
    from engine import music
    return music.pick_start("invest", topic)


def make(group=None, year=None, dry=False, gaming=False, flat_only=False, topic=None):
    """Builds one video. Returns (topic, final path), like run.make. gaming=True: the GTA slot (gaming groups only)."""
    if group:
        got = next((g for g in build(group, int(year)) if (g[0] == topic if topic else not used(g[0]))), None)   # topic: rebuild that one
        if not got:
            raise RuntimeError(f"{group} {year}: no new hero tall enough (needs {MIN_CM} cm)")
    else:
        got = pick(GAMING_GROUPS + [g for g in recipes.INVEST_GROUPS if g not in GAMING_GROUPS], recent=1) if gaming else pick()   # the GTA slot: gaming companies first, then the rest
    topic, props, meta = got
    out = MEDIA_DIR / topic
    out.mkdir(parents=True, exist_ok=True)
    music, start = pick_music(topic)
    props["music"] = f"music/{music}" if music else None
    props["musicStart"] = start
    final = out / "final.mp4"
    (out / "props.json").write_text(json.dumps(props, indent=2))
    (out / "render.json").write_text(json.dumps({"theme": "money", "music": music}, indent=2))
    (out / "upload.json").write_text(json.dumps({"topic": topic, **meta, "file": str(final)}, indent=2, ensure_ascii=False))
    print(f"      {topic}: {meta['title']} ({props['duration']}s, music {music})")
    print(f"      {props['hero']['label']} {money(props['hero']['value'])} vs {props['loser']['label']} {money(props['loser']['value'])}")
    if dry:
        return topic, None
    render(out, final, flat_only)
    if final:
        from engine import norepeat
        norepeat.mark("moneyscale", topic.split("__")[1])
    return topic, final


def render(out, final, flat_only=False):
    """3D design first; if that fails, the same design drawn flat; if even that fails, the old design. The day never breaks."""
    from engine.texts import warn
    props = json.loads((out / "props.json").read_text())
    (out / "props_ed.json").write_text(json.dumps({**props, "duration": round(props["edDuration"] + 1.6, 2),
                                                   "follow": {"at": props["edDuration"]}}, indent=2))   # + the logo outro
    gl = "angle" if sys.platform == "darwin" else "swangle"   # GitHub has no graphics card: software 3D
    base = ["npx", "remotion", "render", "src/index.ts"]
    ed = [f"--props={out / 'props_ed.json'}", "--codec=h264", "--crf=18"]
    if not flat_only:
        if subprocess.run(base + ["EdScale", str(final)] + ed + [f"--gl={gl}"], cwd=VIDEO_DIR).returncode == 0:
            return "3d"
        print("      3D render failed, rendering the flat version instead")
    if subprocess.run(base + ["EdScaleFlat", str(final)] + ed, cwd=VIDEO_DIR).returncode == 0:
        if not flat_only:
            warn(f"⚠️ 3D render failed for {out.name}, the flat version of the design was used instead.")
        return "flat"
    print("      flat render failed too, rendering the old design")
    warn(f"⚠️ 3D and flat renders both failed for {out.name}, the old dark design was used instead.")
    subprocess.run(base + ["MoneyScale", str(final), f"--props={out / 'props.json'}", "--codec=h264", "--crf=18"], cwd=VIDEO_DIR, check=True)
    return "old"


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("group", nargs="?")
    ap.add_argument("year", nargs="?")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--flat", action="store_true", help="flat version only (no 3D)")
    a = ap.parse_args()
    if a.list:                                   # every hero company, once (its first qualifying group/year), used or ready
        seen, ready, n_used = set(), 0, 0
        for g, y in candidates(GAMING_GROUPS + [g for g in recipes.INVEST_GROUPS if g not in GAMING_GROUPS]):
            try:
                got = build(g, y)
            except Exception as e:
                print(f"  error  {g} {y}: {e}")
                continue
            for topic, props, _ in got:
                tk = topic.split("__")[1]
                if tk in seen:
                    continue
                seen.add(tk)
                u = used(topic)
                ready, n_used = ready + (not u), n_used + u
                print(f"  {'used ' if u else 'ready'}  {topic:<20} {money(props['start']):>9} in {props['hero']['label']:<18} {money(props['hero']['value']):>13}")
        print(f"{ready} ready, {n_used} used")
    else:
        topic, final = make(a.group, a.year, a.dry, flat_only=a.flat)
        if final:
            print(f"\nRendered {final}")
