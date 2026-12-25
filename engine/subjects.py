"""Never the same subject twice, in any format (Dec 23 2026, a hard rule).

engine/norepeat.py blocks exact repeats inside one format (the same theme, title or story). This adds the subject layer:
every reel saves a one-line subject ("GTA V's sales vs every other GTA"), and before a new reel renders, Haiku compares its
subject with every past one, whatever the format (a GTA series episode can't redo a money reel's subject, a reworded explainer
can't redo an old one, a story can't redo an old premise). Same subject: the format picks another topic.

data/subjects.json: {"subjects": ["format | subject", ...]}, seeded once from every post's title (data/posts.json) and the
stories' premises (norepeat vicestory). Kept in the repo by the workflows (save_state unions the list).
If the check itself fails (no key, API down) the reel goes ahead: the exact-repeat layer still holds.

    python -m engine.subjects "Every GTA price in today's money"     check one subject (prints the match, if any)
"""
import json
import re
import sys

from config import DATA_DIR

FILE = DATA_DIR / "subjects.json"
ASK = ("You keep a short-video channel from repeating itself. Below are the subjects of every reel already posted, then a NEW one.\n"
       "Is the NEW reel about the same subject as any past reel? Same subject = the same core fact, comparison, ranking, place or story "
       "premise, even if worded differently, in another format, or from a slightly different angle (e.g. 'GTA V sold almost as much as every "
       "other GTA' and 'copies sold per GTA game' are the same; 'GTA 6's Keys vs the real Keys' and 'Key West is 90 miles from Cuba' are the "
       "same). Different = a genuinely different fact or question about a related topic (e.g. 'GTA radio stations' vs 'GTA sales').\n"
       'Answer with JSON only: {"same": true or false, "match": "the past subject it repeats, or empty"}\n\nPAST:\n')


def load():
    if FILE.exists():
        return json.loads(FILE.read_text())
    return seed()


def seed():
    subs = []
    try:
        posts = json.loads((DATA_DIR / "posts.json").read_text())
        for topic, p in posts.items():
            t = re.sub(r"^GTA 6:\s*", "", (p or {}).get("title", "")).strip()
            if t:
                subs.append(f"{topic.split('__')[0]} | {t}")
    except Exception:
        pass
    try:
        from engine import norepeat
        v = norepeat.load().get("vicestory", [])
        subs += [f"story | {s}" for s in v if len(s) > 60]          # the premises (the long entries), not the titles
        subs += [f"explain | {s}" for s in norepeat.load().get("explain", []) if " " in s]
    except Exception:
        pass
    st = {"subjects": list(dict.fromkeys(subs))}
    FILE.write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n")
    return st


def add(fmt, subject):
    st = load()
    line = f"{fmt} | {subject.strip()}"[:400]
    if line not in st["subjects"]:
        st["subjects"].append(line)
        FILE.write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n")


def repeat(subject, fmt=""):
    """The past subject this one repeats, or "" (also "" when the check can't run)."""
    past = load()["subjects"]
    if not past:
        return ""
    try:
        from engine.autoexplain import quick, text_of
        r = quick([{"role": "user", "content": ASK + "\n".join(past[-1500:]) + f"\n\nNEW ({fmt}): {subject}"}], max_tokens=200)
        txt = text_of(r)
        v = json.JSONDecoder().raw_decode(txt[txt.index("{"):])[0] if "{" in txt else {}     # the first object: text after it is ignored
        if v.get("same"):
            print(f"      same subject as: {v.get('match', '')[:120]}")
            return v.get("match") or "a past reel"
    except Exception as e:
        print(f"      subject check skipped ({e})")
    return ""


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    if len(sys.argv) > 1:
        print(repeat(" ".join(sys.argv[1:])) or "new subject")
    else:
        print(f"{len(load()['subjects'])} subjects on file")
