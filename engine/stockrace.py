"""Stocks race v3: "$1,000 in car stocks since 2013: who won?". 4 brands from one theme race as running bars, 10 to 15 years.

The reel (video/src/ed/Race.tsx):
  0 s          Dec 15: straight into the race, no countdown (the headline asks the question; the 3 2 1 lost viewers)
  the race     4 running bars from the start year to today: the leader on top with a crown, overtakes slide, live $ and %, the year top right
  the ending   a podium with the final amounts, then "Did you guess right?" and the logo outro
Real prices: Yahoo Finance adjusted close (dividends reinvested). A narrator tells the race (engine/racevoice.py, Dec 9 2026).

    python -m engine.stockrace --dry      the race it would make, nothing rendered
    python -m engine.stockrace            renders media/race__<theme>__<start year>/final.mp4 (not posted)
"""
import argparse
import json
import random
import subprocess
from datetime import date, timedelta

from config import DATA_DIR, MEDIA_DIR
from engine.render import VIDEO_DIR

STATE = DATA_DIR / "stockrace.json"
POINTS = 160                    # points per line, spread evenly over the years
# theme: (what to call them, [(ticker, name, tile color, tile text color, logo domain)])
LABELS = {"fastfood": "🍔 FAST FOOD", "drinks": "🥤 DRINKS", "sneakers": "👟 SNEAKERS", "cars": "🏎️ CARS", "phones": "📱 PHONES", "shopping": "🛒 SHOPPING",
          "chips": "💾 CHIPS", "airlines": "✈️ AIRLINES", "banks": "🏦 BANKS", "tech": "💻 BIG TECH",
          "media": "📺 STREAMING & TV", "luxury": "👜 LUXURY", "beer": "🍺 BEER & DRINKS", "snacks": "🍫 SNACKS", "pizza": "🍕 PIZZA",
          "travel": "🧳 TRAVEL", "hotels": "🏨 HOTELS", "toys": "🧸 TOYS", "beauty": "💄 BEAUTY", "oil": "🛢️ OIL", "defense": "🛡️ DEFENSE",
          "solar": "☀️ CLEAN ENERGY", "payments": "💳 PAYMENTS", "stores": "🏬 STORES", "software": "☁️ SOFTWARE", "shipping": "📦 DELIVERY",
          "carriers": "📶 PHONE CARRIERS", "pharma": "💊 MEDICINE", "burgers": "🍔 BURGERS & CHICKEN",
          "ecommerce": "📦 ONLINE SHOPPING", "medtech": "🩺 MEDICAL DEVICES", "autoparts": "🔧 AUTO PARTS", "insurance": "🚗 CAR INSURANCE",
          "fashion": "👕 MALL FASHION"}
# no gaming here on purpose: this format is about everyday brands, not GTA (Nov 25 2026)
THEMES = {
    "fastfood": ("fast food stocks", [("MCD", "McDonald's", "#DA291C", "#FFC72C", "mcdonalds.com"), ("CMG", "Chipotle", "#A81612", "#FFFFFF", "chipotle.com"),
                                       ("YUMC", "KFC China", "#E4002B", "#FFFFFF", "yumchina.com"), ("SBUX", "Starbucks", "#00704A", "#FFFFFF", "starbucks.com")]),
    "drinks": ("drink stocks", [("KO", "Coca-Cola", "#F40009", "#FFFFFF", "coca-cola.com"), ("PEP", "Pepsi", "#004B93", "#FFFFFF", "pepsi.com"),
                                ("MNST", "Monster", "#95D600", "#000000", "monsterenergy.com"), ("KDP", "Dr Pepper", "#7A1F2B", "#FFFFFF", "keurigdrpepper.com")]),
    "sneakers": ("sneaker stocks", [("NKE", "Nike", "#F15A22", "#FFFFFF", "nike.com"), ("ADDYY", "Adidas", "#0A0A0A", "#FFFFFF", "adidas.com"),
                                    ("DECK", "HOKA", "#2E5BFF", "#FFFFFF", "hoka.com"), ("LULU", "Lululemon", "#D22030", "#FFFFFF", "lululemon.com")]),
    "cars": ("car stocks", [("TSLA", "Tesla", "#CC0000", "#FFFFFF", "tesla.com"), ("TM", "Toyota", "#FFFFFF", "#EB0A1E", "toyota.com"),
                            ("F", "Ford", "#003478", "#FFFFFF", "ford.com"), ("GM", "GM", "#0170CE", "#FFFFFF", "gm.com")]),
    "phones": ("phone makers", [("AAPL", "Apple", "#C9CDD2", "#000000", "apple.com"), ("005930.KS", "Samsung", "#1428A0", "#FFFFFF", "samsung.com"),
                                ("NOK", "Nokia", "#00A3E0", "#FFFFFF", "nokia.com"), ("BB", "BlackBerry", "#000000", "#FFFFFF", "blackberry.com")]),
    "shopping": ("shopping stocks", [("AMZN", "Amazon", "#FF9900", "#000000", "amazon.com"), ("COST", "Costco", "#E31837", "#FFFFFF", "costco.com"),
                                     ("WMT", "Walmart", "#0071CE", "#FFC220", "walmart.com"), ("M", "Macy's", "#E21A2C", "#FFFFFF", "macys.com")]),
    "chips": ("chip stocks", [("NVDA", "Nvidia", "#76B900", "#000000", "nvidia.com"), ("AMD", "AMD", "#000000", "#FFFFFF", "amd.com"),
                              ("INTC", "Intel", "#0071C5", "#FFFFFF", "intel.com"), ("QCOM", "Qualcomm", "#3253DC", "#FFFFFF", "qualcomm.com")]),
    "airlines": ("airline stocks", [("DAL", "Delta", "#003366", "#FFFFFF", "delta.com"), ("AAL", "American", "#0078D2", "#FFFFFF", "aa.com"),
                                    ("LUV", "Southwest", "#304CB2", "#FFBF27", "southwest.com"), ("UAL", "United", "#002244", "#FFFFFF", "united.com")]),
    "banks": ("bank stocks", [("JPM", "JPMorgan", "#5C4033", "#FFFFFF", "jpmorganchase.com"), ("GS", "Goldman", "#7399C6", "#FFFFFF", "goldmansachs.com"),
                              ("WFC", "Wells Fargo", "#D71E28", "#FFCD41", "wellsfargo.com"), ("C", "Citi", "#003B70", "#FFFFFF", "citi.com")]),
    "tech": ("big tech stocks", [("MSFT", "Microsoft", "#00A4EF", "#FFFFFF", "microsoft.com"), ("GOOGL", "Google", "#FFFFFF", "#4285F4", "google.com"),
                                 ("META", "Meta", "#0866FF", "#FFFFFF", "meta.com"), ("IBM", "IBM", "#1F70C1", "#FFFFFF", "ibm.com")]),
    # Dec 7 2026: the bank grows from 10 to 30 themes (never repeat a reel: each theme is posted once, engine/norepeat.py)
    "media": ("streaming & TV stocks", [("NFLX", "Netflix", "#E50914", "#FFFFFF", "netflix.com"), ("DIS", "Disney", "#113CCF", "#FFFFFF", "disney.com"),
                                        ("CMCSA", "Comcast", "#6A2C91", "#FFFFFF", "comcast.com"), ("SIRI", "SiriusXM", "#0000EB", "#FFFFFF", "siriusxm.com")]),
    "luxury": ("luxury stocks", [("LVMUY", "LVMH", "#3B2A1A", "#E8D7B0", "lvmh.com"), ("HESAY", "Hermès", "#F37021", "#FFFFFF", "hermes.com"),
                                 ("TPR", "Coach", "#1B1B1B", "#FFFFFF", "tapestry.com"), ("CPRI", "Michael Kors", "#000000", "#C9A86A", "capriholdings.com")]),
    "beer": ("beer & drink stocks", [("BUD", "Budweiser", "#C8102E", "#FFFFFF", "ab-inbev.com"), ("TAP", "Coors", "#1C3F94", "#FFFFFF", "molsoncoors.com"),
                                     ("STZ", "Corona", "#0B2A5B", "#FFD200", "cbrands.com"), ("DEO", "Guinness", "#000000", "#D4AF37", "diageo.com")]),
    "pizza": ("pizza stocks", [("DPZ", "Domino's", "#006491", "#FFFFFF", "dominos.com"), ("PZZA", "Papa John's", "#00843D", "#FFFFFF", "papajohns.com"),
                               ("YUM", "Pizza Hut", "#EE3124", "#FFFFFF", "yum.com"), ("WING", "Wingstop", "#00553E", "#FFFFFF", "wingstop.com")]),
    "travel": ("travel stocks", [("BKNG", "Booking", "#003580", "#FFFFFF", "booking.com"), ("EXPE", "Expedia", "#FFC72C", "#00355F", "expedia.com"),
                                 ("CCL", "Carnival", "#0A3D91", "#E31837", "carnival.com"), ("RCL", "Royal Caribbean", "#0A2D6E", "#FFFFFF", "royalcaribbean.com")]),
    "toys": ("toy stocks", [("MAT", "Mattel", "#E4002B", "#FFFFFF", "mattel.com"), ("HAS", "Hasbro", "#0072CE", "#FFFFFF", "hasbro.com"),
                            ("JAKK", "JAKKS", "#F7A800", "#000000", "jakks.com"), ("BBW", "Build-A-Bear", "#E2007A", "#FFFFFF", "buildabear.com")]),
    "beauty": ("beauty stocks", [("EL", "Estée Lauder", "#0B1F3A", "#FFFFFF", "elcompanies.com"), ("ULTA", "Ulta", "#F26B21", "#FFFFFF", "ulta.com"),
                                 ("COTY", "Coty", "#000000", "#FFFFFF", "coty.com"), ("LRLCY", "L'Oréal", "#000000", "#FFFFFF", "loreal.com")]),
    "solar": ("clean energy stocks", [("FSLR", "First Solar", "#E4002B", "#FFFFFF", "firstsolar.com"), ("ENPH", "Enphase", "#F37321", "#FFFFFF", "enphase.com"),
                                      ("NEE", "NextEra", "#00A3E0", "#FFFFFF", "nexteraenergy.com"), ("PLUG", "Plug Power", "#5BBF21", "#FFFFFF", "plugpower.com")]),
    "payments": ("payment stocks", [("V", "Visa", "#1A1F71", "#F7B600", "visa.com"), ("MA", "Mastercard", "#EB001B", "#FFFFFF", "mastercard.com"),
                                    ("AXP", "Amex", "#006FCF", "#FFFFFF", "americanexpress.com"), ("PYPL", "PayPal", "#003087", "#FFFFFF", "paypal.com")]),
    "stores": ("store stocks", [("TGT", "Target", "#CC0000", "#FFFFFF", "target.com"), ("HD", "Home Depot", "#F96302", "#FFFFFF", "homedepot.com"),
                                ("LOW", "Lowe's", "#004990", "#FFFFFF", "lowes.com"), ("BBY", "Best Buy", "#0046BE", "#FFE000", "bestbuy.com")]),
    "shipping": ("delivery stocks", [("FDX", "FedEx", "#4D148C", "#FF6600", "fedex.com"), ("UPS", "UPS", "#351C15", "#FFB500", "ups.com"),
                                     ("EXPD", "Expeditors", "#003A70", "#FFFFFF", "expeditors.com"), ("CHRW", "C.H. Robinson", "#0057B8", "#FFFFFF", "chrobinson.com")]),
    "carriers": ("phone carrier stocks", [("T", "AT&T", "#00A8E0", "#FFFFFF", "att.com"), ("VZ", "Verizon", "#CD040B", "#FFFFFF", "verizon.com"),
                                          ("TMUS", "T-Mobile", "#E20074", "#FFFFFF", "t-mobile.com"), ("CHTR", "Spectrum", "#0074D9", "#FFFFFF", "spectrum.com")]),
    "pharma": ("medicine stocks", [("LLY", "Eli Lilly", "#D52B1E", "#FFFFFF", "lilly.com"), ("NVO", "Novo Nordisk", "#001965", "#FFFFFF", "novonordisk.com"),
                                   ("PFE", "Pfizer", "#0093D0", "#FFFFFF", "pfizer.com"), ("JNJ", "J&J", "#D51900", "#FFFFFF", "jnj.com")]),
    "burgers": ("burger & chicken stocks", [("QSR", "Burger King", "#D62300", "#FFFFFF", "rbi.com"), ("WEN", "Wendy's", "#E2203D", "#FFFFFF", "wendys.com"),
                                            ("JACK", "Jack in the Box", "#E2231A", "#FFFFFF", "jackinthebox.com"), ("SHAK", "Shake Shack", "#1F1F1F", "#6AC04F", "shakeshack.com")]),
    "ecommerce": ("online shopping stocks", [("MELI", "Mercado Libre", "#FFE600", "#2D3277", "mercadolibre.com"), ("SHOP", "Shopify", "#95BF47", "#FFFFFF", "shopify.com"),
                                             ("EBAY", "eBay", "#0064D2", "#FFFFFF", "ebay.com"), ("ETSY", "Etsy", "#F1641E", "#FFFFFF", "etsy.com")]),
    "medtech": ("medical device stocks", [("ISRG", "Intuitive Surgical", "#0E4C92", "#FFFFFF", "intuitive.com"), ("SYK", "Stryker", "#FFB500", "#000000", "stryker.com"),
                                          ("MDT", "Medtronic", "#004B87", "#FFFFFF", "medtronic.com"), ("BAX", "Baxter", "#00539B", "#FFFFFF", "baxter.com")]),
    "autoparts": ("auto parts stocks", [("ORLY", "O'Reilly", "#009A44", "#FFFFFF", "oreillyauto.com"), ("AZO", "AutoZone", "#F37F00", "#FFFFFF", "autozone.com"),
                                        ("GPC", "NAPA", "#0033A0", "#FFD100", "genpt.com"), ("AAP", "Advance Auto", "#E31837", "#FFFFFF", "advanceautoparts.com")]),
    "insurance": ("car insurance stocks", [("PGR", "Progressive", "#0077C8", "#FFFFFF", "progressive.com"), ("ALL", "Allstate", "#0033A0", "#FFFFFF", "allstate.com"),
                                           ("TRV", "Travelers", "#E01933", "#FFFFFF", "travelers.com"), ("AIG", "AIG", "#00A4E4", "#FFFFFF", "aig.com")]),
    "fashion": ("mall fashion stocks", [("ANF", "Abercrombie", "#1B1B1B", "#FFFFFF", "abercrombie.com"), ("URBN", "Urban Outfitters", "#000000", "#FFFFFF", "urbn.com"),
                                        ("AEO", "American Eagle", "#00205B", "#FFFFFF", "ae.com"), ("GAP", "Gap", "#002E5F", "#FFFFFF", "gap.com")]),
}
YEARS_BACK = range(10, 16)       # the race starts 10 to 15 years ago, on today's date
SPREAD = 3.0                     # the winner must end at least 3x the loser: a close race is boring


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"used": []}


def buy_date(back):
    t = date.today()
    return t.replace(year=t.year - back) if not (t.month == 2 and t.day == 29) else t.replace(year=t.year - back, day=28)


def fetch(theme, back):
    """The 4 lines, $1,000 at the start: [{name, color, fg, values}] plus the dates. ValueError when one didn't trade then."""
    import pandas as pd
    import yfinance as yf
    start = pd.Timestamp(buy_date(back))
    assets = THEMES[theme][1]
    px = yf.download([a[0] for a in assets], start=(start - timedelta(days=10)).strftime("%Y-%m-%d"), auto_adjust=True, progress=False)["Close"]
    px = px.where(px > 0).ffill()
    px = px[px.index >= start]
    if px.empty:
        raise ValueError("no prices")
    for a in assets:
        s = px[a[0]].dropna() if a[0] in px else None
        if s is None or s.empty or s.index[0] - start > pd.Timedelta(days=7):
            raise ValueError(f"{a[1]} did not trade on {start:%Y-%m-%d}")
    px = px.dropna()
    idx = sorted(set(round(i * (len(px) - 1) / (POINTS - 1)) for i in range(POINTS)))
    pts = px.iloc[idx]
    lines = []
    for tk, name, col, fg, domain in assets:
        base = float(px[tk].iloc[0])
        lines.append({"name": name, "color": col, "fg": fg, "domain": domain, "values": [round(1000 * float(v) / base, 2) for v in pts[tk]],
                      "final": round(1000 * float(px[tk].iloc[-1]) / base, 2)})
    years = [round(d.year + (d.day_of_year - 1) / 365.25, 3) for d in pts.index]
    return lines, years, px.index[0].date(), px.index[-1].date()


def logo_file(domain):
    """A company's logo from logo.dev (LOGO_DEV_TOKEN), saved once under video/public/logos. Returns its path for the video, or None."""
    import os
    import requests
    from engine.render import PUBLIC
    token = os.environ.get("LOGO_DEV_TOKEN")
    if not token or not domain:
        return None
    rel = f"logos/{domain}.png"
    f = PUBLIC / rel
    try:
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            r = requests.get(f"https://img.logo.dev/{domain}?token={token}&size=256&format=png&retina=true", timeout=20)
            r.raise_for_status()
            if len(r.content) < 500 or not r.content.startswith(b"\x89PNG"):
                raise ValueError("not a logo")
            f.write_bytes(r.content)
        return rel
    except Exception as e:
        print(f"        no logo for {domain} ({str(e)[:60]})")
        return None


def logos(lines):
    """Real logos on the tiles. A logo that won't load leaves the colored tile."""
    import os
    if not os.environ.get("LOGO_DEV_TOKEN"):
        print("        no LOGO_DEV_TOKEN: colored tiles instead of logos")
    for l in lines:
        l["logo"] = logo_file(l["domain"])


def candidates():
    """Themes never made before (never repeat: a theme is one reel, whatever the start year), each with its start years."""
    from engine import norepeat
    out = [(t, b) for t in THEMES for b in YEARS_BACK if not norepeat.seen("stockrace", t)]
    random.shuffle(out)
    if not out:
        norepeat.exhausted("stockrace", "theme")
    return out


def money(v):
    return f"${v:,.0f}" if v < 10_000 else f"${round(v, -2):,.0f}" if v < 1_000_000 else f"${v / 1e6:.1f}M"


def build_props(theme, lines, years, d0, d1):
    """The video's props (EdCards: the trading cards race; EdRace reads the same props)."""
    what, _ = THEMES[theme]
    phrase = f"since {d0.year}"
    GUESS, RACE, HOLD, POD = 0.3, 9.0, 2.4, 4.0          # Dec 15: no countdown (viewers left at 2.5 s, before it ended): moving from frame 1          # HOLD: the race stops and the finish sinks in before the results
    return {"hold": HOLD, "lines": lines, "years": years, "theme": LABELS[theme], "pre": f"in {what} ", "em": phrase, "post": "",
            "style": "bars", "months": [str(int(y)) for y in years], "what": what, "since": d0.year,
            "guess": GUESS, "race": RACE, "podium": POD, "outroAt": GUESS + RACE + HOLD + POD, "duration": round(GUESS + RACE + HOLD + POD + 1.6, 2),
            "source": f"Yahoo Finance, adjusted close, {d0:%b %-d %Y} to {d1:%b %-d %Y}. Past results, not a prediction. Not financial advice.",
            "music": f"music/{__import__('engine.music', fromlist=['pick']).pick('hype', phrase)}",
            "headA": f"$1,000 {phrase}", "pal": "vice",       # headA/pal: for the cover
            # Dec 15: a concrete hook from the data beats a generic question (history wording, never a pitch)
            "hookline": [f"$1,000 IN EACH IN {d0.year}:\n", f"ONE IS WORTH ${max(l['final'] for l in lines):,.0f}", " TODAY"]}


def make(dry=False, today=None):
    errors = []
    for theme, back in candidates()[:15]:
        try:
            lines, years, d0, d1 = fetch(theme, back)
        except Exception as e:
            errors.append(f"{theme}/{back}y: {e}")
            continue
        finals = sorted(lines, key=lambda x: -x["final"])
        if finals[0]["final"] / max(1.0, finals[-1]["final"]) < SPREAD:
            errors.append(f"{theme}/{back}y: too close")
            continue
        from engine import subjects                                 # Dec 23: never the same subject, in any format
        if subjects.repeat(f"stock race: $1,000 in {THEMES[theme][0]} ({', '.join(l['name'] for l in lines)})", "race"):
            errors.append(f"{theme}: subject already a reel")
            continue
        break
    else:
        raise RuntimeError("no stock race could be built: " + " | ".join(errors[:4]))
    what, _ = THEMES[theme]
    y0 = d0.year
    phrase = f"since {y0}"
    topic = f"race__{theme}__{y0}"
    print(f"      {what}, {phrase} ({d0} to {d1})")
    for l in finals:
        print(f"        {l['name']:<12} {money(l['final'])}")
    if dry:
        return topic, None
    out = MEDIA_DIR / topic
    subprocess.run(["rm", "-rf", str(out)])
    out.mkdir(parents=True, exist_ok=True)
    logos(lines)
    props = build_props(theme, lines, years, d0, d1)
    from engine import racevoice
    racevoice.cards(props, finals, d0, d1, topic)
    racevoice.show(props)
    from engine import gameplay
    gameplay.attach(props, topic)                        # Dec 23: bank gameplay behind (style C)
    (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
    final = out / "final.mp4"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdCards", str(final), f"--props={out / 'props.json'}",
                    "--codec=h264", "--crf=16", "--image-format=png"], cwd=VIDEO_DIR, check=True)
    w = finals[0]
    (out / "upload.json").write_text(json.dumps({
        "topic": topic, "file": str(final),
        "title": f"{what.capitalize()} {phrase}: which one grew the most?",
        "description": f"$1,000 in each of these {what} {phrase}. {w['name']} would be worth {money(w['final'])} today, "
                       f"{finals[-1]['name']} {money(finals[-1]['final'])}. Past results, not a prediction.\n\nSource: Yahoo Finance, adjusted close "
                       f"(dividends reinvested), {d0:%b %-d %Y} to {d1:%b %-d %Y}. Not financial advice.",
        "pinned_comment": "Which one did you guess before it started? 👇"}, indent=2, ensure_ascii=False))
    st = load_state()
    st["used"] = (st["used"] + [f"{theme}__{y0}"])[-200:]
    STATE.write_text(json.dumps(st, indent=2))
    from engine import norepeat
    norepeat.mark("stockrace", theme)
    from engine import subjects
    subjects.add("race", f"stock race: $1,000 in {what} ({', '.join(l['name'] for l in lines)})")
    return topic, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--check", action="store_true", help="fetch every theme not posted yet: which ones work (no render)")
    a = ap.parse_args()
    if a.check:
        from engine import norepeat
        ok = 0
        for t in THEMES:
            if norepeat.seen("stockrace", t):
                continue
            good = None
            for back in YEARS_BACK:
                try:
                    lines, years, d0, d1 = fetch(t, back)
                except Exception as e:
                    last = str(e)[:80]
                    continue
                fin = sorted(lines, key=lambda x: -x["final"])
                if fin[0]["final"] / max(1.0, fin[-1]["final"]) >= SPREAD:
                    good = (back, d0, fin)
                    break
                last = "too close"
            if good:
                ok += 1
                back, d0, fin = good
                print(f"  OK    {t:<10} since {d0.year}: " + ", ".join(f"{l['name']} {money(l['final'])}" for l in fin))
            else:
                print(f"  SKIP  {t:<10} {last}")
        print(f"{ok} stock races ready")
    else:
        print(make(a.dry))
