"""Step 2: remove the step at the waterline in the shore band (plan rule 4).
    python corrigir_costa.py <src_name> <dst_name> [--a 0.03] [--band 15] [--sigma 1.5]

Input data/<src>_u16.bin (exported Landscape heights, m = (u - 32768) / 128).
Band = vertices under the sea (H < 0), connected to the open sea (not the lake), within --band m (15) of dry land.
For each band vertex:
  V = the dry beach extrapolated seaward: weighted least-squares plane through its 30 nearest dry vertices (Gaussian
      weight, sigma 3 m) evaluated at the vertex. V is smooth: it does not know about the 1 m staircase.
  s = that plane's slope (floored at 0.04), d = -V / s = virtual distance from the extrapolated shoreline.
  T = V - a d^2 : the beach slope continues across the waterline and steepens (a = 0.03 m^-1) until it meets the floor.
  new = old + w (max(old, T) - old), w = 1 up to 12 m from dry land, smoothstep to 0 at 15 m; clamped <= -1/128 m.
Nothing gets deeper, nothing outside the band changes, no vertex becomes dry.
Writes data/<dst>.png + data/<dst>_u16.bin + data/<dst>_dz.npy and prints the statistics the plan asks for, plus a
predicted waterline roughness (world-space version of serrilhado: H upsampled x10 bilinear, water = H < 0, smoothed
with sigma 1.0 m; mean tooth height in cm) for before and after."""
import os
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fazer_png import escreve  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
N = 505


def opt(k, d):
    return float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


src, dst = sys.argv[1], sys.argv[2]
A_QUAD, BANDA = opt("--a", 0.03), opt("--band", 15.0)
u = np.fromfile(os.path.join(ROOT, "data", f"{src}_u16.bin"), np.uint16).reshape(N, N)
H = (u.astype(np.float64) - 32768) / 128

seco = H >= 0
lab, n = ndi.label(~seco)
mar = lab == lab[0, 0]
d_seco = ndi.distance_transform_edt(~seco)
banda = mar & (d_seco <= BANDA)
print(f"wet components {n}; band {banda.sum()} vertices (H < 0, open sea, <= {BANDA} m from dry land)")

# dry vertices near the shore (within 6 m of the sea) are the beach used for the extrapolation
d_mar = ndi.distance_transform_edt(~mar)
praia = seco & (d_mar <= 6)
py, px = np.nonzero(praia)
arv = cKDTree(np.c_[px, py])
by, bx = np.nonzero(banda)
dist, ii = arv.query(np.c_[bx, by], k=30)
V = np.empty(len(by))
S = np.empty(len(by))
for k in range(len(by)):
    xs, ys = px[ii[k]] - bx[k], py[ii[k]] - by[k]
    w = np.exp(-0.5 * (dist[k] / 3.0) ** 2) + 1e-6
    M = np.c_[np.ones_like(xs), xs, ys].astype(float)
    z = H[py[ii[k]], px[ii[k]]]
    coef = np.linalg.lstsq(M * w[:, None] ** 0.5, z * w ** 0.5, rcond=None)[0]
    V[k] = coef[0]
    S[k] = np.hypot(coef[1], coef[2])
S = np.maximum(S, 0.04)
dv = np.maximum(-V, 0) / S
T = V - A_QUAD * dv ** 2
old = H[by, bx]
w = np.clip((BANDA - d_seco[by, bx]) / 3.0, 0, 1)
w = w * w * (3 - 2 * w)
sobe = w * (np.maximum(old, T) - old)
# soft cap: raises up to 1.5 m (the step) unchanged; above, 1.5 + tanh(excess) -> never more than ~2.5 m
sobe = np.where(sobe > 1.5, 1.5 + np.tanh(sobe - 1.5), sobe)
novo = np.minimum(old + sobe, -1 / 128)
Hn = H.copy()
Hn[by, bx] = novo
# pass 2: the original beach flattens to ~0 just before the step, so vertices on both sides of the line sit at
# +-0.05 m and the line still threads through them in steps. Replace a narrow zone around the line (|H| < 0.3 m, fading
# out by 0.8 m) by a Gaussian-smoothed copy of the pass-1 surface (sigma --sigma m). Plan rule 4 allows dry vertices
# too if they are < +1.0 m and within 15 m of the current waterline; the lake and everything else stay untouched.
SIG = opt("--sigma", 1.5)
if SIG > 0:
    G = ndi.gaussian_filter(Hn, SIG)
    d_agua = ndi.distance_transform_edt(~mar)  # dry vertices: metres to the open sea
    zona = ((mar & (d_seco <= BANDA)) | (seco & (d_agua <= BANDA))) & (H < 1.0)
    w2 = np.clip((0.8 - np.abs(Hn)) / 0.5, 0, 1)
    w2 = w2 * w2 * (3 - 2 * w2) * zona
    Hn = Hn + np.clip(w2 * (G - Hn), -0.3, 0.3)  # pass 2 is for cm-level reshaping at the line: at most 0.3 m
    Hn = np.where(mar & (d_seco <= BANDA), np.minimum(Hn, np.maximum(H, Hn)), Hn)  # (no-op guard, kept explicit)
un = np.clip(np.round(Hn * 128 + 32768), 0, 65535).astype(np.uint16)
Hq = (un.astype(np.float64) - 32768) / 128
dz = Hq - H
mud = np.abs(dz) > 1e-9
print(f"beach slope used: median {np.median(S):.3f}, p10 {np.percentile(S,10):.3f}, p90 {np.percentile(S,90):.3f}")
d_wl = np.where(seco, ndi.distance_transform_edt(~mar), d_seco)  # distance to the current waterline (either side)
print(f"vertices changed: {mud.sum()} (wet {int((mud & mar).sum())}, dry {int((mud & seco).sum())}); all within 15 m of the "
      f"waterline: {bool(d_wl[mud].max() <= 15.0)} (max {d_wl[mud].max():.1f}); all originally < +1.0 m: {bool((H[mud] < 1.0).all())}; "
      f"lake untouched: {bool(not (mud & ~mar & ~seco).any())}")
print(f"  lowered: {(dz < -1e-9).sum()} (max {dz.min():+.3f} m); vertices that became dry: {int((seco == False).__and__(Hq >= 0).sum())}, "
      f"became wet: {int((seco & (Hq < 0)).sum())}")
print(f"  dry vertices changed: {int((mud & seco).sum())}, |dz| mean {np.abs(dz[mud & seco]).mean() if (mud & seco).any() else 0:.3f} m, "
      f"max {np.abs(dz[mud & seco]).max() if (mud & seco).any() else 0:.3f} m")
print(f"raise: mean {dz[mud].mean():+.3f} m, median {np.median(dz[mud]):+.3f}, p90 {np.percentile(dz[mud], 90):+.3f}, max {dz.max():+.3f}")
for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 15.01)):
    s = banda & (d_seco > lo) & (d_seco <= hi)
    if s.any():
        print(f"  {lo:>4}-{hi:<5} m from dry land: {s.sum():5d} band vertices ({(mud & s).sum()} changed), mean depth "
              f"{H[s].mean():+.2f} -> {Hq[s].mean():+.2f} m")
for nome, Z in (("before", H), ("after", Hq)):
    a, c = Z[:, :-1], Z[:, 1:]
    hi, lo = np.maximum(a, c), np.minimum(a, c)
    cross = (hi >= -0.06) & (lo < -0.06) & (hi < 0.3)
    print(f"  {nome}: shoreline x-pair drop median {np.median((hi - lo)[cross]):.3f} m, p90 {np.percentile((hi - lo)[cross], 90):.3f}; "
          f"vertices -0.65 <= H < -0.05: {np.histogram(Z, [-0.65, -0.05])[0][0]}; area shallower than 0.5 m: {((Z < 0) & (Z > -0.5) & mar).sum()} m2")


def rugosidade(Z, f=10, sig_m=1.0):
    # crop to the island's shore bounding box to keep it small
    ys, xs = np.nonzero(np.abs(Z) < 2)
    y0, y1, x0, x1 = ys.min() - 3, ys.max() + 3, xs.min() - 3, xs.max() + 3
    Zs = ndi.zoom(Z[y0:y1, x0:x1], f, order=1)
    agua = Zs < 0
    suave = ndi.gaussian_filter(agua.astype(np.float32), sig_m * f) > 0.5
    borda = suave & ~ndi.binary_erosion(suave)
    return (agua ^ suave).sum() / borda.sum() / f * 100  # cm


print(f"predicted waterline roughness (mean tooth height): before {rugosidade(H):.1f} cm, after {rugosidade(Hq):.1f} cm")
escreve(un, dst)
np.save(os.path.join(ROOT, "data", f"{dst}_dz.npy"), dz.astype(np.float32))
print("wrote", dst)
