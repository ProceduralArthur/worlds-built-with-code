"""Vídeo 13: medida nova de "textura quebrada" (o defeito que o bl_kit_limpa.py do vídeo 12 NÃO pegou).

Caso real que a originou: ArmacaoCovo_Gasta. A versão 4K saiu boa; a versão Ultra 8K saiu preta com riscos brancos
(os revisores do vídeo 12 rejeitaram; o script não deu alerta). Na textura BaseColor da Ultra, quase tudo é preto e o
resto é um retângulo branco: a malha lê a cor em lugares onde não há pintura.

A medida: a cor que a MALHA realmente mostra. Para cada triângulo da malha limpa, lê-se o pixel da BaseColor no
centro do triângulo no mapa UV, com peso pela área 3D do triângulo. Depois:
    escuro   = fração da superfície com luma < 0,04 (preto quase puro)
    estourado = fração com luma > 0,96 (branco quase puro)
    extremos = escuro + estourado
Madeira, ferro e corda de verdade quase nunca ficam em preto ou branco puros. Limite do alerta: LIMITE_EXTREMOS
(escolhido no par do covo e conferido nas 130 peças do vídeo 12; ver medidas/textura_quebrada_v12.json).

Funções puras de numpy (medir) + um ajudante para tirar os arrays de um objeto do Blender (arrays_do_blender).
"""
from __future__ import annotations

import numpy as np

LIMITE_EXTREMOS = 0.30   # fração da superfície em preto ou branco puro acima disto -> alerta
L_ESCURO, L_CLARO = 0.04, 0.96


def medir(uv_tri: np.ndarray, area: np.ndarray, img: np.ndarray) -> dict:
    """uv_tri: (n, 3, 2) UVs dos 3 cantos de cada triângulo; area: (n,) área 3D; img: (h, w, 3|4) em 0-1 (sRGB),
    linha 0 = BAIXO da imagem (convenção do Blender)."""
    h, w = img.shape[:2]
    c = uv_tri.mean(axis=1)
    u = np.mod(c[:, 0], 1.0)
    v = np.mod(c[:, 1], 1.0)
    x = np.clip((u * w).astype(np.int64), 0, w - 1)
    y = np.clip((v * h).astype(np.int64), 0, h - 1)
    rgb = img[y, x, :3]
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722])
    p = area / max(float(area.sum()), 1e-12)
    escuro = float(p[luma < L_ESCURO].sum())
    claro = float(p[luma > L_CLARO].sum())
    # quanto da IMAGEM é preto puro (fundo do atlas), para comparar com o que a malha mostra
    sub = img[::4, ::4, :3] @ np.array([0.2126, 0.7152, 0.0722])
    return {"escuro": round(escuro, 4), "estourado": round(claro, 4), "extremos": round(escuro + claro, 4),
            "luma_media_superficie": round(float((p * luma).sum()), 4),
            "imagem_preta": round(float((sub < L_ESCURO).mean()), 4),
            "alerta": (escuro + claro) > LIMITE_EXTREMOS}


def arrays_do_blender(o, caminho_png: str):
    """(uv_tri, area, img) de um objeto de malha do Blender e da PNG da BaseColor. Só roda dentro do Blender."""
    import bpy
    me = o.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    loops = np.empty(n * 3, np.int64)
    me.loop_triangles.foreach_get("loops", loops)
    area = np.empty(n, np.float64)
    me.loop_triangles.foreach_get("area", area)
    uvl = me.uv_layers.active.data
    uv = np.empty(len(uvl) * 2, np.float64)
    uvl.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)[loops].reshape(n, 3, 2)
    im = bpy.data.images.load(caminho_png, check_existing=False)
    im.colorspace_settings.name = "Non-Color"   # valores como estão no arquivo (sRGB 0-1), sem conversão
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return uv, area, px.reshape(h, w, 4)
