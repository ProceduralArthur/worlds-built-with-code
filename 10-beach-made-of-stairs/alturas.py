"""Landscape heights in/out of the editor (step 2).

    py alturas.py export <name>
        Final heightmap -> RGBA8 render target (height packed: R = hi byte, G = lo byte) and RGBA32f (R = raw value);
        read back 10 frames later (the export is a GPU job); writes data/<name>_u16.bin, _f32.bin, _info.txt and
        data/<name>_done.txt when finished.
    py alturas.py import <name> <layer> [--go]
        Reads data/<name>.png (RGBA8, R = hi byte, G = lo byte of the uint16 height, 505x505, row = y; written by
        fazer_png.py together with data/<name>_u16.bin) as a transient texture (sRGB off, nearest), draws it 1:1
        into an RGBA8 render target with /Game/R6/M_R6_CopiaTextura (unlit, emissive = texture), waits 10 frames,
        reads the target back and compares it with data/<name>_u16.bin. ONLY if every texel matches, and --go is
        given, imports it into edit layer <layer>. Writes data/<name>_import.txt when finished.
Landscape height encoding: z_m = (h - 32768) / 128 (scale z 100) -> 1/128 m per unit.
"""
import array
import os
import sys

import unreal

ROOT = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
os.makedirs(f"{ROOT}/data", exist_ok=True)
N = 505
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
L = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "Landscape"][0]
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
RL = unreal.RenderingLibrary


def rt(fmt):
    return RL.create_render_target2d(W, N, N, fmt, unreal.LinearColor(0, 0, 0, 0), False)


def depois(frames, fn, done):
    """Run fn() after <frames> editor ticks; write its result (or the error) to <done>."""
    if os.path.exists(done):
        os.remove(done)
    st = {"n": 0, "h": None}

    def tick(dt):
        st["n"] += 1
        if st["n"] < frames:
            return
        unreal.unregister_slate_post_tick_callback(st["h"])
        try:
            msg = fn()
        except Exception as e:  # noqa: BLE001
            msg = f"ERROR {e}"
        open(done, "w").write(f"{msg}\n")
    st["h"] = unreal.register_slate_post_tick_callback(tick)
    unreal._r6_alt = st


def export(name):
    r8 = rt(unreal.TextureRenderTargetFormat.RTF_RGBA8)
    ok8 = L.landscape_export_heightmap_to_render_target(r8, True, True)
    r32 = rt(unreal.TextureRenderTargetFormat.RTF_RGBA32F)
    ok32 = L.landscape_export_heightmap_to_render_target(r32, False, True)

    def ler():
        px = RL.read_render_target(W, r8, False)
        u16 = array.array("H", [c.r * 256 + c.g for c in px])
        u16.tofile(open(f"{ROOT}/data/{name}_u16.bin", "wb"))
        pf = RL.read_render_target_raw(W, r32, False)
        f32 = array.array("f", [c.r for c in pf])
        f32.tofile(open(f"{ROOT}/data/{name}_f32.bin", "wb"))
        bad = sum(1 for a, b in zip(u16, f32) if a != int(b))
        RL.release_render_target2d(r8)
        RL.release_render_target2d(r32)
        return f"export {name} ok8 {ok8} ok32 {ok32} n {len(u16)}; u16 vs f32 mismatches {bad}; zeros {u16.count(0)}"
    depois(10, ler, f"{ROOT}/data/{name}_done.txt")
    print("export queued")


def material_copia():
    path = "/Game/R6/M_R6_CopiaTextura"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    MEL = unreal.MaterialEditingLibrary
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_R6_CopiaTextura", "/Game/R6", unreal.Material,
                                                                unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    t = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -400, 0)
    t.set_editor_property("parameter_name", "Fonte")
    t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    MEL.connect_material_property(t, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    return m


def importa(name, layer, go):
    for f in (f"{ROOT}/data/{name}_import.txt", f"{ROOT}/data/{name}_draw.txt"):
        if os.path.exists(f):
            os.remove(f)
    esperado = array.array("H")
    esperado.fromfile(open(f"{ROOT}/data/{name}_u16.bin", "rb"), N * N)
    # a real texture asset (with source data) so that sRGB off / no compression / nearest rebuild correctly;
    # a transient import_file_as_texture2d texture turns black when its settings change
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", f"{ROOT}/data/{name}.png")
    task.set_editor_property("destination_path", "/Game/R6")
    task.set_editor_property("destination_name", f"T_R6_Alt_{name}")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.load_asset(f"/Game/R6/T_R6_Alt_{name}")
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
    tex.set_editor_property("never_stream", True)
    unreal.EditorAssetLibrary.save_loaded_asset(tex)
    m = material_copia()
    mid = unreal.MaterialLibrary.create_dynamic_material_instance(W, m)
    mid.set_texture_parameter_value("Fonte", tex)
    r8 = rt(unreal.TextureRenderTargetFormat.RTF_RGBA8)
    unreal._r6_keep = (tex, mid, r8)  # keep alive until the tick runs

    def passo():
        RL.draw_material_to_render_target(W, r8, mid)
        return "drawn"

    def verifica():
        px = RL.read_render_target(W, r8, False)
        got = array.array("H", [c.r * 256 + c.g for c in px])
        diff = sum(1 for a, b in zip(got, esperado) if a != b)
        got.tofile(open(f"{ROOT}/data/{name}_rtlido_u16.bin", "wb"))
        amostra = [(i, esperado[i], got[i], str(px[i])) for i in (0, 1, N * 252 + 252, N * 280 + 376)]
        msg = f"texture {tex.blueprint_get_size_x()}x{tex.blueprint_get_size_y()} srgb {tex.get_editor_property('srgb')} " \
              f"filter {tex.get_editor_property('filter')}; RT vs {name}_u16.bin: {diff} texels differ; sample {amostra}"
        if diff == 0 and go:
            ok = L.landscape_import_heightmap_from_render_target(r8, True, layer)
            msg += f"; IMPORTED into edit layer {layer}: {ok}"
        else:
            msg += "; NOT imported" + ("" if go else " (no --go)")
        RL.release_render_target2d(r8)
        return msg

    # draw after a few frames (texture resource ready), verify/import after 10 more
    done = f"{ROOT}/data/{name}_import.txt"

    def encadeia():
        passo()
        depois(10, verifica, done)
        return "drawn"
    depois(60, encadeia, f"{ROOT}/data/{name}_draw.txt")
    print("import queued")


cmd = sys.argv[1]
if cmd == "export":
    export(sys.argv[2])
elif cmd == "import":
    importa(sys.argv[2], int(sys.argv[3]), "--go" in sys.argv)
