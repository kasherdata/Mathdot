# Detailed bounced light

Status: first version, off by default, made on a computer without a graphics card. Looks are checked against a path tracer. Speed isn't measured.

## The problem

SDFGI keeps bounced light in probes that stand more than a meter apart, and a wall takes the average of the eight around it. So the light can't change over smaller distances: corners stay flat, furniture floats, and light or color leaks through walls as soft stains.

## What happens per frame

1. **Trace.** Every pixel (or every fourth) sends one ray, or four, in directions drawn by the cosine of the angle to the surface.
   - Through the depth buffer first. A hit takes the color of the last frame, so light bounces on from frame to frame.
   - Behind something or off screen: on through SDFGI's distance fields, into its lit voxels.
   - No hit: the sky, with the same energy factor that SDFGI's probes use.
2. **Average over time**, up to 32 frames, where depth and normal still fit.
3. **Average over neighbors**, four passes with growing steps.
4. **Resolve** for every pixel's own normal.

SDFGI's probes still give the voxels their later bounces, and still make its reflections. Turn SSAO and SSIL off, because the rays already find those shadows.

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

What should gain much more is letting pixels share good rays with their neighbors and with the last frames (ReSTIR GI, Ouyang and others, 2021). That is the next step for noise.

## Sources

| Idea | From |
| --- | --- |
| Order of the traces: depth buffer, distance fields, sky | Wright, Narkowicz and Kelly, [Lumen](https://advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-Lumen-Wright%20et%20al.pdf), SIGGRAPH 2022 course |
| What a final gather in real time can cost | the same, and Boissé and others, GI-1.0, 2022 |
| Light that knows how it changes with the normal | Ward and Heckbert, Irradiance Gradients, 1992 |
| Average over time, then over neighbors | Schied and others, Spatiotemporal Variance-Guided Filtering, 2017 |
| Growing steps | Dammertz and others, Edge-Avoiding À-Trous Wavelet Transform, 2010 |
| Reading SDFGI's voxels | Godot's own shaders (MIT) |

Papers and talks were used for their ideas. All new code was written here. **Unreal's source was not opened.**

## Known limits

- No frame times yet.
- New light takes some frames to settle, because it is averaged over up to 32.
- Movement of objects isn't followed: their light restarts instead.
- Off screen, only what SDFGI holds counts: static things, as coarse as its voxels.
- Still darker than the path tracer indoors, see the table in [checks/detailed-bounce](../../checks/detailed-bounce/README.md).
- VoxelGI and lightmaps are not touched. Forward+ only.
- Faces in shade, Direct3D 12, VR and pictures in motion were not looked at.
