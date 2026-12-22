"""C6: air and water.
    py "C:/path/to/c6_air.py" state                    read-out only
    py "C:/path/to/c6_air.py" emissive_off             fog emissive of P5_Fog_Water / P5_Fog_WaterFar -> 0
    py "C:/path/to/c6_air.py" waves_copy <min_wl> <max_wl> <min_amp> <max_amp> <small_steep> <large_steep>
                                                          duplicate the ENGINE waves asset into /Game/Island/Water (once),
                                                          change the COPY, point the ocean's wave reference at the copy
    py "C:/path/to/c6_air.py" waves_engine             point the ocean back at /Water/Waves/GerstnerWaves_Ocean
The engine asset is only read (rule 8). The dirty-package list is printed at the end of every mode."""
import sys

import unreal

ENGINE = "/Water/Waves/GerstnerWaves_Ocean"
COPY = "/Game/Island/Water/GerstnerWaves_Ocean_R8"
GEN = ("num_waves", "seed", "randomness", "min_wavelength", "max_wavelength", "wavelength_falloff", "min_amplitude", "max_amplitude", "amplitude_falloff",
       "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness", "large_wave_steepness", "steepness_falloff")


def _ocean():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return [a for a in eas.get_all_level_actors() if a.get_actor_label() == "Ocean"][0]


def _waves_info(asset, tag):
    ww = asset.get_editor_property("WaterWaves")
    gen = ww.get_editor_property("gerstner_wave_generator")
    d = {}
    for k in GEN:
        try:
            d[k] = round(float(gen.get_editor_property(k)), 3)
        except Exception as e:  # noqa: BLE001
            d[k] = "?" + type(e).__name__
    lst = ww.get_editor_property("gerstner_waves")
    amps = [round(w.get_editor_property("amplitude"), 1) for w in lst]
    wls = [round(w.get_editor_property("wave_length"), 0) for w in lst]
    print(f"  [{tag}] {asset.get_path_name()} generator {d}")
    print(f"  [{tag}] computed list: {len(lst)} waves, amplitude {max(amps) if amps else None} .. {min(amps) if amps else None} cm, wavelength {max(wls) if wls else None} .. {min(wls) if wls else None} cm; max_wave_height {ww.get_editor_property('max_wave_height')}")


def _state():
    oc = _ocean()
    ref = oc.get_editor_property("water_waves")
    asset = ref.get_editor_property("WaterWavesAsset") if ref else None
    print("ocean wave reference:", ref.get_class().get_name() if ref else None, "->", asset.get_path_name() if asset else None,
          "| component max wave height", oc.get_water_body_component().get_max_wave_height())
    if asset:
        _waves_info(asset, "in use")
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith("P5_Fog_"):
            c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
            e = c.get_editor_property("fog_emissive")
            print("  %s emissive (%.3f, %.3f, %.3f) radial %.3f height %.3f" % (a.get_actor_label(), e.r, e.g, e.b, c.get_editor_property("radial_fog_extinction"), c.get_editor_property("height_fog_extinction")))
    u = unreal.EditorLoadingAndSavingUtils
    print("dirty:", [p.get_name() for p in u.get_dirty_map_packages()], [p.get_name() for p in u.get_dirty_content_packages()])


def _run(argv):
    mode = argv[0] if argv else "state"
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if mode == "emissive_off":
        for a in eas.get_all_level_actors():
            if a.get_actor_label() in ("P5_Fog_Water", "P5_Fog_WaterFar"):
                c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
                e = c.get_editor_property("fog_emissive")
                a.modify()
                c.set_editor_property("fog_emissive", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
                print("%s emissive (%.3f, %.3f, %.3f) -> 0" % (a.get_actor_label(), e.r, e.g, e.b))
    elif mode == "waves_copy":
        v = [float(x) for x in argv[1:7]]
        EAL = unreal.EditorAssetLibrary
        if not EAL.does_asset_exist(COPY):
            print("duplicated:", EAL.duplicate_asset(ENGINE, COPY) is not None)
        cp = unreal.load_asset(COPY)
        ww = cp.get_editor_property("WaterWaves")
        gen = ww.get_editor_property("gerstner_wave_generator")
        print("copy's generator object:", gen.get_path_name())
        for k, val in zip(("min_wavelength", "max_wavelength", "min_amplitude", "max_amplitude", "small_wave_steepness", "large_wave_steepness"), v):
            gen.set_editor_property(k, val)
        _waves_info(cp, "copy, numbers set inside the generator only")
        ww.set_editor_property("gerstner_wave_generator", gen)     # a property of the GerstnerWaterWaves object itself: rebuilds the list
        _waves_info(cp, "copy, after re-setting gerstner_wave_generator")
        if abs(ww.get_editor_property("gerstner_waves")[0].get_editor_property("amplitude") - v[3]) > 0.5:
            # same pointer = no change notification. Try 1: force the notification.
            ww.set_editor_property("gerstner_wave_generator", gen, unreal.PropertyAccessChangeNotifyMode.ALWAYS)
            _waves_info(cp, "copy, re-set with notify ALWAYS")
        if abs(ww.get_editor_property("gerstner_waves")[0].get_editor_property("amplitude") - v[3]) > 0.5:
            # Try 2: a NEW generator object with the same numbers, set on the GerstnerWaterWaves object
            g2 = unreal.new_object(gen.get_class(), ww)
            for k in GEN:
                g2.set_editor_property(k, gen.get_editor_property(k))
            ww.set_editor_property("gerstner_wave_generator", g2, unreal.PropertyAccessChangeNotifyMode.ALWAYS)
            _waves_info(cp, "copy, NEW generator object set")
        oc = _ocean()
        oc.modify()
        ref = oc.get_editor_property("water_waves")
        ref.set_editor_property("WaterWavesAsset", cp)
        oc.set_water_waves(ref)
    elif mode == "waves_engine":
        oc = _ocean()
        oc.modify()
        ref = oc.get_editor_property("water_waves")
        ref.set_editor_property("WaterWavesAsset", unreal.load_asset(ENGINE))
        oc.set_water_waves(ref)
    _state()


_run(sys.argv[1:])
del _run, _state, _waves_info, _ocean
