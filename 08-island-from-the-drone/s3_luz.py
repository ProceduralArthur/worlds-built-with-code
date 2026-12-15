"""Step 3: set light variants and print the state.  py "path/to/s3_luz.py" [--temp=K] [--intens=lux] [--pitch=deg]
  [--wb=K] [--wbtint=x] [--sky=intensity] [--restore]
First run stores the original state in data/luz_original.json; --restore puts it back."""
import json
import os
import sys

import unreal

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "luz_original.json")
os.makedirs(os.path.dirname(F), exist_ok=True)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
A = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
sun_a = A["Sun"]
sun = sun_a.get_component_by_class(unreal.DirectionalLightComponent)
sky = A["SkyLight"].get_component_by_class(unreal.SkyLightComponent)
pp = A["PostProcess"]


def state():
    s = pp.get_editor_property("settings")
    r = sun_a.get_actor_rotation()
    return {"sun_pitch": r.pitch, "sun_yaw": r.yaw, "sun_temp": sun.get_editor_property("temperature"),
            "sun_use_temp": sun.get_editor_property("use_temperature"), "sun_intens": sun.get_editor_property("intensity"),
            "sky_intens": sky.get_editor_property("intensity"), "wb_override": s.get_editor_property("override_white_temp"),
            "wb": s.get_editor_property("white_temp"), "wbtint_override": s.get_editor_property("override_white_tint"),
            "wbtint": s.get_editor_property("white_tint")}


if not os.path.exists(F):
    json.dump(state(), open(F, "w"), indent=1)
    print("original stored", state())
o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
if "--restore" in sys.argv:
    st = json.load(open(F))
    o = {"temp": st["sun_temp"], "intens": st["sun_intens"], "pitch": st["sun_pitch"], "sky": st["sky_intens"],
         "wb": "off" if not st["wb_override"] else st["wb"], "wbtint": "off" if not st["wbtint_override"] else st["wbtint"]}
sun_a.modify()
pp.modify()
if "temp" in o:
    sun.set_editor_property("use_temperature", True)
    sun.set_temperature(float(o["temp"]))
if "intens" in o:
    sun.set_intensity(float(o["intens"]))
if "pitch" in o:
    r = sun_a.get_actor_rotation()
    sun_a.set_actor_rotation(unreal.Rotator(roll=r.roll, pitch=float(o["pitch"]), yaw=r.yaw), False)
if "sky" in o:
    sky.set_intensity(float(o["sky"]))
s = pp.get_editor_property("settings")
if "wb" in o:
    if o["wb"] == "off":
        s.set_editor_property("override_white_temp", False)
        s.set_editor_property("white_temp", 6500.0)
    else:
        s.set_editor_property("override_white_temp", True)
        s.set_editor_property("white_temp", float(o["wb"]))
if "wbtint" in o:
    if o["wbtint"] == "off":
        s.set_editor_property("override_white_tint", False)
        s.set_editor_property("white_tint", 0.0)
    else:
        s.set_editor_property("override_white_tint", True)
        s.set_editor_property("white_tint", float(o["wbtint"]))
pp.set_editor_property("settings", s)
sky.recapture_sky()
print("now", state())
