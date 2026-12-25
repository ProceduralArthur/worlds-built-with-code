"""(Blender 4.4 -b) Vídeo 13: CÓPIA ADAPTADA do bl_kit_foto_grupo.py do vídeo 12 (o original não muda).
Mudou só: tabela kit_costa.py, nome SM_Costa_<Peça>.glb e, em <grupo>, uma LISTA de peças separadas por vírgula
(ex.: Barril,Bau,Tambor) para fotografar só as aprovadas.

Texto original (vídeo 12): foto de grupo do kit (folha de contato 1920x1080, peças lado a lado na escala real).

    blender -b -P bl_kit_foto_grupo.py -- <pasta_kit_limpo> <saida.png> <grupo|pasta> [titulo] [--amostras N]

<grupo>: pier, cabana, pesca (kit_tabela.GRUPOS) ou todos -> usa <kit_limpo>/<Peça>/SM_Kit_<Peça>.glb na ordem da tabela.
Se <grupo> for "pasta": usa todos os .glb soltos de <pasta_kit_limpo> (modelos antigos), em ordem alfabética.
Fundo neutro, chão com sombra, luz suave de estúdio, câmera 3/4 ortográfica, nome embaixo de cada peça. Cycles CPU.
"""
import glob
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_costa as K  # noqa: E402  (v13: era kit_tabela)

argv = sys.argv[sys.argv.index("--") + 1:]
KIT, SAIDA, GRUPO = argv[0], argv[1], argv[2]
TITULO = argv[3] if len(argv) > 3 and not argv[3].startswith("--") else ""
AMOSTRAS = int(argv[argv.index("--amostras") + 1]) if "--amostras" in argv else 48


def P(*a):
    print("FG| " + " ".join(str(x) for x in a), flush=True)


def lista():
    if GRUPO == "pasta":
        return [(os.path.splitext(os.path.basename(f))[0], f) for f in sorted(glob.glob(os.path.join(KIT, "*.glb")))]
    out = []
    lista_ = GRUPO.split(",") if "," in GRUPO else None   # v13: lista de peças
    for b, v, _ in K.pecas():
        if lista_ is not None:
            if K.chave(b, v) not in lista_:
                continue
        elif GRUPO != "todos" and b["grupo"] != GRUPO:
            continue
        ch = K.chave(b, v)
        f = os.path.join(KIT, ch, f"{K.nome_sm(b, v)}.glb")  # v13: SM_Costa_<Peça>.glb
        if os.path.exists(f):
            out.append((b.get("en") or ch, f))  # v13: rótulo em inglês (o vídeo é em inglês)
    return out


def importa(f):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    novos = [o for o in bpy.data.objects if o not in antes]
    malhas = [o for o in novos if o.type == "MESH"]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in malhas for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    raiz = bpy.data.objects.new("raiz", None)
    bpy.context.scene.collection.objects.link(raiz)
    for o in novos:
        if o.parent is None:
            o.parent = raiz
    return raiz, mn, mx


def material(nome, cor, rough=0.8):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    itens = lista()
    if not itens:
        P("nenhuma peça")
        return
    pecas = []
    for nome, f in itens:
        r, mn, mx = importa(f)
        pecas.append([nome, r, mn, mx])
        P("importada", nome, [round(x, 2) for x in (mx - mn)])
    # layout em linhas, maiores primeiro na mesma linha
    gap = 0.25
    larg = [max(mx.x - mn.x, 0.15) for _, _, mn, mx in pecas]
    prof = [max(mx.y - mn.y, 0.15) for _, _, mn, mx in pecas]
    area = sum((w + gap) * (d + 0.5) for w, d in zip(larg, prof))
    alvo = max(max(larg), math.sqrt(area * 2.2))
    # o nome embaixo de cada peça também ocupa largura: a vaga é a maior das duas (sem nomes sobrepostos)
    alt_txt = max(0.08, min(0.26, alvo / 32))
    larg = [max(w, len(p[0]) * alt_txt * 0.6) for w, p in zip(larg, pecas)]
    area = sum((w + gap) * (d + 0.5) for w, d in zip(larg, prof))
    alvo = max(max(larg), math.sqrt(area * 2.2))
    alt = [mx.z - mn.z for _, _, mn, mx in pecas]
    ordem = sorted(range(len(pecas)), key=lambda i: -alt[i])  # altas no fundo, baixas na frente
    linhas, lin, x = [], [], 0.0
    for i in ordem:
        if lin and x + larg[i] > alvo:
            linhas.append(lin)
            lin, x = [], 0.0
        lin.append(i)
        x += larg[i] + gap
    linhas.append(lin)
    y = 0.0
    mat_txt = material("M_Txt", (0.03, 0.03, 0.03), 0.6)
    cam_rot = Euler((math.radians(58), 0, math.radians(28)))
    textos = []
    for k, lin in enumerate(linhas):
        w_lin = sum(larg[i] for i in lin) + gap * (len(lin) - 1)
        x = -w_lin / 2
        d_lin = max(prof[i] for i in lin)
        for i in lin:
            nome, r, mn, mx = pecas[i]
            alvo_c = Vector((x + larg[i] / 2, y - d_lin / 2, 0))
            r.location = alvo_c - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
            bpy.ops.object.text_add(location=(x + larg[i] / 2, y - d_lin - alt_txt * 1.6, 0.002))
            t = bpy.context.active_object
            t.data.body = nome
            t.data.align_x = "CENTER"
            t.data.size = alt_txt
            t.data.materials.append(mat_txt)
            textos.append(t)
            x += larg[i] + gap
        h_frente = max([alt[i] for i in linhas[k + 1]], default=0) if k + 1 < len(linhas) else 0
        y -= d_lin + alt_txt * 3 + gap + h_frente * 1.6
    # chão e luz
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    chao = bpy.context.active_object
    chao.data.materials.append(material("M_Chao", (0.20, 0.20, 0.19), 0.9))
    w = sc.world or bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.55, 0.56, 0.58, 1)
    bg.inputs["Strength"].default_value = 0.3
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(40), math.radians(-15), math.radians(-35)))
    sol = bpy.context.active_object
    sol.data.energy = 2.2
    sol.data.angle = math.radians(12)
    tam = max(alvo, -y) * 1.5
    for loc, e in (((tam, -tam, tam), 1.0), ((-tam, -tam * 0.5, tam * 0.8), 0.5)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        a = bpy.context.active_object
        a.data.size = tam
        a.data.energy = 50 * e * tam * tam
        d = Vector((0, y / 2, 0)) - a.location
        a.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    # câmera ortográfica 3/4, enquadra tudo
    bpy.ops.object.camera_add(rotation=cam_rot)
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    sc.camera = cam
    for t in textos:
        t.rotation_euler = (0, 0, 0)  # alinhado com a fileira, para não invadir a vaga do vizinho
    bpy.context.view_layer.update()
    pts = []
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT") and o != chao:
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    R = cam_rot.to_matrix()
    loc_pts = [R.transposed() @ p for p in pts]
    xs, ys = [p.x for p in loc_pts], [p.y for p in loc_pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    zmax = max(p.z for p in loc_pts)
    asp = 1920 / 1080
    cam.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * asp) * 1.18
    # sobra uma faixa no topo para o título: sobe a câmera e o conteúdo desce
    cam.location = R @ Vector((cx, cy + cam.data.ortho_scale / asp * 0.06, zmax + 50))
    cam.data.clip_end = 500
    if TITULO:
        bpy.ops.object.text_add()
        t = bpy.context.active_object
        t.data.body = TITULO
        t.data.size = cam.data.ortho_scale / 34
        t.data.materials.append(material("M_Titulo", (0.02, 0.02, 0.02), 0.6))
        t.parent = cam
        t.location = (-cam.data.ortho_scale / 2 * 0.96, cam.data.ortho_scale / asp / 2 * 0.86, -1)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = AMOSTRAS
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = SAIDA
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    P("ok", SAIDA, len(pecas))


main()
