# Detailed bounced light

Status: third version, off by default. Looks are checked against a path tracer, on a computer without a graphics card. The second version was timed on a Radeon RX 9060 XT, one ray per four pixels, 1080p: a whole frame took 0.2 to 0.5 ms more than SDFGI with SSAO and SSIL on Vulkan, and 0.04 to 0.11 ms more on Direct3D 12. The third version takes 0.4 to 0.5 ms less than SDFGI with SSAO and SSIL on Direct3D 12, and between 0.3 ms less and 0.1 ms more on Vulkan.

## The problem

SDFGI keeps bounced light in probes that stand more than a meter apart, and a wall takes the average of the eight around it. So the light can't change over smaller distances: corners stay flat, furniture floats, and light or color leaks through walls as soft stains.

## What happens per frame

1. **Trace.** Every pixel (or every fourth) sends one ray, or four, in directions drawn by the cosine of the angle to the surface.
   - Through the depth buffer first. A hit takes the color of the last frame, so light bounces on from frame to frame.
   - Behind something or off screen: on through SDFGI's distance fields, into its lit voxels. Where the camera sees the place that was hit, the last frame knows its color better than the voxels do.
   - On glossy surfaces the voxels are used in any case. What the camera sees there is a reflection that only the camera gets.
   - No hit: the sky, with the same energy factor that SDFGI's probes use.
2. **Average over time**, up to 32 frames, where the depth still fits. Things that move by themselves are followed with the motion of the last frame.
3. **Average over neighbors**, five passes of 3x3 pixels with steps of 1, 2, 4, 8 and 16.
4. **Resolve** for every pixel's own normal. Rough reflections come from the same light, in the direction of the reflection.
5. **Light for the voxels.** 16384 rays start from voxels of the first cascade, 8192 from the second, 4096 from each further one. Blocks of 2x2x2 voxels average what arrives, separately for the six directions that a voxel can face. In the next frame SDFGI lights its voxels with that, in place of its probes, so light goes on from wall to wall. A block keeps its place in memory while the cascade moves with the camera, and a tag tells whose light it is.

SDFGI still makes the sharper reflections. On dull surfaces (roughness 0.65 and up) its own light is no longer computed, because this light replaces all of it. Turn SSAO and SSIL off, because the rays already find those shadows, and set the environment's `sdfgi_bounce_feedback` to 1.0. Godot's 0.5 takes away half of the light at every bounce.

## Why rooms were too dark, and what else SDFGI gets wrong

The first version got the first bounce right, within a few percent, and still left the floor of the test hall with half of its light. Nine tenths of the light there has bounced twice or more, and SDFGI's probes lose some at every bounce. So the rays of step 5 replace them. While looking for the loss, four more faults showed up. All are only corrected while the setting is on:

| Fault in SDFGI | What it did |
| --- | --- |
| The angle between light and surface is taken after the height is squeezed (`y_scale`) | Sunlit floors 15 % too bright, walls 12 % too dark in the voxels, at 75 % |
| Two sided materials only catch light on one side of a voxel | Curtains and leaves gave no light back on the other side |
| Voxel colors are rounded down to 32 steps | 3 % lost per bounce at medium grey |
| Dark voxels divide zero by zero | Wrong light next to them, depending on the driver |

And one in the scene shader: without a bent normal map, Godot dims all reflections of surroundings where the ambient light is dark, as if something was in the way. That made leather, dark wood and cloth flat and dead in dim rooms. Surfaces that get this light skip it.

## Why Vulkan was darker than Direct3D 12

On Vulkan, a face in the shade had less than half of its light. The cause was found by the PC's Claude: rays of neighboring pixels hit in different cascades of SDFGI, and the shader read the textures of the cascade by an index that wasn't marked as non-uniform. The index is a loop counter, but the compiler may move the code of the hit behind the loop. Then the card can read one cascade for all rays that run together. With the mark (`nonuniformEXT`), the drivers' pictures on the card are 0.2 to 0.6 of 255 apart, before it was up to 9.8, and both are as close to the path tracer as Direct3D 12 was. It costs nothing measurable.

The software driver Lavapipe reads the wrong places with that mark. On a processor, each cascade is read by a constant number instead. In SDFGI's own `sdfgi_integrate.glsl`, on Direct3D 12, the mark wasn't enough and only constant numbers helped (`mathdot-4.8`, bf6c9467). For this shader the mark was measured on both drivers in the four reads of the light at a hit. One more read got it afterwards, the distance next to a hit on the screen, and that one was only checked on the cloud.

**A wrong turn, for the record.** The first explanation here was that walls exactly on the edge of a voxel get scattered over two layers by rounding. A random 2 % shift gave Vulkan's dark face on the cloud, so it looked right. The card said no. Afterwards every repair made on the way was switched off in turn and compared with the path tracer. Difference from its picture, 0 to 255, 320x180:

| Without | Face | Hall | Hall turned by 45° |
| --- | --- | --- | --- |
| nothing, all repairs on | 6.38 | 5.33 | 6.65 |
| going 4 % of a voxel inward | 6.01 | 5.31 | 7.09 |
| the surface on top giving the color of a shared voxel | 6.43 | 5.33 | 6.68 |
| the same, with walls and floors drawn after cloth | 6.37 | 5.36 | 6.70 |
| rays that start 1.75 cells out, not 1 | 6.40 | 5.29 | 6.82 |
| rays around the direction a surface really faces | 6.39 | 5.34 | 6.70 |
| **light on every side that a surface leans toward** | 6.30 | 5.30 | **10.53** |
| all of them | 6.18 | 5.30 | 10.95 |
| **kept: only the bold one, simplified** | 6.13 | 5.29 | 7.44 |

So one is left: surfaces at an angle catch light on every side they lean toward (cosine above 0.3), where SDFGI keeps only the closest of six directions. The sum over two or three sides is right for sunlight but counts light from all around up to 1.7 times, so that part is weighted by 0.85 for two and 0.69 for three (1 / sqrt(2) and 1 / sqrt(3), times 1.2 for what reading the voxels loses at the steps, measured under even light). Without the weight the turned hall comes a little closer still, but by that measurement a white room could then gain light at every bounce. With it, a hall of 89 % white doesn't.

Tried and left out: letting rays pass closer to voxels (0.65 or 0.8 of a cell). Light from the sky then came through walls at an angle.

## Too bright under polished floors, too dark at an angle

**Reflections counted as light.** On the card, the ceiling and the arches of the test hall got 25 to 28 % too much red light and up to 60 % too much blue. A ray that ends at a visible place takes the color of the last frame. On a polished floor that color is mostly a mirror image of the sky, which only the camera sees, so there the ray takes the light of the voxels. But first a check looks for the place in the voxels, because things that move aren't in them, and a place that isn't found gets the color of the last frame after all. The check failed by mistake in two ways:

- It read the distance of the wrong cascade, the fault described above. The read had no mark in the version that ran on the card.
- It allowed half a cell of distance. A floor that lies just between two layers of cells is half a cell from the next one, so rounding decided.

Making the check always fail gives the card's error here. Light compared with the path tracer, red, green, blue, 640x360:

| Place | Card, both drivers | Cloud, check always fails | Cloud, before | Cloud, now |
| --- | --- | --- | --- | --- |
| Ceiling | 1.28 1.36 1.41 | 1.34 1.50 1.53 | 1.03 1.07 1.04 | 1.01 1.05 1.02 |
| Wall with the arches | 1.25 1.45 1.60 | 1.71 2.36 2.74 | 1.15 1.35 1.45 | 1.09 1.25 1.31 |

Now the check reads by constant numbers, which works with every driver tried, and allows a whole cell. That this was the card's fault was concluded from the same pattern, and a run on the card confirmed it: the ceiling is right there now (30 and 32 on the two drivers, 32 is right).

**Sunlight on a staircase.** Turned by 45° against the voxels, the hall lost about a quarter of its light. Taken apart, sky light was the same at both angles, sunlight wasn't. In voxels a wall at an angle is a staircase. A ray toward a low sun started at the wall and ended at the next step, so a whole sunlit garden wall was black. Surfaces that lean toward two or three sides now start that ray one cell in front of themselves. And where such a surface faces away from the light on one side, the other sides get less by a quarter of that, or else it gets too much. The quarter is fitted: 0 and a half were tried too, at 30 and 45°.

| Place, red green blue | Straight | 45°, before | 45°, now | 30°, now |
| --- | --- | --- | --- | --- |
| Left wall | 0.99 0.99 0.93 | 0.70 0.72 0.77 | 0.96 0.98 0.93 | 0.97 0.98 0.91 |
| Far wall | 0.90 0.94 0.98 | 0.61 0.66 0.77 | 0.91 0.99 1.07 | 0.96 1.03 1.11 |
| Ceiling | 1.01 1.06 1.03 | 0.89 0.94 0.95 | 1.05 1.11 1.08 | 1.04 1.09 1.05 |
| Floor | 0.96 1.01 1.08 | 0.71 0.76 0.88 | 0.92 0.97 1.00 | 0.91 0.93 0.95 |

Closed rooms leak hardly more than before (0.130 of white at worst, it was 0.127). Lamps at night give the same light at both angles, before and after.

## Shine that only the camera gets

The wall with the arches still came out too blue, and by how much depended on the size of the picture: 31 to 33 % at 640x360 and below, 21 % at 720p, 16 % at 1080p on the cloud. The card at 1080p had 4 % (Direct3D 12) and 13 % (Vulkan).

A ray that ends at a visible place takes its color from the last frame. That color holds two things: the light that the stone sends everywhere, and its shine, which goes to the camera only. Even rough stone in the sun has a white shine when the camera looks toward the sun, and white on brown stone means extra blue. The wall counted it. Switched off one at a time, light on the wall compared with the path tracer, 320x180:

| Without | Arches, red green blue |
| --- | --- |
| nothing | 1.08 1.27 1.33 |
| the depth buffer | 1.08 1.29 1.34 |
| light straight from the sky | 1.07 1.26 1.31 |
| the average over neighbors | 1.12 1.30 1.38 |
| colors from the last frame, where the voxels know the place | 0.91 1.00 0.98 |
| anything that shines in the whole scene | 0.90 0.96 0.93 |

The voxels hold no shine, but they are coarse. So the last frame stays the source of the color, and the voxel's light times 1.6 is its upper limit, for each color by itself. A ray that ended in a voxel already has that light, so only hits in the depth buffer look it up.

The ceiling then lost light (0.92 0.93 0.88), because some shine does arrive there. Dull stone sends about 4 % of the light on without coloring it, most of it forward, which voxels can't tell. They now send a quarter of that, 1 %, in all directions. With the whole 4 % the ceiling got 20 % too much blue. Both numbers (1.6 and 1 %) are fitted in this hall. In four other views of the test place, with their own path traced pictures, the whole picture is as close as before, within 0.15 of 255 either way.

| Place, red green blue | Before, 720p | Now, 720p | Now, 480x270 | Now, 45°, 480x270 |
| --- | --- | --- | --- | --- |
| Wall with the arches | 1.05 1.17 1.21 | 1.01 1.01 1.02 | 1.04 1.06 1.06 | 1.00 1.00 1.00 |
| Ceiling | 0.99 1.03 1.01 | 0.98 0.99 0.96 | 1.01 1.00 0.96 | 1.02 1.02 0.99 |
| Floor | 0.96 1.00 1.07 | 0.96 1.01 1.08 | 1.00 1.03 1.10 | 0.95 1.00 1.01 |

## The math that is ours: light that remembers its slope

Averaging pixels with different normals usually washes normal maps out. Here a ray adds two numbers instead of one: the light `L`, and its slope `G = L (d / dot(d, n) - n)`, where `d` is its direction. For another normal `m` near `n`, the light is `E + dot(G, m)`. `G` can be averaged over time and over neighbors with other normals, and the last step turns the average to each pixel's own normal. The scale is `(E + dot(G, normal)) / E`, limited to 0.25 to 2.5, and `dot(d, n)` isn't taken below 0.15, so a grazing ray can't blow up. It costs one more texture per pass. The idea of a gradient is from Ward and Heckbert, 1992; carrying it through this filter was worked out here.

**A fault in the first versions, repaired on 2026-12-31.** They left out the `- n`. Then `dot(G, m)` is `sum of L dot(d, m)` over the directions above `n`. Above `m` there are others: turning away from `n` loses light on one side and gains new light on the other. Only the loss was counted. Under an even sky of brightness 1 the answer was `cos(angle)` instead of 1, so wherever the filter mixed normals, the light came out too low, never too high. Flat walls were right, which is why the hall looked fine. Round people and walls with normal maps lost 15 to 20 % of their light in the shade, and rough shine at a flat angle nearly all of it, which took the white off dark cloth.

Without the part along `n`, an even sky gives 1 for every normal, and a sky of two even halves, a bright one and a dark one, comes out exact as well when seen from a surface that stands across their border. Light from one single direction is now overestimated by `(1 - cos(angle)) dot(d, n)`, so places lit by one small bright spot can come out slightly too bright. [Numbers](../../checks/shaded-sides/README.md): people in the shade 0.86 of the path tracer's light before and 1.02 now, walls 0.81 and 0.96.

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

## To rebuild it in another engine

What it needs: the depth and the normals with roughness of the frame, the lit picture of the last frame, motion vectors, and a rough model of the scene around the camera that rays can end in. Here that model is a set of boxes of 128³ cells around the camera (cascades), each twice as coarse as the one before. For every cell they hold the distance to the next surface, the color of the light it gives back, and how that splits over six directions. An engine with hardware ray tracing or surface caches can put those in its place. Everything else stays the same.

1. **Light the model.** For each cell with a surface: `out = (color + 1 % white) * (direct + arriving)`, separately for the sides it faces. `direct` is `max(0, side . toLight)` for lights that a ray reaches. `arriving` comes from step 2 of the frame before. That loop is what makes light bounce endlessly.
2. **Rays from the model.** Each frame a few thousand cells send one ray each, spread by the cosine around one of their sides. The answer goes into a running average (40 rays) of the block of 2x2x2 cells and that side.
3. **Rays from the picture.** One pixel of four sends one ray per frame, spread by the cosine around its normal. First along the depth buffer, for 8 cells or a quarter of the distance to the camera, whichever is longer, in 20 steps, short ones first. Then through the model, then the sky.
4. **What a hit is worth.** Visible and dull (roughness above 0.7): the last frame, but at most 1.6 times what the model has there, because the frame also holds shine that only the camera gets. Visible and glossy (below 0.5): the model, mixed in between. Not visible: the model.
5. **Average.** Over time, 32 frames, dropped where the depth doesn't fit. Then five passes over 3x3 neighbors with steps of 1, 2, 4, 8 and 16 pixels, weighted by distance from the plane, the angle between the normals to the fourth power, and a radius of about a third of the mean length of the rays.
6. **Every pixel** takes the average of its neighbors in the coarse picture and turns it to its own normal with the slope (next to `L`, average `G`, see above, and don't forget to take out its part along the normal).

Traps that cost the most time, in any engine with voxels:

- Nine tenths of the light in a deep room has bounced twice or more. A few percent lost per bounce makes it dark. Check each bounce by itself.
- Turn the whole scene, camera and sun by 45° against the grid. Nothing may change. No path tracer is needed for that.
- A closed white room in the sun has to be black inside. That finds leaks.
- Never count what the camera sees on glossy things as light. Even rough stone shines toward a camera that looks into the sun. Compare pictures of different sizes: the light may not depend on that.
- Textures picked by a number that differs between rays: read them by constant numbers, or compare every driver.

## Sources

| Idea | From |
| --- | --- |
| Order of the traces: depth buffer, distance fields, sky | Wright, Narkowicz and Kelly, [Lumen](https://advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-Lumen-Wright%20et%20al.pdf), SIGGRAPH 2022 course |
| What a final gather in real time can cost | the same, and Boissé and others, GI-1.0, 2022 |
| Light that knows how it changes with the normal | Ward and Heckbert, Irradiance Gradients, 1992 |
| Average over time, then over neighbors | Schied and others, Spatiotemporal Variance-Guided Filtering, 2017 |
| Light kept in blocks of voxels that stay in place while the grid moves | Crassin and others, Interactive Indirect Illumination Using Voxel Cone Tracing, 2011; Losasso and Hoppe, Geometry Clipmaps, 2004 |
| Light kept for six directions, and weights that don't count light from all around twice | McTaggart, Half-Life 2 / Valve Source Shading, GDC 2004 (the ambient cube) |
| Growing steps | Dammertz and others, Edge-Avoiding À-Trous Wavelet Transform, 2010 |
| Reading SDFGI's voxels | Godot's own shaders (MIT) |

Papers and talks were used for their ideas. All new code was written here. **Unreal's source was not opened.**

## Known limits

- The limit for shine has only run on a computer without a graphics card. Its price isn't measured. The repairs before it (mirror images, sunlight at an angle) were confirmed on the card on 2026-12-31.
- Light that SDFGI doesn't know (lamps left out of global illumination) now hardly bounces from places the camera sees.
- A person in the shade of a room at 45° has 0.59 of the right red light on the face, in line with the voxels 0.76. Before it was 0.48.
- Thin things that face both ways (curtains, leaves) still shade themselves at an angle.
- When a lamp goes on, the floor of the test hall has about 70 % of the new light at once and 90 % within 50 frames.
- Off screen, only what SDFGI holds counts: static things, as coarse as its voxels.
- Voxels hold one color per 10 cm or more. A thin rug on a white floor can count as white where the camera doesn't see it.
- Very thin walls (4 cm) that stand at an angle to the grid still let some light through, at worst a fifth of what plain SDFGI lets through.
- It needs motion vectors, so they are drawn even without TAA.
- VoxelGI and lightmaps are not touched. Forward+ only. VR was not looked at.
