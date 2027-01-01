"""A Vice City Story: one text conversation that tells a story, Textify style, over GTA 6 gameplay.

Dec 7, 2026: replaces the Vice City group chat (engine/vicechat.py). The chat reacted to a stream clip, so the clip and the
texts had to match, and too often they didn't. Here the texts ARE the story and the gameplay is only background motion,
like Textify's kart footage (2.4M views on a 59 s bully story): nothing has to match, so nothing can mismatch.

The reel (video/src/ed/ViceStory.tsx), 1080x1920, about 55 to 60 s:
  the wordmark on top     the two people in the story, in a brush script on sunset stripes ("Jason & Lucia"), and
                          "A VICE CITY STORY" under it on every episode (the series brand)
  the iMessage window     the phone owner's texts in blue, the other person's in gray; pages of 4 to 6 messages that clear
                          like a new screen; about 1.4 s per message, a pause before each reveal
  the background          2 to 4 GTA 6 stream clips that pass a clean check (no face, chat or subtitles), full width, muted
  sound                   music under it, a sent / received sound per message, a hit on each reveal

Jan 1 2027: every story is written ahead by Claude in the chat and waits in data/vicestory_ready.json. The automatic writer (Opus, about
$25 a month) is removed. No story left: a GTA Evolution reel posts instead (engine/waited.py), with a Telegram message.

Casts: 26 real GTA 6 pairs, spoiler-free. Jason & Lucia every other episode, the others take turns in between.

    python -m engine.vicestory --dry      prints the next story, nothing rendered
    python -m engine.vicestory            renders media/story__<date>__<n>/final.mp4 for review (state not saved, not posted)
"""
import argparse
import json
import random
import re
import subprocess
from datetime import datetime

from config import DATA_DIR, MEDIA_DIR
from engine.render import PUBLIC, VIDEO_DIR

STATE = DATA_DIR / "vicestory.json"
READY = DATA_DIR / "vicestory_ready.json"   # written by hand, posted first, in order
HOLD = 2.6                          # seconds on the last message before the outro

# whose phone it is ("me", the blue texts), who they text (the header), how each one talks, and real details of their life.
# Dec 9 2026: real GTA 6 characters only (Rockstar's cast, game out Nov 19 2026). SPOILER RULE: only who they are and
# their early-game, side-activity or trailer details; never a later story turn, betrayal, death or ending.
J = "Jason Duval: ex-army, deadpan, impulsive, proud of his worst ideas, does the muscle work, eats chips at the worst moments"
L = "Lucia Caminos: sharp, sarcastic, the brains, did time in Hamlet Correctional, loves Jason but he drives her crazy"
CASTS = [
    {"top": "Jason & Lucia", "me": "Lucia", "them": "Jason", "who": f"{L} (blue, the phone owner). {J} (gray)",
     "bits": ["Jason lives rent-free at Brian's in exchange for collecting debts", "Jason repainted the house to impress Lucia",
              "Jason can never say what he'd do with a big payday", "they race each other and crash into each other",
              "they briefly hid out at the Starlet Motel near Port Gellhorn, room walls paper-thin",
              "Lucia's mom Mia sells real estate and doesn't fully trust Jason"]},
    {"top": "Jason & Lucia", "me": "Jason", "them": "Lucia", "who": f"{J} (blue, the phone owner). {L} (gray)",
     "bits": ["Lucia just got out of Hamlet Correctional and won't go back", "Lucia keeps the plans, Jason keeps 'improving' them",
              "Jason's neighbors Shirley and Mandy keep texting him",
              "Lucia's prison friend Shayna", "Lucia sends Jason money requests on BuckMe for everything"]},
    {"top": "Jason & Brian", "me": "Jason", "them": "Brian",
     "who": "Jason (blue, the phone owner): deadpan, lives rent-free in exchange for shakedowns. Brian Heder (gray): his landlord and "
            "boss, a beach bum who moves like a shark, old-school Keys smuggler on his third marriage, tells long stories about the 80s",
     "bits": ["Brian runs things from a boatyard with his wife Lori", "Brian's tenants are Jason's problem, Mandy included"]},
    {"top": "Jason & Cal", "me": "Jason", "them": "Cal",
     "who": "Jason (blue, the phone owner): deadpan, practical. Cal Hampton (gray): his buddy, a paranoid homebody who listens to "
            "Coast Guard radio for fun, lives on beer and private browsing, sees conspiracies everywhere, is right more often than he should be",
     "bits": ["Cal is on dating apps and terrible at them", "Cal never leaves the house",
              "Cal also works for Brian at the marina", "Cal and Jason collect the packages Donnie drops from his seaplane"]},
    {"top": "Cal & Shirley", "me": "Cal", "them": "Shirley",
     "who": "Cal Hampton (blue, the phone owner): paranoid homebody, beer, Coast Guard radio, awkward on dates. Shirley Baker (gray): "
            "Jason's loud old neighbor on Key Lento, loves rum and Mai Tais, calls everyone honey, matched with Cal on a dating app",
     "bits": ["Jason set up Cal's dating profile", "Shirley's favorite bar is The Salty Squid", "Shirley has a dog named Arugula"]},
    {"top": "Lucia & Andy", "me": "Lucia", "them": "Andy",
     "who": "Lucia (blue, the phone owner): sharp, sarcastic, trying to stay out of prison. Andy (gray): her loyal friend who works at "
            "the Manatee's Rest, always ready to help, and the help always makes things worse",
     "bits": ["Andy works at the Manatee's Rest", "Andy sells Cellerica 'wellness' vapes on the side and wants Lucia to join",
              "Andy wears the same size as Lucia and lent her clothes", "Andy taught Lucia to shoplift"]},
    {"top": "Jason & Mandy", "me": "Jason", "them": "Mandy",
     "who": "Jason (blue, the phone owner): deadpan, polite, a little scared of her. Mandy (gray): Brian's tenant and his neighbor, "
            "way too into him, sends long intense texts nobody asked for, knows things about him she shouldn't, cheerful and "
            "unsettling (never violent, never sexual)",
     "bits": ["Jason fixed her sink once and she hasn't let it go", "Jason has to collect her rent for Brian", "her neighbor is Bert",
              "she rents one of Brian's houses in Key Lento"]},
    {"top": "Lucia & Kat", "me": "Lucia", "them": "Kat",
     "who": "Lucia (blue, the phone owner): sharp, careful. Katterina 'Kat' Roselli (gray): her old cellmate, glamorous, now dating "
            "Mattia, a rich guy, always has an 'opportunity' and a drink at The Rusty Anchor",
     "bits": ["Kat and Lucia shared a cell in Hamlet", "Kat's boyfriend Mattia has money and no sense"]},
    {"top": "Brian & Lori", "me": "Lori", "them": "Brian",
     "who": "Lori Heder (blue, the phone owner): Brian's third wife, runs the boatyard, smarter than him and knows it. Brian (gray): "
            "old-school smuggler, stubborn, sentimental, terrible with new technology",
     "bits": ["Lori calls herself Jason's unofficial Auntie", "Brian's two ex-wives"]},
    {"top": "Jason & Lori", "me": "Jason", "them": "Lori",
     "who": "Jason (blue, the phone owner): deadpan, can't say no to a mother figure. Lori Heder (gray): Brian's wife, calls herself his "
            "'unofficial Auntie', sweet, nosy, runs the boatyard, mothers him and uses him for errands",
     "bits": ["Lori wants Jason to settle down", "Brian can't know about some of Lori's plans"]},
    {"top": "Jason & Shirley", "me": "Jason", "them": "Shirley",
     "who": "Jason (blue, the phone owner): deadpan, can't say no to her. Shirley Baker (gray): his loud Key Lento neighbor, runs on "
            "rum and Mai Tais, calls him the second he's slow, sends him on strange errands for 'good reasons', 'God I love you, honey!'",
     "bits": ["she once had Jason steal her friend Peggy's mobility scooter to snap Peggy out of her depression",
              "she owes money on her tab at Three Sheets Liquor", "her dog is named Arugula"]},
    {"top": "Shirley & Peggy", "me": "Peggy", "them": "Shirley",
     "who": "Peggy (blue, the phone owner): Shirley's best friend, a little down lately, suspicious. Shirley Baker (gray): loud, rum, "
            "Mai Tais, meddling, swears everything she does is for Peggy's own good",
     "bits": ["Peggy's mobility scooter got stolen and Shirley knows exactly who did it", "the neighbor Jason does anything Shirley asks"]},
    {"top": "Jason & Ms. Sharleen", "me": "Jason", "them": "Ms. Sharleen",
     "who": "Jason (blue, the phone owner): deadpan, needs cheap clothes fast. Ms. Sharleen (gray): his neighbor who runs a permanent "
            "garage sale of cheap clothes, blunt and hilarious, lives with an alligator that hates Jason",
     "bits": ["the alligator hates Jason personally", "her clothes are cheaper than any thrift shop"]},
    {"top": "Jason & Linda", "me": "Jason", "them": "Linda",
     "who": "Jason (blue, the phone owner): deadpan, always short on cash. Linda Sykes (gray): the manager of the Starlet Motel near "
            "Port Gellhorn, tired, has seen everything, sends rent reminders with zero patience",
     "bits": ["the motel's rent is due every week", "Danny is her night manager", "Vicki lives in room 10",
              "Zach Fletcher, a resident who complains about everything"]},
    {"top": "Lucia & Yolanda", "me": "Lucia", "them": "Yolanda",
     "who": "Lucia (blue, the phone owner): out of Hamlet and staying out. Yolanda (gray): her old Hamlet cellmate, still inside, texts "
            "from a phone she definitely shouldn't have, knows everyone's business, runs schemes from her bunk",
     "bits": ["the guards Wilson and Johnson", "Stefanie Gates, the prison counselor"]},
    {"top": "Jason & Mo", "me": "Jason", "them": "Mo",
     "who": "Jason (blue, the phone owner): deadpan, finds cars for money. Mo Watkins (gray): the Port Gellhorn mechanic who buys them, "
            "always wants one very specific car (a Bandito, a Vamos), picky, never happy with what Jason brings",
     "bits": ["Mo's garage is in Port Gellhorn"]},
    {"top": "Jason & Wyman", "me": "Jason", "them": "Wyman",
     "who": "Jason (blue, the phone owner): deadpan. Wyman (gray): an eccentric mechanic and fixer who runs Wyman's World Auto Salvage "
            "in Port Gellhorn, restores classic cars and keeps texting Jason where to find the next wreck he needs, talks about cars "
            "like they're people",
     "bits": ["Wyman rides with the Thrillbillies, Billy's dirt bike crew at the Thrillbilly Mud Club"]},
    {"top": "Jason & Kenton", "me": "Jason", "them": "Kenton",
     "who": "Jason (blue, the phone owner): deadpan, doesn't swim for free. Kenton Rees (gray): a treasure hunter who runs dive tours, "
            "sure every wreck holds gold, at war with his rival Sir Todd Bancroft",
     "bits": ["Kenton's dive tour clients include a bachelor party (Kyle, Jeremy and Dobbs)", "his rival Sir Todd Bancroft",
              "Bancroft holds the permits for every wreck around the Keys", "Kenton is from Trinidad, his boat is the Sea Enchantress"]},
    {"top": "Jason & Randy", "me": "Jason", "them": "Randy",
     "who": "Jason (blue, the phone owner): deadpan. Randy Kozlov (gray): a car fence in Balsero who buys stolen cars with no questions asked, a "
            "salesman who can't stop selling, even to Jason",
     "bits": ["Randy's lot is in Balsero", "Yago, a Little Cuba cook obsessed with street racing, keeps asking Randy for fast cars"]},
    {"top": "Lucia & Yasmani", "me": "Lucia", "them": "Yasmani",
     "who": "Lucia (blue, the phone owner): sharp, bargains hard. Yasmani Cabrera (gray): a fence who owns the Tropik Haze vape and smoke "
            "shop in Little Cuba, charming, every 'found' item has a story and none of them are true",
     "bits": ["the back room of Tropik Haze", "Yasmani always knows someone who knows someone"]},
    {"top": "Lucia & Evelyn", "me": "Lucia", "them": "Evelyn",
     "who": "Lucia (blue, the phone owner): sharp. Evelyn Andrews (gray): owns Andrews Antiques in Capri, elegant, snobby, swears every "
            "object is priceless and asks no questions about where it came from",
     "bits": ["her rival Benedict Halifax, another Capri antiques dealer", "Capri is the rich part of town"]},
    {"top": "Jason & Boobie", "me": "Jason", "them": "Boobie",
     "who": "Jason (blue, the phone owner): deadpan. Boobie Ike (gray): a Vice City businessman who came up from the streets, owns the "
            "Jack of Hearts club and a record label, sees a business deal in everything, very proud of his image",
     "bits": ["Boobie owns the Jack of Hearts club", "Boobie co-runs Only Raw Records with Dre'Quan"]},
    {"top": "Bae-Luxe & Roxy", "me": "Roxy", "them": "Bae-Luxe",
     "who": "Roxy (blue, the phone owner): the calm half of the rap duo Real Dimez. Bae-Luxe (gray): the other half, her best friend "
            "since high school, all hustle and no brakes, turns every disaster into content or a song idea",
     "bits": ["they want to blow up on social media", "they're signed to Only Raw Records"]},
    {"top": "Bae-Luxe & Dre'Quan", "me": "Dre'Quan", "them": "Bae-Luxe",
     "who": "Dre'Quan Priest (blue, the phone owner): runs Only Raw Records, wants a hit and hates surprises. Bae-Luxe (gray): of the "
            "duo Real Dimez, all hustle and no brakes, has 'marketing ideas'",
     "bits": ["Boobie Ike is Dre'Quan's partner in the label"]},
    {"top": "Jason & Raul", "me": "Jason", "them": "Raul",
     "who": "Jason (blue, the phone owner): deadpan, careful compared to Raul. Raul Bautista (gray): a veteran bank robber who loves "
            "the thrill more than the money, reckless, smooth, always has a bigger idea",
     "bits": ["his crew: Felipe (getaway driver), Karim (tech), Andrea (disguises), Valentina (handles the money)"]},
    # Dec 23: the five cartoon faces not used before (vicemoji): Mia, Nate, Stefanie, Vicki, DWNPLY
    {"top": "Lucia & Mia", "me": "Lucia", "them": "Mia",
     "who": "Lucia (blue, the phone owner): sharp, sarcastic, hides everything from her mom. Mia Caminos (gray): her mother, a real estate agent, dramatic, "
            "texts in long paragraphs, worries about everything, hears every rumor first, has opinions about Jason",
     "bits": ["Mia wants Lucia to bring Jason to Sunday dinner", "Mia thinks Lucia should get a normal job",
              "Mia tries to sell a house to everyone she meets", "Lucia's aunt Lorena"]},
    {"top": "Jason & Nate", "me": "Jason", "them": "Nate",
     "who": "Jason (blue, the phone owner): deadpan, a little jealous. Nate Bozer (gray): a bodybuilder in Kordell Grant's crew of "
            "bodybuilder bank robbers at the Ajax gym, bleached hair, sunglasses, huge grin, not very bright, Lucia's friend, talks "
            "about gains, protein and 'the crew' nonstop",
     "bits": ["Nate is the one who vouched for Lucia with the crew", "Nate thinks Jason should work on his legs",
              "the crew: Kordell (the boss), Raina (a Russian bodybuilder), Cisco", "J-Wang works the front desk at Ajax Gym"]},
    {"top": "Lucia & Stefanie", "me": "Lucia", "them": "Stefanie",
     "who": "Lucia (blue, the phone owner): just out of Hamlet Correctional, trying to look like a model citizen. Stefanie Gates (gray): "
            "her prison counselor at the Leonida Department of Corrections, kind, upbeat, uses therapy words, checks in way too often "
            "and notices every lie",
     "bits": ["Stefanie wants Lucia to keep a feelings journal", "Lucia has to show up to every check-in"]},
    {"top": "Lucia & Vicki", "me": "Lucia", "them": "Vicki",
     "who": "Lucia (blue, the phone owner): sharp, her neighbor at the Starlet Motel. Vicki (gray): lives in room 10 of the Starlet "
            "Motel in Port Gellhorn and works at the Delights club, goth look, tough, funny, knows how to get anything quietly, saving "
            "up to move her daughter Jordy somewhere better (never sexual)",
     "bits": ["Danny is the Starlet Motel's night manager", "Vicki's boss is Frankie Delight"]},
    {"top": "Roxy & DWNPLY", "me": "Roxy", "them": "DWNPLY",
     "who": "Roxy (blue, the phone owner): the calm half of the rap duo Real Dimez, all business. DWNPLY (gray): a famous Leonida "
            "rapper and the Dimez's rival, orange-tipped locs, dark shades, his own sneaker line, way too confident, never lets them "
            "forget their first hit was a song with him",
     "bits": ["DWNPLY travels with a bodyguard named Bush", "DWNPLY's sneakers are sold at the Eris store"]},
    {"top": "Brian & Donnie", "me": "Brian", "them": "Donnie",
     "who": "Brian Heder (blue, the phone owner): old-school smuggler and boss, suspicious. Donnie (gray): his pilot, flies the drug "
            "runs in a seaplane over the Keys and drops the packages for Jason and Cal to collect, cocky, flirts with everyone, "
            "always has an excuse when a drop goes wrong",
     "bits": ["Donnie's trailer is a mess", "Donnie flirted with Lucia at the bar"]},
]


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"count": 0, "recent": [], "used_bg": []}


def avatar(name):
    """Dec 23: the character's contact face: the cartoon one (video/public/avatars/<name>.png, the faces the game's phone
    uses), else the game's contact photo (<name>.jpg); None if there's neither."""
    slug = re.sub(r"[^a-z]", "", name.lower())
    for ext in ("png", "jpg"):
        if (PUBLIC / "avatars" / f"{slug}.{ext}").exists():
            return f"avatars/{slug}.{ext}"
    return None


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


CLEAN_ASK = ("These are 3 frames from a GTA 6 stream clip we want as a muted background. GTA 6 looks photo-real: its characters, "
             "faces and people in the game world are NOT a webcam. Answer with one JSON object only: "
             '{"webcam": true ONLY if a real-life camera feed of the streamer or their room is overlaid on the picture (usually a rectangle '
             'in a corner, a real bedroom or studio, headphones, a microphone), "chat": true if stream chat, alerts or donation pop-ups show, '
             '"subs": true if subtitles or captions of what people say show (the game\'s own HUD, map and small labels are fine), '
             '"game": true if it is GTA gameplay, '
             '"cam": the webcam overlay as [x, y, w, h] fractions of the frame (0 to 1, covering it in all 3 frames), or null, '
             '"game_box": [x, y, w, h], the biggest rectangle (fractions, same in all 3 frames) that holds ONLY the game picture: no black bars, '
             'no webcam, no chat, no stream borders or logos}')


def clean(frames):
    """Dec 22: a background clip is used only if a quick look at 3 frames finds no face/webcam, no stream chat and no subtitles."""
    import base64
    from engine import autoexplain as ax
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(f.read_bytes()).decode()}}
               for f in frames]
    content.append({"type": "text", "text": CLEAN_ASK})
    txt = ""
    try:
        txt = ax.text_of(ax.quick([{"role": "user", "content": content}], None, 800))
        v = ax.parse_json(txt)
    except Exception as e:
        print(f"        clean check failed: {e}: {txt[:200]!r}")
        return False, "check failed", None, None
    bad = [k for k in ("webcam", "chat", "subs") if v.get(k)] + ([] if v.get("game", True) else ["not gameplay"])
    return not bad, ", ".join(bad), v.get("cam"), v.get("game_box")


def around(cam):
    """The biggest part of the frame that leaves the webcam out (left, right, above or below it), if it's big enough to fill the band.
    Returns a box in frame fractions or None. Dec 22: 19 of 20 clips had a webcam somewhere; most sit in a corner."""
    try:
        x, y, w, h = (max(0.0, min(1.0, float(c))) for c in cam)
    except (TypeError, ValueError):
        return None
    pad = 0.02
    opts = [{"x": 0, "y": 0, "w": max(0, x - pad), "h": 1}, {"x": min(1, x + w + pad), "y": 0, "w": max(0, 1 - x - w - pad), "h": 1},
            {"x": 0, "y": 0, "w": 1, "h": max(0, y - pad)}, {"x": 0, "y": min(1, y + h + pad), "w": 1, "h": max(0, 1 - y - h - pad)}]
    opts = [o for o in opts if o["w"] * o["h"] >= 0.55 and (o["w"] * 16) / (o["h"] * 9) >= 1.1]
    return max(opts, key=lambda o: o["w"] * o["h"]) if opts else None


def pool(st):
    """Every clip the screener ever looked at (Dec 22: not only the mapped ones, the clean check does the filtering),
    never one a story already used or the clip slot posted. Newest first."""
    from engine import streamclips
    sc = streamclips.load_state()
    used = set(st["used_bg"])
    out = [(cid, v) for cid, v in sc["seen"].items()
           if v.get("url") and not v.get("posted") and v.get("nudity") is not True and f"seen__{cid}" not in used and cid not in used]
    out.sort(key=lambda x: x[1].get("at", ""), reverse=True)
    return out


GAMEPLAY = DATA_DIR / "gameplay.json"
GP_URL = "https://github.com/yazidblc01/dailydrop-factory/releases/download/gameplay/{}"


VIOLENT = re.compile(r"gun|weapon|rifle|pistol|shoot|fir(e|es|ing) |\brob|loot|heist|masked|blood|\baim|armed|kill|dead|body|fight|brawl|stab|knife|wound|injur|confront|lying on|police chase|arrest", re.I)   # calm backgrounds only: no violence under a texting story


def from_bank(out, dur, st):
    """Dec 23: clean no-commentary gameplay from YouTube (tools/gameplay_bank.py), each 18 s piece used once. None when the bank is short."""
    import requests
    if not GAMEPLAY.exists():
        return None
    bank = json.loads(GAMEPLAY.read_text())
    used = set(st["used_bg"])                                    # used pieces live in vicestory.json (merges safely), not in the bank file
    free = [p for p in bank["pieces"] if f"gp:{p['name']}" not in used and not VIOLENT.search(p.get("scene", ""))]
    need = int(dur // 17) + 1
    if len(free) < need:
        return None
    random.shuffle(free)
    pick, parts = [], []
    for p in free:                                               # pieces from different videos, so it doesn't look like one long take
        if len(pick) >= need:
            break
        if sum(1 for q in pick if q["video"] == p["video"]) >= 2:
            continue
        pick.append(p)
    if len(pick) < need:
        return None
    for i, p in enumerate(pick):
        raw = out / f"gp{i}.mp4"
        r = requests.get(GP_URL.format(p["name"]), timeout=120)
        r.raise_for_status()
        raw.write_bytes(r.content)
        part = out / f"gpart{i}.mp4"
        fc = "[0:v]scale=-2:1920:flags=lanczos,crop=1080:1920,setsar=1,fps=30[v]"   # Dec 23: clean 1080p YouTube gameplay fills the whole vertical screen (no band)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-filter_complex", fc, "-map", "[v]", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(part)], check=True)
        parts.append(part)
    lst = out / "bg.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    raw, bg = out / "bg_raw.mp4", out / "bg.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(raw), "-t", f"{dur + 0.5:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(bg)], check=True)
    print(f"        background: {len(pick)} gameplay pieces from the bank")
    return bg, [f"{p['channel']} on YouTube" for p in pick], [f"gp:{p['name']}" for p in pick]


def background(out, dur, st):
    """A muted 1080x1920 background at least dur seconds long, from 2 to 4 clean clips. Returns (file, credits, clip keys).
    Dec 22: the whole game picture sits full width in the middle at its own sharpness (no more 3x zoom into a 9:16 strip),
    a blurred, darkened copy fills above and below."""
    got = from_bank(out, dur, st)                                    # Dec 23: clean YouTube gameplay first, stream clips only as a fallback
    if got:
        return got
    from engine import streamclips
    parts, credits, keys, total, tried = [], [], [], 0.0, 0
    for cid, v in pool(st):
        if total >= dur or len(parts) >= 4 or tried >= 15:       # at most 15 clips looked at per story (cost cap)
            break
        tried += 1
        d = out / f"bg{len(parts)}"
        d.mkdir(parents=True, exist_ok=True)
        try:
            lvl = streamclips.download(v["url"], d)
        except Exception:
            print(f"        clip gone: {cid[:24]}")
            keys.append(cid)                                     # don't try it again
            continue
        w, h, cd = streamclips.probe(lvl)
        g = v.get("gamebox") if v.get("gamebox") and v["gamebox"].get("w", 0) > 0.3 and v["gamebox"].get("h", 0) > 0.3 else {"x": 0, "y": 0, "w": 1, "h": 1}
        def grab(box, tag):
            c = f"crop=iw*{box['w']:.4f}:ih*{box['h']:.4f}:iw*{box['x']:.4f}:ih*{box['y']:.4f}"
            fr = []
            for i, f in enumerate((0.2, 0.5, 0.8)):
                jpg = d / f"look{tag}{i}.jpg"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cd * f:.2f}", "-i", str(lvl), "-frames:v", "1", "-vf", f"{c},scale=640:-2", str(jpg)],
                               check=True)
                fr.append(jpg)
            return c, fr
        crop, frames = grab(g, "a")
        ok, why, cam, gb = clean(frames)
        # Dec 23: streams put the game inside bars, borders and a webcam (Jerma's showed black bars and a blurred cam band):
        # always cut to the pure game rectangle the check found, then check that crop again; only a clean crop gets through
        box = None
        try:
            x, y, w2, h2 = (max(0.0, min(1.0, float(c))) for c in gb)
            if w2 * h2 >= 0.35 and (w2 * 16) / max(h2 * 9, 1e-6) >= 1.1:
                w2, h2 = min(w2, 1 - x), min(h2, 1 - y)
                box = {"x": x + w2 * 0.03, "y": y + h2 * 0.03, "w": w2 * 0.94, "h": h2 * 0.94}   # shave 3% a side: the edges of a stream overlay slip in
        except (TypeError, ValueError):
            pass
        if box is None and cam and why == "webcam":
            box = around(cam)
        if box is not None:
            g = {"x": g["x"] + box["x"] * g["w"], "y": g["y"] + box["y"] * g["h"], "w": box["w"] * g["w"], "h": box["h"] * g["h"]}
            crop, frames = grab(g, "b")
            ok, why, _, _ = clean(frames)
        elif ok:
            ok, why = False, "no clear game area"
        if not ok:
            print(f"        skipped {v.get('name') or v.get('login')}: {why}")
            keys.append(cid)                                     # never again
            continue
        t0 = min(1.0, cd / 4)
        part = d / "part.mp4"
        fc = (f"[0:v]{crop},split[a][b];"
              "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:2,eq=brightness=-0.18[bg];"
              "[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2,setsar=1,fps=30[v]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.2f}", "-i", str(lvl), "-filter_complex", fc, "-map", "[v]", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(part)], check=True)
        parts.append(part)
        credits.append(f"{v.get('name') or v.get('login')} on Twitch")
        keys.append(cid)
        total += cd - t0
        print(f"        background: {v.get('name') or v.get('login')}, {cd - t0:.0f} s")
    if not parts:
        raise RuntimeError("no clean clip available for the story background")
    lst = out / "bg.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    raw, bg = out / "bg_raw.mp4", out / "bg.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(raw), "-t", f"{dur + 0.5:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(bg)], check=True)
    return bg, credits, keys


def mark_used(keys):
    """The clip slot never posts a clip a story used as its background (streamclips' never-look-again list)."""
    from engine import streamclips
    sc = streamclips.load_state()
    sc["used"] = sc["used"] + [k for k in keys if k not in sc["used"]]
    for k in keys:
        if k in sc["seen"]:
            sc["seen"][k]["story_bg"] = True
    streamclips.STATE.write_text(json.dumps(sc, indent=2, ensure_ascii=False))   # written as is: save_state would trim the bank


def ready_left():
    from engine import norepeat
    return sum(not norepeat.seen("vicestory", c["title"]) for c in (json.loads(READY.read_text()) if READY.exists() else []))


PARTS_OK = True      # False while filling a one-platform slot: a story in parts must reach every platform (Dec 26: Destiny got split)


def cast_of(c):
    """Who talks: a pair from CASTS, or a group chat (Dec 30): {"me": "Jason", "others": ["Cal", "Lucia"], "group": "Couch for sale"}."""
    if isinstance(c["cast"], int):
        return CASTS[c["cast"]]
    g = c["cast"]
    return {**g, "them": g["others"][0], "top": ", ".join([g["me"], *g["others"][:-1]]) + " & " + g["others"][-1]}


def next_ready():
    """The next story written by hand that hasn't posted yet (norepeat keeps the posted titles), or None."""
    from engine import norepeat
    for c in json.loads(READY.read_text()) if READY.exists() else []:
        if not norepeat.seen("vicestory", c["title"]) and (PARTS_OK or not c.get("part")):
            return c
    return None


def make(dry=False, today=None, mock=False, story=None, cast=None, name=None):
    """dry: write and print the story only. mock: render for review, but save no state (the pipeline calls make()).
    story/cast/name: render this story. Every story is written ahead, by Claude in the chat: nothing here calls a paid writer."""
    from engine import norepeat, streamclips
    from engine.autoexplain import outro_len
    today = today or datetime.now().date()
    st = load_state()
    ready = None if story else next_ready()
    if ready:
        story, cast = ready, cast_of(ready)
    if not story:                                                       # Jan 1 2027: no writer any more (Opus cost about $25 a month)
        from engine.texts import warn
        warn("📱 No Vice City Stories left, a GTA Evolution reel takes this spot. Ask Claude in the chat for new stories.")
        raise RuntimeError("no story left in data/vicestory_ready.json")
    name = name or f"story__{today:%Y%m%d}__{st['count']}"
    out = MEDIA_DIR / name
    print(f"      A VICE CITY STORY: {cast['top']}")
    c = story
    msgs, end = timed(c["msgs"])
    print(f"      {c['title']}  ({len(msgs)} messages, {end:.0f} s)\n      secret: {c['secret']}")
    for m in msgs:
        print(f"        {(cast['me'] if m['me'] else '' if cast.get('group') else cast['them']):>9}: {m['text']}{'   <<' if m['hit'] else ''}")
    if dry:
        return name, None
    subprocess.run(["rm", "-rf", str(out)])
    out.mkdir(parents=True, exist_ok=True)
    final, more, did = out / "final.mp4", {}, False
    from engine import music as _music
    music = _music.pick("fun", name)
    try:                                                                # Dec 30: the new look with acted voices; the old one below if anything fails
        from engine import story2
        dur, credits, keys = story2.render(out, name, cast, c["v2"], st, c["title"], music)
        more, did = {"file_facebook": str(out / "final_facebook.mp4")}, True
    except Exception as e:
        print(f"      the new look failed, posting the old one: {str(e)[:500]}")
        if mock:
            raise
        from engine.texts import warn
        warn(f"⚠️ Tonight's story goes out in the OLD look, the new one failed: {str(e)[:200]}")
    if not did:
        dur = round(end + outro_len(today), 2)
        bg, credits, keys = background(out, dur, st)
        (PUBLIC / "clips").mkdir(parents=True, exist_ok=True)
        rel = f"clips/{name}_bg.mp4"
        subprocess.run(["cp", str(bg), str(PUBLIC / rel)], check=True)
        props = {"top": cast["top"], "sub": "A VICE CITY STORY" + (f" · PART {c['part']}" if c.get("part") else ""), "contact": cast["them"], "msgs": msgs, "bg": rel,
                 "music": f"music/{music}" if music else None, "duration": dur, "outroAt": end,
                 "headA": c["title"], "pal": "vice", "avMe": avatar(cast["me"]), "avThem": avatar(cast["them"])}                       # headA/pal: for the cover (engine/cover.py)
        (out / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False))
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
        "topic": name, "title": c["title"], "pinned_comment": c["pinned_comment"], "file": str(final), **more,
        "description": f"{c['description']}\n\nA Vice City Story. The texts are made up.\n🎮 Gameplay: {who}\n#GTA6 #ViceCity #textingstory"},
        indent=2, ensure_ascii=False))
    if not mock:
        norepeat.mark("vicestory", c["title"], c["secret"])
        from engine import subjects
        subjects.add("story", c["secret"])
        st["count"] += 1
        st["recent"] = (st["recent"] + [f"{cast['top']}: {c['title']} ({c['secret']})"])[-40:]
        st["used_bg"] = (st["used_bg"] + keys)[-3000:]            # Dec 22: a background clip is never used twice
        mark_used([k for k in keys if not k.startswith("gp:")])
        STATE.write_text(json.dumps(st, indent=2, ensure_ascii=False))
        if ready and ready_left() <= 5:
            from engine.texts import warn
            warn(f"📱 Only {ready_left()} Vice City Stories left. Ask Claude in the chat for more.")
    return name, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="write and print the story only")
    a = ap.parse_args()
    name, final = make(a.dry, mock=True, name=f"story__mock_{datetime.now():%Y%m%d_%H%M%S}")   # its own folder: two test runs never overwrite each other
    print(name, final or "")
    if final:
        import time
        time.sleep(2)
        subprocess.run(["open", str(final)])
