"""C3: a small whole shed, 2.4 x 3.0 m, on the round-7 corner (5650, 9950), yaw 189 (folder Pier8/C3_Shed).
    py "C:/path/to/c3_shed.py" build | check
Local frame (cm): origin = outer corner on the ground, +X along the 2.4 m gable wall A (door), +Y along the 3.0 m eave
wall B (window), inside = +X +Y. Heights below are above ZS = top of the sills.
  frame   4 Esteio corner posts (tops 154, about 0.9 m in the sand), sills between them (Viga x0.9 under the long
          walls, Travessa x1.06 under the gable walls), 2 Viga wall plates on the posts (154-172)
  walls   upright TabuaLonga standing on the sills, one board from sill to plate (eave walls, 154 = x0.77) or from
          sill to the roof line (gable walls, 177-259 = x0.88-1.295), Ripa battens over the joints
  roof    gable across the 2.4 m side, 40 deg: 7 pairs of Caibro x0.77 (200 cm) leaning on each other at the ridge and
          resting on the plates, 13 rows of Ripa battens per slope, Telha shingles 15 cm exposed, 3 Cumeeira x1.2
  door    MolduraPorta x1.15 wide (opening 67.3 x 194.3) on the gable sill, Porta unscaled hung on its outer face
  window  MolduraJanela in eave wall B on two courses of horizontal TabuaCurta, two FolhaJanela (one mirrored)"""
import importlib
import os
import math
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r8lib  # noqa: E402

importlib.reload(r8lib)
FOLDER = "Pier8/C3_Shed"
ROOF = "Pier8/C3_Shed/Roof"
OLD = "Pier/S7_Hut"
KEEP = ("P7_Barrel", "P7_Bucket", "P7_RopeCoil")
CORNER = (5650.0, 9950.0)
YAW = 189.0
PITCH = 40.0
WX, WY = 240.0, 300.0
PLATE_TOP = 172.0
EXPO = 15.0


def _geo():
    cy, sy = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
    return cy, sy


def Wp(x, y, z):
    cy, sy = _geo()
    return unreal.Vector(CORNER[0] + cy * x - sy * y, CORNER[1] + sy * x + cy * y, z)


def hv(dx, dy, dz):
    cy, sy = _geo()
    return unreal.Vector(cy * dx - sy * dy, sy * dx + cy * dy, dz)


def G(x, y):
    p = Wp(x, y, 0)
    return r8lib.ground(p.x, p.y)


def zr(x):
    """underside of the rafters above ZS at local x"""
    xx = x if x <= WX / 2 else WX - x
    return PLATE_TOP + (xx - 7.0) * math.tan(math.radians(PITCH))


def build():
    from r8lib import K, spawn
    ML = unreal.MathLibrary
    R = unreal.Rotator
    rnd = random.Random(830)
    print("removed own Pier8 actors from a previous run:", r8lib.clear_folder(FOLDER) + r8lib.clear_folder(ROOF))
    old = r8lib.in_folder(OLD)
    out = [a for a in old if not a.get_actor_label().startswith(KEEP)]
    if out:
        print("round-7 hut pieces recorded in data/removed_r8.json:", len(out), sorted(set(a.get_actor_label().rsplit("_", 1)[0] for a in out)), "-> file holds", r8lib.record_removed(out, "C3"))
        for a in out:
            r8lib.eas().destroy_actor(a)
    print("stay in", OLD, ":", [a.get_actor_label() for a in r8lib.in_folder(OLD)])
    gs = [G(x, y) for x in range(0, 241, 40) for y in range(0, 301, 50)]
    gmin, gmax = min(gs), max(gs)
    ZS = gmin + 11.0
    print("ground under the footprint min %.1f max %.1f (spread %.1f) -> sill top ZS = %.1f; corners %s" % (gmin, gmax, gmax - gmin, ZS, [round(G(x, y) - ZS, 1) for x, y in ((0, 0), (240, 0), (0, 300), (240, 300))]))
    c40, s40 = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
    n = {}
    UP = unreal.Vector(0, 0, 1)
    DOWN = unreal.Vector(0, 0, -1)

    def add(kind, name, target, rot, folder=FOLDER, **k):
        n[kind] = n.get(kind, 0) + 1
        return spawn(K(name), target, rot, label=f"C3_{kind}_{n[kind]:03d}", folder=folder, **k)

    yawX, yawY = YAW, YAW + 90.0
    # ---- frame
    for i, (x, y) in enumerate(((7, 7), (233, 7), (7, 293), (233, 293))):
        add("Post", "Esteio_Mofo" if i == 3 else "Esteio_Gasta", Wp(x, y, ZS + 154.0 - 240.0), R(roll=0, pitch=0, yaw=YAW + 90 * i))
    for i, x in enumerate((7.0, 233.0)):
        add("SillLong", "Viga_Musgo" if i else "Viga_Gasta", Wp(x, 150, ZS), R(roll=0, pitch=0, yaw=yawY + 180 * i), scale=(0.9, 1, 1), anchor=(0.5, 0.5, 1.0))
        add("Plate", "Viga_Gasta", Wp(x, 150, ZS + 154.0), R(roll=0, pitch=0, yaw=yawY + 180 * (1 - i)), anchor=(0.5, 0.5, 0.0))
    for i, y in enumerate((7.0, 293.0)):
        add("SillGable", "Travessa_Musgo" if i else "Travessa_Gasta", Wp(120, y, ZS), R(roll=0, pitch=0, yaw=yawX + 180 * i), scale=(1.06, 1, 1), anchor=(0.5, 0.5, 1.0))

    # ---- walls. board(): one upright TabuaLonga, bottom on the sill, inner face on `inner`
    seqs = {}

    def pick(wall, low_shade):
        seq = seqs.setdefault(wall, [])
        while True:
            r = rnd.random()
            if low_shade:
                var = "TabuaLonga_Gasta" if r < 0.34 else "TabuaLonga_Desbotada" if r < 0.56 else "TabuaLonga_Mofo" if r < 0.86 else "TabuaLonga_Musgo"
            else:
                var = "TabuaLonga_Gasta" if r < 0.42 else "TabuaLonga_Desbotada" if r < 0.80 else "TabuaLonga_Mofo"
            if var == "TabuaLonga_Musgo" and seq and seq[-1] == var:
                continue
            if len(seq) >= 2 and seq[-1] == var and seq[-2] == var:
                continue
            seq.append(var)
            return var

    def upright(kind, name, base_xy, normal, length, wscale=1.0, full=200.0, flip=False, ytrim=1.0):
        # X = up (or down when flipped), Z = outward normal; pivot at the start of the length on the inner face
        if flip:
            return add(kind, name, Wp(base_xy[0], base_xy[1], ZS + length), ML.make_rot_from_xz(DOWN, hv(*normal)), scale=(length / full, wscale, 1))
        return add(kind, name, Wp(base_xy[0], base_xy[1], ZS), ML.make_rot_from_xz(UP, hv(*normal)), scale=(length / full, wscale, 1))

    walls = []       # (wall name, list of (coordinate centre, length)) for the battens
    # eave wall B (x = 0), boards y 14..286, window in slots 5..9 (y 94..174)
    lens = []
    for i in range(17):
        yc = 14.0 + 16.0 * i + 8.0
        if 5 <= i <= 9:
            lens.append((yc, None))
            continue
        upright("BoardB", pick("B", False), (4.0, yc), (-1, 0, 0), 154.0, flip=bool(i % 2))
        lens.append((yc, 154.0))
    walls.append(("B", lens))
    for j, zc in enumerate((8.0, 24.0, 140.0)):       # horizontal 1 m boards (x0.8 = 80 cm) under and over the window
        add("BoardWin", "TabuaCurta_Gasta", Wp(4.0, 94.0 if j != 1 else 174.0, ZS + zc), ML.make_rot_from_xz(hv(0, 1 if j != 1 else -1, 0), hv(-1, 0, 0)), scale=(0.8, 1, 1))
    # eave wall D (x = 240), shaded side
    lens = []
    for i in range(17):
        yc = 14.0 + 16.0 * i + 8.0
        upright("BoardD", pick("D", True), (236.0, yc), (1, 0, 0), 154.0, flip=bool(i % 2))
        lens.append((yc, 154.0))
    walls.append(("D", lens))
    # back gable (y = 300): 13 boards x 16.31 cm between the posts, each up to the roof line
    lens = []
    wb = 212.0 / 13.0
    for i in range(13):
        xc = 14.0 + wb * (i + 0.5)
        L = min(zr(xc - wb / 2), zr(xc + wb / 2)) - 1.0
        upright("BoardC", pick("C", True), (xc, 295.0), (0, 1, 0), L, wscale=wb / 16.0, flip=bool(i % 2))
        lens.append((xc, L))
    walls.append(("C", lens))
    # front gable A (y = 0): door frame x 62.5..177.5, 3 boards each side
    FX0, FX1 = 62.5, 177.5
    lens = []
    wa = (FX0 - 14.0) / 3.0
    for i in range(3):
        xc = 14.0 + wa * (i + 0.5)
        L = min(zr(xc - wa / 2), zr(xc + wa / 2)) - 1.0
        upright("BoardA", pick("A", False), (xc, 5.0), (0, -1, 0), L, wscale=wa / 16.0, flip=bool(i % 2))
        lens.append((xc, L))
    lens.append((120.0, None))
    for i in range(3):
        xc = FX1 + wa * (i + 0.5)
        L = min(zr(xc - wa / 2), zr(xc + wa / 2)) - 1.0
        upright("BoardA", pick("A", False), (xc, 5.0), (0, -1, 0), L, wscale=wa / 16.0, flip=bool(i % 2))
        lens.append((xc, L))
    walls.append(("A", lens))
    add("BoardLintel", "TabuaCurta_Gasta", Wp(80.0, 5.0, ZS + 218.0), ML.make_rot_from_xz(hv(1, 0, 0), hv(0, -1, 0)), scale=(0.8, 1, 1))
    # battens over the joints (Ripa, one variant: every other one turned end for end); two left out on purpose
    spec = {"B": ((-1, 0, 0), lambda c: (1.0, c)), "D": ((1, 0, 0), lambda c: (239.0, c)), "C": ((0, 1, 0), lambda c: (c, 298.0)), "A": ((0, -1, 0), lambda c: (c, 2.0))}
    nb = 0
    for wall, ls in walls:
        normal, pos = spec[wall]
        for (c0, l0), (c1, l1) in zip(ls, ls[1:]):
            if l0 is None or l1 is None:
                continue
            nb += 1
            if (wall, nb) in (("D", 26), ("C", 37)):
                n["BattenLeftOut"] = n.get("BattenLeftOut", 0) + 1
                continue
            upright("Batten", "Ripa_Gasta", pos((c0 + c1) / 2), normal, max(154.0, min(l0, l1) - rnd.uniform(0, 4)), flip=bool(nb % 2))
    # ---- door: frame on the gable sill, x1.15 wide (opening 58.5 -> 67.3 cm); leaf unscaled on the outer face, open 72 deg
    add("DoorFrame", "MolduraPorta_Gasta", Wp(120.0, 6.0, ZS), R(roll=0, pitch=0, yaw=yawX), scale=(1.15, 1, 1))
    gd = max(G(x, y) for x in range(60, 181, 20) for y in (-5, -30, -60, -90))
    door_z = max(ZS - 2.0, gd + 2.0)
    phi = math.radians(72.0)
    HX = 120.0 - 42.5
    g = (math.cos(phi), -math.sin(phi))
    f = (-math.sin(phi), -math.cos(phi))
    door = add("Door", "Porta_Gasta", Wp(HX, -2.5, door_z), R(roll=0, pitch=0, yaw=YAW - 72.0))
    for hz in (28.0, 172.0):
        add("Hinge", "Dobradica_Ferrugem", Wp(HX + g[0] * 17.5 + f[0] * 2.5, -2.5 + g[1] * 17.5 + f[1] * 2.5, door_z + hz), ML.make_rot_from_xz(hv(g[0], g[1], 0), hv(f[0], f[1], 0)))
    print("door: leaf 85 x 200 unscaled, bottom at ZS%+.1f (highest sand in its swing ZS%+.1f), top ZS+%.1f; frame opening 67.3 x 194.3 on the sill; free end at local (%.0f, %.0f)" % (
        door_z - ZS, gd - ZS, door_z - ZS + 200.0, HX + g[0] * 85, -2.5 + g[1] * 85))
    # ---- window in wall B: frame y 94..174, base on two courses of horizontal boards (32 cm)
    add("WindowFrame", "MolduraJanela_Gasta", Wp(4.0, 134.0, ZS + 32.0), R(roll=0, pitch=0, yaw=yawY))
    for mirrored, hy, deg in ((False, 174.0, 158.0), (True, 94.0, 38.0)):
        a = math.radians(deg)
        if not mirrored:
            gg = (-math.sin(a), -math.cos(a))      # (x, y) direction of the leaf from its hinge
            ff = (-math.cos(a), math.sin(a))
            xv = gg
        else:
            gg = (-math.sin(a), math.cos(a))
            ff = (-math.cos(a), -math.sin(a))
            xv = (-gg[0], -gg[1])
        yaw = YAW + math.degrees(math.atan2(xv[1], xv[0]))
        add("Shutter", "FolhaJanela_Gasta", Wp(-2.0, hy, ZS + 37.0), R(roll=0, pitch=0, yaw=yaw), scale=(-1 if mirrored else 1, 1, 1))
        for hz in (18.0, 74.0):
            add("Hinge", "Dobradica_Ferrugem", Wp(-2.0 + gg[0] * 17.5 + ff[0] * 2.0, hy + gg[1] * 17.5 + ff[1] * 2.0, ZS + 37.0 + hz), ML.make_rot_from_xz(hv(gg[0], gg[1], 0), hv(ff[0], ff[1], 0)))
    # ---- roof
    LR = 260.0 * 0.77
    slopes = {}
    for nm, sgn in (("B", 1.0), ("D", -1.0)):
        xr = 119.0 if sgn > 0 else 121.0
        xe = xr - sgn * LR * c40
        ze = zr(xr) - LR * s40
        slopes[nm] = (xe, ze, (sgn * c40, s40), (-sgn * s40, c40))

    def rp(nm, s, y, off):
        xe, ze, u, nn = slopes[nm]
        return Wp(xe + u[0] * s + nn[0] * off, y, ZS + ze + u[1] * s + nn[1] * off)

    def rv(nm, a_u, a_y, a_n):
        xe, ze, u, nn = slopes[nm]
        return hv(u[0] * a_u + nn[0] * a_n, a_y, u[1] * a_u + nn[1] * a_n)
    ks = 0
    for nm in ("B", "D"):
        for j, y in enumerate((-15.0, 40.0, 95.0, 150.0, 205.0, 260.0, 315.0)):
            if (j + (nm == "D")) % 2 == 0:
                add("Rafter", "Caibro_Gasta", rp(nm, 0, y, 0), ML.make_rot_from_xz(rv(nm, 1, 0, 0), rv(nm, 0, 0, 1)), scale=(0.77, 1, 1))
            else:
                add("Rafter", "Caibro_Gasta", rp(nm, LR, y, 0), ML.make_rot_from_xz(rv(nm, -1, 0, 0), rv(nm, 0, 0, 1)), scale=(0.77, 1, 1))
        for k in range(13):
            s = 7.0 + 15.0 * k
            add("RoofBatten", "Ripa_Gasta", rp(nm, s, -30.0, 10.0), ML.make_rot_from_xz(rv(nm, 0, 1, 0), rv(nm, 0, 0, 1)), scale=(0.9, 1, 1), folder=ROOF)
            add("RoofBatten", "Ripa_Gasta", rp(nm, s, 330.0, 10.0), ML.make_rot_from_xz(rv(nm, 0, -1, 0), rv(nm, 0, 0, 1)), scale=(0.9, 1, 1), folder=ROOF)
        # shingles: course 0 = starter lying flat on the battens, courses 1..12 over it, 15 cm exposed
        holes = {(5, 7), (8, 13), (9, 4)} if nm == "B" else set()
        for c in range(13):
            sb = -3.0 + EXPO * max(0, c - 1)
            sx = 0.85 if c == 12 else 1.0
            L = 45.0 * sx
            hb = 0.0 if c == 0 else 2.0 if c == 1 else 4.0
            tau = math.asin(hb / L)
            xdir = (math.cos(tau), -math.sin(tau))          # (along u, along n): from the butt up to the head
            zdir = (math.sin(tau), math.cos(tau))
            y = -30.0 + (0.0 if c % 2 == 0 else -9.0) + rnd.uniform(0, 1.5)
            prev = []
            idx = 0
            while True:
                sy = rnd.uniform(0.92, 1.06 if c == 12 else 1.08)
                w = 18.0 * sy
                if y + w > 331.5:
                    break
                idx += 1
                if y + w < -30.0:
                    y += w + rnd.uniform(0.2, 0.7)
                    continue
                while True:
                    r = rnd.random()
                    eave, ridge = c <= 2, c >= 10
                    if nm == "B":
                        qb = 0.10 if c == 1 else 0.02
                        var = "Quebrada" if r < qb else "Gasta" if r < qb + 0.45 else "Desbotada" if r < qb + 0.80 else "Mofo" if r < qb + 0.90 else "Musgo"
                    else:
                        pm = 0.38 if (eave or ridge) else 0.12
                        var = "Musgo" if r < pm else "Mofo" if r < pm + (0.30 if ridge else 0.18) else "Desbotada" if r < pm + (0.30 if ridge else 0.18) + 0.12 else "Gasta"
                    if len(prev) >= 2 and prev[-1] == var and prev[-2] == var:
                        continue
                    break
                prev.append(var)
                if (c, idx) in holes:
                    n["ShingleLeftOut"] = n.get("ShingleLeftOut", 0) + 1
                else:
                    dlt = math.radians(rnd.uniform(-2.0, 2.0))
                    fl = -1.0 if rnd.random() < 0.5 else 1.0
                    xv = rv(nm, xdir[0] * math.cos(dlt) * fl, math.sin(dlt) * fl, xdir[1] * math.cos(dlt) * fl)
                    zv = rv(nm, zdir[0], 0, zdir[1])
                    add("Shingle", "Telha_" + var, rp(nm, sb + L * math.cos(tau) / 2, y + w / 2, 12.0 + hb / 2), ML.make_rot_from_xz(xv, zv), scale=(sx, sy, 1), folder=ROOF)
                    ks += 1
                y += w + rnd.uniform(0.2, 0.7)
    # ridge: 3 Cumeeira, uniform 1.2 (360 cm), legs resting on the top course
    zc = zr(120.0 - 18.4) + (12.0 + 5.0) / c40
    for j in range(3):
        if j % 2 == 0:
            add("Ridge", "Cumeeira_Gasta", Wp(120.0, -30.0 + 120.0 * j, ZS + zc), R(roll=0, pitch=0, yaw=yawY), scale=(1.2, 1.2, 1.2), folder=ROOF)
        else:
            add("Ridge", "Cumeeira_Gasta", Wp(120.0, -30.0 + 120.0 * (j + 1), ZS + zc), R(roll=0, pitch=0, yaw=yawY + 180), scale=(1.2, 1.2, 1.2), folder=ROOF)
    # two broken shingles fallen under the sunny eave
    for x, y, yw in ((-52.0, 60.0, 30.0), (-71.0, 212.0, 112.0)):
        p = Wp(x, y, 0)
        add("ShingleFallen", "Telha_Quebrada", unreal.Vector(p.x, p.y, G(x, y) - 0.3), R(roll=0, pitch=0, yaw=yw), decals=True)
    print("shingles laid:", ks, "| exposure", EXPO, "cm | left out on purpose:", n.get("ShingleLeftOut", 0))
    print("roof: pitch %.0f deg; rafter underside at the plate ZS+%.1f, at the ridge ZS+%.1f; eave tip at local x %.1f, ZS+%.1f; ridge cap base ZS+%.1f" % (
        PITCH, PLATE_TOP, zr(119.0), slopes["B"][0], slopes["B"][1], zc))
    print("pieces:", dict(sorted(n.items())))
    print("actors:", len(r8lib.in_folder(FOLDER)), "+ roof", len(r8lib.in_folder(ROOF)), "| left in", OLD, len(r8lib.in_folder(OLD)))


def check():
    acts = r8lib.in_folder(FOLDER) + r8lib.in_folder(ROOF)
    by = {}
    for a in acts:
        by.setdefault(a.get_actor_label().split("_")[1], []).append(a)
    print("actors", len(acts), {k: len(v) for k, v in sorted(by.items())})
    gs = [G(x, y) for x in range(0, 241, 40) for y in range(0, 301, 50)]
    ZS = min(gs) + 11.0
    sc = {}
    for a in acts:
        s = a.get_actor_scale3d()
        v = [abs(s.x), abs(s.y), abs(s.z)]
        k = a.get_actor_label().split("_")[1]
        e = sc.setdefault(k, [9.0, 0.0, 0.0])
        e[0], e[1], e[2] = min(e[0], *v), max(e[1], *v), max(e[2], max(v) / min(v))
    print("scale per kind (min, max, max ratio):", {k: [round(x, 3) for x in v] for k, v in sc.items() if abs(v[0] - 1) > 1e-3 or abs(v[1] - 1) > 1e-3})
    for a in by["Post"]:
        l = a.get_actor_location()
        g = r8lib.ground(l.x, l.y)
        z0, z1 = r8lib.zrange(a)
        print("  %s top %.1f above the sand, %.1f cm in the sand" % (a.get_actor_label(), z1 - g, g - z0))
    for kind in ("SillLong", "SillGable"):
        for a in by[kind]:
            o, e = a.get_actor_bounds(False)
            z0, z1 = r8lib.zrange(a)
            mn, mx = a.static_mesh_component.get_local_bounds()
            t = a.get_actor_transform()
            hs = []
            for fr in (0.0, 0.25, 0.5, 0.75, 1.0):
                w = unreal.MathLibrary.transform_location(t, unreal.Vector(mn.x + (mx.x - mn.x) * fr, 0, 0))
                hs.append(round(z0 - r8lib.ground(w.x, w.y), 1))
            print("  %s z %.1f..%.1f | underside minus sand along it (negative = in the sand): %s" % (a.get_actor_label(), z0, z1, hs))
    for kind in ("BoardA", "BoardB", "BoardC", "BoardD", "Batten"):
        zz = [r8lib.zrange(a) for a in by.get(kind, [])]
        print("  %s: n %d, bottoms %.1f..%.1f above ZS, tops %.1f..%.1f above ZS" % (kind, len(zz), min(z[0] for z in zz) - ZS, max(z[0] for z in zz) - ZS, min(z[1] for z in zz) - ZS, max(z[1] for z in zz) - ZS))
    for kind in ("Plate", "Rafter", "RoofBatten", "Shingle", "Ridge", "DoorFrame", "Door", "WindowFrame", "Shutter"):
        zz = [r8lib.zrange(a) for a in by.get(kind, [])]
        print("  %s: n %d, z %.1f..%.1f above ZS" % (kind, len(zz), min(z[0] for z in zz) - ZS, max(z[1] for z in zz) - ZS))
    var = {}
    for a in by["Shingle"]:
        k = a.static_mesh_component.static_mesh.get_name().split("Telha_")[1]
        var[k] = var.get(k, 0) + 1
    print("  shingle variants:", var)
    # the opening: traces through the doorway at Mara's height, and head room inside
    ignore = r8lib.water_actors()
    for zt in (30.0, 100.0, 170.0, 190.0):
        hits = []
        for x in (90.0, 105.0, 120.0, 135.0, 150.0):
            tr = r8lib.trace(Wp(x, -40.0, ZS + zt), Wp(x, 60.0, ZS + zt), ignore + by["Door"])
            hits.append("-" if tr is None else tr[1])
        print("  doorway traces at ZS+%.0f, x = 90/105/120/135/150 (- = free):" % zt, hits)
    for x, y in ((120, 150), (60, 150), (180, 150), (120, 40), (120, 260)):
        up = r8lib.trace(Wp(x, y, ZS + 20.0), Wp(x, y, ZS + 400.0), ignore)
        print("  head room at local (%d, %d): %s" % (x, y, "open sky" if up is None else "%.1f cm above ZS (%s)" % (up[0].z - ZS, up[1])))
    # roof coverage from above: a grid of traces down; what do they hit first?
    cnt = {}
    for xi in range(-28, 269, 8):
        for yi in range(-26, 327, 8):
            tr = r8lib.trace(Wp(xi, yi, ZS + 500.0), Wp(xi, yi, ZS + 100.0), ignore)
            k = "nothing" if tr is None else tr[1].split("_")[1] if tr[1].startswith("C3_") else tr[1]
            cnt[k] = cnt.get(k, 0) + 1
    print("  roof seen from above (traces on an 8 cm grid over the roof outline):", cnt)
    for a in r8lib.in_folder(OLD):
        o, e = a.get_actor_bounds(False)
        cy, sy = _geo()
        rx, ry = o.x - CORNER[0], o.y - CORNER[1]
        print("  stays %s at local (%.0f, %.0f), half size %.0f x %.0f, z %.1f..%.1f" % (a.get_actor_label(), rx * cy + ry * sy, -rx * sy + ry * cy, e.x, e.y, o.z - e.z, o.z + e.z))
    dmin = 1e9
    for a in acts:
        o, e = a.get_actor_bounds(False)
        dmin = min(dmin, r8lib.dist_path(o.x, o.y) - math.hypot(e.x, e.y))
    print("  nearest piece (bounds) to the path line: %.0f cm" % dmin)


if len(sys.argv) > 1 and sys.argv[1] == "build":
    build()
check()
del build, check
