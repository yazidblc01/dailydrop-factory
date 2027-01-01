"""The narrator for the race reels (Dec 9 2026): stock cards (EdCards), the country podium (EdPodium) and the money series (EdMoney).

The voice talks the whole time (no silent race). Three parts, written by Claude, read by the free Kokoro voice (engine/narrate.py):
  intro    over the countdown / the hook: what's racing, and guess the winner
  story    over the race: about the TOPIC (what these companies or this measure are, what drives it, a surprising fact),
           never who passes whom; sized to fill the race
  winner   over the results: the specifics, who won, by how much and WHY (the real, well-known reason), then the question
Subtitles show what's said, a few words at a time.
The video stretches to fit the voice (a longer countdown, race or results card), never the other way around.
If anything fails, the reel goes out as before, music only.
"""
import json
import os

from engine import narrate

from config import CLAUDE_MODEL as WRITER        # Jan 1 2027: never Opus again (these race formats are retired anyway)
WPS = 2.7                     # the voice's speed, words a second (Kokoro Fenrir at 1.1)
TOOL = {"name": "narration", "description": "The narration.", "input_schema": {"type": "object", "properties": {
    "intro": {"type": "string", "description": "the hook, said over the start"},
    "story": {"type": "array", "minItems": 2, "maxItems": 3, "items": {"type": "string"},
              "description": "2 or 3 sentences said over the race: what really happened to these companies, in time order (not who passes whom)"},
    "winner": {"type": "string", "description": "said over the results: the specifics, ending with the question"}},
    "required": ["intro", "story", "winner"]}}

RULES = """Write it to be SPOKEN by a narrator: short punchy sentences, plain words a 13-year-old gets, the energy of a good
documentary narrator, never cheesy. Never use em dashes. Never say "pp". No financial advice.
HISTORY, NEVER A PITCH (platforms flag anything that sounds like an investment promise): talk about the past as history,
"looking back", "would be worth today". Never "you could have", "imagine if you", "your money", "get rich", "easy money",
"turned into", "invest now", "buy", "next big", "don't miss", or anything about the future of a stock or what to do.
The voice talks the WHOLE time, so hit the word counts: no silence in the race.
STORY (over the race): about the topic itself, not the race. Each sentence is a specific, surprising fact or turn that makes
someone stay ("Back in 2014, Microsoft was the boring one. Then it bet everything on the cloud."), never a flat description
("Microsoft sells software. Google runs search." is what NOT to write). What these things are, why the numbers grow or shrink, a surprising
real fact, what drives it. You may follow the decades loosely in order ("in the 90s... then the 2000s..."), but never say who is
ahead, who passes whom or any number from the race: the viewer is watching that happen.
WINNER (over the results): now the specifics. Who won and by how much (numbers from the data, said the way a person says them,
"about 9 thousand dollars"), WHY the winner won (the real, widely known reason), the biggest surprise or the loser, then the question.
Facts: only real, widely known ones. If you're not sure of something, leave it out."""


def write(system, data):
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    msg = client.messages.create(model=WRITER, max_tokens=1500, system=system + "\n\n" + RULES + "\n\nAnswer by calling the narration tool.",
                                 tools=[TOOL], messages=[{"role": "user", "content": data}])
    for b in msg.content:
        if b.type == "tool_use":
            return dict(b.input)
    raise ValueError("no narration")


def budget(pre, race, win=(22, 30), intro=None):
    """Word counts that fill the reel: the intro fills the countdown/hook, the story fills the race."""
    n = int((race - 0.8) * WPS)
    lo, hi = intro or (max(6, int(pre * WPS)), max(9, int(pre * WPS) + 4))
    return (f"\n\nWORD COUNTS: intro {lo} to {hi} words. "
            f"story {n - 2} to {n + 2} words in all. winner {win[0]} to {win[1]} words.")


def chunks(t, dur, text, words=5):
    """Subtitles for one spoken line: a few words at a time, each on screen for its share of the line's length."""
    ws = text.split()
    parts = [" ".join(ws[i:i + words]) for i in range(0, len(ws), words)]
    if len(parts) > 1 and len(parts[-1].split()) <= 2:            # no orphan word at the end
        last = parts.pop()
        parts[-1] += " " + last
    total = sum(len(x) + 1 for x in parts)
    out = []
    for x in parts:
        d = dur * (len(x) + 1) / total
        out.append({"a": round(t, 2), "b": round(t + d, 2), "text": x})
        t += d
    return out


def lay(sc, start, pre, race, after, overlap=False):
    """Places the voice: the intro from start, the story from the race's start (one sentence after the other, no gaps),
    the winner right after the finish. Returns (pre, race, after) stretched to fit, and the clips."""
    a, sr = narrate.speak(sc["intro"])
    clips = [(start, a)]
    subs = chunks(start, len(a) / sr, sc["intro"])
    if overlap:                               # Dec 15 (stock cards): nothing waits for the intro, it plays over the race's start
        t = start + len(a) / sr + 0.25
    else:
        pre = max(pre, start + len(a) / sr + 0.3)
        t = pre + 0.2
    for line in sc["story"]:
        x, s = narrate.speak(line)
        clips.append((t, x))
        subs += chunks(t, len(x) / s, line)
        t += len(x) / s + 0.25
    race = max(race, t - pre + 0.3)
    w, sr = narrate.speak(sc["winner"])
    clips.append((pre + race + 0.5, w))
    subs += chunks(pre + race + 0.5, len(w) / sr, sc["winner"])
    after = max(after, 0.5 + len(w) / sr + 1.0)
    print(f"      narrator: countdown {pre:.1f}s, race {race:.1f}s, results {after:.1f}s")
    return pre, race, after, (clips, subs)


def cards(props, finals, d0, d1, name):
    """Stock cards: $1,000 in 4 stocks. Changes props in place (timings, voice)."""
    try:
        years, lines = props["years"], props["lines"]
        table = []
        for yr in range(int(years[0]), int(years[-1]) + 1):
            i = min(range(len(years)), key=lambda k: abs(years[k] - yr))
            table.append(f"{years[i]:.1f}: " + ", ".join(f"{l['name']} ${l['values'][i]:,.0f}" for l in lines))
        moves = []                                       # each one's biggest year up and down: real events happened there, the story uses them
        for l in lines:
            yy = {}
            for k, y in enumerate(years):
                yy.setdefault(int(y), l["values"][k])
            ks = sorted(yy)
            ch = [(ks[j], yy[ks[j + 1]] / yy[ks[j]] - 1) for j in range(len(ks) - 1)]
            if ch:
                up, dn = max(ch, key=lambda c: c[1]), min(ch, key=lambda c: c[1])
                moves.append(f"{l['name']}: best year {up[0]} ({up[1]:+.0%}), worst year {dn[0]} ({dn[1]:+.0%})")
        data = (f"$1,000 in each of these {props['what']}, bought {d0:%b %-d %Y}, to {d1:%b %-d %Y}: " + ", ".join(l["name"] for l in lines)
                + ".\nFinal: " + ", ".join(f"{l['name']} ${l['final']:,.0f}" for l in finals)
                + "\n\nValue of each $1,000 over time (for the winner part only):\n" + "\n".join(table)
                + "\n\nEach one's biggest year (the STORY tells what really happened to the company that year, in time order, "
                  "without saying who leads the race):\n" + "\n".join(moves)
                + budget(2.8, props["race"] - 1.0))
        sc = write("You narrate a 20-second reel: 4 stocks race as trading cards, $1,000 in each, from the start year to today. "
                   "The intro plays over the first seconds of the race and asks viewers to guess the winner (e.g. 'Four drink stocks, a thousand dollars each, "
                   "back in 2013. Guess the winner.'). The story plays over the race: about these companies and their industry. "
                   "The winner part plays over the final results; end it with 'Did you guess right?'", data)
        hold = props["hold"]
        g, r, after, clips = lay(sc, 0.3, props["guess"], props["race"], hold + props["podium"], overlap=True)
        props["guess"], props["race"], props["podium"] = round(g, 2), round(r, 2), round(after - hold, 2)
        props["outroAt"] = round(g + r + after, 2)
        props["duration"] = round(props["outroAt"] + 1.6, 2)
        clips, props["subs"] = clips
        props["voice"] = narrate.place(clips, props["duration"], name)
        props["narration"] = sc
    except Exception as e:
        print(f"      narrator failed ({str(e)[:200]}), music only")
        props["voice"], props["subs"] = None, []


def podium(props, final_rank, y0, y1, unit_fmt, name):
    """Country podium: the bar race of countries. Changes props in place (timings, toasts, voice)."""
    try:
        years, cs = props["years"], props["countries"]
        top = lambda i: sorted(cs, key=lambda c: -c["v"][i])[:5]                     # noqa: E731
        step = max(1, len(years) // 8)
        table = [f"{years[i]}: " + ", ".join(f"{c['name']} {unit_fmt(c['v'][i])}" for c in top(i)) for i in range(0, len(years), step)]
        if (len(years) - 1) % step:
            table.append(f"{years[-1]}: " + ", ".join(f"{c['name']} {unit_fmt(c['v'][-1])}" for c in top(-1)))
        r0, h0 = props["race"], props["hook"]
        data = (f"{props['titleA']}{props['titleEm']} ({y0} to {y1}), World Bank data.\nTop 5 over time (for the winner part only):\n"
                + "\n".join(table) + f"\n\nThe question at the end: {props['endAsk']}"
                + "\n\nDec 23: KEEP IT SHORT (the reel is about 22 seconds; viewers left long ones). The winner part is ONE short sentence: who is #1 "
                  "and the one reason why, then the question. No #2 or #3 details, no surprise line." + budget(h0, r0, win=(11, 15), intro=(5, 7)))
        sc = write("You narrate a 20-second bar chart race of countries, then a podium of the top 3. The intro plays over the "
                   "title at the start (e.g. 'Who spends the most on their military? It changed a lot since 1990.'). The story plays "
                   "over the race: about the topic itself. The winner part plays over the podium: the top 3, WHY number 1 is number 1, "
                   "and end with the reel's question.", data)
        hold = props["hold"]
        h, r, after, clips = lay(sc, 0.2, h0, r0, hold + props["outroAt"] - (h0 + r0 + hold))
        for x in props["toasts"]:
            x["t"] = round(h + (x["t"] - h0) / r0 * r, 2)
        props["hook"], props["race"] = round(h, 2), round(r, 2)
        props["outroAt"] = round(h + r + after, 2)
        props["duration"] = round(props["outroAt"] + 1.6, 2)
        clips, props["subs"] = clips
        props["voice"] = narrate.place(clips, props["duration"], name)
        props["narration"] = sc
    except Exception as e:
        print(f"      narrator failed ({str(e)[:200]}), music only")
        props["voice"], props["subs"] = None, []


def reel(props, system, data, name, start=0.3):
    """Any reel with a hook, a growth and an ending (the money series): props hook, grow, outroAt. Changes props in place."""
    try:
        h0, g0 = props["hook"], props["grow"]
        sc = write(system, data + budget(h0 - start, g0))
        h, g, after, (clips, props["subs"]) = lay(sc, start, h0, g0, props["outroAt"] - h0 - g0)
        props["hook"], props["grow"] = round(h, 2), round(g, 2)
        props["outroAt"] = round(h + g + after, 2)
        props["duration"] = round(props["outroAt"] + 1.6, 2)
        props["voice"] = narrate.place(clips, props["duration"], name)
        props["narration"] = sc
    except Exception as e:
        print(f"      narrator failed ({str(e)[:200]}), music only")
        props["voice"], props["subs"] = None, []


def show(props):
    sc = props.get("narration")
    if sc:
        print(f"        intro:  {sc['intro']}")
        for x in sc["story"]:
            print(f"        story:  {x}")
        print(f"        winner: {sc['winner']}")
    return json.dumps(sc or {})
