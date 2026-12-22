"""C2: rebuild the structure of the pier from the round-8 kit (folder Pier8/C2_Pier).
    py "C:/path/to/c2_pier.py" build     removes the round-7 structure (recorded first), rebuilds, checks
    py "C:/path/to/c2_pier.py" check
Layers (z cm, sea level 0): boards 117-120 | stringers (Viga) 99-117 | split caps (2 Travessa per bent) 87-99 |
pile tops 99 (the stringers sit on the piles and on the caps bolted to both faces of each pile pair).
Bents at d = 300, 450, 600, 750, 900, 1050, 1150; a single sill (Travessa) on the sand at d = 150."""
import importlib
import os
import math
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r8lib  # noqa: E402

importlib.reload(r8lib)
FOLDER = "Pier8/C2_Pier"
OLD = "Pier/S2_Pier"
OUT_PREFIX = ("P2_Stringer_", "P2_Cap_", "P2_Post_", "P2_Pile_", "P2_Brace_", "P2_Board", "P2_MoorEndL_", "P2_MoorEndR_", "P2_MoorMid_")
DECK_TOP = 120.0
Z_STR = 99.0
BENTS = [300, 450, 600, 750, 900, 1050, 1150]
LAT_A, LAT_B = -100.0, 96.0           # pile lines
STR_LATS = (-108.0, -2.0, 104.0)      # stringer lines
EDGE_NEG = -116.0                     # -lat ends of the boards
RAIL_LAT = -110.0
BOLL_D, BOLL_LAT = 880.0, 121.0
STEP_D0, STEP_D1 = 190.0, 280.0
PILES_A = ["Estaca_Musgo", "Estaca_Quebrada", "Estaca_Gasta", "Estaca_Molhada", "Estaca_Gasta", "Estaca_Quebrada", "Estaca_Gasta"]
PILES_B = ["Estaca_Gasta", "Estaca_Musgo", "Estaca_Molhada", "Estaca_Quebrada", "Estaca_Gasta", "Estaca_Gasta", "Estaca_Quebrada"]
FAT = {"Estaca_Musgo": 0.8, "Estaca_Molhada": 0.8}


def lat_range(a):
    """(d0, d1, lat0, lat1, z0, z1) of an actor from its component's local box corners"""
    mn, mx = a.static_mesh_component.get_local_bounds()
    t = a.get_actor_transform()
    ds, ls, zs = [], [], []
    for x in (mn.x, mx.x):
        for y in (mn.y, mx.y):
            for z in (mn.z, mx.z):
                w = unreal.MathLibrary.transform_location(t, unreal.Vector(x, y, z))
                d, lat = r8lib.dl(w.x, w.y)
                ds.append(d)
                ls.append(lat)
                zs.append(w.z)
    return min(ds), max(ds), min(ls), max(ls), min(zs), max(zs)


def build():
    from r8lib import K, P, gdl, spawn
    ML = unreal.MathLibrary
    R = unreal.Rotator
    rnd = random.Random(812)
    kit = r8lib.kit()
    print("removed own Pier8 actors from a previous run:", r8lib.clear_folder(FOLDER))
    old = r8lib.in_folder(OLD)
    out = [a for a in old if a.get_actor_label().startswith(OUT_PREFIX)]
    stay = [a for a in old if a not in out]
    if out:
        print("round-7 structure recorded in data/removed_r8.json:", len(out), "-> file now holds", r8lib.record_removed(out, "C2"))
        for a in out:
            r8lib.eas().destroy_actor(a)
    print("round-7 actors that stay in", OLD, ":", sorted(a.get_actor_label() for a in stay))
    n = {}

    def add(kind, name, target, rot, **k):
        n[kind] = n.get(kind, 0) + 1
        return spawn(K(name), target, rot, label=f"C2_{kind}_{n[kind]:02d}", folder=FOLDER, **k)

    # ---- stringers: 3 lines x 4 Viga (300 cm), d = -5 .. 1195
    for li, lat in enumerate(STR_LATS):
        for si, dc in enumerate((145, 445, 745, 1045)):
            var = "Viga_Musgo" if (si == 0 and li != 1) else "Viga_Gasta"
            add("Stringer", var, P(dc, lat, Z_STR), R(roll=0, pitch=0, yaw=r8lib.HEAD + (180 if (si + li) % 2 else 0)), anchor=(0.5, 0.5, 0.0))
    # ---- piles and split caps
    for bi, d in enumerate(BENTS):
        rmin = 1e9
        for lat, var in ((LAT_A, PILES_A[bi]), (LAT_B, PILES_B[bi])):
            bed = gdl(d, lat)
            sxy = FAT.get(var, 1.0)
            need = (Z_STR - (bed - 45.0)) / 250.0
            sz = min(1.3 * sxy, max(1.0, need))
            sz = round(sz + 0.004, 2) if sz < 1.3 * sxy else sz
            sz = min(sz, 1.3 * sxy)
            add("Pile", var, P(d, lat, Z_STR - 250.0 * sz), R(roll=0, pitch=0, yaw=rnd.uniform(0, 360)), scale=(sxy, sxy, sz))
            s = kit[var]["size_cm_xyz"]
            rmin = min(rmin, 0.5 * min(s[0], s[1]) * sxy)
        for sgn in (-1, 1):
            var = "Travessa_Musgo" if d <= 450 else "Travessa_Gasta"
            flip = 180 if (bi + (sgn > 0)) % 2 else 0
            add("Cap", var, P(d + sgn * (rmin - 2.0 + 5.0), -2.0, Z_STR), R(roll=0, pitch=0, yaw=r8lib.HEAD + 90 + flip), scale=(1.25, 1, 1), anchor=(0.5, 0.5, 1.0))
    add("Sill", "Travessa_Musgo", P(150, -2.0, Z_STR), R(roll=0, pitch=0, yaw=r8lib.HEAD + 90), scale=(1.25, 1, 1), anchor=(0.5, 0.5, 1.0))
    # ---- deck boards across (TabuaLonga 200 x 16 x 3), length scaled 1.12-1.27 (rule 4), uneven +lat ends
    pos, i = 8.0, 0
    seq = []
    gaps = []
    patch_at = {19, 52}
    broken_at = 58
    NB = 69                                   # 69 x 16 cm + 68 gaps = 8 .. 1185 cm
    raw = [rnd.uniform(0.5, 1.5) for _ in range(NB - 1)]
    kg = (1185.0 - 8.0 - NB * 16.0) / sum(raw)
    allgaps = [g * kg for g in raw] + [0.0]
    while i < NB:
        i += 1
        dc = pos + 8.0
        gap = allgaps[i - 1]
        yawj = rnd.uniform(-0.6, 0.6)
        flip = 180 if rnd.random() < 0.5 else 0
        if i in patch_at:     # two 1 m boards butt-joined over the middle stringer
            add("BoardShort", "TabuaCurta_Gasta", P(dc, (EDGE_NEG - 1.0) / 2, DECK_TOP), R(roll=0, pitch=0, yaw=r8lib.HEAD + 90 + yawj), scale=(1.15, 1, 1), anchor=(0.5, 0.5, 1.0))
            add("BoardShort", "TabuaCurta_Gasta", P(dc, (-1.0 + 114.0) / 2, DECK_TOP), R(roll=0, pitch=0, yaw=r8lib.HEAD + 270 + yawj), scale=(1.15, 1, 1), anchor=(0.5, 0.5, 1.0))
            seq.append("TabuaCurta_Gasta")
        elif i == broken_at:  # broken board: intact end at the -lat edge, snapped end 30 cm short of the +lat edge
            add("BoardBroken", "TabuaLonga_Quebrada", P(dc, EDGE_NEG + 100.0, DECK_TOP), R(roll=0, pitch=0, yaw=r8lib.HEAD + 90), anchor=(0.5, 0.5, 1.0))
            seq.append("TabuaLonga_Quebrada")
        else:
            while True:
                r = rnd.random()
                var = "TabuaLonga_Gasta" if r < 0.40 else "TabuaLonga_Desbotada" if r < 0.76 else "TabuaLonga_Mofo" if r < 0.93 else "TabuaLonga_Musgo"
                if var == "TabuaLonga_Musgo" and (dc > 420 or (seq and seq[-1] == var)):
                    continue
                if var == "TabuaLonga_Mofo" and seq and seq[-1] == var:
                    continue
                if len(seq) >= 2 and seq[-1] == var and seq[-2] == var:
                    continue
                break
            e0 = EDGE_NEG + rnd.uniform(-3, 1.5)
            if abs(dc - BOLL_D) < 36:
                e1 = rnd.uniform(135, 138)                      # carries the bollard
            elif STEP_D0 - 12 < dc < STEP_D1 + 12:
                e1 = rnd.uniform(111, 113)                      # straight edge where the step is
            else:
                e1 = e0 + 200.0 * rnd.uniform(1.12, 1.20)
            sx = (e1 - e0) / 200.0
            add("Board", var, P(dc, (e0 + e1) / 2, DECK_TOP), R(roll=0, pitch=0, yaw=r8lib.HEAD + 90 + flip + yawj), scale=(sx, 1, 1), anchor=(0.5, 0.5, 1.0))
            seq.append(var)
        gaps.append(gap)
        pos += 16.0 + gap
    print("deck: %d slots, last board ends at d = %.1f; gaps min/mean/max %.2f / %.2f / %.2f cm" % (len(seq), pos - gaps[-1], min(gaps[:-1]), sum(gaps[:-1]) / (len(gaps) - 1), max(gaps[:-1])))
    triples = [k for k in range(2, len(seq)) if seq[k] == seq[k - 1] == seq[k - 2]]
    print("slots with the same variant three times in a row:", triples, "| variants:", {v: seq.count(v) for v in sorted(set(seq))})
    # ---- round-7 props that reach into the clear strip (lat > -45) are moved (rule 2: old and new transform logged)
    for lab, d_t, lat_t, yaw_t in (("P2_Crate_01", 500.0, -75.0, None), ("P2_Crate_02", 506.0, -77.5, r8lib.HEAD + 6.0),
                                   ("P2_BarrelSmall_01", 520.0, -73.0, None), ("P2_RopeCoil_01", 775.0, -76.5, None)):
        a = [x for x in stay if x.get_actor_label() == lab][0]
        l0, r0 = a.get_actor_location(), a.get_actor_rotation()
        if yaw_t is not None:
            a.set_actor_rotation(R(roll=r0.roll, pitch=r0.pitch, yaw=yaw_t), False)
        o, e = a.get_actor_bounds(False)
        t = P(d_t, lat_t)
        a.set_actor_location(unreal.Vector(l0.x + t.x - o.x, l0.y + t.y - o.y, l0.z), False, False)
        l1, r1 = a.get_actor_location(), a.get_actor_rotation()
        if abs(l1.x - l0.x) + abs(l1.y - l0.y) + abs(r1.yaw - r0.yaw) > 0.01:
            print("MOVED %s: loc (%.1f, %.1f, %.1f) yaw %.1f -> loc (%.1f, %.1f, %.1f) yaw %.1f" % (lab, l0.x, l0.y, l0.z, r0.yaw, l1.x, l1.y, l1.z, r1.yaw))
    # ---- handrail on the -lat side: 6 posts on the deck edge, 5 poles on their tops
    post_d = [150, 350, 550, 750, 950, 1150]
    for k, d in enumerate(post_d):
        add("RailPost", "PosteCorrimao_Gasta", P(d, RAIL_LAT, DECK_TOP), R(roll=0, pitch=0, yaw=r8lib.HEAD + 90 * k))
    for k in range(5):
        if k % 2 == 0:
            add("Rail", "Corrimao_Gasta", P(post_d[k], RAIL_LAT, DECK_TOP + 110.0), R(roll=0, pitch=0, yaw=r8lib.HEAD))
        else:
            add("Rail", "Corrimao_Gasta", P(post_d[k + 1], RAIL_LAT, DECK_TOP + 110.0), R(roll=0, pitch=0, yaw=r8lib.HEAD + 180))
    # ---- bollard on the +lat edge
    add("Bollard", "Cabeco_Gasta", P(BOLL_D, BOLL_LAT, DECK_TOP), R(roll=0, pitch=0, yaw=20))
    # ---- step down to the sand on the +lat side: 2 treads, each on two driven stakes (PosteCorrimao)
    g_out = gdl((STEP_D0 + STEP_D1) / 2, 170.0)
    riser = (DECK_TOP - g_out) / 3.0
    print("step: sand at the outer edge %.1f cm = %.1f below the deck top -> 2 treads, riser %.1f cm" % (g_out, DECK_TOP - g_out, riser))
    for k in (1, 2):
        top = DECK_TOP - riser * k
        latc = 114.0 + 25.0 * (k - 1) + 12.5
        add("Tread", "Degrau_Gasta", P((STEP_D0 + STEP_D1) / 2, latc, top), R(roll=0, pitch=0, yaw=r8lib.HEAD + (180 if k == 2 else 0)), anchor=(0.5, 0.5, 1.0))
        for d in (STEP_D0 + 9, STEP_D1 - 9):
            add("Stake", "PosteCorrimao_Gasta", P(d, latc, top - 4.0 - 110.0), R(roll=0, pitch=0, yaw=r8lib.HEAD + 90 * k))
    # ---- free-standing piles with the barnacle line at the water: lantern pile (-lat), mooring pile (+lat)
    boat = [a for a in stay if a.get_actor_label().startswith("P2_RowboatMoored")][0]
    bo, be = boat.get_actor_bounds(False)

    def find_d(lat, bottom, d_start, clear_boat):
        d = d_start
        while d > 400:
            near_bent = any(abs(d - b) < 32 for b in BENTS)
            p = P(d, lat)
            in_boat = clear_boat and abs(p.x - bo.x) < be.x + 30 and abs(p.y - bo.y) < be.y + 30
            if not near_bent and not in_boat and gdl(d, lat) - bottom >= 45.0:
                return d
            d -= 5
        return d
    # lantern pile: Estaca_Cracas 1 / 1 / 1.3 -> barnacle band (85 cm x 1.3 = 110 cm) ends at z = 0
    dL = find_d(-142.0, -110.5, 860.0, False)
    lp = add("LanternPile", "Estaca_Cracas", P(dL, -142.0, -110.5), R(roll=0, pitch=0, yaw=rnd.uniform(0, 360)), scale=(1, 1, 1.3))
    # mooring pile: EstacaTorta_Cracas unscaled, band (90 cm) ends at z = 0
    dM = find_d(152.0, -90.0, 700.0, True)
    add("MoorPile", "EstacaTorta_Cracas", P(dM, 152.0, -90.0), R(roll=0, pitch=0, yaw=rnd.uniform(0, 360)))
    # ---- lantern and its light move together onto the lantern pile
    lant = [a for a in stay if a.get_actor_label().startswith("P2_Lantern")][0]
    lights = [a for a in r8lib.eas().get_all_level_actors() if a.get_actor_label() == "P5_LanternLight"]
    o, e = lant.get_actor_bounds(False)
    top = P(dL, -142.0, r8lib.zrange(lp)[1])
    delta = unreal.Vector(top.x - o.x, top.y - o.y, top.z - (o.z - e.z))
    for a in [lant] + lights:
        l0 = a.get_actor_location()
        a.set_actor_location(unreal.Vector(l0.x + delta.x, l0.y + delta.y, l0.z + delta.z), False, False)
        l1 = a.get_actor_location()
        print("MOVED %s: (%.1f, %.1f, %.1f) -> (%.1f, %.1f, %.1f)  [d %.0f lat %.0f -> d %.0f lat %.0f]" % (
            (a.get_actor_label(), l0.x, l0.y, l0.z, l1.x, l1.y, l1.z) + r8lib.dl(l0.x, l0.y) + r8lib.dl(l1.x, l1.y)))
    # ---- rope from the moored boat to the bollard: no rope line in the kit -> thin engine cylinders with the rope coil's material
    coil = [a for a in stay if a.get_actor_label().startswith("P2_RopeCoil")][0]
    rope_mat = coil.static_mesh_component.get_material(0)
    cyl = unreal.load_asset("/Engine/BasicShapes/Cylinder")
    bmn, bmx = boat.static_mesh_component.get_local_bounds()
    bt = boat.get_actor_transform()
    along_x = (bmx.x - bmn.x) >= (bmx.y - bmn.y)
    print("rowboat local box", [round(v, 1) for v in (bmn.x, bmn.y, bmn.z, bmx.x, bmx.y, bmx.z)], "scale", boat.get_actor_scale3d())
    best = None
    for sgn in (1, -1):                      # the boat end nearer to the bollard
        for frac in (0.47, 0.44, 0.40, 0.36):
            cx, cy = (bmn.x + bmx.x) / 2, (bmn.y + bmx.y) / 2
            if along_x:
                lpnt = unreal.Vector(cx + sgn * frac * (bmx.x - bmn.x), cy, 0)
            else:
                lpnt = unreal.Vector(cx, cy + sgn * frac * (bmx.y - bmn.y), 0)
            wq = ML.transform_location(bt, lpnt)
            q = (wq.x, wq.y)
            tr = r8lib.trace(unreal.Vector(q[0], q[1], 400), unreal.Vector(q[0], q[1], -100), r8lib.water_actors())
            if tr and tr[1].startswith("P2_RowboatMoored"):
                bp = P(BOLL_D, BOLL_LAT)
                dist = math.hypot(q[0] - bp.x, q[1] - bp.y)
                if best is None or dist < best[0]:
                    best = (dist, tr[0])
                break
    A = P(BOLL_D, BOLL_LAT + 12.3, DECK_TOP + 31.0)
    B = best[1]
    pts = []
    N = 12
    L = math.sqrt((B.x - A.x) ** 2 + (B.y - A.y) ** 2 + (B.z - A.z) ** 2)
    for k in range(N + 1):
        t = k / N
        pts.append(unreal.Vector(A.x + (B.x - A.x) * t, A.y + (B.y - A.y) * t, A.z + (B.z - A.z) * t - 0.10 * L * 4 * t * (1 - t)))
    ring = []
    c = P(BOLL_D, BOLL_LAT, DECK_TOP + 31.0)
    for k in range(11):
        ang = math.radians(36 * k)
        ring.append(unreal.Vector(c.x + 12.6 * math.cos(ang), c.y + 12.6 * math.sin(ang), c.z + (1.2 if k % 2 else -0.6)))

    def seg(p0, p1, kind):
        v = unreal.Vector(p1.x - p0.x, p1.y - p0.y, p1.z - p0.z)
        ln = math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2)
        mid = unreal.Vector((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, (p0.z + p1.z) / 2)
        a = r8lib.eas().spawn_actor_from_object(cyl, mid, ML.make_rot_from_z(v))
        a.set_actor_scale3d(unreal.Vector(0.025, 0.025, (ln + 1.0) / 100.0))
        a.static_mesh_component.set_material(0, rope_mat)
        a.static_mesh_component.set_editor_property("receives_decals", False)
        n[kind] = n.get(kind, 0) + 1
        a.set_actor_label(f"C2_{kind}_{n[kind]:02d}")
        a.set_folder_path(FOLDER)
    for p0, p1 in zip(pts, pts[1:]):
        seg(p0, p1, "Rope")
    for p0, p1 in zip(ring, ring[1:]):
        seg(p0, p1, "RopeRing")
    print("rope: bollard (%.0f, %.0f, %.0f) -> boat (%.0f, %.0f, %.0f), straight %.0f cm, sag %.0f cm, material %s" % (A.x, A.y, A.z, B.x, B.y, B.z, L, 0.10 * L, rope_mat.get_name() if rope_mat else None))
    print("pieces:", dict(sorted(n.items())), "| actors in", FOLDER, len(r8lib.in_folder(FOLDER)), "| left in", OLD, len(r8lib.in_folder(OLD)))


def check():
    from r8lib import gdl, zrange
    acts = r8lib.in_folder(FOLDER)
    by = {}
    for a in acts:
        by.setdefault(a.get_actor_label().split("_")[1], []).append(a)
    print("actors", len(acts), {k: len(v) for k, v in sorted(by.items())})
    scaled = {}
    for a in acts:
        s = a.get_actor_scale3d()
        if a.get_actor_label().startswith(("C2_Rope",)):
            continue
        if abs(s.x - 1) > 1e-3 or abs(s.y - 1) > 1e-3 or abs(s.z - 1) > 1e-3:
            k = a.get_actor_label().split("_")[1]
            v = scaled.setdefault(k, [9, 0, 0, 0])
            v[0] = min(v[0], s.x, s.y, s.z)
            v[1] = max(v[1], s.x, s.y, s.z)
            v[2] = max(v[2], max(s.x, s.y, s.z) / min(s.x, s.y, s.z))
            v[3] += 1
    print("scaled pieces (min factor, max factor, max ratio, count):", {k: [round(x, 3) for x in v] for k, v in scaled.items()})
    boards = by.get("Board", []) + by.get("BoardShort", []) + by.get("BoardBroken", [])
    tops = [zrange(a)[1] for a in boards]
    bots = [zrange(a)[0] for a in boards]
    st = [zrange(a) for a in by["Stringer"]]
    cp = [zrange(a) for a in by["Cap"] + by["Sill"]]
    pl = [zrange(a) for a in by["Pile"]]
    print("deck top min/max %.2f / %.2f | board bottoms %.2f..%.2f | stringers %.2f..%.2f | caps %.2f..%.2f | pile tops %.2f..%.2f" % (
        min(tops), max(tops), min(bots), max(bots), min(s[0] for s in st), max(s[1] for s in st), min(c[0] for c in cp), max(c[1] for c in cp), min(p[1] for p in pl), max(p[1] for p in pl)))
    rr = [lat_range(a) for a in boards]
    print("deck: d %.1f .. %.1f | -lat ends %.1f .. %.1f | +lat ends %.1f .. %.1f | lengths %.0f .. %.0f" % (
        min(r[0] for r in rr), max(r[1] for r in rr), min(r[2] for r in rr), max(r[2] for r in rr if r[3] - r[2] > 150), min(r[3] for r in rr if r[3] - r[2] > 150), max(r[3] for r in rr),
        min(r[3] - r[2] for r in rr), max(r[3] - r[2] for r in rr)))
    sr = [lat_range(a) for a in by["Stringer"]]
    print("stringers: d %.1f .. %.1f" % (min(r[0] for r in sr), max(r[1] for r in sr)))
    ignore = list(acts) + r8lib.in_folder(OLD) + r8lib.water_actors()
    print("piles: label, variant, scale, d, lat, top, bottom, relief, trace, embedded cm")
    worst = 1e9
    for kind in ("Pile", "LanternPile", "MoorPile", "Stake"):
        for a in sorted(by.get(kind, []), key=lambda a: a.get_actor_label()):
            l = a.get_actor_location()
            d, lat = r8lib.dl(l.x, l.y)
            z0, z1 = zrange(a)
            g = gdl(d, lat)
            tr = r8lib.trace_down(l.x, l.y, ignore)
            s = a.get_actor_scale3d()
            emb = (tr[0] if tr else g) - z0
            worst = min(worst, emb)
            print(f"  {a.get_actor_label():18s} {a.static_mesh_component.static_mesh.get_name()[7:]:20s} ({s.x:.2f} {s.y:.2f} {s.z:.2f}) d {d:6.0f} lat {lat:5.0f} top {z1:6.1f} bottom {z0:7.1f} relief {g:7.1f} trace {tr[0] if tr else float('nan'):7.1f} ({tr[1] if tr else ''}) embedded {emb:6.1f}")
    print("least embedded: %.1f cm" % worst)
    for a in by.get("Sill", []):
        r = lat_range(a)
        print("sill: z %.1f..%.1f, sand under it at lat -100/0/+100: %s" % (r[4], r[5], [round(gdl(150, x), 1) for x in (-100, 0, 100)]))
    for a in by.get("Tread", []):
        r = lat_range(a)
        dc, lc = (r[0] + r[1]) / 2, (r[2] + r[3]) / 2
        print("tread %s: d %.0f..%.0f lat %.0f..%.0f top %.1f bottom %.1f | sand under it %.1f | path line %.0f cm away" % (
            a.get_actor_label(), r[0], r[1], r[2], r[3], r[5], r[4], gdl(dc, lc), r8lib.dist_path(*[getattr(r8lib.P(dc, lc), k) for k in ("x", "y")])))
    for a in by.get("RailPost", []) + by.get("Rail", []) + by.get("Bollard", []):
        r = lat_range(a)
        print("  %-16s d %.0f..%.0f lat %.1f..%.1f z %.1f..%.1f" % ((a.get_actor_label(),) + r))
    # clear strip: anything above the deck between lat -45 and +105, d 0..1190
    bad = []
    everything = [a for a in acts + r8lib.in_folder(OLD) if isinstance(a, unreal.StaticMeshActor)]
    for a in everything:
        r = lat_range(a)
        if a.get_actor_label().startswith(("P2_Barrel", "P2_RopeCoil", "P2_Bucket", "C2_Bollard")):   # round: centre +- the smaller local half size
            mn, mx = a.static_mesh_component.get_local_bounds()
            s = a.get_actor_scale3d()
            rad = 0.5 * min((mx.x - mn.x) * s.x, (mx.y - mn.y) * s.y)
            o, e = a.get_actor_bounds(False)
            dd, ll = r8lib.dl(o.x, o.y)
            r = (dd - rad, dd + rad, ll - rad, ll + rad, r[4], r[5])
            print("  round %-20s d %.0f lat %.1f radius %.1f -> lat %.1f..%.1f" % (a.get_actor_label(), dd, ll, rad, r[2], r[3]))
        if r[5] > DECK_TOP + 0.6 and r[3] > -45.0 and r[2] < 105.0 and r[1] > 0 and r[0] < 1190 and a not in boards:
            bad.append((a.get_actor_label(), [round(x, 1) for x in r]))
    print("in the clear strip (lat -45..+105, above 120.6):", bad or "nothing")
    for a in sorted(r8lib.in_folder(OLD), key=lambda a: a.get_actor_label()):
        r = lat_range(a)
        print("  stays %-22s d %.0f..%.0f lat %.0f..%.0f z %.1f..%.1f" % ((a.get_actor_label(),) + r))
    for a in r8lib.eas().get_all_level_actors():
        if a.get_actor_label() == "P5_LanternLight":
            l = a.get_actor_location()
            print("  light P5_LanternLight at (%.1f, %.1f, %.1f) = d %.0f lat %.0f" % ((l.x, l.y, l.z) + r8lib.dl(l.x, l.y)))


if len(sys.argv) > 1 and sys.argv[1] == "build":
    build()
check()
del build, check, lat_range
