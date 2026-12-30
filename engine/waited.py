"""While we waited for GTA 6: six "GTA V release day vs GTA 6" price pairs, then a 3D finale of the multiples.

GTA V came out Sep 17, 2013. GTA 6 comes out Nov 19, 2026. Until then the GTA 6 side is today's price;
from launch day on, stocks lock to the Nov 19 close (monthly prices use the latest month).

Data: Yahoo Finance (adjusted close, "$1,000 in X") and US BLS average prices / FRED series. No voice, no Claude.
Several videos a day (workflow gta_waited.yml), each a different mix of items.

    python -m engine.waited --dry      build the data and props only
    python -m engine.waited            render to media/waited__<date>__<n>/final.mp4
    python -m engine.waited --post     render and post right away (what the workflow runs)
    python -m engine.waited --flat     the flat finale only (no 3D)
"""
import argparse
import json
import random
import subprocess
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from config import DATA_DIR, MEDIA_DIR
from engine import recipes
from engine.render import PUBLIC, VIDEO_DIR

GTA5 = date(2013, 9, 17)
GTA6 = date(2026, 11, 19)
STATE = DATA_DIR / "waited.json"
ROUNDS = 5                                   # 4 quick rounds + the big one (was 6: shorter Shorts get finished and replayed more)
HOOK, ROUND, FINALE, FOLLOW = 2.0, 2.3, 3.4, 1.6

# (ticker, name) -> "$1,000 in <name>"
STOCKS = [("NVDA", "Nvidia"), ("TSLA", "Tesla"), ("NFLX", "Netflix"), ("AMD", "AMD"), ("AAPL", "Apple"),
          ("AMZN", "Amazon"), ("MSFT", "Microsoft"), ("GOOGL", "Google"), ("META", "Meta"), ("TTWO", "Take-Two"),
          ("SONY", "Sony"), ("NTDOY", "Nintendo"), ("COST", "Costco"), ("MCD", "McDonald's"), ("SPY", "the S&P 500"),
          ("GC=F", "gold"), ("NKE", "Nike"), ("DIS", "Disney"), ("GME", "GameStop")]
# (FRED series, short name, headline, ticket line, unit) ; unit: "usd2" prices, "usd0", "usdT" (millions -> $T)
PRICES = [("APU0000708111", "Eggs", "A dozen eggs.", "A DOZEN EGGS", "usd2"),
          ("APU000074714", "Gas", "A gallon of gas.", "A GALLON OF GAS", "usd2"),
          ("APU0000702111", "Bread", "A pound of bread.", "A POUND OF BREAD", "usd2"),
          ("APU0000703112", "Beef", "A pound of ground beef.", "A POUND OF BEEF", "usd2"),
          ("APU0000717311", "Coffee", "A pound of coffee.", "A POUND OF COFFEE", "usd2"),
          ("APU0000709112", "Milk", "A gallon of milk.", "A GALLON OF MILK", "usd2"),
          ("APU0000706111", "Chicken", "A pound of chicken.", "A POUND OF CHICKEN", "usd2"),
          ("APU0000704111", "Bacon", "A pound of bacon.", "A POUND OF BACON", "usd2"),
          ("APU000072610", "Power", "Electricity, per kWh.", "ONE KWH OF POWER", "usd3")]
LIFE = [("FEDMINNFRWG", "Min wage", "The federal minimum wage.", "MINIMUM WAGE / HR", "usd2"),
        ("CES0500000003", "Pay", "The average hourly pay.", "AVERAGE PAY / HR", "usd2"),
        ("MSPUS", "Home", "The median US home.", "MEDIAN HOME PRICE", "usd0"),
        ("GFDEBTN", "US debt", "The US national debt.", "US NATIONAL DEBT", "usdT")]
HOOKS = [("GTA V came out in 2013.", "Here's what 13 years of waiting did to prices."),
         ("We've waited 13 years for GTA 6.", "Look what happened in the meantime."),
         ("GTA V release day vs GTA 6 release day.", "Same wait. Wildly different results."),
         ("13 years between GTA V and GTA 6.", "Here's what that wait cost you.")]
THEMES = ["mixed", "stocks", "prices", "gamer"]
GAMER = {"TTWO", "SONY", "NTDOY", "AMD", "NVDA", "GME", "MSFT"}
GAME_PRICE = {"key": "GTA", "name": "GTA itself", "kind": "price", "head": "The game itself.", "what": "NEW GTA AT LAUNCH",
              "then": "$59.99", "now": "$79.99", "r": 79.99 / 59.99, "thenDate": "SEP 17, 2013", "nowDate": "NOV 19, 2026",
              "fact": "A new GTA at launch: $59.99 (GTA V, 2013) vs $79.99 (GTA 6, 2026)"}
TITLES = ["Everything that changed while we waited for GTA 6 💀", "13 years waiting for GTA 6: {fin} went {mult} 🤯",
          "GTA V day vs GTA 6 day: what changed 💸", "What 13 years of waiting for GTA 6 did to prices 😭"]


# ---------- data ----------
def money(v, unit):
    if unit == "usdT":
        return f"${v / 1e6:.1f}T"
    if unit == "usd0":
        return f"${v:,.0f}"
    if unit == "usd3":
        return f"${v:.3f}"
    return f"${v:,.2f}"


def mult_text(r):
    if abs(r - 1) < 0.005:
        return "SAME"
    if r >= 2:
        return f"×{r:,.1f}" if r < 100 else f"×{r:,.0f}"
    return f"+{(r - 1) * 100:.0f}%" if r > 1 else f"-{(1 - r) * 100:.0f}%"


def follow_card(today, at):
    """The last 1.6 s of a GTA-season reel: a reason to follow, tied to the GTA 6 countdown."""
    days = (GTA6 - today).days
    if days > 1:
        f = {"kicker": "GTA 6 IN", "big": str(days), "line": "days.", "em": "One a day till then."}
    elif days == 1:
        f = {"kicker": "GTA 6 IN", "big": "1", "line": "day.", "em": "Follow for launch day."}
    elif days == 0:
        f = {"kicker": "GTA 6 IS", "big": "OUT", "line": "today.", "em": "One a day all launch week."}
    else:
        f = {"kicker": "GTA 6 · DAY", "big": str(1 - days), "line": "Follow for", "em": "one a day."}
    return {"at": round(at, 2), **f}


def gta6_side(today):
    """The date the GTA 6 side is measured at: launch day once it's here, today before."""
    return min(today, GTA6) if today >= GTA6 else today


def stock_pair(ticker, name, today):
    import yfinance as yf
    end = gta6_side(today)
    px = yf.download(ticker, start="2013-09-10", end=(end + timedelta(days=1)).isoformat(), auto_adjust=True, progress=False)["Close"]
    s = (px[ticker] if hasattr(px, "columns") else px).dropna()
    s = s[s > 0]
    a = s[s.index >= "2013-09-17"]
    if a.empty or (a.index[0].date() - GTA5).days > 5:
        raise ValueError("no price near GTA V day")
    v0, v1, d1 = float(a.iloc[0]), float(s.iloc[-1]), s.index[-1].date()
    end_v = 1000 * v1 / v0
    return {"key": ticker, "name": name, "kind": "stock", "head": f"$1,000 in {name}.", "what": f"$1,000 IN {name.upper()}",
            "then": "$1,000", "now": money(end_v, "usd0"), "r": end_v / 1000, "thenDate": "SEP 17, 2013",
            "nowDate": f"{d1:%b %-d, %Y}".upper(),
            "fact": f"$1,000 in {name} on Sep 17, 2013 (GTA V release) was worth {money(end_v, 'usd0')} on {d1:%b %-d, %Y}"}


def series_pair(sid, name, head, what, unit, today):
    m = recipes.fred_monthly(sid)              # {"YYYY-MM": value}; quarterly series are keyed by their first month
    then_k = max((k for k in m if k <= "2013-09"), default=None)
    if not then_k or then_k < "2013-01":
        raise ValueError("no 2013 value")
    end_k = max(k for k in m if k <= f"{gta6_side(today):%Y-%m}")
    v0, v1 = m[then_k], m[end_k]
    lab = lambda k: date(int(k[:4]), int(k[5:]), 1).strftime("%b %Y").upper()
    return {"key": sid, "name": name, "kind": "price", "head": head, "what": what, "then": money(v0, unit), "now": money(v1, unit),
            "r": v1 / v0, "thenDate": lab(then_k), "nowDate": lab(end_k),
            "fact": f"{head.rstrip('.')}: {money(v0, unit)} ({lab(then_k).title()}) vs {money(v1, unit)} ({lab(end_k).title()})"}


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"count": 0, "finales": [], "made": []}


def build(today=None, seed=None):
    """Six pairs, then the finale. The mix rotates by theme:
    mixed: 2 everyday prices, 1 cost-of-life number, 2 stocks; stocks: 5 stocks; prices: 5 prices; gamer: gaming stocks and the game's own price.
    The last round is always the stock with the biggest multiple (not used as the finale in the last 4 videos)."""
    today = today or datetime.now().date()
    st = load_state()
    n = st["count"] if seed is None else seed
    theme = THEMES[(n // 2) % len(THEMES)]
    rnd = random.Random(1000 + n)
    stock_pool = [x for x in STOCKS if x[0] in GAMER] if theme == "gamer" else STOCKS
    got_s, got_p, got_l = [], [], []
    for t, nm in rnd.sample(stock_pool, len(stock_pool)):
        try:
            got_s.append(stock_pair(t, nm, today))
        except Exception as e:  # one ticker failing never stops the video
            print(f"      skipped {nm}: {e}")
        if len(got_s) >= 7:
            break
    for pool, out, k in ((PRICES, got_p, 3), (LIFE, got_l, 2)):
        for row in rnd.sample(pool, len(pool)):
            try:
                out.append(series_pair(*row, today))
            except Exception as e:
                print(f"      skipped {row[1]}: {e}")
            if len(out) >= k:
                break
    if len(got_s) < 3 or len(got_p) + len(got_l) < 3:
        raise RuntimeError(f"not enough data ({len(got_s)} stocks, {len(got_p) + len(got_l)} prices)")
    # the finale: the biggest multiple among the stocks, not used as the finale in the last 4 videos
    recent = set(st["finales"][-4:])
    big = sorted(got_s, key=lambda x: -x["r"])
    fin = next((x for x in big if x["key"] not in recent), big[0])
    k_st = {"mixed": 2, "stocks": 4, "prices": 1, "gamer": 3}[theme]
    others = [x for x in got_s if x is not fin][:k_st]
    extra = [GAME_PRICE] if theme == "gamer" or (theme == "mixed" and n % 3 == 0) else []
    rest = (extra + got_p[:2] + got_l[:1] + got_p[2:] + got_l[1:])[:ROUNDS - 1 - len(others)]
    if len(rest) + len(others) < ROUNDS - 1:  # not enough of one kind: top up with the other
        others = [x for x in got_s if x is not fin][:ROUNDS - 1 - len(rest)]
    mid = sorted(rest + others, key=lambda x: x["r"])
    opener = max((x for x in mid if x["kind"] == "price"), key=lambda x: x["r"], default=None)  # open on a shock everyone feels
    rounds = ([opener] if opener else []) + [x for x in mid if x is not opener] + [fin]
    hookA, hookB = HOOKS[n % len(HOOKS)]
    for x in rounds:
        x["stamp"] = mult_text(x["r"])
    days = (GTA6 - today).days
    badge = f"GTA 6 IN {days} DAYS" if days > 1 else "GTA 6 IS OUT TOMORROW" if days == 1 else "GTA 6 IS OUT TODAY" if days == 0 else "GTA 6 IS OUT"
    end = HOOK + len(rounds) * ROUND + FINALE
    duration = round(end + FOLLOW, 2)
    props = {"pal": "vice", "duration": duration, "label": "WHILE WE WAITED · GTA 6", "badge": badge, "hookA": hookA, "hookB": hookB,
             "teaser": "THE LAST ONE IS INSANE", "rounds": [{k: x[k] for k in ("name", "head", "what", "then", "now", "thenDate", "nowDate", "stamp", "r")} for x in rounds],
             "hook": HOOK, "round": ROUND, "flat": False,
             "hookStyle": "payoff", "follow": follow_card(today, end)}
    title = TITLES[n % len(TITLES)].format(fin=fin["name"].replace("the ", ""), mult=fin["stamp"].replace("×", "x"))
    lines = "\n".join(f"• {x['fact']}" for x in rounds)
    meta = {"title": title,
            "description": (f"GTA V came out on Sep 17, 2013. GTA 6 comes out on Nov 19, 2026. Here's what changed in between:\n{lines}\n\n"
                            "Sources: Yahoo Finance (adjusted close), US Bureau of Labor Statistics and FRED. Not financial advice.\n"
                            "#gta6 #gtav #gta"),
            "pinned_comment": "What did you buy in 2013? 👇"}
    topic = f"waited__{today:%Y%m%d}__{n}"
    return topic, props, meta, fin["key"]


# ---------- the other GTA formats (same sunset look) ----------
RELEASES = [(2001, 10, "III"), (2002, 10, "VICE CITY"), (2004, 10, "SAN ANDREAS"), (2008, 4, "IV"), (2013, 9, "V")]
BOARDS = [("gaps", None), ("gas", ("APU000074714", "A gallon of gas", "GAS, GALLON")), ("game", None),
          ("eggs", ("APU0000708111", "A dozen eggs", "EGGS, DOZEN")), ("wage", ("FEDMINNFRWG", "The minimum wage", "MIN WAGE")),
          ("milk", ("APU0000709112", "A gallon of milk", "MILK, GALLON"))]
RECEIPT_ITEMS = [("APU0000708111", "EGGS, DOZEN"), ("APU0000709112", "MILK, GALLON"), ("APU0000702111", "BREAD, LB"),
                 ("APU0000703112", "GROUND BEEF, LB"), ("APU0000717311", "COFFEE, LB"), ("APU000074714", "GAS, GALLON")]
SOURCE = "Sources: US Bureau of Labor Statistics and FRED."


def latest_key(m, today):
    return max(k for k in m if k <= f"{gta6_side(today):%Y-%m}")


def board(n, today):
    kind, spec = BOARDS[n % len(BOARDS)]
    year6 = 2026
    rows, at = [], lambda i: round(2.6 + 2.2 * i, 2)
    if kind == "gaps":
        names = ["III", "VC", "SA", "IV", "V", "VI"]
        years = [2001, 2002, 2004, 2008, 2013, 2026]
        for i, (nm, y) in enumerate(zip(names, years)):
            gap = "" if i == 0 else f"{y - years[i - 1]}Y"
            rows.append({"text": f"{nm:<4}{y}{gap:>4}", "at": at(i), "hot": nm == "VI"})
        hook, end = ("The longest wait", "in GTA history."), ("13 years between V and VI.", "The longest wait ever.")
        teaser = {"text": rows[-1]["text"], "line": "V to VI:", "em": "13 years. The rest? Watch."}
        title, facts = "The wait between every GTA game 😭", "GTA III 2001, Vice City 2002, San Andreas 2004, GTA IV 2008, GTA V 2013, GTA 6 2026."
    elif kind == "game":
        import csv
        with open(DATA_DIR / "gta_launch_prices.csv", newline="") as f:
            g = list(csv.DictReader(f))
        for i, r in enumerate(g):
            rows.append({"text": f"{r['us_launch_date'][:4]}{'$' + r['launch_price_usd']:>8}", "at": at(i), "hot": r is g[-1]})
        hook, end = ("What a new GTA cost", "on launch day."), (f"${g[0]['launch_price_usd']} to ${g[-1]['launch_price_usd']}.", "Over 25 years.")
        teaser = {"text": rows[-1]["text"], "line": "GTA 6:", "em": f"${g[-1]['launch_price_usd']}. Now the rest."}
        title, facts = "What every GTA cost on launch day 💸", " ".join(f"{r['game']}: ${r['launch_price_usd']} ({r['us_launch_date'][:4]})." for r in g)
    else:
        sid, what, _ = spec
        m = recipes.fred_monthly(sid)
        vals = []
        for y, mo, nm in RELEASES:
            k = f"{y}-{mo:02d}"
            if k in m:
                vals.append((str(y), m[k], nm))
        k6 = latest_key(m, today)
        vals.append((k6[:4] if today >= GTA6 else "NOW", m[k6], "6"))
        top = max(v for _, v, _ in vals)
        for i, (lab, v, nm) in enumerate(vals):
            rows.append({"text": f"{lab:<4}{'$' + format(v, '.2f'):>8}", "at": at(i), "hot": v == top or nm == "6"})
        hook = (f"{what},", "on every GTA release day.")
        teaser = {"text": rows[-1]["text"], "line": f"{what} now.", "em": f"Back in GTA III: ${vals[0][1]:.2f}."}
        end = (f"GTA III: ${vals[0][1]:.2f}.", f"GTA 6: ${vals[-1][1]:.2f}.")
        title = f"{what} on every GTA release day ⛽" if kind == "gas" else f"{what} on every GTA release day 💸"
        facts = " ".join(f"GTA {nm}: ${v:.2f} ({lab})." for lab, v, nm in vals) + " " + SOURCE
    dur = rows[-1]["at"] + 6.2
    props = {"pal": "vice", "duration": round(dur + FOLLOW, 2), "label": "THE BOARD · GTA", "hookA": hook[0], "hookB": hook[1],
             "endA": end[0], "endB": end[1], "header": "", "rows": rows, "teaser": teaser, "follow": follow_card(today, dur)}
    meta = {"title": title, "description": f"{facts}\nGTA 6 comes out November 19, 2026.\n#gta6 #gta #gtav",
            "pinned_comment": "Which GTA did you play first? 👇"}
    return "EdFlap", f"board_{kind}", props, meta


def receipt(n, today):
    items, k_end = [], None
    for sid, name in RECEIPT_ITEMS:
        try:
            m = recipes.fred_monthly(sid)
            k_end = latest_key(m, today)
            items.append({"name": name, "a": round(m["2013-09"], 2), "b": round(m[k_end], 2)})
        except Exception as e:
            print(f"      skipped {name}: {e}")
    if len(items) < 4:
        raise RuntimeError("not enough grocery prices")
    ta, tb = sum(i["a"] for i in items), sum(i["b"] for i in items)
    pct = round((tb / ta - 1) * 100)
    props = {"pal": "vice", "duration": 21 + FOLLOW, "follow": follow_card(today, 21), "label": "THE RECEIPT · GTA", "hookA": "Same grocery run.", "hookB": "GTA V day vs GTA 6 day.",
             "endA": "Same cart.", "endB": f"+{pct}% since GTA V.", "store": "VICE STORIES MARKET", "sub": "GTA V DAY VS GTA 6 DAY",
             "colA": "2013", "colB": k_end[:4], "items": items, "printStart": 2.6, "printEnd": 12.5}
    lines = "\n".join(f"• {i['name'].title()}: ${i['a']:.2f} (Sep 2013) vs ${i['b']:.2f} ({k_end})" for i in items)
    meta = {"title": "The same grocery cart, GTA V day vs GTA 6 day 🧾",
            "description": f"Average US prices when GTA V came out (Sep 2013) vs now:\n{lines}\nTotal: ${ta:.2f} vs ${tb:.2f} (+{pct}%).\n{SOURCE}\n#gta6 #gtav #inflation",
            "pinned_comment": "Which one hurts the most? 👇"}
    return "EdReceipt", "receipt", props, meta


# Vice Pawn & Loan (video/src/ed/Pawn.tsx): 6 items, GTA V day (Sep 2013) vs the latest month, US average prices (BLS via FRED).
# Each theme lists more than 6 so a series that fails to load is skipped.
PAWN_THEMES = [
    ("Breakfast on ", "GTA V", " day vs today", [
        ("APU0000708111", "🥚", "Eggs, dozen"), ("APU0000704111", "🥓", "Bacon, lb"), ("APU0000702111", "🍞", "Bread, lb"),
        ("APU0000709112", "🥛", "Milk, gallon"), ("APU0000717311", "☕", "Coffee, lb"), ("APU0000713111", "🍊", "Orange juice"),
        ("APU0000711211", "🍌", "Bananas, lb")]),
    ("A cookout on ", "GTA V", " day vs today", [
        ("APU0000703112", "🍔", "Ground beef, lb"), ("APU0000706111", "🍗", "Chicken, lb"), ("APU0000710212", "🧀", "Cheddar, lb"),
        ("APU0000712311", "🍅", "Tomatoes, lb"), ("APU0000712112", "🥔", "Potatoes, lb"), ("APU0000702111", "🍞", "Bread, lb"),
        ("APU0000710411", "🍦", "Ice cream")]),
    ("The basics on ", "GTA V", " day vs today", [
        ("APU000074714", "⛽", "Gas, gallon"), ("APU000072610", "💡", "Power, kWh"), ("APU0000709112", "🥛", "Milk, gallon"),
        ("APU0000708111", "🥚", "Eggs, dozen"), ("APU0000702111", "🍞", "Bread, lb"), ("APU0000715211", "🍬", "Sugar, lb"),
        ("APU0000711211", "🍌", "Bananas, lb")]),
]


# Gamer bills: US list prices, no live source, so they are fixed here and checked by hand. Telegram asks for a recheck after 90 days.
# 2013: GTA V, PS4 and Xbox One launch prices, PS Plus year, DualShock 4, Netflix. Now: Rockstar, Sony (Apr 2026), Microsoft (Aug 2026), Netflix (Mar 2026).
GAMER_CHECKED = "2026-11-25"
GAMER_PAWN = [
    {"ico": "", "name": "New GTA game", "a": 59.99, "b": 79.99, "chip": {"bg": "#E8436E", "a": "GTA\nV", "b": "GTA\n6"}},
    {"ico": "", "name": "PlayStation", "a": 399.99, "b": 649.99, "chip": {"bg": "#0070D1", "a": "PS4", "b": "PS5"}},
    {"ico": "", "name": "Xbox", "a": 499.99, "b": 799.99, "chip": {"bg": "#107C10", "a": "XBOX\nONE", "b": "SERIES\nX"}},
    {"ico": "🌐", "name": "PS Plus, 1 year", "a": 49.99, "b": 79.99},
    {"ico": "🎮", "name": "Extra controller", "a": 59.99, "b": 74.99},
    {"ico": "📺", "name": "Netflix, 1 month", "a": 7.99, "b": 19.99},
]


def pawn(n, today):
    k_end, cart, ask, src = None, "The cart", "Which one hurts the most? 👇", SOURCE
    if n % (len(PAWN_THEMES) + 1) == 0:                        # every 4th pawn reel is gamer bills, starting with the next one
        pre, em, post, col = "Gamer bills in ", "2013", " vs today", "2013"
        items, k_end, cart, ask = [dict(i) for i in GAMER_PAWN], "now", "All of it", "Which one hurts the most? 👇"
        src = f"Sources: Rockstar, Sony, Microsoft and Netflix US list prices (checked {GAMER_CHECKED})."
        if (today - datetime.strptime(GAMER_CHECKED, "%Y-%m-%d").date()).days > 90:
            from engine.texts import warn
            warn(f"🕹️ Gamer bills pawn prices were last checked {GAMER_CHECKED}. Ask Claude to recheck them.")
        cands = []
    else:
        pre, em, post, cands = PAWN_THEMES[n % (len(PAWN_THEMES) + 1) - 1]
        col, items = "SEP 2013", []
    for sid, ico, name in cands:
        if len(items) == 6:
            break
        try:
            m = recipes.fred_monthly(sid)
            k = latest_key(m, today)
            items.append({"ico": ico, "name": name, "a": round(m["2013-09"], 2), "b": round(m[k], 2)})
            k_end = max(k_end or k, k)
        except Exception as e:
            print(f"      skipped {name}: {e}")
    if len(items) < 6:
        raise RuntimeError(f"only {len(items)} prices loaded for the pawn shop")
    start, step = 1.4, 1.35
    total_at = start + 5 * step + step * 0.42 + 2.1               # same as pawnTimes() in Pawn.tsx: biggest jump, then the total
    props = {"pal": "vice", "pre": pre, "em": em, "post": post, "colA": col, "items": items, "start": start, "step": step,
             "cart": cart, "ask": ask, "outroAt": round(total_at + 3.4, 2), "duration": round(total_at + 3.4 + 1.6, 2), "headA": f"{pre}{em}{post}"}
    ta, tb = sum(i["a"] for i in items), sum(i["b"] for i in items)
    pct = round((tb / ta - 1) * 100)
    when = "2013" if col == "2013" else "Sep 2013"
    lines = "\n".join(f"• {i['name']}: ${i['a']:.2f} ({when}) vs ${i['b']:.2f} ({k_end})" for i in items)
    intro = "US list prices the year GTA V came out (2013) vs now" if col == "2013" else "Average US prices when GTA V came out (Sep 2013) vs now"
    meta = {"title": f"{pre}{em}{post} 🧾",
            "description": f"{intro}:\n{lines}\n{cart}: ${ta:,.2f} vs ${tb:,.2f} ({pct:+d}%).\n{src}\n#gta6 #gtav #inflation",
            "pinned_comment": ask}
    return "EdPawn", "pawn", props, meta


def coins(n, today):
    m = recipes.fred_monthly("CPIAUCSL")
    k_end = latest_key(m, today)
    pts = [[2013, m["2013-09"]]] + [[y, m[f"{y}-09"]] for y in range(2015, int(k_end[:4])) if f"{y}-09" in m] + [[int(k_end[:4]), m[k_end]]]
    buys = round(100 * m["2013-09"] / m[k_end])
    props = {"pal": "vice", "duration": 19 + FOLLOW, "follow": follow_card(today, 19), "label": "THE SHRINKING $100 · GTA", "hookA": "$100 on GTA V release day.", "hookB": "Watch what it buys now.",
             "endA": "That GTA V-day $100 now buys", "endB": f"${buys} of stuff.", "start": 2.6, "end": 14.0, "cpi": pts}
    meta = {"title": f"$100 from GTA V day is now worth ${buys} 😬",
            "description": f"$100 on the day GTA V came out (Sep 2013) buys about ${buys} worth of stuff today (US CPI, {k_end}).\n{SOURCE}\n#gta6 #gtav #inflation",
            "pinned_comment": "What did $100 get you in 2013? 👇"}
    return "EdCoins", "coins", props, meta


# higher or lower v2 (video/src/ed/HL2.tsx): 5 items, the first one shown, 4 rounds, the top one, the logo outro
_HL_START, _HL_ROUND, _HL_END = 2.2, 3.3, 2.6
HL_TIMING = {"start": _HL_START, "round": _HL_ROUND, "outroAt": round(_HL_START + 4 * _HL_ROUND + _HL_END, 2),
             "duration": round(_HL_START + 4 * _HL_ROUND + _HL_END + 1.6, 2)}


def usd(v):
    return f"${v:,.0f}" if float(v).is_integer() else f"${v:,.2f}"


def short(name):
    """A tile label from a game's name: GTA V -> GTAV, Red Dead Redemption 2 -> RDR2, Minecraft -> MIN."""
    words = name.replace(":", " ").replace("-", " ").split()
    if len(words) == 1:
        return words[0][:4] if words[0].isupper() else words[0][:3].upper()
    return "".join(w if (w.isupper() or w.isdigit()) and len(w) <= 4 else w[0].upper() for w in words)[:5]


# the publisher's logo on each game's tile (logo.dev); a game missing here keeps a colored tile
PUBLISHERS = {"Minecraft": "mojang.com", "GTA V": "rockstargames.com", "Red Dead Redemption 2": "rockstargames.com",
              "Wii Sports": "nintendo.com", "Mario Kart 8": "nintendo.com", "PUBG": "krafton.com", "Super Mario Bros.": "nintendo.com"}


def consoles(n, today):
    import csv
    with open(DATA_DIR / "console_launch_prices.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    pick = random.Random(77 + n).sample(rows, 5)
    from engine.stockrace import logo_file
    brand = {"playstation": "playstation.com", "xbox": "xbox.com", "nintendo": "nintendo.com", "sega": "sega.com"}
    items = [{"name": r["console"], "sub": r["us_launch_date"][:4], "value": float(r["launch_price_usd"]), "short": r["short"],
              "logo": logo_file(brand.get(r["family"]))} for r in pick]
    top = max(items, key=lambda x: x["value"])
    props = {"pal": "vice", **HL_TIMING, "hookA": "Console launch prices.", "hookB": "Higher or lower?",
             "endA": f"The priciest one here: the {top['name']},", "endB": f"{usd(top['value'])} back in {top['sub']}.", "unit": "LAUNCH PRICE", "items": items}
    meta = {"title": "Console launch prices: higher or lower? 🎮",
            "description": "US launch prices: " + ", ".join(f"{i['name']} ${i['value']:g} ({i['sub']})" for i in items) + ".\nGTA 6 comes out November 19, 2026 on PS5 and Xbox Series X and S.\n#gta6 #playstation #xbox",
            "pinned_comment": "How many did you get right? 👇"}
    return "EdHL2", "consoles", props, meta


def bestsellers(n, today):
    """Best-selling games ever (publisher-reported copies, data/best_selling_games.csv), GTA V always in."""
    import csv
    with open(DATA_DIR / "best_selling_games.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    rnd = random.Random(55 + n)
    gta = next(r for r in rows if r["game"] == "GTA V")
    pick = rnd.sample([r for r in rows if r is not gta], 4) + [gta]
    rnd.shuffle(pick)
    from engine.stockrace import logo_file
    items = [{"name": r["game"], "sub": r["year"], "value": float(r["million_copies"]), "short": short(r["game"]),
              "logo": logo_file(PUBLISHERS.get(r["game"]))} for r in pick]
    top = max(items, key=lambda x: x["value"])
    props = {"pal": "vice", **HL_TIMING, "hookA": "Best-selling games ever.", "hookB": "Higher or lower?",
             "endA": f"The top seller here: {top['name']},", "endB": f"{top['value']:g} million copies.", "unit": "COPIES SOLD", "fmt": "millions",
             "items": items}
    meta = {"title": "Best-selling games ever: higher or lower? 🎮",
            "description": "Copies sold, as reported by the publishers: " + ", ".join(f"{r['game']} {float(r['million_copies']):g}M ({r['as_of']})" for r in pick)
                           + ".\nGTA V alone has sold over 230 million copies. GTA 6 comes out November 19, 2026.\n#gta6 #gtav #gaming",
            "pinned_comment": "How many did you get right? 👇"}
    return "EdHL2", "bestsellers", props, meta


FORMATS = ["waited", "board", "waited", "receipt", "bestsellers", "waited", "board", "consoles", "waited", "coins"]
OTHER = {"pawn": pawn, "board": board, "receipt": receipt, "coins": coins, "consoles": consoles, "bestsellers": bestsellers}


# ---------- video ----------
def pick_music(topic):
    from engine import music
    return music.pick("gta", topic)


def render(out, final, flat_only=False):
    """3D finale first; if that fails, the flat finale. Tickets are the same either way."""
    from engine.texts import warn
    gl = "angle" if sys.platform == "darwin" else "swangle"
    base = ["npx", "remotion", "render", "src/index.ts", "EdWaited", str(final), "--codec=h264", "--crf=18"]
    if not flat_only:
        if subprocess.run(base + [f"--props={out / 'props.json'}", f"--gl={gl}"], cwd=VIDEO_DIR).returncode == 0:
            return "3d"
        print("      3D render failed, rendering the flat finale instead")
        warn(f"⚠️ 3D render failed for {out.name}, the flat finale was used instead.")
    props = json.loads((out / "props.json").read_text())
    (out / "props_flat.json").write_text(json.dumps({**props, "flat": True}, indent=2, ensure_ascii=False))
    subprocess.run(base + [f"--props={out / 'props_flat.json'}"], cwd=VIDEO_DIR, check=True)
    return "flat"


# ---------- While we waited: the flip clock ----------
def render_comp(topic, comp, props, meta, dry):
    out = MEDIA_DIR / topic
    out.mkdir(parents=True, exist_ok=True)
    music = pick_music(topic)
    props["music"] = f"music/{music}" if music else None
    final = out / "final.mp4"
    (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
    (out / "upload.json").write_text(json.dumps({"topic": topic, **meta, "file": str(final)}, indent=2, ensure_ascii=False))
    print(f"      {topic}: {meta['title']} ({props['duration']}s, {comp}, music {music})")
    if dry:
        return topic, None
    gl = "angle" if sys.platform == "darwin" else "swangle"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", comp, str(final), f"--props={out / 'props.json'}",
                    "--codec=h264", "--crf=18", f"--gl={gl}"], cwd=VIDEO_DIR, check=True)
    return topic, final


def make_flip(dry=False, today=None):
    """The flip clock, 2013 -> 2026, one Vice News headline a year (data/waited_news.json, the variant rotates)."""
    today = today or datetime.now().date()
    st = load_state()
    n = st.get("other", {}).get("flip", 0)
    news = json.loads((DATA_DIR / "waited_news.json").read_text())
    events = [{"year": int(y), "head": v[n % len(v)][0], "sub": v[n % len(v)][1]} for y, v in sorted(news.items())]
    hook, step, end = 1.0, 0.9, 2.2
    end_at = hook + len(events) * step + 0.3
    p = {"pal": "vice", "events": events, "hook": hook, "step": step, "endFor": end, "outroAt": round(end_at + end, 2),
         "duration": round(end_at + end + FOLLOW, 2), "titleA": "13 years of ", "titleEm": "waiting for GTA 6", "headA": "13 years of waiting for GTA 6"}
    lines = "\n".join(f"• {e['year']}: {e['head']}" for e in events)
    meta = {"title": "Everything that happened while we waited for GTA 6 ⏳",
            "description": f"GTA V came out in September 2013. GTA 6 comes out November 19, 2026. In between:\n{lines}\n#gta6 #gtav #gaming",
            "pinned_comment": "What do you remember from the wait? 👇"}
    topic = f"gta_flip__{today:%Y%m%d}__{st['count']}"
    topic, final = render_comp(topic, "EdFlip", p, meta, dry)
    if final:
        st = load_state()
        st["count"] += 1
        st.setdefault("other", {})["flip"] = n + 1
        st["made"] = (st["made"] + [topic])[-200:]
        STATE.write_text(json.dumps(st, indent=2))
    return topic, final


def make_other(kind, dry=False, today=None):
    from engine.texts import warn
    today = today or datetime.now().date()
    st = load_state()
    comp, sub, props, meta = OTHER[kind](st.get("other", {}).get(kind, 0), today)
    topic = f"gta_{sub}__{today:%Y%m%d}__{st['count']}"
    out = MEDIA_DIR / topic
    out.mkdir(parents=True, exist_ok=True)
    music = pick_music(topic)
    props["music"] = f"music/{music}" if music else None
    final = out / "final.mp4"
    (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
    (out / "render.json").write_text(json.dumps({"music": music}, indent=2))
    (out / "upload.json").write_text(json.dumps({"topic": topic, **meta, "file": str(final)}, indent=2, ensure_ascii=False))
    print(f"      {topic}: {meta['title']} ({props['duration']}s, {comp}, music {music})")
    if dry:
        return topic, None
    gl = "angle" if sys.platform == "darwin" else "swangle"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", comp, str(final), f"--props={out / 'props.json'}",
                    "--codec=h264", "--crf=18", f"--gl={gl}"], cwd=VIDEO_DIR, check=True)
    st = load_state()
    st["count"] += 1
    st.setdefault("other", {})[kind] = st.get("other", {}).get(kind, 0) + 1
    st["made"] = (st["made"] + [topic])[-200:]
    STATE.write_text(json.dumps(st, indent=2))
    return topic, final


# the 6:07 PM original, the only original of the day: these take turns (texts from the future lost its own 10:37 AM slot on Nov 25,
# and left the rotation on Nov 30: 99 to 183 views on TikTok; its turns went to the chat skit, our best original there)
# Dec 7 2026: coins (1 version), flip (2), pawn (4) and higher or lower (7 games, 9 consoles) were posting the same reel again and
# again. They are out until each has a real data bank behind it (never repeat a reel: engine/norepeat.py).
# Dec 9 2026: the money series is out while it gets rebuilt (the previews looked weak); its slot goes to A Vice City Story,
# the strongest format. Dec 9 2026: the money series v2 (4 versions, narrated) is back, once every 6 originals.
# Dec 14 2026: the stock race had the worst watch time (2.5 s) and got the TikTok account flagged: its turn goes to the stories,
# the race keeps one turn in 12 (it never posts to TikTok, engine/upload.py), and it's the last fallback
# Dec 23 2026: the data formats are killed (country race, stock race, money series): GTA 6 entertainment only.
# Dec 24 2026: GTA Evolution (engine/evolution.py, GTA VI vs V vs IV side by side, made ahead on the Mac) takes one of the two
# daily originals; A Vice City Story the other.
ORIGINALS = ["chat", "evo"]


def make_original(kind, dry=False, today=None):
    """One original reel: the Vice City chat, texts from the future, money to scale, coins, or the stocks race.
    Falls through the other originals if one fails, so the slot is never empty."""
    from engine.texts import warn
    order = [kind] + [k for k in ("chat", "evo") if k != kind]   # the fallbacks: our own GTA formats only (the data formats are killed)
    errors = []
    for k in order:
        try:
            if k == "evo":                           # GTA Evolution (Dec 24): VI vs V vs IV, from the Mac-made stock
                from engine import evolution
                topic, final = evolution.make(dry, today)
                if dry:
                    return topic, None
            elif k == "chat":                          # A Vice City Story (Dec 7): a Textify-style text story over gameplay (was the group chat skit)
                from engine import vicestory
                topic, final = vicestory.make(dry, today)
                if dry:
                    return topic, None
            elif k == "texts":
                from engine import texts, topics
                topic, final = texts.make(None, dry, "gaming")
                if not dry:
                    topics.mark_done(topic)
                    if texts.left_count() < texts.LOW_STOCK:
                        warn(f"⚠️ Only {texts.left_count()} texts stories left. Time to add more to data/text_stories.csv.")
            elif k == "scale":                       # the money series (Dec 9 v2): 4 versions taking turns (engine/moneyx.py)
                from engine import moneyx
                topic, final = moneyx.make(dry)
            elif k == "flip":
                topic, final = make_flip(dry, today)
            elif k == "bars":                        # bars v2: a country bar chart race, World Bank data
                from engine import barrace
                topic, final = barrace.make(dry, today)
            elif k in ("coins", "pawn"):
                topic, final = make_other(k, dry, today)
            elif k == "hl":                          # higher or lower v2: consoles and best sellers take turns
                n = load_state().get("other", {})
                topic, final = make_other("bestsellers" if n.get("bestsellers", 0) <= n.get("consoles", 0) else "consoles", dry, today)
            else:                                    # the stocks race v2: 4 brands from one theme, from a moment people know
                from engine import stockrace
                topic, final = stockrace.make(dry, today)
                if dry:
                    return topic, None
            return topic, final
        except Exception as e:
            print(f"      {k} failed ({e}), trying the next original")
            errors.append(f"{k}: {e}")
    warn("⚠️ Every original failed, nothing posted this slot.\n" + "\n".join(errors))
    raise RuntimeError("every original failed: " + "; ".join(errors)[:400])


def next_original(dry=False, today=None):
    """The next original in the rotation (the fallback for any slot that can't post its own format)."""
    st = load_state()
    kind = ORIGINALS[st.get("orig", 0) % len(ORIGINALS)]
    if not dry:
        st["orig"] = st.get("orig", 0) + 1
        STATE.write_text(json.dumps(st, indent=2))
    return make_original(kind, dry, today)


def only_on(topic, platforms):
    """Limits a finished reel to these platforms (read by engine/upload.py)."""
    f = MEDIA_DIR / topic / "upload.json"
    meta = json.loads(f.read_text())
    f.write_text(json.dumps({**meta, "platforms": platforms}, indent=2, ensure_ascii=False))


EVO_DAILY = (date(2026, 12, 27), date(2027, 1, 2))      # Dec 26: GTA Evolution every day this week, on all platforms
SERIES_DAYS = (0, 4)                                     # Dec 30: then the (short) GTA series only Monday and Friday, Evolution the other 5 days; judge it Jan 18


def evo_daily(today=None):
    today = today or datetime.now(ZoneInfo("America/Toronto")).date()
    return EVO_DAILY[0] <= today <= EVO_DAILY[1]


def make_afternoon(dry=False, today=None):
    """The 3:07 PM reel (Dec 25: 2 a day). GTA Evolution, except on SERIES_DAYS (every day in EVO_DAILY): the GTA series those
    other days; each one steps in for the other, then A Vice City Story. On Saturday it skips TikTok, which gets the stream clip instead."""
    from engine import evolution, gtaseries, leonida
    today = today or datetime.now(ZoneInfo("America/Toronto")).date()

    def series():
        for step in (leonida.next_episode, gtaseries.next_episode, gtaseries.next_episode):   # a failed episode: the next one gets a try
            topic, final = step(dry, today)
            if topic:
                return topic, final
        raise RuntimeError("no GTA series episode today")

    evo = ("evolution", lambda: evolution.make(dry, today))
    order = [evo, ("series", series)] if today.weekday() not in SERIES_DAYS or evo_daily(today) else [("series", series), evo]
    for name, go in [*order, ("story", lambda: make_original("chat", dry, today))]:
        try:
            topic, final = go()
            break
        except Exception as e:
            print(f"      {name} failed ({e}), trying the next format")
    else:
        raise RuntimeError("every afternoon format failed")
    if final and today.weekday() == 5 and not evo_daily(today):
        meta = json.loads((MEDIA_DIR / topic / "upload.json").read_text())
        only_on(topic, [p for p in meta.get("platforms") or ["youtube", "facebook", "instagram"] if p != "tiktok"])
    return topic, final


def make_next(dry=False, flat_only=False, today=None, kind=None, clip=None):
    """The next video in the rotation. Anything other than the waited reel falls back to it if it fails."""
    if kind == "vodmine":                      # mine stream recordings for big moments (fills the clip bank, posts nothing)
        from engine import vodmine
        return vodmine.run(dry, today)
    if kind == "spike":                        # a clip blowing up right now (the clock's spike watch): post it or nothing
        from engine import streamclips
        try:
            return streamclips.make_spike(clip, dry, today)
        except Exception as e:
            print(f"      spike skipped: {e}")
            return None, None
    if kind == "afternoon":                    # the 3:07 PM reel (Dec 25)
        return make_afternoon(dry, today)
    if kind == "explain":                      # Dec 25: an old clock still asked for this and a Spotify reel went out. Now it's the same GTA reel.
        return make_afternoon(dry, today)
    if kind in ("texts", "scale", "coins", "data", "chat", "hl", "pawn", "flip", "bars", "evo") or kind is None:
        if kind is None:                             # the 6:07 PM original: the next one in the rotation
            return next_original(dry, today)
        return make_original(kind, dry, today)
    if kind in ("streamclip", "streamreact", "streamvs"):   # streamers' GTA 6 Twitch moments (engine/streamclips.py)
        if evo_daily(today):                       # TikTok already gets GTA Evolution and a story that day: a clip would make 3
            print("      no stream clip this Saturday: GTA Evolution has its spot")
            return None, None
        from engine import streamclips
        from engine.texts import warn
        # Dec 19: the react (2-3 streamers) and GTA 5 vs 6 reels are dropped: every clip slot makes one single clip
        try:
            return streamclips.make(dry, today)
        except Exception as e:                     # nothing usable: a regular GTA wave reel, so the slot is never empty
            print(f"      stream clip failed ({e}), making a Vice City Story for TikTok instead")
            warn(f"ℹ️ No good stream clip this week ({e}), TikTok gets a Vice City Story instead.")
            from engine import vicestory
            vicestory.PARTS_OK = False             # TikTok only: never one half of a 2-part story
            topic, final = make_original("chat", dry, today)
            if final:
                only_on(topic, ["tiktok"])
            return topic, final
    if kind == "gtamath":   # the voiced comedy countdown (3:07 and 9:07 PM slots); a waited reel if it fails
        try:
            from engine import gtamath
            return gtamath.make(dry, today)
        except Exception as e:
            from engine.texts import warn
            print(f"      gtamath failed ({e}), making the next original instead")
            warn(f"⚠️ GTA Math reel failed, posted the next original instead.\n{e}")
            return next_original(dry, today)
    if kind != "waited":
        try:
            return make_other(kind, dry, today)
        except Exception as e:
            from engine.texts import warn
            print(f"      {kind} failed ({e}), making the next original instead")
            warn(f"⚠️ GTA {kind} reel failed, posted the next original instead.\n{e}")
            if not dry:
                st = load_state()
                st["count"] += 1     # move past it next time
                STATE.write_text(json.dumps(st, indent=2))
            return next_original(dry, today)
    return make(dry, flat_only, today)


def make(dry=False, flat_only=False, today=None):
    """The old "while we waited" reel: DELETED (Nov 24 2026). Nothing may post it, not even as a last resort."""
    raise RuntimeError("the old 'while we waited' format is deleted; nothing posted")


def _make_waited_retired(dry=False, flat_only=False, today=None):
    topic, props, meta, fin = build(today)
    out = MEDIA_DIR / topic
    out.mkdir(parents=True, exist_ok=True)
    music = pick_music(topic)
    props["music"] = f"music/{music}" if music else None
    final = out / "final.mp4"
    (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
    (out / "render.json").write_text(json.dumps({"music": music}, indent=2))
    (out / "upload.json").write_text(json.dumps({"topic": topic, **meta, "file": str(final)}, indent=2, ensure_ascii=False))
    print(f"      {topic}: {meta['title']} ({props['duration']}s, music {music})")
    for r in props["rounds"]:
        print(f"          {r['name']:<14} {r['then']:>10} -> {r['now']:<12} {r['stamp']}")
    if dry:
        return topic, None
    render(out, final, flat_only)
    st = load_state()
    st["count"] += 1
    st["finales"] = (st["finales"] + [fin])[-20:]
    st["made"] = (st["made"] + [topic])[-200:]
    STATE.write_text(json.dumps(st, indent=2))
    return topic, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--flat", action="store_true")
    ap.add_argument("--post", action="store_true", help="post right away when done")
    ap.add_argument("--format", choices=["waited", "board", "receipt", "coins", "consoles", "bestsellers", "gtamath", "streamclip", "streamreact", "streamvs", "texts", "scale", "data", "chat", "hl", "pawn", "flip", "bars", "spike", "vodmine", "explain", "evo", "afternoon"], help="force one format")
    ap.add_argument("--clip", help="with --format spike: the Twitch clip id")
    a = ap.parse_args()
    import run
    try:
        if a.post:
            try:                                   # YouTube copies that hit the daily upload cap earlier: retry them first
                from engine import upload
                upload.retry_capped()
            except Exception as e:
                print(f"      YouTube retry skipped: {e}")
            try:                                   # Dec 30: every run refreshes the views (it was only the stream clip slot, now once a week)
                from engine import reelstats
                reelstats.run()
            except Exception as e:
                print(f"      view numbers skipped: {e}")
        topic, final = make_next(a.dry, a.flat, kind=a.format, clip=a.clip)
        if final and a.post:
            run.post(topic, now=True, slot="waited")
        elif final:
            print(f"\nRendered {final}")
    except Exception as e:
        run.telegram(f"❌ GTA waited reel failed: {e}")
        raise
