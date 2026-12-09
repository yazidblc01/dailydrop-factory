"""Our own explainer series, one episode a day at 3:07 PM: LEONIDA VS REAL LIFE, then GTA THROUGH THE YEARS.

LEONIDA VS REAL LIFE: a series of map explainers, GTA 6's Leonida next to the real Florida (Nov 30 2026).

100% our own reels (real map data, our graphics, checked facts), one episode a day in the 3:07 PM explainer slot until the
series is done; then that slot goes back to the automatic explainers. Each episode is a hand-written spec for the map canvas
of engine/autoexplain.py, with a series tag on the masthead. Before posting, Haiku checks the facts with web search (a few
cents); an episode that fails is skipped that day and retried the next.

Place pairings come from Rockstar's official region list and the big GTA sites (GTABase, PC Gamer, GTA Boom), which agree.

    python -m engine.leonida --ep 1                    render one episode (no posting) and open it
    python -m engine.leonida --series years --ep 4
"""
import argparse
import json
from datetime import date

from config import DATA_DIR, MEDIA_DIR

STATE = DATA_DIR / "leonida.json"
SERIES = "LEONIDA VS REAL LIFE"

FLORIDA = [-87.7, 24.4, -79.8, 31.1]
PINS = {"vc": {"id": "vc", "name": "Vice City", "lon": -80.19, "lat": 25.77},
        "keys": {"id": "keys", "name": "Leonida Keys", "lon": -81.09, "lat": 24.71},
        "glades": {"id": "glades", "name": "Grassrivers", "lon": -80.90, "lat": 25.60},
        "amb": {"id": "amb", "name": "Ambrosia", "lon": -80.93, "lat": 26.75},
        "pg": {"id": "pg", "name": "Port Gellhorn", "lon": -85.66, "lat": 30.16},
        "hill": {"id": "hill", "name": "Britton Hill", "lon": -86.28, "lat": 30.99}}

EPISODES = [
    {"ep": 1, "topic": "leonida_map",
     "title": "GTA 6's Map Is Real Florida: Every Region Explained 🌴",
     "description": "Every region of GTA 6's Leonida and the real Florida place it copies, from Vice City to the Keys. "
                    "Leonida vs Real Life, episode 1. #gta6 #gta6map #leonida #vicecity #florida",
     "pinned": "Which region are you driving to first? 👇",
     "data": {"focus": "USA", "bbox": FLORIDA, "cities": 0, "city_labels": 0, "areas": [], "pins": list(PINS.values())},
     "facts": [{"claim": "The Overseas Highway through the Florida Keys is about 113 miles long", "source": "Florida Keys official site"},
               {"claim": "Britton Hill, Florida's highest point, is 345 feet high, the lowest state high point in the US", "source": "USGS"}],
     "beats": [
        {"say": "GTA 6's map, Leonida, is Florida. Here's where its regions are in real life.", "head": ["LEONIDA IS ", "FLORIDA", ""], "focus": "all", "tilt": 10},
        {"say": "Vice City is Miami, from South Beach to the cruise port.", "head": ["VICE CITY = ", "MIAMI", ""], "show": ["pin:vc"], "focus": "pin:vc"},
        {"say": "The Leonida Keys are the Florida Keys, a long chain of islands and bridges.", "head": ["LEONIDA KEYS = ", "FLORIDA KEYS", ""],
         "show": ["pin:keys"], "focus": "pin:keys", "card": {"big": "113 mi", "line": "Overseas Highway through the real Keys", "src": "Florida Keys official site"}},
        {"say": "Grassrivers is the Everglades: swamps, airboats and gators.", "head": ["GRASSRIVERS = ", "EVERGLADES", ""], "show": ["pin:glades"], "focus": "pin:glades"},
        {"say": "Ambrosia is the sugar country around Lake Okeechobee.", "head": ["AMBROSIA = ", "SUGAR TOWN", ""], "show": ["pin:amb"], "focus": "pin:amb"},
        {"say": "Port Gellhorn is the worn-out Gulf coast, like Panama City.", "head": ["PORT GELLHORN = ", "PANHANDLE", ""], "show": ["pin:pg"], "focus": "pin:pg"},
        {"say": "Then Mount Kalaga. But real Florida's highest point is a hill.", "head": ["FLORIDA HAS ", "NO MOUNTAINS", ""], "show": ["pin:hill"], "focus": "pin:hill",
         "card": {"big": "345 ft", "line": "Florida's highest point, the lowest of any state", "src": "USGS"}},
        {"say": "Which region are you driving to first?", "head": ["WHICH REGION ", "FIRST", "?"], "ask": True, "focus": "pin:amb"}]},
    {"ep": 2, "topic": "leonida_keys",
     "title": "GTA 6's Leonida Keys vs the Real Florida Keys 🏝️",
     "description": "Key Lento is Key Largo, and the road ends closer to Cuba than to Miami. Leonida vs Real Life, episode 2. "
                    "#gta6 #gta6map #leonidakeys #floridakeys #keywest",
     "pinned": "Would you drive the Seven Mile Bridge in GTA 6? 👇",
     "data": {"focus": "USA", "bbox": [-82.0, 24.4, -80.0, 25.9], "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "largo", "name": "Key Largo", "lon": -80.45, "lat": 25.09},
                       {"id": "bridge", "name": "Seven Mile Bridge", "lon": -81.17, "lat": 24.70},
                       {"id": "kw", "name": "Key West", "lon": -81.78, "lat": 24.555},
                       {"id": "mia", "name": "Miami", "lon": -80.19, "lat": 25.77}]},
     "facts": [{"claim": "The Overseas Highway in the Florida Keys is about 113 miles long", "source": "Florida Keys official site"},
               {"claim": "Key West is about 90 miles from Cuba", "source": "Florida Keys official site"}],
     "beats": [
        {"say": "GTA 6's Leonida Keys are the real Florida Keys. Let's drive them.", "head": ["THE KEYS ARE ", "REAL", ""], "focus": "all", "tilt": 10},
        {"say": "The game's Key Lento is Key Largo, the first big island.", "head": ["KEY LENTO = ", "KEY LARGO", ""], "show": ["pin:largo"], "focus": "pin:largo"},
        {"say": "One road links them all: the Overseas Highway.", "head": ["ONE ROAD, ", "113 MILES", ""], "focus": "all",
         "card": {"big": "113 mi", "line": "the Overseas Highway, island to island", "src": "Florida Keys official site"}},
        {"say": "Its most famous part is a bridge almost 7 miles long.", "head": ["A ", "7-MILE", " BRIDGE"], "show": ["pin:bridge"], "focus": "pin:bridge"},
        {"say": "The road ends in Key West, at the bottom of the US.", "head": ["THE END: ", "KEY WEST", ""], "show": ["pin:kw"], "focus": "pin:kw"},
        {"say": "From there, Cuba is closer than Miami.", "head": ["CLOSER TO ", "CUBA", ""], "show": ["pin:mia"], "focus": "all",
         "card": {"big": "90 mi", "line": "from Key West to Cuba", "src": "Florida Keys official site"}},
        {"say": "Would you drive the whole Keys in GTA 6?", "head": ["DRIVE IT ", "ALL", "?"], "ask": True, "focus": "all"}]},
    {"ep": 3, "topic": "leonida_grassrivers",
     "title": "GTA 6's Grassrivers vs the Real Everglades 🐊",
     "description": "Grassrivers is the Everglades, where gators and crocodiles live side by side, and giant pythons too. "
                    "Leonida vs Real Life, episode 3. #gta6 #gta6map #grassrivers #everglades #florida",
     "pinned": "Gator or python: which one scares you more? 👇",
     "data": {"focus": "USA", "bbox": [-81.7, 24.9, -80.1, 26.4], "cities": 0, "city_labels": 0,
              "areas": [{"id": "park", "kind": "circle", "lon": -80.90, "lat": 25.40, "km": 45, "label": "Everglades National Park"}],
              "pins": [{"id": "flam", "name": "Flamingo", "lon": -80.92, "lat": 25.14},
                       {"id": "shark", "name": "Shark Valley", "lon": -80.77, "lat": 25.76},
                       {"id": "mia", "name": "Miami", "lon": -80.19, "lat": 25.77}]},
     "facts": [{"claim": "Everglades National Park covers about 1.5 million acres", "source": "National Park Service"},
               {"claim": "The Everglades is the only place in the world where alligators and crocodiles live side by side", "source": "National Park Service"},
               {"claim": "Burmese pythons are an invasive species established in the Everglades", "source": "National Park Service"}],
     "beats": [
        {"say": "GTA 6's Grassrivers is the real Everglades, right next to Miami.", "head": ["GRASSRIVERS = ", "EVERGLADES", ""], "show": ["pin:mia"], "focus": "all", "tilt": 10},
        {"say": "The real park is huge: a river of grass across the tip of Florida.", "head": ["A ", "RIVER", " OF GRASS"], "show": ["area:park"], "focus": "area:park",
         "card": {"big": "1.5M", "line": "acres in Everglades National Park", "src": "National Park Service"}},
        {"say": "It's the only place on Earth where gators and crocodiles live together.", "head": ["GATORS + ", "CROCS", ""], "show": ["pin:flam"], "focus": "pin:flam"},
        {"say": "Airboats run the shallow water, just like in the game.", "head": ["AIRBOATS ", "EVERYWHERE", ""], "show": ["pin:shark"], "focus": "pin:shark"},
        {"say": "And there's a monster the game skipped: giant pythons.", "head": ["THE REAL ", "MONSTER", ""], "focus": "area:park"},
        {"say": "Pet pythons got loose, and now they live wild in the swamp.", "head": ["PYTHONS ", "GONE WILD", ""], "focus": "area:park"},
        {"say": "Gator or python: which one scares you more?", "head": ["GATOR OR ", "PYTHON", "?"], "ask": True, "focus": "area:park"}]},
    {"ep": 4, "topic": "leonida_ambrosia",
     "title": "GTA 6's Ambrosia vs Real Florida Sugar Country 🍬",
     "description": "Ambrosia and Lake Leonida copy Clewiston and Lake Okeechobee, Florida's biggest lake. "
                    "Leonida vs Real Life, episode 4. #gta6 #gta6map #ambrosia #lakeokeechobee #florida",
     "pinned": "Would you live in Ambrosia? 👇",
     "data": {"focus": "USA", "bbox": [-82.4, 25.6, -79.9, 27.9], "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "amb", "name": "Clewiston", "lon": -80.93, "lat": 26.754},
                       {"id": "lake", "name": "Lake Okeechobee", "lon": -80.83, "lat": 26.95}]},
     "facts": [{"claim": "Lake Okeechobee covers about 730 square miles and is the largest freshwater lake in Florida", "source": "South Florida Water Management District"},
               {"claim": "Clewiston, Florida calls itself America's Sweetest Town because of its sugar industry", "source": "City of Clewiston"}],
     "beats": [
        {"say": "GTA 6's Ambrosia is real. It's Florida's sugar country.", "head": ["AMBROSIA IS ", "REAL", ""], "focus": "all", "tilt": 10},
        {"say": "Lake Leonida in the game is Lake Okeechobee.", "head": ["LAKE LEONIDA = ", "OKEECHOBEE", ""], "show": ["pin:lake"], "focus": "pin:lake"},
        {"say": "It's the biggest lake in Florida by far.", "head": ["FLORIDA'S ", "BIGGEST", " LAKE"], "focus": "all",
         "card": {"big": "730 sq mi", "line": "Lake Okeechobee, Florida's largest lake", "src": "South Florida Water Management District"}},
        {"say": "Ambrosia's sugar refinery copies the town of Clewiston.", "head": ["AMBROSIA = ", "CLEWISTON", ""], "show": ["pin:amb"], "focus": "pin:amb"},
        {"say": "Clewiston's real nickname: America's Sweetest Town.", "head": ["AMERICA'S ", "SWEETEST", " TOWN"], "focus": "pin:amb"},
        {"say": "Sugar cane fields cover the land around the lake.", "head": ["ALL ", "SUGAR", " CANE"], "focus": "pin:lake"},
        {"say": "Would you live in Ambrosia?", "head": ["LIVE IN ", "AMBROSIA", "?"], "ask": True, "focus": "pin:amb"}]},
    {"ep": 5, "topic": "leonida_gellhorn",
     "title": "GTA 6's Port Gellhorn vs the Real Florida Panhandle 🏖️",
     "description": "Port Gellhorn copies Florida's Panhandle coast, the part of Florida that runs on a different clock. "
                    "Leonida vs Real Life, episode 5. #gta6 #gta6map #portgellhorn #panamacitybeach #florida",
     "pinned": "Did you know Florida has two time zones? 👇",
     "data": {"focus": "USA", "bbox": [-87.7, 29.4, -84.0, 31.1], "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "pcb", "name": "Panama City Beach", "lon": -85.80, "lat": 30.18},
                       {"id": "pen", "name": "Pensacola", "lon": -87.22, "lat": 30.42},
                       {"id": "tz", "name": "Time zone line", "lon": -84.98, "lat": 30.45}]},
     "facts": [{"claim": "Most of the Florida Panhandle, west of the Apalachicola River, is in the Central Time Zone", "source": "US Department of Transportation"},
               {"claim": "Panama City Beach has about 27 miles of beaches", "source": "Visit Panama City Beach"}],
     "beats": [
        {"say": "GTA 6's Port Gellhorn is Florida's forgotten coast: the Panhandle.", "head": ["PORT GELLHORN = ", "PANHANDLE", ""], "focus": "all", "tilt": 10},
        {"say": "It looks a lot like Panama City Beach, with cheap motels and strip malls.", "head": ["LOOKS LIKE ", "PANAMA CITY", ""], "show": ["pin:pcb"], "focus": "pin:pcb"},
        {"say": "The real one has miles and miles of white sand.", "head": ["MILES OF ", "SAND", ""], "focus": "pin:pcb",
         "card": {"big": "27 mi", "line": "of beaches in Panama City Beach", "src": "Visit Panama City Beach"}},
        {"say": "Now the weird part: this river splits Florida in two.", "head": ["ONE RIVER, ", "TWO CLOCKS", ""], "show": ["pin:tz"], "focus": "pin:tz"},
        {"say": "West of it, most of the Panhandle runs one hour behind Miami.", "head": ["ONE HOUR ", "BEHIND", ""], "show": ["pin:pen"], "focus": "all",
         "card": {"big": "1 hour", "line": "the Panhandle's clock vs Miami's", "src": "US Department of Transportation"}},
        {"say": "Same state, two time zones.", "head": ["SAME STATE, ", "2 CLOCKS", ""], "focus": "pin:tz"},
        {"say": "Did you know Florida had two time zones?", "head": ["DID YOU ", "KNOW", "?"], "ask": True, "focus": "pin:tz"}]},
    {"ep": 6, "topic": "leonida_wildlife",
     "title": "GTA 6's Wild Animals vs Real Florida's 🐊🐍",
     "description": "GTA 6 is full of gators. Real Florida has more than a million, plus pythons, crocodiles and rare panthers. "
                    "Leonida vs Real Life, episode 6. #gta6 #gta6animals #florida #alligator #everglades",
     "pinned": "Which animal are you running from first? 👇",
     "data": {"focus": "USA", "bbox": FLORIDA, "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "pan", "name": "Panthers", "lon": -81.35, "lat": 26.15},
                       {"id": "croc", "name": "Crocodiles", "lon": -80.75, "lat": 25.15},
                       {"id": "py", "name": "Pythons", "lon": -80.75, "lat": 25.65}]},
     "facts": [{"claim": "Florida has about 1.3 million wild alligators, found in all 67 counties", "source": "Florida Fish and Wildlife Conservation Commission"},
               {"claim": "There are about 120 to 230 adult Florida panthers in the wild", "source": "Florida Fish and Wildlife Conservation Commission"}],
     "beats": [
        {"say": "GTA 6 is full of gators. Real Florida has way more than you think.", "head": ["REAL FLORIDA ", "GATORS", ""], "focus": "all", "tilt": 10},
        {"say": "There are over a million wild alligators, in every county of the state.", "head": ["OVER A ", "MILLION", ""], "focus": "all",
         "card": {"big": "1.3M", "line": "wild alligators in Florida", "src": "Florida Fish and Wildlife Conservation Commission"}},
        {"say": "Crocodiles live here too, but only at the very southern tip.", "head": ["CROCS AT ", "THE TIP", ""], "show": ["pin:croc"], "focus": "pin:croc"},
        {"say": "Giant pythons live wild in the Everglades.", "head": ["PYTHONS ", "IN THE SWAMP", ""], "show": ["pin:py"], "focus": "pin:py"},
        {"say": "And the rarest: the Florida panther, hiding in the southwest.", "head": ["THE ", "PANTHER", ""], "show": ["pin:pan"], "focus": "pin:pan"},
        {"say": "Only a couple hundred are left in the wild.", "head": ["ONLY ", "~200", " LEFT"], "focus": "pin:pan",
         "card": {"big": "120-230", "line": "adult Florida panthers in the wild", "src": "Florida Fish and Wildlife Conservation Commission"}},
        {"say": "Which one are you running from first?", "head": ["RUN FROM ", "WHICH", "?"], "ask": True, "focus": "pin:py"}]},
    {"ep": 7, "topic": "leonida_vice_city",
     "title": "GTA 6's Vice City vs Real Miami: How Close Is It? 🌴",
     "description": "Ocean Beach is South Beach, Little Cuba is Little Havana, and Vice-Dale County is Miami-Dade. "
                    "Leonida vs Real Life, episode 7. #gta6 #vicecity #miami #gta6map #southbeach",
     "pinned": "Vice City or real Miami: where would you rather live? 👇",
     "data": {"focus": "USA", "bbox": [-80.36, 25.68, -80.08, 25.90], "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "beach", "name": "Ocean Beach", "lon": -80.132, "lat": 25.782},
                       {"id": "cuba", "name": "Little Cuba", "lon": -80.220, "lat": 25.766},
                       {"id": "port", "name": "The port", "lon": -80.168, "lat": 25.776}]},
     "facts": [{"claim": "In GTA 6, Vice City is in Vice-Dale County, a nod to Miami-Dade County", "source": "Rockstar Games"},
               {"claim": "Miami-Dade County had about 2.7 million people in the 2020 census", "source": "US Census 2020"},
               {"claim": "Miami Beach's Art Deco district, listed in 1979, was the first 20th-century district on the US National Register of Historic Places", "source": "National Park Service"}],
     "beats": [
        {"say": "GTA 6's Vice City is Miami. Here's how close the copy is.", "head": ["VICE CITY IS ", "MIAMI", ""], "focus": "all", "tilt": 10},
        {"say": "The game puts it in Vice-Dale County. In real life: Miami-Dade.", "head": ["VICE-DALE = ", "MIAMI-DADE", ""], "focus": "all",
         "card": {"big": "2.7M", "line": "people live in real Miami-Dade", "src": "US Census 2020"}},
        {"say": "Ocean Beach is South Beach, on the thin island across the bay.", "head": ["OCEAN BEACH = ", "SOUTH BEACH", ""], "show": ["pin:beach"], "focus": "pin:beach",
         "card": {"big": "1979", "line": "its Art Deco became a protected historic district", "src": "National Park Service"}},
        {"say": "Little Cuba is the game's Little Havana.", "head": ["LITTLE CUBA = ", "LITTLE HAVANA", ""], "show": ["pin:cuba"], "focus": "pin:cuba"},
        {"say": "Even the cruise port islands in the bay are there.", "head": ["THE PORT? ", "COPIED", ""], "show": ["pin:port"], "focus": "pin:port"},
        {"say": "Vice City or real Miami: where would you rather live?", "head": ["VICE CITY OR ", "MIAMI", "?"], "ask": True, "focus": "pin:port"}]},
]


YEARS_TITLE = "GTA THROUGH THE YEARS"
US = [-127.0, 14.0, -55.0, 58.0]
YEARS = [
    {"ep": 1, "canvas": "map", "topic": "gta_cities",
     "title": "Every GTA City Is a Real American City 🗺️",
     "description": "Liberty City, Vice City, Los Santos, San Fierro, Las Venturas: the real cities behind every GTA. "
                    "GTA Through the Years, episode 1. #gta6 #gta #gtav #vicecity #libertycity",
     "pinned": "Which real city should the next GTA copy? 👇",
     "data": {"focus": "USA", "bbox": US, "cities": 0, "city_labels": 0, "areas": [],
              "pins": [{"id": "lc", "name": "Liberty City", "lon": -74.0, "lat": 40.71},
                       {"id": "vc", "name": "Vice City", "lon": -80.19, "lat": 25.77},
                       {"id": "ls", "name": "Los Santos", "lon": -118.24, "lat": 34.05},
                       {"id": "sf", "name": "San Fierro", "lon": -122.42, "lat": 37.77},
                       {"id": "lv", "name": "Las Venturas", "lon": -115.14, "lat": 36.17}]},
     "facts": [{"claim": "Liberty City, the setting of GTA III (2001) and GTA IV (2008), is based on New York City", "source": "Rockstar Games"},
               {"claim": "GTA London 1969 (1999) is set in London, the only GTA city outside the United States", "source": "Rockstar Games"}],
     "beats": [
        {"say": "Every GTA city is a real American city. Here's which one.", "head": ["EVERY GTA CITY ", "IS REAL", ""], "focus": "all", "tilt": 8},
        {"say": "Liberty City is New York: GTA III in 2001, GTA IV in 2008.", "head": ["LIBERTY CITY = ", "NEW YORK", ""], "show": ["pin:lc"], "focus": "pin:lc"},
        {"say": "Vice City is Miami: first in 2002, and again in GTA 6.", "head": ["VICE CITY = ", "MIAMI", ""], "show": ["pin:vc"], "focus": "pin:vc"},
        {"say": "Los Santos is Los Angeles, the city of San Andreas and GTA V.", "head": ["LOS SANTOS = ", "L.A.", ""], "show": ["pin:ls"], "focus": "pin:ls"},
        {"say": "San Andreas added San Francisco and Las Vegas too.", "head": ["PLUS ", "SF + VEGAS", ""], "show": ["pin:sf", "pin:lv"], "focus": "pin:ls"},
        {"say": "Only one GTA city was ever outside the US: London, in 1999.", "head": ["ONLY ONE ", "LEFT THE US", ""], "focus": "all",
         "card": {"big": "1", "line": "GTA city outside the US: London", "src": "Rockstar Games"}},
        {"say": "Which city should the next GTA copy?", "head": ["NEXT GTA: ", "WHERE", "?"], "ask": True, "focus": "all"}]},
    {"ep": 2, "canvas": "versus", "topic": "gta_waits",
     "title": "GTA 6 Took 13 Years. Here's Every GTA Wait ⏳",
     "description": "Vice City took 1 year. GTA 6 took 13. The wait for every Grand Theft Auto. "
                    "GTA Through the Years, episode 2. #gta6 #gta #gtav #rockstargames",
     "pinned": "How long did you wait for GTA 6? 👇",
     "data": {"items": [{"id": "vc", "label": "Vice City", "value": 1, "display": "1 yr"},
                        {"id": "g4", "label": "GTA IV", "value": 4, "display": "4 yrs"},
                        {"id": "g5", "label": "GTA V", "value": 5, "display": "5 yrs"},
                        {"id": "g6", "label": "GTA 6", "value": 13, "display": "13 yrs"}]},
     "facts": [{"claim": "GTA III came out in 2001 and GTA Vice City in 2002; San Andreas in 2004 and GTA IV in 2008", "source": "Rockstar Games"},
               {"claim": "GTA V came out in 2013 and GTA 6 on November 19, 2026", "source": "Rockstar Games"}],
     "beats": [
        {"say": "GTA 6 took 13 years. Here is how crazy that is.", "head": ["GTA 6 TOOK ", "13 YEARS", ""], "show": ["item:g6"], "focus": "all"},
        {"say": "Vice City came out just one year after GTA III.", "head": ["VICE CITY: ", "1 YEAR", ""], "show": ["item:vc"], "focus": "all"},
        {"say": "GTA IV took four years after San Andreas.", "head": ["GTA IV: ", "4 YEARS", ""], "show": ["item:g4"], "focus": "all"},
        {"say": "GTA V took five years after GTA IV.", "head": ["GTA V: ", "5 YEARS", ""], "show": ["item:g5"], "focus": "all"},
        {"say": "Now look at GTA 6 next to them.", "head": ["NOW LOOK AT ", "GTA 6", ""], "pulse": ["item:g6"], "focus": "all"},
        {"say": "A kid born when GTA V came out was 13 when GTA 6 did.", "head": ["BORN AT GTA V, ", "13", " AT GTA 6"], "pulse": ["item:g6"], "focus": "all",
         "card": {"big": "13 yrs", "line": "from GTA V (2013) to GTA 6 (2026)", "src": "Rockstar Games"}},
        {"say": "How long did you wait for GTA 6?", "head": ["HOW LONG ", "DID YOU WAIT", "?"], "ask": True, "focus": "all"}]},
    {"ep": 3, "canvas": "versus", "topic": "gta5_vs_all",
     "title": "GTA V Sold Almost As Much As Every Other GTA Combined 🤯",
     "description": "GTA V: over 230 million copies. Every other GTA together: about 245 million. Source: Take-Two Interactive. "
                    "GTA Through the Years, episode 3. #gta6 #gtav #gta #rockstargames",
     "pinned": "Can GTA 6 beat GTA V? 👇",
     "data": {"items": [{"id": "v", "label": "GTA V", "value": 230, "display": "230M"},
                        {"id": "rest", "label": "every other GTA", "value": 245, "display": "245M"}]},
     "facts": [{"claim": "GTA V has sold over 230 million units", "source": "Take-Two Interactive, August 2026"},
               {"claim": "The Grand Theft Auto series has sold almost 475 million units in total", "source": "Take-Two Interactive, August 2026"}],
     "beats": [
        {"say": "GTA V sold so much it almost beats every other GTA combined.", "head": ["GTA V VS ", "ALL GTAS", ""], "show": ["item:v"], "focus": "all"},
        {"say": "Since 2013, GTA V has sold over 230 million copies.", "head": ["", "230 MILLION", " COPIES"], "focus": "item:v",
         "card": {"big": "230M+", "line": "copies of GTA V sold", "src": "Take-Two Interactive"}},
        {"say": "The whole series has sold almost 475 million.", "head": ["THE WHOLE SERIES: ", "475M", ""], "focus": "all"},
        {"say": "So every other GTA put together: about 245 million.", "head": ["ALL THE REST: ", "245M", ""], "show": ["item:rest"], "focus": "all"},
        {"say": "One game is almost half of everything GTA ever sold.", "head": ["ONE GAME, ", "ALMOST HALF", ""], "pulse": ["item:v"], "focus": "all"},
        {"say": "Can GTA 6 beat it?", "head": ["CAN GTA 6 ", "BEAT IT", "?"], "ask": True, "focus": "all"}]},
    {"ep": 4, "canvas": "versus", "topic": "gta_prices",
     "title": "Is GTA 6 Really Expensive? Every GTA Price in Today's Money 💸",
     "description": "GTA III cost $49.99 in 2001, about $92 today. GTA V cost $59.99 in 2013, about $84 today. GTA 6: $79.99. "
                    "Inflation from the US CPI. GTA Through the Years, episode 4. #gta6 #gta #gtav #gaming",
     "pinned": "Is $80 too much for GTA 6? 👇",
     "data": {"items": [{"id": "g3", "label": "GTA III, 2001", "value": 92, "display": "$92"},
                        {"id": "g5", "label": "GTA V, 2013", "value": 84, "display": "$84"},
                        {"id": "g6", "label": "GTA 6, 2026", "value": 80, "display": "$80"}]},
     "facts": [{"claim": "GTA III launched at $49.99 in 2001, which is roughly $90 to $95 in 2026 dollars using the US CPI", "source": "BLS CPI inflation calculator"},
               {"claim": "GTA V launched at $59.99 in 2013, which is roughly $82 to $87 in 2026 dollars using the US CPI", "source": "BLS CPI inflation calculator"},
               {"claim": "GTA 6's standard edition costs $79.99", "source": "Rockstar Games"}],
     "beats": [
        {"say": "Everyone says GTA 6 is expensive at 80 dollars. Is it?", "head": ["IS GTA 6 ", "EXPENSIVE", "?"], "show": ["item:g6"], "focus": "all"},
        {"say": "GTA III cost 50 dollars in 2001. In today's money, that's about 92.", "head": ["GTA III: ", "$92 TODAY", ""], "show": ["item:g3"], "focus": "all"},
        {"say": "GTA V cost 60 dollars in 2013. Today, that's about 84.", "head": ["GTA V: ", "$84 TODAY", ""], "show": ["item:g5"], "focus": "all"},
        {"say": "And GTA 6 costs 80 dollars.", "head": ["GTA 6: ", "$80", ""], "pulse": ["item:g6"], "focus": "all"},
        {"say": "After inflation, GTA 6 is the cheapest of the three.", "head": ["THE ", "CHEAPEST", " ONE"], "pulse": ["item:g6"], "focus": "all"},
        {"say": "Still too expensive for you?", "head": ["STILL ", "TOO MUCH", "?"], "ask": True, "focus": "all"}]},
]

# the series, in the order they run: (key, masthead tag, episodes)
ALL = [("leonida", SERIES, EPISODES), ("years", YEARS_TITLE, YEARS)]


def load():
    st = json.loads(STATE.read_text()) if STATE.exists() else {"done": [], "last": None}
    st["done"] = [d if isinstance(d, str) else f"leonida:{d}" for d in st["done"]]   # old entries were Leonida episode numbers
    return st


def build(key, ep, check=True):
    """Fact check, props, render. Returns (name, final) or raises."""
    from engine import autoexplain as ax
    _, tag, eps = next(s for s in ALL if s[0] == key)
    e = next(x for x in eps if x["ep"] == ep)
    spec = {"canvas": e.get("canvas", "map"), **{k: e[k] for k in ("topic", "title", "description", "data", "beats", "facts")}, "pinned": e["pinned"]}
    if check:
        ok, info = ax.factcheck(ax.Meter(), spec)
        if not ok:
            raise ValueError(f"facts did not pass: {info}")
    props = ax.to_props(spec)
    props["series"] = f"{tag} · EP {ep}"
    name = f"series__{e['topic']}"
    out = MEDIA_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    final, _ = ax.render(props, out, name)
    (out / "upload.json").write_text(json.dumps({"topic": name, "title": e["title"], "description": e["description"],
                                                 "pinned_comment": e["pinned"], "file": str(final)}, indent=2, ensure_ascii=False))
    return name, final


def next_episode(dry=False, today=None):
    """Today's episode (one a day, the series in order), or (None, None) when all are done, one already ran today, or it failed."""
    from engine.texts import warn
    today = (today or date.today()).isoformat()
    st = load()
    left = [(k, tag, e["ep"]) for k, tag, eps in ALL for e in eps if f"{k}:{e['ep']}" not in st["done"]]
    if not left or st.get("last") == today:
        return None, None
    key, tag, ep = left[0]
    try:
        name, final = build(key, ep)
    except Exception as e:
        if not dry:
            warn(f"🌴 {tag} EP {ep} skipped today: {str(e)[:300]}")
        print(f"      series failed: {e}")
        return None, None
    if not dry:
        st["done"].append(f"{key}:{ep}")
        st["last"] = today
        STATE.write_text(json.dumps(st, indent=2))
    return name, final


if __name__ == "__main__":
    import subprocess
    import time
    from dotenv import load_dotenv
    load_dotenv(".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", choices=[s[0] for s in ALL], default="leonida")
    ap.add_argument("--ep", type=int, default=1)
    ap.add_argument("--nocheck", action="store_true", help="skip the fact check")
    a = ap.parse_args()
    name, final = build(a.series, a.ep, not a.nocheck)
    print(f"      rendered: {final}")
    subprocess.run(["osascript", "-e", 'quit app "QuickTime Player"'])
    time.sleep(2)                                     # QuickTime needs a moment to close before open works
    subprocess.run(["open", str(final)])
