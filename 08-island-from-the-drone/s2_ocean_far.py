"""Step 2: the far ocean mesh gets the island ocean's colour.
Creates /Game/Island/Water/MI_Ocean_Island_Far (parent: the engine's Water_FarMesh, i.e. the same far-mesh shader),
copies every vector/scalar override of MI_Ocean_Island onto it, and sets it as the WaterZone's WaterMesh
far-distance material.  py "path/to/s2_ocean_far.py" [--undo]   (Unreal Editor, Output Log, Cmd)
"""
import sys

import unreal

AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
SRC = "/Game/Island/Water/MI_Ocean_Island"
DST = "/Game/Island/Water/MI_Ocean_Island_Far"
FAR0 = "/Water/Materials/WaterSurface/Water_FarMesh"

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wz = next(a for a in EAS.get_all_level_actors() if a.get_actor_label() == "WaterZone")
wm = wz.get_editor_property("water_mesh")
print("far material before:", wm.get_editor_property("far_distance_material").get_path_name())
if "--undo" in sys.argv:
    wm.set_editor_property("far_distance_material", unreal.load_asset(FAR0))
else:
    src = unreal.load_asset(SRC)
    mi = unreal.load_asset(DST) if EAL.does_asset_exist(DST) else AT.create_asset(
        "MI_Ocean_Island_Far", "/Game/Island/Water", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(FAR0))
    for p in src.get_editor_property("vector_parameter_values"):
        MEL.set_material_instance_vector_parameter_value(mi, p.parameter_info.name, p.parameter_value)
    for p in src.get_editor_property("scalar_parameter_values"):
        MEL.set_material_instance_scalar_parameter_value(mi, p.parameter_info.name, p.parameter_value)
    for k, v in (globals().get("EXTRA_SCALARS") or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    for n in ("Absorption", "Scattering"):
        print(n, MEL.get_material_instance_vector_parameter_value(mi, n))
    wm.set_editor_property("far_distance_material", mi)
wm.modify()
try:
    wz.mark_water_zone_for_rebuild(unreal.EWaterZoneRebuildFlags.ALL) if hasattr(wz, "mark_water_zone_for_rebuild") else None
except Exception as e:  # noqa: BLE001
    print("rebuild flag:", e)
print("far material now:", wm.get_editor_property("far_distance_material").get_path_name())
