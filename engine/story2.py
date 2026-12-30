"""A Vice City Story in the new look (live from Dec 30 2026): video/src/ed/ViceStory2.tsx, acted by the Google voices (engine/gemvoice.py), each
character with its own (data/voices.json; a missing one is made on the spot from tools/voices.py). A story carries a "v2" part: hook and end
question (up to 3 short lines each), and scenes of messages with how each line is said. Google down: the free voices read it.
Anything else wrong: engine/vicestory.py posts the story in the old look."""
import json
import os
import re
import subprocess

import numpy as np

from engine import gemvoice, narrate
from engine.render import PUBLIC, VIDEO_DIR

SR = gemvoice.SR
PICKED = {"Jason": "Jason 3", "Lucia": "Lucia 2"}                              # his picks (Dec 30), the others have one voice each
CUT, SWAP = 0.94, 0.47                                                         # one stripes transition, and when the picture changes under it
GAP, GAP_HIT = 0.30, 0.8                                                       # silence after a line, and after a big moment
PIECE = 18                                                                     # seconds of one background piece (tools/gameplay_bank.py)
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\uFE0F\u200D]")
KEEP = {"TV", "GTA", "ATM", "DJ", "OK", "I"}


def spoken(m):
    """The words the voice says: no emoji, no all caps (it would spell them), always a mark at the end."""
    t = m.get("say") or EMOJI.sub("", m["text"])
    t = re.sub(r"\b[A-Z]{2,}(?:'[A-Z]+)?\b", lambda x: x.group(0) if x.group(0) in KEEP else x.group(0).lower(), t).strip(" .") + ("" if t.rstrip()[-1:] not in "." else ".")
    t = re.sub(r"\bI'(M|LL|VE|D)\b", lambda x: x.group(0)[:2] + x.group(1).lower(), t)
    t = re.sub(r"\?{2,}", "?", t)
    if t and t[-1] not in ".?!\"":
        ask = re.search(r"(?:^|[.?!] )(?:(?:so|honey|and|oh|then|wait)[, ]+)?(who|whose|what|what's|where|when|why|how|how's|is|are|did|do|does|can|which|who's)\b[^.?!]*$", t, re.I)
        t += "?" if ask else "!" if re.search(r"shout|scream|yell|excited|amazed", m.get("how", "")) else "."
    t = re.sub(r"\bi\b", "I", t)
    return re.sub(r"(^|[.?!]\s+)([a-z])", lambda x: x.group(1) + x.group(2).upper(), t)


def ensure(names):
    """{character: voice id}, making the missing ones."""
    from tools import voices
    have, out = voices.load(), {}
    for n in names:
        v = PICKED.get(n, n)
        if v not in have:
            if v not in voices.CAST:
                raise RuntimeError(f"no voice described for {n} (tools/voices.py)")
            voices.OUT.mkdir(parents=True, exist_ok=True)
            print(f"      making a voice for {n}...", flush=True)
            voices.design(v, os.environ["GEMINI_API_KEY"], have)
        out[n] = have[v]["id"]
    return out


def flat(lines, sex, host=False, nth=0):
    """The free voices: not acted, always there. nth: another voice for each person."""
    v, sp = ("am_fenrir", 1.1) if host else (("af_bella", "af_sarah", "af_nicole", "bf_emma")[nth % 4], 1.05) if sex == "female" else (("am_puck", "am_michael", "am_eric", "am_liam")[nth % 4], 1.05)
    return [gemvoice.trim(narrate.model().create(narrate.sayable(t), voice=v, speed=sp, lang="en-us")[0]) for t, _ in lines]


def quick(a, normal):
    """Texting pace (Dec 30: a 40 s story came out at 59): a slow line goes up to 1.45 times faster, same pitch, never faster than 1.15 times a normal reading."""
    k = min(1.45, len(a) / (normal * 1.15))
    if k <= 1.03:
        return a
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={k:.3f}", "-f", "f32le", "-"],
                         input=np.asarray(a, dtype=np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32)


def act(lines, voice, sex, host=False, nth=0):
    """[(words, how)] -> one recording per line. A cut that can't be right (a line far too short or long) is asked again once."""
    plain = flat(lines, sex, host, nth)
    for turn in range(2):
        try:
            got = gemvoice.read(lines, voice)
            k = np.array([len(a) / len(b) for a, b in zip(got, plain)])
            usual = float(np.median(k))                                       # Dec 30: a slow talker (Brian) is fine, one line far off HIS pace is not
            late = np.array([(len(a) - usual * len(b)) / SR for a, b in zip(got, plain)])
            if usual < 6 and (k > 0.3 * usual).all() and not ((k > 3 * usual) & (late > 1.2)).any():
                return [quick(a, len(b)) for a, b in zip(got, plain)] if not host else got
            why = f"a line came out {k.min():.1f} to {k.max():.1f} times its length (usually {usual:.1f})"
        except Exception as e:
            why = str(e)[:300]
        print(f"      Google voice, try {turn + 1}: {why}", flush=True)
    return plain


def sexes(cast):
    from tools.voices import CAST
    return [CAST.get(n, ("male",))[0] for n in people(cast)]


def people(cast):
    """Everyone in the chat, the phone's owner first. A group chat has more than one other person."""
    return [cast["me"], *(cast.get("others") or [cast["them"]])]


def who(m, cast):
    return cast["me"] if m["me"] else m.get("who") or cast["them"]


def voices(v2, cast):
    """Every line of the story in order, the hook first and the end question last. Returns (recordings, acted by Google or not)."""
    L = [m for s in v2["scenes"] for m in s["msgs"]]
    sex = sexes(cast)
    try:
        ids = ensure(people(cast))
    except Exception as e:
        print(f"      no Google voices ({str(e)[:300]}), the free ones read it", flush=True)
        ids = None
    out = {}
    for k, name in enumerate(people(cast)):
        mine = [i for i, m in enumerate(L) if who(m, cast) == name]
        lines = [(spoken(L[i]), (L[i].get("how") or "natural, reacting to the last line") + ", quick" if "slow" not in (L[i].get("how") or "") else L[i]["how"]) for i in mine]
        nth = sex[:k].count(sex[k])
        got = act(lines, {"voice": ids[name]}, sex[k], nth=nth) if ids else flat(lines, sex[k], nth=nth)
        out.update(zip(mine, got))
    ask = [(" ".join(v2["hook"]), "dramatic, playful storyteller"), (" ".join(v2["end"]), "playful, teasing the viewer")]
    ask = [(spoken({"text": t if t[-1] in "?!." else t + "!"}), h) for t, h in ask]
    host = act(ask, gemvoice.HOST, "male", True) if ids else flat(ask, "male", True)
    return [host[0]] + [out[i] for i in range(len(L))] + [host[1]], bool(ids)


def face(name, tag):
    """The contact picture; without one, the grey initials an iPhone shows."""
    from engine.vicestory import avatar
    a = avatar(name)
    if a:
        return a, None
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (512, 512))
    d = ImageDraw.Draw(im)
    for y in range(512):
        d.line((0, y, 512, y), fill=tuple(int(p + (q - p) * y / 511) for p, q in zip((166, 171, 186), (124, 129, 146))))
    f = ImageFont.truetype(str(PUBLIC / "fonts" / "ranchers-latin-400-normal.ttf"), 250) if (PUBLIC / "fonts" / "ranchers-latin-400-normal.ttf").exists() else ImageFont.load_default(230)
    d.text((256, 262), "".join(w[0] for w in re.findall(r"[A-Za-z]+", name))[:2].upper(), font=f, fill="white", anchor="mm")
    rel = f"clips/{tag}_face.jpg"
    (PUBLIC / "clips").mkdir(parents=True, exist_ok=True)
    im.save(PUBLIC / rel, quality=93)
    return rel, PUBLIC / rel


def lay(v2, cast, takes, tag, faces):
    """Every time in the video comes from how long the voices take."""
    clips, msgs, cuts, takes = [], [], [], list(takes)
    a = takes.pop(0)
    clips.append((0.08, a))
    chat = round(0.08 + len(a) / SR + 0.12, 2)
    t, hits = chat + 0.4, []
    for s, scene in enumerate(v2["scenes"]):
        if s:
            cuts.append({"at": round(t, 2), "label": scene.get("label") or "Later"})
            t += CUT + 0.1
        for m in scene["msgs"]:
            a = takes.pop(0)
            n = len(a) / SR
            msgs.append({"me": bool(m["me"]), "text": m["text"], "hit": bool(m.get("hit")), "who": who(m, cast), "at": round(t, 2), "len": round(n, 2), "scene": s})
            clips.append((t + 0.05, a))
            t += n + 0.05 + (GAP_HIT if m.get("hit") else GAP)
            if m.get("hit"):
                hits.append(round(t - 0.4, 2))
    end = round(t + 0.1, 2)
    a = takes.pop(0)
    clips.append((end + 0.15, a))
    dur = round(end + max(2.6, len(a) / SR + 0.8), 2)
    free = [h for h in hits if h >= 9 and h < end - 2.5 and not any(c["at"] - 2.4 < h < c["at"] + CUT for c in cuts)]
    return {"hook": v2["hook"], "cast": [*faces[1:], faces[0]], "chatAt": chat, "end": v2["end"], "endAt": end,
            "group": [{"name": n, "src": f} for n, f in zip(people(cast)[1:], faces[1:])] if cast.get("group") else None, "contact": cast.get("group") or cast["them"] + (" ❤️" if {cast["me"], cast["them"]} == {"Jason", "Lucia"} else ""),
            "avThem": faces[1], "unread": str(2 + sum(map(ord, tag)) % 7), "stamps": [s.get("stamp", "") for s in v2["scenes"]], "msgs": msgs, "cuts": cuts,
            "likeAt": free[0] if free else None, "voice": narrate.place(clips, dur, tag), "duration": dur}


def check(v2, cast):
    """The shape the video needs. Raises when something is off."""
    L = [m for s in v2["scenes"] for m in s["msgs"]]
    if not 1 <= len(v2["hook"]) <= 3 or not 1 <= len(v2["end"]) <= 3 or not 1 <= len(v2["scenes"]) <= 3 or not 14 <= len(L) <= 34:
        raise RuntimeError(f"story shape: {len(v2['hook'])} hook lines, {len(v2['end'])} end lines, {len(v2['scenes'])} scenes, {len(L)} messages")
    if {who(m, cast) for m in L} != set(people(cast)) or any(not spoken(m) for m in L):
        raise RuntimeError("story shape: someone never talks, or an empty line")


def render(out, name, cast, v2, st, title, music=None):
    """final.mp4, final_facebook.mp4 (no like button: Facebook shows posts asking for likes to fewer people) and props.json in out.
    Returns (seconds, credits, background keys)."""
    from engine import vicestory
    check(v2, cast)
    takes, acted = voices(v2, cast)
    mine = []
    try:
        faces = []
        for i, k in enumerate(people(cast)):
            rel, f = face(k, f"{name}_{i}")
            faces.append(rel)
            mine += [f] if f else []
        p = lay(v2, cast, takes, name, faces)
        mine.append(PUBLIC / p["voice"])
        dur = p["duration"]
        print(f"      new look: {dur:.0f} s, {'Google' if acted else 'free'} voices, first big joke at {next((m['at'] for m in p['msgs'] if m['hit']), 0):.0f} s", flush=True)
        bg, credits, keys = vicestory.background(out, dur + PIECE, st)
        (PUBLIC / "clips").mkdir(parents=True, exist_ok=True)
        at = [0.0] + [round(c["at"] + SWAP, 2) for c in p["cuts"]]
        p["bgs"], start = [], 0.0
        for i, a in enumerate(at):                                             # another place in the game after each jump in the story
            n = (at[i + 1] if i + 1 < len(at) else dur) - a + 0.5
            rel = f"clips/{name}_bg{i}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-ss", f"{start:.2f}", "-i", str(bg), "-t", f"{n:.2f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                            "-pix_fmt", "yuv420p", str(PUBLIC / rel)], check=True)
            mine.append(PUBLIC / rel)
            p["bgs"].append({"src": rel, "at": a})
            start = PIECE * int(np.ceil((start + n) / PIECE)) if len(at) < 3 else start + n
        p["music"] = f"music/{music}" if music else None
        f = out / "story.json"
        for dst, like in ((out / "final.mp4", p["likeAt"]), (out / "final_facebook.mp4", None)):
            f.write_text(json.dumps({**p, "likeAt": like}, indent=1, ensure_ascii=False))
            subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdViceStory2", str(dst), f"--props={f}", "--codec=h264", "--crf=18", "--image-format=jpeg", "--log=error"],
                           cwd=VIDEO_DIR, check=True)
        (out / "props.json").write_text(json.dumps({"wrap": True, "headA": title, "pal": "vice", "v2": {**p}}, indent=1, ensure_ascii=False))
        return dur, credits, keys
    finally:
        for x in mine:
            x.unlink(missing_ok=True)


TOOL = {"name": "story", "description": "The same story, ready to be acted.", "input_schema": {"type": "object", "properties": {
    "hook": {"type": "array", "items": {"type": "string"}, "description": "The mystery as a tiny title in 2 or 3 lines, at most 14 letters a line, lowercase, never gives away the ending: ['who stole', \"jason's\", 'chips?']"},
    "end": {"type": "array", "items": {"type": "string"}, "description": "A fun question to the viewer in 2 or 3 lines, at most 14 letters a line, lowercase: ['who steals', 'chips at', 'your house?']"},
    "scenes": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "object", "properties": {
        "stamp": {"type": "string", "description": "When, like an iPhone: 'Mon 2:14 AM'"},
        "label": {"type": "string", "description": "The jump to this scene, at most 13 letters: 'Night 2', '5 min later', 'Uh oh'. Empty for the first scene."},
        "msgs": {"type": "array", "items": {"type": "object", "properties": {
            "me": {"type": "boolean"}, "text": {"type": "string"}, "hit": {"type": "boolean", "description": "a big joke or reveal, 2 or 3 per scene"},
            "how": {"type": "string", "description": "how the actor says it, 2 to 5 words: 'whispering, scared'"}}, "required": ["me", "text", "hit", "how"]}}},
        "required": ["stamp", "label", "msgs"]}}}, "required": ["hook", "end", "scenes"]}}


def adapt(c, cast):
    """A story written the old way, turned into the new shape."""
    from engine import vicestory as V
    story = "\n".join(f"{'ME (' + cast['me'] + ')' if m['me'] else cast['them']}: {m['text']}" for m in c["msgs"])
    v2 = V.ask("You turn a funny text conversation into a short video for kids that voice actors perform. Same story, same jokes, same ending. Very simple words, every text at most 9 words. "
               "22 to 28 texts in total, split in 2 scenes where time jumps. The first big joke is text 3 or 4. Cut anything that isn't funny or needed. No em dashes.",
               TOOL, f"Title: {c['title']}\nSecret: {c['secret']}\nMe = {cast['me']} (blue), the other one = {cast['them']}.\n\n{story}", V.WRITER)
    check(v2, cast)
    return v2
