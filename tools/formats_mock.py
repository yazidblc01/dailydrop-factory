"""Test reels for the new GTA 6 formats (Dec 23 2026). Runs on the Mac; posts nothing, changes no state.

    1. Leonida Confessions   a first-person confession by a Vice City local, read by the narrator over full-screen gameplay
    2. Would You Rather      3 rounds of two Leonida choices, a 4-second countdown each, "comment A or B"
    3. Lucia & Jason drama   a relationship-drama text story (the story engine), ending on a Part 1 cliffhanger

    python -m tools.formats_mock                       all 3 -> media/formats_mock/
    python -m tools.formats_mock --only confession     one of: confession, choice, drama
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from config import DATA_DIR, MEDIA_DIR

ROOT = Path(__file__).resolve().parent.parent
OUT = MEDIA_DIR / "formats_mock"
RULES = ("GTA 6 (Vice City, Leonida), no story spoilers past the opening of the game, no sex, no drugs, no graphic violence, nothing a "
         "13-year-old shouldn't see. Never use em dashes. Plain words, written to be spoken.")


def claude(prompt, tokens=1500):
    from engine import autoexplain as ax
    r = ax.client().messages.create(model=ax.CLAUDE_MODEL, max_tokens=tokens, messages=[{"role": "user", "content": prompt}])
    return ax.parse_json(ax.text_of(r))


def render(props, name):
    from engine.render import VIDEO_DIR
    f = OUT / f"{name}.json"
    f.write_text(json.dumps(props, ensure_ascii=False))
    mp4 = OUT / f"{name}.mp4"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdTale", str(mp4), f"--props={f.resolve()}", "--codec=h264", "--crf=18"],
                   cwd=VIDEO_DIR, check=True)
    print(f"   -> {mp4}")


def gameplay(props, key):
    from engine import gameplay as g
    g.attach(props, key)
    props.pop("gpStyle", None)


def music(name):
    from engine import music as m
    x = m.pick("fun", name)
    return f"music/{x}" if x else None


def confession():
    from engine import narrate, racevoice
    c = claude("Write one LEONIDA CONFESSIONS post for a vertical video: a first-person confession by a fictional Vice City or Leonida local, "
               "in the style of the best storytime videos (relationship drama, revenge, petty, a little creepy). Jason and Lucia may appear as "
               f"side characters. A strange situation in the first sentence, stakes that rise, a twist at the end. {RULES}\n"
               'JSON only: {"user": "an online handle, lowercase, e.g. vicebeach_mom", "title": "the post title, the hook, max 70 characters", '
               '"lines": ["6 to 8 short spoken sentences, 85 to 110 words in all, the story"], "ask": "a closing question to the viewer, max 10 words"}')
    name = f"confession_{datetime.now():%H%M%S}"
    clips, subs, t = [], [], 0.3
    a, sr = narrate.speak(c["title"])
    clips.append((t, a)); t += len(a) / sr + 0.5
    card_end = t
    for line in c["lines"] + [c["ask"]]:
        a, sr = narrate.speak(line)
        clips.append((t, a)); subs += racevoice.chunks(t, len(a) / sr, line, words=3)
        t += len(a) / sr + 0.2
    out_at = round(t + 0.6, 2)
    props = {"mode": "confession", "voice": narrate.place(clips, out_at + 1.6, name), "music": music(name), "subs": subs,
             "card": {"user": c["user"], "title": c["title"]}, "cardEnd": round(card_end, 2), "pill": "LEONIDA CONFESSIONS",
             "outroAt": out_at, "duration": round(out_at + 1.6, 2)}
    gameplay(props, name)
    print(f"   {c['title']}\n   " + " ".join(c["lines"]))
    render(props, "1_confession")


def choice():
    from engine import narrate
    c = claude("Write 3 rounds of WOULD YOU RATHER set in GTA 6's world (Vice City, Leonida, its places, cars, characters, everyday life there). "
               "Each round: two options that are both tempting or both painful, so people argue in the comments. Concrete and funny, not violent. "
               f"{RULES}\n"
               'JSON only: {"rounds": [{"a": "option A, max 55 characters", "b": "option B, max 55 characters"}]}')
    name = f"choice_{datetime.now():%H%M%S}"
    clips, rounds, t = [], [], 0.6
    a, sr = narrate.speak("Would you rather? Leonida edition.")
    clips.append((0.3, a)); t = 0.3 + len(a) / sr + 0.3
    for r in c["rounds"][:3]:
        line = f"Would you rather {r['a'].rstrip('.?!')}, or {r['b'].rstrip('.?!')}?"
        a, sr = narrate.speak(line)
        clips.append((t + 0.3, a))
        cd = t + 0.3 + len(a) / sr + 0.2
        rounds.append({"a": r["a"], "b": r["b"], "start": round(t, 2), "cd": round(cd, 2), "end": round(cd + 4 + 1.2, 2)})
        t = cd + 4 + 1.2
    out_at = round(t, 2)
    props = {"mode": "choice", "voice": narrate.place(clips, out_at + 1.6, name), "music": music(name), "subs": [], "rounds": rounds,
             "pill": "WOULD YOU RATHER", "outroAt": out_at, "duration": round(out_at + 1.6, 2)}
    gameplay(props, name)
    for r in rounds:
        print(f"   A: {r['a']}   B: {r['b']}")
    render(props, "2_would_you_rather")


def drama():
    from engine import vicestory as vs
    cast = vs.CASTS[0]
    content = ("Write this one as RELATIONSHIP DRAMA, the most viral kind of text story: Lucia (the phone owner) thinks she caught Jason "
               "texting someone else (the 'wrong person' text or a suspicious name in his phone). It escalates with real tension and jokes, each "
               "reveal flips it, and it ENDS ON A CLIFFHANGER for Part 2 (the last message raises a new question, unresolved). The title starts "
               "with 'Part 1: '. " + RULES)
    st = vs.load_state()
    plan = vs.plan_story(cast, st)
    c = vs.ask(vs.SYS, vs.TOOL, vs.brief(cast, st, None, None, plan, False) + "\n\n" + content, vs.WRITER)
    name = f"story__mock_drama_{datetime.now():%H%M%S}"
    _, final = vs.make(mock=True, story=c, cast=cast, name=name)
    shutil.copy(final, OUT / "3_drama_part1.mp4")
    print(f"   {c['title']}\n   -> {OUT / '3_drama_part1.mp4'}")


def main():
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=["confession", "choice", "drama"])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    snap = Path(tempfile.mkdtemp()) / "data"
    shutil.copytree(DATA_DIR, snap)                      # bank pieces get marked as used: put data/ back afterwards
    try:
        for k in a.only or ["confession", "choice", "drama"]:
            print(f"== {k}", flush=True)
            try:
                {"confession": confession, "choice": choice, "drama": drama}[k]()
            except Exception as e:
                print(f"   {k} failed: {e}", flush=True)
    finally:
        shutil.rmtree(DATA_DIR); shutil.copytree(snap, DATA_DIR)
    print(f"done. open {OUT}")


if __name__ == "__main__":
    sys.exit(main())
