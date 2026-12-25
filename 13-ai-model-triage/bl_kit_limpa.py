"""(Blender 4.4 -b, só CPU) Vídeo 13: CÓPIA ADAPTADA do bl_kit_limpa.py do vídeo 12 (o original não muda), para o
KIT DE COSTA (14 GLB do Tripo de 17/12/2026).

    blender -b -P bl_kit_limpa.py -- <pasta_glb> <pasta_saida> [Peca1,Peca2] [--refaz] [--sem-previa]

O que mudou em relação à cópia do vídeo 12 (o resto é igual, linha a linha):
  - tabela kit_costa.py (14 peças, todas "uniforme"); o GLB é achado pelo nome do arquivo (01_barco_remo.glb ...);
  - medida NOVA de textura quebrada (textura_quebrada.py) sobre a BaseColor reduzida: entra no manifest e vira alerta;
  - o manifest guarda também a medida do GLB como veio do Tripo (medida_tripo_cm) e o tempo da peça;
  - alvo de faces: 30 mil para todas (nenhuma peça da costa foi gerada em Ultra).

Texto original do vídeo 12:

Entrada: <pasta_glb>/<Bloco>_<Variante>.glb (aceita também SM_Kit_<Bloco>_<Variante>.glb), nomes de kit_tabela.py.
Saída:   <pasta_saida>/<Bloco>_<Variante>/SM_Kit_<Bloco>_<Variante>.fbx (cm, sem textura embutida) e .glb,
         T_Kit_*_BaseColor / Normal / ORM .png (reduzidas para o tamanho "tex" da tabela), previa_0..3.png,
         manifest.json (medidas, faces, alertas). No fim: <pasta_saida>/_resumo.json com todas as peças.

Por peça: junta as malhas, solda vértices (1e-5, senão a
dizimação para no meio), tira farelos soltos, ORIENTA pela medida da tabela, ESCALA (exata ou uniforme), dizima,
põe o PIVÔ (base ou ponta) e exporta. O que mudou em relação ao original:
  - medidas, modo, pivô, faces e textura vêm de kit_tabela.py (uma tabela só para catálogo, prompts e scripts);
  - modo "exata": cada eixo vai para a medida (resolve a tábua que o Tripo entrega grossa como viga);
  - orientação automática: confia no "para cima" do Tripo e só deita ou levanta a peça quando a medida exige;
  - pivô "ponta" para peças que se encadeiam; texturas reduzidas para 2K/1K/512; alertas no manifest.
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_costa as K  # noqa: E402  (v13: era kit_tabela)
import textura_quebrada as TQ  # noqa: E402  (v13: medida nova)

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
SEL = [s.lower() for s in argv[2].split(",")] if len(argv) > 2 and argv[2] and not argv[2].startswith("--") else None
REFAZ = "--refaz" in argv
PREVIA = "--sem-previa" not in argv

PECAS = {b["arquivo"].lower(): (b, v) for b, v, _ in K.pecas()}  # v13: chave = nome do arquivo do Tripo


def faces_alvo(bloco, var):
    """Faces depois da limpeza (Nanite na Unreal; a silhueta de peça pequena não pede mais que isto)."""
    return 60000 if K.ultra(bloco, var) else 30000


def P(*a):
    print("KL| " + " ".join(str(x) for x in a), flush=True)


def bbox(o):
    """Caixa pela posição real dos vértices (o bound_box do objeto fica velho depois de mesh.transform)."""
    me = o.data
    a = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    M = np.array(o.matrix_world)
    a = a @ M[:3, :3].T + M[:3, 3]
    return Vector(a.min(axis=0)), Vector(a.max(axis=0))


def ilhas_pequenas(me, diag):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    vistos, ilhas = set(), []
    for v in bm.verts:
        if v.index in vistos:
            continue
        pilha, ilha = [v], []
        vistos.add(v.index)
        while pilha:
            a = pilha.pop()
            ilha.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in vistos:
                    vistos.add(b.index)
                    pilha.append(b)
        ilhas.append(ilha)
    nv = len(bm.verts)
    tirar = []
    for il in ilhas:
        if len(il) < 0.005 * nv:
            cs = [v.co for v in il]
            if len(cs) == 1 or (Vector(map(max, *cs)) - Vector(map(min, *cs))).length < 0.06 * diag:
                tirar += il
    if tirar:
        bmesh.ops.delete(bm, geom=list(set(tirar)), context="VERTS")
    bm.to_mesh(me)
    bm.free()
    return len(ilhas), len(set(tirar))


def nao_manifold(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    n = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return n


def orientar(d, alvo):
    """Escolhe a rotação de 90 graus que melhor casa as medidas da malha (d) com as da tabela (alvo).

    Confia no "para cima" do Tripo: só deita ou levanta a peça se isso melhorar claramente o encaixe.
    Devolve (matriz 4x4, descrição, mudou_o_para_cima)."""
    rz, rx, ry = (Matrix.Rotation(math.radians(90), 3, e) for e in "ZXY")
    cands = [(Matrix.Identity(3), "nenhuma", False), (rz, "girou 90 em Z", False),
             (rx, "tombou em X", True), (rz @ rx, "tombou em X e girou em Z", True),
             (ry, "tombou em Y", True), (rz @ ry, "tombou em Y e girou em Z", True)]
    ta = [a / max(alvo) for a in alvo]

    def erro(R):
        dd = [abs(R[i][0]) * d[0] + abs(R[i][1]) * d[1] + abs(R[i][2]) * d[2] for i in range(3)]
        m = max(dd)
        return sum(abs(math.log(max(dd[i] / m, 1e-4) / max(ta[i], 1e-4))) for i in range(3))

    notas = [(erro(R), i) for i, (R, _, _) in enumerate(cands)]
    melhor = min(notas)
    sem_tombar = min(n for n in notas if not cands[n[1]][2])
    escolha = sem_tombar if sem_tombar[0] <= melhor[0] + 0.35 else melhor
    R, desc, tombou = cands[escolha[1]]
    return R.to_4x4(), desc, tombou


def texturas(me, dst, nome, lado_max):
    tex = {}
    for mat in me.materials:
        if not mat or not mat.use_nodes:
            continue
        for n in mat.node_tree.nodes:
            if n.type != "TEX_IMAGE" or not n.image:
                continue
            alvo = None
            for l in n.outputs["Color"].links:
                ts, tn = l.to_socket.name.lower(), l.to_node.type
                if "base color" in ts:
                    alvo = "BaseColor"
                elif tn == "NORMAL_MAP":
                    alvo = "Normal"
                elif tn in ("SEPRGB", "SEPARATE_COLOR") or "rough" in ts or "metal" in ts:
                    alvo = "ORM"
            if not alvo or alvo in tex:
                continue
            arq = os.path.join(dst, f"T_Kit_{nome}_{alvo}.png")
            img = n.image
            tmp = None
            if img.packed_file:  # grava os bytes do pacote (sem unpack: lição de 19/11) e reabre do disco
                dados = bytes(img.packed_file.data)
                tmp = arq[:-4] + ("_src.jpg" if dados[:2] == b"\xff\xd8" else "_src.png")
                with open(tmp, "wb") as f:
                    f.write(dados)
                im2 = bpy.data.images.load(tmp)
            else:
                im2 = img.copy()
            w, h = im2.size[0], im2.size[1]
            if max(w, h) > lado_max:  # 4K do Tripo em peça pequena dá até 5.900 px/m: reduz
                f = lado_max / max(w, h)
                im2.scale(max(1, int(w * f)), max(1, int(h * f)))
            im2.filepath_raw = arq
            im2.file_format = "PNG"
            im2.save()
            tex[alvo] = [arq, im2.size[0], im2.size[1]]
            bpy.data.images.remove(im2)
            if tmp:
                os.remove(tmp)
    return tex


def cena_previa(o, dst):
    sc = bpy.context.scene
    try:
        sc.render.engine = "CYCLES"
    except TypeError:
        pass
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.view_settings.view_transform = "AgX"
    sc.render.film_transparent = False
    mn, mx = bbox(o)
    d = mx - mn
    tam = max(d.x, d.y, d.z)
    centro = (mn + mx) / 2
    lado = max(2.0, math.ceil(tam * 1.6 / 0.5) * 0.5)
    bpy.ops.mesh.primitive_plane_add(size=lado * 2, location=(centro.x, centro.y, 0))
    chao = bpy.context.active_object
    m = bpy.data.materials.new("M_Grade")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 2.0, 2.0)  # 1 quadrado = 50 cm
    ck = nt.nodes.new("ShaderNodeTexChecker")
    ck.inputs["Scale"].default_value = 1.0
    ck.inputs["Color1"].default_value = (0.32, 0.32, 0.32, 1)
    ck.inputs["Color2"].default_value = (0.24, 0.24, 0.24, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ck.inputs["Vector"])
    nt.links.new(ck.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    chao.data.materials.append(m)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), 0, math.radians(35)))
    bpy.context.active_object.data.energy = 3.5
    w = sc.world or bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    bg.inputs["Strength"].default_value = 0.9
    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    sc.camera = cam
    cam.data.lens = 50
    alvo = Vector((centro.x, centro.y, d.z * 0.45))
    dist = max(tam, 0.25) * 2.3
    vistas = []
    for i, az in enumerate((0, 40, 90, 200)):  # frente, 3/4, lado, 3/4 de trás
        a, e = math.radians(az), math.radians(22)
        cam.location = alvo + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
        cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
        arq = os.path.join(dst, f"previa_{i}.png")
        sc.render.filepath = arq
        bpy.ops.render.render(write_still=True)
        vistas.append(arq)
    return vistas


def processa(chave, glb):
    t_ini = time.time()
    bloco, var = PECAS[chave]
    nome = K.chave(bloco, var)
    sm = K.nome_sm(bloco, var)
    dst = os.path.join(OUT, nome)
    if os.path.exists(os.path.join(dst, "manifest.json")) and not REFAZ:
        P("pula", nome)
        return json.load(open(os.path.join(dst, "manifest.json"), encoding="utf-8"))
    os.makedirs(dst, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for x in list(bpy.data.objects):
        if x != o:
            bpy.data.objects.remove(x, do_unlink=True)
    me = o.data
    f0 = len(me.polygons)
    alertas = []
    # solda (UV preservada por loop) e tira farelos
    bm = bmesh.new()
    bm.from_mesh(me)
    v0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    soldados = v0 - len(bm.verts)
    bm.to_mesh(me)
    bm.free()
    mn, mx = bbox(o)
    n_ilhas, n_tirados = ilhas_pequenas(me, (mx - mn).length)
    if n_ilhas - 1 > 20:
        alertas.append(f"{n_ilhas} partes soltas: conferir se há objetos fundidos ou sujeira")
    # orientação pela medida da tabela
    alvo_m = [c / 100.0 for c in bloco["cm"]]
    mn, mx = bbox(o)
    d = mx - mn
    R, orient, tombou = orientar((d.x, d.y, d.z), alvo_m)
    me.transform(R)
    if tombou:
        alertas.append(f"orientação mudada ({orient}): conferir na prévia se a peça não ficou de ponta-cabeça")
    # escala
    mn, mx = bbox(o)
    d = [max(v, 1e-6) for v in (mx - mn)]
    medida_tripo = [round(v * 100, 1) for v in d]  # v13: como o Tripo entregou (já orientada), antes da escala
    i_ref = alvo_m.index(max(alvo_m))
    s_ref = alvo_m[i_ref] / d[i_ref]
    if bloco["modo"] == "exata":
        esc = [alvo_m[i] / d[i] for i in range(3)]
        i_fino = alvo_m.index(min(alvo_m))
        for i, e in enumerate("XYZ"):
            f = esc[i] / s_ref
            if i != i_fino and not (0.67 <= f <= 1.5):
                alertas.append(f"eixo {e} esticado {f:.2f}x para caber na medida: proporção da peça longe da tabela")
        deform = [round(esc[i] / s_ref, 3) for i in range(3)]
    else:
        esc = [s_ref] * 3
        for i, e in enumerate("XYZ"):
            desv = d[i] * s_ref / alvo_m[i] - 1.0
            if abs(desv) > 0.10 and alvo_m[i] >= 0.05:
                alertas.append(f"eixo {e} {desv * 100:+.0f}% fora da medida (escala uniforme)")
        deform = [1.0, 1.0, 1.0]
    me.transform(Matrix.Diagonal((esc[0], esc[1], esc[2], 1.0)))
    # dizima
    alvo_f = faces_alvo(bloco, var)
    if len(me.polygons) > alvo_f:
        md = o.modifiers.new("dec", "DECIMATE")
        md.ratio = alvo_f / len(me.polygons)
        md.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=md.name)
        if len(me.polygons) > alvo_f * 1.5:
            alertas.append(f"dizimação parou em {len(me.polygons)} faces (alvo {alvo_f})")
    # pivô
    mn, mx = bbox(o)
    px = mn.x if bloco["pivo"] == "ponta" else (mn.x + mx.x) / 2
    me.transform(Matrix.Translation(-Vector((px, (mn.y + mx.y) / 2, mn.z))))
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    mn, mx = bbox(o)
    nm = nao_manifold(me)
    tex = texturas(me, dst, nome, bloco["tex"])
    for falta in ("BaseColor", "Normal", "ORM"):
        if falta not in tex:
            alertas.append(f"textura {falta} não encontrada no GLB")
    # v13: textura quebrada = a cor que a malha mostra é preto ou branco puro em boa parte da superfície
    tq = TQ.medir(*TQ.arrays_do_blender(o, tex["BaseColor"][0])) if "BaseColor" in tex else None
    if tq and tq["alerta"]:
        alertas.append(f"textura quebrada? {tq['extremos'] * 100:.0f}% da superfície em preto ou branco puro "
                       f"(limite {TQ.LIMITE_EXTREMOS * 100:.0f}%)")
    for i in range(len(me.materials)):
        if me.materials[i]:
            me.materials[i].name = "MS_Kit_" + nome
            me.materials[i].use_backface_culling = False
    o.name = me.name = sm
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(dst, sm + ".fbx"), use_selection=True,
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, axis_forward="-Z", axis_up="Y", path_mode="STRIP")
    bpy.ops.export_scene.gltf(filepath=os.path.join(dst, sm + ".glb"), export_format="GLB", use_selection=True,
                              export_apply=True, export_image_format="AUTO")
    medidas = [round((mx[i] - mn[i]) * 100, 1) for i in range(3)]
    info = {"peca": nome, "sm": sm, "bloco": bloco["nome"], "variante": var, "glb_tripo": glb,
            "faces_antes": f0, "faces": len(me.polygons), "verts_soldados": soldados, "partes": n_ilhas,
            "verts_farelo_tirados": n_tirados, "arestas_nao_manifold": nm,
            "medida_tabela_cm": list(bloco["cm"]), "medida_cm": medidas, "modo": bloco["modo"],
            "deformacao_por_eixo": deform, "orientacao": orient, "pivo": bloco["pivo"],
            "texturas": {k: v[1:] for k, v in tex.items()}, "alertas": alertas,
            "medida_tripo_cm": medida_tripo, "textura_quebrada": tq}
    if PREVIA:
        info["previas"] = cena_previa(o, dst)
    info["segundos"] = round(time.time() - t_ini, 1)
    json.dump(info, open(os.path.join(dst, "manifest.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    P("ok", nome, f0, "->", info["faces"], medidas, "cm", "| alertas:", len(alertas))
    for a in alertas:
        P("   alerta", nome, a)
    return info


resumo, erros, ignorados = [], [], []
for f in sorted(os.listdir(SRC)):
    n = os.path.splitext(f)[0]
    if not f.lower().endswith(".glb"):
        continue
    ch = n.lower()
    if ch not in PECAS:
        ignorados.append(f)
        continue
    if SEL and ch not in SEL:
        continue
    try:
        info = processa(ch, os.path.join(SRC, f))
        resumo.append({k: info.get(k) for k in ("peca", "faces_antes", "faces", "medida_tabela_cm", "medida_tripo_cm",
                                                "medida_cm", "arestas_nao_manifold", "partes", "textura_quebrada",
                                                "alertas", "segundos")})
    except Exception as e:  # noqa
        import traceback
        traceback.print_exc()
        erros.append([f, repr(e)[:300]])
        P("ERRO", n, repr(e)[:300])
feitas = {r["peca"].lower() for r in resumo}
faltam = sorted(K.chave(b, v) for b, v, _ in K.pecas() if K.chave(b, v).lower() not in feitas)
os.makedirs(OUT, exist_ok=True)
json.dump({"pecas": resumo, "erros": erros, "glb_com_nome_fora_da_tabela": ignorados, "faltam_gerar": faltam},
          open(os.path.join(OUT, "_resumo.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
if ignorados:
    P("nomes fora da tabela (ignorados):", ", ".join(ignorados))
P("FIM", len(resumo), "peças |", sum(1 for r in resumo if r["alertas"]), "com alerta |", len(erros), "erros |",
  len(faltam), "ainda sem GLB")
