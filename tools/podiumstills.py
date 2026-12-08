"""Stills of the medal podium (no video render): the start, a new face on the podium mid-flip, mid race, the finish, the results.
python -m tools.podiumstills            -> media/podiumstills/*.png  (then opens the folder)
Real World Bank data (military spending); made-up numbers if it can't be reached. Touches no state (no music pick, no no-repeat mark).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import barrace  # noqa: E402

OUT = ROOT / "media" / "podiumstills"


def sample():
    try:
        props, *_ = barrace.build("military")
        return props
    except Exception as e:
        print(f"      no World Bank data ({str(e)[:60]}): made-up numbers")
        import math
        years = list(range(1990, 2024))
        def c(name, flag, col, a, g):
            return {"name": name, "flag": flag, "color": col, "v": [round(a * math.exp(g * i) * 1e9, 3) for i in range(len(years))]}
        cs = [c("United States", "🇺🇸", "#3c6cff", 320, 0.035), c("China", "🇨🇳", "#ff3b3b", 10, 0.105), c("Russia", "🇷🇺", "#e8e8ff", 60, 0.03),
              c("United Kingdom", "🇬🇧", "#c8102e", 40, 0.02), c("France", "🇫🇷", "#4f7dff", 42, 0.012), c("Germany", "🇩🇪", "#ffce00", 40, 0.025),
              c("Japan", "🇯🇵", "#ff5c7a", 30, 0.02), c("Saudi Arabia", "🇸🇦", "#00a650", 15, 0.05), c("India", "🇮🇳", "#ff9933", 9, 0.07)]
        H, R, HO, P = barrace.HOOK, barrace.RACE, barrace.HOLD, barrace.POD
        return {"theme": "🪖 MILITARY", "titleA": "Who spends the most on the military, ", "titleEm": "1990 to now", "unit": "usd_big", "years": years,
                "countries": cs, "toasts": [], "hook": H, "race": R, "hold": HO, "focus": 2, "outroAt": H + R + HO + P,
                "duration": round(H + R + HO + P + 1.6, 2), "ask": "Guess who's #2 👇", "endAsk": "Did you guess #2? 👇", "source": "Source: World Bank, 1990 to 2023"}


def podium_changes(p):
    """When a new face lands on the podium (same rule as Podium.tsx), in seconds."""
    N, C, H, R = len(p["years"]), p["countries"], p["hook"], p["race"]
    def at(t):
        u = min(1, max(0, (t - H) / R)); f = u * (N - 1); i0 = int(f); i1 = min(N - 1, i0 + 1); fr = f - i0
        return [(c["v"][i0] or 0) + ((c["v"][i1] or 0) - (c["v"][i0] or 0)) * fr for c in C]
    rank = lambda v: [i for i in sorted(range(len(v)), key=lambda i: -v[i]) if v[i] > 0]
    out, last, lastf = [], rank(at(H)), 0
    for fr in range(round(H * 30), round((H + R) * 30) + 2):
        o = rank(at(fr / 30))
        if o[:8] != last[:8] and fr - lastf >= 15:
            if o[:3] != last[:3]:
                out.append(fr / 30)
            last, lastf = o, fr
    return out


if __name__ == "__main__":
    p = sample()
    p["music"] = None
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "props.json"
    f.write_text(json.dumps(p, ensure_ascii=False))
    H, R, HO = p["hook"], p["race"], p["hold"]
    shots = {"0_start": 1.0, "1_early": H + 2.0, "3_mid": H + R * 0.6, "4_finish": H + R + 1.2, "5_results": H + R + HO + 2.6}
    ch = podium_changes(p)
    if ch:
        shots["2_flip"] = min(ch, key=lambda s: abs(s - (H + R / 2))) + 0.1
    for name, s in sorted(shots.items()):
        subprocess.run(["npx", "remotion", "still", "src/index.ts", "EdPodium", str(OUT / f"{name}.png"), f"--props={f}", f"--frame={int(s * 30)}",
                        "--log=error", *sys.argv[1:]], cwd=ROOT / "video", check=True)
        print(f"      {OUT / f'{name}.png'}")
    if sys.platform == "darwin":
        subprocess.run(["open", str(OUT)])
