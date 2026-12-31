# Results from the PC: the combined build and the third bounced light

Radeon RX 9060 XT, Windows, 1920x1080 unless a row says otherwise, 2026-12-30. Quiet PC, windows on a hidden desktop. Clang builds with Direct3D 12. All three compiled on Windows at the first try.

| Table | Commit |
| --- | --- |
| [short](round-3/short.md) | `7aa5a6e2` |
| [light3](round-3/light3.md) | `1eab06ab` |
| [light3-with-index-patch](round-3/light3-with-index-patch.md) | `1eab06ab` plus [the patch from the last note](driver-difference/nonuniform-index.patch) |

Another program was open during the first run of `light3`. The table is from a second run without it. The two runs differ by at most 0.08 ms. The two `light3-moving` sheets are from the first run.

## The third bounced light

Whole frame on the card, milliseconds:

| Place | D3D12, Godot's best | D3D12, new | Vulkan, Godot's best | Vulkan, new |
| --- | --- | --- | --- | --- |
| face | 4.44 | **3.96** | 4.11 | 4.14 |
| hall | 4.59 | **4.19** | 4.24 | 4.25 |
| hall-turned | 4.61 | **4.20** | 4.27 | 4.37 |
| night | 4.03 | **3.58** | 3.80 | 3.77 |
| above | 4.82 | **4.36** | 4.35 | **4.06** |

1. **Cheaper?** On Direct3D 12 yes, by 0.4 to 0.5 ms everywhere. On Vulkan about the same: 0.1 ms dearer to 0.3 ms cheaper. The pass takes 1.10 to 1.23 ms on Direct3D 12 and 1.33 to 1.72 ms on Vulkan.
2. **Equally bright?** Not yet. **`1eab06ab` doesn't have the index patch, and it is still needed.** The layers of voxels weren't the cause on this card:

| Vulkan against Direct3D 12 | `1eab06ab` | with the patch |
| --- | --- | --- |
| face | 9.75 | **0.41** |
| hall | 4.04 | **0.48** |
| hall-turned | 3.92 | **0.55** |
| night | 1.55 | **0.28** |
| above | 1.17 | **0.19** |

Against the path tracer, Direct3D 12 and Vulkan:

| | Godot's best | `1eab06ab` | with the patch |
| --- | --- | --- | --- |
| face | 12.9, 13.4 | 5.7, 10.8 | **5.7, 5.7** |
| hall | 9.6, 10.5 | 7.2, 6.9 | 7.2, 7.1 |
| hall-turned | 15.2, 13.5 | 7.5, 9.4 | **7.5, 7.2** |

The patch costs nothing measurable. It applies to `1eab06ab` as it is. Please take it over.

3. **hall-turned** looks like `hall`, a little darker.
4. **Moving sheets:** no trails and no blotches, by day and by night. I judged the sheets, not a running game.

**The same fault is in Godot's own `sdfgi_integrate.glsl`, on Direct3D 12**, where rays pick up light for the probes. `nonuniformEXT()` does *not* help there. A `switch` with constant indices at the hit does: the drivers go from 3.3 to 0.2 apart. Only that file changes. It will be in `mathdot-4.8` after its tests, always on. When you merge, please keep that version of the file. So `nonuniformEXT()` alone isn't a safe rule: compare both drivers after each such change.

## What each feature costs, seen from above

Added to a whole frame of 3.45 ms (Direct3D 12) and 2.83 ms (Vulkan):

| Feature | Direct3D 12 | Vulkan |
| --- | --- | --- |
| Lamp shadows | 1.71 | 1.91 |
| Traced reflections | 1.58 | 1.78 |
| Bounced light (second version, without SSAO) | 1.15 | 1.34 |
| Stone | 0.73 | 0.37 |
| Motion blur (running) | 0.57 | 0.48 |
| Sky and haze | 0.25 | 0.28 |
| Water | 0.21 | 0.25 |
| Film look | 0.15 | 0.24 |
| Cloth, on the card | 0.03 | 0.39 |
| Leaves, fire | 0 | 0 |
| **All eleven together** | **6.71** | **6.80** |

1. **Sum:** the single ones add up to 6.3 and 7.0 ms, so together they cost about their sum. The whole frame is 10.2 and 9.6 ms at 1080p, and 17.0 and 16.3 ms at 1440p. Memory grows by 460 MB.
2. **Always on:** leaves, skin, hair and eyes (0 to 0.05 ms), water, sky, film look, small fires. **Worth a graphics option:** bounced light, motion blur, stone. **Dearest:** lamp shadows and traced reflections, half of the total. For lamps that matter, plain shadow maps are much cheaper: with 20 lamps they add 0.33 ms, the new shadows 1.99 ms (Vulkan 0.41 and 2.31). One ray per pixel (`square-3`) adds another 3.1 to 3.7 ms.
3. **Drivers:** apart from the running rows, whose camera isn't at the same place, the still rows differ by less than 3. The largest are water, fire and cloth, which move. `above-3` differs by 0.15 only, because little of that picture is lit by bounces.
4. **Cloth is too dear for the processor.** Six figures: the whole frame takes 27 ms with cloth and 0.9 ms on bones, on both drivers. That is about 4.4 ms for each figure with a cape and a robe. In the square, cloth adds 1.4 to 1.9 ms. I used "whole frame", because "CPU ms" jumps between 1 and 85 ms in rows whose frames take 1 to 11 ms; that column looks wrong.
5. **Trouble:** no errors in any row, but see the blue leaves below. I didn't run `--gpu-validation`.
6. **Moving sheet, all on:** no trails or crawling on the stones. In the water beside the quay there are scattered orange specks in some of the twelve pictures, which look like lamps in the traced reflections. They come and go, so they probably sparkle in motion. Seen on both drivers.

**A fault on Vulkan: blue leaves.** While the camera moves with everything on, parts of the tree and of the quay's edge near the right side of the picture turn bright blue. It shows in `running-3-all-on` and in several pictures of the moving sheet, only on Vulkan. `above-12` stands still and is clean, and so is `running-2` with motion blur alone. Below: Direct3D 12 left, Vulkan right; standing above, running below. I haven't looked for the cause.

![Blue leaves](round-3/blue-leaves-vulkan.jpg)

Not timed: `--set more`.
