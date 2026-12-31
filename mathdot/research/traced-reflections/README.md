# Traced reflections: how they work and where the ideas come from

Status: first version, off by default, made on a computer without a graphics card. Looks are checked against a path tracer, speed isn't measured.

## The problem

Godot's screen-space reflections only know what is on the screen, and stop at roughness 0.7. Next to them, SDFGI adds a short soft trace for very smooth surfaces, and a blurry light probe for the rest. So a polished floor loses the windows and lamps that the camera doesn't show, and a floor that is only a little rough gets a smear.

## What happens per frame

1. **Trace** (`traced_reflections_trace.glsl`, one ray per pixel, or per four pixels with `half_size`). The ray's direction is drawn from the surface's highlight. It follows the depth pyramid that the ordinary effect builds.
   - Found on screen: take the last frame's color.
   - Left the screen, or went behind something: go on from that point through SDFGI's distance fields. What the screen found behind an obstacle still counts if the distance fields show a free way.
   - Hit in the distance fields: if the place is on screen, search for the exact point there and take its color. Otherwise take the voxel's light, by the side that faces the ray.
   - No hit: read the sky.
   - Without SDFGI, only the first step runs, and it fades at the screen's edges like the ordinary effect.
2. **Resolve**. Each pixel borrows up to ten rays from neighbors on the same surface. Each counts by how much its light matters in this pixel's own highlight, divided by the chance that the ray was drawn.
3. **Blend over time**. A reflection moves differently from the floor it's on. So the old pixel is looked up twice, once for the floor and once for the mirror image, and the better fit wins. What the neighbors see now limits what the past may add.
4. **Smooth**. Three passes with growing steps, no wider than the highlight is at that distance. Mirrors stay untouched. Each pass reads 12 of the 24 neighbors, like the black fields of a chessboard: half the price, and no difference to see.

The scene shader then lays the result over the ordinary reflected light, as it does with screen-space reflections.

## Sources

| Idea | From |
| --- | --- |
| Neighbors reuse rays, weighted by their own highlight | Tomasz Stachowiak, [Stochastic Screen-Space Reflections](https://www.ea.com/frostbite/news/stochastic-screen-space-reflections), SIGGRAPH 2015 |
| Drawing directions from the visible part of the highlight | Jonathan Dupuy and Anis Benyoub, Sampling Visible GGX Normals with Spherical Caps, 2023 |
| Screen first, then distance fields, then sky | The general order is described in the public talk by Daniel Wright, Krzysztof Narkowicz and Patrick Kelly, [Lumen](https://advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-Lumen-Wright%20et%20al.pdf), SIGGRAPH 2022 |
| Noise pattern | Jorge Jimenez, [Next Generation Post Processing in Call of Duty: Advanced Warfare](https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/), SIGGRAPH 2014 |
| Looking up the mirror image's old place, limiting the past by the neighbors' spread | Well known from many engines, for example AMD's [FidelityFX SSSR](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/stochastic-screen-space-reflections/) (MIT) |
| Smoothing with growing steps | Dammertz and others, Edge-Avoiding À-Trous Wavelet Transform for fast Global Illumination Filtering, 2010 |
| Walk through the depth pyramid, normal from depth, reading SDFGI's voxels | Godot's own shaders (MIT) |

Papers and talks were used for their ideas and formulas. All new code was written here. **Unreal's source was not opened** for anything here. Dot's `review/ssr-*` and `review/glossy-sample-space-residual` were not used: they correct the ordinary effect's own filter, which this one replaces.

## What it can't do yet

- **Speed is unknown.** See the list for the PC in [checks/traced-reflections](../../checks/traced-reflections/README.md).
- **Off screen, only what SDFGI holds is reflected:** static things, as coarse as its voxels. A character off screen has no reflection. On a perfect mirror the voxels' edges show; at roughness 0.1 and above they hardly do.
- **Light off screen is SDFGI's light.** Where SDFGI is too dark, metal gets darker than with the ordinary effect, which reads a light probe that doesn't know what's in the way. Better bounced light would fix it.
- **Moving floors and characters** have no motion vectors here, so their reflections restart instead of following.
- **Reflection probes** are overruled where SDFGI is on. VoxelGI isn't used at all.
- **Double work:** SDFGI still computes its own reflections underneath. Skipping them needs a line in `gi.glsl`.
- Clearcoat and transparent surfaces keep the ordinary light.
