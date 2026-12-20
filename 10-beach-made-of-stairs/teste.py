"""Step 1 in-memory tests (nothing saved; each has an undo).
    py teste.py ocean_hide on|off      Ocean temporarily hidden in the editor (transient flag)
    py teste.py zone_res 2048|1024     WaterZone render target resolution (water info texture)
    py teste.py sea_z <cm>|0           Ocean actor moved in z (sea level), 0 = back
After each change the level is NOT saved; nothing in this script saves it."""
import sys

import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
A = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
what, val = sys.argv[1], sys.argv[2]
if what == "ocean_hide":
    A["Ocean"].set_is_temporarily_hidden_in_editor(val == "on")
    print("ocean temporarily hidden:", A["Ocean"].is_temporarily_hidden_in_editor())
elif what == "zone_res":
    wz = A["WaterZone"]
    r = int(val)
    wz.set_editor_property("render_target_resolution", unreal.IntPoint(r, r))
    try:
        wz.mark_for_rebuild(unreal.WaterZoneRebuildFlags.ALL) if hasattr(wz, "mark_for_rebuild") else None
    except Exception as e:  # noqa: BLE001
        print("mark_for_rebuild", e)
    wz.post_edit_change() if hasattr(wz, "post_edit_change") else None
    print("zone res", wz.get_editor_property("render_target_resolution"))
elif what in ("tile_size", "tessellation_factor", "lod_scale", "force_collapse_density_level"):
    wm = A["WaterZone"].get_editor_property("water_mesh")
    v = float(val) if what in ("tile_size", "lod_scale") else int(val)
    wm.set_editor_property(what, v)
    try:
        A["WaterZone"].mark_water_mesh_component_for_rebuild() if hasattr(A["WaterZone"], "mark_water_mesh_component_for_rebuild") else None
    except Exception as e:  # noqa: BLE001
        print("rebuild?", e)
    print("water mesh", what, wm.get_editor_property(what), "quad tree res", wm.get_editor_property("quad_tree_resolution"))
elif what == "landscape_nanite":
    L = A["Landscape"]
    L.set_editor_property("enable_nanite", val == "on")
    print("landscape enable_nanite", L.get_editor_property("enable_nanite"))
elif what == "sea_z":
    oc = A["Ocean"]
    l = oc.get_actor_location()
    oc.set_actor_location(unreal.Vector(l.x, l.y, float(val)), False, False)
    print("ocean z", oc.get_actor_location().z)
