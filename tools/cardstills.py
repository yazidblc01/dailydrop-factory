"""Stills of the trading cards race (no video render): early race, mid race, the finish, the results.
python -m tools.cardstills            -> media/cardstills/*.png
Real prices (big tech, 12 years back); made-up numbers if Yahoo can't be reached. Touches no state (no music pick, no no-repeat mark).
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import music, stockrace  # noqa: E402

OUT = ROOT / "media" / "cardstills"
music.pick = lambda *a, **k: "none.mp3"        # stills only: leave the music rotation alone


def sample():
    try:
        lines, years, d0, d1 = stockrace.fetch("tech", 12)
        stockrace.logos(lines)
        return lines, years, d0, d1
    except Exception as e:
        print(f"      no prices ({str(e)[:60]}): made-up numbers")
        import math
        ys = [2014 + i * 12 / 59 for i in range(60)]
        mk = lambda name, col, fg, g, w: {"name": name, "color": col, "fg": fg, "logo": None,
                                          "values": [round(1000 * math.exp(g * i / 59 + w * math.sin(i / 6)), 2) for i in range(60)]}
        L = [mk("Microsoft", "#00A4EF", "#fff", 2.4, 0.1), mk("Google", "#FFFFFF", "#4285F4", 1.9, 0.15),
             mk("Apple", "#A2AAAD", "#111", 2.6, 0.25), mk("Intel", "#0071C5", "#fff", -0.3, 0.2)]
        for l in L:
            l["final"] = l["values"][-1]
        return L, ys, date(2014, 12, 8), date(2026, 12, 7)


def swaps(p):
    """When the cards change order (same rule as Cards.tsx: at most one change every 0.7 s), in seconds."""
    G, R, N = p["guess"], p["race"], len(p["years"])
    ease = lambda x: 2 * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 2 / 2
    k_at = lambda t: 0.15 * min(1, max(0, (t - G) / R)) + 0.85 * ease(min(1, max(0, (t - G) / R)))
    def at(v, f):
        f = max(0, min(N - 1, f)); i = int(f); j = min(N - 1, i + 1)
        return v[i] + (v[j] - v[i]) * (f - i)
    out, last, lastf = [], list(range(len(p["lines"]))), 0
    for fr in range(round(G * 30), round((G + R) * 30) + 2):
        f = k_at(fr / 30) * (N - 1)
        vals = [at(l["values"], f) for l in p["lines"]]
        o = sorted(range(len(vals)), key=lambda i: -vals[i])
        if o != last and fr - lastf >= 21:
            out.append(fr / 30); last, lastf = o, fr
    return out


if __name__ == "__main__":
    lines, years, d0, d1 = sample()
    p = stockrace.build_props("tech", lines, years, d0, d1)
    p["music"] = None
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "props.json"
    f.write_text(json.dumps(p, ensure_ascii=False))
    G, R, H = p["guess"], p["race"], p["hold"]
    shots = {"0_guess": 2.0, "1_early": G + 1.6, "2_mid": G + R * 0.6, "3_finish": G + R + 1.4, "4_results": G + R + H + 2.6}
    sw = swaps(p)
    if sw:                                   # a swap caught mid-slide, the one nearest the middle of the race
        shots["2b_swap"] = min(sw, key=lambda s: abs(s - (G + R / 2))) + 0.18
    for name, s in shots.items():
        subprocess.run(["npx", "remotion", "still", "src/index.ts", "EdCards", str(OUT / f"{name}.png"), f"--props={f}", f"--frame={int(s * 30)}",
                        "--log=error", *sys.argv[1:]], cwd=ROOT / "video", check=True)
        print(f"      {OUT / f'{name}.png'}")
