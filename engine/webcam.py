"""Finds the streamer's webcam in a clip and says what the reel shows: the face as a square card, and the game without that webcam.
Used by engine/streamclips.py (the W2 clip look, approved Dec 25) and by tools/clip_w2.py (still mocks).

It does not trust the AI's box alone (it said "no webcam" for the jet ski clip): it looks for a real face on 12 frames. A face that
sits in the same spot in at least half of them is the webcam; faces in the game move around."""
import subprocess

import cv2
import numpy as np

W, GAME_H = 1080, 1000                  # the game picture in the reel


# ---------- finding the webcam ----------
_NET = None


def faces(im):
    """Face boxes (x, y, w, h, score) in a frame. The detector shrinks what it gets to 320 px, so it looks at overlapping tiles."""
    global _NET
    if _NET is None:
        from nudenet import NudeDetector
        _NET = NudeDetector()
    h, w = im.shape[:2]
    tw, th, got = int(w * 0.42), int(h * 0.62), []
    for ty in (0, h - th):
        for tx in (0, (w - tw) // 3, 2 * (w - tw) // 3, w - tw):
            for d in _NET.detect(im[ty:ty + th, tx:tx + tw].copy()):
                if d["class"].startswith("FACE") and d["score"] >= 0.3:
                    x, y, bw, bh = d["box"]
                    got.append((x + tx, y + ty, bw, bh, d["score"]))
    out = []
    for f in sorted(got, key=lambda f: -f[4]):                    # the same face seen in two tiles counts once
        if all(abs(f[0] + f[2] / 2 - g[0] - g[2] / 2) > g[2] * 0.6 or abs(f[1] + f[3] / 2 - g[1] - g[3] / 2) > g[3] * 0.6 for g in out):
            out.append(f)
    return out


def side(edges, start, stop, need=0.7):
    """The webcam's border: the farthest line from the face that stays put on every frame, over most of the face's height/width."""
    step = 1 if stop > start else -1
    best = None
    for p in range(start, stop, step):
        if 0 <= p < edges.shape[0] and edges[p].mean() >= need:
            best = p
    return best


def find_cam(ims):
    """{"face": box, "cam": box, "seen": share of frames} in pixels, or None when no real face sits still."""
    h, w = ims[0].shape[:2]
    per = [faces(im) for im in ims]
    best = None
    for f in (f for fs in per for f in fs):
        cx, cy = f[0] + f[2] / 2, f[1] + f[3] / 2
        near = []
        for fs in per:
            c = [g for g in fs if abs(g[0] + g[2] / 2 - cx) < f[2] * 0.8 and abs(g[1] + g[3] / 2 - cy) < f[3] * 0.8 and 0.5 < g[2] / f[2] < 2]
            if c:
                near.append(max(c, key=lambda g: g[4]))
        key = (len(near), sum(g[4] for g in near))
        if not best or key > best[0]:
            best = (key, near)
    if not best or best[0][0] < len(ims) * 0.5:
        return None
    fx, fy, fw, fh = (float(np.median([g[k] for g in best[1]])) for k in range(4))
    # borders: lines still there on (nearly) every frame
    gray = np.stack([cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) for im in ims])
    gx = np.percentile(np.abs(np.diff(gray, axis=2)), 25, axis=0)      # [y, x]
    gy = np.percentile(np.abs(np.diff(gray, axis=1)), 25, axis=0)
    X0, X1, Y0, Y1 = int(fx), int(fx + fw), int(fy), int(fy + fh)
    v = (cv2.dilate(gx, np.ones((1, 3))) > 7).T[:, max(0, Y0):Y1]       # [x, rows next to the face]
    z = (cv2.dilate(gy, np.ones((3, 1))) > 7)[:, max(0, X0):X1]         # [y, columns next to the face]
    left = side(v, X0 - int(fw * 0.1), max(0, X0 - int(fw * 3)))
    right = side(v, X1 + int(fw * 0.1), min(w - 2, X1 + int(fw * 3)))
    top = side(z, Y0 - int(fh * 0.05), max(0, Y0 - int(fh * 2)))
    bot = side(z, Y1 + int(fh * 0.1), min(h - 2, Y1 + int(fh * 2.5)))
    l = left if left is not None else max(0, fx - fw * 0.9)
    r = right if right is not None else min(w, fx + fw * 1.9)
    t = top if top is not None else max(0, fy - fh * 0.45)
    b = bot if bot is not None else min(h, fy + fh * 1.7)
    return {"face": (fx, fy, fw, fh), "cam": (l, t, r - l, b - t), "seen": best[0][0] / len(ims),
            "borders": sum(q is not None for q in (left, right, top, bot))}


def card_box(c):
    """A square around the face, inside the webcam's borders."""
    fx, fy, fw, fh = c["face"]
    l, t, w, h = c["cam"]
    m = 5
    l, t, w, h = l + m, t + m, w - 2 * m, h - 2 * m
    s = min(w, h, max(fw, fh) * 2.5)
    x = min(max(fx + fw / 2 - s / 2, l), l + w - s)
    y = min(max(fy + fh * 0.55 - s / 2, t), t + h - s)
    return x, y, s


def game_box(w, h, c, g=None):
    """The part of the frame shown big: centered, slid (then tightened a little) until the stream's own webcam is out of it."""
    g = g or {}
    gx, gy, gw, gh = g.get("x", 0) * w, g.get("y", 0) * h, g.get("w", 1) * w, g.get("h", 1) * h
    ar = W / GAME_H
    for z in (1.0, 1.1, 1.2, 1.3, 1.45):
        bh = gh / z
        bw = min(gw, bh * ar)
        bh = bw / ar
        x, y = gx + (gw - bw) / 2, gy + (gh - bh) / 2
        if not c:
            return x, y, bw, bh, "centered"
        pad = w * 0.03                       # Dec 26: a slice of carmen's webcam still showed at 0.012
        cl, ct, cw, ch = c["cam"]
        cl, ct, cr, cb = cl - pad, ct - pad, cl + cw + pad, ct + ch + pad
        spots = [(x, y, "centered")]
        if cl + cr < w:
            spots.append((max(x, cr), y, "slid right"))
        else:
            spots.append((min(x, cl - bw), y, "slid left"))
        spots += [(x, max(y, cb), "moved down"), (x, min(y, ct - bh), "moved up")]
        for a, b, how in spots:
            inside = a >= gx - 1 and b >= gy - 1 and a + bw <= gx + gw + 1 and b + bh <= gy + gh + 1
            clear = a >= cr or a + bw <= cl or b >= cb or b + bh <= ct
            if inside and clear:
                return a, b, bw, bh, how + (f", {z}x closer" if z > 1 else "")
    return None


def frames(src, start, end, out, n=12):
    ims = []
    for i in range(n):
        p = out / f"cam_{i}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start + (end - start) * (i + 0.5) / n:.2f}", "-i", str(src), "-frames:v", "1", str(p)], check=True)
        im = cv2.imread(str(p)) if p.exists() else None
        p.unlink(missing_ok=True)
        if im is not None:
            ims.append(im)
    return ims


def plan(ims, v):
    """{"card": {x, y, w, h} or None, "view": {x, y, w, h}, "how": text} as shares of the frame, or None when the webcam covers too much."""
    h, w = ims[0].shape[:2]
    share = lambda x, y, bw, bh: {"x": round(x / w, 5), "y": round(y / h, 5), "w": round(bw / w, 5), "h": round(bh / h, 5)}
    f = v.get("facecam") if (v.get("facecam") or {}).get("w", 0) > 0.05 and (v.get("facecam") or {}).get("h", 0) > 0.05 else None
    g = v.get("gamebox") if (v.get("gamebox") or {}).get("w", 0) > 0.2 and (v.get("gamebox") or {}).get("h", 0) > 0.2 else None
    c = find_cam(ims)
    if c and not c["borders"]:               # a still face with no frame around it can be a game character: the AI has to agree
        x, y, fw, fh = c["face"]
        at = ((x + fw / 2) / w, (y + fh / 2) / h)
        if not (f and v.get("face_visible") and f["x"] <= at[0] <= f["x"] + f["w"] and f["y"] <= at[1] <= f["y"] + f["h"]):
            c = None
    if c:
        view = game_box(w, h, c, g)
        if not view:
            return None
        x, y, s = card_box(c)
        return {"card": share(x, y, s, s), "view": share(*view[:4]), "how": f"webcam found ({c['seen']:.0%} of the frames), game {view[4]}"}
    # no still face, but a big one on many frames: the streamer fills the screen, there's no game to show (Jynxzi, Dec 26)
    big = sum(any(q[2] > w * 0.07 for q in faces(im)) for im in ims)
    if big >= len(ims) * 0.4:
        return None
    # no real face (or an avatar): no card, and the game is slid off the AI's box when that's possible
    away = {"cam": (f["x"] * w, f["y"] * h, f["w"] * w, f["h"] * h)} if f else None
    view = game_box(w, h, away, g) or game_box(w, h, None, g)
    return {"card": None, "view": share(*view[:4]), "how": f"no webcam, game {view[4]}"}
