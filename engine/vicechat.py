"""The Vice City group chat: GTA 6's cast and its NPCs text each other about a streamer's viral moment.

The reel (video/src/ed/Chat.tsx):
  first 4-7 s  the actual clip, full screen, with its sound, ending just after the payoff: the context comes first
  then         the clip shrinks into a video bubble (looping the payoff) in an iMessage group chat on the 3D phone, and the chat goes fast
              (about 1 s per message, typing dots, tapbacks), ending on a punchline with a camera push. Then the logo outro.
  The title stays on top for the whole reel.

Source: the best stream clip we posted in the last 2 days that no chat has used yet. No clip, no chat (the 6:07 PM slot
falls through to the next original). Claude (the strong model) writes the chat.

    python -m engine.vicechat --dry      the chat it would write, nothing rendered
    python -m engine.vicechat            renders media/chat__<date>__<n>/final.mp4 (not posted)
"""
import argparse
import json
import os
import random
import subprocess
from datetime import datetime, timedelta, timezone

from config import CLAUDE_MODEL, DATA_DIR, MEDIA_DIR
from engine.render import PUBLIC, VIDEO_DIR

STATE = DATA_DIR / "vicechat.json"
INTRO_MIN, INTRO_MAX = 4.0, 12.0  # the clip plays full screen first, from the start of the action through to the payoff (12 s since Dec 6: the setup too)
LOOP = 3.0                      # then the video bubble loops just the payoff
OUTRO = 1.6                     # the logo outro
CAST = {"lucia": "Lucia, GTA 6's lead: sharp, sarcastic, the brains, roasts Jason",
        "jason": "Jason, Lucia's partner, the player: deadpan, impulsive, always the one who did it. His texts are the blue ones",
        "grandma": "Grandma, a Vice City NPC: always the victim (her car, her purse, her lawn), dramatic, types in caps when upset",
        "cop": "Officer Diaz, a Vice City cop: tired, useless, short replies, keeps a count of the tickets Jason never paid",
        "tourist": "the tourist NPC: here on vacation, horrified by everything, keeps a list of everything stolen from him since he landed",
        "bro": "Gym Bro NPC: loud, proud, makes it about himself, swears he 'didn't even flinch'",
        "npc": "a random NPC: chaotic bystander energy"}
SERIES = "VICE CHAT"             # Dec 2026: the chats are a series with a recurring cast, running jokes and the odd "part 2"
TAPS = ["😂", "‼️", "💀", "👍", "❓", "❤️"]
SYS = """You write a short, very funny iMessage group chat between GTA 6 characters and Vice City NPCs, reacting to a clip
of something a streamer just did in the game. The clip plays first, so the viewer already saw what happened: the chat is the
reaction, not the explanation. Audience: gamers 13 to 25.
Funny = escalating, absurd, deadpan, quick back-and-forth, a punchline in the LAST message (short, hits hard, often a callback).
NPC victims are dramatic, the cop is useless, Lucia roasts Jason, Jason (the player) is unbothered and guilty.
Rules: 5 to 7 messages after the clip, each 2 to 9 words, texting style (lowercase fine, caps for yelling). Max 4 characters
in the chat including Jason. JASON IS WHOEVER DOES THE MAIN ACTION ON SCREEN (the player's character or the car they drive),
whatever that character looks like: never "she did it" or "he did it" about someone else. The chat only talks about things the
viewer can SEE in the clip (you get a frame-by-frame description): never about something that happened before it, and never
about the streamer, a webcam, a stream, chat or Twitch: these are game characters texting about what happened in the game.
No slurs, no sexual content, no real politics. Tapbacks: 2 or 3 messages get one, the punchline gets 2 or 3.
This is a SERIES with a recurring cast. Fans who follow should get rewarded: about one chat in three brings back a running
joke from a previous episode (the cop's unpaid-ticket count goes up, the tourist's stolen list grows, grandma's grudge
against Jason...), in one line, never explained. A new viewer must still get the whole chat without knowing the old ones.
If the last episode ended on a cliffhanger, one early message picks it up in a few words, then the chat moves on to this clip."""
TOOL = {"name": "chat", "description": "The group chat.", "input_schema": {"type": "object", "properties": {
    "hook": {"type": "string", "description": "the on-screen title, stays on top the whole reel: what happened in the clip, "
             "funny and clear, max 40 characters, no spoiler of the punchline, e.g. 'HE STOLE A CAR WITH GRANDMA STILL IN IT'"},
    "poster": {"type": "string", "enum": list(CAST), "description": "who posts the clip in the chat (usually the victim or a witness)"},
    "msgs": {"type": "array", "items": {"type": "object", "properties": {
        "who": {"type": "string", "enum": list(CAST)}, "text": {"type": "string"},
        "taps": {"type": "array", "items": {"type": "string", "enum": TAPS}, "description": "tapbacks on this message, often empty"}},
        "required": ["who", "text", "taps"]}},
    "title": {"type": "string", "description": "starts with 'GTA 6: ', the joke in a few words, max 60 characters"},
    "description": {"type": "string", "description": "1 sentence about what happens in the game. Never mention a streamer, webcam or Twitch"},
    "pinned_comment": {"type": "string", "description": "a question that gets replies"},
    "running_joke": {"type": "string", "description": "for the next episodes: the running joke this chat starts or moves on, in a few words "
                     "with its current number if any (e.g. 'Diaz: Jason owes 13 tickets'), or empty"},
    "cliffhanger": {"type": "string", "description": "usually empty. About one chat in four: a loose end the last message leaves open, "
                    "for the next episode to pick up (e.g. 'grandma is coming to find Jason'), in a few words"}},
    "required": ["hook", "poster", "msgs", "title", "description", "pinned_comment", "running_joke", "cliffhanger"]}}


def load_state():
    st = json.loads(STATE.read_text()) if STATE.exists() else {"count": 0, "used": []}
    st.setdefault("lore", [])                 # the last episodes: number, hook, running joke, cliffhanger
    return st


def lore_text(st):
    """What the writer knows about the last episodes."""
    if not st["lore"]:
        return "This is the first episode of the series."
    lines = [f"EP {x['ep']}: {x['hook']}" + (f" | running joke: {x['joke']}" if x.get("joke") else "")
             + (f" | ended on: {x['cliff']}" if x.get("cliff") else "") for x in st["lore"][-5:]]
    last = st["lore"][-1]
    pick = f"\nThe last episode ended on a cliffhanger: {last['cliff']}. Pick it up early." if last.get("cliff") else ""
    return "Previous episodes:\n" + "\n".join(lines) + pick


def source(days=2, reuse=False):
    """The stream clips we posted in the last 2 days that no chat has used, best first: [(score, topic, clip id, seen entry)].
    Since Nov 30 we post 1 clip a day, so clips the screener approved in the last 3 days but never posted count too."""
    from engine import streamclips
    st = streamclips.load_state()
    used = set() if reuse else set(load_state()["used"])
    cut = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    cands = []
    for p in st["posted"]:
        if p["date"] < cut or p["topic"] in used or "__vs_" in p["topic"] or "__react_" in p["topic"]:
            continue
        tail = p["topic"].split("__")[-1]
        cid = next((k for k in st["seen"] if k[:24].replace("-", "_") == tail), None)
        v = st["seen"].get(cid or "")
        if not v or not v.get("url") or v.get("start") is None or v.get("nudity"):
            continue
        cands.append((v.get("score") or 0, p["topic"], cid, v))
    cut3 = (datetime.now(timezone.utc) - timedelta(days=days + 1)).isoformat()
    for cid, v in st["seen"].items():                      # approved, never posted (the bank)
        key = f"seen__{cid}"
        if (key in used or not v.get("use") or v.get("posted") or v.get("failed") or v.get("final_no") or v.get("nudity") is not False
                or v.get("mined") or not v.get("url") or v.get("start") is None or v.get("at", "") < cut3):
            continue
        cands.append((v.get("score") or 0, key, cid, v))
    return sorted(cands, key=lambda c: -c[0])


def ask(context):
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    msg = client.messages.create(model=CLAUDE_MODEL, max_tokens=1500, system=SYS, tools=[TOOL],
                                 messages=[{"role": "user", "content": f"{context}\nCast: {json.dumps(CAST)}"}])
    return next(b.input for b in msg.content if b.type == "tool_use")


LOOK = {"name": "look", "description": "What the viewer sees.", "input_schema": {"type": "object", "properties": {
    "visible_action": {"type": "boolean", "description": "true only if something clearly happens IN THE GAME that a viewer with the sound "
                       "off would get and find funny or wild (a crash, a fall, a chase, a fight, an explosion, a weird glitch). False if it's "
                       "mostly walking, driving calmly, talking, standing, a menu or loading screen, or if the funny part is only what someone says"},
    "what": {"type": "string", "description": "what happens in the game across the frames, in order, in 2 or 3 plain sentences. Describe "
             "characters and vehicles by what they look like. Ignore any webcam, overlay or chat box"},
    "doer": {"type": "string", "description": "who does the main action, as seen: e.g. 'a man in a green sports car', 'a woman on a dirt bike'"},
    "starts_at": {"type": "integer", "description": "the number of the first frame where the action has started (1 to 5)"}},
    "required": ["visible_action", "what", "doer", "starts_at"]}}


def look(lvl, i0, ie, out, dur):
    """5 frames across the seconds the viewer sees, described by Claude: does something visible happen, and what?"""
    from engine import streamclips
    end = min(ie, dur - 0.3)                               # a frame exactly at the clip's end doesn't exist
    ts = [round(i0 + (end - i0) * k / 4, 2) for k in range(5)]
    fs = streamclips.frames(lvl, ts, out, "look")
    content = [x for i, f in enumerate(fs) for x in ({"type": "text", "text": f"Frame {i + 1} ({ts[i] - i0:.1f} s):"}, streamclips.img(f))]
    content.append({"type": "text", "text": "These frames are the only seconds of this GTA 6 clip a viewer will see, in order. What happens in the game?"})
    r = streamclips.ask(content, LOOK, "You describe GTA 6 gameplay frames plainly and accurately. Never guess at things you can't see.")
    k = min(max(int(r.get("starts_at") or 1), 1), 5) - 1
    return r, ts[k]


def windows(v, dur):
    """The intro (full screen, ends just after the payoff) and the payoff the bubble loops, in source seconds.
    The payoff is the peak when it sits inside the story; otherwise the end of the final pick's trim (it ends on the payoff)."""
    s0, s1 = float(v["start"]), min(float(v["end"]), dur)
    # the trim ends on the payoff; the loudest second is often the streamer yelling before it happens (the canal reel)
    pk = v.get("peak")
    pay = max(s1 - 1.0, float(pk) if pk is not None and float(pk) <= s1 else 0)
    ie = min(s1, pay + 1.0, dur)
    i0 = max(s0, ie - INTRO_MAX)
    i0 = max(0.0, min(i0, ie - INTRO_MIN))
    l0 = max(i0, min(pay - 1.5, ie - LOOP))
    return round(i0, 2), round(ie, 2), round(l0, 2), round(min(ie, l0 + LOOP), 2)


def timed(c, intro):
    """When each message lands: the clip bubble right after the intro, then about 1 s per message, a beat before the punchline."""
    msgs = [{"who": c["poster"], "text": "", "clip": True, "at": round(intro + 0.25, 2), "taps": []}]
    t, prev = intro + 0.25 + 0.9, None
    body = c["msgs"][:7]
    for i, m in enumerate(body):
        if prev:
            t += min(1.6, max(0.85, 0.55 + 0.11 * len(prev["text"].split())))
        last = i == len(body) - 1
        if last:
            t += 0.25
        msgs.append({"who": m["who"], "text": m["text"], "at": round(t, 2), "taps": [x for x in m.get("taps", []) if x in TAPS][:3], "big": last})
        prev = m
    end = round(t + 2.2, 2)
    return msgs, end


def cast_of(c):
    """The faces in the chat's header: the people who text (Jason last), at most 4."""
    order = [c["poster"]] + [m["who"] for m in c["msgs"]]
    out = []
    for k in order:
        if k not in out and k != "jason":
            out.append(k)
    out = out[:3] + (["jason"] if any(m["who"] == "jason" for m in c["msgs"]) else [])
    return out[:4]


def make(dry=False, today=None, test=False):
    from engine import streamclips
    from engine.autoexplain import outro_len
    today = today or datetime.now().date()
    st = load_state()
    name = f"chat__{today:%Y%m%d}__{st['count']}"
    out = MEDIA_DIR / name
    seen = None
    for _, topic, cid, v in (source(7, True) if test and dry else source())[:4]:                     # the best clip where something VISIBLE happens in the seconds we show
        subprocess.run(["rm", "-rf", str(out)])            # a fresh folder: never reuse a half-downloaded clip
        out.mkdir(parents=True, exist_ok=True)
        print(f"      chat about? {v.get('name') or v.get('login')}: {v.get('moment')} ({topic})")
        try:
            lvl = streamclips.download(v["url"], out)
        except Exception:                                  # the streamer deleted the clip: skip it for good
            print("        clip no longer available")
            st["used"] = (st["used"] + [topic])[-100:]
            continue
        info = streamclips.media_info(lvl, v.get("language"))
        i0, ie, l0, l1 = windows(v, info["dur"])
        seen, start = look(lvl, i0, ie, out, info["dur"])
        print(f"        sees: {seen['what']} | action: {seen['visible_action']}")
        if seen["visible_action"]:
            i0 = round(max(i0, min(start - 0.5, ie - INTRO_MIN)), 2)   # skip the dead seconds before the action
            l0 = max(l0, i0)
            break
        st["used"] = (st["used"] + [topic])[-100:]          # nothing to see: never try this clip again
        seen = None
    if not seen:
        if not dry:
            STATE.write_text(json.dumps(st, indent=2))
        raise RuntimeError("no recent clip with a visible moment for a chat")
    intro_dur = round(ie - i0, 2)
    print(f"      intro {i0}-{ie} s, bubble loops {l0}-{l1} s")
    said = " ".join(w["w"] for w in info["words"] if i0 <= w["start"] <= ie)[:500]   # only what the viewer sees and hears
    ep = st["count"] + 1
    c = ask(f"{lore_text(st)}\nThis is EP {ep}.\n\n"
            f"WHAT THE VIEWER SEES (the {intro_dur:.0f} seconds of the clip, frame by frame): {seen['what']}\n"
            f"The one doing it (= Jason in the chat): {seen['doer']}\n"
            f"Words heard in those seconds (the player talking, may be partial): {said}\n"
            "React only to what the viewer sees. Nothing that happened before or after these seconds.")
    print(f"      {SERIES} EP {ep}: {c['hook']}\n        {c['poster']:>8}: [the clip]")
    for m in c["msgs"]:
        print(f"        {m['who']:>8}: {m['text']}  {' '.join(m.get('taps', []))}")
    print(f"      running joke: {c.get('running_joke') or '-'} | cliffhanger: {c.get('cliffhanger') or '-'}")
    if dry:
        return name, None
    info = streamclips.bleep(info, out)
    blurs = []                                                # clips with nudity are never used
    rel = streamclips.publish_src(info, name, 0)
    credit = f"{v.get('name') or v.get('login')} on Twitch"
    intro = streamclips.seg(info, v, rel, credit, i0, ie, blurs=blurs)
    bubble = streamclips.seg(info, v, rel, credit, l0, l1, words=False, blurs=blurs)
    msgs, end = timed(c, intro_dur)
    props = {"hook": c["hook"].upper()[:44], "series": f"{SERIES} · EP {ep}", "cast": cast_of(c), "msgs": msgs, "introDur": intro_dur, "intro": intro, "bubble": bubble,
             "credit": credit, "music": f"music/{random.choice(['chaos.mp3', 'headphonk.mp3'])}", "clock": "9:41",
             "duration": round(end + outro_len(today), 2), "outroAt": end,
             "headA": c["hook"].capitalize(), "pal": "vice"}       # headA/pal: for the cover
    (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
    final = out / "final.mp4"
    try:
        subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdChat", str(final), f"--props={out / 'props.json'}",
                        "--codec=h264", "--crf=16", "--image-format=png"], cwd=VIDEO_DIR, check=True)
    finally:
        (PUBLIC / rel).unlink(missing_ok=True)
    faults = streamclips.free_checks(final, props["duration"])
    if streamclips.still_exposed(final, props["duration"], out):   # the safety net: any nudity fails the reel
        faults.append("nudity in the reel")
    if faults:
        raise RuntimeError(f"chat reel failed its checks: {'; '.join(faults)}")
    login = v.get("login") or ""
    (out / "upload.json").write_text(json.dumps({
        "topic": name, "title": c["title"], "pinned_comment": c["pinned_comment"], "file": str(final),
        "description": f"{c['description']}\n\nThe texts are made up.\n🎥 {credit}: https://twitch.tv/{login}\nOriginal clip: {v['url']}"},
        indent=2, ensure_ascii=False))
    st["count"] += 1
    st["used"] = (st["used"] + [topic])[-100:]
    st["lore"] = (st["lore"] + [{"ep": ep, "hook": c["hook"], "joke": c.get("running_joke", ""), "cliff": c.get("cliffhanger", "")}])[-10:]
    STATE.write_text(json.dumps(st, indent=2))
    return name, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--test", action="store_true", help="with --dry: any clip from the last 7 days, used or not")
    a = ap.parse_args()
    print(make(a.dry, test=a.test))
