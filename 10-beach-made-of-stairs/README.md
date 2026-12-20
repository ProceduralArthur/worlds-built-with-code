# 10 · My island's beach was made of stairs. Claude found why.

Video: https://youtu.be/nj2rqCPPlN8

![Before and after, same top-down and drone cameras: the stair-stepped waterline becomes one smooth curve](images/beach_before_after.gif)

*Same cameras (top-down over the east beach, then the low drone view), Movie Render Queue renders made before and
after the session, cropped to the left half of the beach.*

From the drone, the island's shoreline was **saw-toothed**: the sand met the sea in square steps. An AI agent (Claude
Code) worked on it for 95 minutes in one recorded session in Unreal Engine 5.8, with one rule from the plan: **prove
the cause before you fix anything**, and reshape the ground only within 15 m of the water. These are the scripts it
wrote to find the cause and to fix it, exactly as it ran them, with only the changes listed at the end.

| Video | Script | What it does |
|---|---|---|
| 1:22 The session: measure | [`dentes_metros.py`](dentes_metros.py) | Measures the teeth **in metres**. Takes a screenshot, finds the water (Otsu threshold on log brightness inside a box), projects every shoreline pixel onto the sea plane (z = 0) with the shot's camera and runs a periodogram of the points' world x and y. A staircase of axis-aligned steps of size p puts its points on lines x = x0 + k·p, so the peak is the step size. Result on three cameras: **0.998 m**, the spacing of the Landscape vertices, and almost no power at 1.17 m, the water-info texture the previous episode had suspected. |
| | [`teste.py`](teste.py) | One change at a time, in memory, nothing saved: hide the ocean, double the water-info texture, change the water-mesh tile, Landscape Nanite off, or **move the sea level** (`sea_z`). The first four left the squares where they were; moving only the sea 30 cm up, off the step, took the teeth from 1.33 to 0.49 px; moving it onto the step brought them back (1.57 px). |
| | [`degrau_relevo.py`](degrau_relevo.py) | Looks for the step in the island's height data, island-wide: a histogram of heights near sea level (heights between -0.65 and -0.05 m barely exist) and the drop between neighbouring vertices on each side of the waterline: **0.69 m median** (p90 1.10 m) over 1,142 pairs, against 0.10 m per metre on the dry beach. The sea is flat; where it cuts a 1 m drop between two vertices, the waterline follows the outline of the dry vertices: stairs on the 1 m grid. |
| 1:22 The session: the fix | [`corrigir_costa.py`](corrigir_costa.py) | Reshapes the beach, mostly under water, inside the 15 m band. Pass 1: each wet vertex near the shore gets the dry beach extrapolated seaward (weighted plane through its 30 nearest beach vertices), steepening until it meets the old floor; nothing gets deeper. Pass 2 (added after the first import only took one camera from 1.37 to 0.81 px): a Gaussian-smoothed copy of that surface where the ground is within ±0.3 m of sea level, each change clamped to ±0.3 m. Prints the plan's checks and a predicted tooth height (4.6 cm before, 0.9 cm after). |
| | [`fazer_png.py`](fazer_png.py) | Writes the heights as a 16-bit value packed into an RGBA8 PNG (R = high byte, G = low byte), the format `alturas.py` imports. |
| | [`alturas.py`](alturas.py) | Runs in the editor. `export` reads the Landscape heights back through a render target; `import` draws the PNG into a render target, reads it back and **imports it only if every texel matches** the file (`--go`). |

Dentes = teeth, metros = metres, teste = test, degrau = step, relevo = relief (height data), corrigir a costa = fix
the coast, fazer = make, alturas = heights.

Result: 10,973 terrain points changed (7,974 under water, 2,999 on the dry beach by 3.5 cm on average); the drop at the
waterline fell from 0.695 m to 0.141 m (median); water shallower than 0.5 m went from 456 to 1,759 m². On the same
cameras rendered before and after (Movie Render Queue), the mean tooth height on the top-down camera went from
**1.28 px to 0.21 px**, and on the drone camera from 0.81 to 0.29 px.

What is still wrong (from the agent's own list): **the first metre of water next to the sand still renders black**,
and 17 tests on the water material (colour, refraction, mask, shadows, foam, water-info resolution) did not change it;
there is no foam; on the east beach seen from far away the measure got worse (0.98 to 1.34 px: rocks and wet patches
now notch the line); the plant generator redrew the bushes (655 to 648). The black water is the next case.

What is not here: the island and its height data, the tooth measure used for the before/after numbers (written before
the session, not by the agent), the screenshot tool, the plan and the renders.

## Requirements

- For `dentes_metros.py`, `degrau_relevo.py`, `corrigir_costa.py`, `fazer_png.py`: Python 3 with `numpy` and `scipy`;
  `dentes_metros.py` also needs `ffmpeg` on the PATH (or its path in the `FFMPEG` variable). CPU only.
- For `alturas.py` and `teste.py`: **Unreal Engine 5.8** (the session ran on 5.8.4) with the **Python Editor Script
  Plugin** enabled (Edit > Plugins), and the **Water** plugin for `teste.py`.
- **Back up your project first**: `alturas.py import ... --go` rewrites the Landscape heights.

## How to run

Every script reads and writes `data/` next to itself (`alturas.py` creates it).

1. Find the step (outside the editor; `data/H_erosao.npy` = the island's heights, 505 x 505 floats in metres, row = y;
   the first line below makes it from an `alturas.py export H1`, step 3):

```
python -c "import numpy as np; np.save('data/H_erosao.npy', (np.fromfile('data/H1_u16.bin', np.uint16).reshape(505, 505).astype(float) - 32768) / 128)"
python degrau_relevo.py
python dentes_metros.py shots/S0_COSTA_TOPO.png COSTA_TOPO 0.0,0.15,0.75,0.60
```

2. Prove it in the editor (**Window > Output Log**, box at the bottom set to **Cmd**; the editor reads the options into
   `sys.argv`), then put it back:

```
py "C:/path/to/teste.py" sea_z 30
py "C:/path/to/teste.py" sea_z 0
```

3. Fix it: export the heights, reshape them outside the editor, check and import:

```
py "C:/path/to/alturas.py" export H1
python corrigir_costa.py H1 H4 --sigma 1.5
py "C:/path/to/alturas.py" import H4 0
py "C:/path/to/alturas.py" import H4 0 --go
```

`export` and `import` finish a few frames later (the render target is a GPU job): wait for `data/H1_done.txt` and
`data/H4_import.txt`. The first import is a dry run that only reports how many texels differ; `--go` imports, and only
if that number is 0. To undo: `python fazer_png.py H1 H1back`, then `py ".../alturas.py" import H1back 0 --go`.
After an import, reload the level (or touch the WaterZone): the water keeps showing the old ground until its water-info
texture is redrawn.

The scripts find things by name, so adapt them to your level:

- `alturas.py`, `teste.py`: actors labelled `Landscape`, `Ocean` and `WaterZone`; `N = 505` (Landscape vertices per
  side) in `alturas.py`, `corrigir_costa.py` and `fazer_png.py`; the copy material and transfer textures go to `/Game/R6`.
- `dentes_metros.py`: the camera table `CAMS` (position in cm, (pitch, yaw), horizontal field of view) holds the
  island's cameras, put yours there; screenshots are 1920 x 1080. The Landscape origin (-252 m) and the other grids it
  tests against are the island's.
- `corrigir_costa.py`: `--band 15` (metres from the waterline), `--a 0.03` (how fast the slope steepens under water),
  `--sigma 1.5` (pass 2 smoothing, 0 = pass 1 only).

Expected output on the session's data (heights exported as found, H1; top-down screenshot before the fix):

```
x-pairs straddling the shoreline: 552, drop median 0.695 m, p10 0.180, p90 1.102
y-pairs straddling the shoreline: 590, drop median 0.680 m, p10 0.195, p90 1.102

  p=0.998  Px=0.285 Py=0.524  phase_x=0.316 phase_y=0.135
  candidate Landscape 1 m              Px=0.267 Py=0.527 ...
  candidate water info 1.171875 m      Px=0.004 Py=0.019 ...

vertices changed: 10973 (wet 7974, dry 2999); all within 15 m of the waterline: True (max 15.0); all originally < +1.0 m: True; lake untouched: True
  before: shoreline x-pair drop median 0.695 m, p90 1.102; vertices -0.65 <= H < -0.05: 476; area shallower than 0.5 m: 456 m2
  after: shoreline x-pair drop median 0.141 m, p90 0.250; vertices -0.65 <= H < -0.05: 2453; area shallower than 0.5 m: 1759 m2
predicted waterline roughness (mean tooth height): before 4.6 cm, after 0.9 cm
```

(The 0.500 m peak that can top the list is the harmonic of the 1 m comb; 2 m has no power, so the step is 1 m.)

## Changes from the session

- The scripts lived in a `scripts/` folder and used `data/` one level up; `alturas.py` had the recording machine's
  folder written in it. Now every script uses `data/` next to itself.
- `dentes_metros.py` imported its image reader and Otsu threshold from the tooth measure written before the session;
  those two functions are now inside the script (ffmpeg from the PATH or `FFMPEG`). Its usage line also offered a
  `--plot` option that was never implemented; removed.
- `alturas.py`: a `try` block that did nothing (two lines switched off with `if False`) was removed.
- The usage lines in the docstrings said how the session launched them (helpers that send the file to the open editor
  or to Python); now they show the `py` / `python` command. Nothing else was changed.

## Tested

`degrau_relevo.py`, `corrigir_costa.py` (with `fazer_png.py`) and `dentes_metros.py` were run again on the session's
data and screenshots (not included) on 20 Dec 2026: same numbers as the agent's build log, and `corrigir_costa.py H1
H4 --sigma 1.5` wrote heights identical, vertex by vertex, to the ones the agent imported. `alturas.py` and `teste.py`
are the ones the agent ran in the recorded session (Unreal 5.8.4); here they were only checked for syntax, not run
again in an editor.

## Made with AI

The scripts were written and run by an AI coding assistant (Claude Code) during the recorded session; this folder and
its README were put together by the same assistant.

## License

Code: [MIT](../LICENSE). The GIF and the island are not under the MIT license; see [NOTICE.md](../NOTICE.md).
