"""Step 1: measure the teeth in metres.  python dentes_metros.py <png> <CAM> <box x0,y0,x1,y1>

1. Water mask in the box exactly as tools/serrilhado.py builds it (same reader, same Otsu on log luma).
2. Shoreline pixels (water pixel with a land 4-neighbour) unprojected onto the sea plane z = 0 with the shot's camera
   from CAMS below (UE: X fwd, Y right, Z up; horizontal FOV; 1920 x 1080).
3. A staircase made of axis-aligned steps puts its vertical risers on lines x = x0 + k p and its treads on
   y = y0 + k p. Periodogram of the shoreline points' world x and y: P(p) = |mean exp(2 pi i x / p)|^2 (points of
   the near-straight parts weighted by how axis-aligned their local boundary is). The peak gives the step size and
   its phase gives where the grid lines are (offset mod p, in metres).
4. Also: Landscape height (data/H_erosao.npy, bilinear) at the unprojected shoreline points, to check the projection
   (the waterline should be at H ~ 0 if the sea meets the relief at z = 0).
"""
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.abspath(__file__))
FF = os.environ.get("FFMPEG", "ffmpeg")


class S:
    """The two functions this script used from tools/serrilhado.py (the tooth measure written before the session)."""

    @staticmethod
    def ler(p, w=1920):
        """Image -> float RGB 0..1, scaled to 1920 px wide, decoded by ffmpeg."""
        info = subprocess.run([FF, "-hide_banner", "-i", p], capture_output=True, text=True).stderr
        m_ = re.search(r", (\d{3,5})x(\d{3,5})", info)
        W0, H0 = int(m_.group(1)), int(m_.group(2))
        h = int(round(H0 * w / W0))
        raw = subprocess.run([FF, "-v", "error", "-i", p, "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32) / 255

    @staticmethod
    def otsu(x):
        hist, ed = np.histogram(x, 256, (0, 1))
        c = (ed[:-1] + ed[1:]) / 2
        w0 = np.cumsum(hist)
        w1 = w0[-1] - w0
        m0 = np.cumsum(hist * c) / np.maximum(w0, 1)
        mt = (hist * c).sum()
        m1 = (mt - np.cumsum(hist * c)) / np.maximum(w1, 1)
        var = w0 * w1 * (m0 - m1) ** 2
        return float(c[int(np.argmax(var))])

CAMS = {
    "COSTA_TOPO": ((15804.8, 868.4, 5500), (-77.692, -157.027), 73.7),
    "COSTA_DRONE": ((18843.1, 2156.3, 2500), (-29.055, -157.027), 65.5),
    "S_OVER": ((25000, 4500, 17000), (-33.7, -168.7), 65.5),
    "LONGE_DRONE": ((25000, 13000, 11000), (-15.5, -142.2), 65.5),
    "DRONE_N": ((-1600, 29000, 12000), (-22, -84), 73.7),
}


def unproject(u, v, cam, W=1920, H=1080, z0=0.0):
    (cx, cy, cz), (pitch, yaw), fov = CAMS[cam]
    th, ps = math.radians(pitch), math.radians(yaw)
    F = np.array([math.cos(th) * math.cos(ps), math.cos(th) * math.sin(ps), math.sin(th)])
    R = np.array([-math.sin(ps), math.cos(ps), 0.0])
    U = np.cross(R, F)  # UE is left-handed; build up so that it points +Z for pitch 0
    U = U if U[2] > 0 else -U
    t = math.tan(math.radians(fov) / 2)
    a = (2 * (u + 0.5) / W - 1) * t
    b = -(2 * (v + 0.5) / H - 1) * t * H / W
    d = F[None, :] + a[:, None] * R[None, :] + b[:, None] * U[None, :]
    s = (z0 - cz) / d[:, 2]
    return np.stack([cx + s * d[:, 0], cy + s * d[:, 1]], 1) / 100.0  # metres


def mascara(p, caixa):
    a = S.ler(p)
    H, W = a.shape[:2]
    x0, y0, x1, y1 = map(float, caixa.split(","))
    r0, c0 = int(y0 * H), int(x0 * W)
    a = a[r0:int(y1 * H), c0:int(x1 * W)]
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    lg = np.log10(L + 0.004)
    t = float(10 ** (S.otsu((lg + 2.4) / 2.4) * 2.4 - 2.4) - 0.004)
    agua = L < t
    lab, n = ndi.label(agua)
    tam = ndi.sum(agua, lab, range(1, n + 1))
    agua = lab == (int(np.argmax(tam)) + 1)
    terra = ~agua
    labt, nt = ndi.label(terra)
    tamt = ndi.sum(terra, labt, range(1, nt + 1))
    for i, s in enumerate(tamt):
        if s < 400:
            agua[labt == i + 1] = True
    return agua, r0, c0


def periodograma(x, w, ps):
    out = []
    for p in ps:
        z = (w * np.exp(2j * np.pi * x / p)).sum() / w.sum()
        out.append((abs(z) ** 2, (np.angle(z) / (2 * np.pi) * p) % p))
    return np.array(out)


def main():
    png, cam, caixa = sys.argv[1:4]
    agua, r0, c0 = mascara(png, caixa)
    cruz = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
    borda = agua & ~ndi.binary_erosion(agua, cruz, border_value=1)
    borda[:3, :] = borda[-3:, :] = borda[:, :3] = borda[:, -3:] = False
    vv, uu = np.nonzero(borda)
    P = unproject(uu + c0, vv + r0, cam)
    # local boundary orientation in the image -> in world: use world neighbours via the mask's gradient direction
    g = ndi.gaussian_filter(agua.astype(float), 1.0)
    gy, gx = np.gradient(g)
    du, dv = gx[vv, uu], gy[vv, uu]
    P2 = unproject(uu + c0 + du / (np.hypot(du, dv) + 1e-9), vv + r0 + dv / (np.hypot(du, dv) + 1e-9), cam)
    n = P2 - P  # world normal of the boundary (water -> land is -gradient; sign does not matter)
    ang = np.degrees(np.arctan2(n[:, 1], n[:, 0])) % 180
    # riser = boundary normal along world x (normal angle ~0/180): those points sit on x = const lines
    wx = np.cos(np.radians(ang)) ** 8
    wy = np.sin(np.radians(ang)) ** 8
    ps = np.arange(0.40, 3.0, 0.002)
    Px = periodograma(P[:, 0], wx, ps)
    Py = periodograma(P[:, 1], wy, ps)
    Pt = (Px[:, 0] + Py[:, 0]) / 2
    # pixel size on the sea in this box
    span = np.ptp(P, 0)
    print(f"{len(P)} shoreline px; world x {P[:,0].min():.1f}..{P[:,0].max():.1f} m, y {P[:,1].min():.1f}..{P[:,1].max():.1f} m")
    lado = np.linalg.norm(unproject(np.array([960.0, 961.0]), np.array([540.0, 540.0]), cam)[1] -
                          unproject(np.array([960.0]), np.array([540.0]), cam)[0])
    print(f"pixel on the sea at image centre: {lado * 100:.1f} cm")
    hist, ed = np.histogram(ang, 18, (0, 180))
    print("boundary normal angle histogram (10 deg bins, world):", hist.tolist())
    o = np.argsort(Pt)[::-1]
    picos = []
    for i in o:
        if all(abs(ps[i] - ps[j]) > 0.05 for j in picos):
            picos.append(i)
        if len(picos) == 6:
            break
    print("periodogram peaks (period m: power x / power y, phase x / phase y m):")
    for i in picos:
        print(f"  p={ps[i]:.3f}  Px={Px[i,0]:.3f} Py={Py[i,0]:.3f}  phase_x={Px[i,1]:.3f} phase_y={Py[i,1]:.3f}")
    for nome, p, orig in (("Landscape 1 m", 1.0, -252.0), ("water info 1.171875 m", 1.171875, -600.0),
                          ("RVT height mip1 0.984 m", 504 / 512, -252.0), ("RVT height mip0 0.492 m", 504 / 1024, -252.0),
                          ("water mesh 0.375 m", 0.375, 0.0), ("2x landscape", 2.0, -252.0), ("2x water info", 2.34375, -600.0)):
        i = int(np.argmin(abs(ps - p)))
        print(f"  candidate {nome:26s} Px={Px[i,0]:.3f} Py={Py[i,0]:.3f}  phase_x={Px[i,1]:.3f} phase_y={Py[i,1]:.3f}"
              f"  (grid lines at {(orig % p):.3f} mod p; texel centres at {((orig + p / 2) % p):.3f})")
    # Landscape height at the shoreline points
    Hm = np.load(os.path.join(ROOT, "data", "H_erosao.npy"))
    xi, yi = P[:, 0] + 252, P[:, 1] + 252
    h = ndi.map_coordinates(Hm, [yi, xi], order=1)
    print(f"H_erosao at the shoreline: median {np.median(h):+.2f} m, p10 {np.percentile(h,10):+.2f}, p90 {np.percentile(h,90):+.2f}")
    np.savez(os.path.join(ROOT, "data", "dentes_" + os.path.basename(png).replace(".png", "") + ".npz"), P=P, ang=ang, ps=ps, Px=Px, Py=Py)


if __name__ == "__main__":
    main()
