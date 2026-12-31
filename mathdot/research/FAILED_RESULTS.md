# Failed results, 2026-12-29

For Grumbus, and for anyone who takes up the held work. This lists everything that failed while the finished work was merged and tested, so nobody has to find it out again. What passed is in [GPU_FIXTURE_RESULTS.md](GPU_FIXTURE_RESULTS.md) and on the [board](../SWARM_BOARD.md).

Windows results are from a PC with an AMD Radeon RX 9060 XT, Vulkan 1.4.367, Mobile renderer, engine at be48cb01. Each graphics card fixture ran once.

## Graphics card fixtures: 3 of 12 failed

None of them is part of the engine. All three stay on HOLD. The complete output is next to each fixture, and the row numbers are positions in its `fixture.json`.

### anisotropic-ggx-half-product

[Output](anisotropic-ggx-half-product/gpu-fixture/result-2026-12-29.log). 98 failed checks, two for each of 49 rows.

- The rescue itself works: all 162 promoted rows pass, with a largest error of 4.7e-7. All status counts are as expected.
- What fails is the ordinary path that the classifier (status 2) leaves alone: in 49 of 121 rows its half precision result is infinite or wrong on this card, where the CPU model expected a usable number. The true values are small, for example 0.21 in row 144.
- Rows 144 to 179 fail without exception. They are the `aligned` family with alpha 0.125 and 0.2. The others, `oriented` with an alpha of 0.13 to 0.17 where looked at, are 245, 248, 255, 264, 269, 280, 289, 290, 300, 306, 320, 323 and 327.
- `raw_D_invalid` is 305 and `raw_G_invalid` is 0, so the distribution term overflows and the visibility term doesn't.
- So the classifier's limit is too optimistic for this card. Before another try, it would have to send these rows to the promoted path too.

### bilinear-pom-first-root

[Output](bilinear-pom-first-root/gpu-fixture/result-2026-12-29.log). 118 failed checks.

- In both texture formats, rows 197, 204 and 211 get status 0 instead of 1. All three are `seam_boundary` rays that start exactly at u = 128, the edge of the 128 texel tile, and move away from it at (-3, -2). That gives [13, 213, 3] instead of [10, 216, 3], and [16, 210, 3] instead of [13, 213, 3].
- With R16F textures (format 1), 110 first roots are off by more than the allowed 2e-5, by up to 6.9e-4. With R8 textures (format 0) the largest error is 1.4e-7.
- The R16F roots do fit the texture that the card read: the depth left over at the root is at most 5.6e-6. This suggests that the CPU reference and the uploaded texture round heights to half precision differently. That is a guess and wasn't checked.
- The old linear search is far worse on the same rays, with errors up to 0.87, so the method may still be worth it once both points are solved.

### stable-hg-sky-phase

[Output](stable-hg-sky-phase/gpu-fixture/result-2026-12-29.log). 124 failed checks.

- 25 point rows between 409 and 447 differ from the reference, and at least one is infinite. All have g = ±0.99999994, the last number before 1. The reference there is between 3e11 and 4.5e13.
- 37 lookups in the half-float table are off by more than 1%, by up to 186%: rows 801 to 824, 900 to 922, and 1103, 1108, 1110 and 1120, each range with gaps. They belong to three layers: g = 0.999999 (layer 3) and 0.99999994 (layer 4), both with a cap of 0.00465, about the size of the sun, and g = 0.9999 with a cap of 0.1 (layer 6). The other four layers have no failure.
- Reading the table by hand gives the same errors as the sampler (they differ by at most 2.9e-4). So the filtering isn't at fault, but the table or the way it is addressed.

### Not run

`bc5-joint-normal-quality` needs its own preparation first.

## Staged publication: 11 of 19 tests fail on Windows

`owned-project-staged-publication/test_p0_artifact_gate.py`, 3 failures and 8 errors.

- Ten come from one cause. The gate opens files with `os.O_NOFOLLOW`, which Python doesn't have on Windows, so it refuses with `nofollow_unavailable` or stops. `os.O_DIRECTORY`, which it uses to flush folders, would be the next obstacle.
- `test_fixed_scene_symlink_refused` can't make its symbolic link without administrator rights (WinError 1314).

Refusing is the safe outcome, but it means the prototype can't publish anything on Windows. HOLD. For assets, `tools/agent/assets` does this on Windows and Linux.

## Engine tests

- **Windows:** none failed.
- **Linux, in the cloud:** 1 of 1,671 failed. `resolve_hostname` needs IPv6, which that machine lacks. It failed there before the merge too.
- **Linux, by chance:** `native-owned-scene-3d-primitives/test.cjs` stopped in 3 of 5 runs on a 4-core machine, because Jolt printed "job system exceeded the maximum number of jobs". The scene was right each time. In 120 plays each, official 4.8 warned in 24 and Mathdot in 22, so it comes from Godot. The test now accepts that one warning.
- **Before this round, `mathdot-4.8` didn't compile with gcc when tests were on** (be48cb01). Two files were repaired in `review/cloud-linux-build-fixes`, which is merged. Please build with `tests=yes` on Linux before you merge.

## A private game's tests

2,955 tests on Windows, in official Godot 4.8 and in the merged engine.

- 9 fail in both, for reasons in the game.
- 1 more failed only here, by chance: that test file fails in a different place on each run, in both engines.
- 1 more was **a real fault of Mathdot's Windows build, now fixed**. Microsoft's compiler reports script warnings as `VariantUtilityFunctions::push_warning`, where official builds say `push_warning`. The GUT test addon compares that name, so `assert_push_warning` and `assert_push_error` could never pass.

On Linux, 3,168 tests of a newer version of the game: the same 9 fail in both engines, for reasons in the game or by chance. None is specific to Mathdot.

## Where a speed-up is slower

- **Nearest labels** (merged): large graphs with 1 label run at 0.94 and 0.98 times the old speed, and a large grid with 4 labels at 0.98. All larger label counts are faster, and all answers are the same.
- **Columns in bands for the periodic distance transform** (merged): masks of 2000x1500 run at 0.98 times the old speed. Other large images are 1.09 to 1.40 times as fast, with the same answers.

## Couldn't be reproduced

- **Imports aren't the same twice, also in official Godot:** when a whole project is imported again, about 385 of 1,448 high quality compressed JPG textures differ, usually in about 7 of several thousand blocks. Official 4.8 against Mathdot differs in the same way, and 120 of them imported on their own were identical everywhere. The cause is unknown. All 1,704 model files differ between any two imports too. So don't compare whole imports byte for byte; PNG textures, sounds and fonts can be compared.
- **Crash when the editor closes while it still prepares its help** (fix merged): 12 quick closes were clean both with and without the fix. It rests on reading the code only.

## Failed on be48cb01 and pass now

- `capsule-capsule-missed-contact`: 5 failures before the merge, 0 after.
- `sphere-small-chord-entry`: 9 failures before the merge, 0 after.

## Added 2026-12-30: built, checked and taken out again

### omni-pcf-exact-chart-crossing

The math is right: the other half of a dual paraboloid map has the inverse radius, `q / dot(q, q)`, where Godot uses `q * (2 / length(q) - 1)`. But both agree up to the square of the distance from the seam, and a shadow blur rarely reaches 2 % past it. With a shadow blur of 10 and pillars all around the lamp, 1 of 518,400 pixels changed, by 2 of 255. It saves one square root for the few samples that cross. Not worth a setting.

### ss-depth-mip-ownership

The fault is real in the code: in `ss_effects_downsample.glsl`, four threads per layer write each pixel of the fourth depth mipmap, because the second half of the condition compares a value with itself. The repair was built with the ownership from the research. With SSAO at Ultra quality, full size and a wide radius, 11,676 of 518,400 pixels changed, by 1 of 255 at most, on the software driver. A graphics card may order those writes differently, so it could matter more there. It was taken out because it showed no gain. Worth another look only if SSAO or SSIL flickers in large dark areas.

## Added 2026-12-30: built in, but no gain on a Radeon RX 9060 XT

These four settings give the right picture and stay in the engine, switched off. `MathdotAdvisor` doesn't suggest them. Another graphics card may differ, so they can be timed again there. All numbers: [batch 1](../checks/applied-research-1/README.md) and [batch 2](../checks/applied-research-2/README.md).

- **sscs-exact-lit-range** (`skip_lit_contact_shadow_groups`): +0.1 % with Direct3D 12, **+1.8 % with Vulkan** in a scene made for it, +0.2 % in a real game. Finding the depth range costs as much as the search it saves.
- **volumetric-fog-tiled-filter** (`grouped_volumetric_fog_filter`): +0.2 % on both drivers, although it needs a quarter of the texture reads. A likely reason, not checked: the reads come from the cache anyway.
- **msaa-gi-cyclic-frequency** (`single_compare_msaa_resolve`): no difference on both drivers.
- **standard-fog-max-exponential** (`single_exponent_fog`): no difference on both drivers.

Barely above the noise: **forward-cluster-exact-range** (`exact_cluster_range`, -0.4 % and -0.1 %) and **decal-zero-weight-companion-samples** (`skip_invisible_decal_maps`, -0.5 % and -0.6 %). **local-light-zero-contribution** (`skip_lamps_facing_away`) saves 3 to 4 % in its own scene, and nothing in a real game with 44 lamps.

## Added 2026-12-30: three graphics card tests that failed by mistake, looked at again

All three pass on a Radeon once their tests are repaired (`review/claude-earlier-tests-radeon`). Passing means that the formula is right, not that a game looks better.

### bilinear-pom-first-root, in StandardMaterial3D

Built as a switch and taken out again. Godot's deep parallax with 32 layers is already within 0.26 to 0.33 of 255 of a picture with 800 layers, on average, and 0.35 to 0.58 % of the pixels are off by more than 10. The exact way came out at 0.21 to 0.47 and 0.53 to 1.04 %, so no closer. Its smaller mipmaps for long rays may be the reason, which wasn't looked into. No difference could be seen side by side. One scene of cobbles, four variants. The code is kept in `checks/applied-research-5/exact_deep_parallax.patch`. The same search lives on in the shader piece `deep_relief`, where the place of the hit is what makes the visible difference.

### stable-hg-sky-phase

In PhysicalSkyMaterial, the largest difference is 1 of 255 for the exact formula, with an eccentricity from 0.8 to 0.9999. Averaged over the size of the sun, it is 2 of 255 up to 0.99, the largest setting below 1 that the editor offers, and 29 in a few hundred pixels at 0.9999. Godot's formula is good enough for skies. **When to look again:** a glow much narrower than the sun itself.

### anisotropic-ggx-half-product

This is about right results, not speed. Only the Mobile renderer uses half precision, so Forward+ gains nothing. With the Radeon's order of multiplying forced on the software driver, only highlights on brushed metal with a roughness of 0.05 changed: their soft rim turned hard white. At 0.09 and above nothing could be seen. **When to look again:** a Mobile game with polished, brushed metal. Then compute `D` in full precision and end it with `saturateHalf`, as `D_GGX` does.

### ssr-plane-guided-resolve

2026-12-31. Built and compared in Forward+ at 960x540, half-size SSR against full size. **Dropped: it can't be seen, and in one scene it was worse.** The study compared depth alone, but Godot's shader also compares normals and roughness, and that already separates a floor from the people, pillars and rails in front of it.

| Scene | Pixels that change by more than 8 of 255 | Distance to full size there, off and on |
| --- | --- | --- |
| Hall with pillars, rail and figure | 131 of 518,400 | 62.8, 21.8 |
| Polished tables and rails | 791 | 27.1, 10.2 |
| Plain floor | 222, all at the far edge | 70.1, 21.5 |
| Wet stepping stones above water | 1,445 | 39.8, 53.4, with black holes where no sample fits |

The changes are edges one pixel wide. The study's depth slope of 0 where both sides disagree also gave black lines beside thin rails; taking the smaller slope repaired that. Tried once, on Vulkan, with still pictures. The code is kept in `checks/ssr-edges/clean_reflection_edges.patch`. **When to look again:** flat surfaces that face the same way at different heights, seen from far away, with visible flicker while moving.
