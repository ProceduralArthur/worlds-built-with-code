"""Colour of the 18% grey sphere in screenshots (position from data/cinza18.json):
    python s3_medir_cinza.py TAG [TAG ...]      (reads shots/TAG_<CAMERA>.png, 1920 x 1080)
Pixels within 0.7 of the projected radius; 'sol' = brightest 25% (sunlit side), 'sombra' = darkest 25% (sky-lit)."""
import colorsys
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
FF = os.environ.get("FFMPEG", "ffmpeg")


def ler(p, w=640, h=360):
    """PNG -> float RGB 0..1 at w x h, decoded by ffmpeg (same reader as the session's tools/medir_cor.py)."""
    r = subprocess.run([FF, "-loglevel", "error", "-i", p, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 3).astype(float) / 255


info = json.load(open(os.path.join(ROOT, "data", "cinza18.json")))
W, H = 1920, 1080


def desc(c):
    m = c.mean(0)
    h, s, v = colorsys.rgb_to_hsv(*m)
    return f"rgb ({m[0]:.3f},{m[1]:.3f},{m[2]:.3f}) hue {h * 360:5.1f} sat {s:.3f} R/B {m[0] / max(m[2], 1e-3):.2f}"


for tag in sys.argv[1:]:
    for cam, k in info["cams"].items():
        p = os.path.join(ROOT, "shots", f"{tag}_{cam}.png")
        if not os.path.exists(p):
            continue
        a = ler(p, W, H)
        yy, xx = np.mgrid[0:H, 0:W]
        r = k["r_w"] * W
        m = (xx - k["u"] * W) ** 2 + (yy - k["v"] * H) ** 2 <= (0.7 * r) ** 2
        c = a[m]
        lu = c @ np.array([0.2126, 0.7152, 0.0722])
        o = np.argsort(lu)
        q = max(1, len(o) // 4)
        print(f"{tag:8s} {cam:11s} n={len(c):5d} | sol: {desc(c[o[-q:]])} | sombra: {desc(c[o[:q]])} | luma sol {lu[o[-q:]].mean():.3f}")
