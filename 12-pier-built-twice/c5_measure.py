"""C5 measurement (outside the editor): width and edge straightness of the path in a straight-down screenshot.
    python c5_measure.py <TAG> <CAM>          (CAM = a pitch -90, yaw 0, fov 90 camera of extra_cams.txt)
Camera yaw 0, pitch -90: image up = +X world, image right = +Y world; cm per pixel = 2 * height_over_ground / 1920.
For every 10 cm along data/trilha_final.json inside the picture: luma profile across the path (+-170 cm, 2 cm steps,
smoothed over 10 cm); background = median of |t| 130..170; the path = where the luma is below the half-way level between
the background and the darkest 30 cm average. Edges = first crossing of that level going out from the darkest point.
Prints: visible width percentiles, and for each side the longest stretch whose edge stays within 4 cm of a straight line."""
import json
import os
import subprocess
import sys

import numpy as np

FF = os.environ.get("FFMPEG", "ffmpeg")
RAIZ = os.path.dirname(os.path.abspath(__file__))
tag, cam = sys.argv[1], sys.argv[2]
cx = cy = cz = None
for ln in open(os.path.join(RAIZ, "extra_cams.txt")):
    p = ln.split()
    if p and p[0] == cam:
        cx, cy, cz = float(p[1]), float(p[2]), float(p[3])
W, H = 1920, 1080
raw = subprocess.run([FF, "-loglevel", "error", "-i", os.path.join(RAIZ, "shots", f"{tag}_{cam}.png"), "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(float) / 255
L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
pts = np.array(json.load(open(os.path.join(RAIZ, "data", "trilha_final.json")))["points_cm"])
ground = float(np.median(pts[-40:, 2]))
cmpp = 2 * (cz - ground) / W


def pix(x, y):
    return 960 + (y - cy) / cmpp, 540 - (x - cx) / cmpp


def sample(x, y):
    u, v = pix(x, y)
    ui, vi = int(round(u)), int(round(v))
    if 2 <= ui < W - 2 and 2 <= vi < H - 2:
        return L[vi - 1:vi + 2, ui - 1:ui + 2].mean()
    return np.nan


seg = np.diff(pts[:, :2], axis=0)
slen = np.hypot(seg[:, 0], seg[:, 1])
cum = np.concatenate([[0], np.cumsum(slen)])
ts = np.arange(-170, 171, 2.0)
rows = []
for s in np.arange(0, cum[-1], 10.0):
    i = min(len(seg) - 1, int(np.searchsorted(cum, s, side="right") - 1))
    f = (s - cum[i]) / slen[i]
    x, y = pts[i, :2] + seg[i] * f
    n = np.array([-seg[i, 1], seg[i, 0]]) / slen[i]
    prof = np.array([sample(x + n[0] * t, y + n[1] * t) for t in ts])
    if np.isnan(prof).any():
        continue
    k = np.ones(5) / 5
    sm = np.convolve(prof, k, mode="same")
    bg = np.median(np.concatenate([sm[(ts < -130) & (ts > -166)], sm[(ts > 130) & (ts < 166)]]))
    core = (np.abs(ts) < 70)
    j0 = np.argmin(np.convolve(sm, np.ones(15) / 15, mode="same") + (~core) * 9)
    dark = np.convolve(sm, np.ones(15) / 15, mode="same")[j0]
    depth = 1 - dark / bg
    if depth < 0.04:
        rows.append((s, np.nan, np.nan, depth))
        continue
    lvl = (bg + dark) / 2
    jl = j0
    while jl > 0 and sm[jl] < lvl:
        jl -= 1
    jr = j0
    while jr < len(ts) - 1 and sm[jr] < lvl:
        jr += 1
    rows.append((s, ts[jl], ts[jr], depth))
r = np.array(rows)
ok = ~np.isnan(r[:, 1])
print(f"{tag}_{cam}: {cmpp:.2f} cm/px, {len(r)} sections ({r[0, 0] / 100:.1f} to {r[-1, 0] / 100:.1f} m along the line), path found on {ok.sum()} ({100 * ok.mean():.0f} %)")
w = r[ok, 2] - r[ok, 1]
print("  visible width (half-depth level) cm: p10 %.0f  median %.0f  p90 %.0f  min %.0f  max %.0f | inside 100-160: %.0f %%" % (
    np.percentile(w, 10), np.median(w), np.percentile(w, 90), w.min(), w.max(), 100 * np.mean((w >= 100) & (w <= 160))))
print("  darkening at the core (1 - path/sand luma): median %.2f, p10 %.2f, p90 %.2f" % (np.median(r[ok, 3]), np.percentile(r[ok, 3], 10), np.percentile(r[ok, 3], 90)))
for side, col in (("left edge", 1), ("right edge", 2)):
    e = r[:, col]
    best = 0
    for i0 in range(len(e)):
        if np.isnan(e[i0:i0 + 3]).any():
            continue
        for i1 in range(i0 + 3, len(e)):
            if np.isnan(e[i1]) or r[i1, 0] - r[i1 - 1, 0] > 10.5:
                break
            xs = r[i0:i1 + 1, 0]
            fit = np.polyfit(xs, e[i0:i1 + 1], 1)
            if np.abs(np.polyval(fit, xs) - e[i0:i1 + 1]).max() > 4.0:
                break
            best = max(best, xs[-1] - xs[0])
    print("  %s: wanders over %.0f cm (p5..p95 of its offset); longest stretch within 4 cm of a straight line: %.0f cm" % (side, np.nanpercentile(e, 95) - np.nanpercentile(e, 5), best))
