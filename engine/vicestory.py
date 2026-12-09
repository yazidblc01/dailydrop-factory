"""A Vice City Story: one text conversation that tells a story, Textify style, over GTA 6 gameplay.

Dec 7, 2026: replaces the Vice City group chat (engine/vicechat.py). The chat reacted to a stream clip, so the clip and the
texts had to match, and too often they didn't. Here the texts ARE the story and the gameplay is only background motion,
like Textify's kart footage (2.4M views on a 59 s bully story): nothing has to match, so nothing can mismatch.

The reel (video/src/ed/ViceStory.tsx), 1080x1920, about 55 to 60 s:
  the wordmark on top     the two people in the story, in a brush script on sunset stripes ("Jason & Lucia"), and
                          "A VICE CITY STORY" under it on every episode (the series brand)
  the iMessage window     the phone owner's texts in blue, the other person's in gray; pages of 4 to 6 messages that clear
                          like a new screen; about 1.4 s per message, a pause before each reveal
  the background          2 or 3 recent GTA 6 stream clips, cropped to the game (no facecam), muted, back to back
  sound                   music under it, a sent / received sound per message, a hit on each reveal

The story follows the Textify structure. Outline first: the writer pitches 5 plots, an editor picks the tightest one, then
the writer turns it into messages and a judge checks them (one rewrite if a score is under 7):
  bombshell, a half answer, 2 rounds of escalation ("there's more"), the WHY mystery with 3 reveals that each flip the story,
  then the consequence and an unrepentant last line that pays off the title.

Casts: Jason & Lucia every other episode, the other Vice City relationships take turns in between.

    python -m engine.vicestory --dry      writes the story and prints it, nothing rendered
    python -m engine.vicestory            renders media/story__<date>__<n>/final.mp4 for review (state not saved, not posted)
"""
import argparse
import json
import os
import random
import subprocess
from datetime import datetime

from config import DATA_DIR, MEDIA_DIR
from engine.render import PUBLIC, VIDEO_DIR

STATE = DATA_DIR / "vicestory.json"
WRITER = "claude-opus-5-5"          # the writing is the whole show: the strongest model writes it
CHECKER = "claude-sonnet-5-5"
HOLD = 2.6                          # seconds on the last message before the outro

# whose phone it is ("me", the blue texts), who they text (the header), and how each one talks
CASTS = [
    {"top": "Jason & Lucia", "me": "Lucia", "them": "Jason",
     "who": "Lucia (blue, the phone owner): sharp, sarcastic, the brains, loves Jason but he drives her crazy. "
            "Jason (gray): deadpan, impulsive, always the one who did it, proud of his worst ideas, calls her babe"},
    {"top": "Jason & Mom", "me": "Jason", "them": "Mom",
     "who": "Jason (blue, the phone owner): a Vice City criminal who hides it from his mom, deadpan. "
            "Mom (gray): sweet, chaotic, oversharing, secretly more dangerous than her son"},
    {"top": "Cop & His Wife", "me": "Wife", "them": "Ricky",
     "who": "the Wife (blue, the phone owner): sharp, fed up, practical. Her husband Ricky (gray): a Vice City cop, "
            "useless at his job, always in over his head, oddly cheerful about it"},
    {"top": "Lucia & Her Ex", "me": "Lucia", "them": "Marco",
     "who": "Lucia (blue, the phone owner): sharp, sarcastic, done with him. Marco (gray): her ex, smooth talker, "
            "every plan is a scam, thinks he's a genius"},
    {"top": "Clerk & His Boss", "me": "Boss", "them": "Kevin",
     "who": "the Boss (blue, the phone owner): runs a Vice City gas station, stressed, cheap. Kevin (gray): the night-shift "
            "clerk, calm, gets robbed every night and has turned it into something"},
    {"top": "Lucia & Her Mom", "me": "Lucia", "them": "Mom",
     "who": "Lucia (blue, the phone owner): sharp, hiding her life of crime from her mom. Mom (gray): nosy, dramatic, "
            "wants grandkids, finds out everything"},
    {"top": "Jason & His Landlord", "me": "Jason", "them": "Landlord",
     "who": "Jason (blue, the phone owner): deadpan, never pays rent on time, always has an excuse. The Landlord (gray): "
            "greedy, suspicious, slowly gets pulled into Jason's schemes"},
]

EXAMPLE = """J: babe I got arrested today / L: WHAT?! / L: for what?? / J: robbing a bank / L: JASON. you PROMISED / L: you said you got a real job /
J: I did / L: then why were you robbing a bank?? / J: it's complicated / L: uncomplicate it RIGHT NOW / J: ok so I walked in with a ski mask /
J: yelled everybody get down / J: filled a bag with cash / J: and ran out the back / L: JASON!! / J: but babe that's not the worst part /
L: how is that NOT the worst part / J: then I came back in through the front / J: tackled the robber / J: and gave all the money back /
L: ...you tackled YOURSELF?? / J: I took the mask off first / L: WHY / J: remember the real job you made me get? / L: security guard at Vice City Bank /
J: the manager pays $500 for every robbery the guard stops / L: oh my god / J: nobody was robbing it babe / J: I had to make my own opportunities /
L: how many times / J: this month? / L: JASON HOW MANY / J: 11 / J: I'm employee of the month 🏆 / L: so how did you get caught /
J: I stopped a robbery on my day off / J: the manager got suspicious / L: you're going to prison / J: nah I'm already out / L: HOW /
J: the manager bailed me out / L: why would he do that / J: he wants 50% / J: we start monday 😎
(title: "He finally got a real job 💼")"""

SYS = f"""You write one text conversation between two people that tells a short, very funny STORY, for a 60-second vertical
video (TikTok, Reels, Shorts). Audience: 13 to 30. The model is the viral "texting story" format (Textify: millions of
views per video). The viewer reads every message, so every message must earn the next second.

WHAT MAKES THESE GO VIRAL (follow all of it):
1. It's a MYSTERY, not a joke. The first message is a bombshell that raises a question (why? how?). The answer is held
   back until the very end. One-joke chats are flat: we need a story the viewer needs to finish.
2. Half answers. The one with the secret answers in pieces ("yeah... for bullying"), never everything at once.
3. Escalation, twice. The details come one short message at a time, each worse than the last (a staircase). Then a
   cliffhanger line ("but that's not the worst part", "there's more") and a second, bigger round.
4. Three reveals that each FLIP the story. In the second half the other person asks WHY, and the answer comes as 3 reveals.
   Each reveal makes sense on its own and changes what we thought was happening (bully story: "Billy's my friend!" ->
   "his DAD paid me $50" -> "the dad is our TEACHER"). The absurdity comes from LOGIC: every step follows from the last,
   the chain is what gets crazy. Never random (no surprise animals, no weird names, no non sequiturs for laughs).
5. The reactor is the viewer's voice: asks exactly what the viewer is wondering, reacts in CAPS, and once sums it up
   ("let me get this straight..."). The guilty one stays calm and a little proud. That contrast is the comedy.
6. Payoff: a consequence, then the guilty one is unrepentant, and the LAST message is the punchline that pays off the
   title (bully story title "amazing side hustle 😎", last line "Worth it! Best $50 I ever made! 😎").
7. Grounded: everyday stakes (a job, rent, family, an ex, school, money, the police) in Vice City, the GTA 6 world.
   Crime and chaos are welcome (robberies, cops, schemes, getaways), but nothing gory or graphic. Never meta: no game,
   player, mission, NPC, streamer, wanted level or anything that breaks the world.

KEEP IT SIMPLE: the premise fits in one line a 13-year-old gets instantly ("he robbed a bank to win employee of the month").
Each reveal is one short, clear sentence anyone gets on first read. No bookkeeping: no receipts, accounts, payment plans,
paperwork or multi-step logistics the viewer has to track. If a reveal needs explaining, it's the wrong reveal.

FORMAT: 34 to 42 messages. Texting style: lowercase is fine, CAPS for shock, a few emojis only at big moments. Each message
2 to 12 words, most 3 to 8. One idea per message: whoever reveals sends 2 to 4 short messages in a row. Mark as "hit" the 3
reveal messages and the last message (exactly 4 hits). No slurs, no sexual content, no drug details, no real politics, no
real people.

AN EXAMPLE AT THE QUALITY WE WANT (J = Jason, L = Lucia):
{EXAMPLE}"""

TOOL = {"name": "story", "description": "The text story.", "input_schema": {"type": "object", "properties": {
    "secret": {"type": "string", "description": "plan the ending FIRST: the hidden truth behind the whole story, in 1 or 2 sentences"},
    "reveals": {"type": "array", "items": {"type": "string"}, "description": "the 3 reveals in order, each one flipping what we thought"},
    "title": {"type": "string", "description": "the post title: a tease that only makes sense at the very end, never spoils a reveal, "
              "max 40 characters, ends with one emoji, e.g. 'He finally got a real job 💼'. Never start it with a name, 'Babe' or a pet name, "
              "and never reuse the opening words of a recent title"},
    "msgs": {"type": "array", "items": {"type": "object", "properties": {
        "me": {"type": "boolean", "description": "true: sent by the phone owner (blue)"},
        "text": {"type": "string"}, "hit": {"type": "boolean"}}, "required": ["me", "text", "hit"]}},
    "description": {"type": "string", "description": "one teasing sentence for the caption, no spoilers"},
    "pinned_comment": {"type": "string", "description": "a question that gets replies"}},
    "required": ["secret", "reveals", "title", "msgs", "description", "pinned_comment"]}}

CHECK = {"name": "verdict", "description": "Your verdict.", "input_schema": {"type": "object", "properties": {
    "hook": {"type": "integer", "description": "1 to 10: would the first 3 messages stop a scroll?"},
    "logic": {"type": "integer", "description": "1 to 10: does every step follow from the last (crazy by logic, not random)?"},
    "flips": {"type": "integer", "description": "1 to 10: does each of the 3 reveals truly change what we thought?"},
    "funny": {"type": "integer", "description": "1 to 10: is it actually funny, with a last line that lands and pays off the title?"},
    "fix": {"type": "string", "description": "the 2 or 3 most important things to fix, concrete"}},
    "required": ["hook", "logic", "flips", "funny", "fix"]}}


PITCH = {"name": "pitches", "description": "5 story pitches.", "input_schema": {"type": "object", "properties": {
    "pitches": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "object", "properties": {
        "secret": {"type": "string", "description": "the hidden truth behind the whole story, 1 or 2 plain sentences"},
        "bombshell": {"type": "string", "description": "the first message"},
        "reveals": {"type": "array", "items": {"type": "string"}, "description": "the 3 reveals, one short sentence each, each flipping what we thought"},
        "last_line": {"type": "string", "description": "the final punchline message"},
        "title": {"type": "string", "description": "a tease that only makes sense at the end, max 40 characters, ends with one emoji"}},
        "required": ["secret", "bombshell", "reveals", "last_line", "title"]}}},
    "required": ["pitches"]}}

PICK = {"name": "pick", "description": "Your pick.", "input_schema": {"type": "object", "properties": {
    "scores": {"type": "array", "items": {"type": "object", "properties": {
        "logic": {"type": "integer", "description": "1 to 10: does every step follow, with no holes or hand-waving?"},
        "flips": {"type": "integer", "description": "1 to 10: does each reveal reverse what we believed (not just add detail)?"},
        "hook": {"type": "integer"}, "funny": {"type": "integer"}}, "required": ["logic", "flips", "hook", "funny"]},
        "description": "one score per pitch, in order"},
    "best": {"type": "integer", "description": "the index (0 to 4) of the best pitch"},
    "fix": {"type": "string", "description": "how to make the best pitch airtight: any hole to close, any reveal to sharpen. Concrete"}},
    "required": ["scores", "best", "fix"]}}


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"count": 0, "recent": [], "used_bg": []}


def pick_cast(st):
    """Jason & Lucia every other episode; the others take turns in between."""
    n = st["count"]
    return CASTS[0] if n % 2 == 0 else CASTS[1 + (n // 2) % (len(CASTS) - 1)]


def ask(system, tool, content, model, tokens=6000):
    """One call with the tool offered (forcing a tool isn't supported on the writer model); falls back to JSON in the text."""
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    msg = client.messages.create(model=model, max_tokens=tokens, system=system + f"\n\nAnswer by calling the {tool['name']} tool.",
                                 tools=[tool], messages=[{"role": "user", "content": content}])
    for b in msg.content:
        if b.type == "tool_use":
            return dict(b.input)
    text = "".join(b.text for b in msg.content if b.type == "text")
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


def brief(cast, st, notes=None, draft=None, plan=None):
    recent = "\n".join(f"- {r}" for r in st["recent"][-20:]) or "- (none yet)"
    s = (f"The two people: {cast['who']}.\nThe phone is {cast['me']}'s: \"me\": true is {cast['me']}, false is {cast['them']}.\n"
         f"Recent stories (don't reuse their premise, scheme or twist):\n{recent}\n")
    if plan:
        s += (f"\nWRITE THIS STORY, already planned and approved (keep its plot, reveals and last line; you write the messages):\n"
              f"{json.dumps(plan['pitch'], ensure_ascii=False, indent=1)}\nThe editor's notes to make it airtight: {plan['fix']}\n")
    if notes:
        s += f"\nA reviewer read your draft and scored it too low. Rewrite it (same plot), fixing this:\n{notes}\n\nThe draft:\n{draft}\n"
    return s + "\nWrite the story."


def plan_story(cast, st):
    """Outline first: 5 pitches, the editor picks the tightest one and says how to close its holes, before any message exists."""
    recent = "\n".join(f"- {r}" for r in st["recent"][-20:]) or "- (none yet)"
    ps = ask(SYS, PITCH, f"The two people: {cast['who']}.\nRecent stories (don't reuse their premise, scheme or twist):\n{recent}\n\n"
             "Pitch 5 DIFFERENT stories (different premises, not variations of one). Plot only, no messages yet.", WRITER, 4000)["pitches"]
    listing = "\n\n".join(f"PITCH {i}: {p['title']}\nsecret: {p['secret']}\nbombshell: {p['bombshell']}\n"
                           + "\n".join(f"reveal {j + 1}: {r}" for j, r in enumerate(p["reveals"])) + f"\nlast line: {p['last_line']}"
                           for i, p in enumerate(ps))
    k = ask("You are the editor of a viral texting-story channel (Textify style). You judge plots harshly: holes, hand-waving and "
            "reveals that only add detail instead of flipping the story are fatal. Simple beats clever.", PICK, listing, CHECKER, 1500)
    for i, (p, sc) in enumerate(zip(ps, k["scores"])):
        print(f"      pitch {i}: logic {sc['logic']}, flips {sc['flips']}, hook {sc['hook']}, funny {sc['funny']}  {p['title']}")
    best = min(max(int(k["best"]), 0), len(ps) - 1)
    print(f"      picked {best}: {k['fix'][:300]}")
    return {"pitch": ps[best], "fix": k["fix"]}


def as_text(c, cast):
    return "\n".join(f"{cast['me'] if m['me'] else cast['them']}: {m['text']}{'  [HIT]' if m.get('hit') else ''}" for m in c["msgs"])


def judge(c, cast):
    return ask("You judge viral texting-story videos (Textify style) harshly and fairly. Most drafts are a 6.", CHECK,
               f"Title: {c['title']}\nThe 3 reveals: {c['reveals']}\n\n{as_text(c, cast)}", CHECKER, 800)


def write(cast, st):
    """Plan the plot first (5 pitches, the best one picked), then write it; judged, and rewritten once if a score is under 7.
    Keeps the better draft, never a worse rewrite."""
    plan = plan_story(cast, st)
    best, best_v, notes, draft = None, None, None, None
    for n in range(2):
        c = ask(SYS, TOOL, brief(cast, st, notes, draft, plan), WRITER)
        v = judge(c, cast)
        print(f"      draft {n + 1}: hook {v['hook']}, logic {v['logic']}, flips {v['flips']}, funny {v['funny']}")
        score = (min(v["hook"], v["logic"], v["flips"], v["funny"]), v["hook"] + v["logic"] + v["flips"] + v["funny"])
        if best is None or score > best_v:
            best, best_v = c, score
        if score[0] >= 7:
            break
        notes, draft = v["fix"], as_text(c, cast)
        print(f"        fix: {notes[:300]}")
    return best


def timed(msgs, cap=58.0):
    """When each message lands: about 1.35 s apart (Textify: 42 messages in 59 s), longer messages stay a bit longer,
    a beat before and after each reveal; squeezed evenly if the story would run past cap seconds."""
    gaps = []
    for i in range(1, len(msgs)):
        prev, m = msgs[i - 1], msgs[i]
        g = min(2.0, max(0.8, 0.45 + 0.035 * len(prev["text"])))
        g += 0.3 if prev.get("hit") else 0
        g += 0.25 if m.get("hit") else 0
        gaps.append(g)
    t0 = 0.7
    k = min(1.0, (cap - HOLD - t0) / sum(gaps)) if gaps else 1.0
    out, t = [], t0
    for i, m in enumerate(msgs):
        if i:
            t += gaps[i - 1] * k
        out.append({"me": bool(m["me"]), "text": m["text"].strip(), "hit": bool(m.get("hit")), "at": round(t, 2)})
    return out, round(t + HOLD, 2)


# ---------- the background: recent GTA 6 stream clips, cropped to the game, muted, back to back ----------
def crop_box(v, w, h):
    """The part of the frame that is the game, cut to 9:16 and slid off the facecam (same as gameRegion in Clip.tsx)."""
    cam = v.get("facecam") if v.get("facecam") and v["facecam"].get("w", 0) > 0.05 else None
    g = v.get("gamebox") if v.get("gamebox") and v["gamebox"].get("w", 0) > 0.2 and v["gamebox"].get("h", 0) > 0.2 else {"x": 0, "y": 0, "w": 1, "h": 1}
    g = {**g, "h": g["h"] * 0.76}             # the game's own subtitles and the minimap sit in the bottom quarter: cut it off
    gw = min(g["w"], g["h"] * h * (9 / 16) / w)
    gx = g["x"] + (g["w"] - gw) / 2
    if cam and cam["y"] < g["y"] + g["h"] and cam["y"] + cam["h"] > g["y"]:
        if cam["x"] + cam["w"] / 2 > 0.5 and gx + gw > cam["x"]:
            gx = max(g["x"], cam["x"] - gw)
        if cam["x"] + cam["w"] / 2 <= 0.5 and gx < cam["x"] + cam["w"]:
            gx = min(g["x"] + g["w"] - gw, cam["x"] + cam["w"])
    covered = bool(cam and cam["x"] < gx + gw and cam["x"] + cam["w"] > gx and cam["y"] < g["y"] + g["h"] and cam["y"] + cam["h"] > g["y"])
    return {"x": gx, "y": g["y"], "w": gw, "h": g["h"]}, covered


def background(out, dur, st):
    """A muted 1080x1920 background at least dur seconds long, from 2 or 3 recent clips. Returns (file, credits, clip keys)."""
    from engine import streamclips, vicechat
    cands = [c for c in vicechat.source(7, reuse=True) if c[1] not in st["used_bg"]] or vicechat.source(7, reuse=True)
    random.shuffle(cands)
    parts, credits, keys, total = [], [], [], 0.0
    for _, topic, cid, v in cands:
        if total >= dur or len(parts) >= 4:
            break
        d = out / f"bg{len(parts)}"
        d.mkdir(parents=True, exist_ok=True)
        try:
            lvl = streamclips.download(v["url"], d)
        except Exception:
            print(f"        clip gone: {topic}")
            continue
        w, h, cd = streamclips.probe(lvl)
        box, covered = crop_box(v, w, h)
        if covered or v.get("captioned"):                      # a face or the streamer's own subtitles would show: skip this clip
            continue
        t0 = min(1.0, cd / 4)
        part = d / "part.mp4"
        vf = (f"crop=iw*{box['w']:.4f}:ih*{box['h']:.4f}:iw*{box['x']:.4f}:ih*{box['y']:.4f},"
              "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.2f}", "-i", str(lvl), "-vf", vf, "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(part)], check=True)
        parts.append(part)
        credits.append(v.get("name") or v.get("login"))
        keys.append(topic)
        total += cd - t0
        print(f"        background: {v.get('name') or v.get('login')}, {cd - t0:.0f} s")
    if not parts:
        raise RuntimeError("no clip available for the story background")
    lst = out / "bg.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    raw, bg = out / "bg_raw.mp4", out / "bg.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(raw), "-t", f"{dur + 0.5:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(bg)], check=True)
    return bg, credits, keys


def make(dry=False, today=None, mock=False, story=None, cast=None, name=None):
    """dry: write and print the story only. mock: render for review, but save no state (the pipeline calls make()).
    story/cast/name: render a story already written (tools/poststory.py), no writer call."""
    from engine import streamclips
    from engine.autoexplain import outro_len
    today = today or datetime.now().date()
    st = load_state()
    cast = cast or pick_cast(st)
    name = name or f"story__{today:%Y%m%d}__{st['count']}"
    out = MEDIA_DIR / name
    print(f"      A VICE CITY STORY: {cast['top']}")
    from engine import norepeat
    c = story or write(cast, st)
    if not story and (norepeat.seen("vicestory", c["title"]) or norepeat.seen("vicestory", c["secret"])):   # never repeat: one more try, then give up
        st["recent"] = st["recent"] + [f"{cast['top']}: {c['title']} ({c['secret']})"]
        c = write(cast, st)
        if norepeat.seen("vicestory", c["title"]) or norepeat.seen("vicestory", c["secret"]):
            raise RuntimeError("vicestory: the writer repeated a story twice")
    msgs, end = timed(c["msgs"])
    print(f"      {c['title']}  ({len(msgs)} messages, {end:.0f} s)\n      secret: {c['secret']}")
    for m in msgs:
        print(f"        {(cast['me'] if m['me'] else cast['them']):>9}: {m['text']}{'   <<' if m['hit'] else ''}")
    if dry:
        return name, None
    subprocess.run(["rm", "-rf", str(out)])
    out.mkdir(parents=True, exist_ok=True)
    dur = round(end + outro_len(today), 2)
    bg, credits, keys = background(out, dur, st)
    (PUBLIC / "clips").mkdir(parents=True, exist_ok=True)
    rel = f"clips/{name}_bg.mp4"
    subprocess.run(["cp", str(bg), str(PUBLIC / rel)], check=True)
    from engine import music as _music
    music = _music.pick("fun", name)
    props = {"top": cast["top"], "sub": "A VICE CITY STORY", "contact": cast["them"], "msgs": msgs, "bg": rel,
             "music": f"music/{music}" if music else None, "duration": dur, "outroAt": end,
             "headA": c["title"], "pal": "vice"}                       # headA/pal: for the cover (engine/cover.py)
    (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
    final = out / "final.mp4"
    try:
        subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdViceStory", str(final), f"--props={out / 'props.json'}",
                        "--codec=h264", "--crf=18", "--image-format=jpeg"], cwd=VIDEO_DIR, check=True)
    finally:
        (PUBLIC / rel).unlink(missing_ok=True)
    faults = streamclips.free_checks(final, dur)
    if streamclips.still_exposed(final, dur, out):                     # the safety net: any nudity fails the reel
        faults.append("nudity in the reel")
    if faults:
        raise RuntimeError(f"story reel failed its checks: {'; '.join(faults)}")
    who = ", ".join(dict.fromkeys(x for x in credits if x))
    (out / "upload.json").write_text(json.dumps({
        "topic": name, "title": c["title"], "pinned_comment": c["pinned_comment"], "file": str(final),
        "description": f"{c['description']}\n\nA Vice City Story. The texts are made up.\n🎮 Gameplay: {who} on Twitch\n#GTA6 #ViceCity #textingstory"},
        indent=2, ensure_ascii=False))
    if not mock:
        norepeat.mark("vicestory", c["title"], c["secret"])
        st["count"] += 1
        st["recent"] = (st["recent"] + [f"{cast['top']}: {c['title']} ({c['secret']})"])[-30:]
        st["used_bg"] = (st["used_bg"] + keys)[-60:]
        STATE.write_text(json.dumps(st, indent=2, ensure_ascii=False))
    return name, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="write and print the story only")
    ap.add_argument("--cast", type=int, help="force a cast (0 = Jason & Lucia, 1 = Jason & Mom, ...)")
    a = ap.parse_args()
    if a.cast is not None:
        _pick = CASTS[a.cast]
        pick_cast = lambda st: _pick                                    # noqa: E731
    name, final = make(a.dry, mock=True, name=f"story__mock_{datetime.now():%Y%m%d_%H%M%S}")   # its own folder: two test runs never overwrite each other
    print(name, final or "")
    if final:
        import time
        time.sleep(2)
        subprocess.run(["open", str(final)])
