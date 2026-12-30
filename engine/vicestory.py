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

The story follows the Textify structure. Outline first: the writer pitches 5 plots, an editor picks the tightest one, then
the writer turns it into messages and a judge checks them (one rewrite if a score is under 7):
  bombshell, a half answer, 2 rounds of escalation ("there's more"), the WHY mystery with 3 reveals that each flip the story,
  then the consequence and an unrepentant last line that pays off the title.

Dec 25: the scripts got simpler and less alike. Over half the last 29 titles said "finally" and most Jason & Lucia plots were a
robbery with a twist too long to follow. Now every story gets its own SUBJECT and SHAPE in turn, the truth must fit in 25 words, a
judge also scores "would a friend retell it in one sentence", and titles read like gossip with the name in it. Stories written by
hand (data/vicestory_ready.json, both parts of the Destiny one) post first.

Casts: 26 real GTA 6 pairs, spoiler-free. Jason & Lucia every other episode, the others take turns in between.

    python -m engine.vicestory --dry      writes the story and prints it, nothing rendered
    python -m engine.vicestory            renders media/story__<date>__<n>/final.mp4 for review (state not saved, not posted)
"""
import argparse
import json
import os
import random
import re
import subprocess
from datetime import datetime

from config import DATA_DIR, MEDIA_DIR
from engine.render import PUBLIC, VIDEO_DIR

STATE = DATA_DIR / "vicestory.json"
WRITER = "claude-opus-5-5"          # the writing is the whole show: the strongest model writes it
CHECKER = "claude-sonnet-5-5"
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

# real things from GTA 6's world, always as real life, never as a game mechanic; each story gets a few at random, uses one at most
WORLD = [
    "a dog in goggles that drives a jet ski (people call it Cool Dog, it goes to 'Dog Island')",
    "cats that attack anyone who steals their owner's car", "alligators show up in pools, golf courses and driveways",
    "Bigfoot rumors in the woods up by Mount Kalaga", "furries are banned in Leonida and secretly run a cult called the Furverts",
    "cameras everywhere: cops track your car and your outfit, so you change both", "car repairs are absurdly expensive",
    "everyone doomscrolls and fights in the comments", "gold teeth are a big trend", "Burger Shot",
    "a robber so cowardly he apologizes to the cashier", "a cop's sobriety test that turned into a dance and then a date",
    "a hungover stranger who fell asleep in someone else's car", "a living statue the cops want to arrest for taking tips",
    "a guy balancing on a bridge railing for views", "the swamp weatherman whose love life is on air",
    "the radio DJs who never stop talking", "the Leonida Keys, Port Gellhorn, Ambrosia, the Grassrivers swamps",
    "a guy who sells the meat of whatever he finds on the road",
    # Dec 23: real GTA 6 places, brands and side characters (early game, no story spoilers)
    "Cellerica, a 'wellness' vape company that recruits like a cult", "Megamundo, the huge TV network, and its telenovelas",
    "Andrés de León, the most famous telenovela star in Vice City", "the Thrillbillies dirt bike crew at the Thrillbilly Mud Club",
    "Ajax Gym, where bodybuilders lift all day", "BuckMe, the app everyone uses to send and request money",
    "the Starlet Motel near Port Gellhorn (thin walls, strange neighbors)", "the Rusty Anchor bar in Key Lento",
    "Manatee's Rest, a bar and grill in Key Lento", "the Salty Squid bar", "Three Sheets Liquor",
    "Kirk, a hunter searching the Mariana County swamps for the Skunk Ape", "Scarlet Sun, a spirit medium who gives aura readings",
    "Dodos Rising, an animal-rights group led by Mother Dodo Yvonne", "Mo' Money Music, a rival record label",
    "Tropik Haze, a vape shop in Little Cuba", "Coastal Auto Care, Joey's garage in Key Lento",
    "McKittrick Farm in Kelly County, with a crop duster", "Giorgio Gallo, a spoiled shipping heir with a yacht",
    "the Eris sneaker store", "Little Cuba, Capri, La Perle and Balsero, parts of Vice City", "Sinfrontera National Bank",
    "Island Dreams dive shop and the sunken treasure off Key Lento",
]

# what the story is about and how it's built: both take turns, on different cycles, so two stories in a row never feel the same
SUBJECTS = [
    "someone (or something) is in the house", "a pet, or an animal that is NOT the pet they think it is", "food somebody ate and shouldn't have",
    "a phone in the wrong hands", "a mom who finds out", "a crush, a date or a secret admirer", "something keeps moving, vanishing or coming back",
    "a birthday, a surprise or a present that goes wrong", "a favor for a friend that got out of hand", "a car that isn't theirs",
    "someone who doesn't understand how a gadget works", "a prank that worked too well", "someone pretending to be someone else", "running or hiding from someone right now",
]
SHAPES = [
    "CONFESSION: the guilty one opens with it, and the truth gets worse every time the other one asks",
    "CAUGHT: the other one opens with proof (a photo, a receipt, a location) and the guilty one's excuses are all true, which is worse",
    "TABLES TURNED: halfway, the one asking the questions turns out to be the guiltier one",
    "LIVE: it's happening right now while they text, with a clock running (someone is at the door, dinner is in 10 minutes)",
    "BOTH LYING: each one hides half of the same secret, and the two halves only make sense together at the end",
    "WRONG ABOUT EVERYTHING: the other one guesses the truth three times, each guess sounds right, each one is wrong",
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

EXAMPLE_2 = """J: babe I need to confess something / J: I've been texting another girl / L: I know / J: you KNOW?? / L: her name is Destiny /
J: HOW do you know that / L: because I'M Destiny / J: WHAT / L: I made a fake account to test you / J: did I pass / L: you told her you have a girlfriend /
L: and that she's scary / J: scary in a hot way / L: ok that was cute / L: so I felt bad and quit after 3 days / J: 3 days? / J: babe /
J: Destiny texted me this morning / L: Jason that's NOT me / J: then who have I been telling everything to / L: what does she ask you about /
J: my day. my dreams / J: if I washed the boats / L: ...what boats / J: Brian's boats / J: she says men who wash boats are hot / L: how many did you wash /
J: all 14 / L: oh no / L: I made that account on Brian's laptop / L: BRIAN IS DESTINY / J: no. Destiny loves my poems / L: you wrote your landlord POEMS?? /
L: ok it's over. block him / J: can't / L: WHY / J: we have dinner friday / J: he's paying 😎
(title: "Lucia caught Jason texting a girl 💔")"""

EXAMPLE_3 = """(Lucia's phone, her mom is texting) M: Lucia why aren't you answering me / M: I called 14 times / T: who is this / M: I'm your MOTHER /
T: lady I just stole this phone / M: what's your name / T: I'm not telling you that / M: WHAT. IS. YOUR. NAME. / T: Danny / M: does your mother know you
steal phones Danny / T: ...no / M: have you eaten today / T: I had chips / M: chips is not dinner DANNY / M: bring the phone. dinner is at 6 /
T: ma'am I'm a criminal / M: do criminals like lasagna / T: ...yes ma'am / L: hi mom it's really me. I got my phone back / M: I know. Danny brought it /
L: why is he washing your dishes / M: he offered. did YOU ever offer? / L: he's wearing my pajamas / M: he's staying the week. you're on the couch 😘
(title: "Someone stole Lucia's phone 📱")"""

SYS = f"""You write one text conversation between two people that tells a short, very funny STORY, for a 60-second vertical
video (TikTok, Reels, Shorts). Audience: KIDS and young teens, 10 to 16. The model is the viral "texting story" format (Textify: millions of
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
   These are the real GTA 6 characters: their real personalities are the starting point and drive the comedy (what would
   THIS person do?). Beyond that, invent freely: new pets, relatives, jobs, places, events. You can also build on ONE of
   the real details given with the cast (or none), as everyday life.
   Crime and chaos are welcome (robberies, cops, schemes, getaways), but nothing gory or graphic. Never meta: no game,
   player, mission, NPC, streamer, wanted level or anything that breaks the world.

WHAT WE KEEP GETTING WRONG (Dec 25, fix all of it):
- Plots too long to follow. The whole truth fits in 25 words, or it's the wrong story. One lie, one place, 2 or 3 people. A friend must be
  able to retell it in one sentence.
- Always a robbery. Crime only when the SUBJECT given to you is crime. The best ones start from something the viewer knows: a jealous
  girlfriend, a lie, rent, a mom, a boss.
- Flat people. Both want something and both say things only THEY would say. Give the calm one a weird but honest logic, and the other one a
  soft spot: one short moment where they almost forgive (a real feeling), right before the next blow.
- Jokes from nowhere. Plant a small detail early that sounds like nothing ("if I washed the boats") and make it the key to the truth later.
- Talking like a writer. No setups, no speeches, no explaining the joke. If a message only repeats shock ("WHAT", "NO WAY"), allow it twice
  in the whole story; otherwise the reaction is a sharp question or a comeback.

FOR KIDS (Dec 25, the most important rule; a story about a foam charity check and a tax write-off was a disaster): everything in the story is
something a 10-year-old has seen with their own eyes: a phone, a mom, food, a pet, a car, a bed, a toilet, a birthday, a game, a scary noise. BANNED:
taxes, insurance, charity, contracts, loans, courts, lawyers, parole, business deals, accounts, records, politics, anything a kid has to have
explained. Ignore the characters' businesses. You must be able to DRAW every reveal: a tiger in a bathrobe, a man lifting a car over his head. The
funniest thing is always a picture in the viewer's head, never a clever idea. Short, common words only.

KEEP IT SIMPLE: the premise fits in one line a 13-year-old gets instantly ("he robbed a bank to win employee of the month").
Each reveal is one short, clear sentence anyone gets on first read. No bookkeeping: no receipts, accounts, payment plans,
paperwork or multi-step logistics the viewer has to track. If a reveal needs explaining, it's the wrong reveal.

PACING (Dec 15: viewers leave around second 8): something new every 5 or 6 messages, never a stretch of small talk.
The bombshell is message 1, a half answer by message 4, and the FIRST reveal (a hit) lands by message 8 at the latest.
The other reveals follow every 6 to 8 messages.

FORMAT: 34 to 42 messages. Texting style: lowercase is fine, CAPS for shock, a few emojis only at big moments. Each message
2 to 12 words, most 3 to 8. One idea per message: whoever reveals sends 2 to 4 short messages in a row. Mark as "hit" the 3
reveal messages and the last message (exactly 4 hits). No slurs, no sexual content, no drug details, no real politics, no
real people.

AN EXAMPLE AT THE QUALITY WE WANT (J = Jason, L = Lucia):
{EXAMPLE}

A SECOND EXAMPLE, drama instead of crime (study how "if I washed the boats" is planted, then becomes the answer):
{EXAMPLE_2}

A THIRD EXAMPLE, the closest to what we want now (kid-simple, sweet, every beat is a picture; T = the thief, M = the mom):
{EXAMPLE_3}"""

TOOL = {"name": "story", "description": "The text story.", "input_schema": {"type": "object", "properties": {
    "secret": {"type": "string", "description": "plan the ending FIRST: the hidden truth behind the whole story, in 25 words at most"},
    "reveals": {"type": "array", "items": {"type": "string"}, "description": "the 3 reveals in order, each one flipping what we thought"},
    "title": {"type": "string", "description": "the post title, like gossip: says WHO and what went wrong, using the name of at least one of the two, never spoils a reveal, max 45 characters, ends with one emoji, e.g. 'Lucia caught Jason texting a girl 💔'. Never the word 'finally', never GTA (added later), "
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
    "simple": {"type": "integer", "description": "1 to 10: would a 10-year-old get every word, see it like a cartoon and retell it in one sentence?"},
    "real": {"type": "integer", "description": "1 to 10: do these sound like two real people with their own voices, not a writer?"},
    "fix": {"type": "string", "description": "the 2 or 3 most important things to fix, concrete"}},
    "required": ["hook", "logic", "flips", "funny", "simple", "real", "fix"]}}


PITCH = {"name": "pitches", "description": "5 story pitches.", "input_schema": {"type": "object", "properties": {
    "pitches": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "object", "properties": {
        "secret": {"type": "string", "description": "the hidden truth behind the whole story, 25 plain words at most"},
        "bombshell": {"type": "string", "description": "the first message"},
        "reveals": {"type": "array", "items": {"type": "string"}, "description": "the 3 reveals, one short sentence each, each flipping what we thought"},
        "last_line": {"type": "string", "description": "the final punchline message"},
        "title": {"type": "string", "description": "like gossip: who and what went wrong, with a name, no spoiler, max 45 characters, never 'finally', ends with one emoji"}},
        "required": ["secret", "bombshell", "reveals", "last_line", "title"]}}},
    "required": ["pitches"]}}

PICK = {"name": "pick", "description": "Your pick.", "input_schema": {"type": "object", "properties": {
    "scores": {"type": "array", "items": {"type": "object", "properties": {
        "logic": {"type": "integer", "description": "1 to 10: does every step follow, with no holes or hand-waving?"},
        "flips": {"type": "integer", "description": "1 to 10: does each reveal reverse what we believed (not just add detail)?"},
        "hook": {"type": "integer"}, "funny": {"type": "integer"},
        "simple": {"type": "integer", "description": "1 to 10: would a 10-year-old get every word and laugh? Anything about money rules, law or business is a 1"}},
        "required": ["logic", "flips", "hook", "funny", "simple"]},
        "description": "one score per pitch, in order"},
    "best": {"type": "integer", "description": "the index (0 to 4) of the best pitch"},
    "fix": {"type": "string", "description": "how to make the best pitch airtight: any hole to close, any reveal to sharpen. Concrete"}},
    "required": ["scores", "best", "fix"]}}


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


def pick_cast(st):
    """Jason & Lucia every other episode; the others take turns in between. Dec 23: every text has a face, so only casts where
    both people have a face (cartoon or photo) are picked."""
    n = st["count"]
    if n % 2 == 0:
        return CASTS[(n // 2) % 2]                                     # Jason & Lucia, both phones in turn
    rest = [c for c in CASTS[2:] if avatar(c["me"]) and avatar(c["them"])]
    return rest[(n // 2) % len(rest)]


def people(cast):
    """Who they are plus a few real details to build on (the cast's own and 3 from the world, new each story)."""
    bits = cast.get("bits", []) + random.sample(WORLD, 3)
    return f"{cast['who']}.\nReal details you can build on (one at most, or none): " + "; ".join(bits)


def ask(system, tool, content, model, tokens=6000):
    """One call with the tool offered (forcing a tool isn't supported on the writer model); falls back to JSON in the text.
    Dec 17: an answer with no JSON, or missing a required field (e.g. the judge's 'fix'), is asked again once, instead of
    failing the whole story slot."""
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    need = tool["input_schema"].get("required", [])
    got = None
    for _ in range(2):
        msg = client.messages.create(model=model, max_tokens=tokens, system=system + f"\n\nAnswer by calling the {tool['name']} tool.",
                                     tools=[tool], messages=[{"role": "user", "content": content}])
        got = next((dict(b.input) for b in msg.content if b.type == "tool_use"), None)
        if got is None:
            text = "".join(b.text for b in msg.content if b.type == "text")
            try:
                got = json.loads(text[text.find("{"): text.rfind("}") + 1])
            except ValueError:
                got = {}
        missing = [k for k in need if k not in got]
        if not missing:
            return got
        print(f"        {tool['name']}: answer missing {missing}, asking again")
    raise RuntimeError(f"{tool['name']}: no complete answer twice (missing {missing})")


SHORT = ("\nLENGTH FOR THIS ONE (a test, overrides the FORMAT count): 22 to 26 messages. One round of escalation instead of two, "
         "the same 3 reveals and the same last line, everything tighter.\n")


def turn(st):
    """This story's subject and shape (14 and 6 turns: the same pair comes back after 42 stories)."""
    n = st["count"]
    return f"SUBJECT for this one: {SUBJECTS[n % len(SUBJECTS)]}.\nSHAPE for this one: {SHAPES[n % len(SHAPES)]}.\n"


def brief(cast, st, notes=None, draft=None, plan=None, short=False):
    recent = "\n".join(f"- {r}" for r in st["recent"][-30:]) or "- (none yet)"
    s = (f"The two people: {people(cast)}.\nThe phone is {cast['me']}'s: \"me\": true is {cast['me']}, false is {cast['them']}.\n{turn(st)}"
         f"Recent stories (don't reuse their premise, scheme or twist):\n{recent}\n")
    if plan:
        s += (f"\nWRITE THIS STORY, already planned and approved (keep its plot, reveals and last line; you write the messages):\n"
              f"{json.dumps(plan['pitch'], ensure_ascii=False, indent=1)}\nThe editor's notes to make it airtight: {plan['fix']}\n")
    if notes:
        s += f"\nA reviewer read your draft and scored it too low. Rewrite it (same plot), fixing this:\n{notes}\n\nThe draft:\n{draft}\n"
    return s + (SHORT if short else "") + "\nWrite the story."


def plan_story(cast, st):
    """Outline first: 5 pitches, the editor picks the tightest one and says how to close its holes, before any message exists."""
    recent = "\n".join(f"- {r}" for r in st["recent"][-30:]) or "- (none yet)"
    ps = None
    for _ in range(2):                                   # Dec 15: a cut-off answer once came back without its pitches: try again
        got = ask(SYS, PITCH, f"The two people: {people(cast)}.\n{turn(st)}Recent stories (don't reuse their premise, scheme or twist):\n{recent}\n\n"
                  "Pitch 5 DIFFERENT stories on that subject (different premises, not variations of one). Plot only, no messages yet.", WRITER, 8000)
        ps = got.get("pitches")
        if ps:
            break
        print(f"        no pitches in the answer ({list(got)[:5]}), asking again")
    if not ps:
        raise RuntimeError("the writer gave no pitches twice")
    listing = "\n\n".join(f"PITCH {i}: {p['title']}\nsecret: {p['secret']}\nbombshell: {p['bombshell']}\n"
                           + "\n".join(f"reveal {j + 1}: {r}" for j, r in enumerate(p["reveals"])) + f"\nlast line: {p['last_line']}"
                           for i, p in enumerate(ps))
    k = ask("You are the editor of a viral texting-story channel (Textify style). You judge plots harshly: holes, hand-waving and "
            "reveals that only add detail instead of flipping the story are fatal. The viewers are 10 to 16: a pitch scoring under 7 on simple can never be the best.", PICK, listing, CHECKER, 1500)
    for i, (p, sc) in enumerate(zip(ps, k["scores"])):
        print(f"      pitch {i}: logic {sc['logic']}, flips {sc['flips']}, hook {sc['hook']}, funny {sc['funny']}, simple {sc.get('simple')}  {p['title']}")
    best = min(max(int(k["best"]), 0), len(ps) - 1)
    print(f"      picked {best}: {k['fix'][:300]}")
    return {"pitch": ps[best], "fix": k["fix"]}


def as_text(c, cast):
    return "\n".join(f"{cast['me'] if m['me'] else cast['them']}: {m['text']}{'  [HIT]' if m.get('hit') else ''}" for m in c["msgs"])


def judge(c, cast):
    return ask("You judge viral texting-story videos (Textify style) harshly and fairly. Most drafts are a 6.", CHECK,
               f"Title: {c['title']}\nThe 3 reveals: {c['reveals']}\n\n{as_text(c, cast)}", CHECKER, 1500)


def write(cast, st, short=False):
    """Plan the plot first (5 pitches, the best one picked), then write it; judged, and rewritten up to twice if a score is under 7.
    Keeps the better draft, never a worse rewrite."""
    plan = plan_story(cast, st)
    best, best_v, notes, draft = None, None, None, None
    for n in range(3):
        c = ask(SYS, TOOL, brief(cast, st, notes, draft, plan, short), WRITER)
        v = judge(c, cast)
        print(f"      draft {n + 1}: hook {v['hook']}, logic {v['logic']}, flips {v['flips']}, funny {v['funny']}, simple {v['simple']}, real {v['real']}")
        marks = [v[k] for k in ("hook", "logic", "flips", "funny", "simple", "real")]
        score = (min(marks), sum(marks))
        first = next((i + 1 for i, m in enumerate(c["msgs"]) if m.get("hit")), 99)
        if first > 9:                                        # Dec 15: viewers leave around second 8, the first reveal must come before
            print(f"        first reveal at message {first}: too late")
            score = (min(score[0], 6), score[1])
            v["fix"] = f"The first reveal (hit) comes at message {first}: it must land by message 8. Tighten the opening. " + v["fix"]
        words = len(c["secret"].split())
        if words > 35 or "finally" in c["title"].lower():        # Dec 25: a truth nobody can retell, or the title we used 15 times
            score = (min(score[0], 6), score[1])
            v["fix"] = ((f"The truth takes {words} words to explain: cut the plot down until it fits in 25. " if words > 35 else "")
                        + ("Never use the word 'finally' in the title. " if "finally" in c["title"].lower() else "") + v["fix"])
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


LENGTH_TEST = ("2026-12-16", "2026-12-29")   # Dec 15: short (22-26 messages, about 35 s) vs normal (34-42, about 55 s) stories


def arm(day, count=0):
    """The length test: "s" (short) or "n" (normal) in pairs of stories (count // 2), so it never lines up with the cast,
    which alternates every story (Jason & Lucia every other one); "" outside the test dates (normal)."""
    if not (LENGTH_TEST[0] <= day.isoformat() <= LENGTH_TEST[1]):
        return ""
    return "s" if (count // 2) % 2 == 0 else "n"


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
    story/cast/name: render a story already written (tools/poststory.py), no writer call."""
    from engine import streamclips
    from engine.autoexplain import outro_len
    today = today or datetime.now().date()
    st = load_state()
    ready = None if story or mock or cast else next_ready()
    if ready:
        story, cast = ready, cast_of(ready)
    cast = cast or pick_cast(st)
    short = arm(today, st["count"]) == "s"
    name = name or f"story__{today:%Y%m%d}__{st['count']}{'' if ready else arm(today, st['count'])}"
    out = MEDIA_DIR / name
    print(f"      A VICE CITY STORY: {cast['top']}")
    from engine import norepeat
    c = story or write(cast, st, short)
    if not story and (norepeat.seen("vicestory", c["title"]) or norepeat.seen("vicestory", c["secret"])):   # never repeat: one more try, then give up
        st["recent"] = st["recent"] + [f"{cast['top']}: {c['title']} ({c['secret']})"]
        c = write(cast, st, short)
        if norepeat.seen("vicestory", c["title"]) or norepeat.seen("vicestory", c["secret"]):
            raise RuntimeError("vicestory: the writer repeated a story twice")
    if not story:                                                       # Dec 23: never the same premise, even reworded (one rewrite)
        from engine import subjects
        same = subjects.repeat(c["secret"], "story")
        if same:
            st["recent"] = st["recent"] + [same, f"{cast['top']}: {c['title']} ({c['secret']})"]
            c = write(cast, st, short)
            if subjects.repeat(c["secret"], "story"):
                raise RuntimeError("vicestory: the writer repeated a premise twice")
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
        dur, credits, keys = story2.render(out, name, cast, c.get("v2") or story2.adapt(c, cast), st, c["title"], music)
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
        if ready and ready_left() <= 2:
            from engine.texts import warn
            warn(f"📱 Only {ready_left()} hand-written Vice City Stories left. Ask Claude for more.")
    return name, final


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="write and print the story only")
    ap.add_argument("--cast", type=int, help="force a cast (0 = Jason & Lucia on her phone, 1 = on his, see CASTS)")
    ap.add_argument("--short", action="store_true", help="the short arm of the length test (22-26 messages)")
    a = ap.parse_args()
    if a.short:
        arm = lambda day, count=0: "s"                                  # noqa: E731
    if a.cast is not None:
        _pick = CASTS[a.cast]
        pick_cast = lambda st: _pick                                    # noqa: E731
    name, final = make(a.dry, mock=True, name=f"story__mock_{datetime.now():%Y%m%d_%H%M%S}")   # its own folder: two test runs never overwrite each other
    print(name, final or "")
    if final:
        import time
        time.sleep(2)
        subprocess.run(["open", str(final)])
