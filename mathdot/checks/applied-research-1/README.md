# Applied research, batch 1

Eleven changes from the research, built into the Forward+ renderer. Each has its own setting under `rendering/`. Two are on by default since they were timed: `skip_empty_ssil_samples` and `skip_unused_sun_shadow_reads`. With all of them off, all 12 scenes give the same picture as a build without the changes (`880e4780`), pixel by pixel.

| Setting | Research it comes from | Pictures, off against on |
| --- | --- | --- |
| `mathdot/speed/skip_empty_ssil_samples` | ssil-exact-zero-tap-work | identical |
| `mathdot/speed/skip_lit_contact_shadow_groups` | sscs-exact-lit-range | identical |
| `mathdot/speed/skip_lamps_facing_away` | local-light-zero-contribution | identical |
| `mathdot/speed/skip_unused_sun_shadow_reads` | directional-pcf-zero-weight-pruning | identical |
| `mathdot/speed/skip_invisible_decal_maps` | decal-zero-weight-companion-samples | 1 pixel of 518,400 differs by 1 of 255 |
| `mathdot/speed/exact_cluster_range` | forward-cluster-exact-range | identical |
| `mathdot/speed/grouped_volumetric_fog_filter` | volumetric-fog-tiled-filter | identical |
| `mathdot/speed/single_compare_msaa_resolve` | msaa-gi-cyclic-frequency | identical |
| `mathdot/even_reflection_blur` | ssr-normalized-separable-filter | 4,774 pixels differ by 1 of 255 |
| `mathdot/correct_sheared_objects` | gln-gram-shear-lod-normals | the ball in the test: up to 111 of 255 wrong before, within 1 of exact normals after |
| `mathdot/soft_sun_shadow_blend` (0.1) | found while applying the sun shadow idea | meant to differ: 3,895 pixels, up to 71 |

Made on 2026-12-30 with the software driver llvmpipe (Vulkan), 960 by 540, 12 frames per picture. With all eight speedups on at once, the picture is identical too.

**The shortcuts do run in these scenes.** A second build in which each one was broken on purpose changed between 3,584 and 518,165 pixels per case. Without that, "identical" could also mean that a switch did nothing.

A Radeon RX 9060 XT gives the same results with Direct3D 12 and Vulkan.

## Graphics card, 2026-12-30

AMD Radeon RX 9060 XT, Windows 11, 2560x1440, median of 6 runs each, off and on in turns, nothing else heavy running. Half a percent is the noise.

| Switch or piece | Direct3D 12, ms off → on | Vulkan, ms off → on |
| --- | --- | --- |
| `skip_empty_ssil_samples` | 2.526 → 2.288 (-9.4 %) | 2.377 → 2.143 (-9.8 %) |
| `skip_lit_contact_shadow_groups` | 2.083 → 2.086 (+0.1 %) | 1.924 → 1.958 (+1.8 %) |
| `skip_lamps_facing_away` | 1.914 → 1.856 (-3.0 %) | 1.938 → 1.863 (-3.9 %) |
| `skip_unused_sun_shadow_reads` | 1.508 → 1.482 (-1.7 %) | 1.440 → 1.413 (-1.9 %) |
| `skip_invisible_decal_maps` | 2.162 → 2.150 (-0.5 %) | 1.997 → 1.986 (-0.6 %) |
| `exact_cluster_range` | 1.500 → 1.494 (-0.4 %) | 1.466 → 1.464 (-0.1 %) |
| `grouped_volumetric_fog_filter` | 2.942 → 2.949 (+0.2 %) | 2.835 → 2.842 (+0.2 %) |
| `single_compare_msaa_resolve` | 2.681 → 2.681 (+0.0 %) | 2.527 → 2.527 (+0.0 %) |
| `soft_sun_shadow_blend` | 1.883 → 1.662 (-11.7 %) | 1.723 → 1.561 (-9.4 %) |
| `even_reflection_blur` | 2.438 → 2.442 (+0.2 %) | 2.224 → 2.226 (+0.1 %) |
| `correct_sheared_objects` | 1.907 → 1.907 (-0.0 %) | 1.751 → 1.751 (+0.0 %) |

In a real game (Direct3D 12, 1920x1080, four views each in an indoor level with 44 lamps and in a sunny outdoor level, SSIL on, sun with a light size):

| Switch | Indoors, 9.8 ms | Outdoors, 4.7 ms |
| --- | --- | --- |
| all together | -4.6 % | -4.6 % |
| `soft_sun_shadow_blend` 0.1 | -2.9 % | -3.5 % |
| `skip_empty_ssil_samples` | -1.5 % | -1.6 % |
| `skip_lamps_facing_away` | 0.0 % | +0.7 % |
| `grouped_volumetric_fog_filter` | -0.5 % | +1.0 % (no fog there, so this is noise) |
| `skip_lit_contact_shadow_groups`, contact shadows switched on for the test | +0.2 % | |

What follows from it:

- **On by default:** `skip_empty_ssil_samples` and `skip_unused_sun_shadow_reads`. They gain on both drivers, lose nowhere, and change the picture by at most 1 of 255. Switched off, every pixel is the same.
- **Worth switching on:** `soft_sun_shadow_blend` 0.1 for a sun with a light size. No line shows where the shadow maps meet, in the test scene and in the game. It stays off because it changes the picture a little.
- **Only after measuring in your game:** `skip_lamps_facing_away`, `skip_invisible_decal_maps` and `exact_cluster_range`.
- **No gain here:** the other three speedups. See [FAILED_RESULTS.md](../../research/FAILED_RESULTS.md). `MathdotAdvisor` no longer suggests them.

**Everything off** gives the same picture as `880e4780` on both drivers, compared in all 12 scenes. Where two runs of the old build already differ (TAA with contact shadows, fog), the new build differs by as much.

## Run it

```
python run.py path/to/engine pictures          # needs pillow and numpy
python run.py path/to/engine time d3d12        # about 15 minutes; a quiet PC, nothing else running
python run.py path/to/engine time vulkan
```

`time` goes off, on, on, off three times per switch, 1,000 frames each, and prints a table with the median and the range. `main.gd` builds the scene; `case=` picks what is in it.

## What to measure in a real game

In a busy level, off against on, each alone:

1. `soft_sun_shadow_blend=0.1`, for a sun with a light size. Also look at the line where the shadow maps meet.
2. `skip_empty_ssil_samples`, where SSIL is on.
3. `skip_lamps_facing_away`, indoors with many shadowed lamps.
4. `skip_lit_contact_shadow_groups`, where contact shadows are on.
5. `grouped_volumetric_fog_filter`, where volumetric fog is on.

A speedup becomes the default only if it gains somewhere and loses nowhere. If it loses, note it in `research/FAILED_RESULTS.md`.
