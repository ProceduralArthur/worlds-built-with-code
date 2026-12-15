# 08 · From the drone, my island looked fake. Claude found out why.

Video: https://youtu.be/guyG8OYk_bk

![Before and after, same drone camera: the square in the sea is gone and the slope reads as grey rock](images/island_before_after.gif)

*Same drone camera, Movie Render Queue renders. After = the agent's changes, with the sun at 5000 K (see below).*

Up close, the island's ground finally looked real. From the drone it didn't: **the sea ended in a square**, the granite
**slope looked like sand** and everything was orange. An AI agent (Claude Code) worked on it for 33 minutes in one
recorded session in Unreal Engine 5.8. These are the scripts it wrote for the two fixes, exactly as it ran them, with
only the changes listed at the end.

| Video | Script | What it does |
|---|---|---|
| 1:31 The session: the sea | [`s2_ocean_far.py`](s2_ocean_far.py) | The island's water only covers the Water Zone (1.2 km); beyond it Unreal draws a *far mesh* with the engine's default water colour, hence the straight edge. The script creates a child of the engine's `Water_FarMesh` material, copies the island ocean's colour overrides (Absorption, Scattering) onto it and sets it as the Water Zone's far-distance material. `--undo` puts the engine material back. |
| 1:31 The session: the light | [`s3_cinza.py`](s3_cinza.py) | The test that found the real cause. Puts a 12 m sphere with a neutral 18% grey material 6 m above the slope (a line trace from one camera finds the spot) and writes where it lands in every camera's image to `data/cinza18.json`. `--hide` hides it afterwards (nothing is deleted). |
| | [`s3_medir_cinza.py`](s3_medir_cinza.py) | Runs outside the editor. Reads the screenshots and prints the colour of the sphere's sunlit side (`sol`) and shaded side (`sombra`). Under the old light the grey sphere came out **orange** (saturation 0.68 / 0.63), as orange as the rock: no rock material could look grey in that light. |
| | [`s3_luz.py`](s3_luz.py) | Sets the light: sun colour temperature, intensity and pitch, sky light, post-process white balance. The first run stores the original values in `data/luz_original.json`; `--restore` puts them back. The agent tried six lights and changed one value: **sun 4300 K -> 5800 K**. The sky atmosphere already warms a low sun; a warm 4300 K sun on top of that made it orange twice. |

Cinza = grey, luz = light, medir = measure, sol = sun, sombra = shade.

Result in the session (the agent's own measurements): on the clearest drone view the brightness jump at the old sea
edge fell from 11x the wave noise to 1.3x; slope saturation on the far cameras went from about 0.7 to under 0.47
(target 0.62 or less). After the session we picked a middle value, a **5000 K** sun, because at 5800 K the beach sand
looking into the sun turned dull grey-brown; the GIF above and the before/after in the video use 5000 K.

What is not here: the ground kit (it lives inside the Unreal project, see episode 06), the island itself, the
screenshot and measuring tools written before the session, and the plan.

## Requirements

- **Unreal Engine 5.8** (the session ran on 5.8.4) with the **Python Editor Script Plugin** enabled
  (Edit > Plugins), and the **Water** plugin for `s2_ocean_far.py`.
- For `s3_medir_cinza.py`: Python 3 with `numpy`, and `ffmpeg` on the PATH (or its path in the `FFMPEG` variable).
- CPU is enough for the measuring script; the Unreal scripts only change settings.

## How to run

In the Unreal editor: **Window > Output Log**, set the box at the bottom to **Cmd** and type `py` with the script and
its options (the editor reads the options into `sys.argv`):

```
py "C:/path/to/s2_ocean_far.py"
py "C:/path/to/s3_cinza.py"
py "C:/path/to/s3_luz.py" --temp=5800
py "C:/path/to/s3_luz.py" --restore
py "C:/path/to/s3_cinza.py" --hide
```

Then, outside the editor, with screenshots saved as `shots/<TAG>_<CAMERA>.png` (1920 x 1080) next to the script:

```
python s3_medir_cinza.py G0 G5
```

The scripts find things by name, so adapt them to your level:

- `s3_luz.py`: actors labelled `Sun` (Directional Light), `SkyLight` and `PostProcess` (Post Process Volume).
- `s2_ocean_far.py`: an actor labelled `WaterZone`, and your ocean material in `SRC` (ours was
  `/Game/Island/Water/MI_Ocean_Island`); the new material is written to `DST`.
- `s3_cinza.py`: a Landscape, and the camera table `CAMS` (position in cm, (pitch, yaw), horizontal field of view):
  those are the island's cameras, put yours there. `--px=0.60,0.62` is the image point the sphere is placed under.

Expected output of the measuring script (the session's screenshots, old light G0 and new light G5, sunlit side):

```
G0       LONGE_MAR   n= 3705 | sol: rgb (0.716,0.484,0.230) hue  31.4 sat 0.679 R/B 3.12 | ...
G0       LONGE_DRONE n= 2303 | sol: rgb (0.812,0.590,0.300) hue  34.0 sat 0.630 R/B 2.70 | ...
G5       LONGE_MAR   n= 3705 | sol: rgb (0.677,0.508,0.312) hue  32.2 sat 0.539 R/B 2.17 | ...
G5       LONGE_DRONE n= 2303 | sol: rgb (0.772,0.609,0.393) hue  34.2 sat 0.490 R/B 1.96 | ...
```

## Changes from the session

- The output files (`data/cinza18.json`, `data/luz_original.json`) were written to a fixed folder of the recording
  machine; now they go to `data/` next to the script (created if missing).
- `s3_medir_cinza.py` imported its image reader from the session's `tools/` folder; the same function (ffmpeg decodes
  the PNG) is now inside the script, and it looks for `data/` and `shots/` next to itself.
- The usage lines in the docstrings said how the session launched them (a helper that sends the file to the open
  editor); now they show the `py` command. Nothing else was changed.

## Tested

The three Unreal scripts are the ones the agent ran in the recorded session (Unreal 5.8.4); here they were only
checked for syntax with Unreal's own Python (3.11.8), not run again in an editor. `s3_medir_cinza.py` was run again on
the session's screenshots (not included) and printed the same numbers as the agent's build log (15 Dec 2026).

## Made with AI

The scripts were written and run by an AI coding assistant (Claude Code) during the recorded session; this folder and
its README were put together by the same assistant.
