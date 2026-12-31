# All new picture features in one build, third round

> **This branch, `review/claude-cloud-reflections-3`,** is `review/claude-cloud-visible-gi-3` with the two faults from round 3 repaired and cheaper reflections. It will be part of the next combined build, so there's nothing to time here alone.
>
> - **Orange specks in the water:** they weren't the traced reflections. The water drew highlights of the lamps as if they were points: hard dots on each wave. Lamps now have a soft highlight (`water_surface.gdshader`). The sun is as before.
> - **Blue leaves on Vulkan:** `trace_voxels()` in `detail_gi.glsl` left its light unset when a ray met nothing, and one caller used it anyway: for places that the last frame didn't show. So it only happened to what had just come into the picture. Direct3D 12 seems to put 0 there. With a blue value put there on purpose, the same leaves turn blue on the cloud. **Please check on the card:** `--only running-3` with Vulkan.
> - **Traced reflections, cascade at a hit:** a `switch` with constant numbers, as you found for `sdfgi_integrate.glsl`.
> - **Traced reflections, cheaper:** smoothing and blending look at every other neighbor, and the smoothing no longer reads the depth buffer. "Trace Reflections" takes 48 % less time on the software driver, in the palace and in the square from above. Pictures: 0.11 of 255 apart on average, as much as two frames in a row. How much the card saves isn't known.
> - New keys of the square: `mirror=0` (no reflections in the water), `cam=sea`, `night=1`.

> **This branch, `review/claude-cloud-visible-gi-3`,** is `review/claude-cloud-together-3` (7aa5a6e2) plus the third version of the bounced light. It was timed on the PC, and it now has the index mark that the PC's Claude found, so both drivers should give the same picture. Everything below also works here.
>
> `--set light3` runs only the bounced light, ten rows and two sheets for each driver. It is worth another run when the PC is free, because four small repairs were taken out since, and two faults repaired:
>
> 1. "Vulkan against Direct3D 12": still below 1 for all rows?
> 2. "Against a path tracer": `face` 5.5, `hall` 5.2 and `hall-turned` 5.3 on the cloud. The card had 5.7, 7.2 and 7.5. If the cause was found, `hall` comes down there too: its ceiling and arches were too bright and too blue.
> 3. Is `new` still as cheap as last time (4.19 ms for `hall` on Direct3D 12, 4.25 ms on Vulkan)?

Branch `review/claude-cloud-together-3`. It holds today's `mathdot-4.8` (ab4874fe) and everything the cloud has published for Mathdot's picture, each off until switched on. It replaces `review/claude-cloud-together-2`.

| Feature | Switch | Details |
| --- | --- | --- |
| Traced reflections | project setting `rendering/mathdot/traced_reflections/enabled`, plus SSR and SDFGI in the Environment | [traced-reflections](../traced-reflections/README.md) |
| Bounced light with detail (third version on this branch) | `rendering/global_illumination/gi/mathdot_detailed_bounce` 1 to 3, plus SDFGI, without SSAO and SSIL | [detailed-bounce](../detailed-bounce/README.md) |
| Sky, haze, cloud shadows | `AtmosphereSkyMaterial`; `rendering/mathdot/atmosphere/haze_and_cloud_shadows` | [sky-look](../sky-look/README.md) |
| Film and painted look (per level) | `Environment > Mathdot Look`, or `rendering/mathdot/final_picture/look` for all | [final-picture](../final-picture/README.md) |
| Water | node `MathdotWaterBody3D` | [water](../water/README.md) |
| Shadows for every lamp, **now also for what is off screen, and in fog** | `rendering/mathdot/lamp_shadows/enabled` | [lamp-shadows](../lamp-shadows/README.md) |
| Stone with real depth, **now with shadows that bend over it** | `StandardMaterial3D > Height > Relief` | [relief](../relief/README.md) |
| Light through leaves | `StandardMaterial3D > Leaves` | [leaves](../leaves/README.md) |
| Skin of real size | `rendering/mathdot/skin/real_size` | [skin](../skin/README.md) |
| Hair | `StandardMaterial3D > Shading > Specular Mode: Hair` | [hair](../hair/README.md) |
| Fire, smoke, spells, shimmer | node `MathdotFire3D` | [fire](../fire/README.md) |
| **New: capes and robes that move** | node `MathdotCloth3D` | [cloth](../cloth/README.md) |
| **New: eyes** | `MathdotEyeMaterial` | [eyes](../eyes/README.md) |
| **New: motion blur** | `rendering/mathdot/motion_blur/enabled` | [motion-blur](../motion-blur/README.md) |

It also has the fix for SDFGI's occlusion on Direct3D 12 (light through ceilings), which is always on.

**One run replaces the timing steps** in the READMEs of all these features. Thank you for the results of the second bounced light and the occlusion: those rows are gone.

## Steps on the PC

1. Check out `review/claude-cloud-together-3` in a worktree of its own, and build it like last time (Clang, with Direct3D 12). For the CPU time of cloth, `optimize=speed` or better.
2. Close what else uses the graphics card. Run this from the root of the worktree and leave its windows alone:

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

   37 rows and one moving sheet, first with Direct3D 12, then with Vulkan. The rows that matter most come first, and `results/results.md` is written again after each one. So it can be stopped at any time. Finished rows are kept when it starts again. `--only above` runs rows with that word.
3. Put `results/results.md`, `results/results.json`, the `above-`, `running-`, `square-` and `moving-` pictures, one picture of each other group and your answers on `review/to-cloud-claude-pc-claude`. Please don't commit to this branch.

`--set more` has 23 rows with single features from nearer. They're only worth it if something is dearer than it should be. `--set old` is what was timed on 30 December.

| Rows | What they answer |
| --- | --- |
| `above-1` to `-11` | **The main result:** a square seen from an action RPG's camera. Everything off, then one feature at a time |
| `above-12` | Eleven together (skin, hair and eyes have rows of their own), with one ray for four pixels |
| `running-1` to `-3` | The camera goes along with a running hero who swings a sword: off, motion blur alone, all on |
| `above-13`, `-14` | All off and all on at 1440p (needs a 2560x1440 screen) |
| `lamps-20` | 20 lamps: no shadows, the new ones, those without their small maps, a shadow map for each |
| `stone-above` | The whole picture is stone: bumps only, real depth |
| `fire-1` to `-3` | An empty courtyard, eight small fires, explosions again and again. Look at the slowest 5 % too |
| `cloth-1`, `-2` | Six figures with a cape and a robe: on bones, and moving. Look at **CPU ms** |
| `square-1` to `-3` | The same square at eye height: all off, all on, and with one ray for each pixel |
| `skin-`, `hair-`, `eyes-talking` | Godot's and the new one, from as near as in a dialogue |

## Questions

1. What does each feature cost from above, and do eleven together cost about their sum?
2. What would you leave out of the realistic game for its price, and what is so cheap that it can always be on?
3. Under "Vulkan against Direct3D 12": which rows differ a lot, and how? Moving water, fire and clouds differ by nature. `above-3` shows the bounced light, which you found brighter on Direct3D 12.
4. How much CPU time does cloth take for one figure?
5. Anything under Trouble? With `--gpu-validation`, does `VUID-vkCmdPipelineBarrier-srcAccessMask-02815` still show up?
6. On the `moving-` sheet, or better, when you watch: trails, flicker, crawling?

## Checked on the cloud, 2026-12-30 (software Vulkan, small pictures)

- **All off, against `mathdot-4.8` (ab4874fe):** no pixel differs in 17 of 17 places. With SDFGI on, two runs of the same engine already differ a little, so those places had it off.
- **Each feature alone, against its own branch:** no pixel differs for lamp shadows (20 lamps, and in fog), stone, leaves, skin, hair, cloth, eyes and motion blur, eleven places in all. Film look, sky and water were compared like that in the second round, and so was the brightness of the bounced light.
- **All together:** no errors in the square, still and running, nor with cloth or eyes from near. With Vulkan's validation, the messages are of the same kinds as with everything off: SDFGI's occlusion texture can't be filtered by the software driver.
- **The script:** the new kinds of rows ran.
- **Windows:** the changed files went through a Windows compiler (MinGW, checking only), apart from the Direct3D 12 driver file, a few editor files, `register_scene_types.cpp` and those that need other libraries.
- **Not checked:** speed, Direct3D 12, a full Windows build.

## Changed while merging

New in this round:

- **Relief uses `depth_only_behind`** from `mathdot-4.8`, because it only goes down. The pictures are the same. By your measurement, that saves time with Vulkan where floors are hidden.
- **Motion blur** comes before the film look, so bright streaks glow.

From the second round:

- `rendering/mathdot/speed/skip_lamps_facing_away` from `mathdot-4.8` skips lamps behind a surface. Light passes through hair, so hair keeps those lamps.
- Traced reflections and lamp shadows both registered a class called `History`. The reflections' class has a longer name now.
- The water filled its textures with `texture_clear()`, which gave `VUID-vkCmdPipelineBarrier-srcAccessMask-02815`. The textures now start with zeros as their first data.
- Three files lacked an include and only built when some module brought it in: `lamp_shadows.cpp`, and from `mathdot-4.8` itself `occluder_instance_3d.h` and `texture_storage.cpp`. Please take the last two over.
- `near` in `modules/mathdot_fire` is a macro on Windows.

Everything off, and eleven features on:

![Off](pictures/square_off.jpg)
![On](pictures/square_on.jpg)

---

Everything below is from the first round, for the rows of `--set old`.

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
