"""C6 measurement (outside the editor): sea against sand INSIDE each low-camera picture.
    python c6_measure.py TAG1,TAG2,...
Per camera, fixed boxes (fractions of the image) on open sea and on dry sand. For each: mean r g b, luma, blue/red.
'relief' of the sea = standard deviation of the luma after a 15 px box blur, divided by the mean luma: big smooth
waves (the 'dunes') give a high value, a flat sheet a low one. 'dist' = distance between the sea's and the sand's
mean colour in (r, g, b), 0-1 units."""
import os
import subprocess
import sys

import numpy as np

FF = os.environ.get("FFMPEG", "ffmpeg")
RAIZ = os.path.dirname(os.path.abspath(__file__))
BOX = {  # cam: (sea boxes, sand box)
    "PIER_RENTE": ([(0.02, 0.385, 0.55, 0.43), (0.72, 0.40, 0.98, 0.60)], (0.15, 0.72, 0.55, 0.95)),
    "RUN_PATH_F90": ([(0.0, 0.52, 0.28, 0.66)], (0.45, 0.62, 0.95, 0.85)),
    "PILES_SIDE": ([(0.05, 0.86, 0.45, 0.98), (0.0, 0.44, 0.10, 0.60)], (0.80, 0.56, 0.97, 0.70)),
}


HOR = {"PIER_RENTE": (0.33, 0.47, [(0.01, 0.28), (0.75, 0.99)]), "RUN_PATH_F90": (0.44, 0.56, [(0.01, 0.27)])}


def ler(p, w=960, h=540):
    r = subprocess.run([FF, "-loglevel", "error", "-i", p, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 3).astype(float) / 255


def blur(L, k=15):
    c = np.cumsum(np.cumsum(np.pad(L, ((1, 0), (1, 0))), 0), 1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


for cam, (seas, sand) in BOX.items():
    for tag in sys.argv[1].split(","):
        p = os.path.join(RAIZ, "shots", f"{tag}_{cam}.png")
        if not os.path.exists(p):
            continue
        a = ler(p)
        h, w = a.shape[:2]

        def box(b):
            return a[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)]
        s = box(sand).reshape(-1, 3).mean(0)
        sl = 0.2126 * s[0] + 0.7152 * s[1] + 0.0722 * s[2]
        out = f"{tag:7s} {cam:13s} sand rgb {s[0]:.3f} {s[1]:.3f} {s[2]:.3f} luma {sl:.3f} b/r {s[2] / s[0]:.2f}"
        for i, b in enumerate(seas):
            c = box(b)
            m = c.reshape(-1, 3).mean(0)
            L = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
            rel = blur(L).std() / L.mean()
            out += f" | sea{i + 1} rgb {m[0]:.3f} {m[1]:.3f} {m[2]:.3f} luma {L.mean():.3f} b/r {m[2] / m[0]:.2f} relief {rel:.3f} dist {np.linalg.norm(m - s):.3f} luma sea/sand {L.mean() / sl:.2f}"
        print(out)
        if cam in HOR:
            # how bumpy is the horizon (waves standing up against the sky) and how much relief is left in the far sea
            # once its top-to-bottom gradient (a fitted plane) is taken out
            y0, y1, cols = HOR[cam]
            Lf = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
            rows = []
            for x0, x1 in cols:
                for xi in range(int(x0 * w), int(x1 * w)):
                    col = Lf[int(y0 * h):int(y1 * h), max(0, xi - 1):xi + 2].mean(1)
                    col = np.convolve(col, np.ones(3) / 3, mode="same")
                    g = np.abs(np.diff(col))
                    rows.append(int(np.argmax(g[2:-2])) + 2)
            rows = np.array(rows, float)
            res = []
            for b in seas[:1]:
                c = box(b)
                L = blur(0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2], 7)
                yy, xx = np.mgrid[0:L.shape[0], 0:L.shape[1]]
                A = np.c_[xx.ravel(), yy.ravel(), np.ones(L.size)]
                coef, *_ = np.linalg.lstsq(A, L.ravel(), rcond=None)
                res.append((L.ravel() - A @ coef).std() / L.mean())
            print(f"{tag:7s} {cam:13s}   horizon row: std {rows.std() * 2:.1f} px, p5..p95 {(np.percentile(rows, 95) - np.percentile(rows, 5)) * 2:.0f} px (of 1080) | far-sea relief after removing the gradient {res[0]:.3f}")
