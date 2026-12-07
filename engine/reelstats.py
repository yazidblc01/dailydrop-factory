"""How every reel did: clips, originals, explainers and maps (once a day, from Zernio's analytics).

engine/clipstats.py keeps doing the clips only (its streamer weights feed the clip picking). This file tracks every reel the
pipeline posted (data/posts.json), from 20 hours after posting until it's 8 days old, into data/reelstats.json:
views per platform, completion and watch time where the platform gives them, the kind of reel, and for single clips
the A/B format (news or plain) and the layout.

    python -m engine.reelstats              update now, then the last 7 days by kind, by platform, and news vs plain
    python -m engine.reelstats --report     the report only (no update)
    python -m engine.reelstats --days 14    over the last 14 days
"""
import argparse
import json
from datetime import datetime, timedelta, timezone

import requests

from config import DATA_DIR

FILE = DATA_DIR / "reelstats.json"
PLATS = ["youtube", "facebook", "tiktok", "instagram"]


def load():
    return json.loads(FILE.read_text()) if FILE.exists() else {}


def kind_of(topic):
    """The kind of reel, from its name: clip, clip_vs, clip_react, explain, map, chat, texts, waited, ..."""
    head = topic.split("__")[0]
    if head == "clip":
        return "clip_vs" if "__vs_" in topic else "clip_react" if "__react_" in topic else "clip"
    return head


def numbers(d):
    """Only the numbers of an analytics block (views, likes, watch time, completion...)."""
    return {k: v for k, v in (d or {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}


def pull(zid):
    from engine.upload import ZAPI, zheaders
    r = requests.get(f"{ZAPI}/analytics", params={"postId": zid}, headers=zheaders(), timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code}: {r.text[:120]}")
    j = r.json()
    per = {p.get("platform"): numbers(p.get("analytics")) for p in j.get("platformAnalytics") or [] if p.get("platform")}
    return numbers(j.get("analytics")), per


def run():
    from engine.streamclips import load_state
    from engine.upload import load_posts
    stats, posts, now = load(), load_posts(), datetime.now(timezone.utc)
    clips = {p["topic"]: p for p in load_state().get("posted", [])}
    n = 0
    for topic, rec in posts.items():
        zid, at = rec.get("zernio_id"), rec.get("posted_at")
        if not zid or not at:
            continue
        age = now - datetime.fromisoformat(at)
        old = stats.get(topic, {})
        if age < timedelta(hours=20) or age > timedelta(days=8) or old.get("at", "") > (now - timedelta(hours=20)).isoformat():
            continue
        try:
            tot, per = pull(zid)
            if rec.get("ig_zernio_id"):            # Instagram posted 2 h later as its own post
                itot, iper = pull(rec["ig_zernio_id"])
                per["instagram"] = iper.get("instagram") or itot
        except Exception as e:
            print(f"      reel stats: analytics unavailable ({str(e)[:120]})")
            break
        views = {p: int(per.get(p, {}).get("views") or 0) for p in per}
        c = clips.get(topic, {})
        stats[topic] = {"kind": kind_of(topic), "title": rec.get("title"), "posted_at": at, "slot": rec.get("slot"),
                        "views": sum(views.values()) or int(tot.get("views") or 0), "per_platform": views,
                        "completion": tot.get("completionRate"), "avg_watch_ms": tot.get("igReelsAvgWatchTime"),
                        "raw": {"total": tot, **per}, "fmt": c.get("fmt"), "layout": c.get("layout"), "at": now.isoformat()}
        n += 1
    FILE.write_text(json.dumps(stats, indent=2, ensure_ascii=False))
    print(f"      reel stats: updated {n}")


def watch_s(s, plat=None):
    """Average watch time in seconds where the platform reports it (any field with 'watch' and 'time' in its name)."""
    blocks = [s.get("raw", {}).get(plat, {})] if plat else [s.get("raw", {}).get(p, {}) for p in PLATS] + [s.get("raw", {}).get("total", {})]
    for b in blocks:
        for k, v in b.items():
            if "watch" in k.lower() and "time" in k.lower() and "total" not in k.lower() and v:
                return v / 1000 if v > 300 else v      # some fields are in ms
    return None


def avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(x, d=0):
    return "-" if x is None else f"{x:,.{d}f}"


def report(days=7):
    cut = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    rows = [s for s in load().values() if s.get("posted_at", "") >= cut]
    if not rows:
        print(f"No reel stats for the last {days} days yet.")
        return
    print(f"\nLAST {days} DAYS: {len(rows)} reels with stats (views as of the last daily update; a reel stops updating at 8 days old)\n")
    print(f"{'kind':<14}{'reels':>6}{'avg views':>11}" + "".join(f"{p[:8]:>11}" for p in PLATS) + f"{'watch s':>9}")
    kinds = sorted({s["kind"] for s in rows}, key=lambda k: -sum(1 for s in rows if s["kind"] == k))
    for k in kinds:
        g = [s for s in rows if s["kind"] == k]
        line = f"{k:<14}{len(g):>6}{fmt(avg([s['views'] for s in g])):>11}"
        for p in PLATS:
            line += f"{fmt(avg([s['per_platform'][p] for s in g if p in s['per_platform']])):>11}"
        print(line + f"{fmt(avg([watch_s(s) for s in g]), 1):>9}")
    ours = [s for s in rows if s["kind"] in ("auto", "series", "chat", "story", "explain", "map") and s.get("posted_at")]
    if ours:                                    # the outro test (until Dec 15): even days end without the logo outro
        from zoneinfo import ZoneInfo
        day = lambda s: datetime.fromisoformat(s["posted_at"]).astimezone(ZoneInfo("America/Toronto")).day
        print("\nOUTRO TEST: explainers, series and chats, logo outro (odd days) vs cut (even days)\n")
        print(f"{'outro':<14}{'reels':>6}{'avg views':>11}{'watch s':>9}{'complete':>10}")
        for lab, keep in (("with outro", 1), ("cut", 0)):
            g = [s for s in ours if day(s) % 2 == keep]
            if g:
                print(f"{lab:<14}{len(g):>6}{fmt(avg([s['views'] for s in g])):>11}{fmt(avg([watch_s(s) for s in g]), 1):>9}"
                      f"{fmt(avg([s.get('completion') for s in g]), 1):>10}")
    ab = [s for s in rows if s["kind"] == "clip" and s.get("fmt") in ("news", "plain")]
    if ab:
        print(f"\nA/B TEST, single clips: A news vs B plain (Facebook, TikTok, Instagram)\n")
        print(f"{'format':<14}{'reels':>6}{'avg views':>11}{'facebook':>11}{'tiktok':>11}{'instagr':>11}{'watch s':>9}{'complete':>10}")
        for f in ("news", "plain"):
            g = [s for s in ab if s["fmt"] == f]
            if not g:
                continue
            print(f"{('A news' if f == 'news' else 'B plain'):<14}{len(g):>6}{fmt(avg([s['views'] for s in g])):>11}"
                  + "".join(f"{fmt(avg([s['per_platform'][p] for s in g if p in s['per_platform']])):>11}" for p in ("facebook", "tiktok", "instagram"))
                  + f"{fmt(avg([watch_s(s) for s in g]), 1):>9}{fmt(avg([s.get('completion') for s in g]), 1):>10}")
    top = sorted(rows, key=lambda s: -s["views"])[:5]
    print("\nTOP 5")
    for s in top:
        print(f"  {s['views']:>7,}  {s['kind']:<11} {(s.get('title') or '')[:60]}")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="the report only, no update")
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    if not a.report:
        run()
    report(a.days)
