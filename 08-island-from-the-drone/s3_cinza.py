"""Step 3: temporary 18% grey reference.  py "path/to/s3_cinza.py" [--hide]
Creates /Game/R5/M_R5_Cinza18 (default lit, BaseColor 0.18 linear, roughness 0.9, specular 0.5) and a 12 m sphere
'R5_Cinza18' resting 6 m above the slope at the point seen by LONGE_DRONE through pixel (0.70, 0.55). Prints its
centre and its projected pixel position/radius in every far camera (for s3_medir_cinza.py).
--hide: hides it (editor + game), no collision, moves it to folder _Hidden_R5 (rule: nothing is deleted)."""
import json
import math
import os
import sys

import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cinza18.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
CAMS = {"LONGE_MAR": ((24000, 15000, 1000), (6.5, -137.5), 54.4), "LONGE_DRONE": ((25000, 13000, 11000), (-15.5, -142.2), 65.5),
        "OVER": ((25000, 4500, 17000), (-33.7, -168.7), 65.5), "DRONE_N": ((-1600, 29000, 12000), (-22, -84), 73.7),
        "SLOPE": ((10600, 5700, 2600), (3.9, -122.8), 90)}
W, H = 1920, 1080
LABEL = "R5_Cinza18"


def basis(p, y):
    p, y = math.radians(p), math.radians(y)
    F = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
    R = (-math.sin(y), math.cos(y), 0.0)
    U = (-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p))
    return F, R, U


def dot(a, b):
    return sum(x * z for x, z in zip(a, b))


def project(P, cam):
    (C, (p, y), fov) = cam
    F, R, U = basis(p, y)
    d = [P[i] - C[i] for i in range(3)]
    z = dot(d, F)
    t = math.tan(math.radians(fov) / 2)
    xn, yn = dot(d, R) / z / t, dot(d, U) / z / (t * H / W)
    return (1 + xn) / 2, (1 - yn) / 2, z


existing = next((a for a in EAS.get_all_level_actors() if a.get_actor_label() == LABEL), None)
if "--hide" in sys.argv:
    if existing:
        existing.set_actor_hidden_in_game(True)
        existing.set_is_temporarily_hidden_in_editor(True)
        existing.set_editor_property("hidden", True) if False else None
        existing.set_actor_enable_collision(False)
        existing.root_component.set_visibility(False, True)
        existing.set_folder_path("_Hidden_R5")
        print("hidden:", LABEL, "folder _Hidden_R5")
    sys.exit(0) if False else None
else:
    mp = "/Game/R5/M_R5_Cinza18"
    if EAL.does_asset_exist(mp):
        mat = unreal.load_asset(mp)
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_R5_Cinza18", "/Game/R5", unreal.Material, unreal.MaterialFactoryNew())
        bc = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
        bc.set_editor_property("constant", unreal.LinearColor(0.18, 0.18, 0.18, 1))
        ro = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 200)
        ro.set_editor_property("r", 0.9)
        MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat)
    # point on the slope: trace from LONGE_DRONE through pixel (0.70, 0.55)
    (C, (p, y), fov) = CAMS["LONGE_DRONE"]
    F, R, U = basis(p, y)
    t = math.tan(math.radians(fov) / 2)
    PX = [float(v) for v in next((a[5:] for a in sys.argv if a.startswith("--px=")), "0.60,0.62").split(",")]
    xn, yn = 2 * PX[0] - 1, 1 - 2 * PX[1]
    d = [F[i] + R[i] * xn * t + U[i] * yn * t * H / W for i in range(3)]
    n = math.sqrt(dot(d, d))
    d = [v / n for v in d]
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    land = next(a for a in EAS.get_all_level_actors() if isinstance(a, unreal.Landscape))
    ignore = [a for a in EAS.get_all_level_actors() if a != land]
    s, e = unreal.Vector(*C), unreal.Vector(*[C[i] + d[i] * 60000 for i in range(3)])
    hit = unreal.SystemLibrary.line_trace_single(world, s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore,
                                                 unreal.DrawDebugTrace.NONE, True)
    hp = hit.to_tuple()[4]
    print("slope hit", hp.to_tuple())
    centre = (hp.x, hp.y, hp.z + 600)
    a = existing or EAS.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Sphere"), unreal.Vector(*centre))
    a.set_actor_label(LABEL)
    a.set_actor_location(unreal.Vector(*centre), False, False)
    a.set_actor_scale3d(unreal.Vector(12, 12, 12))  # engine sphere is 1 m -> 12 m
    a.set_actor_hidden_in_game(False)
    a.set_is_temporarily_hidden_in_editor(False)
    a.root_component.set_visibility(True, True)
    a.static_mesh_component.set_material(0, mat)
    a.set_folder_path("R5_Temp")
    info = {"centre": centre, "radius_cm": 600, "cams": {}}
    for k, cam in CAMS.items():
        u, v, z = project(centre, cam)
        rp = 600 / z / math.tan(math.radians(cam[2]) / 2) / 2  # radius as a fraction of the image width
        info["cams"][k] = {"u": u, "v": v, "r_w": rp, "dist_m": z / 100}
        print(f"{k}: pixel ({u:.3f}, {v:.3f}) radius {rp * W:.1f} px, depth {z / 100:.0f} m")
    json.dump(info, open(OUT, "w"), indent=1)
