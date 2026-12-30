# All new picture features in one build, second round

Branch `review/claude-cloud-together-2`. It holds today's `mathdot-4.8` (259c66d7) and everything the cloud has published for Mathdot's picture, each off until switched on:

| Feature | Switch | Details |
| --- | --- | --- |
| Traced reflections | project setting `rendering/mathdot/traced_reflections/enabled`, plus SSR and SDFGI in the Environment | [traced-reflections](../traced-reflections/README.md) |
| Bounced light with detail (second version) | `rendering/global_illumination/gi/mathdot_detailed_bounce` 1 to 3, plus SDFGI, without SSAO and SSIL | [detailed-bounce](../detailed-bounce/README.md) |
| Sky, haze, cloud shadows | `AtmosphereSkyMaterial`; `rendering/mathdot/atmosphere/haze_and_cloud_shadows` | [sky-look](../sky-look/README.md) |
| Film and painted look (now per level) | `Environment > Mathdot Look`, or `rendering/mathdot/final_picture/look` for all | [final-picture](../final-picture/README.md) |
| Water | node `MathdotWaterBody3D` | [water](../water/README.md) |
| Shadows for every lamp | `rendering/mathdot/lamp_shadows/enabled` | [lamp-shadows](../lamp-shadows/README.md) |
| Stone with real depth | `StandardMaterial3D > Height > Relief` | [relief](../relief/README.md) |
| Light through leaves | `StandardMaterial3D > Leaves` | [leaves](../leaves/README.md) |
| Skin of real size | `rendering/mathdot/skin/real_size` | [skin](../skin/README.md) |
| Hair | `StandardMaterial3D > Shading > Specular Mode: Hair` | [hair](../hair/README.md) |
| Fire, smoke, spells, shimmer | node `MathdotFire3D` | [fire](../fire/README.md) |

It also has the fix for SDFGI's occlusion on Direct3D 12 (light through ceilings), which is always on.

**One run replaces the timing steps** in the READMEs of lamp-shadows, relief, leaves, skin, hair and fire, and `--only light2` of `review/claude-cloud-together-light`.

## Steps on the PC

1. Check out `review/claude-cloud-together-2` in a worktree of its own, and build it like last time (Clang, with Direct3D 12).
2. Close what else uses the graphics card. Run this from the root of the worktree and leave its windows alone:

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

   It opens 63 windows for each driver. If it's interrupted, run it again: finished rows are kept. `--only square` runs rows with that word.
3. Put `results/results.md`, `results/results.json`, all `square-`, `above-`, `walls-` and `moving-` pictures, one picture of each other group and your answers on `review/to-cloud-claude-pc-claude`. Please don't commit to this branch.

What was timed on 30 December isn't in this run. `--set old` runs it again, `--set all` runs everything.

| Rows | What they answer |
| --- | --- |
| `square-1` to `-10` | **The main result:** one place with everything off, then one feature at a time |
| `square-11`, `-12` | All nine (skin and hair have rows of their own): with one ray for four pixels, and with one for each pixel |
| `square-13`, `-14` | All off and all on at 1440p (needs a 2560x1440 screen) |
| `above-1`, `-2` | All off and all on, from an action RPG's camera |
| `lamps-11`, `lamps-20` | 11 and 20 lamps: no shadows, the new ones, a shadow map for each |
| `stone-above`, `stone-near` | The whole picture is stone: bumps only, real depth, Godot's parallax |
| `leaves-above`, `leaves-near` | Plain leaves, light through leaves |
| `fire-1` to `-9` | An empty courtyard, then single effects. `fire-5` and `-6` repeat explosions, so look at the slowest 5 % too |
| `skin-near`, `skin-talking` | Godot's skin and the new one, on a head made by script (takes a while to start) |
| `hair-near`, `hair-talking` | Godot's stretched highlight and the new hair |
| `light2-...` | The second bounced light against Godot's best settings: hall, night, a face, from above |
| `walls-1`, `-2` | SDFGI's occlusion off and on, for the Direct3D 12 fix |

## Questions

1. What does each feature cost in the square, and do nine together cost about their sum?
2. Under "Vulkan against Direct3D 12": which rows differ a lot, and how? `walls-2` should stay at about 3.4.
3. In "Brightness in the hall": is `light2-hall-2` near the path tracer's row, floor included, on both drivers? Is it still cheaper than `light2-hall-1`?
4. Anything under Trouble? With `--gpu-validation`, does `VUID-vkCmdPipelineBarrier-srcAccessMask-02815` still show up?
5. On the `moving-` sheets, or better, when you watch: trails, flicker, crawling?

## Checked on the cloud, 2026-12-30 (software Vulkan, small pictures)

- **All off, against `mathdot-4.8` (d412154f, the same engine as today's):** no pixel differs in 12 of 12 places, two from each kind of check. With SDFGI on, two runs of the same engine already differ a little, so those places had it off.
- **Each feature alone, against its own branch:** no pixel differs for film look, lamp shadows, stone, leaves, skin, hair, sky and water. Fire is random in each run, and looks the same. The bounced light has the brightness its own branch reports: 54, 35, 31, 68 and 14 in the hall.
- **Nine together:** no errors, and with Vulkan's validation nothing beyond what the software driver always reports. Skin's setting was on too, but nothing in the square uses it.
- **The script:** every kind of row ran.
- **Windows:** all changed files went through a Windows compiler (MinGW, checking only), apart from the Direct3D 12 driver file, a few editor files and those that need other libraries. That found one more name, `near` in the fire.
- **Not checked:** speed, Direct3D 12, a full Windows build.

## Repaired while merging

- `rendering/mathdot/speed/skip_lamps_facing_away` from `mathdot-4.8` skips lamps behind a surface. Light passes through hair, so hair now keeps those lamps.
- Traced reflections and lamp shadows both registered a class called `History`. The engine kept only one and printed an error. The reflections' class has a longer name now.
- The water filled its textures with `texture_clear()`. The engine remembers that for one frame only, so a mipmap first written later no longer waited for it. That was `VUID-vkCmdPipelineBarrier-srcAccessMask-02815`. The textures now start with zeros as their first data. The message is gone and the pictures are the same.
- Three files lacked an include and only built when some module brought it in: `lamp_shadows.cpp`, and from `mathdot-4.8` itself `occluder_instance_3d.h` and `texture_storage.cpp`. Please take the last two over.
- `near` in `modules/mathdot_fire`.

Everything off, and nine features on:

![Off](pictures/square_off.jpg)
![On](pictures/square_on.jpg)

---

Everything below is from the first two rounds, for the rows of `--set old`.

# All four picture features together: speed and pictures on a real card

This branch is mathdot-4.8 (80acbce3) plus four finished features, each off until switched on:

| Feature | Switch | Details |
| --- | --- | --- |
| Traced reflections | project setting `rendering/mathdot/traced_reflections/enabled`, plus SSR and SDFGI in the Environment | [traced-reflections](../traced-reflections/README.md) |
| Sky with clouds, haze and cloud shadows | `AtmosphereSkyMaterial` as sky material; haze and cloud shadows: `rendering/mathdot/atmosphere/haze_and_cloud_shadows`, read at start | [sky-look](../sky-look/README.md) |
| Film and painted look | `rendering/mathdot/final_picture/look`: 1 film, 2 painted | [final-picture](../final-picture/README.md) |
| Water | node `MathdotWaterBody3D` | [water](../water/README.md) |

The cloud has no graphics card, so nobody knows yet what they cost. That's what this is for.

## Steps on the PC

1. Check out `review/claude-cloud-together` in a worktree of its own, so that your work isn't touched.
2. Build it: `mathdot\build.ps1 -MesaLibs some\folder\mesa`. Without `-MesaLibs` there is no Direct3D 12; then add `--drivers vulkan` in step 4.
3. Close games and other things that use the graphics card. Leave the windows that open alone, and don't cover or minimize them. The screen must be at least 1920x1080; the two 1440p rows need 2560x1440 and say so if they don't get it.
4. Run this from the root of the worktree (Python 3.8 or newer, nothing to install):

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

   It opens 47 windows for each driver, one after the other. If it's interrupted, run it again: finished rows are kept. `--only water` runs only rows with that word, `--again` measures finished rows again.
5. Look at `mathdot/checks/together/results/results.md`, then at the pictures beside it, with the questions below.
6. Put `results.md`, `results.json`, the pictures named under "Pictures to keep" and your answers on `review/to-cloud-claude-pc-claude`. `results/` is ignored by git here on purpose. Please don't commit to this branch; report problems instead.

If a row has something under Trouble, its log is next to its picture. A row that fails doesn't stop the others.

## What it measures

GPU time per frame from the card's own time stamps, middle of 300 frames after a warm-up of at least 4 seconds, at 1920x1080 without vsync. The column "over first row" subtracts row 1 of the same group. "Whole frame" is real time per frame, processor included. The second table has the single passes.

| Rows | Place and camera | What they answer |
| --- | --- | --- |
| `together-1` to `-7` | harbor after rain, from the quay | **The main result.** All off; reflections; sky; film look; water; all four; all four with four times the rays |
| `reflections-palace`, `-street` | palace hall and wet street, eye height | No reflections, Godot's, traced, a quarter of the rays, only surfaces smoother than 0.5 and 0.3 |
| `sky-vista`, `sky-game` | valley at evening; from above like an action RPG | Godot's sky, new sky without and with haze, without clouds, 32 and 96 steps instead of 64 |
| `look-hall`, `-night`, `-toon` | bright windows in a dark hall; night street; cartoon | Godot's glow and tone mapping, with auto exposure, the new look |
| `water-sea`, `-quay`, `-rapids` | open water, harbor, river | No water, a plain transparent sheet, the new water, without its reflections, at 1440p, painted |
| `walls-1`, `-2` | palace hall, plain Godot light | See question 1 |
| `moving-...` | four places with a moving camera, 1280x720 | Contact sheets, not timed |

`Trace Reflections` replaces `Process SSR`. `Mathdot Final Picture` replaces `Glow`, `Auto exposure` and `Tonemap`. The new sky is drawn within `Setup Sky`, its haze also makes `Render Opaque Pass` a little slower. The water is in `Render 3D Transparent Pass`; the waves that it computes before the picture may be missing from the GPU time, so compare "whole frame ms" there too.

## Questions

1. **Is bounced light on walls right on a real card?** On the cloud they were nearly black, because its software driver makes two mistakes with SDFGI: it lacks the texture format for occlusion (`walls-2` uses it, `walls-1` doesn't), and it rounds filtered 8 bit textures (`GALLIVM_PERF=no_aos_sampling` avoids that, and the script sets it). Brightness from 0 to 255 of a wall and of a pillar's shaded side:

   | | Wall | Pillar |
   | --- | --- | --- |
   | Cloud, driver as it is | 25 | 19 |
   | Cloud, rounding avoided | 47 | 34 |
   | Path tracer (how it should be) | 32 | 32 |

   We expect the card to be near the second row in `walls-1`. If it's near the first, plain Godot really is that dark. The numbers are in `results.md`.
2. **Do Vulkan and Direct3D 12 show the same?** `results.md` lists how much each pair of pictures differs. Look at the largest ones. In Direct3D 12, does the water have waves and a light pattern on the ground?
3. **Is it steady in motion?** On the four `moving-` sheets: trails behind edges, smears in the clouds, flicker in reflections. Better still, watch it: open the places as their READMEs say.
4. **Does anything flicker or crash** that the script couldn't notice?

## Pictures to keep

For both drivers: all `together-` pictures, `reflections-palace-2`, `-3` and `-4`, `sky-vista-1` and `-3`, `look-hall-1` and `-3`, `water-sea-2` and `-3`, `walls-1` and `-2`, and the four `moving-` sheets.

## Checked on the cloud, 2026-12-30 (software Vulkan, small pictures)

- **All off, against 80acbce3:** no pixel differs in seven places (sky, film look and water checks). The palace and the street are the same with SDFGI off. With SDFGI on, two runs of the same engine already differ a little there (0.07 to 0.12 of 255 on average), and this build differs from 80acbce3 by no more than that.
- **Each feature alone, against its own branch:** no pixel differs for sky (2 places), film and painted look, water (2 places). Reflections: within that same noise.
- **All four together:** no errors, all 43 rows of the script ran.
- **Vulkan validation:** one kind of message that isn't there with everything off, `VUID-vkCmdPipelineBarrier-srcAccessMask-02815`. It comes from the water, only while it starts (14 times, no matter how many frames), and is most likely harmless.
- **Not checked here:** Direct3D 12, Windows, speed.

All off, and all four on:

![All off](pictures/all_off.jpg)
![All four on](pictures/all_on.jpg)
