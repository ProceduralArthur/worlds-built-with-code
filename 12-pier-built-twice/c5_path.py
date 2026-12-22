"""C5: the path with uneven edges, nearer to the sand colour, reaching the first board. Re-run safe.
    py "C:/path/to/c5_path.py" [opacity_max] [borda]
- two NEW material instances of the existing decal master M_Chao_Decal (the master is not edited):
  /Game/Island/Path/MI_Decal_Caminho_R8_A / _B = the smooth-earth colour/normal/roughness of MI_Decal_Caminho_A, the
  blotchy Opacity mask of the damp-sand decals (MI_Decal_Umidade_A1 / _B), lower OpacidadeMax, wider BordaSuave;
- OUT (recorded in data/removed_r8.json): P4_DecalPath_31, the straw (Caminho_B) rectangle that was the square end;
- the 30 other round-7 path decals are MOVED, RESIZED and given the new instances (not destroyed); new decals
  (Pier8/C5_Path) fill in: small blobs every 60-85 cm along data/trilha_final.json, any yaw, up to 16 cm off the line."""
import importlib
import os
import math
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r8lib  # noqa: E402

importlib.reload(r8lib)
FOLDER = "Pier8/C5_Path"
OLD = "Pier/S4_Path"
DIR = "/Game/Island/Path"


def _run(op_max, borda):
    from r8lib import ground
    MEL = unreal.MaterialEditingLibrary
    rnd = random.Random(851)
    master = unreal.load_asset("/Game/KitChao/Materiais/M_Chao_Decal")
    src = unreal.load_asset("/Game/KitChao/S05_TERRA_CAMINHO/MI_Decal_Caminho_A")
    tex = {str(p.parameter_info.name): p.parameter_value for p in src.get_editor_property("texture_parameter_values")}
    mis = []
    for suf, mask_src in (("A", "/Game/KitChao/D02_UMIDADE_LAMA/MI_Decal_Umidade_A1"), ("B", "/Game/KitChao/D02_UMIDADE_LAMA/MI_Decal_Umidade_B")):
        ms = unreal.load_asset(mask_src)
        mt = {str(p.parameter_info.name): p.parameter_value for p in ms.get_editor_property("texture_parameter_values")}
        msc = {str(p.parameter_info.name): round(p.parameter_value, 3) for p in ms.get_editor_property("scalar_parameter_values")}
        path = f"{DIR}/MI_Decal_Caminho_R8_{suf}"
        mi = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
        if mi is None:
            mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"MI_Decal_Caminho_R8_{suf}", DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, master)
            print("created", path)
        for k in ("BaseColor", "Normal", "Roughness"):
            MEL.set_material_instance_texture_parameter_value(mi, k, tex[k])
        if mt.get("Opacity"):
            MEL.set_material_instance_texture_parameter_value(mi, "Opacity", mt["Opacity"])
        MEL.set_material_instance_scalar_parameter_value(mi, "OpacidadeMax", 0.9)
        MEL.set_material_instance_scalar_parameter_value(mi, "BordaSuave", 0.3)
        MEL.update_material_instance(mi)
        print(path, "<- colour of MI_Decal_Caminho_A, mask", mt.get("Opacity").get_name() if mt.get("Opacity") else None, "(source scalars %s)" % msc, "OpacidadeMax 0.9 BordaSuave 0.3")
        mis.append(mi)
    path = f"{DIR}/MI_Decal_Caminho_R8_C"       # the core: no mask (the master's own), wide soft edge, half opacity
    core = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if core is None:
        core = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_Decal_Caminho_R8_C", DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(core, master)
        print("created", path)
    for k in ("BaseColor", "Normal", "Roughness"):
        MEL.set_material_instance_texture_parameter_value(core, k, tex[k])
    MEL.set_material_instance_scalar_parameter_value(core, "OpacidadeMax", op_max)
    MEL.set_material_instance_scalar_parameter_value(core, "BordaSuave", borda)
    MEL.update_material_instance(core)
    print(path, "<- colour of MI_Decal_Caminho_A, no mask, OpacidadeMax", op_max, "BordaSuave", borda)
    print("removed own Pier8 decals from a previous run:", r8lib.clear_folder(FOLDER))
    old = sorted([a for a in r8lib.in_folder(OLD) if a.get_actor_label().startswith("P4_DecalPath")], key=lambda a: a.get_actor_label())
    out = [a for a in old if a.get_actor_label() == "P4_DecalPath_31"]
    old = [a for a in old if a not in out]
    if out:
        print("OUT P4_DecalPath_31 (recorded):", r8lib.record_removed(out, "C5"))
        r8lib.eas().destroy_actor(out[0])
    pts = r8lib.path_pts()
    total = (len(pts) - 1) * 50.0

    def at(s):
        i = max(0, min(len(pts) - 2, int(s / 50)))
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        t = s / 50 - i
        return ax + (bx - ax) * t, ay + (by - ay) * t, math.degrees(math.atan2(by - ay, bx - ax))
    slots = []
    s = 40.0
    while s < total - 60:
        slots.append(s)
        s += rnd.uniform(50, 72)
    slots += [total - 45.0, total - 5.0]          # the last two reach the first board (d = 8 cm)
    n_new = 0
    wid = []
    ncore = len(slots)
    jobs = [(s, "core") for s in slots]
    for k, s in enumerate(slots[:-3]):            # masked blotches riding on the edges, on about two slots in three
        if rnd.random() < 0.66:
            jobs.append((s + rnd.uniform(-20, 20), "edge"))
    for i, (s, kind) in enumerate(jobs):
        x, y, h = at(s)
        nx, ny = -math.sin(math.radians(h)), math.cos(math.radians(h))
        last = kind == "core" and i >= ncore - 2
        if kind == "core":
            off = 0.0 if last else rnd.uniform(-12, 12)
            hw, hl = rnd.uniform(74, 90), rnd.uniform(76, 104)
        else:
            off = rnd.choice([-1, 1]) * rnd.uniform(34, 58)
            hw, hl = rnd.uniform(55, 80), rnd.uniform(60, 95)
        yaw = (h + rnd.uniform(-25, 25)) if last else rnd.uniform(0, 360)
        px, py = x + nx * off, y + ny * off
        if i < len(old):
            a = old[i]
            a.set_actor_location(unreal.Vector(px, py, ground(px, py)), False, False)
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=-90, yaw=yaw), False)
            a.set_actor_scale3d(unreal.Vector(1, 1, 1))
        else:
            a = r8lib.eas().spawn_actor_from_class(unreal.DecalActor, unreal.Vector(px, py, ground(px, py)), unreal.Rotator(roll=0, pitch=-90, yaw=yaw))
            n_new += 1
            a.set_actor_label(f"C5_DecalPath_{n_new:02d}")
            a.set_folder_path(FOLDER)
        c = a.get_component_by_class(unreal.DecalComponent)
        c.set_decal_material(core if kind == "core" else mis[i % 2])
        c.set_editor_property("decal_size", unreal.Vector(60.0, hw, hl))
        c.set_editor_property("sort_order", 0 if kind == "core" else 1)
        wid.append((2 * hw, 2 * hl))
    print("decals: %d core + %d edge blotches (30 round-7 ones moved/resized/re-skinned + %d new); boxes %.0f-%.0f x %.0f-%.0f cm; last centre at d = %.0f cm" % (
        ncore, len(jobs) - ncore, n_new, min(w[0] for w in wid), max(w[0] for w in wid), min(w[1] for w in wid), max(w[1] for w in wid), r8lib.dl(*at(slots[-1])[:2])[0]))
    left = [a.get_actor_label() for a in r8lib.in_folder(OLD) if isinstance(a, unreal.DecalActor)]
    print("round-7 decals still in", OLD, ":", len(left), "| straw (Caminho_B) left on the path:", sum(1 for a in r8lib.in_folder(OLD) + r8lib.in_folder(FOLDER) if isinstance(a, unreal.DecalActor) and a.get_component_by_class(unreal.DecalComponent).get_decal_material().get_name() == "MI_Decal_Caminho_B"))
    # top camera over the last 25 m (15 m up: about 1.6 cm per pixel)
    x, y, h = at(total - 1100)
    path = r8lib.ROOT + "/extra_cams.txt"
    lines = [ln.rstrip("\n") for ln in open(path) if ln.strip() and not ln.startswith(("C1_", "C5_"))]
    lines.append(f"C5_TOP {x:.1f} {y:.1f} {ground(x, y) + 1500:.1f} -90 0 90")
    x2, y2, h2 = at(total - 2600)
    lines.append(f"C5_TOP2 {x2:.1f} {y2:.1f} {ground(x2, y2) + 1500:.1f} -90 0 90")
    open(path, "w").write("\n".join(lines) + "\n")


_run(float(sys.argv[1]) if len(sys.argv) > 1 else 0.55, float(sys.argv[2]) if len(sys.argv) > 2 else 0.38)
del _run
