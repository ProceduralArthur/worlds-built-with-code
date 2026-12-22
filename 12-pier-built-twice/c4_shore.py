"""C4: a fishing shore (folder Pier8/C4_Shore): traps, buoys, floats, fish crates and lids, baskets, anchors, buckets, a
blank sign - by the shed, at the pier foot, on the deck edge behind the rail, along the tide line. Re-run safe.
    py "C:/path/to/c4_shore.py"
Pieces on the sand are tilted to the relief under them (plane through 4 points) and sunk 0.5 cm; the check prints the
height of the four base corners over the sand. Stacked pieces take the rotation of the piece under them."""
import importlib
import os
import math
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r8lib  # noqa: E402

importlib.reload(r8lib)
FOLDER = "Pier8/C4_Shore"
CORNER = (5650.0, 9950.0)
YAW = 189.0


def _run():
    from r8lib import K, P, ground, spawn
    ML = unreal.MathLibrary
    R = unreal.Rotator
    kit = r8lib.kit()
    print("removed own actors from a previous run:", r8lib.clear_folder(FOLDER))
    cy, sy = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))

    def SH(x, y):          # shed-local -> world xy
        return CORNER[0] + cy * x - sy * y, CORNER[1] + sy * x + cy * y

    gs = [ground(*SH(x, y)) for x in range(0, 241, 40) for y in range(0, 301, 50)]
    ZS = min(gs) + 11.0
    n = {}
    rows = []

    def name(kind):
        n[kind] = n.get(kind, 0) + 1
        return f"C4_{kind}_{n[kind]:02d}"

    def base_corners(a):
        mn, mx = a.static_mesh_component.get_local_bounds()
        t = a.get_actor_transform()
        return [ML.transform_location(t, unreal.Vector(x, y, mn.z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y)]

    def sand(kind, piece, xy, yaw, sink=0.5, where=""):
        """on the sand, tilted to the relief"""
        x, y = xy
        s = kit[piece]["size_cm_xyz"]
        hx, hy = s[0] / 2, s[1] / 2
        ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        gx = (ground(x + ca * hx, y + sa * hx) - ground(x - ca * hx, y - sa * hx)) / (2 * hx)
        gy = (ground(x - sa * hy, y + ca * hy) - ground(x + sa * hy, y - ca * hy)) / (2 * hy)
        fx = unreal.Vector(ca, sa, gx)
        fy = unreal.Vector(-sa, ca, gy)
        a = spawn(K(piece), unreal.Vector(x, y, ground(x, y) - sink), ML.make_rot_from_xy(fx, fy), label=name(kind), folder=FOLDER)
        cs = [c.z - ground(c.x, c.y) for c in base_corners(a)]
        rows.append((a, where, "sand", min(cs), max(cs)))
        return a

    def on(kind, piece, lower, dyaw=0.0, dx=0.0, dy=0.0, where=""):
        """on top of `lower`, same tilt"""
        mn, mx = lower.static_mesh_component.get_local_bounds()
        t = lower.get_actor_transform()
        loc = ML.transform_location(t, unreal.Vector(dx, dy, mx.z))
        rot = ML.compose_rotators(R(roll=0, pitch=0, yaw=dyaw), lower.get_actor_rotation())
        a = spawn(K(piece), loc, rot, label=name(kind), folder=FOLDER)
        rows.append((a, where, "on " + lower.get_actor_label(), 0.0, 0.0))
        return a

    def deck(kind, piece, d, lat, yaw, where="deck, behind the rail"):
        a = spawn(K(piece), P(d, lat, 120.0), R(roll=0, pitch=0, yaw=yaw), label=name(kind), folder=FOLDER)
        z0 = r8lib.zrange(a)[0]
        rows.append((a, where, "deck top 120.0", z0 - 120.0, z0 - 120.0))
        return a

    def lying(kind, piece, xy, yaw, base_z, where, rest):
        """a float lying on its side: its length (local Z) horizontal"""
        s = kit[piece]["size_cm_xyz"]
        a = spawn(K(piece), unreal.Vector(xy[0], xy[1], base_z + s[0] / 2), R(roll=0, pitch=90, yaw=yaw), anchor=(0.5, 0.5, 0.5), label=name(kind), folder=FOLDER)
        z0 = r8lib.zrange(a)[0]
        rows.append((a, where, rest, z0 - base_z, z0 - base_z))
        return a

    def pxy(d, lat):
        p = P(d, lat)
        return p.x, p.y

    H = r8lib.HEAD
    # ---- by the shed
    t1 = sand("Trap", "ArmacaoCovo_Gasta", SH(-46, 242), YAW + 90 + 4, where="shed, sea wall")
    on("Trap", "ArmacaoCovo_Gasta", t1, dyaw=180 + 7, dx=2, where="shed, sea wall")
    sand("Buoy", "Boia_Gasta", SH(-88, 292), 40, where="shed, by the traps")
    sand("Basket", "Cesto_Gasta", SH(206, -44), 15, where="shed, right of the door")
    # buoy hanging by its rope loop over a rafter tail of the sea eave (rafter at y = 260; tail underside ZS+140 at x = -30)
    x, y = SH(-30, 260)
    zb = ZS + 172.0 + (-30.0 - 7.0) * math.tan(math.radians(40.0)) - 38.0
    a = spawn(K("Boia_Cracas"), unreal.Vector(x, y, zb), R(roll=0, pitch=0, yaw=200), label=name("BuoyHung"), folder=FOLDER)
    rows.append((a, "shed, sea eave", "HANGS: rope loop over the rafter tail at y = 260 (top of the loop = rafter underside)", r8lib.zrange(a)[1] - (zb + 38.0), 0.0))
    # blank sign nailed flat on the lintel board over the door (backed by that board for 15 cm)
    x, y = SH(120, 0)
    a = spawn(K("Placa_Gasta"), unreal.Vector(x, y, ZS + 211.0), R(roll=0, pitch=0, yaw=YAW), label=name("Sign"), folder=FOLDER)
    rows.append((a, "shed, over the door", "NAILED flat to the lintel board (z ZS+210..226) behind it; its base sits 1 cm over the door frame top", 1.0, 1.0))
    # anchor leaning on the door wall, right of the door: base on the sand 31 cm out, top against the battens
    lean = 12.0
    x, y = SH(203, -27.5)
    xv = unreal.Vector(cy, sy, 0)                                    # anchor width along the wall
    ay = (-sy, cy)                                                   # +Y of the shed (into the shed from the door wall)
    zv = unreal.Vector(ay[0] * math.sin(math.radians(lean)), ay[1] * math.sin(math.radians(lean)), math.cos(math.radians(lean)))
    a = spawn(K("Ancora_Ferrugem"), unreal.Vector(x, y, ground(x, y) + 1.0), ML.make_rot_from_xz(xv, zv), label=name("Anchor"), folder=FOLDER)
    cs = [c.z - ground(c.x, c.y) for c in base_corners(a)]
    mn, mx = a.static_mesh_component.get_local_bounds()
    top = ML.transform_location(a.get_actor_transform(), unreal.Vector(0, mx.y, mx.z))
    rx, ry = top.x - CORNER[0], top.y - CORNER[1]
    rows.append((a, "shed, door wall", "LEANS 12 deg: base on the sand, top edge at local y = %.1f (batten face is y = 0)" % (-rx * sy + ry * cy), min(cs), max(cs)))
    # ---- on the deck, between the rail (lat -106) and the clear strip (lat -45)
    c1 = deck("Crate", "CaixotePeixe_Gasta", 905, -86, H + 3)
    c2 = on("Crate", "CaixotePeixe_Mofo", c1, dyaw=-6, where="deck, behind the rail")
    on("Lid", "TampaCaixote_Gasta", c2, dyaw=9, dx=3, where="deck, behind the rail")
    deck("Crate", "CaixotePeixe_Mofo", 978, -86, H - 5)
    deck("Basket", "Cesto_Gasta", 1022, -82, H + 30)
    deck("Bucket", "Balde_Gasta", 700, -86, 250)
    for d, lat, yw in ((842, -92, H + 20), (850, -80, H + 75), (861, -93, H - 30), (835, -70, H + 110)):
        lying("Float", "Flutuador_Gasta", pxy(d, lat), yw, 120.0, "deck, behind the rail", "deck top 120.0 (lying on its side)")
    deck("Bucket", "Balde_Gasta", 300, -82, 100)
    # ---- pier foot, -lat side: a heap of traps, buoys, floats
    t2 = sand("Trap", "ArmacaoCovo_Gasta", pxy(95, -255), H + 80, where="pier foot, -lat")
    t3 = sand("Trap", "ArmacaoCovo_Gasta", pxy(150, -318), H + 96, where="pier foot, -lat")
    on("Trap", "ArmacaoCovo_Gasta", t2, dyaw=180 - 9, dy=3, where="pier foot, -lat")
    sand("Buoy", "Boia_Gasta", pxy(60, -330), 130, where="pier foot, -lat")
    sand("Buoy", "Boia_Cracas", pxy(98, -372), 300, where="pier foot, -lat")
    for d, lat, yw in ((170, -250, 10), (186, -262, 70), (176, -274, 140), (205, -258, 200)):
        x, y = pxy(d, lat)
        lying("Float", "Flutuador_Gasta", (x, y), yw, ground(x, y) - 0.5, "pier foot, -lat", "sand (lying on its side, sunk 0.5)")
    sand("Lid", "TampaCaixote_Gasta", pxy(40, -205), H + 25, where="pier foot, -lat")
    # anchor lying flat by the beached boat (22 cm thick): on its side
    x, y = pxy(-190, -205)
    a = spawn(K("Ancora_Ferrugem"), unreal.Vector(x, y, ground(x, y) + 11.0 - 1.0), R(roll=90, pitch=0, yaw=H + 60), anchor=(0.5, 0.5, 0.5), label=name("Anchor"), folder=FOLDER)
    z0 = r8lib.zrange(a)[0]
    rows.append((a, "by the beached boat", "sand (lying flat, sunk 1 cm at its centre; 80 cm long on a slope)", z0 - ground(x, y), z0 - ground(x, y)))
    # ---- +lat side: fish crates where the step lands, bucket and buoy at the tide line
    c3 = sand("Crate", "CaixotePeixe_Mofo", pxy(240, 262), H + 12, where="by the step, +lat")
    on("Crate", "CaixotePeixe_Gasta", c3, dyaw=7, where="by the step, +lat")
    c4 = sand("Crate", "CaixotePeixe_Gasta", pxy(305, 250), H + 100, where="by the step, +lat")
    on("Lid", "TampaCaixote_Gasta", c4, dyaw=-12, dx=4, where="by the step, +lat")
    sand("Basket", "Cesto_Gasta", pxy(180, 300), 80, where="by the step, +lat")
    sand("Bucket", "Balde_Gasta", pxy(395, 235), 20, where="tide line, +lat")
    sand("Buoy", "Boia_Cracas", pxy(420, 330), 160, where="tide line, +lat")
    sand("Trap", "ArmacaoCovo_Gasta", pxy(300, 400), H + 20, where="tide line, +lat")
    # ---- check table
    acts = r8lib.in_folder(FOLDER)
    print("pieces:", dict(sorted(n.items())), "actors", len(acts))
    ignore = acts + r8lib.water_actors()
    print("label | where | rests on | base minus support min..max (cm) | distance to the run line (cm, edge) | what a trace down at its centre finds first")
    worst_path, worst_base = 1e9, 0.0
    for a, where, rest, lo, hi in rows:
        o, e = a.get_actor_bounds(False)
        d, lat = r8lib.dl(o.x, o.y)
        rad = math.hypot(e.x, e.y)
        if 0 <= d <= 1190 and abs(lat) < 140 and o.z > 115:
            pd = -45.0 - (lat + min(e.x, e.y))        # on the deck: distance to the clear strip
            note = "deck: %.0f cm outside the clear strip" % pd
            worst_path = min(worst_path, pd + 120.0) if pd < 0 else worst_path
        else:
            pd = r8lib.dist_path(o.x, o.y) - rad
            note = "%.0f" % pd
            worst_path = min(worst_path, pd)
        worst_base = max(worst_base, abs(lo), abs(hi)) if not rest.startswith(("HANGS", "NAILED", "LEANS")) else worst_base
        tr = r8lib.trace_down(o.x, o.y, ignore)
        print("  %-16s | %-22s | %s | %+.1f..%+.1f | %s | %s" % (a.get_actor_label(), where, rest, lo, hi, note, tr[1] if tr else "nothing"))
    print("largest |base - support| among resting pieces: %.1f cm; smallest distance to the run line: %.0f cm" % (worst_base, worst_path))


_run()
del _run
