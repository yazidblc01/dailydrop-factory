"""Bars v2: a bar chart race of countries, World Bank data, a different theme each time (video/src/ed/BarRace.tsx).

    python -m engine.barrace --dry      the race it would make, nothing rendered
    python -m engine.barrace            renders media/bars__<theme>__<date>/final.mp4 (not posted)
"""
import argparse
import json
import re
import random
import subprocess
from datetime import datetime

import requests

from config import DATA_DIR, MEDIA_DIR
from engine.render import VIDEO_DIR

STATE = DATA_DIR / "barrace.json"
BIG = ["USA", "CHN", "JPN", "DEU", "IND", "GBR", "FRA", "ITA", "BRA", "CAN", "RUS", "KOR", "AUS", "ESP", "MEX", "IDN", "SAU", "TUR", "NGA", "PAK"]
RICH = ["CHE", "NOR", "USA", "IRL", "SGP", "QAT", "DNK", "AUS", "NLD", "SWE", "CAN", "DEU", "JPN", "GBR", "ARE", "ISL", "LUX", "AUT"]
TOUR = ["FRA", "ESP", "USA", "CHN", "ITA", "TUR", "MEX", "THA", "DEU", "GBR", "AUT", "GRC", "JPN", "MYS", "RUS", "CAN", "PRT", "POL", "NLD", "ARE"]
REMIT = ["IND", "MEX", "CHN", "PHL", "EGY", "PAK", "FRA", "BGD", "NGA", "DEU", "VNM", "UKR", "MAR", "GTM", "IDN", "LKA", "NPL", "BEL", "ITA", "ESP"]
PORTS = ["CHN", "USA", "SGP", "KOR", "MYS", "ARE", "JPN", "DEU", "NLD", "BEL", "IND", "ESP", "VNM", "IDN", "THA", "EGY", "BRA", "GBR", "TUR", "SAU"]
FOREST = ["BRA", "RUS", "CAN", "USA", "CHN", "COD", "AUS", "IDN", "PER", "IND", "MEX", "COL", "AGO", "BOL", "VEN", "ZMB", "ARG", "MMR", "PNG", "SWE"]
OLD = ["JPN", "ITA", "PRT", "FIN", "GRC", "DEU", "FRA", "ESP", "SWE", "KOR", "CHN", "USA", "GBR", "CAN", "AUS", "RUS", "BRA", "IND", "MEX", "TUR"]
# theme key: (badge, title, title highlight, World Bank code, unit, countries, start year, question at the start, question at the end)
THEMES = {
    "gdp": ("🌍 ECONOMIES", "The world's biggest economies, ", "1990 to now", "NY.GDP.MKTP.CD", "usd_big", BIG, 1990,
            "Guess who's #2 by the end 👇", "Did you guess #2? 👇"),
    "people": ("👥 POPULATION", "The countries with the most people, ", "1970 to now", "SP.POP.TOTL", "people", BIG, 1970,
               "Watch who ends up #1 👇", "Did you see that coming? 👇"),
    "rich": ("💰 RICH PER PERSON", "The richest countries per person, ", "1990 to now", "NY.GDP.PCAP.CD", "usd", RICH, 1990,
             "Guess who wins 👇", "Did you guess #1? 👇"),
    "military": ("🪖 MILITARY", "Who spends the most on the military, ", "1990 to now", "MS.MIL.XPND.CD", "usd_big", BIG, 1990,
                 "Guess who's #2 👇", "Did you guess #2? 👇"),
    "exports": ("🚢 EXPORTS", "The world's biggest exporters, ", "1990 to now", "NE.EXP.GNFS.CD", "usd_big", BIG, 1990,
                "Guess who wins 👇", "Did you guess #1? 👇"),
    "life": ("❤️ LIFE EXPECTANCY", "Where people live the longest, ", "1990 to now", "SP.DYN.LE00.IN", "years", RICH + ["CHN", "KOR", "ITA", "ESP", "FRA"], 1990,
             "Guess who's #1 👇", "Did you guess #1? 👇"),
    # Dec 7 2026: the bank grows from 6 to 28 themes (never repeat a reel: each theme is posted once, engine/norepeat.py)
    "internet": ("🌐 ONLINE", "Who got online first, ", "1995 to now", "IT.NET.USER.ZS", "pct", BIG, 1995,
                 "Guess who's #1 👇", "Did you guess #1? 👇"),
    "mobile": ("📱 PHONES", "The most mobile phones, ", "1995 to now", "IT.CEL.SETS", "people", BIG, 1995,
               "Watch who explodes 👇", "Did you see that coming? 👇"),
    "tourcash": ("💸 TOURIST MONEY", "Who earns the most from tourists, ", "1995 to now", "ST.INT.RCPT.CD", "usd_big", TOUR, 1995,
                 "Guess who's #1 👇", "Did you guess #1? 👇"),
    "co2": ("🏭 CO2", "The biggest polluters, ", "1990 to now", "EN.GHG.CO2.MT.CE.AR5", "mt", BIG, 1990,
            "Watch who takes #1 👇", "Did you see that coming? 👇"),
    "flyers": ("🛫 AIR TRAVEL", "Where the most people fly, ", "1990 to now", "IS.AIR.PSGR", "people", BIG, 1990,
               "Guess who's #2 👇", "Did you guess #2? 👇"),
    "remit": ("💌 MONEY SENT HOME", "Who gets the most money from family abroad, ", "1990 to now", "BX.TRF.PWKR.CD.DT", "usd_big", REMIT, 1990,
              "Guess who's #1 👇", "Did you guess #1? 👇"),
    "jobless": ("📉 UNEMPLOYMENT", "Where jobs are hardest to find, ", "1991 to now", "SL.UEM.TOTL.ZS", "pct", BIG, 1991,
                "Guess who ends #1 👇", "Did you guess it? 👇"),
    "women": ("👩‍💼 WOMEN AT WORK", "Where the most women work, ", "1990 to now", "SL.TLF.CACT.FE.ZS", "pct", BIG, 1990,
              "Guess who's #1 👇", "Did you guess #1? 👇"),
    "cities": ("🏙️ CITY PEOPLE", "The most people living in cities, ", "1970 to now", "SP.URB.TOTL", "people", BIG, 1970,
               "Watch who takes #1 👇", "Did you see that coming? 👇"),
    "forest": ("🌳 FORESTS", "The countries with the most forest, ", "1990 to now", "AG.LND.FRST.K2", "km2", FOREST, 1990,
               "Watch who's shrinking 👇", "Did you spot it? 👇"),
    "hightech": ("🔬 HIGH-TECH", "Who sells the most high-tech, ", "2007 to now", "TX.VAL.TECH.CD", "usd_big", BIG, 2007,
                 "Guess who's #1 👇", "Did you guess #1? 👇"),
    "factories": ("🏗️ FACTORIES", "The world's factories, ", "1997 to now", "NV.IND.MANF.CD", "usd_big", BIG, 1997,
                  "Watch who takes #1 👇", "Did you see that coming? 👇"),
    "farms": ("🌾 FARMING", "Who farms the most, ", "1990 to now", "NV.AGR.TOTL.CD", "usd_big", BIG, 1990,
              "Guess who's #1 👇", "Did you guess #1? 👇"),
    "health": ("🏥 HEALTH SPENDING", "Who spends the most on health per person, ", "2000 to now", "SH.XPD.CHEX.PC.CD", "usd", RICH, 2000,
               "Guess who's #1 👇", "Did you guess #1? 👇"),
    "research": ("🧪 RESEARCH", "Who spends the most on research, ", "1996 to now", "GB.XPD.RSDV.GD.ZS", "pct1", BIG + ["ISR", "SWE", "CHE", "FIN", "DNK"], 1996,
                 "Guess who's #1 👇", "Did you guess #1? 👇"),
    "kids": ("👶 BIG FAMILIES", "Where families have the most kids, ", "1970 to now", "SP.DYN.TFRT.IN", "dec", BIG, 1970,
             "Watch who falls 👇", "Did you see that coming? 👇"),
    "old": ("👴 OLDEST COUNTRIES", "The countries getting old the fastest, ", "1970 to now", "SP.POP.65UP.TO.ZS", "pct", OLD, 1970,
            "Guess who's #1 👇", "Did you guess #1? 👇"),
    "imports": ("🛒 IMPORTS", "The world's biggest shoppers, ", "1990 to now", "NE.IMP.GNFS.CD", "usd_big", BIG, 1990,
                "Guess who's #2 👇", "Did you guess #2? 👇"),
    "armies": ("🎖️ ARMIES", "The biggest armies, ", "1990 to now", "MS.MIL.TOTL.P1", "people", BIG, 1990,
               "Guess who's #1 👇", "Did you guess #1? 👇"),
    # Dec 23 2026 refill: any kind of topic, as long as the order changes during the race (build() rejects races with no top-5 overtake)
    "reserves": ("🏦 SAVINGS", "Who has the most money saved up, ", "1990 to now", "FI.RES.TOTL.CD", "usd_big", BIG + ["CHE", "SGP"], 1990,
                 "Guess who's #1 👇", "Did you guess #1? 👇"),
    "stocks": ("📈 STOCK MARKETS", "The biggest stock markets, ", "2000 to now", "CM.MKT.LCAP.CD", "usd_big", BIG + ["CHE", "NLD", "SWE"], 2000,
               "Guess who's #2 👇", "Did you guess #2? 👇"),
    "arrivals": ("🧳 TOURISTS", "The most visited countries, ", "1995 to now", "ST.INT.ARVL", "people", TOUR, 1995,
                 "Guess who's #1 👇", "Did you guess #1? 👇"),
    "tourspend": ("✈️ VACATION SPENDING", "Who spends the most on trips abroad, ", "1995 to now", "ST.INT.XPND.CD", "usd_big", BIG, 1995,
                  "Watch who takes #1 👇", "Did you see that coming? 👇"),
    "patents": ("💡 INVENTIONS", "Who invents the most, ", "1990 to now", "IP.PAT.RESD", "count", BIG + ["CHE", "SWE", "NLD"], 1990,
                "Watch who explodes 👇", "Did you see that coming? 👇"),
    "science": ("🔬 SCIENCE", "Who publishes the most science, ", "2000 to now", "IP.JRN.ARTC.SC", "count", BIG, 2000,
                "Guess who's #1 👇", "Did you guess #1? 👇"),
    "cereal": ("🌽 FOOD", "Who grows the most grain, ", "1990 to now", "AG.PRD.CREL.MT", "tons", BIG + ["UKR", "ARG"], 1990,
               "Guess who's #2 👇", "Did you guess #2? 👇"),
    "sendhome": ("📤 MONEY SENT ABROAD", "Where workers send the most money home from, ", "1990 to now", "BM.TRF.PWKR.CD.DT", "usd_big",
                 ["USA", "SAU", "CHE", "DEU", "RUS", "ARE", "KWT", "FRA", "LUX", "NLD", "CHN", "ITA", "QAT", "GBR", "OMN", "MYS", "KOR", "JPN", "ESP", "CAN"], 1990,
                 "Guess who's #2 👇", "Did you guess #2? 👇"),
}
NAMES = {"United States": "USA", "United Kingdom": "UK", "Korea, Rep.": "South Korea", "Russian Federation": "Russia", "Turkiye": "Turkey",
         "United Arab Emirates": "UAE", "Saudi Arabia": "Saudi Arabia", "Iran, Islamic Rep.": "Iran", "Egypt, Arab Rep.": "Egypt", "Hong Kong SAR, China": "Hong Kong",
         "Congo, Dem. Rep.": "DR Congo", "Venezuela, RB": "Venezuela", "Viet Nam": "Vietnam", "Papua New Guinea": "PNG", "Czechia": "Czechia"}
COLORS = {"USA": "#3C6DF0", "CHN": "#E8433A", "JPN": "#F06AA0", "DEU": "#F5A623", "IND": "#FF8A3D", "GBR": "#7C5CFF", "FRA": "#2FB6FF", "ITA": "#1FB85A",
          "BRA": "#00B89C", "CAN": "#FF5E5E", "RUS": "#8E9BFF", "KOR": "#4FD1FF", "AUS": "#FFC23D", "ESP": "#FF7A59", "MEX": "#2ECC71", "IDN": "#E35D6A",
          "SAU": "#16A085", "TUR": "#D63A5A", "NGA": "#27AE60", "PAK": "#1E8449", "CHE": "#E74C3C", "NOR": "#5D6DFF", "IRL": "#2ECC71", "SGP": "#FF6B81",
          "QAT": "#9B2A5E", "DNK": "#C0392B", "NLD": "#FF8C1A", "SWE": "#3D8BFF", "ARE": "#1ABC9C", "ISL": "#5DADE2", "LUX": "#48C9B0", "AUT": "#EC7063"}
PALETTE = ["#FF4FA0", "#2FB6FF", "#FFB13B", "#7C5CFF", "#22C55E", "#FF5E5E", "#00C2A8"]
END_CAP = {"arrivals": 2019}     # Dec 23: tourist arrivals end in 2020, the COVID year (it scrambled the order): stop at 2019
MIN_OVERTAKES = 3                # Dec 23: fewer overtakes in the top 5 is a boring race (ports had 1)
HOOK, RACE, HOLD, POD, OUTRO = 1.8, 11.5, 2.6, 4.2, 1.6   # HOLD: bars stand still at the finish; POD: the results card


def flag(iso2):
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in iso2.upper()) if len(iso2) == 2 and iso2.isalpha() else "🏳️"


def fetch(code, countries, start):
    url = f"https://api.worldbank.org/v2/country/{';'.join(countries)}/indicator/{code}?date={start}:{datetime.now().year}&format=json&per_page=20000"
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    rows = r.json()[1] or []
    series = {}
    for x in rows:
        if x["value"] is None:
            continue
        iso3 = x["countryiso3code"]
        s = series.setdefault(iso3, {"name": NAMES.get(x["country"]["value"], x["country"]["value"]), "iso2": x["country"]["id"], "v": {}})
        s["v"][int(x["date"])] = float(x["value"])
    return series


def build(theme):
    badge, ta, tem, code, unit, countries, start, ask, end_ask = THEMES[theme]
    series = fetch(code, countries, start)
    if len(series) < 8:
        raise ValueError(f"only {len(series)} countries with data")
    # the last year most countries have, so the race doesn't end on a half-empty year
    counts = {}
    for s in series.values():
        for y in s["v"]:
            counts[y] = counts.get(y, 0) + 1
    end = max(y for y, c in counts.items() if c >= 0.8 * len(series))
    end = min(end, END_CAP.get(theme, end))
    years = list(range(start, end + 1))
    out = []
    for k, (iso3, s) in enumerate(series.items()):
        v = [s["v"].get(y) for y in years]
        known = [i for i, x in enumerate(v) if x is not None]
        if len(known) < len(years) * 0.6:
            continue
        for i in range(len(v)):                       # fill small gaps with the nearest known value
            if v[i] is None:
                v[i] = s["v"].get(min(s["v"], key=lambda y: abs(y - years[i])))
        out.append({"iso3": iso3, "name": s["name"], "flag": flag(s["iso2"]), "color": COLORS.get(iso3, PALETTE[k % len(PALETTE)]), "v": [round(x, 3) for x in v]})
    if len(out) < 8:
        raise ValueError("not enough countries with a full history")
    if all(c["v"][-1] == c["v"][0] for c in out):
        raise ValueError("the data never moves")
    # overtakes among the top 5, as banners (at most 5, at least 1.5 s apart)
    toasts, last = [], -9
    steps = (len(years) - 1) * 8
    prev = None
    for k in range(steps + 1):
        f = k / 8
        i0, fr = int(f), f - int(f)
        i1 = min(len(years) - 1, i0 + 1)
        vals = {c["name"]: c["v"][i0] + (c["v"][i1] - c["v"][i0]) * fr for c in out}
        order = sorted(vals, key=lambda n: -vals[n])
        if prev:
            for pos, n in enumerate(order[:5]):
                old = prev.index(n)
                if old > pos and old < len(prev):
                    passed = prev[pos]
                    t = HOOK + RACE * f / (len(years) - 1)
                    if t - last >= 1.5 and len(toasts) < 5 and t < HOOK + RACE - 0.8:
                        toasts.append({"t": round(t, 2), "text": f"{n} passes {passed}"})
                        last = t
                    break
        prev = order
    if len(toasts) < MIN_OVERTAKES:
        raise ValueError(f"{len(toasts)} overtakes in the top 5: a boring race")
    final = sorted(out, key=lambda c: -c["v"][-1])
    for c in out:
        del c["iso3"]
    props = {"theme": badge, "titleA": ta, "titleEm": tem, "unit": unit, "years": years, "countries": out, "toasts": toasts,
             "hook": HOOK, "race": RACE, "hold": HOLD, "focus": 2 if "#2" in end_ask else 1,
             "outroAt": HOOK + RACE + HOLD + POD, "duration": round(HOOK + RACE + HOLD + POD + OUTRO, 2), "ask": ask, "endAsk": end_ask,
             "source": f"Source: World Bank, {start} to {end}", "headA": f"{ta}{tem}", "pal": "vice"}
    return props, final, start, end


def money(v, unit):
    if unit == "usd_big":
        return f"${v / 1e12:.1f}T" if v >= 1e12 else f"${v / 1e9:.0f}B"
    if unit == "people":
        return f"{v / 1e9:.2f}B" if v >= 1e9 else f"{v / 1e6:.0f}M"
    if unit == "usd":
        return f"${v:,.0f}"
    if unit == "years":
        return f"{v:.1f} years"
    if unit == "mt":
        return f"{v / 1000:.1f} Gt" if v >= 1000 else f"{v:,.0f} Mt"
    if unit == "km2":
        return f"{v / 1e6:.2f}M km²" if v >= 1e6 else f"{v / 1e3:,.0f}K km²"
    if unit == "dec":
        return f"{v:.1f}"
    if unit == "pct1":
        return f"{v:.1f}%"
    if unit == "count":
        return f"{v / 1e6:.1f}M" if v >= 1e6 else f"{v / 1e3:,.0f}K"
    if unit == "tons":
        return f"{v / 1e9:.2f}B tons" if v >= 1e9 else f"{v / 1e6:,.0f}M tons"
    return f"{v:.0f}%"


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"count": 0}


def make(dry=False, today=None):
    today = today or datetime.now().date()
    st = load_state()
    from engine import norepeat
    keys = [k for k in THEMES if not norepeat.seen("barrace", k)]     # never repeat: a theme is one reel
    if not keys:
        norepeat.exhausted("barrace", "theme")
    errors = []
    for k in range(len(keys)):
        theme = keys[k]
        try:
            props, final_rank, y0, y1 = build(theme)
        except Exception as e:
            errors.append(f"{theme}: {e}")
            continue
        from engine import subjects                                 # Dec 23: never the same subject, in any format
        if subjects.repeat(f"bar chart race of countries: {props['titleA']}{props['titleEm']}", "bars"):
            errors.append(f"{theme}: subject already a reel")
            if not dry:
                norepeat.mark("barrace", theme)
            continue
        break
    else:
        raise RuntimeError("no bar race could be built: " + " | ".join(errors))
    unit = props["unit"]
    print(f"      {props['titleA']}{props['titleEm']} ({y0} to {y1}), {len(props['countries'])} countries")
    for c in final_rank[:8]:
        print(f"        {c['name']:<14} {money(c['v'][-1], unit)}")
    for x in props["toasts"]:
        print(f"        {x['t']:>5}s  {x['text']}")
    topic = f"bars__{theme}__{today:%Y%m%d}"
    if dry:
        return topic, None
    out = MEDIA_DIR / topic
    subprocess.run(["rm", "-rf", str(out)])
    out.mkdir(parents=True, exist_ok=True)
    from engine import music
    props["music"] = f"music/{music.pick('hype', topic)}"
    from engine import racevoice
    racevoice.podium(props, final_rank, y0, y1, lambda v: money(v, unit), topic)
    racevoice.show(props)
    from engine import gameplay
    gameplay.attach(props, topic)                        # Dec 23: bank gameplay behind (style C)
    (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
    final = out / "final.mp4"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdPodium", str(final), f"--props={out / 'props.json'}",
                    "--codec=h264", "--crf=16", "--image-format=png"], cwd=VIDEO_DIR, check=True)
    top = final_rank[:3]
    (out / "upload.json").write_text(json.dumps({
        "topic": topic, "file": str(final),
        "title": f"{props['titleA']}{props['titleEm']} 🏁",
        "description": re.sub(r",?\s*\d{4} to now$", "", f"{props['titleA']}{props['titleEm']}") + f", {y0} to {y1}. Top 3 now: "
                       + ", ".join(f"{c['name']} {money(c['v'][-1], unit)}" for c in top) + f".\n\nSource: World Bank open data, {y0} to {y1}.",
        "pinned_comment": props["endAsk"]}, indent=2, ensure_ascii=False))
    st["count"] += 1
    STATE.write_text(json.dumps(st, indent=2))
    norepeat.mark("barrace", theme)
    from engine import subjects
    subjects.add("bars", f"bar chart race of countries: {props['titleA']}{props['titleEm']}")
    return topic, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--check", action="store_true", help="build every theme not posted yet: which ones work (no render)")
    a = ap.parse_args()
    if a.check:
        from engine import norepeat
        ok = 0
        for t in THEMES:
            if norepeat.seen("barrace", t):
                continue
            try:
                props, final, y0, y1 = build(t)
                ok += 1
                print(f"  OK    {t:<10} {y0}-{y1}  {len(props['countries'])} countries, {len(props['toasts'])} overtakes, top: "
                      + ", ".join(f"{c['name']} {money(c['v'][-1], props['unit'])}" for c in final[:3]))
            except Exception as e:
                print(f"  SKIP  {t:<10} {str(e)[:90]}")
        print(f"{ok} bar races ready")
    else:
        print(make(a.dry))
