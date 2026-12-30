# Applied research, batch 1

Eleven changes from the research, built into the Forward+ renderer. Each has its own setting under `rendering/`, off by default. With all of them off, the shaders expand to the code they had before. That comes from reading them; no picture was compared with a build without the changes.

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

**Not known yet:** any time on a graphics card, and Direct3D 12. A software driver can't answer either.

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
