"""The start, the end and the like button around a finished video (Dec 30 2026): GTA Evolution and the streamer clips. Look: video/src/ed/Wrap.tsx.
The video itself is never touched, so any new start or end works on every reel in stock."""
import itertools
import json
import shutil
import subprocess

from config import ROOT
from engine import gemvoice

VIDEO = ROOT / "video"
PUBLIC = VIDEO / "public"
IN, HOLD, OUT = 0.2, 0.08, 0.22                                               # the stripes (FAST in Wrap.tsx)
# GTA Evolution: how each theme reads in "who has the best ...?" when its label doesn't fit, and full questions for some
BEST = {"fivestar": "cop chaos", "army": "army fight", "carjack": "car theft", "melee": "bat fights", "roadkill": "crash physics", "massacre": "chaos", "driving": "driving",
        "headlights": "headlights", "gasstation": "gas station boom", "night": "night city", "police": "cop cars", "industrial": "docks and factories"}
ASK = {"explosion": ["which", "explosion", "is best?"], "sky": ["which", "sky looks", "real?"], "water": ["which", "water looks", "real?"], "ocean": ["which", "ocean looks", "real?"],
       "rain": ["which", "rain looks", "real?"], "molotov": ["which", "fire looks", "real?"], "tank": ["which tank", "would you", "drive?"], "crowd": ["which city", "feels", "alive?"]}
SURVIVE = {"chase", "explosion", "shootout", "fivestar", "rocket", "tank", "pileup", "grenade", "c4", "driveby", "gunship", "sniper", "gangwar", "gasstation", "army", "minigun",
           "molotov", "crash", "thunder"}


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def length(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True, check=True).stdout.strip())


def evo_words(key, label):
    title = ASK.get(key) or ["who has", "the best", f"{BEST.get(key, label.lower())}?"]
    return title, (["which one", "would you", "survive?"] if key in SURVIVE else ["which one", "do you", "pick?"])


def wrap(body, out, header, header_w, title, end, badges=(), face=None, credit=None, like=True, like_x=390, like_y=1420, voice=True, tag="wrap", plain=None, scale=1, still=None):
    """still: only a picture of the start, no video. plain: a second file without the like button (Facebook shows posts that ask for likes to fewer people). body: the finished video. badges: [(picture file, [name lines])]. face: a picture file. Returns the seconds of the whole reel."""
    from engine import narrate
    pub = PUBLIC / "clips"
    pub.mkdir(parents=True, exist_ok=True)
    mine = []

    def put(src, name):
        dst = pub / f"{tag}_{name}"
        subprocess.run(["cp", str(src), str(dst)], check=True)
        mine.append(dst)
        return f"clips/{dst.name}"

    d = length(body)
    for name, at in (("first.jpg", 0.1), ("last.jpg", max(0, d - 0.15))):
        ff("-ss", f"{at:.2f}", "-i", body, "-frames:v", "1", "-q:v", "3", pub / f"{tag}_{name}")
        mine.append(pub / f"{tag}_{name}")
    say, clips = [], []
    if voice:
        try:
            say = gemvoice.read([(" ".join(title).capitalize(), "fast, excited, like a hype sports announcer"), (" ".join(end).capitalize(), "playful, daring the viewer")])
        except Exception as e:                                                # never blocks a post: the free voice reads it instead
            print(f"      Google voice failed ({str(e)[:200]}), the free voice reads it")
            try:
                say = [gemvoice.trim(narrate.speak(" ".join(x).capitalize())[0]) for x in (title, end)]
            except Exception as e2:
                print(f"      no voice ({str(e2)[:120]})")
    cut_in, e_len = 1.0, 0.0
    if say:
        a = gemvoice.fit(say[0], 1.35)
        clips.append((0.04, a))
        cut_in = round(min(1.7, max(1.0, len(a) / gemvoice.SR)), 2)
        e_len = len(say[1]) / gemvoice.SR
    body_at = round(cut_in + IN + HOLD / 2, 3)
    cut_out = round(body_at + d - IN - HOLD / 2, 2)                           # the last bit plays under the stripes coming in
    end_at = cut_out + IN + HOLD / 2
    total = round(end_at + max(1.9, e_len + 0.55), 2)
    if say:
        clips.append((end_at + 0.12, say[1]))
    props = {"header": header, "headerW": header_w, "title": title, "end": end, "badges": [{"src": put(f, f"b{i}.jpg"), "name": n} for i, (f, n) in enumerate(badges)],
             "face": put(face, "face.jpg") if face else None, "credit": credit, "first": f"clips/{tag}_first.jpg", "last": f"clips/{tag}_last.jpg", "body": put(body, "body.mp4"),
             "bodyAt": body_at, "bodyDur": d, "cutIn": cut_in, "cutOut": cut_out, "duration": total, "likeAt": round(body_at + d * 0.45, 2) if like else None, "likeX": like_x,
             "likeY": like_y, "voice": narrate.place(clips, total, tag) if clips else None, "sound": 1}
    p = out.with_suffix(".json")
    p.write_text(json.dumps(props, indent=1, ensure_ascii=False))
    try:
        if still:
            subprocess.run(["npx", "remotion", "still", "src/index.ts", "EdWrap", str(still), f"--props={p}", "--frame=18", "--log=error"], cwd=VIDEO, check=True)
            return total
        for f in [out] + ([plain] if plain and like else []):
            if f == plain:
                p.write_text(json.dumps({**props, "likeAt": None}, indent=1, ensure_ascii=False))
            subprocess.run(["npx", "remotion", "render", "src/index.ts", "EdWrap", str(f), f"--props={p}", "--codec=h264", "--crf=17", "--image-format=jpeg", "--jpeg-quality=95",
                            f"--scale={scale}", "--log=error"], cwd=VIDEO, check=True)
    finally:
        for f in mine:
            f.unlink(missing_ok=True)
    return total


def lines(text, most=3):
    """A short title in 1 to 3 lines, as even as they can be."""
    w = text.lower().split()
    best = None
    for n in range(1, min(most, len(w)) + 1):
        for cut in itertools.combinations(range(1, len(w)), n - 1):
            e = [0, *cut, len(w)]
            ls = [" ".join(w[a:b]) for a, b in zip(e, e[1:])]
            size = min(800 / max(len(x) for x in ls) / 0.42, 480 / (n * 0.96))      # how big the letters get in the title's box
            if best is None or size > best[0]:
                best = (size, ls)
    return best[1]


CLIP_END = [["what would", "you do?"], ["would you", "survive this?"], ["whose fault", "was that?"], ["did you see", "that coming?"]]


def clip(body, out, hook, credit, src=None, card=None, at=0.0, **kw):
    """A streamer clip: its hook as the title, the streamer's face cut out of the clip when there's a webcam, and the name."""
    face = None
    if src and card:
        face = out.with_name("face.jpg")
        ff("-ss", f"{at:.2f}", "-i", src, "-frames:v", "1", "-vf", f"crop=iw*{card['w']}:ih*{card['h']}:iw*{card['x']}:ih*{card['y']},scale=480:480", "-q:v", "3", face)
    return wrap(body, out, "Grand Theft Auto 6", 790, lines(hook), CLIP_END[sum(map(ord, hook)) % len(CLIP_END)], face=face, credit=credit, like_x=520, like_y=1435, **kw)


# the heroes in the bubble of each game (Dec 30: from the pictures Yaz picked), video/public/heroes/
HEROES = {"GTA 6": "gta6", "GTA 5": "gta5", "GTA 4": "gta4", "GTA San Andreas": "sa", "GTA Vice City": "vc", "GTA 3": "gta3"}


def hero(game, out):
    """The game's heroes as one square picture, or False when there is none."""
    f = PUBLIC / "heroes" / f"{HEROES.get(game)}.jpg"
    if f.exists():
        shutil.copy(f, out)
    return f.exists()


def evo(body, out, key, label, games, **kw):
    """GTA Evolution: the hero of each game. A face is missing: a picture of the game cut out of its own panel."""
    from engine.evolution import GAMES, layout
    title, end = evo_words(key, label)
    t, badges = length(body) * 0.5, []
    for i, (g, (top, h)) in enumerate(zip(games, layout(len(games)))):
        f = out.with_name(f"{out.stem}_g{i}.jpg")
        z = 330
        if not hero(g, f):
            ff("-ss", f"{t:.2f}", "-i", body, "-frames:v", "1", "-vf", f"crop={z}:{z}:560:{top + h - z - 12}", "-q:v", "3", f)
        name = GAMES[g][2]
        badges.append((f, name.split(" ") if " " in name else [name]))
    try:
        return wrap(body, out, "GTA Evolution", 600, title, end, badges=badges, tag=out.stem, **kw)
    finally:
        for f, _ in badges:
            f.unlink(missing_ok=True)
