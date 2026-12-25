# 13 · AI made 144 3D models. Can Claude spot the broken ones? One Python "ruler" in Blender

Video: https://youtu.be/Y3CXf9TXoks

![The same lobster trap from the same picture: the 4K texture came out as wood, the 8K texture came out black with white streaks. Both got zero alerts](images/trap_good_vs_broken.gif)

*Same picture, same mesh setting, only the texture size differs. The size check gave both traps zero alerts.*

An image/text-to-3D generator (Tripo) gave us 144 models for an island scene. At first glance almost all of them look
fine. These scripts, written by Claude, clean every GLB the same way, measure it, and write down what they found, so a
reviewer (human or AI) decides with numbers and four previews instead of a thumbnail.

**What the script does NOT do:** it never deletes a model and never decides. It only measures and raises alerts.

| File | What it does |
|---|---|
| `bl_kit_limpa.py` | Batch cleaner (Blender, no window). Per model: join meshes, weld seams (1e-5; without it decimation stalls on GLB UV islands), drop tiny loose crumbs, stand the piece upright from the size table (90-degree steps only), scale it (uniform by the longest side, or exact per axis), decimate to 30,000 faces (60,000 for pieces marked `ultra`), put the pivot on the floor, shrink the textures (BaseColor, Normal, ORM), export FBX (cm) + GLB, render 4 previews on a 50 cm grid, write `manifest.json` with every number and the alerts. |
| `textura_quebrada.py` | The second test, added in this episode: for every triangle, read the BaseColor pixel at its UV centre, weighted by surface area, and count how much of the surface is pure black (< 0.04) or pure white (> 0.96). Alert above 30 %. |
| `kit_costa.py` | Example size table (14 coast props, target sizes in cm). The cleaner reads names, sizes, scale mode, pivot and texture size from here. |
| `bl_kit_foto_grupo.py` | "Group photo": the cleaned models side by side at real scale, orthographic 3/4 camera, Cycles. |

Comments and alert messages are in Portuguese (`alerta` = alert, `fora da medida` = off the table size, `eixo` = axis,
`textura quebrada` = broken texture, `covo` = lobster trap).

## Results in the video

- **All 144 models:** 90 accepted, 38 spare versions (a better version of the same piece was kept), 16 real failures.
  The size check flagged **13 of the 16**. The other three (a trap with a broken texture and two floats that look like
  new plastic) were found by an AI looking at the previews.
- **First 130 models, the pier kit of episode 12:** 73 got at least one alert. Two AI reviewers then decided: 79
  accepted, 51 rejected (38 because another version of the same piece was better, 13 real defects). The script had
  flagged 10 of the 13.
- **The second test** on the trap: 0 % for the good 4K version, 97.9 % for the broken 8K version. On all 130 models it
  flagged exactly one (the broken trap; both trap versions use the same Ultra mesh setting, only the texture size
  differs, and the first 4K try had broken too); the next highest was 4.1 %. Only one broken texture existed to test it
  on (the 30 % line was set after seeing it; the real test is 0 false alarms in the other 129), and it does not see a
  wrong pattern or a plastic look.

![The second test: the good texture 0 %, the broken one 98 %](images/broken_texture_check.jpg)

- **14 new coast models:** all arrived exactly 100 cm on their longest side; cleaned in 3 minutes on CPU; 0
  non-manifold edges, 0 broken-texture alerts (highest 0.26 %), 12 of 14 with a size alert (17 size alerts in all).
  11 approved, 3 rejected: a hull piece that is an arch, a rowboat 236 cm wide (the table asked for 120) and an oar
  modelled leaning. Claude made that call from the previews and the numbers; no human had checked them at that point.

![The 11 approved coast models side by side at real scale, rendered in Blender](images/coast_kit_11_approved.jpg)

## Known hole

Axes whose target is under 5 cm are never checked (`alvo_m[i] >= 0.05`). The oar's 4 cm axis came out 193.5 cm and
the script raised no alert for it (it did flag the oar's width, +119 %). Not fixed in this version.

## Requirements and how to run

Blender 4.4 (only `bpy`, `bmesh`, `numpy`, all bundled). CPU is enough.

```
blender -b -P bl_kit_limpa.py -- <folder_with_glb> <output_folder> [Piece1,Piece2] [--refaz] [--sem-previa]
blender -b -P bl_kit_foto_grupo.py -- <output_folder> group.png Barril,Bau,Tambor "TITLE" --amostras 96
```

Edit `kit_costa.py` for your own models (the `arquivo` field is the GLB file name without `.glb`).

License: MIT (see [LICENSE](../LICENSE)). Made with AI: the scripts were written and run by an AI agent (Claude Code).
The 3D models themselves are not included.
