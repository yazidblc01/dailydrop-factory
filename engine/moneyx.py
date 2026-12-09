"""The money series (Dec 8 2026): one slot, 7 versions that take turns, each with its own bank, never repeated.

    stack     $10,000 (or $100,000) in a stock, stacked in $100 bills on a Miami beach, past a can, a cat... a hotel
    product   you bought the thing (a game, a console, a phone...) at launch; the same money in the maker's stock instead
    famous    famous money (deals, jackpots, market values, the Bitcoin pizza) stacked in $100 bills against the world
    duel      $10,000 in A vs $10,000 in B, the two stacks racing year by year; pick one before it starts
    weight    the stock money in $100 bills (1 g each) on a balance against things that weigh the same
    vault     the stock money turned into 1 kg gold bars, piling up in a vault
    distance  the stock money in $1 bills (15.6 cm each) laid end to end, passing real distances

Never repeat: the key is the version and its subject (stack uses the old money-scale list, so old reels count).
When one version runs dry the slot moves to the next; when all are dry, a Telegram warning.

    python -m engine.moneyx --list        what each bank has left (needs internet)
    python -m engine.moneyx --stills      one still set per version on real data, nothing saved, nothing posted
    python -m engine.moneyx --dry         pick the next one and print it
    python -m engine.moneyx [kind]        render one (kind optional), media/mx__.../final.mp4
"""
import argparse
import json
import math
import subprocess
import sys
from datetime import date, timedelta

from config import DATA_DIR, MEDIA_DIR
from engine.render import VIDEO_DIR

KINDS = ["stack", "product", "famous", "duel", "weight", "vault", "distance"]
HERO_KINDS = ("stack", "weight", "vault", "distance")       # the versions built on the stock heroes
STATE = DATA_DIR / "moneyx.json"
HOOK, GROW, HOLD, OUTRO = 2.6, 7.4, 3.6, 1.6
BILL_MM, BILL_G, ONE_CM = 0.109, 1.0, 15.6        # a $100 bill: 0.109 mm thick, 1 gram; a $1 bill: 15.6 cm long
OZ_PER_KG = 32.1507

# ---------- the banks ----------
# product: (key, the thing, US launch price, launch date, ticker, the company, icon). Launch prices are the US list prices.
PRODUCTS = [
    ("gta5", "GTA V", 59.99, "2013-09-17", "TTWO", "Take-Two", "🎮"),
    ("rdr2", "Red Dead Redemption 2", 59.99, "2018-10-26", "TTWO", "Take-Two", "🤠"),
    ("ps4", "a PlayStation 4", 399, "2013-11-15", "SONY", "Sony", "🎮"),
    ("ps5", "a PlayStation 5", 499, "2020-11-12", "SONY", "Sony", "🎮"),
    ("xboxone", "an Xbox One", 499, "2013-11-22", "MSFT", "Microsoft", "🎮"),
    ("xboxsx", "an Xbox Series X", 499, "2020-11-10", "MSFT", "Microsoft", "🎮"),
    ("switch", "a Nintendo Switch", 299.99, "2017-03-03", "NTDOY", "Nintendo", "🕹️"),
    ("wiiu", "a Wii U", 299.99, "2012-11-18", "NTDOY", "Nintendo", "🕹️"),
    ("3ds", "a Nintendo 3DS", 249.99, "2011-03-27", "NTDOY", "Nintendo", "🕹️"),
    ("gtx1080", "a GTX 1080 graphics card", 599, "2016-05-27", "NVDA", "NVIDIA", "🖥️"),
    ("rtx3080", "an RTX 3080 graphics card", 699, "2020-09-17", "NVDA", "NVIDIA", "🖥️"),
    ("quest2", "a Quest 2 headset", 299, "2020-10-13", "META", "Meta", "🥽"),
    ("iphone4", "an iPhone 4", 199, "2010-06-24", "AAPL", "Apple", "📱"),
    ("iphonex", "an iPhone X", 999, "2017-11-03", "AAPL", "Apple", "📱"),
    ("ipad", "the first iPad", 499, "2010-04-03", "AAPL", "Apple", "📲"),
    ("watch", "the first Apple Watch", 349, "2015-04-24", "AAPL", "Apple", "⌚"),
    ("airpods", "the first AirPods", 159, "2016-12-13", "AAPL", "Apple", "🎧"),
    ("pixel", "the first Google Pixel", 649, "2016-10-20", "GOOGL", "Google", "📱"),
    ("model3", "a Tesla Model 3", 35000, "2017-07-28", "TSLA", "Tesla", "🚗"),
    ("prime", "a year of Amazon Prime", 99, "2014-03-13", "AMZN", "Amazon", "📦"),
    ("minecraft", "Minecraft", 26.95, "2014-09-15", "MSFT", "Microsoft", "⛏️"),
]
# famous: (key, the first headline line, amount in US$, what it is (for the card), source). Live ones are added in famous_bank().
FAMOUS = [
    ("twitter", "TWITTER WAS BOUGHT FOR $44B", 44e9, "Twitter's price, 2022", "SEC filings"),
    ("activision", "ACTIVISION COST MICROSOFT $68.7B", 68.7e9, "Activision Blizzard, 2023", "Microsoft"),
    ("zynga", "TAKE-TWO BOUGHT ZYNGA FOR $12.7B", 12.7e9, "Zynga, 2022", "Take-Two"),
    ("mojang", "MICROSOFT PAID $2.5B FOR MINECRAFT", 2.5e9, "Mojang, 2014", "Microsoft"),
    ("whatsapp", "FACEBOOK PAID $19B FOR WHATSAPP", 19e9, "WhatsApp, 2014", "Facebook"),
    ("instagram", "INSTAGRAM SOLD FOR $1B", 1e9, "Instagram, 2012", "Facebook"),
    ("youtube", "GOOGLE PAID $1.65B FOR YOUTUBE", 1.65e9, "YouTube, 2006", "Google"),
    ("marvel", "DISNEY BOUGHT MARVEL FOR $4B", 4e9, "Marvel, 2009", "Disney"),
    ("lucasfilm", "DISNEY PAID $4.05B FOR STAR WARS", 4.05e9, "Lucasfilm, 2012", "Disney"),
    ("wholefoods", "AMAZON BOUGHT WHOLE FOODS FOR $13.7B", 13.7e9, "Whole Foods, 2017", "Amazon"),
    ("powerball", "THE BIGGEST JACKPOT EVER: $2.04B", 2.04e9, "Powerball, Nov 2022", "Powerball"),
    ("megamillions", "A $1.537B MEGA MILLIONS JACKPOT", 1.537e9, "Mega Millions, Oct 2018", "Mega Millions"),
    ("salvator", "A PAINTING SOLD FOR $450M", 450.3e6, "Salvator Mundi, 2017", "Christie's"),
    ("burj", "THE BURJ KHALIFA COST $1.5B", 1.5e9, "Burj Khalifa's cost", "Emaar"),
]
LIVE_CAPS = [("cap_nvda", "NVDA", "NVIDIA"), ("cap_aapl", "AAPL", "Apple"), ("cap_msft", "MSFT", "Microsoft"),
             ("cap_amzn", "AMZN", "Amazon"), ("cap_googl", "GOOGL", "Google"), ("cap_tsla", "TSLA", "Tesla"),
             ("cap_ttwo", "TTWO", "Take-Two"), ("cap_meta", "META", "Meta")]
# duel: (key, ticker A, label A, ticker B, label B, start year)
DUELS = [
    ("btc_gold", "BTC-USD", "Bitcoin", "GC=F", "Gold", 2015), ("aapl_msft", "AAPL", "Apple", "MSFT", "Microsoft", 2015),
    ("nvda_amd", "NVDA", "NVIDIA", "AMD", "AMD", 2016), ("tsla_f", "TSLA", "Tesla", "F", "Ford", 2015),
    ("nflx_dis", "NFLX", "Netflix", "DIS", "Disney", 2012), ("amzn_wmt", "AMZN", "Amazon", "WMT", "Walmart", 2012),
    ("ko_pep", "KO", "Coca-Cola", "PEP", "Pepsi", 2010), ("nke_adidas", "NKE", "Nike", "ADDYY", "Adidas", 2012),
    ("mcd_sbux", "MCD", "McDonald's", "SBUX", "Starbucks", 2012), ("eth_btc", "ETH-USD", "Ethereum", "BTC-USD", "Bitcoin", 2018),
    ("googl_meta", "GOOGL", "Google", "META", "Meta", 2013), ("cost_tgt", "COST", "Costco", "TGT", "Target", 2012),
    ("v_ma", "V", "Visa", "MA", "Mastercard", 2012), ("sony_ntdoy", "SONY", "Sony", "NTDOY", "Nintendo", 2015),
    ("ttwo_ea", "TTWO", "Take-Two", "EA", "EA", 2013), ("spy_qqq", "SPY", "S&P 500", "QQQ", "Nasdaq 100", 2010),
    ("lly_nvo", "LLY", "Eli Lilly", "NVO", "Novo Nordisk", 2015), ("jpm_gs", "JPM", "JPMorgan", "GS", "Goldman Sachs", 2012),
    ("hd_low", "HD", "Home Depot", "LOW", "Lowe's", 2012), ("xom_cvx", "XOM", "Exxon", "CVX", "Chevron", 2012),
    ("dal_ual", "DAL", "Delta", "UAL", "United", 2015), ("gld_slv", "GC=F", "Gold", "SI=F", "Silver", 2010),
    ("brk_spy", "BRK-B", "Berkshire", "SPY", "S&P 500", 2010), ("msft_googl", "MSFT", "Microsoft", "GOOGL", "Google", 2018),
]
# what the stacks, weights and distances get measured against
BEACH = [("can", "a soda can", 12.2, "🥫"), ("cat", "a cat", 30, "🐈"), ("dog", "a dog", 60, "🐕"), ("person", "a person", 178, "🧍"),
         ("umbrella", "a beach umbrella", 250, "⛱️"), ("palm", "a palm tree", 1200, "🌴"), ("hotel", "a beach hotel", 3000, "🏨"),
         ("ship", "a cruise ship", 7000, "🛳️")]
WORLD = [("person", "a person", 178, "🧍"), ("giraffe", "a giraffe", 550, "🦒"), ("liberty", "the Statue of Liberty", 9300, "🗽"),
         ("tokyo", "Tokyo Tower", 33300, "🗼"), ("burj", "the Burj Khalifa", 82800, "🏙️"), ("everest", "Mount Everest", 884900, "🏔️"),
         ("iss", "the space station", 4.0e7, "🛰️"), ("moon", "the Moon", 3.844e10, "🌕")]
WEIGHTS = [("cat", "a cat", 4.5, "🐈"), ("dog", "a dog", 12, "🐕"), ("person", "a person", 70, "🧍"), ("motorbike", "a motorbike", 200, "🏍️"),
           ("piano", "a grand piano", 450, "🎹"), ("cow", "a cow", 700, "🐄"), ("car", "a car", 1500, "🚗"), ("elephant", "an elephant", 6000, "🐘"),
           ("bus", "a school bus", 11000, "🚌"), ("whale", "a blue whale", 150000, "🐋")]
ROUTE = [("field", "a football field", 0.11, "🏈"), ("park", "Central Park", 4, "🌳"), ("marathon", "a marathon", 42.2, "🏃"),
         ("niagara", "Toronto to Niagara Falls", 130, "🌊"), ("montreal", "Toronto to Montreal", 540, "🍁"),
         ("coast", "New York to LA", 3940, "🇺🇸"), ("earth", "around the Earth", 40075, "🌍"), ("moon", "to the Moon", 384400, "🌕")]


def money(v):
    if v >= 1e12:
        return f"${v / 1e12:.1f}T"
    if v >= 1e9:
        return f"${v / 1e9:.1f}B"
    if v >= 1e6:
        return f"${v / 1e6:.1f}M"
    return f"${v:,.0f}"


def nice(v):
    """$10,000, $100,000 and launch prices written out in full."""
    return f"${v:,.2f}".replace(".00", "") if v < 100 else f"${v:,.0f}"


def length(cm):
    return f"{cm / 100000:,.0f} km" if cm >= 1e6 else f"{cm / 100000:.1f} km" if cm >= 1e5 else f"{cm / 100:.1f} m" if cm >= 100 else f"{cm:.0f} cm"


def mass(kg):
    return f"{kg / 1000:,.1f} tonnes" if kg >= 1000 else f"{kg:,.1f} kg"


def km(x):
    return f"{x:,.0f} km" if x >= 10 else f"{x:.1f} km"


def series(ticker, start):
    """[(date, adjusted close)] from the first trading day on or after start."""
    import yfinance as yf
    px = yf.download(ticker, start=start, auto_adjust=True, progress=False)["Close"]
    if hasattr(px, "columns"):
        px = px[px.columns[0]]
    px = px.dropna()
    px = px[px > 0]
    if px.empty or (px.index[0].date() - date.fromisoformat(start)).days > 10:
        raise ValueError(f"{ticker} has no price near {start}")
    return [(d.date(), float(v)) for d, v in px.items()]


def gold_kg():
    s = series("GC=F", (date.today() - timedelta(days=20)).isoformat())
    return s[-1][1] * OZ_PER_KG


# ---------- the state ----------
def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"turn": 0}


def nkey(kind):
    return "moneyscale" if kind == "stack" else f"money_{kind}"


def seen(kind, key):
    from engine import norepeat
    return norepeat.seen(nkey(kind), key)


# ---------- building one reel of each kind: (key, props, meta) ----------
def base(kind, pill, head, ask, verdict, source, extra):
    dur = HOOK + GROW + HOLD
    p = {"kind": kind, "pill": pill, "head": head, "ask": ask, "verdict": verdict, "source": source,
         "hook": HOOK, "grow": GROW, "outroAt": round(dur, 2), "duration": round(dur + OUTRO, 2), "music": None,
         "headA": " ".join(head).capitalize(), "pal": "vice"}          # headA/pal: for the cover (engine/cover.py)
    p.update(extra)
    return p


def heroes():
    """Stock heroes from the money-scale bank, gaming companies first: (ticker, props of moneyscale)."""
    from engine import moneyscale, recipes
    order = moneyscale.GAMING_GROUPS + [g for g in recipes.INVEST_GROUPS if g not in moneyscale.GAMING_GROUPS]
    for g, y in moneyscale.candidates(order):
        try:
            got = moneyscale.build(g, y)
        except Exception:                 # a group without enough data that year (apps in 2010...): nothing to say
            continue
        for topic, props, _ in got:
            yield topic.split("__")[1], props


def from_hero(kind, tk, hp):
    """A stock hero turned into a stack, weight, vault or distance reel."""
    label, v, s, y0, y1 = hp["hero"]["label"], hp["hero"]["value"], hp["start"], hp["years"][0], hp["years"][1]
    pill_amt = f"{nice(s)} IN {label.upper()} IN {y0}"
    src = f"Source: Yahoo Finance, adjusted close, {y0} to {y1}. Not financial advice."
    if kind == "stack":
        cm = v / 100 * BILL_MM / 10
        top = max((t for t in BEACH if t[2] < cm), key=lambda t: t[2], default=BEACH[0])
        return base(kind, f"💵 MONEY TO SCALE · {label.upper()} {y0}", [pill_amt, "HOW TALL IS IT NOW?"], "Stacked in $100 bills, how tall now? 👇",
                    f"Taller than {top[1]}", src + " A $100 bill is 0.109 mm thick.",
                    {"scene": "beach", "things": BEACH, "from": s / 100 * BILL_MM / 10, "to": cm, "start": s, "value": v,
                     "label": f"{money(v)} IN $100 BILLS", "loser": hp["loser"]})
    if kind == "weight":
        kg = v / 100 * BILL_G / 1000
        near = min(WEIGHTS, key=lambda t: abs(math.log(kg / t[2])))         # the closest weight, as on screen
        below = max((t for t in WEIGHTS if t[2] <= kg), key=lambda t: t[2], default=WEIGHTS[0])
        verdict = f"As heavy as {near[1]}" if 0.8 <= kg / near[2] <= 1.25 else f"Heavier than {below[1]}"
        return base(kind, f"⚖️ HOW HEAVY · {label.upper()} {y0}", [pill_amt, "HOW HEAVY IS IT NOW?"], "In $100 bills, how heavy now? 👇",
                    verdict, src + " A $100 bill weighs about 1 gram.",
                    {"things": WEIGHTS, "from": s / 100 * BILL_G / 1000, "to": kg, "start": s, "value": v, "label": f"{int(v / 100):,} $100 BILLS"})
    if kind == "distance":
        d = v * ONE_CM / 100000
        top = max((t for t in ROUTE if t[2] <= d), key=lambda t: t[2], default=ROUTE[0])
        return base(kind, f"📏 END TO END · {label.upper()} {y0}", [pill_amt, "IN $1 BILLS, END TO END"], "In $1 bills laid end to end, how far? 👇",
                    f"Further than {top[1]}", src + " A $1 bill is 15.6 cm long.",
                    {"things": ROUTE, "from": s * ONE_CM / 100000, "to": d, "start": s, "value": v, "label": f"{v:,.0f} $1 BILLS"})
    if kind == "vault":
        g = gold_kg()
        bars = v / g
        return base(kind, f"🥇 IN GOLD BARS · {label.upper()} {y0}", [pill_amt, "HOW MUCH GOLD IS THAT NOW?"], "How many gold bars now? 👇",
                    f"From {nice(s)} to {bars:,.0f} gold bars" if bars >= 2 else f"From {nice(s)} to {bars:.1f} gold bars",
                    src + f" Gold: {money(g)} per kg, today.",
                    {"from": s / g, "to": bars, "start": s, "value": v, "label": f"OF 1 KG GOLD · {money(v)}"})
    raise ValueError(kind)


def build_next(kind):
    """The next unused reel of this kind, or None when its bank is dry."""
    if kind in HERO_KINDS:
        # spread the companies: first a hero none of the 4 stock versions has used yet, so the same company never comes back
        # in the next slot as a weight, then a vault...; only when those run out, any hero this version hasn't used
        got, done = [], set()
        for tk, hp in heroes():
            if tk not in done and not seen(kind, tk):
                done.add(tk)
                got.append((tk, hp))
        fresh = [g for g in got if not any(seen(k, g[0]) for k in HERO_KINDS)]
        if not got:
            return None
        tk, hp = (fresh or got)[0]
        return tk, from_hero(kind, tk, hp), meta_of(kind, hp)
    if kind == "product":
        for key, thing, price, day, tk, co, icon in PRODUCTS:
            if seen(kind, key):
                continue
            try:
                s = series(tk, day)
            except Exception as e:
                print(f"      skipped {key}: {str(e)[:60]}")
                continue
            v = price * s[-1][1] / s[0][1]
            mult = v / price
            if mult < 1.5:
                continue                                         # no story when the stock barely moved
            y0 = int(day[:4])
            short = thing.replace("a ", "", 1).replace("an ", "", 1).replace("the ", "", 1)
            props = base(kind, f"{icon} PRODUCT VS STOCK · {y0}", [f"YOU BOUGHT {short.upper()} FOR {nice(price)}", "WHAT IF YOU BOUGHT THE STOCK?"],
                         f"The same {nice(price)} in {co} stock? 👇", f"{mult:.0f}x the price of {short}" if mult >= 10 else f"{mult:.1f}x the price of {short}",
                         f"Source: Yahoo Finance, {tk} adjusted close, {day} to {s[-1][0]:%b %Y}. US launch price. Not financial advice.",
                         {"product": {"name": short, "price": price, "year": y0, "icon": icon, "company": co}, "value": v, "mult": mult})
            return key, props, {"title": f"You bought {thing} for {nice(price)} in {y0}. The stock instead? 💵",
                                "description": f"{thing} cost {nice(price)} at launch ({day}). The same money in {co} stock is worth {money(v)} today.\n"
                                               f"Source: Yahoo Finance, {tk} adjusted close. Not financial advice.",
                                "pinned_comment": f"What did you buy at launch that you wish was stock instead? 👇"}
        return None
    if kind == "famous":
        for key, line, amt, what, src in famous_bank():
            if seen(kind, key):
                continue
            cm = amt / 100 * BILL_MM / 10
            top = max((t for t in WORLD if t[2] < cm), key=lambda t: t[2], default=WORLD[0])
            props = base(kind, "🏆 FAMOUS MONEY", [line, "IN $100 BILLS, HOW TALL?"], "Stacked in $100 bills, how tall? 👇", f"Taller than {top[1]}",
                         f"Source: {src}. A $100 bill is 0.109 mm thick.",
                         {"scene": "world", "things": WORLD, "from": 1.0, "to": cm, "start": 0, "value": amt, "label": what.upper()})
            return key, props, {"title": f"{what}: {money(amt)}, stacked in $100 bills 💵",
                                "description": f"{what}: {money(amt)}. Stacked in $100 bills, that is {length(cm)} tall.\nSource: {src}.",
                                "pinned_comment": "What should we stack next? 👇"}
        return None
    if kind == "duel":
        for key, ta, la, tb, lb, y0 in DUELS:
            if seen(kind, key):
                continue
            try:
                a, b = series(ta, f"{y0}-01-01"), series(tb, f"{y0}-01-01")
            except Exception as e:
                print(f"      skipped {key}: {str(e)[:60]}")
                continue
            sa, sb = monthly(a, b), monthly(b, a)
            va, vb = 10000 * a[-1][1] / a[0][1], 10000 * b[-1][1] / b[0][1]
            w, l = (la, lb) if va >= vb else (lb, la)
            props = base(kind, f"⚔️ HEAD TO HEAD · {y0} → NOW", [f"$10,000 IN {la.upper()}", f"VS $10,000 IN {lb.upper()}"], "Pick one before it starts 👇",
                         f"{w} wins: {money(max(va, vb))} vs {money(min(va, vb))}",
                         f"Source: Yahoo Finance, adjusted close, {y0} to {a[-1][0]:%b %Y}. Not financial advice.",
                         {"a": {"label": la, "v": sa}, "b": {"label": lb, "v": sb}, "years": [y0, a[-1][0].year], "start": 10000})
            return key, props, {"title": f"$10,000 in {la} vs $10,000 in {lb}, {y0} to now ⚔️",
                                "description": f"$10,000 in {la} in {y0} is worth {money(va)} today. In {lb}: {money(vb)}.\n"
                                               f"Source: Yahoo Finance, adjusted close. Not financial advice.",
                                "pinned_comment": "Which one did you pick? 👇"}
        return None
    raise ValueError(kind)


def monthly(s, other):
    """$10,000 in s, month by month, on the months both series have (Bitcoin trades on weekends, gold doesn't)."""
    last = lambda x: {(d.year, d.month): v for d, v in x}
    ms, mo = last(s), last(other)
    months = sorted(set(ms) & set(mo))
    return [10000.0] + [round(10000 * ms[k] / s[0][1], 2) for k in months] + [round(10000 * s[-1][1] / s[0][1], 2)]


def famous_bank():
    """The fixed famous numbers plus live ones (market values today, the 2010 Bitcoin pizza at today's price)."""
    out = list(FAMOUS)
    try:
        import yfinance as yf
        for key, tk, name in LIVE_CAPS:
            cap = float(yf.Ticker(tk).fast_info["market_cap"])
            out.append((f"{key}_{date.today():%Y}", f"{name.upper()} IS WORTH {money(cap)}", cap, f"{name}'s market value today", "Yahoo Finance, today"))
        btc = series("BTC-USD", (date.today() - timedelta(days=10)).isoformat())[-1][1]
        out.append((f"pizza_{date.today():%Y}", "2 PIZZAS FOR 10,000 BITCOIN", 10000 * btc, "the 2010 Bitcoin pizza, today", "Yahoo Finance, today"))
    except Exception as e:
        print(f"      live numbers skipped: {str(e)[:60]}")
    return out


def meta_of(kind, hp):
    label, v, s, y0 = hp["hero"]["label"], hp["hero"]["value"], hp["start"], hp["years"][0]
    what = {"stack": "stacked in $100 bills", "weight": "weighed in $100 bills", "vault": "in 1 kg gold bars", "distance": "in $1 bills, end to end"}[kind]
    return {"title": f"{nice(s)} in {label} in {y0}, {what} 💵",
            "description": f"{nice(s)} put into {label} in {y0} is worth {money(v)} today (adjusted close). Not financial advice.",
            "pinned_comment": f"What would you have put {nice(s)} into in {y0}? 👇"}


# ---------- pick and make ----------
def pick(kind=None):
    st = load_state()
    order = [kind] if kind else [KINDS[(st["turn"] + i) % len(KINDS)] for i in range(len(KINDS))]
    for i, k in enumerate(order):
        try:
            got = build_next(k)
        except Exception as e:
            print(f"      {k}: {str(e)[:80]}")
            got = None
        if got:
            return k, got, i
        print(f"      {k}: bank dry")
    from engine import norepeat
    norepeat.exhausted("money series", "subject in any of its 7 versions")


def render(props, out, still_frames=None, extra=()):
    from engine import music
    if props.get("music") is None and not still_frames:
        m = music.pick("invest", props["head"][0])
        props["music"] = f"music/{m}" if m else None
    f = out / "props.json"
    f.write_text(json.dumps(props, indent=2, ensure_ascii=False))
    if still_frames:
        for name, t in still_frames.items():
            subprocess.run(["npx", "remotion", "still", "src/index.ts", "EdMoney", str(out / f"{name}.png"), f"--props={f}",
                            f"--frame={int(t * 30)}", "--log=error", *extra], cwd=VIDEO_DIR, check=True)
        return None
    final = out / "final.mp4"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdMoney", str(final), f"--props={f}", "--codec=h264", "--crf=18"],
                   cwd=VIDEO_DIR, check=True)
    return final


def make(dry=False, kind=None):
    """One reel of the money series. Returns (topic, final)."""
    k, (key, props, meta), skipped = pick(kind)
    topic = f"mx__{k}__{key}__{date.today():%Y%m%d}"
    print(f"      money series: {k} / {key}: {' '.join(props['head'])}")
    if dry:
        return topic, None
    out = MEDIA_DIR / topic
    subprocess.run(["rm", "-rf", str(out)])
    out.mkdir(parents=True)
    final = render(props, out)
    (out / "upload.json").write_text(json.dumps({"topic": topic, **meta, "file": str(final)}, indent=2, ensure_ascii=False))
    from engine import norepeat
    norepeat.mark(nkey(k), key)
    st = load_state()
    if not kind:
        st["turn"] += skipped + 1          # only grows (the state saver keeps the larger number when runs overlap)
    STATE.write_text(json.dumps(st, indent=2))
    return topic, final


def stills(extra):
    """One set of stills per version on real data (the next unused subject), saving nothing."""
    out = MEDIA_DIR / "moneystills"
    subprocess.run(["rm", "-rf", str(out)])
    out.mkdir(parents=True)
    for k in KINDS:
        got = build_next(k)
        if not got:
            print(f"      {k}: bank dry")
            continue
        key, props, _ = got
        d = out / k
        d.mkdir()
        e = HOOK + GROW
        render(props, d, {f"{k}_1": HOOK - 0.6, f"{k}_2": HOOK + GROW * 0.55, f"{k}_3": e + 1.6}, extra)
        print(f"      {k}: {key}  ({' / '.join(props['head'])})")
    if sys.platform == "darwin":
        subprocess.run(["open", str(out)])


def bank_list():
    for k in KINDS:
        n, first = 0, None
        if k in ("stack", "weight", "vault", "distance"):
            seen_tk = set()
            for tk, _ in heroes():
                if tk not in seen_tk:
                    seen_tk.add(tk)
                    n += not seen(k, tk)
        elif k == "product":
            n = sum(not seen(k, p[0]) for p in PRODUCTS)
        elif k == "famous":
            n = sum(not seen(k, f[0]) for f in famous_bank())
        elif k == "duel":
            n = sum(not seen(k, d[0]) for d in DUELS)
        print(f"  {k:<9} {n} left")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", nargs="?", choices=KINDS)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--stills", action="store_true")
    a, extra = ap.parse_known_args()
    if a.list:
        bank_list()
    elif a.stills:
        stills(extra)
    else:
        print(make(a.dry, a.kind))
