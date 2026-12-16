# 09 · Turning a plastic AI model into a worn machine with Python

Video: coming 16 Dec 2026 (Procedural Arthur, Built With Code)

![Before and after, same close-up camera: the glossy plastic look turns matte, with chipped edges, specks and scratches](images/seed_before_after.gif)

*Same close-up camera (CAM_MACRO), Cycles. Before = the clean material; after = `weathering.py`, default settings.*

Seed's 3D model came from an image-to-3D AI, and under real light it looked like a new plastic toy: one soft gloss over
the whole body (roughness 0.12 to 0.27), no metal anywhere, edges as clean as faces. An AI agent (Claude Code) worked on
it for 49 minutes in one recorded session in Blender 4.4 and wrote **one script** that ages it: chipped edges, grime in
the crevices, dust on top, rust, scratches and gloss that varies. Procedural masks only, no painting, no image textures.
This is that script, exactly as the agent left it, with only the changes listed at the end.

| Video | What `weathering.py` does |
|---|---|
| 1:04 The session | Copies the clean material to a fresh `M_Seed_Worn` (the clean one is never edited) and builds the masks in labelled node frames: **edge** (the Bevel-node curvature trick: 1 - dot(bevel normal, normal), gated by a short ambient occlusion so creases don't count), **cavity** (ambient occlusion), **top** (world normal Z, for dust), **streak** (noise stretched along Z, fed by rust spots above the point), breakup **noise**, and colour keys on the texture for the eye glass and the grey staples. `debug=<mask>` shows any mask alone as black and white. |
| | Six layers on top of the existing texture, in this order: edge wear (paint -> dark primer -> bare metal), rust (on bare metal, on the grey parts, and streaks running down), scratches (short strokes from squeezed noise), grime (cavities, a dirt/sun-fade film, mud spatter), dust (on top, wiped off the edges) and roughness variation (aged paint loses its gloss unevenly), plus a light bump. |
| 3:50 Before and after | One global `WEAR` (0 = clean, 1 = the chosen look). Running the script twice gives the same material (it is deleted and rebuilt from the clean one each time). |

Result in the session (the agent's own measurements, main camera): 44% of the drone's pixels changed, 89% of the orange
paint still reads as orange, rust 3%, bright glare from 6.45% to 3.37% of the drone (target 3.22%, just missed). The
fine-detail target (1.5x the clean render) was missed: 0.96x. Part of that was a bad ruler in our plan (half of the clean
render's fine detail was outlines and glossy highlights, which wear removes), and part a real miss: away from the
outlines detail rose only 12%, because the wear has no real relief (it is all in the shader).

What is not here: Seed's model and scene (the channel's character, see [NOTICE.md](../NOTICE.md)), the plan and the
measuring script written before the session, the small bridge that ran code inside the open Blender, and the agent's
one-off inspection scripts.

## Requirements

- **Blender 4.4** (tested on 4.4.3), **Cycles** (the masks use the Bevel and Ambient Occlusion shader nodes, which only
  work in Cycles). Nothing else: only `bpy`. CPU is enough.

## How to run

```
blender -b your_scene.blend --python weathering.py -- WEAR=1.0
blender -b your_scene.blend --python weathering.py -- debug=edge
blender -b your_scene.blend --python weathering.py -- layers=edge,grime,dust WEAR=0.5
```

Options go after `--`: `WEAR=...`, `layers=...` (any of `edge,grime,dust,rust,scratch,rough`), `debug=<mask>` (one of
`edge cavity top streak noise metal chip primer rust grime dust scratch rough glass`; some need their layer), and any
UPPERCASE parameter at the top of the script, e.g. `EDGE_RADIUS=0.02 CHIP_METAL=(0.7,0.8)`. Inside the open Blender,
open the script in the Text Editor and press Run Script (it uses the defaults at the top).

The script only builds the material; render or save afterwards (add a second `--python` with your render script, or
run it in the open Blender and save).

Expected output on Seed's scene:

```
WEATHERING ok: M_Seed_Worn rebuilt from M_Seed_Clean, 17 slots, 231 nodes, WEAR=1.0 layers=['edge', 'grime', 'dust', 'rust', 'scratch', 'rough'] debug=-
```

## Use it on your own model

The script was written for Seed's scene, so it finds things by name:

- the clean material `M_Seed_Clean` (`CLEAN` near the top): put your material's name there;
- six nodes of that material by the names they have in Seed's file (made in a Blender with a Portuguese interface).
  For a material whose Principled BSDF has Base Color, Roughness, Metallic and Normal all **linked** from some node
  (a texture, an RGB or Value node, a Normal Map node), replace the six lines at the start of `build()`
  (`bsdf = N["BSDF - Pré-fundamentado"]` ... `nmap = N["Mapa para normais"].outputs[0]`) with:

```python
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    base_col = bsdf.inputs["Base Color"].links[0].from_socket
    rough0 = bsdf.inputs["Roughness"].links[0].from_socket
    metal0 = bsdf.inputs["Metallic"].links[0].from_socket
    nmap = bsdf.inputs["Normal"].links[0].from_socket
```

- every mesh object except one named `Ground` that uses the clean material gets the worn one, and so does any empty
  material slot on those objects (anywhere in the file); an object named `Broto` (Seed's sprout, a plant) gets no
  chips, rust or scratches.

Then check the masks with `debug=edge`, `debug=cavity` and so on before looking at the full result. The distances are
in metres for a ~1 m object (`EDGE_RADIUS` 15 mm, cavity AO 8 cm, noise scales): scale them with your object.

**Save tip:** after the script runs, the clean material has no users, and Blender drops data with no users when it
saves. The session's saved file lost `M_Seed_Clean` that way, and running the script on it again fails
(`key "M_Seed_Clean" not found`). Give the clean material a fake user (the shield icon, or
`bpy.data.materials["M_Seed_Clean"].use_fake_user = True`) before you save.

## Limits (from the agent's own "still wrong" list)

- No real relief: shader only, with a weak bump. Chips look printed, not flaked; from far away the wear is subtle.
- Rust streaks are smudges, not drips, and do not start under the real bolts (the "rust spot above" is generic noise).
- Scratches follow the world axes (horizontal and vertical strokes), not the shape of each part.
- The glass and staple masks are colour keys tuned to Seed's texture (linear value bands); on another texture they will
  pick other things, or nothing.
- The eye glass gets no wear at all; the "bare metal" under the chips is a generic steel.
- Render cost: the close-up went from about 7 s to 68 s per frame in the session (Bevel + 2 AO nodes + ~30 noise nodes).
  Baking the masks would fix it, but this script keeps them in the shader on purpose.

## Changes from the session

- A header with the license and credit was added at the top.
- The usage lines in the docstring said how the session launched it (a helper that sent the file to the open Blender);
  now they show the `blender -b` command and Run Script. Nothing else was changed: the code is the one the agent ran.
  (A comment still mentions `scripts/tex_hsv.py`, one of the agent's inspection scripts, not included.)

## Tested

In the session the script only ran **inside the open Blender**: the session's permission mode refused launching
Blender headless, so the agent logged the headless run as untested. It was tested afterwards, on 16 Dec 2026, with
Blender 4.4.3 on Windows (CPU), on a copy of Seed's clean scene:

```
blender -b seed_clean.blend --python weathering.py --python fingerprint.py
blender -b seed_clean.blend --python weathering.py --python weathering.py --python fingerprint.py
```

(`fingerprint.py` is the agent's small check that prints a hash of each material's nodes, settings and links;
not included.)

- Headless works: same message as above (17 slots, 231 nodes), clean material unchanged (same fingerprint before and
  after), and running it twice gives the same worn material.
- With `--factory-startup` (English interface, like the session's Blender) the worn material's fingerprint is identical
  to the one the agent saved (`38ee61c98d25`, 231 nodes, 301 links). Without it, only the names Blender gives the new
  nodes change (they follow the interface language); nodes, settings and links are the same.
- A close-up render of the result (25% size, 32 samples) looked the same as the session's final close-up (checked by eye).
- The "Use it on your own model" lines were tested on a 1 m box with rounded 6 cm edges and an orange Principled
  material: it ran (1 slot, 213 nodes) and gave streaks, scratches, specks and matte patches; with the default
  `EDGE_RADIUS` the edge mask was almost black (rounded edges much wider than 15 mm), and with `EDGE_RADIUS=0.06
  EDGE_GAIN=30` the mask lit the edges, though the chips stayed faint.
- Run Script in the open Blender was not tried again here.

## Made with AI

The script was written and run by an AI coding assistant (Claude Code) during the recorded session; this folder, its
README and the headless test were done by the same assistant. The before/after images were rendered outside the agent's
work, with the same cameras: the before while the session was running, the after once it ended.
