# All new picture features in one build, sixth round

Branch `review/claude-cloud-together-6`. One engine for everything that is published, so that features no longer need a build each. Everything starts off, apart from repairs. It replaces `review/claude-cloud-together-5`.

| Merged | Commit |
| --- | --- |
| `review/claude-cloud-together-5` (`mathdot-4.8` a3d52a8b and the nine branches of the fifth round) | 208e1b45 |
| `review/claude-cloud-shaded-sides` | 91c88a2c |
| `review/claude-cloud-spell-bounce` | a0f56f05 |
| `review/claude-cloud-fog-smoke-beams` | 571af2e2 |
| `review/claude-cloud-see-through` | ab0ee9fb |
| `review/claude-cloud-layered-surfaces` | 89b62250 |

Not in it: soft flesh, Anti-Lag, ray tracing, frame generation, the Dots modules, and what else is in `review/claude-release-2027-01`.

**Together with `review/claude-release-2027-01` (e393d267):** both start from together-5. A trial merge clashes in two files, `mathdot/SOURCES.md` (keep both) and `modules/mathdot_fire/shaders/fire_shadow.gdshader` (keep the side of this branch: it holds the same repair of explosions, and more).

![The hall with every switch off, and with every switch on](pictures/january.jpg)

Top: every switch off. Bottom: every switch on. Plants, glass, water on the floor, gold leaf and the fire stand there in both.

## Switches of 1 January

| Feature | Switch | Details |
| --- | --- | --- |
| Bounced light no longer darkens round and bumpy things | none, a repair of `mathdot_detailed_bounce` | [shaded-sides](../shaded-sides/README.md) |
| Spells light the room in the same frame | `rendering/mathdot/spell_bounce/enabled`, SDFGI, and `Bake Mode` = `Instant` on the light | [spell-bounce](../spell-bounce/README.md) |
| Lamps and spells make beams and shadows in fog, smoke and gas | `rendering/mathdot/smoke_light/enabled`, best with `rendering/mathdot/lamp_shadows/enabled` | [fog-smoke-beams](../fog-smoke-beams/README.md) |
| See-through things in the right order for each pixel | `rendering/mathdot/sorted_layers/enabled` | [sorted-layers](../sorted-layers/README.md) |
| Water, varnish, dust and gold leaf on a material | `StandardMaterial3D`: Film, Dust, Gold Leaf | [layered-surfaces](../layered-surfaces/README.md) |

## What doesn't work well together

1. **Sorted layers and half-size smoke.** With `sorted_layers` on, smoke, spells and glass are drawn at full size, and `half_size_effects` brings nothing. Choose one: the right order, or the cheaper smoke. `palace-7` and `palace-16` show what each costs.
2. **Spell bounce and what isn't solid.** Fog, smoke, gas and glass get the spell's direct light, not the light that it throws off the walls.
3. **Spell bounce and mirrors.** A polished or wet floor shows a soft glow of the wall that a spell lights, not a sharp image from `spell_bounce` itself. Traced reflections stay as sharp as before.
4. **Film look and flames.** In this hall, `final_picture/look` 1 turns the white core of a flame into a flat yellow, and with `smoke_light` the lit haze around it takes more of its contrast. Both do what they should, but fire may need more strength. To judge by eye on a real screen.
5. **Film of water and hair.** The layers don't work with `specular_hair` or with per-vertex shading.

## Switches of 31 December

| Feature | Switch | Details |
| --- | --- | --- |
| Stained glass | node `MathdotStainedGlass`; `rendering/mathdot/projectors_in_volumetric_fog` for colored haze; `rendering/mathdot/correct_area_light_pictures` with `follow_daylight` | [stained-glass](../stained-glass/README.md), [daylight](../stained-glass-daylight/README.md) |
| Clothes with living plants | node `MathdotLivingClothing3D` | [living-clothing](../living-clothing/README.md) |
| Lamps mirrored in polished floors | `rendering/mathdot/correct_lamp_size_reflections`, shader piece `glinting_floor` | [lamp-reflections](../lamp-reflections/README.md) |
| Smoke and spells at half size | `rendering/mathdot/half_size_effects/mode` | [half-size-effects](../half-size-effects/README.md) |
| Reflections of area lights | `rendering/mathdot/correct_area_light_angles` | [area-light-angles](../area-light-angles/README.md) |
| Skin, hair and eyes in a talk | `rendering/mathdot/skin/real_size`, `specular_hair`, `MathdotEyeMaterial` | [talk-skin-hair](../talk-skin-hair/README.md) |
| Clean edges | `rendering/mathdot/clean_edges/enabled` | [clean-edges](../clean-edges/README.md) |

The older ones:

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

## Steps on the PC

1. Check out `review/claude-cloud-together-6` in a worktree of its own, and build it like last time (Clang, with Direct3D 12).
2. Run this from the root of the worktree and leave its windows alone:

   ```
   python mathdot\checks\together\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

   21 rows and one moving sheet, first with Direct3D 12, then with Vulkan. `results/results.md` is written again after each row, so it can be stopped at any time.
3. Put `results/results.md`, `results/results.json`, the pictures and your answers on `review/to-cloud-claude-pc-claude`. Please don't commit to this branch.

`--set changed` is the list of round 4, `--set short` of round 3, `--set light3` the bounced light.

| Rows | What they answer |
| --- | --- |
| `palace-1` | The hall with everything off |
| `palace-2` to `-5` | Stained glass, plants on the robe, lamps in the floor, angles of the light panel: one at a time |
| `palace-6`, `-7` | Nine clouds of smoke, at full and at half size |
| `palace-8` | The new ones together |
| `palace-9` | With the older ones too: reflections, bounced light, lamp shadows, film look |
| `palace-10` | Water on the floor, gold leaf and dust on the columns. Compare with `palace-1` |
| `palace-11`, `-12` | A burning ball with the detailed bounced light, without and with `spell_bounce` |
| `palace-13`, `-14` | The same ball with lamp shadows, without and with `smoke_light` |
| `palace-15`, `-16` | A glass ball, three crossing panes and nine clouds, without and with `sorted_layers` |
| `palace-17`, `-18` | Everything stands there: all switches off, all switches on |
| `palace-above-1` to `-3` | From a game's camera: all off, all of December on, everything on |

`palace-1` to `-9` and `palace-above-1` are the rows of round 5, so results of together-5 can be compared with them.

## Questions

1. What does each feature cost in one hall, and all together? `palace-9` against `palace-18` is what January adds.
2. "Vulkan against Direct3D 12": which rows differ by more than 1?
3. Anything under Trouble? Trails, flicker or crawling on the moving sheet, or when you watch?
4. `python mathdot\checks\relief-light\run.py ENGINE d3d12 time`: what do the repaired shadows of `deep_relief` cost, and are the bands gone with Direct3D 12 too?

5. Is the picture of `palace-10` the same with Direct3D 12? Puddles that mirror the sky and not the hall mean that the new 16 bit buffer lost its lower half.

## Checked on the cloud, 2027-01-01 (software Vulkan, small pictures)

- **All off, against `mathdot-4.8` (a3d52a8b):** no pixel differs in 28 of 30 pictures. In the other two, with Godot's own screen-space reflections, 16 and 6 pixels differ by one step of 255. That comes from `layered-surfaces`, which rounds the normals that reflections read, whether a material has layers or not. SDFGI was off in all of them.
- **Two repairs change pictures with everything off,** on purpose: explosions light the room again when `light_shadows` or lamp shadows are on, and `mathdot_detailed_bounce` no longer darkens round things.
- **The five new ones, each against its own branch:** no difference with wet and gilded balls, puddles, puddles with SSR, sorted glass and smoke, beams in fog, beams in flat smoke and spell light with SDFGI and with the detailed bounced light (there the raw light is the same too). Gas and moving hair with TAA differ by 0.65 and 0.014 of 255. Two runs of one engine differ by 0.52 and 0.009.
- **Shaded sides** has no picture of its own here. The spell light with the detailed bounced light runs the same code, and is the same.
- **The older ones, against together-5:** no pixel differs in 30 pictures.
- **All together:** no errors in the hall, still, with a flying fire and from above, nor with one of the new ones left out at a time.
- **Tests:** all 157 of Mathdot's, all 103 marked `[Fork]` and all 317 with a scene pass. Of Godot's other tests the same four fail as in round 5, because of this cloud: it lacks IPv6, and its build lacks the advanced text server.
- **Like the PC builds it:** a Linux build with `scu_build=yes` has no errors. The changed files also pass a Windows compiler (MinGW, checking only), apart from what round 5 names.
- **Not checked:** speed, Direct3D 12, a full Windows build, FSR 4.

## Solved while merging

- **`detail_gi.glsl`:** blurry reflections use the direction of the film, and the repaired average of shaded sides. Both changed the same line.
- **`rendering_server.cpp`:** the new settings stand one after the other.

From round 5:

- **Advisor:** two branches count area lights. Both counts are in the same place now. Kept one after the other, the second would never have run.
- **Fog:** the lamp shadows' opacity and the colors of projected glass are in the same spot of `volumetric_fog_process.glsl`, and both work.
- **Light shader:** the strand light of hair and the formula for lamps with a size stand one after the other.
- **Settings:** Mathdot's settings are sorted by name in `ProjectSettings.xml`.

## What was new in round 4

- **Cloth** is worked out beside the frame instead of within it.
- **Lamp shadows:** the eight lamps that bring the most light get full maps by themselves, the others run at half the size.
- **Traced reflections:** smoothing reads about half as much. 48 % less time on the software driver, pictures 0.11 of 255 apart. A hit reads its cascade by a constant number, as in `sdfgi_integrate.glsl`.
- **Bounced light:** cascades marked for Vulkan, reflections on polished floors no longer count as light (ceilings and arches were too bright and too blue), and walls at an angle get their sunlight.
- **Orange specks in the water:** the water drew its highlights of lamps as if they were points. They're soft now.
- **Blue leaves on Vulkan:** `trace_voxels()` in `detail_gi.glsl` left its light unset when a ray met nothing. 

## Changed while merging in earlier rounds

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
