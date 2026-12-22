"""C1: every kit piece once, in rows on the dry sand, beside Mara and a 1 m cube; measure; later remove.
    py "C:/path/to/c1_kit.py" build | remove
Rows (pier frame): back row d = -1000 (uprights), middle d = -780 (small things), front d = -420 (long pieces lying,
length pointing inland). lat from -720 towards -1850. Folder Pier8/C1_Kit (temporary, not saved)."""
import importlib
import os
import json
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r8lib  # noqa: E402

importlib.reload(r8lib)
FOLDER = "Pier8/C1_Kit"
UPR = ["Estaca_Gasta", "Estaca_Cracas", "Estaca_Quebrada", "Estaca_Musgo", "Estaca_Molhada", "EstacaTorta_Cracas", "Cabeco_Gasta",
       "PosteCorrimao_Gasta", "Esteio_Gasta", "Esteio_Mofo", "MolduraPorta_Gasta", "Porta_Gasta", "MolduraJanela_Gasta", "FolhaJanela_Gasta"]
LONG = ["Travessa_Gasta", "Travessa_Musgo", "Viga_Gasta", "Viga_Musgo", "TabuaLonga_Gasta", "TabuaLonga_Desbotada", "TabuaLonga_Mofo",
        "TabuaLonga_Quebrada", "TabuaLonga_Musgo", "TabuaCurta_Gasta", "Corrimao_Gasta", "Ripa_Gasta", "Caibro_Gasta", "Cumeeira_Gasta", "Degrau_Gasta"]


def build():
    from r8lib import P, ground, spawn
    print("removed", r8lib.clear_folder(FOLDER))
    kit = r8lib.kit()
    small = [k for k in kit if k not in UPR and k not in LONG]
    print("pieces in json", len(kit), "upright", len(UPR), "long", len(LONG), "small", len(small))
    rows = [(UPR, -1000.0, 85.0, 135.0), (small, -780.0, 68.0, 135.0), (LONG, -420.0, 50.0, 225.0)]
    out = []
    ignore = r8lib.water_actors()
    for names, d, step, yaw in rows:
        for i, nm in enumerate(names):
            lat = -720.0 - step * i
            p = P(d, lat)
            g = ground(p.x, p.y)
            a = spawn(kit[nm]["asset"], unreal.Vector(p.x, p.y, g), unreal.Rotator(roll=0, pitch=0, yaw=yaw), label="K1_" + nm, folder=FOLDER)
            mn, mx = a.static_mesh_component.get_local_bounds()
            c = unreal.Vector((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2)
            e = unreal.Vector((mx.x - mn.x) / 2, (mx.y - mn.y) / 2, (mx.z - mn.z) / 2)
            s = a.get_actor_scale3d()
            size = (2 * e.x * s.x, 2 * e.y * s.y, 2 * e.z * s.z)
            z0, z1 = r8lib.zrange(a)
            tr = r8lib.trace_down(p.x, p.y, [a] + ignore)
            sm = a.static_mesh_component.static_mesh
            mats = [m.get_name() for m in a.static_mesh_component.get_materials()]
            out.append({"piece": nm, "json": kit[nm]["size_cm_xyz"], "ordered": kit[nm]["ordered_cm_xyz"], "measured": [round(v, 2) for v in size],
                        "pivot_local_min": [round(c.x - e.x, 2), round(c.y - e.y, 2), round(c.z - e.z, 2)], "base_minus_ground": round(z0 - g, 2),
                        "trace_ground": None if not tr else round(tr[0], 1), "relief": round(g, 1), "mat": mats,
                        "collision": sm.get_editor_property("body_setup") is not None})
            err = max(abs(size[k] - kit[nm]["size_cm_xyz"][k]) / kit[nm]["size_cm_xyz"][k] for k in range(3)) * 100
            print(f"{nm:24s} json {kit[nm]['size_cm_xyz']} measured {out[-1]['measured']} err {err:.2f}% localmin {out[-1]['pivot_local_min']} base-ground {z0 - g:+.2f} trace-relief {(tr[0] - g) if tr else None} {mats}")
    json.dump(out, open(r8lib.ROOT + "/data/c1_measure.json", "w"), indent=1)
    # Mara and a 1 m cube
    p = P(-520, -1560)
    g = ground(p.x, p.y)
    m = r8lib.eas().spawn_actor_from_object(unreal.load_asset("/Game/Characters/MaraV2/SKM_Mara_CabecaV2"), unreal.Vector(p.x, p.y, g), unreal.Rotator(roll=0, pitch=0, yaw=-45))
    m.set_actor_label("K1_Mara")
    m.set_folder_path(FOLDER)
    o, e = m.get_actor_bounds(False)
    print("Mara bounds height", round(2 * e.z, 1))
    p = P(-520, -1680)
    c = r8lib.eas().spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), unreal.Vector(p.x, p.y, ground(p.x, p.y) + 50), unreal.Rotator(roll=0, pitch=0, yaw=45))
    c.set_actor_label("K1_Cube1m")
    c.set_folder_path(FOLDER)
    p2 = P(-930, -720 - 85 * 11.5)  # Mara copy by the door for scale
    m2 = r8lib.eas().spawn_actor_from_object(unreal.load_asset("/Game/Characters/MaraV2/SKM_Mara_CabecaV2"), unreal.Vector(p2.x, p2.y, ground(p2.x, p2.y)), unreal.Rotator(roll=0, pitch=0, yaw=-45))
    m2.set_actor_label("K1_Mara2")
    m2.set_folder_path(FOLDER)
    # cameras
    cams = {}

    def cam(name, d, lat, h, pitch, yaw, fov):
        q = P(d, lat)
        cams[name] = f"{name} {q.x:.1f} {q.y:.1f} {ground(q.x, q.y) + h if h < 1000 else h:.1f} {pitch} {yaw} {fov}"
    cam("C1_L", -50, -950, 210, -13, -135, 62)
    cam("C1_M", -50, -1300, 210, -13, -135, 62)
    cam("C1_R", -50, -1650, 210, -13, -135, 62)
    cam("C1_TOP", -700, -1280, 1750, -89.9, -135, 62)
    cam("C1_BACK_L", -1420, -950, 200, -10, 45, 62)
    cam("C1_BACK_R", -1420, -1500, 200, -10, 45, 62)
    cam("C1_LONG", -330, -900, 130, -28, -150, 55)
    cam("C1_LONG2", -330, -1250, 130, -28, -150, 55)
    cam("C1_SMALL_L", -560, -900, 150, -24, -135, 55)
    cam("C1_SMALL_M", -560, -1250, 150, -24, -135, 55)
    cam("C1_SMALL_R", -560, -1620, 150, -24, -135, 55)
    cam("C1_DOOR", -720, -1650, 150, -3, -135, 55)
    cam("C1_PILES", -720, -900, 150, -3, -135, 55)
    path = r8lib.ROOT + "/extra_cams.txt"
    lines = [ln.rstrip("\n") for ln in open(path) if ln.strip() and not ln.startswith("C1_")]
    open(path, "w").write("\n".join(lines + list(cams.values())) + "\n")
    print("cams", ",".join(cams))
    print("actors in folder", len(r8lib.in_folder(FOLDER)))


def remove():
    print("removed", r8lib.clear_folder(FOLDER), "left in level", len(r8lib.eas().get_all_level_actors()))


if len(sys.argv) > 1 and sys.argv[1] == "build":
    build()
elif len(sys.argv) > 1 and sys.argv[1] == "remove":
    remove()
del build, remove
