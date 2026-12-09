"""Posts the 2 Vice City Stories approved on Dec 9 2026 (written by the writer, checked by Yaz), re-rendered with the new
background crop (no game subtitles). No writer call. Each is scheduled at a quiet time between the pipeline's slots.
    python -m tools.poststory
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import upload, vicestory  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402
from engine.schedule import TZ_NAME  # noqa: E402
TZ = ZoneInfo(TZ_NAME)


def chat(lines):
    """'>' = the phone owner (blue), '<' = the other one; '!' at the end = a reveal (hit)."""
    out = []
    for ln in lines:
        hit = ln.endswith(" !")
        out.append({"me": ln[0] == ">", "text": ln[2:-2] if hit else ln[2:], "hit": hit})
    return out


PIZZA = {"title": "Never been late once 🍕", "secret": "pizza: 30 minutes or free, the order was for the police station, the chasing cop was the customer",
         "description": "Lucia gets a text no girlfriend wants to get.", "pinned_comment": "Would you have pulled over? 👇",
         "msgs": chat(["< babe I'm in a police chase", "> WHAT?!", "> why are you TEXTING me", "< red light", "> you stopped at a red light??",
                       "< no I'm running it", "> JASON what did you do", "< I'm at work babe", "> you deliver PIZZA", "< exactly",
                       "< 4 red lights", "< 1 sidewalk", "< a car wash. through it", "> JUST PULL OVER!!", "< can't", "> WHY NOT",
                       "< it's 30 minutes or it's free babe !", "< I'm at 28 minutes", "< I've never been late once",
                       "> you're running from the cops over PIZZA??", "< I'm not running from them", "< I'm running from minute 30",
                       "> where are you even going", "< hold on turning in", "< babe", "< the order was for the police station !",
                       "> ...you led a police chase TO the police", "> are you under ARREST??", "< the cop chasing me gets out",
                       "< asks where I was going", "< I hand him the pizza", "< his name's on the box", "> HE ordered it?? then why chase you",
                       "< he saw me speed past at 28 minutes", "< he tried to pull me over so it'd be late and free !", "> OH MY GOD",
                       "> so is he arresting you or not", "< he checked his watch", "< said can't arrest a man who's never been late",
                       "< 29 minutes. he tipped me $5 🍕 !"])}
TOW = {"title": "Best deal I ever got 💰", "secret": "he towed his wife's car for a $200 bonus, then had to buy it back at the police auction for $3,000",
       "description": "A cop explains his week to his wife. It does not go well.", "pinned_comment": "Couch for how long? 👇",
       "msgs": chat(["< babe I bought us a car at the police auction!", "< and I made us $200 this week 💰", "> you WHAT", "> we can't afford a car",
                     "< relax it's a great car", "< silver, low miles, super clean", "< little dent on the bumper", "< fuzzy dice on the mirror",
                     "> babe we already have a car", "> why do we need a second one", "< we don't", "< it's not a second car",
                     "> then what car did you buy", "< it's YOUR car 🙂 !", "> WHAT", "> my car is parked outside the nail salon", "< it was",
                     "< in a fire lane", "> for TWENTY MINUTES", "> how did my car end up at an auction??", "< I towed it for the $200 tow bonus !",
                     "> YOU TOWED YOUR OWN WIFE", "< I didn't check the plate", "< I just saw $200", "> then just give it back!!",
                     "< can't. department rule", "< towed cars only leave through auction", "> tell them it's your wife's car",
                     "< and admit I towed my own wife?", "< the guys would never let it go", "> ok how much did you bid",
                     "< the guys bid too, they love dice", "> HOW MUCH", "< $3,000 !", "> let me get this straight", "> you made $200 towing MY car",
                     "> then paid $3,000 for MY car", "< yeah but the $200 is profit", "> you're sleeping on the couch",
                     "< don't worry, I'm towing your mom's car tomorrow 😎 !"])}

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    now = datetime.now(TZ)
    tonight = now.replace(hour=21, minute=37, second=0, microsecond=0)
    if tonight < now + timedelta(minutes=40):
        tonight = now + timedelta(minutes=40)
    plan = [("story__20261209__pizza", 0, PIZZA, tonight),
            ("story__20261210__tow", 2, TOW, (now + timedelta(days=1)).replace(hour=10, minute=37, second=0, microsecond=0))]
    for name, cast, story, when in plan:
        vicestory.make(today=now.date(), mock=True, story=story, cast=vicestory.CASTS[cast], name=name)
        print(upload.post(name, when=when))
