# Worlds built with code

**Worlds built with code: Blender, Python, Unreal Engine 5 & AI.**
The scripts behind the videos of the [Procedural Arthur](https://www.youtube.com/@ProceduralArthur) YouTube channel, one folder per episode.

| # | Episode | Preview | Video | Code |
|---|---|---|---|---|
| 01 | Ilhinha, the channel mascot: from an AI drawing to a 3D character, fixed with Blender Python | <img src="01-ilhinha-mascot/images/ilhinha_turntable.gif" width="200" alt="Ilhinha turning around, veins pulsing"> | https://youtu.be/dvrbTwH31JI | [01-ilhinha-mascot](01-ilhinha-mascot/) |
| 02 | I gave an AI agent Unreal Engine 5.8: the terrain generator it wrote in plain Python | <img src="images/02-ai-agent-unreal.gif" width="260" alt="The island the AI agent built in Unreal 5.8, with Seed walking on the beach"> | https://youtu.be/6mfvdNNykww | [02-ai-agent-unreal](02-ai-agent-unreal/) |
| 03 | 200 lines of Python made this landscape | <img src="03-python-landscape/images/seeds.gif" width="260" alt="The same script with nine different seeds"> | https://youtu.be/-TVunsf7klQ | [03-python-landscape](03-python-landscape/) |
| 04 | I gave my AI agent real assets: it planted 124,966 plants in Unreal 5.8, then crashed the editor | <img src="images/04-real-assets.gif" width="260" alt="Same cameras before and after the session: slopes, forest floor and reeds"> | https://youtu.be/lZH6nyIS61g | no code folder (the agent wrote it inside the Unreal project) |
| 05 | AI made my drone in 3D. It couldn't fly: propellers that spin true, and a swept-volume collision check | <img src="05-seed-propellers/images/seed_rig.gif" width="260" alt="Seed's rig: propellers spinning on their own axes"> | https://youtu.be/WJsC8znyZXU | [05-seed-propellers](05-seed-propellers/) |
| 06 | My ground script broke. My AI agent fixed it 23 times: a ground kit applied to the island in Unreal 5.8 | <img src="images/06-clay-to-rock.gif" width="260" alt="Before and after: the island slopes go from clay to scanned rock"> | https://youtu.be/4oOlxy6dPa4 | no code folder (the kit script lives inside the Unreal project) |
| 07 | How Mara was made: pencil pages, traced backwards from her 3D model, to a running game character in Unreal 5.8 | <img src="images/07-mara-pencil-to-colour.gif" width="260" alt="A model-sheet page: Mara drawn in blue pencil, then filled with her colours"> | https://youtu.be/_4AN7tzXIGQ | no code folder (the blue-pencil script only runs on Mara's own model) |
| 08 | From the drone, my island looked fake. Claude found out why: the sea that ended in a square and an orange sun, fixed in Unreal 5.8 | <img src="08-island-from-the-drone/images/island_before_after.gif" width="260" alt="Before and after from the same drone camera: the square edge in the sea disappears and the slope turns from orange to grey rock"> | https://youtu.be/guyG8OYk_bk | [08-island-from-the-drone](08-island-from-the-drone/) |
| 09 | Turning a plastic AI model into a worn machine with Python: one weathering script, procedural masks only, written by an AI agent in Blender | <img src="09-procedural-weathering/images/seed_before_after.gif" width="260" alt="Before and after from the same close-up camera: Seed's glossy plastic turns matte, with chipped edges, specks and scratches"> | https://youtu.be/ZtHqeVkp-Kc | [09-procedural-weathering](09-procedural-weathering/) |
| 10 | My island's beach was made of stairs. Claude found why: a step of up to 1.1 m hidden in the height data at sea level, measured, proved and reshaped in Unreal 5.8 | <img src="10-beach-made-of-stairs/images/beach_before_after.gif" width="260" alt="Before and after from the same top-down and drone cameras: the stair-stepped waterline becomes one smooth curve"> | https://youtu.be/nj2rqCPPlN8 | [10-beach-made-of-stairs](10-beach-made-of-stairs/) |
| 12 | Claude built a pier in Unreal Engine 5. It looked like a toy, so it built it again: tree-trunk piles sized to the sea bed, a shed with 501 shingles laid one by one, a fishing shore and a new path, in Unreal 5.8 | <img src="12-pier-built-twice/images/pier_before_after.gif" width="260" alt="Same cameras: the empty beach, the pier after session 1, the pier after session 2; then the shed and the piles, session 1 against session 2"> | https://youtu.be/c4Pocsie1RI | [12-pier-built-twice](12-pier-built-twice/) |
| 13 | AI made 144 3D models. Can Claude spot the broken ones? A Python "ruler" in Blender that cleans, measures and flags AI-generated models, and the second test it needed after the worst one got zero alerts | <img src="13-ai-model-triage/images/trap_good_vs_broken.gif" width="260" alt="Two copies of the same lobster trap turning: one came out as wood, the other black with white streaks; both got zero alerts"> | https://youtu.be/Y3CXf9TXoks | [13-ai-model-triage](13-ai-model-triage/) |
| 15 | I gave Claude 1 month to build a world in Unreal Engine 5: from a green blob on day 1 to a forest, a beach and a pier, with the crash, the toy pier and the black render left in | <img src="images/15-one-month.gif" width="260" alt="The island over one month: a green blob on day 1, a rocky island, a forest on day 2, the first pier against the second one, and the pier after 1 month"> | https://youtu.be/KkDMB0CE9z8 | no code folder (the agent wrote its scripts inside the Unreal project) |
| 16 | Claude built this island in 43 days (2026 retrospective): from a green blob on day 1 to a forest, a pier, a cabin, new friends and fireworks at midnight | <img src="images/16-retrospective.gif" width="260" alt="The green blob of day 1, the forest, the cabin with 501 shingles, the island today, and everybody around the campfire under the New Year fireworks"> | https://youtu.be/2QhoSm_8r20 | no code folder (a recap; the scripts are in the episodes above) |

More episodes will be added as they come out.

## How to use

Every folder has its own README with the steps from the video, the version it was tested on (Blender, plain Python or
Unreal Engine) and the exact command line. The Blender and plain-Python scripts run headless on the CPU
(`blender -b ... --python ...` or `python ...`), so you do not need a GPU; the Unreal Engine scripts run inside the
editor (Output Log, `py ...`).

## License

Code: [MIT](LICENSE). Images, renders and the channel's characters (Ilhinha, Mara, Seed) are **not** under the MIT license
(all rights reserved); see [NOTICE.md](NOTICE.md).
