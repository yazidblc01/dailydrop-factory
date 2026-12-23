"""Bank gameplay behind the other formats (Dec 23 2026): style C, live GTA 6 gameplay behind the glass panels and the map plate.

The bank is the same one the Vice City Stories use (tools/gameplay_bank.py, data/gameplay.json): 18 s pieces of clean no-commentary
gameplay on the repo's "gameplay" release. Every piece is used once, by any format (the used list is vicestory.json's used_bg).
attach(props, key) adds gp (files under video/public/gp/), gpStyle and gpCredit to a reel's props; video/src/ed/neo.tsx's MiamiBg
then plays them instead of the Miami scene. When the bank is short the reel keeps the Miami scene, nothing fails.
Under 100 calm pieces left: one Telegram warning a day (rerun tools/gameplay_bank.py on the Mac to refill).
"""
import json
import random
from datetime import date

from engine.render import PUBLIC

STYLE = "C"
LOW = 100
_CACHE = {}


def free_pieces(st):
    from engine.vicestory import GAMEPLAY, VIOLENT
    if not GAMEPLAY.exists():
        return []
    used = set(st["used_bg"])
    return [p for p in json.loads(GAMEPLAY.read_text())["pieces"]
            if f"gp:{p['name']}" not in used and not VIOLENT.search(p.get("scene", ""))]


def attach(props, key):
    """Adds the gameplay to props in place (needs props['duration']). The same key (a fix re-render) reuses its pieces."""
    if props.get("kind") == "stack":                     # the money stack has its own beach scene
        return props
    if key in _CACHE:
        props.update(_CACHE[key])
        return props
    try:
        import requests
        from engine import vicestory
        st = vicestory.load_state()
        st.setdefault("used_bg", [])
        free = free_pieces(st)
        need = int(float(props.get("duration", 30)) // 17) + 1
        random.shuffle(free)
        pick, vids = [], set()
        for p in free:                                   # one piece per video: every cut is a new place
            if p["video"] not in vids:
                pick.append(p); vids.add(p["video"])
            if len(pick) == need:
                break
        if len(pick) < need:
            print("      gameplay bank too short: Miami background")
            low_warning(st, len(free))
            return props
        (PUBLIC / "gp").mkdir(parents=True, exist_ok=True)
        for p in pick:
            f = PUBLIC / "gp" / p["name"]
            if not f.exists():
                r = requests.get(vicestory.GP_URL.format(p["name"]), timeout=120)
                r.raise_for_status()
                f.write_bytes(r.content)
        add = {"gp": [f"gp/{p['name']}" for p in pick], "gpStyle": STYLE,
               "gpCredit": ", ".join(dict.fromkeys(f"{p['channel'].strip()} on YouTube" for p in pick))}
        st["used_bg"] = (st["used_bg"] + [f"gp:{p['name']}" for p in pick])[-3000:]
        vicestory.STATE.write_text(json.dumps(st, indent=2, ensure_ascii=False))
        low_warning(st, len(free) - need)
        _CACHE[key] = add
        props.update(add)
        print(f"      gameplay: {len(pick)} bank pieces ({add['gpCredit']})")
    except Exception as e:
        print(f"      gameplay skipped ({e}): Miami background")
    return props


def low_warning(st, left):
    today = date.today().isoformat()
    if left >= LOW or st.get("gp_warned") == today:
        return
    from engine import vicestory
    from engine.texts import warn
    st["gp_warned"] = today
    vicestory.STATE.write_text(json.dumps(st, indent=2, ensure_ascii=False))
    warn(f"🎮 Gameplay bank low: {max(0, left)} pieces left. On the Mac: python -m tools.gameplay_bank, then push data/gameplay.json")
