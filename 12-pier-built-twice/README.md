# 12 · Claude built a pier in Unreal Engine 5. It looked like a toy, so it built it again.

Video: https://youtu.be/c4Pocsie1RI

![Same cameras: the empty beach, the pier after session 1, the pier after session 2; then the shed and the piles, session 1 against session 2](images/pier_before_after.gif)

*Same cameras, Movie Render Queue renders: before the first session, after session 1, after session 2 (the wide
camera), then the shed and the piles up close, session 1 against session 2.*

An AI agent (Claude Code) built a pier, a shed and a fishing shore on the island in Unreal Engine 5.8, in two recorded
sessions, each with one prompt and nobody answering its questions. The first session, with a kit borrowed from
another project, looked like a toy: the shed read as a crate and the piles as towers of stacked planks. For the second
session it got a new kit of small pieces made for this beach (generated with an image-to-3D service and cleaned up
before the session, not by the agent) and a plan written with the reviewers' words as its brief. These are the
scripts the agent wrote **in session 2**, exactly as it ran them, with only the changes listed at the end.

| Video | Script | What it does |
|---|---|---|
| Session two: the kit | [`c1_kit.py`](c1_kit.py) | Lays all 46 kit pieces once, in three rows on the sand, next to a standing character and a 1 m cube, and measures each one in the level from its local box against the kit table. Largest difference to the table: **0.15 %**. The table itself was ordered sizes; the measurement shows the piles came back **1.7 to 2.4 times thicker** than ordered (31 to 46 cm instead of 18) and that the door frame's opening is narrower than its door. `remove` takes the rows away again. |
| Session two: the pier | [`c2_pier.py`](c2_pier.py) | Rebuilds the pier's structure from the kit: 14 tree-trunk piles in pairs at 7 bents, two split caps per bent, three lines of stringers, 69 deck slots, a rail, a bollard, a two-tread step, a lantern pile and a mooring pile, and a rope of 22 thin cylinders (the kit has no rope). Each pile's length comes from the sea bed under it (`length = 99 - (bed - 45)` cm): **5 piles stretched 9 to 30 %** along the trunk to reach the bed. The old structure is recorded to a JSON file before it is removed. `check` prints the deck top, the gaps, how deep each pile stands and whether anything rises into the strip where the characters run. |
| Session two: the shed | [`c3_shed.py`](c3_shed.py) | A whole shed, **2.4 x 3.0 m**, on the old shed's corner: four corner posts, sills, walls of single upright boards with battens over the joints, a 40° gable roof of 14 rafters and 52 battens, then **501 shingles** laid in 13 courses a slope with a starter course, half-width offset, small random widths and turns, **3 left out on purpose**. The door frame is widened 1.15x so the unscaled 85 cm door fits, and the door is hung on its outer face. `check` traces straight down over the roof (1,710 rays: 18 misses = the three holes) and through the doorway. |
| Session two: the shore | [`c4_shore.py`](c4_shore.py) | **37 pieces of fishing gear** (traps, buoys, floats, crates and lids, baskets, buckets, two anchors, a sign): by the shed, on the deck behind the rail, at the pier's foot and along the tide line. Pieces on the sand are tilted to the ground under them and sunk 0.5 cm; stacked pieces take the rotation of the piece under them. Prints the four base corners' height over the sand (**-0.8 to +0.4 cm**). |
| Session two: the path | [`c5_path.py`](c5_path.py) | Removes the one decal that was both the straw rectangle and the square end of the path, makes two new decal material instances (the master material is not edited) and lays the path again: 115 core decals and 76 blotches along the path line, the old decals moved, resized and re-skinned. Optional arguments: maximum opacity and edge softness (defaults 0.55 and 0.38; the kept layout used 0.6 and 0.4). |
| | [`c5_measure.py`](c5_measure.py) | Outside the editor: width and edge straightness of the path in a straight-down screenshot (a brightness profile across the path every 10 cm). Kept layout: width p10 / median / p90 **108 / 138 / 164 cm**, 82 % of the sections inside 100-160 cm. |
| Session two: air and water | [`c6_air.py`](c6_air.py) | `emissive_off` turns off the glow in the fog over the water (the cheat session 1 kept). `waves_copy` duplicates the engine's ocean waves asset into the project, changes only the copy (wavelength 900-9000 cm, amplitude 1.5-18 cm, steepness 0.06 / 0.10) and points the ocean at it. The wave list only rebuilt when the change notification was forced from Python: max wave height **508 to 120 cm**. |
| | [`c6_measure.py`](c6_measure.py) | Outside the editor: sea against sand inside each low-camera picture (colour distance, brightness, how bumpy the far sea is, how much the horizon line wanders). With the new waves the horizon line was a third to 40 % flatter. |
| | [`r8lib.py`](r8lib.py) | The helpers every editor script imports: the pier's own frame (distance along the pier and sideways), ground height from the relief file, the kit table lookup, spawning a piece by a point of its bounding box, the removal record, line traces and distance to the path line. |

Estaca = pile, Travessa = cap / crossbeam, Viga = beam / stringer, Tábua = board, Telha = shingle, Cumeeira = ridge,
Caibro = rafter, Ripa = batten, Porta / Moldura = door / frame, Janela = window, Boia = buoy, Caixote = crate,
Trilha = path, Gasta / Musgo / Mofo / Desbotada / Quebrada = worn / moss / mould / faded / broken.

Result, read back after two reloads of the level: **1,253 objects**, the level reloads with **0 errors and 0
warnings**, and the plant generator's counts are the same as before the session (not one tree lost). Removed: 133
objects, each one recorded first. The work in the editor took 46 minutes.

What is still wrong (from the agent's own list of 12, plus a separate review after the session): the sea is flat now
but still the colour of the sand; the lantern had to move 3.45 m back from the end of the pier, because no kit pile
reaches the bed there; the rope to the boat is 22 straight cylinders; the orange buoys look like pumpkins; the path
does not meet its own numbers everywhere and from the drone still reads as a dark stripe; without the cheat, the fog
over the water is a dark patch again; nobody saw the characters run on the new deck. From the far cameras you can
barely tell the difference; up close it is real.

What is not here: the island, the kit and its table (`data/kit_r8.json`), the relief file (`data/H_relief_u16.bin`),
the path line (`data/trilha_final.json`), the plan, the tools the session used to take screenshots, save and reload,
the session 1 scripts and the renders.

## Requirements

- For the editor scripts (`c1_kit.py`, `c2_pier.py`, `c3_shed.py`, `c4_shore.py`, `c5_path.py`, `c6_air.py`,
  `r8lib.py`): **Unreal Engine 5.8** (the session ran on 5.8.4) with the **Python Editor Script Plugin** and the
  **Water** plugin enabled.
- For `c5_measure.py` and `c6_measure.py`: Python 3 with `numpy`, and `ffmpeg` on the PATH (or its path in the
  `FFMPEG` variable). CPU only.
- **Back up your project first**: `c2_pier.py build`, `c3_shed.py build` and `c5_path.py` remove actors from the
  level (they record them in `data/removed_r8.json` first).

## How to run

Keep the scripts in one folder: they import `r8lib.py` from there and read and write `data/`, `shots/` and
`extra_cams.txt` next to themselves. In the editor: **Window > Output Log**, box at the bottom set to **Cmd** (the
editor reads the options into `sys.argv`):

```
py "C:/path/to/c1_kit.py" build
py "C:/path/to/c1_kit.py" remove
py "C:/path/to/c2_pier.py" build
py "C:/path/to/c2_pier.py" check
py "C:/path/to/c3_shed.py" build
py "C:/path/to/c3_shed.py" check
py "C:/path/to/c4_shore.py"
py "C:/path/to/c5_path.py" 0.6 0.4
py "C:/path/to/c6_air.py" emissive_off
py "C:/path/to/c6_air.py" waves_copy 900 9000 1.5 18 0.06 0.10
```

and outside it, on screenshots saved as `shots/<TAG>_<CAMERA>.png`:

```
python c5_measure.py C5c C5_TOP
python c6_measure.py C6a,C6b
```

Every build script first clears its own `Pier8/<step>` folder, so it can be run again. `c6_air.py waves_engine`
points the ocean back at the engine's waves.

The scripts find things by name, so adapt them to your level:

- `r8lib.py`: the pier's foot `F = (6410, 10260)` cm and heading 45°; the relief is 505 x 505 16-bit heights with the
  Landscape origin at -252 m; kit pieces are looked up as `SM_Kit_<Name>` in `data/kit_r8.json`.
- Old actors are found by their labels and folders (`Pier/S2_Pier`, `Pier/S7_Hut`, `Pier/S4_Path`, `P2_...`);
  the ocean by the label `Ocean`; the fog volumes by `P5_Fog_Water` and `P5_Fog_WaterFar`.
- `c3_shed.py` and `c4_shore.py`: the shed's corner `(5650, 9950)` and yaw 189.
- `c5_path.py`: the decal master `M_Chao_Decal` and its instances under `/Game/KitChao/...`.
- `c5_measure.py` / `c6_measure.py`: the cameras in `extra_cams.txt` (name, x y z in cm, pitch, yaw, field of view)
  and the measuring boxes at the top of `c6_measure.py`.

## Changes from the session

- The scripts lived in a `scripts/` folder, with `data/` and `shots/` one level up, and their folder (and, in the
  three measuring scripts, the path to an ffmpeg inside a Python environment) was written in them as a path of the
  recording machine. Now every script uses the folder it is in, and ffmpeg comes from the PATH or `FFMPEG`;
  `import glob`, no longer used, was removed from `c5_measure.py` and `c6_measure.py`; `extra_cams.txt` moved next
  to the scripts.
- The usage lines in the docstrings said how the session launched them (helper shell scripts that send the file to
  the open editor or to Python); now they show the `py` / `python` command. Nothing else was changed.
- Left out: the session's read-only scripts (`c5_survey.py`, a level read-out and a log scanner) and its copy of a
  brightness tool.

## Tested

All scripts compile (Python 3.11, `py_compile`) on 21 Dec 2026. The editor scripts are the ones the agent ran in the
recorded session (Unreal 5.8.4); here they were not run again in an editor. The two measuring scripts were not run
again either: the session's screenshots and data are not included.

## Made with AI

The scripts were written and run by an AI coding assistant (Claude Code) during the recorded session; this folder and
its README were put together by the same assistant.

## License

Code: [MIT](../LICENSE). The GIF, the island and the kit are not under the MIT license; see [NOTICE.md](../NOTICE.md).
