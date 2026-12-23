"""The GTA series: 96 episodes in 4 shows, two a day in the explainer slots (3:07 and 7:13 PM), from Dec 21 2026.

Our best format (Dec 13-19: 1,282 views a reel, the only format YouTube's Shorts feed pushes), and the hand-made
Leonida / GTA Through the Years episodes ran out. Each episode here is a brief (the angle and the facts it stands on);
at post time the writer turns it into a full spec for engine/autoexplain.py's canvases, in the style of the hand-made
episodes (engine/leonida.py). Then the same gates as every explainer: the web fact check (one fix), the frames check
(7/10, one fix). An episode that fails is retried on a later day, after the rest of the queue moved on.

    python -m engine.gtaseries --slug gta3_3d             render one episode (no posting) and open it
    python -m engine.gtaseries --list                     the queue, with what's done
"""
import argparse
import json
from datetime import date

from config import DATA_DIR, MEDIA_DIR
from engine.autoexplain import PASS

STATE = DATA_DIR / "gtaseries.json"
PER_DAY = 2
SHOWS = {"leon": "LEONIDA VS REAL LIFE", "years": "GTA THROUGH THE YEARS", "fla": "FLORIDA & MIAMI EXPLAINED", "rec": "GAMING RECORDS"}
EP0 = {"leon": 7, "years": 4}            # the hand-made episodes already used these numbers (engine/leonida.py)

# (show, slug, canvas, brief). Briefs give the angle and the facts the writer must check; the writer may drop a fact it can't stand on.
B = [
 # ---------- LEONIDA VS REAL LIFE: the real Florida behind GTA 6's map ----------
 ("leon", "leon_hurricanes", "map", "How often hurricanes really hit Miami and South Florida, the real weather behind Vice City. NOAA landfall counts; Hurricane Andrew (1992, Category 5) hit near Homestead, just south of Miami."),
 ("leon", "leon_okeechobee", "map", "Lake Okeechobee, the giant lake in the middle of Florida (about 730 square miles, Florida's largest lake), next to GTA 6's Ambrosia region. You can't see across it."),
 ("leon", "leon_overseas_railroad", "map", "Before the Keys had a highway they had a train: Henry Flagler's Overseas Railroad reached Key West in 1912, a 1935 hurricane wrecked it, and it became the Overseas Highway in 1938. GTA 6's Leonida Keys copy that road."),
 ("leon", "leon_space_coast", "map", "Real Florida launches rockets: Cape Canaveral and Kennedy Space Center on the Space Coast, about 200 miles north of Miami. Does Leonida have its own?"),
 ("leon", "leon_dry_tortugas", "map", "Past the end of the Keys: Dry Tortugas National Park and Fort Jefferson, about 70 miles west of Key West, reachable only by boat or seaplane."),
 ("leon", "leon_cuba_90", "map", "Key West is closer to Cuba than to Miami: about 90 miles to Cuba, about 160 miles to Miami. The southern end of the real road the Leonida Keys copy."),
 ("leon", "leon_miami_vs_la", "versus", "Vice City vs Los Santos, real size: Miami-Dade County (about 2.7 million people) vs Los Angeles County (about 9.7 million). GTA V's city is based on the much bigger one."),
 ("leon", "leon_florida_vs_california", "versus", "Leonida vs San Andreas, the real states: Florida (about 65,800 sq mi, about 23 million people) vs California (about 163,700 sq mi, about 39 million people)."),
 ("leon", "leon_pop_boom", "versus", "Florida grew a lot since GTA Vice City came out: about 16.7 million people in 2002 vs about 23 million now (US Census). That's who GTA 6's Leonida is based on."),
 ("leon", "leon_coastline", "versus", "Florida has the longest coastline in the lower 48: NOAA's tidal shoreline is about 8,436 miles for Florida vs about 3,427 for California."),
 ("leon", "leon_sinkholes", "map", "Florida's ground is limestone, so it has more sinkholes than any other state; the 'sinkhole alley' around Tampa and Orlando. Real geology GTA 6 could use."),
 ("leon", "leon_pythons", "map", "Burmese pythons took over the Everglades (the real Grassrivers): tens of thousands are estimated, and Florida runs a yearly Python Challenge hunt."),
 ("leon", "leon_islands", "versus", "Florida has more islands than almost any state: about 4,500 islands of 10 acres or more, second only to Alaska. The Leonida Keys are only a few of them."),
 ("leon", "leon_lightning", "map", "Florida is the lightning capital of the US: the most lightning strikes per square mile of any state (Vaisala lightning report). The storms GTA 6's weather copies."),
 ("leon", "leon_cruise_port", "versus", "Vice City's cruise port copies PortMiami, the busiest cruise port in the world: about 8 million cruise passengers in 2024."),
 ("leon", "leon_tourists", "versus", "Florida gets about 140 million visitors a year (Visit Florida) vs about 23 million people who live there. Leonida is a tourist state too."),
 ("leon", "leon_springs", "map", "Florida has over 1,000 freshwater springs, one of the biggest concentrations on Earth, most in the north and center of the state."),
 ("leon", "leon_tamiami", "map", "The Tamiami Trail (US 41), opened 1928, the road across the Everglades from Tampa to Miami. Driving it means crossing real Grassrivers."),
 ("leon", "leon_brightline", "map", "Florida has a private high-speed train: Brightline, Miami to Orlando since 2023, about 235 miles. Could Leonida have trains?"),
 ("leon", "leon_reef", "map", "The Florida Reef along the Keys is the only living coral barrier reef in the continental US, about 360 miles long (NOAA)."),
 ("leon", "leon_gator_croc", "map", "South Florida is the only place in the world where alligators and crocodiles live side by side (the Everglades). GTA 6's Leonida has gators."),
 ("leon", "leon_sea_level", "map", "Miami Beach fights the sea: it has spent hundreds of millions on pumps and raised roads, and South Florida floods at high tide on sunny days ('king tides')."),
 # ---------- GTA THROUGH THE YEARS ----------
 ("years", "gta1_1997", "flow", "Where it all started: Grand Theft Auto (1997) by DMA Design in Scotland, top-down, three cities: Liberty City, San Andreas, Vice City. All three came back in 3D."),
 ("years", "gta2_1999", "flow", "GTA 2 (1999): the forgotten one, set in a future 'Anywhere City', with gangs you could work for. The last top-down main GTA."),
 ("years", "gta_london", "map", "GTA London 1969 (1999): the only GTA set outside the US, an expansion for the first game. London vs every other GTA city."),
 ("years", "gta3_3d", "flow", "GTA III (2001) took the series to 3D and became the best-selling game of 2001 in the US, a few weeks after it came out. The start of the modern GTA."),
 ("years", "gta_vc_2002", "versus", "GTA Vice City (2002) came out just one year after GTA III, set in 1986 Miami, and was the best-selling game of 2002 in the US. GTA 6 goes back there."),
 ("years", "gta_sa_map", "map", "GTA San Andreas (2004): three cities (Los Santos, San Fierro, Las Venturas) on one map, based on LA, San Francisco and Las Vegas. The best-selling PS2 game ever."),
 ("years", "gta_psp", "flow", "GTA went handheld: Liberty City Stories (2005) and Vice City Stories (2006) on the PSP, and Chinatown Wars (2009) on the Nintendo DS."),
 ("years", "gta4_budget", "versus", "GTA IV (2008) cost about $100 million to make, one of the most expensive games ever at the time, and made about $500 million in its first week."),
 ("years", "gta5_billion", "versus", "GTA V made $1 billion in 3 days (2013), faster than any entertainment product before it, film or game (Guinness World Records)."),
 ("years", "gta_online", "breakdown", "GTA Online (2013) kept GTA V alive for over a decade and has made billions from Shark Cards; it's why GTA V kept selling."),
 ("years", "gta5_three_gens", "flow", "GTA V came out on three console generations: PS3/Xbox 360 (2013), PS4/Xbox One (2014), PS5/Xbox Series (2022). No other game did that so big."),
 ("years", "gta_trilogy", "flow", "The GTA Trilogy Definitive Edition (2021) remastered GTA III, Vice City and San Andreas, and launched so buggy that Rockstar apologized."),
 ("years", "rockstar_north", "map", "GTA is made in Scotland: DMA Design started in Dundee, became Rockstar North in Edinburgh. GTA's American cities come from a Scottish studio."),
 ("years", "rockstar_games", "versus", "Rockstar's other hits: Red Dead Redemption 2 (2018) sold over 70 million copies vs GTA V's 220 million plus (Take-Two). Same studio, two giants."),
 ("years", "gta_radio", "versus", "GTA radio stations grew with every game: GTA III had 9, San Andreas 11, GTA IV 19, GTA V over 15 plus talk radio. Music is half of GTA."),
 ("years", "gta_metacritic", "versus", "GTA's best review scores (Metacritic): GTA IV 98, GTA III 97, GTA V 97, Vice City 95, San Andreas 95. Among the best-reviewed games ever."),
 ("years", "gta_hot_coffee", "flow", "The Hot Coffee scandal (2005): a hidden mini-game in San Andreas got the game re-rated Adults Only in the US and pulled from stores until a fixed version shipped. Keep it family-friendly: no details of the mini-game."),
 ("years", "gta_vs_cod", "versus", "GTA vs Call of Duty: the GTA series (about 450 million+ copies) vs the whole Call of Duty series (about 500 million+). One game, GTA V, does most of GTA's work."),
 ("years", "gta_banned", "map", "Countries that banned or pulled GTA games at some point (for example Thailand pulled GTA IV in 2008). Only list cases well-documented by major news sources."),
 ("years", "gta_cars_real", "versus", "GTA cars are real cars with new names: the Infernus is a Lamborghini, the Banshee a Dodge Viper, the Cheetah a Ferrari. Well-known fan-documented pairs only."),
 ("years", "gta5_most_profitable", "versus", "GTA V is the most profitable entertainment product ever: over $8 billion in estimated revenue, more than the highest-grossing movie (Avatar, about $2.9B)."),
 ("years", "gta6_trailer", "versus", "The first GTA 6 trailer (December 2023) got about 90 million YouTube views in 24 hours, a record for a non-music video at the time."),
 ("years", "gta6_delays", "flow", "Every GTA 6 date: announced Feb 2022, trailer Dec 2023 ('2025'), delayed to May 26 2026, then to November 19 2026, when it came out."),
 ("years", "gta_lucia", "flow", "Lucia is GTA's first female lead in the 3D era: every protagonist since GTA III was a man until GTA 6's Jason and Lucia. (The top-down games had selectable characters.)"),
 ("years", "gta_budgets", "versus", "GTA budgets over time: GTA IV about $100 million, GTA V about $265 million including marketing. GTA 6 is reported far higher; only use reported numbers with their source."),
 ("years", "gta_sales_each", "versus", "Copies sold per GTA: GTA V about 220 million+, San Andreas about 27.5 million, GTA IV about 25 million+, Vice City about 17.5 million. GTA V dwarfs them."),
 ("years", "gta_advance", "flow", "GTA Advance (2004) on the Game Boy Advance: a top-down GTA set in Liberty City, the series' strangest spin-off."),
 ("years", "gta_wanted", "flow", "How the wanted level changed: from GTA III's six stars to GTA V's five stars. Only facts about the games, no real crime."),
 # ---------- FLORIDA & MIAMI EXPLAINED ----------
 ("fla", "fla_cost_living", "versus", "Living in real Vice City costs more: Miami rents vs the US average (median rent data from a well-known source like Zillow or the Census)."),
 ("fla", "fla_miami_vice", "flow", "Miami Vice (1984 to 1989), the TV show that made 80s Miami pastel and neon, and the main inspiration for GTA Vice City (2002)."),
 ("fla", "fla_scarface", "flow", "Scarface (1983) is set in Miami, and GTA Vice City borrows from it heavily (Tommy Vercetti's mansion). Movie facts only, nothing glamorizing drugs."),
 ("fla", "fla_no_income_tax", "versus", "Florida has no state income tax, one of nine states. What that means for someone earning $60,000 vs a high-tax state like California."),
 ("fla", "fla_little_havana", "flow", "Little Havana: the Mariel boatlift of 1980 brought about 125,000 Cubans to Florida in six months; Miami became the capital of Cuban America. GTA 6 has Little Cuba."),
 ("fla", "fla_river_of_grass", "map", "The Everglades isn't a swamp, it's a slow river about 60 miles wide, flowing from Lake Okeechobee to Florida Bay ('River of Grass', Marjory Stoneman Douglas, 1947)."),
 ("fla", "fla_key_west", "map", "Key West, the southernmost city in the continental US: the Southernmost Point buoy, 90 miles to Cuba, and Mile Marker 0 of US 1."),
 ("fla", "fla_oranges", "versus", "Florida's orange crop collapsed: about 240 million boxes in 1998 vs about 12 million recently (USDA), after citrus greening disease and hurricanes."),
 ("fla", "fla_spring_break", "map", "Florida's spring break towns: Daytona, Panama City Beach, Fort Lauderdale, Miami Beach, and how Miami Beach cracked down on spring break crowds in 2023 and 2024."),
 ("fla", "fla_retirees", "versus", "Florida has one of the oldest populations in the US: about 1 in 5 people is 65 or older (US Census)."),
 ("fla", "fla_daytona", "map", "The Daytona 500, NASCAR's biggest race, at Daytona International Speedway since 1959: 200 laps, 500 miles."),
 ("fla", "fla_inter_miami", "versus", "Messi in Miami: Inter Miami signed Lionel Messi in 2023 and their season tickets and Apple TV subscriptions jumped. Only use reported numbers."),
 ("fla", "fla_2008_crash", "versus", "Florida's 2008 housing crash: home prices fell about 50% from the peak in Miami (Case-Shiller Miami index), then came back past the old high."),
 ("fla", "fla_brickell", "map", "Brickell, Miami's banking district: one of the densest skylines in the US now, most of it built after 2000."),
 ("fla", "fla_andrew", "map", "Hurricane Andrew (August 1992), Category 5, hit just south of Miami; about $27 billion in damage at the time, one of the costliest US hurricanes."),
 ("fla", "fla_disney", "versus", "Walt Disney World is huge: about 25,000 acres, roughly the size of San Francisco, and its own government district."),
 ("fla", "fla_flamingos", "map", "Wild flamingos came back to Florida: after Hurricane Idalia (2023) dozens were blown north and spotted across the state, rare in the wild there for a century."),
 ("fla", "fla_foreign_born", "versus", "Miami-Dade is one of the most international places in the US: about half of its people were born in another country (US Census), vs about 14% for the US."),
 ("fla", "fla_heat", "versus", "Miami heat: the city now gets many more days with a heat index above 105°F than decades ago. Only use a well-sourced count (NOAA or a major newspaper analysis)."),
 ("fla", "fla_skyline", "versus", "Miami's skyline grew: the number of buildings over 500 feet in Miami then vs now (Council on Tall Buildings / Emporis data)."),
 ("fla", "fla_airboats", "flow", "Airboats: how a flat boat with an airplane propeller became the Everglades' car, and why they're so loud. GTA 6's Grassrivers has them."),
 ("fla", "fla_stone_crab", "flow", "Florida stone crabs: fishermen take one claw and throw the crab back alive; the claw grows back. A real Florida Keys business."),
 # ---------- GAMING RECORDS ----------
 ("rec", "rec_biggest_launches", "versus", "The biggest launches in entertainment: GTA V's $1 billion in 3 days vs Avengers: Endgame's $1.2 billion opening weekend worldwide. Games vs movies."),
 ("rec", "rec_expensive_games", "versus", "The most expensive games ever made, by reported budget (development plus marketing). Only reported numbers, each with its source."),
 ("rec", "rec_best_selling", "versus", "The best-selling games of all time: Minecraft (over 300 million) vs GTA V (over 220 million) vs Tetris (EA version) vs Wii Sports (about 83 million)."),
 ("rec", "rec_gta_minecraft", "versus", "GTA V vs Minecraft, the two best-selling games ever: copies sold and years on sale. Minecraft wins copies, GTA V wins money."),
 ("rec", "rec_twitch_launch", "versus", "Most-watched games on Twitch on launch: peak concurrent viewers records. Only use numbers from TwitchTracker or StreamsCharts."),
 ("rec", "rec_longest_dev", "versus", "The longest game developments: Duke Nukem Forever (about 15 years), GTA 6 (about 13 years after GTA V), Team Fortress 2 (about 9 years)."),
 ("rec", "rec_highest_grossing", "versus", "Highest-grossing games ever (total revenue): GTA V, Honor of Kings, Fortnite, Pokemon. Only well-sourced estimates."),
 ("rec", "rec_ps5_xbox", "versus", "PS5 vs Xbox Series X|S: consoles sold. Sony's reported PS5 number vs the best public estimate for Xbox (Microsoft doesn't report it); say so."),
 ("rec", "rec_industry", "breakdown", "Games make more money than movies and music combined: global games revenue (about $180 billion, Newzoo) vs box office vs recorded music."),
 ("rec", "rec_fastest_selling", "versus", "Fastest-selling games: GTA V, Hogwarts Legacy, Pokemon Scarlet and Violet (10 million in 3 days). Only publisher-reported numbers."),
 ("rec", "rec_game_prices", "versus", "Game prices over 40 years in today's money: NES games in 1990 vs $60 in 2005 vs $70 now vs GTA 6's $80. Inflation-adjusted with the US CPI."),
 ("rec", "rec_buyouts", "versus", "The biggest gaming buyouts: Microsoft bought Activision Blizzard for $69 billion (2023), Take-Two bought Zynga for $12.7 billion (2022)."),
 ("rec", "rec_delays", "flow", "Famous game delays: Cyberpunk 2077 slipped three times, GTA 6 twice, Duke Nukem Forever for over a decade."),
 ("rec", "rec_best_consoles", "versus", "Best-selling consoles ever: PS2 (about 160 million), Nintendo DS (about 154 million), Nintendo Switch (over 150 million), Game Boy (about 119 million)."),
 ("rec", "rec_mobile", "breakdown", "Most game money comes from phones: about half of global games revenue is mobile, the rest console and PC (Newzoo)."),
 ("rec", "rec_steam_record", "versus", "Steam's record for people online at once: over 40 million concurrent users (SteamDB). How that compares with a big city."),
 ("rec", "rec_gamers", "versus", "About 3.3 billion people play video games (Newzoo), roughly 4 in 10 people on Earth."),
 ("rec", "rec_avg_age", "versus", "The average gamer isn't a kid: the average US video game player is in their mid-30s (Entertainment Software Association)."),
 ("rec", "rec_rdr2", "versus", "Red Dead Redemption 2 by numbers: over 70 million copies, 8 years of development, one of the best-reviewed games ever (Metacritic 97)."),
 ("rec", "rec_next_gta", "map", "Where should the GTA after GTA 6 go? Real cities fans keep asking for (London, Tokyo, Rio, Chicago) on a world map. Ends on a poll question. Facts: just each city's population."),
]
SHOWS_ORDER = ["leon", "years", "fla", "rec"]


def queue():
    """The briefs in posting order: the shows take turns, so no two episodes of one show run back to back."""
    per = {k: [b for b in B if b[0] == k] for k in SHOWS_ORDER}
    out = []
    while any(per.values()):
        for k in SHOWS_ORDER:
            if per[k]:
                out.append(per[k].pop(0))
    return out


def load():
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    st.setdefault("done", []); st.setdefault("fails", {}); st.setdefault("days", {})
    return st


def example():
    """A hand-made series episode, as the model of the style (engine/leonida.py)."""
    from engine import leonida
    e = next(x for x in leonida.YEARS if x["topic"] == "gta_waits")
    return {k: e[k] for k in ("canvas", "topic", "title", "description", "pinned", "data", "beats", "facts")}


def write(meter, brief, fix=None, prev=None):
    from engine import autoexplain as ax
    show, slug, canvas, angle = brief
    sys_blocks = [{"type": "text", "text": ax.GUIDE + "\nEXAMPLE (a breakdown):\n" + json.dumps(ax.EXAMPLE, ensure_ascii=False)
                   + "\n\nEXAMPLE (an episode of our GTA series, the style to copy: short spoken lines, one idea per beat, GTA fans 13 to 25):\n"
                   + json.dumps(example(), ensure_ascii=False), "cache_control": {"type": "ephemeral"}}]
    if fix:
        user = f"Fix this spec. Problems:\n{fix}\n\nSpec:\n{json.dumps(prev, ensure_ascii=False)}\n\nReply with the whole fixed spec JSON only."
    else:
        user = (f"Write one episode of our series {SHOWS[show]}. Canvas: {canvas}. topic: \"{slug}\".\nThe brief: {angle}\n"
                f"Use the brief's numbers only if you're sure they are right; correct or drop any that aren't. Every number in facts needs a source "
                f"that states it plainly. Tie it to GTA 6 or Vice City/Leonida in the first beat when it fits. No crime glamour, no drugs, nothing "
                f"a 13-year-old shouldn't see. Hashtags: #gta6 plus 2 that fit. Today is {date.today():%B %d, %Y}. JSON only.")
    r = ax.client().messages.create(model=ax.CLAUDE_MODEL, max_tokens=7000, system=sys_blocks, messages=[{"role": "user", "content": user}])
    meter.add(ax.CLAUDE_MODEL, r.usage, "write" if not fix else "fix")
    spec = ax.parse_json(ax.text_of(r))
    spec["canvas"], spec["topic"] = canvas, slug
    return spec


def build(brief, ep):
    """Write, check, render. Returns (name, final, spec, meter) or raises."""
    from engine import autoexplain as ax
    show, slug, canvas, _ = brief
    meter = ax.Meter()
    spec = write(meter, brief)
    for attempt in range(2):
        try:
            props = ax.to_props(spec)
            break
        except ValueError as e:
            if attempt:
                raise
            spec = write(meter, brief, fix=str(e), prev=spec)
    ok, info = ax.factcheck(meter, spec)
    if not ok:
        print(f"      facts: {info}")
        spec = write(meter, brief, fix=f"Wrong facts, fix every number:\n{info}", prev=spec)
        props = ax.to_props(spec)
        ok, info = ax.factcheck(meter, spec)
        if not ok:
            raise ValueError(f"facts still wrong: {info}")
    name = f"series__{slug}"
    out = MEDIA_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    props["series"] = f"{SHOWS[show]} · EP {ep}"
    final, frames = ax.render(props, out, name)
    verdict = ax.look(meter, frames)
    print(f"      look: {verdict.get('score')}/10 {verdict.get('problems')}")
    if verdict.get("score", 0) < PASS:
        spec = write(meter, brief, fix="The frames had these problems:\n" + json.dumps(verdict.get("problems"), ensure_ascii=False), prev=spec)
        props = ax.to_props(spec)
        props["series"] = f"{SHOWS[show]} · EP {ep}"
        final, frames = ax.render(props, out, name)
        verdict = ax.look(meter, frames)
        print(f"      look again: {verdict.get('score')}/10")
        if verdict.get("score", 0) < PASS:
            raise ValueError(f"still {verdict.get('score')}/10 after a fix: {verdict.get('problems')}")
    (out / "upload.json").write_text(json.dumps({"topic": name, "title": spec["title"], "description": spec["description"],
                                                 "pinned_comment": spec["pinned"], "file": str(final)}, indent=2, ensure_ascii=False))
    (out / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False))
    return name, final, spec, meter


def ep_number(st, show):
    return EP0.get(show, 0) + sum(1 for s in st["done"] if next((b[0] for b in B if b[1] == s), None) == show) + 1


def next_episode(dry=False, today=None):
    """The next episode, at most PER_DAY a day. (None, None) when the day's done, the queue is empty, or it failed (then the slot falls back)."""
    from engine.texts import warn
    today = (today or date.today()).isoformat()
    st = load()
    if st["days"].get(today, 0) >= PER_DAY:
        return None, None
    left = [b for b in queue() if b[1] not in st["done"]]
    left.sort(key=lambda b: st["fails"].get(b[1], 0))              # a failed episode waits behind the rest (stable sort keeps the order)
    left = [b for b in left if st["fails"].get(b[1], 0) < 3]
    if not left:
        return None, None
    brief = left[0]
    ep = ep_number(st, brief[0])
    try:
        name, final, spec, meter = build(brief, ep)
    except Exception as e:
        print(f"      series episode {brief[1]} failed: {e}")
        if not dry:
            st["fails"][brief[1]] = st["fails"].get(brief[1], 0) + 1
            STATE.write_text(json.dumps(st, indent=2))
            warn(f"🌴 {SHOWS[brief[0]]} ({brief[1]}) skipped: {str(e)[:250]}")
        return None, None
    if not dry:
        from engine import norepeat
        norepeat.mark("explain", spec["topic"], spec["title"])
        st["done"].append(brief[1])
        st["days"][today] = st["days"].get(today, 0) + 1
        STATE.write_text(json.dumps(st, indent=2))
        warn(f"🌴 {SHOWS[brief[0]]} EP {ep}: {spec['title']} (cost ${meter.spent:.2f})")
    return name, final


if __name__ == "__main__":
    import subprocess
    from dotenv import load_dotenv
    load_dotenv(".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        st = load()
        for i, b in enumerate(queue(), 1):
            print(f"{i:3}. {'done' if b[1] in st['done'] else '    '} {SHOWS[b[0]][:22]:22} {b[1]}")
    else:
        brief = next(b for b in B if b[1] == a.slug)
        name, final, spec, meter = build(brief, ep_number(load(), brief[0]))
        print(f"      rendered: {final}  ({spec['title']}, ${meter.spent:.2f})")
        subprocess.run(["open", str(final)])
