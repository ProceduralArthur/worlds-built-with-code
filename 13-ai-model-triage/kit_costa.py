"""Vídeo 13: tabela do KIT DE COSTA (14 peças do Tripo de 17/12/2026), no mesmo formato do kit_tabela.py do vídeo 12.

Python puro (sem bpy). Quem usa: bl_kit_limpa.py e bl_kit_foto_grupo.py DESTA pasta (cópias adaptadas).

Medidas-alvo em cm (X comprimento, Y profundidade, Z altura), escritas pelo assistente de IA do Arthur ANTES da
limpeza, a partir de medidas comuns do objeto real (ex.: palete europeu 120 x 80 x 14,4; tambor de 200 l ~57 x 85;
galão de 20 l 47 x 34 x 16,5). Os prompts do Tripo não pediam medida.
Todas em modo "uniforme": nenhuma peça é esticada; o desvio de cada eixo vira alerta no manifest.
"""


def B(nome, arquivo, obj, cm, pivo="base", tex=1024, nota="", en=""):
    return {"nome": nome, "arquivo": arquivo, "obj": obj, "cm": cm, "modo": "uniforme", "pivo": pivo,
            "ultra": False, "tex": tex, "nota": nota, "grupo": "costa", "en": en}


BLOCOS = [
    B("BarcoRemo", "01_barco_remo", "small old wooden rowboat", (300, 120, 55), tex=2048, en="Rowboat"),
    B("Remo", "02_remo", "old wooden boat oar", (220, 16, 4), pivo="ponta", nota="mesma medida do Remo do vídeo 12", en="Oar"),
    B("Barril", "03_barril", "old wooden barrel", (56, 56, 85), en="Barrel"),
    B("RoloCorda", "04_rolo_corda", "hemp mooring rope coiled flat", (60, 60, 15), en="Rope coil"),
    B("Lampiao", "05_lampiao", "kerosene hurricane lantern", (20, 18, 30), tex=1024, en="Lantern"),
    B("CarrinhoMao", "06_carrinho_mao", "old wooden wheelbarrow", (150, 65, 60), tex=2048, en="Wheelbarrow"),
    B("Galao", "07_galao", "dented metal jerrycan", (34, 17, 47), en="Jerrycan"),
    B("Bau", "08_bau", "old wooden sea chest", (90, 50, 50), tex=2048, en="Sea chest"),
    B("Palete", "09_palete", "weathered wooden pallet", (120, 80, 14), tex=2048, en="Pallet"),
    B("Tambor", "10_tambor", "rusty 200 l oil drum", (57, 57, 85), en="Oil drum"),
    B("Banco", "11_banco", "bench of thick planks", (150, 35, 45), en="Bench"),
    B("CaixoteCarga", "12_caixote_carga", "large wooden cargo crate", (120, 80, 80), tex=2048, en="Cargo crate"),
    B("PedacoCasco", "13_pedaco_casco", "broken boat hull piece", (200, 80, 60), tex=2048, en="Hull piece"),
    B("Lenha", "14_lenha", "small pile of split firewood", (80, 50, 40), nota="2K sem PBR no Tripo", en="Firewood"),
]
POR_ARQUIVO = {b["arquivo"].lower(): b for b in BLOCOS}
GRUPOS = {"costa": "Costa"}


def ultra(bloco, var=""):
    return False


def chave(bloco, var=""):
    return bloco["nome"]


def nome_sm(bloco, var=""):
    return f"SM_Costa_{bloco['nome']}"


def pecas():
    return [(b, "", 1) for b in BLOCOS]
