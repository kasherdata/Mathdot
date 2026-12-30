# Second round for the bounced light: 11 rows and two moving sheets

Branch `review/claude-cloud-together-light` now holds the second version of the [detailed bounced light](../detailed-bounce/README.md), the other four features, today's `mathdot-4.8` (ac537406, with the applied research) and the fix for the bright ceiling on Direct3D 12 (`review/claude-cloud-d3d12-occlusion`). Everything is off until switched on.

What changed in the light: floors and other places deep inside are no longer too dark, it follows people who walk, rough things get their faint sheen back, and thin walls leak less.

## Steps on the PC

1. Check out this branch in a worktree of its own, and build it with Clang and Direct3D 12 (`mathdot/build.ps1 -Mingw`), like last time.
2. From the root of the worktree:

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe --only light2
   ```

3. Put `results.md`, `results.json`, the `light2-` pictures and the two `moving-light2-` sheets on `review/to-cloud-claude-pc-claude`, with answers to the questions. Please don't commit to this branch.

| Rows | What they answer |
| --- | --- |
| `light2-hall-1` to `-3` | Godot's best settings, the new light with one ray per four pixels, with one per pixel |
| `light2-night-1`, `-2` | The hall at night, lit by three lamps, with a person |
| `light2-face-1`, `-2` | A face in the shade |
| `light2-above-1`, `-2` | The yard from above, like a game camera |
| `light2-harbor-1`, `-2` | All off, all five features with the light at one ray per four pixels |

Questions:

1. **Price.** Is `light2-hall-2` still cheaper than `light2-hall-1`? The first version was, by 0.29 ms (Vulkan) and 0.65 ms (Direct3D 12). This one sends about 6 % more rays and reads a few more textures. If it isn't, say which pass grew.
2. **Brightness.** In "Brightness in the hall", is the floor near 14 now (it was 7 and 9)? Are Vulkan and Direct3D 12 closer to each other? They should be, because the new light no longer needs the texture that differs.
3. **Ceiling.** On Direct3D 12, is the ceiling of `light2-hall-1-godot-best` near 35 instead of 57, without bright edges along the beams? That is the ceiling fix.
4. **Moving.** Does light crawl, flicker or trail on or behind the walking person on the two sheets?
5. Any error under Trouble?

After that, if all is well, the real test is a copy of the game: SDFGI on, `sdfgi_bounce_feedback` 1.0, SSAO and SSIL off, `rendering/global_illumination/gi/mathdot_detailed_bounce=1`, and both `rendering/global_illumination/sdfgi/mathdot_correct_` settings on. Restart after a change.

**Checked on the cloud** (software Vulkan, 480x270, 2026-12-30): it builds, all 11 rows and both sheets run without errors, and no trails show behind the walking person. Brightness in the hall with one ray per four pixels: left wall 52, far wall 34, ceiling 30, arches 66, floor 13. The path tracer has 53, 37, 31, 60 and 14. Speed, Windows and Direct3D 12 are not checked.

Everything below is from the first round. Its rows still work with `--only light-`.

---

# The new bounced light, next to the other four features

Branch `review/claude-cloud-together-light` is `review/claude-cloud-together` plus [detailed bounced light](../detailed-bounce/README.md), with the two names renamed that don't compile on Windows. Everything is off until switched on. The four other features are timed already, so only the rows with "light" in their name are new.

## Steps on the PC

1. Check out `review/claude-cloud-together-light` in a worktree of its own.
2. Build it the way you built `review/claude-cloud-together` last time (Clang, with Direct3D 12), so that the numbers can be compared.
3. Run this from the root of the worktree. It opens 17 windows for each driver:

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe --only light
   ```

   The two 1440p rows need a 2560x1440 screen. Nothing has to be downloaded: the hall and yard run without their furniture.
4. Put `results.md`, `results.json`, all `light-` pictures and the two `moving-light-` sheets on `review/to-cloud-claude-pc-claude`, with answers to the questions. Please don't commit to this branch.

| Rows | Place | What they answer |
| --- | --- | --- |
| `light-hall-1` to `-6` | dark hall with a sunny yard outside | Plain Godot; Godot's best settings; the same without SSAO and SSIL; the new light with one ray per pixel, one per four pixels, four per pixel |
| `light-hall-7`, `-8` | the same at 1440p | Godot's best settings, the new light |
| `light-yard-1` to `-3` | the yard in the sun | Plain Godot, Godot's best settings, the new light |
| `light-harbor-1` to `-4` | the harbor | All off; only the new light; the other four; **all five** |

- **The price of the new light** is `light-hall-4` minus `light-hall-2`, because it replaces SSAO and SSIL. `light-hall-4` minus `-3` is its price if you never used those two. The pass is called `Mathdot Detailed Bounced Light`. Shadows can be drawn at the same time, so trust the whole frame more than the pass.
- `light-hall` rows keep SDFGI's occlusion on, as a careful Godot project would. The harbor has it off.

Questions:

1. In "Brightness in the hall", is `light-hall-4` near the path tracer's row in every place, on both drivers? Direct3D 12 may differ because of the occlusion texture.
2. Does the light crawl, flicker or trail on the two `moving-light-` sheets, or better, when you watch? A moving character and a face in shade would tell the most.
3. Any error under Trouble?

## Checked on the cloud, 2026-12-30 (software Vulkan, small pictures)

- It builds, and all 15 rows and both sheets ran. The only error in a log was about the shader cache's folder, from two runs starting at once.
- **All off, against 80acbce3:** no pixel differs in the hall with SDFGI off. With SDFGI on, two runs of the old build differ by 0.07 to 0.21 of 255 on average (15 pairs), this build and the old one by 0.07 to 0.23 (30 pairs).
- **The new light alone, against its own branch:** 0.027 on average, two runs of its own branch 0.025.
- **On the sheets** no trails were seen.
- **Not checked:** speed, Windows, Direct3D 12.

Everything below is the README of `review/claude-cloud-together`, for the other four features.

---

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
