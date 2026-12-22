"""Round 8 helpers (functions only; no Unreal object kept at module level - REBUILD_PLAN rule 10).
r7lib with this round's folder. Pier frame: foot F = (6410, 10260) cm, heading 45 deg. d = distance along the pier
(cm), lat = r7lib sign (+lat = the side where the rowboat is moored). P(d, lat, z) gives the world point."""
import json
import math
import os
import struct

import unreal

ROOT = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
F = (6410.0, 10260.0)
HEAD = 45.0
_h = math.radians(HEAD)
U = (math.cos(_h), math.sin(_h))
V = (-math.sin(_h), math.cos(_h))
RELIEF = ROOT + "/data/H_relief_u16.bin"
_cache = {}


def P(d, lat, z=0.0):
    return unreal.Vector(F[0] + U[0] * d + V[0] * lat, F[1] + U[1] * d + V[1] * lat, z)


def dl(x, y):
    rx, ry = x - F[0], y - F[1]
    return rx * U[0] + ry * U[1], rx * V[0] + ry * V[1]


def u3(k=1.0):
    return unreal.Vector(U[0] * k, U[1] * k, 0)


def v3(k=1.0):
    return unreal.Vector(V[0] * k, V[1] * k, 0)


def ground(x_cm, y_cm):
    """Relief height in cm (sea level 0), bilinear. Landscape only, no meshes."""
    if "h" not in _cache:
        raw = open(RELIEF, "rb").read()
        _cache["h"] = struct.unpack("<%dH" % (len(raw) // 2), raw)
    h = _cache["h"]
    fx, fy = x_cm / 100.0 + 252.0, y_cm / 100.0 + 252.0
    i, j = int(fx), int(fy)
    a, b = fx - i, fy - j

    def g(jj, ii):
        return (h[jj * 505 + ii] - 32768) / 128.0
    return 100.0 * (g(j, i) * (1 - a) * (1 - b) + g(j, i + 1) * a * (1 - b) + g(j + 1, i) * (1 - a) * b + g(j + 1, i + 1) * a * b)


def gdl(d, lat):
    p = P(d, lat)
    return ground(p.x, p.y)


def eas():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def rotv(vec, rot):
    return unreal.MathLibrary.greater_greater_vector_rotator(vec, rot)


def kit():
    if "kit" not in _cache:
        d = {}
        for m in json.load(open(ROOT + "/data/kit_r8.json", encoding="utf-8"))["meshes"]:
            d[m["asset"].split("SM_Kit_")[1]] = m
        _cache["kit"] = d
    return _cache["kit"]


def K(name):
    return kit()[name]["asset"]


def spawn(asset, target, rot, scale=(1.0, 1.0, 1.0), anchor=None, label="", folder="", decals=False):
    """Spawn a StaticMeshActor. anchor=None: the mesh pivot lands on `target`. Otherwise the point `anchor`
    (fractions of the local bounding box) lands on `target`. rot is an unreal.Rotator."""
    mesh = unreal.load_asset(asset)
    if mesh is None:
        raise RuntimeError("missing asset " + asset)
    if anchor is None:
        loc = target
    else:
        bb = mesh.get_bounding_box()
        lp = unreal.Vector((bb.min.x + (bb.max.x - bb.min.x) * anchor[0]) * scale[0],
                           (bb.min.y + (bb.max.y - bb.min.y) * anchor[1]) * scale[1],
                           (bb.min.z + (bb.max.z - bb.min.z) * anchor[2]) * scale[2])
        off = rotv(lp, rot)
        loc = unreal.Vector(target.x - off.x, target.y - off.y, target.z - off.z)
    a = eas().spawn_actor_from_object(mesh, loc, rot)
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.static_mesh_component.set_editor_property("receives_decals", decals)
    if label:
        a.set_actor_label(label)
    if folder:
        a.set_folder_path(folder)
    return a


def zrange(a):
    o, e = a.get_actor_bounds(False)
    return o.z - e.z, o.z + e.z


def in_folder(folder):
    return [a for a in eas().get_all_level_actors() if str(a.get_folder_path()) == folder]


def clear_folder(folder):
    """Remove the actors THIS round's scripts put in `folder` (for a re-run). Only Pier8/... folders."""
    if not folder.startswith("Pier8/"):
        raise RuntimeError("refusing to clear " + folder)
    n = 0
    for a in in_folder(folder):
        eas().destroy_actor(a)
        n += 1
    return n


def record_removed(actors, step):
    """Append label, asset path and transform of each actor to data/removed_r8.json (rule 2). Call BEFORE destroying."""
    import os
    p = ROOT + "/data/removed_r8.json"
    data = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
    for a in actors:
        asset = ""
        try:
            sm = a.static_mesh_component.static_mesh
            asset = sm.get_path_name() if sm else ""
        except Exception:  # noqa: BLE001
            try:
                dm = a.get_decal_material()
                asset = dm.get_path_name() if dm else ""
            except Exception:  # noqa: BLE001
                asset = a.get_class().get_name()
        l, r, s = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
        data.append({"step": step, "label": a.get_actor_label(), "folder": str(a.get_folder_path()), "class": a.get_class().get_name(),
                     "asset": asset, "loc": [l.x, l.y, l.z], "rot_pitch_yaw_roll": [r.pitch, r.yaw, r.roll], "scale": [s.x, s.y, s.z]})
    json.dump(data, open(p, "w", encoding="utf-8"), indent=1)
    return len(data)


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def trace(p0, p1, ignore):
    """Line trace (visibility, complex). Returns (location Vector, actor label) or None."""
    hit = unreal.SystemLibrary.line_trace_single(world(), p0, p1, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore,
                                                 unreal.DrawDebugTrace.NONE, True)
    if hit is None:
        return None
    t = hit.to_tuple()
    if not t[0]:
        return None
    loc = t[4]
    act = None
    for v in t:
        if isinstance(v, unreal.Actor):
            act = v
    return (loc, act.get_actor_label() if act else "?")


def trace_down(x, y, ignore, z0=3000.0, z1=-3000.0):
    r = trace(unreal.Vector(x, y, z0), unreal.Vector(x, y, z1), ignore)
    if r is None:
        return None
    return (r[0].z, r[1])


def water_actors():
    return [a for a in eas().get_all_level_actors() if a.get_class().get_name().startswith("Water")]


def path_pts():
    if "path" not in _cache:
        _cache["path"] = [tuple(p[:2]) for p in json.load(open(ROOT + "/data/trilha_final.json"))["points_cm"]]
    return _cache["path"]


def dist_path(x, y):
    """distance (cm) from a point to the path polyline"""
    pts = path_pts()
    best = 1e18
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = 0 if L2 == 0 else max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / L2))
        best = min(best, math.hypot(x - ax - vx * t, y - ay - vy * t))
    return best
