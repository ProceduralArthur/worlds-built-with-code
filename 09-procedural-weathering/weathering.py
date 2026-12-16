# weathering.py - Worlds built with code, episode 09 (Procedural Arthur)
# Written by an AI coding agent (Claude Code) in one recorded session in Blender 4.4; see README.md.
# MIT License, Copyright (c) 2026 Procedural Arthur (full text in LICENSE at the repository root).
# The code only: the Seed character and its model are not included and not under MIT (see NOTICE.md).
"""weathering.py: two years outdoors for Seed. Procedural only, Cycles.

Builds M_Seed_Worn as a fresh copy of M_Seed_Clean (the clean material is never edited), adds procedural masks
(curvature, ambient occlusion, gravity/up-facing, world-Z streaks, breakup noise) and wear layers on top of the
existing texture, and assigns it to every object that used the clean (or an older worn) material.
Running it twice gives the same result: the worn material is deleted and rebuilt from the clean one each time.

    blender -b your_scene.blend --python weathering.py -- [WEAR=1.0] [layers=edge,grime,dust,rust,scratch,rough]
        [debug=<mask>]
    (in the open Blender: Scripting tab > Open > Run Script, with the defaults below)

debug=<mask> shows one mask as a black/white emission on the whole drone:
    edge cavity top streak noise metal chip primer rust grime dust scratch rough glass
"""
import ast
import sys

import bpy

# ------------------------------------------------------------------------------------------- parameters
WEAR = 1.0                 # global strength: 0 = clean look, 1 = the chosen look
SEED = 3.0                 # moves every noise pattern (different "copy" of the same wear)
LAYERS = "edge,grime,dust,rust,scratch,rough"   # wear layers to build (in this order)
DEBUG = ""                 # mask name to show as emission ("" = normal shading)

# masks (scene units are metres; Seed is ~1 m wide)
EDGE_RADIUS = 0.015        # bevel radius for the curvature trick (Tripo mesh is smooth: 6 mm was too faint)
EDGE_GAIN = 14.0           # curvature (1 - dot(bevel N, N)) multiplier
EDGE_AO_DIST = 0.03        # AO distance used to tell convex edges (open) from concave creases
EDGE_OPEN = (0.7, 0.95)    # AO range mapped to 0..1 "openness" (concave = occluded = no edge wear)
CAVITY_DIST = 0.08         # AO distance for grime in crevices
CAVITY_LO, CAVITY_HI = 0.55, 0.97   # AO values mapped to full grime .. no grime
TOP_LO, TOP_HI = 0.3, 0.9           # world normal Z mapped to no dust .. full dust (0.15 spread it on walls)
NOISE_SCALE = 5.0          # big breakup noise (object space)
FINE_SCALE = 130.0         # fine breakup noise for jagged chip borders (55 gave soft, blurry outlines)
STREAK_SCALE = (160.0, 160.0, 5.0)  # rain-streak noise, stretched along Z (thin vertical lines)
STREAK_LINES = (0.5, 0.64)          # noise range -> line mask
DRIP_SPOT_SCALE = 18.0     # rust spots that bleed downwards
DRIP_SPOT = (0.64, 0.72)   # noise range -> spot mask
DRIP_STEPS = (0.008, 0.02, 0.035, 0.055, 0.08, 0.11)   # how far above a point we look for a rust spot (m)

# layers
CHIP_NOISE_RANGE = (0.35, 0.65)    # breakup noise range stretched to -0.5..0.5 for chip borders
CHIP_NOISE = 1.2                   # how much the noise moves the chip border
CHIP_PRIMER = (0.24, 0.28)         # chip value range where paint turns to primer (narrow = crisp flake border)
CHIP_METAL = (0.50, 0.54)          # chip value range where primer turns to bare metal
IMPACT_SCALE = 45.0                # sparse small impact chips on open faces (stones, bumps)
IMPACT_RANGE = (0.70, 0.73)
IMPACT_GAIN = 0.55
PRIMER_COL = (0.16, 0.14, 0.12)    # dark grey-brown primer
METAL_COL = (0.48, 0.46, 0.43)     # steel
GRIME_COL = (0.035, 0.026, 0.018)
GRIME_MAX = 0.85
DUST_COL = (0.30, 0.27, 0.21)      # (0.50, 0.45, 0.37) washed the orange out to pale pink and added "hot" pixels
DUST_MAX = 0.65
DUST_PATCH = (0.45, 0.62)          # breakup noise range -> dust patches
DUST_SPECK_SCALE = 350.0           # grains
RUST_DARK = (0.14, 0.04, 0.015)
RUST_LIGHT = (0.40, 0.15, 0.04)
RUST_MAX = 0.9
RUST_PARTS = (0.3, 0.45)           # rust noise range on the grey metal parts (0.5-0.62 left them almost clean)
STREAK_MAX = 0.8
SCRATCH_SCALE = 6.0                # stroke length ~ 1/SCRATCH_SCALE m, width ~ 1/(25*SCRATCH_SCALE) m
SCRATCH_BAND = (0.66, 0.71)        # noise band kept as strokes
SCRATCH_COL = (0.62, 0.50, 0.42)   # scratches show lighter, chalky paint / primer
SCRATCH_MAX = 0.8
PAINT_ROUGH_ADD = 0.28             # aged paint loses its gloss
PAINT_ROUGH_VAR = 0.18             # ... unevenly
ROUGH_PRIMER, ROUGH_METAL, ROUGH_RUST, ROUGH_GRIME, ROUGH_DUST, ROUGH_SCRATCH = 0.6, 0.3, 0.85, 0.75, 0.92, 0.5
FILM_MAX = 0.55                    # overall dirt film / sun-fade mottling (part of the grime layer)
FILM_COL = (0.62, 0.56, 0.47)      # multiplied in: darker and a bit warmer, not a new colour
FILM_SCALES = (35.0, 150.0)        # coarse blotches, fine 4-10 mm grain (what the camera resolves at CAM_HERO)
SPATTER_SCALE = 220.0              # mud specks thrown up from the ground, mostly on lower and side surfaces
SPATTER_RANGE = (0.685, 0.71)      # (0.66, 0.70) read as an even polka-dot pattern in CAM_MACRO
SPATTER_COL = (0.05, 0.04, 0.03)
PIT_SCALE, PIT_AMP = 90.0, 0.25    # paint pitting in the bump (rough layer)
BUMP_DIST = 0.0015
BUMP_STRENGTH = 0.6

CLEAN, WORN = "M_Seed_Clean", "M_Seed_Worn"


def read_args():
    g = globals()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for a in argv:
        if "=" not in a:
            continue
        k, v = a.split("=", 1)
        if k.isupper() and k in g and k not in ("LAYERS", "DEBUG", "CLEAN", "WORN"):
            g[k] = ast.literal_eval(v)          # any numeric parameter, e.g. EDGE_GAIN=12 CHIP_METAL=(0.7,0.8)
        elif k in ("layers", "LAYERS"):
            g["LAYERS"] = v
        elif k in ("debug", "DEBUG"):
            g["DEBUG"] = v


# ------------------------------------------------------------------------------------------- node helpers
class Tree:
    def __init__(self, nt):
        self.nt = nt
        self.x = 1200
        self.y = 0

    def node(self, kind, frame=None, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (self.x, self.y)
        self.y -= 160
        if self.y < -4000:
            self.y, self.x = 0, self.x + 260
        if frame is not None:
            n.parent = frame
        return n

    def link(self, src, dst):
        if isinstance(src, (int, float)):
            dst.default_value = src
        elif isinstance(src, tuple):
            n = len(dst.default_value)
            dst.default_value = src[:n] if len(src) >= n else (*src, 1.0)
        else:
            self.nt.links.new(src, dst)

    def math(self, op, a, b=0.0, clamp=False, f=None):
        n = self.node("ShaderNodeMath", f, operation=op, use_clamp=clamp)
        self.link(a, n.inputs[0])
        self.link(b, n.inputs[1])
        return n.outputs[0]

    def mrange(self, v, fmin, fmax, tmin=0.0, tmax=1.0, smooth=False, f=None):
        n = self.node("ShaderNodeMapRange", f, clamp=True)
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        self.link(v, n.inputs[0])
        for i, x in zip((1, 2, 3, 4), (fmin, fmax, tmin, tmax)):
            self.link(x, n.inputs[i])
        return n.outputs[0]

    def mixf(self, fac, a, b, f=None):
        n = self.node("ShaderNodeMix", f, data_type="FLOAT", clamp_factor=True)
        self.link(fac, n.inputs[0])
        self.link(a, n.inputs[2])
        self.link(b, n.inputs[3])
        return n.outputs[0]

    def mixc(self, fac, a, b, blend="MIX", f=None):
        n = self.node("ShaderNodeMix", f, data_type="RGBA", blend_type=blend, clamp_factor=True)
        self.link(fac, n.inputs[0])
        self.link(a, n.inputs[6])
        self.link(b, n.inputs[7])
        return n.outputs[2]

    def vmath(self, op, a, b=None, f=None):
        n = self.node("ShaderNodeVectorMath", f, operation=op)
        self.link(a, n.inputs[0])
        if b is not None:
            self.link(b, n.inputs[1])
        return n.outputs[1] if op == "DOT_PRODUCT" else n.outputs[0]

    def noise(self, vec, scale, detail=4.0, rough=0.55, distort=0.0, f=None):
        n = self.node("ShaderNodeTexNoise", f, noise_dimensions="3D")
        self.link(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distort
        return n.outputs["Fac"]

    def frame(self, label):
        fr = self.nt.nodes.new("NodeFrame")
        fr.label = label
        return fr


# ------------------------------------------------------------------------------------------- build
def fresh_material():
    clean = bpy.data.materials[CLEAN]
    # collect the target slots BEFORE deleting the old worn material (removing it empties its slots).
    # Seed's meshes are the objects whose name is in the Seed hierarchy; empty slots there are also refilled.
    seed_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Ground"]
    slots = [s for o in seed_meshes for s in o.material_slots
             if s.material is None or s.material.name in (CLEAN, WORN)]
    old = bpy.data.materials.get(WORN)
    if old is not None:
        bpy.data.materials.remove(old)
    worn = clean.copy()
    worn.name = WORN
    worn.use_fake_user = False
    for s in slots:
        s.material = worn
    n_slots = len(slots)
    # the sprout is a plant, not painted metal: no chips/rust/scratches there (object property, read in the shader)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.material_slots and o.material_slots[0].material == worn:
            o["wear_skip"] = 1.0 if o.name == "Broto" else 0.0
    return worn, n_slots


def build():
    worn, n_slots = fresh_material()
    nt = worn.node_tree
    T = Tree(nt)
    N = nt.nodes
    bsdf = N["BSDF - Pré-fundamentado"]
    out = N["Saída de material"]
    base_col = N["Misturar"].outputs[2]       # clean base colour (texture or attribute)
    rough0 = N["Misturar.001"].outputs[0]      # clean roughness
    metal0 = N["Misturar.002"].outputs[0]      # clean metallic
    nmap = N["Mapa para normais"].outputs[0]   # clean normal (normal map)
    layers = [s.strip() for s in LAYERS.split(",") if s.strip()]

    # ---------------- shared inputs
    fr = T.frame("inputs")
    tc = T.node("ShaderNodeTexCoord", fr)
    geo = T.node("ShaderNodeNewGeometry", fr)
    p = T.vmath("ADD", tc.outputs["Object"], (SEED * 17.31, SEED * 5.77, SEED * 11.13), f=fr)
    skip = T.node("ShaderNodeAttribute", fr, attribute_type="OBJECT", attribute_name="wear_skip").outputs["Fac"]
    paintable = T.math("SUBTRACT", 1.0, skip, clamp=True, f=fr)
    hsv = T.node("ShaderNodeSeparateColor", fr, mode="HSV")
    T.link(base_col, hsv.inputs[0])
    sat, val = hsv.outputs[1], hsv.outputs[2]

    masks = {}
    # ---------------- edge (convex curvature): bevel normal vs. true normal, gated by open (unoccluded) AO
    fr = T.frame("mask: edge")
    bev = T.node("ShaderNodeBevel", fr, samples=8)
    bev.inputs["Radius"].default_value = EDGE_RADIUS
    curv = T.math("SUBTRACT", 1.0, T.vmath("DOT_PRODUCT", bev.outputs[0], geo.outputs["Normal"], f=fr), f=fr)
    curv = T.math("MULTIPLY", curv, EDGE_GAIN, clamp=True, f=fr)
    ao_e = T.node("ShaderNodeAmbientOcclusion", fr, samples=8, only_local=True)
    ao_e.inputs["Distance"].default_value = EDGE_AO_DIST
    openness = T.mrange(ao_e.outputs["AO"], *EDGE_OPEN, f=fr)
    masks["edge"] = T.math("MULTIPLY", curv, openness, f=fr)

    # ---------------- cavity (grime): ambient occlusion, all objects (neighbours trap dirt too)
    fr = T.frame("mask: cavity")
    ao_c = T.node("ShaderNodeAmbientOcclusion", fr, samples=16, only_local=False)
    ao_c.inputs["Distance"].default_value = CAVITY_DIST
    masks["cavity"] = T.mrange(ao_c.outputs["AO"], CAVITY_HI, CAVITY_LO, smooth=True, f=fr)

    # ---------------- top (dust): world normal Z
    fr = T.frame("mask: top")
    nz = T.node("ShaderNodeSeparateXYZ", fr)
    T.link(geo.outputs["Normal"], nz.inputs[0])
    masks["top"] = T.mrange(nz.outputs[2], TOP_LO, TOP_HI, smooth=True, f=fr)
    side = T.mrange(T.math("ABSOLUTE", nz.outputs[2], f=fr), 0.85, 0.3, f=fr)   # vertical-ish walls
    under = T.mrange(nz.outputs[2], -0.2, -0.8, f=fr)                           # facing down

    # ---------------- breakup noise
    fr = T.frame("mask: noise")
    big = T.noise(p, NOISE_SCALE, 5.0, 0.55, f=fr)
    fine = T.noise(p, FINE_SCALE, 8.0, 0.65, f=fr)
    masks["noise"] = T.math("ADD", T.math("MULTIPLY", big, 0.65, f=fr), T.math("MULTIPLY", fine, 0.35, f=fr), f=fr)
    nb = masks["noise"]

    # ---------------- streaks: rust spots above this point bleed down along world Z, broken into thin lines
    fr = T.frame("mask: streak")
    lines_v = T.vmath("MULTIPLY", p, STREAK_SCALE, f=fr)
    lines = T.mrange(T.noise(lines_v, 1.0, 3.0, 0.5, f=fr), *STREAK_LINES, f=fr)
    drip = None
    for k, dz in enumerate(DRIP_STEPS):
        q = T.vmath("ADD", p, (0.0, 0.0, dz), f=fr)
        spot = T.mrange(T.noise(q, DRIP_SPOT_SCALE, 2.0, 0.5, f=fr), *DRIP_SPOT, f=fr)
        spot = T.math("MULTIPLY", spot, 1.0 - 0.12 * k, f=fr)     # fades as it runs down
        drip = spot if drip is None else T.math("MAXIMUM", drip, spot, f=fr)
    streak = T.math("MULTIPLY", drip, lines, f=fr)
    streak = T.math("MULTIPLY", streak, T.math("ADD", side, under, clamp=True, f=fr), f=fr)
    masks["streak"] = T.math("MULTIPLY", streak, paintable, f=fr)
    masks["spot"] = T.mrange(T.noise(p, DRIP_SPOT_SCALE, 2.0, 0.5, f=fr), *DRIP_SPOT, f=fr)

    # ---------------- glass (eye screen: very dark, unsaturated texture) and grey "metal" parts (staples, bolts)
    fr = T.frame("mask: glass / metal parts")
    # thresholds are LINEAR values (texture clusters measured in scripts/tex_hsv.py and checked in debug renders):
    # eye glass = grey, v 0.02-0.07; staples/stitches = darker grey, v < 0.018 (they look light only by reflection)
    lowsat = T.mrange(sat, 0.5, 0.38, f=fr)
    glass = T.math("MULTIPLY", T.mrange(val, 0.015, 0.02, f=fr), T.mrange(val, 0.09, 0.07, f=fr), f=fr)
    masks["glass"] = T.math("MULTIPLY", glass, lowsat, f=fr)
    grey = T.math("MULTIPLY", T.mrange(val, 0.019, 0.014, f=fr), lowsat, f=fr)
    masks["metal"] = T.math("MULTIPLY", grey, paintable, f=fr)
    no_glass = T.math("SUBTRACT", 1.0, masks["glass"], clamp=True, f=fr)
    wearable = T.math("MULTIPLY", no_glass, paintable, f=fr)

    # ---------------- chip value: edge + noise -> primer, then bare metal
    fr = T.frame("mask: chip")
    brk = T.mrange(nb, *CHIP_NOISE_RANGE, -0.5, 0.5, f=fr)      # stretched noise, -0.5..0.5
    # noise only moves the border NEAR edges (x0.25 on open faces), so open faces chip only by impacts.
    # (Without this gate the noise alone crossed the primer threshold: primer stains on the open sphere top.)
    near = T.mrange(masks["edge"], 0.0, 0.3, 0.25, 1.0, f=fr)
    chip = T.math("ADD", masks["edge"], T.math("MULTIPLY", T.math("MULTIPLY", brk, CHIP_NOISE, f=fr), near, f=fr), f=fr)
    impact = T.mrange(T.noise(p, IMPACT_SCALE, 8.0, 0.7, f=fr), *IMPACT_RANGE, f=fr)
    impact = T.math("MULTIPLY", impact, T.math("SUBTRACT", 1.0, masks["cavity"], f=fr), f=fr)  # stones hit open faces
    chip = T.math("ADD", chip, T.math("MULTIPLY", impact, IMPACT_GAIN, f=fr), f=fr)
    chip = T.math("MULTIPLY", chip, T.math("MULTIPLY", wearable, WEAR, f=fr), f=fr)
    primer = T.mrange(chip, *CHIP_PRIMER, f=fr)
    bare = T.mrange(chip, *CHIP_METAL, f=fr)
    masks["chip"], masks["primer"] = bare, primer

    # ---------------- layers
    col, rough, metal = base_col, rough0, metal0
    height = None

    def add_h(h, k):
        nonlocal height
        h = T.math("MULTIPLY", h, k)
        height = h if height is None else T.math("ADD", height, h)

    if "edge" in layers:
        fr = T.frame("layer: edge wear")
        col = T.mixc(primer, col, PRIMER_COL, f=fr)
        col = T.mixc(bare, col, METAL_COL, f=fr)
        rough = T.mixf(primer, rough, ROUGH_PRIMER, f=fr)
        rough = T.mixf(bare, rough, ROUGH_METAL, f=fr)
        metal = T.mixf(bare, metal, 1.0, f=fr)
        add_h(primer, -0.35)
        add_h(bare, -0.25)

    rust = None
    if "rust" in layers:
        fr = T.frame("layer: rust")
        rn = T.noise(p, 30.0, 6.0, 0.7, f=fr)
        # bare metal rusts (most of it), grey metal parts get rust spots, and streaks run down from spots
        r_bare = T.math("MULTIPLY", bare, T.mrange(rn, 0.35, 0.6, f=fr), f=fr)
        r_parts = T.math("MULTIPLY", masks["metal"], T.mrange(rn, *RUST_PARTS, f=fr), f=fr)
        r_spot = T.math("MULTIPLY", T.math("MULTIPLY", masks["spot"], primer, f=fr), wearable, f=fr)
        rust = T.math("MAXIMUM", T.math("MAXIMUM", r_bare, r_parts, f=fr), r_spot, f=fr)
        rust = T.math("MULTIPLY", rust, RUST_MAX * WEAR, f=fr)
        rcol = T.mixc(T.mrange(rn, 0.35, 0.65, f=fr), RUST_DARK, RUST_LIGHT, f=fr)
        col = T.mixc(rust, col, rcol, f=fr)
        st = T.math("MULTIPLY", masks["streak"], STREAK_MAX * WEAR, f=fr)
        col = T.mixc(st, col, RUST_DARK, blend="MULTIPLY", f=fr)
        col = T.mixc(T.math("MULTIPLY", st, 0.5, f=fr), col, rcol, f=fr)
        rough = T.mixf(T.math("MAXIMUM", rust, st, f=fr), rough, ROUGH_RUST, f=fr)
        metal = T.mixf(rust, metal, 0.0, f=fr)
        add_h(T.math("MULTIPLY", rust, rn, f=fr), 0.5)
        masks["rust"] = T.math("MAXIMUM", rust, st, f=fr)

    if "scratch" in layers:
        fr = T.frame("layer: scratches")
        # short thin strokes: noise squeezed hard along one axis gives long thin ridges; a narrow band of high
        # values keeps only short segments. Two orientations (horizontal rub marks + vertical scrapes).
        # (A Voronoi edge network was tried first: it read as a crackle of polygons in CAM_MACRO.)
        s_h = T.mrange(T.noise(T.vmath("MULTIPLY", p, (SCRATCH_SCALE, SCRATCH_SCALE, 25 * SCRATCH_SCALE), f=fr),
                               1.0, 2.0, 0.5, f=fr), *SCRATCH_BAND, f=fr)
        s_v = T.mrange(T.noise(T.vmath("MULTIPLY", p, (25 * SCRATCH_SCALE, SCRATCH_SCALE, SCRATCH_SCALE), f=fr),
                               1.0, 2.0, 0.5, f=fr), *SCRATCH_BAND, f=fr)
        line = T.math("MAXIMUM", s_h, T.math("MULTIPLY", s_v, 0.7, f=fr), f=fr)
        sparse = T.mrange(T.noise(p, 9.0, 3.0, 0.5, f=fr), 0.5, 0.62, f=fr)
        sc = T.math("MULTIPLY", T.math("MULTIPLY", line, sparse, f=fr), wearable, f=fr)
        sc = T.math("MULTIPLY", sc, T.math("SUBTRACT", 1.0, masks["cavity"], f=fr), f=fr)
        sc = T.math("MULTIPLY", sc, SCRATCH_MAX * WEAR, f=fr)
        col = T.mixc(sc, col, SCRATCH_COL, f=fr)
        rough = T.mixf(sc, rough, ROUGH_SCRATCH, f=fr)
        add_h(sc, -0.3)
        masks["scratch"] = sc

    if "grime" in layers:
        fr = T.frame("layer: grime")
        g = T.math("MULTIPLY", masks["cavity"], T.mrange(nb, 0.25, 0.65, 0.35, 1.0, f=fr), f=fr)
        g = T.math("ADD", g, T.math("MULTIPLY", under, 0.25, f=fr), clamp=True, f=fr)       # dirt sticks under
        g = T.math("MULTIPLY", g, GRIME_MAX * WEAR, f=fr)
        col = T.mixc(g, col, GRIME_COL, f=fr)
        rough = T.mixf(g, rough, ROUGH_GRIME, f=fr)
        # film: the whole machine is a bit dirty and sun-faded, unevenly, with a fine grain
        f1 = T.mrange(T.noise(p, FILM_SCALES[0], 4.0, 0.6, f=fr), 0.35, 0.7, f=fr)
        f2 = T.mrange(T.noise(p, FILM_SCALES[1], 4.0, 0.7, f=fr), 0.3, 0.7, f=fr)
        film = T.math("MULTIPLY", T.math("ADD", f1, f2, f=fr), 0.5 * FILM_MAX * WEAR, f=fr)
        film = T.math("MULTIPLY", film, no_glass, f=fr)
        col = T.mixc(film, col, T.mixc(1.0, col, FILM_COL, blend="MULTIPLY", f=fr), f=fr)
        # spatter: dark specks, more on surfaces that face sideways/down (thrown up from the ground)
        sp = T.mrange(T.noise(p, SPATTER_SCALE, 2.0, 0.5, f=fr), *SPATTER_RANGE, f=fr)
        sp = T.math("MULTIPLY", sp, T.math("ADD", 0.25, T.math("MULTIPLY", T.math("ADD", side, under, f=fr),
                                                               0.75, f=fr), clamp=True, f=fr), f=fr)
        sp = T.math("MULTIPLY", sp, T.math("MULTIPLY", no_glass, 0.85 * WEAR, f=fr), f=fr)
        col = T.mixc(sp, col, SPATTER_COL, f=fr)
        rough = T.mixf(sp, rough, ROUGH_GRIME, f=fr)
        masks["grime"] = T.math("MAXIMUM", g, T.math("MAXIMUM", film, sp, f=fr), f=fr)

    if "dust" in layers:
        fr = T.frame("layer: dust")
        d = T.math("MULTIPLY", masks["top"], T.mrange(nb, *DUST_PATCH, 0.15, 1.0, f=fr), f=fr)
        d = T.math("MULTIPLY", d, T.mrange(masks["edge"], 0.6, 0.1, f=fr), f=fr)            # wiped off edges
        speck = T.mrange(T.noise(p, DUST_SPECK_SCALE, 2.0, 0.5, f=fr), 0.45, 0.65, 0.6, 1.0, f=fr)
        d = T.math("MULTIPLY", d, speck, f=fr)                                               # grainy, not a fog
        d = T.math("MULTIPLY", d, DUST_MAX * WEAR, f=fr)
        col = T.mixc(d, col, DUST_COL, f=fr)
        rough = T.mixf(d, rough, ROUGH_DUST, f=fr)
        metal = T.mixf(d, metal, 0.0, f=fr)
        masks["dust"] = d

    if "rough" in layers:
        fr = T.frame("layer: roughness variation")
        # aged paint: whole surface loses gloss unevenly; wear layers above already set their own roughness
        rv = T.noise(p, 12.0, 6.0, 0.6, f=fr)
        lift = T.math("ADD", PAINT_ROUGH_ADD, T.math("MULTIPLY", T.math("SUBTRACT", rv, 0.5, f=fr),
                                                      PAINT_ROUGH_VAR * 2, f=fr), f=fr)
        lift = T.math("MULTIPLY", T.math("MULTIPLY", lift, wearable, f=fr), WEAR, f=fr)
        keep = T.math("SUBTRACT", 1.0, T.math("MAXIMUM", primer, bare, f=fr), clamp=True, f=fr)  # chips keep theirs
        rough = T.math("ADD", rough, T.math("MULTIPLY", lift, keep, f=fr), clamp=True, f=fr)
        add_h(T.math("MULTIPLY", T.noise(p, PIT_SCALE, 6.0, 0.7, f=fr), wearable, f=fr), PIT_AMP)  # pitting
    masks["rough"] = rough

    # ---------------- outputs
    T.link(col, bsdf.inputs["Base Color"])
    T.link(rough, bsdf.inputs["Roughness"])
    T.link(metal, bsdf.inputs["Metallic"])
    if height is not None:
        bump = T.node("ShaderNodeBump")
        bump.inputs["Strength"].default_value = BUMP_STRENGTH * min(WEAR, 1.0)
        bump.inputs["Distance"].default_value = BUMP_DIST
        T.link(height, bump.inputs["Height"])
        T.link(nmap, bump.inputs["Normal"])
        T.link(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if DEBUG:
        if DEBUG not in masks:
            raise SystemExit(f"debug mask '{DEBUG}' unknown; have {sorted(masks)} (some need their layer)")
        em = T.node("ShaderNodeEmission")
        T.link(masks[DEBUG], em.inputs["Color"])
        em.inputs["Strength"].default_value = 1.0
        T.link(em.outputs[0], out.inputs["Surface"])

    print(f"WEATHERING ok: {WORN} rebuilt from {CLEAN}, {n_slots} slots, {len(nt.nodes)} nodes, "
          f"WEAR={WEAR} layers={layers} debug={DEBUG or '-'}")


read_args()
build()
