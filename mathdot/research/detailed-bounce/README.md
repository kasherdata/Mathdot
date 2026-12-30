# Detailed bounced light

Status: second version, off by default. Looks are checked against a path tracer, on a computer without a graphics card. The first version was timed on a Radeon RX 9060 XT: with one ray per four pixels, a whole 1080p frame took 0.3 ms (Vulkan) to 0.7 ms (Direct3D 12) less than SDFGI with SSAO and SSIL. The second version adds a little work and isn't timed yet.

## The problem

SDFGI keeps bounced light in probes that stand more than a meter apart, and a wall takes the average of the eight around it. So the light can't change over smaller distances: corners stay flat, furniture floats, and light or color leaks through walls as soft stains.

## What happens per frame

1. **Trace.** Every pixel (or every fourth) sends one ray, or four, in directions drawn by the cosine of the angle to the surface.
   - Through the depth buffer first. A hit takes the color of the last frame, so light bounces on from frame to frame.
   - Behind something or off screen: on through SDFGI's distance fields, into its lit voxels. Where the camera sees the place that was hit, the last frame knows its color better than the voxels do.
   - On glossy surfaces the voxels are used in any case. What the camera sees there is a reflection that only the camera gets.
   - No hit: the sky, with the same energy factor that SDFGI's probes use.
2. **Average over time**, up to 32 frames, where the depth still fits. Things that move by themselves are followed with the motion of the last frame.
3. **Average over neighbors**, four passes with growing steps.
4. **Resolve** for every pixel's own normal. Rough reflections come from the same light, in the direction of the reflection.
5. **Light for the voxels.** 16384 rays start from voxels of the first cascade, 8192 from the second, 4096 from each further one. Blocks of 2x2x2 voxels average what arrives, separately for the six directions that a voxel can face. In the next frame SDFGI lights its voxels with that, in place of its probes, so light goes on from wall to wall. A block keeps its place in memory while the cascade moves with the camera, and a tag tells whose light it is.

SDFGI still makes the sharper reflections. Turn SSAO and SSIL off, because the rays already find those shadows, and set the environment's `sdfgi_bounce_feedback` to 1.0. Godot's 0.5 takes away half of the light at every bounce.

## Why rooms were too dark, and what else SDFGI gets wrong

The first version got the first bounce right, within a few percent, and still left the floor of the test hall with half of its light. Nine tenths of the light there has bounced twice or more, and SDFGI's probes lose some at every bounce. So the rays of step 5 replace them. While looking for the loss, four more faults showed up. All are only corrected while the setting is on:

| Fault in SDFGI | What it did |
| --- | --- |
| The angle between light and surface is taken after the height is squeezed (`y_scale`) | Sunlit floors 15 % too bright, walls 12 % too dark in the voxels, at 75 % |
| Two sided materials only catch light on one side of a voxel | Curtains and leaves gave no light back on the other side |
| Voxel colors are rounded down to 32 steps | 3 % lost per bounce at medium grey |
| Dark voxels divide zero by zero | Wrong light next to them, depending on the driver |

And one in the scene shader: without a bent normal map, Godot dims all reflections of surroundings where the ambient light is dark, as if something was in the way. That made leather, dark wood and cloth flat and dead in dim rooms. Surfaces that get this light skip it.

## The math that is ours: light that remembers its slope

Averaging pixels with different normals usually washes normal maps out. Here a ray adds two numbers instead of one: the light `L`, and `G = L d / dot(d, n)`. For another normal `m` near `n`, the light is `sum of L dot(d, m) / dot(d, n)`, which is `dot(G, m)`. So `G` can be averaged over time and over neighbors with other normals, and the last step turns the average to each pixel's own normal. The scale is `(E + dot(G, normal) - dot(G, n)) / E`, limited to 0.25 to 2.5, and `dot(d, n)` isn't taken below 0.15, so a grazing ray can't blow up. It costs one more texture per pass. The idea of a gradient is from Ward and Heckbert, 1992; carrying it through this filter was worked out here. How much it gains was not measured on its own.

## Tried for less noise, and left out: correcting an old answer

Dot's [dynamic-diffuse-residual-cv](https://github.com/kasherdata/Mathdot/tree/review/dynamic-diffuse-residual-cv) keeps a cached answer and traces only the difference. As written it needs the old and the new scene for each ray, which SDFGI doesn't keep. The same principle works with SDFGI's probes as the cached answer `C`: the estimate is `mean(L(d) - b C(d)) + b I`, where `C(d)` is the probe light from the direction of the ray and `I` the probe light over the whole hemisphere.

Measured from the real rays of this effect, 640x360, one ray per pixel, in blocks of 8x8 pixels (3351, 2697 and 3599 blocks):

| Strength b | Noise left, hall | yard | cloth | Shift of the brightness, hall |
| --- | --- | --- | --- | --- |
| 0.25 | 0.92 | 0.94 | 0.92 | 5 % |
| 0.5 | 0.89 | 0.92 | 0.89 | 9 % |
| 1 | 0.98 | 0.99 | 1.00 | 19 % |
| best for each block, known afterwards | 0.80 | 0.85 | 0.80 | 11 % |

"Noise left" is the variance relative to the plain rays, averaged over blocks. The shift is there because the two halves of SDFGI's probe data don't agree exactly. The probe light and the ray's light are only loosely related (correlation 0.41 to 0.45). So it is worth about a tenth more rays, costs up to 16 texture reads per ray, and moves the brightness. Not worth it.

[positive-marginal-diffuse-gi](https://github.com/kasherdata/Mathdot/tree/review/positive-marginal-diffuse-gi) was not used. It compresses light transport that is computed beforehand for rooms that don't change, and Mathdot has no such step. For a game with fixed rooms it could become a feature of its own.

Letting pixels share good rays with their neighbors (ReSTIR GI, Ouyang and others, 2021) was the next idea for noise. Dot's study of 2026-12-30 found no gain worth the risk in its tests, and on the graphics card the light doesn't crawl or flicker as it is. So it is left out.

## Sources

| Idea | From |
| --- | --- |
| Order of the traces: depth buffer, distance fields, sky | Wright, Narkowicz and Kelly, [Lumen](https://advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-Lumen-Wright%20et%20al.pdf), SIGGRAPH 2022 course |
| What a final gather in real time can cost | the same, and Boissé and others, GI-1.0, 2022 |
| Light that knows how it changes with the normal | Ward and Heckbert, Irradiance Gradients, 1992 |
| Average over time, then over neighbors | Schied and others, Spatiotemporal Variance-Guided Filtering, 2017 |
| Light kept in blocks of voxels that stay in place while the grid moves | Crassin and others, Interactive Indirect Illumination Using Voxel Cone Tracing, 2011; Losasso and Hoppe, Geometry Clipmaps, 2004 |
| Growing steps | Dammertz and others, Edge-Avoiding À-Trous Wavelet Transform, 2010 |
| Reading SDFGI's voxels | Godot's own shaders (MIT) |

Papers and talks were used for their ideas. All new code was written here. **Unreal's source was not opened.**

## Known limits

- The second version isn't timed. Direct3D 12 and Vulkan should now have the same brightness, because the voxels no longer need the occlusion texture that differs between them. That needs a look on a card.
- When a lamp goes on, the floor of the test hall has about 70 % of the new light at once and 90 % within 50 frames.
- Off screen, only what SDFGI holds counts: static things, as coarse as its voxels.
- Voxels hold one color per 10 cm or more. A thin rug on a white floor can count as white where the camera doesn't see it.
- Very thin walls (4 cm) that stand at an angle to the grid still let some light through, at worst a sixth of what plain SDFGI lets through.
- It needs motion vectors, so they are drawn even without TAA.
- VoxelGI and lightmaps are not touched. Forward+ only. VR was not looked at.
