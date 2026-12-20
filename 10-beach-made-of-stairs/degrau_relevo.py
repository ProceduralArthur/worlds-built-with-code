"""Step 1: the cliff at the waterline in data/H_erosao.npy, island-wide.  python degrau_relevo.py
- histogram of vertex heights between -2 and +0.5 m (a gap = heights that do not exist);
- for every pair of 4-neighbour vertices straddling the shoreline (one >= -0.06, other < -0.06): the drop, and how
  many such pairs exist; compared with the same pairs one row further inland (the normal beach slope);
- the shore band the plan allows (H < +1 m, within 15 m of the waterline): vertex count."""
import os

import numpy as np
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.abspath(__file__))
H = np.load(os.path.join(ROOT, "data", "H_erosao.npy"))
print("shape", H.shape, "min/max", H.min().round(2), H.max().round(2))
hist, ed = np.histogram(H, np.arange(-2.0, 0.55, 0.05))
for c, e in zip(hist, ed):
    print(f"  {e:+.2f}..{e + 0.05:+.2f}: {c}")
# drops between neighbours
for name, sl1, sl2 in (("x", (slice(None), slice(None, -1)), (slice(None), slice(1, None))),
                       ("y", (slice(None, -1), slice(None)), (slice(1, None), slice(None)))):
    a, b = H[sl1], H[sl2]
    hi, lo = np.maximum(a, b), np.minimum(a, b)
    cross = (hi >= -0.06) & (lo < -0.06) & (hi < 0.3)
    d = (hi - lo)[cross]
    print(f"{name}-pairs straddling the shoreline: {cross.sum()}, drop median {np.median(d):.3f} m, p10 {np.percentile(d,10):.3f}, p90 {np.percentile(d,90):.3f}")
    near = (hi >= 0.1) & (hi < 0.5) & (lo >= 0)
    d2 = (hi - lo)[near]
    print(f"   inland pairs 0..0.5 m: {near.sum()}, step median {np.median(d2):.3f} m (normal beach slope per metre)")
    deep = (hi < -1.2) & (hi > -2.5)
    d3 = (hi - lo)[deep]
    print(f"   underwater pairs -2.5..-1.2 m: {deep.sum()}, step median {np.median(d3):.3f} m")
seco = H >= -0.06
borda = seco & ~ndi.binary_erosion(seco)
dist = ndi.distance_transform_edt(~borda)
banda = (H < 1.0) & (dist <= 15)
print("shoreline vertices", int(borda.sum()), "; plan's shore band (H<1, <=15 m from waterline):", int(banda.sum()))
# components of dry land (islands)
lab, n = ndi.label(seco)
sz = np.sort(ndi.sum(seco, lab, range(1, n + 1)))[::-1]
print("dry components", n, "largest", sz[:5])
