# All new picture features in one build, fourth round

> **This branch, `review/claude-cloud-clean-edges`,** is `review/claude-cloud-together-4` (6b3ec4b5) plus [clean edges](../clean-edges/README.md), which take the place of TAA. If both should be timed, build this branch in step 1: one build is enough. Everything below also works here, with one more row, `running-4` (23 instead of 22).

> **This branch, `review/claude-cloud-arches`,** is `review/claude-cloud-clean-edges` (614aae4a) plus one repair of the bounced light: the wall with the arches no longer gets too much blue ([why](../../research/detailed-bounce/README.md#shine-that-only-the-camera-gets)). To check it, `--set light3` is enough: `hall` and `hall-turned` should be as close to the path tracer as before or closer (4.7 and 4.9 on the cloud), and `new` should cost the same as last time.

Branch `review/claude-cloud-together-4`. It holds today's `mathdot-4.8` (bf6c9467, with the finished picture) and everything the cloud has published for Mathdot's picture, each off until switched on. It replaces `review/claude-cloud-together-3`, `-reflections-3` and `-visible-gi-3`.

**New since round 3:**

- **Cloth** is worked out beside the frame instead of within it.
- **Lamp shadows:** the eight lamps that bring the most light get full maps by themselves, the others run at half the size.
- **Traced reflections:** smoothing reads about half as much. 48 % less time on the software driver, pictures 0.11 of 255 apart. A hit reads its cascade by a constant number, as in `sdfgi_integrate.glsl`.
- **Bounced light:** cascades marked for Vulkan, reflections on polished floors no longer count as light (ceilings and arches were too bright and too blue), and walls at an angle get their sunlight.
- **Orange specks in the water:** the water drew its highlights of lamps as if they were points. They're soft now.
- **Blue leaves on Vulkan:** `trace_voxels()` in `detail_gi.glsl` left its light unset when a ray met nothing. **Not confirmed on a card yet.**

| Feature | Switch | Details |
| --- | --- | --- |
| Traced reflections | project setting `rendering/mathdot/traced_reflections/enabled`, plus SSR and SDFGI in the Environment | [traced-reflections](../traced-reflections/README.md) |
| Bounced light with detail | `rendering/global_illumination/gi/mathdot_detailed_bounce` 1 to 3, plus SDFGI, without SSAO and SSIL | [detailed-bounce](../detailed-bounce/README.md) |
| Sky, haze, cloud shadows | `AtmosphereSkyMaterial`; `rendering/mathdot/atmosphere/haze_and_cloud_shadows` | [sky-look](../sky-look/README.md) |
| Film and painted look (per level) | `Environment > Mathdot Look`, or `rendering/mathdot/final_picture/look` for all | [final-picture](../final-picture/README.md) |
| Water | node `MathdotWaterBody3D` | [water](../water/README.md) |
| Shadows for every lamp, also off screen and in fog | `rendering/mathdot/lamp_shadows/enabled` | [lamp-shadows](../lamp-shadows/README.md) |
| Stone with real depth | `StandardMaterial3D > Height > Relief` | [relief](../relief/README.md) |
| Light through leaves | `StandardMaterial3D > Leaves` | [leaves](../leaves/README.md) |
| Skin of real size | `rendering/mathdot/skin/real_size` | [skin](../skin/README.md) |
| Hair | `StandardMaterial3D > Shading > Specular Mode: Hair` | [hair](../hair/README.md) |
| Fire, smoke, spells, shimmer | node `MathdotFire3D` | [fire](../fire/README.md) |
| Capes and robes that move | node `MathdotCloth3D` | [cloth](../cloth/README.md) |
| Eyes | `MathdotEyeMaterial` | [eyes](../eyes/README.md) |
| Motion blur | `rendering/mathdot/motion_blur/enabled` | [motion-blur](../motion-blur/README.md) |

It also has the fix for SDFGI's occlusion on Direct3D 12 (light through ceilings), which is always on.

## Steps on the PC

1. Check out `review/claude-cloud-together-4` in a worktree of its own, and build it like last time (Clang, with Direct3D 12, `optimize=speed` or better).
2. Close what else uses the graphics card. Run this from the root of the worktree and leave its windows alone:

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

   22 rows and one moving sheet, first with Direct3D 12, then with Vulkan: only what should have changed. `results/results.md` is written again after each row, so it can be stopped at any time. Finished rows are kept when it starts again.
3. Put `results/results.md`, `results/results.json`, the pictures and your answers on `review/to-cloud-claude-pc-claude`. Please don't commit to this branch.

`--set short` is the whole list of round 3, `--set more` has single features from nearer, `--set light3` all rows of the bounced light.

| Rows | What they answer | Round 3 (Direct3D 12, Vulkan) |
| --- | --- | --- |
| `above-1`, `-2`, `-3`, `-4`, `-11` | The square from an action RPG's camera: off, then reflections, bounced light, lamp shadows and cloth alone | reflections 1.58, 1.78 ms; bounced light 1.15, 1.34 ms; lamp shadows 1.71, 1.91 ms |
| `above-12` | Eleven features together | 6.71, 6.80 ms on top |
| `running-1`, `-3` | The camera goes along with a running hero: off, all on | |
| `lamps-20` | 20 lamps: no shadows, the new ones (`-2`), a full map for each by the new setting (`-5`), Godot's shadow maps | |
| `cloth-1`, `-2` | Six figures with a cape and a robe, on bones and moving. Look at **whole frame ms** | about 4.4 ms of processor time for one figure |
| `above-13`, `-14` | All off and all on at 1440p (needs a 2560x1440 screen) | 17.0, 16.3 ms for a whole frame |
| `light3-face`, `light3-hall` | Bounced light in the shade and in a hall, Godot's best and the new one | |
| `light3-hall-turned` | The same hall turned by 45°, Godot's best and the new one | |

## Questions

1. What do cloth, lamp shadows, reflections, bounced light and all together cost now, at 1080p and 1440p?
2. `lamps-20-2` or `-5`: which is cheaper on the card? If a map for every lamp is, `full_maps` should be higher by default.
3. **Are the leaves green on Vulkan** in `running-3-all-on` and on the moving sheet?
4. **Are the orange specks gone** from the water in `above-12` and `running-3`?
5. **Are both faults of the bounced light gone, on both drivers?** Two tables in `results.md` tell:
   - "Brightness in the hall": ceiling and wall with arches. A path tracer has 32 and 61, the cloud 31 and 65. On this branch the blue on the arches is repaired.
   - "Against a path tracer": `face` 5.5, `hall` 5.1 and `hall-turned` 5.4 on the cloud. The card had 5.7, 7.2 and 7.5 before.
6. "Vulkan against Direct3D 12": below 1 for the `light3` rows?
7. Anything under Trouble? Trails, flicker or crawling on the moving sheet, or when you watch?

## Checked on the cloud, 2026-12-31 (software Vulkan, small pictures)

- **All off, against `mathdot-4.8` (bf6c9467):** no pixel differs in 17 of 17 places. SDFGI was off there, because two runs of one engine already differ a little with it.
- **Each feature alone, against `review/claude-cloud-cheaper`:** no pixel differs for lamp shadows (20 lamps, and in fog), stone, leaves, skin, hair, cloth, eyes and motion blur, eleven places in all. That was before the last merge, which only touched the bounced light. Its shaders are those of `visible-gi-3` plus the line for the leaves, and it is as close to the path tracer.
- **All together:** no errors in the square, still and with the running camera, nor with cloth, eyes or 20 lamps from near. Vulkan's validation has the same three kinds of messages as `mathdot-4.8` with everything off: the software driver can't filter SDFGI's occlusion texture.
- **The script:** the first 18 rows and the sheet ran, and so did the new light in both halls.
- **Windows:** the changed files went through a Windows compiler (MinGW, checking only), apart from the Direct3D 12 driver file, a few editor files, `register_scene_types.cpp` and those that need other libraries. That found a variable called `far` in the cloth, which is a macro on Windows. It has another name now.
- **Not checked:** speed, Direct3D 12, a full Windows build.

The lamps of the square hang 12 cm higher than in round 3. Right above their posts, they rightly threw a wide dark disc around each. That doesn't change the cost in any way we would expect.

New keys of the square: `mirror=0` (no reflections in the water), `cam=sea`, `night=1`.

## Changed while merging

From the third round:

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
