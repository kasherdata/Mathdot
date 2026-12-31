# Ideas of our own, 2026-12-31

**RESEARCH.** Standalone tests on a processor. Nothing here has run in the engine or on a graphics card. "Found nothing like it" means a handful of web searches, not a proof that it is new.

| Idea | Result |
| --- | --- |
| Worn ground from every route people might take | Works. Better pictures, no cost per frame |
| Tilted tiles for relief | Works. 12 to 53 % fewer texture reads than flat min/max tiles with the same error limit. Not timed |
| Pixels that remember their random directions | Failed |
| Tilted tiles to skip sun shadow reads | Dropped before building |

## Worn ground from every route people might take

`wear.py`, `wear_check.py`, `wear_picture.py`, [picture](worn-ground.jpg). Needs numpy, scipy and pillow; run `wear.py` before `wear_picture.py soft`, `noise` or `short`.

Places people walk between (doors, a well, roads) get a weight. Walkers mostly take short routes but wander a little. With a walking cost `c` and a wandering width `e`, solve once per place

    (c^2 - e^2 * Laplacian) G_i = 1 at place i

and the wear is the sum over pairs of `O_ij * G_i(x) * G_j(x) / G_i(j)`, times `c^2`. The matrix is the same for all places, so it is factored once, and all pairs come out of one product. Then worn ground gets a lower walking cost, and the solve is repeated a few times, so shared trails form by themselves.

- 13 places, 78 pairs, 384 x 384 cells, five rounds: 3.4 s on a cloud processor. Shortest routes took 0.4 s.
- The formula was compared with simulated walks (31,850 kept) on a small grid: largest difference 0.005 visits, where the largest value is 1.49.
- The picture has the same amount of bare earth in all three versions.
- Known parts: active walker models of trails (Helbing and others, 1997), randomized shortest paths, Schroedinger bridges. We found nobody who uses this solve for wear in graphics.
- Not tried: a real level, cobbles or floors indoors, slopes, comparison with a map painted by an artist.

## Tilted tiles for relief

`tilted_tiles.cpp`, [picture](relief-same-cost.jpg). Each tile of a height map's min/max pyramid normally stores a lowest and a highest height. Here each tile stores a sloped slab: two slopes, a top and a thickness, packed in 32 bits. A sloped roof tile or brick then fits its tile exactly, so a ray can stop early, with a known error.

Average reads per ray to within half a texel of height, relief 6 % of the texture's width:

| Height map | Flat tiles, 50 degrees | Tilted, packed | Flat tiles, 20 degrees | Tilted, packed |
| --- | ---: | ---: | ---: | ---: |
| carved ornament | 10.2 | 6.3 | 15.4 | 8.3 |
| bricks | 7.4 | 6.0 | 8.0 | 7.0 |
| roof tiles | 11.0 | 5.2 | 14.8 | 7.1 |
| rough rock | 10.6 | 8.2 | 16.2 | 11.1 |
| cobbles with grain | 12.5 | 9.0 | 15.7 | 10.7 |

- 32 even steps read 7 to 21 times. They are more exact than half a texel on smooth relief, but miss sharp edges by up to 30 to 70 texels in the worst 1 % of rays on bricks and roof tiles seen from 20 degrees.
- With a hard limit of 8 reads, tilted tiles look closest to the exact picture, but ragged edges are left.
- Memory: about 1.33 bytes per texel of the height map, on top of it.
- Each read costs more arithmetic and depends on the one before. Only a graphics card can tell whether fewer reads are faster.
- Closest known work: planar tiles in a screen-space tree (Widmer and others, 2015); min/max pyramids for displacement (Oh and others, 2006; Thonat and others, 2021 and 2023). In this repository, Dots' [environment-refraction-layered-trace](https://github.com/kasherdata/Mathdot/branches/all?query=environment-refraction) already used tiles of 4 x 4 pixels with a plane each for rays through the depth buffer, with about 40 to 65 % fewer reads. We found no relief mapping with sloped tiles, but it is a small step from these.

## Pixels that remember their random directions: failed

`remembered_directions.cpp`. Soft shadows, ambient occlusion and bounced light shoot few rays per pixel and average over time. Every pixel also kept the average of its random directions, moved along with the picture, and used it in two ways: to choose the direction it lacked most, and to subtract the error that the uneven directions explain.

Noise left after averaging and a small blur, one ray per pixel, moving camera (`./remembered_directions SIGNAL 0.12`):

| Signal | Blue noise, today's usual way | Choose | Choose and subtract | Subtract, with perfect knowledge |
| --- | ---: | ---: | ---: | ---: |
| 0, narrow sun | .0048 | .0040 | .0251 | .0034 to .0040 |
| 1, wide sun | .0066 | .0072 | .0255 | .0053 to .0070 |
| 2, ambient occlusion | .0193 | .0354 | .0369 | .0153 to .0344 |
| 3, bounced light | .0093 | .0182 | .0208 | .0082 to .0171 |

Choosing helps only the narrow sun, and there simply letting each surface keep its own sequence does as well (.0041). Subtracting makes everything worse, because the slope can't be learned well enough from one ray. Even with a perfect slope the best case saves 12 to 29 % of the noise. **When to look again:** if some other method already provides the slope for free.

## Tilted tiles to skip sun shadow reads: dropped

The same tiles over the shadow map could prove in one or two reads that a pixel is fully lit. But narrowing the blend between shadow maps, which removes many of these reads, saved only 3.5 % of a sunny frame in a real game (`checks/applied-research-1`). There is too little left to win.

## Relief that knows how a surface bends

Relief for ordinary materials (`review/claude-cloud-relief`) treats every surface as flat, so a carved pillar keeps a smooth outline. The bend can be read for free: a mesh with smoothed normals already tells how the normal changes from pixel to pixel (`dFdx`, `dFdy`). From that follows the bend `K` along the ray, and the height of the ray above the surface becomes `-c t + K t² / 2` instead of `-c t`. A ray that never gets deep enough comes out again, and the pixel is discarded.

Tested in `pixel_triangles.cpp` against an exact picture of the displaced scene, a 0.84 m pillar with 4.5 cm of carving, 32 steps, 480 x 270:

| Pillar mesh | Wrong outline pixels, relief today | With the bend | Wrong pixels on the whole pillar, today | With the bend |
| --- | ---: | ---: | ---: | ---: |
| 12 flat sides | 89 % | 2 % | 12.7 % | 11.5 % |
| 20 flat sides | 89 % | 1 % | 8.2 % | 4.7 % |
| 32 flat sides | 90 % | 2 % | 7.0 % | 2.1 % |

![Really modeled, relief today, relief that knows the bend](relief-bend.jpg)

No extra texture reads and no extra data in the mesh; a few instructions more. Not built, not timed. From a high camera 10 to 15 m away the gain is two or three pixels along the outline, so it matters mostly in close-ups. It does nothing for sharp corners of houses, where the normals don't bend.

**Not new in the main:** curved relief with bend values stored in every vertex is [Oliveira and Policarpo 2005](https://www.inf.ufrgs.br/~oliveira/pubs_files/Oliveira_Policarpo_RP-351_Jan_2005.pdf) (from memory, not opened again). Taking the bend from the change of the smoothed normal instead is our part. A short search found nobody who does it, but it's a small step.

## Every pixel as two tiny triangles: failed

The finished picture already holds one surface point per pixel. Push each one out by the height map, join neighbors by triangles and draw those again: four million triangles at 1080p for one fixed price, whatever the scene. Same tests, picture error out of 255 and share of clearly wrong pixels, pillar with 20 sides, seen from standing height:

| Method | Mean error | Wrong pixels |
| --- | ---: | ---: |
| Relief in the material, 32 steps | 1.1 | 1.8 % |
| with the bend | 0.8 | 1.3 % |
| Pixel triangles, shading done after the push | 3.5 | 5.0 % |
| Pixel triangles, finished picture pushed | 5.6 | 9.1 % |
| Screen pass of 2008 (Lobel) | 8.0 | 12.6 % |

It beats the older screen pass but loses clearly to a search inside the material, tears holes (1.7 to 3.9 % of pixels), and flattens stones that lean away from the camera, because one pixel holds only one point. It's also not new: [a Unity developer](https://discussions.unity.com/t/screen-space-displacement-mapping-no-tesselation-progress/728248?page=2) drew such a grid years ago, and [this demo](https://github.com/mfagerlund/parallax-mapping-demo) has it as mode 6.

## If the camera never turns

Games seen from above often have a camera that only follows. Three things came out of that:

- **Sun shadow maps for the depths that are really seen.** The engine always starts the first map right at the camera (`renderer_scene_cull.cpp`, `distances[0] = min_distance`). A camera 15 m away that looks down 45 degrees with a 40 degree view sees level ground only from about 11 to 24 m, so a map for the first 10 m draws objects that no pixel ever reads. One single map (mode Orthogonal) for the first 40 m is 62 m wide, 15 mm per step at 4096, while one pixel at the hero is about 10 mm. That can be sharper than four maps that share the same texture, and every object is drawn into one map instead of up to four, which saves work on the processor too. Known math, no engine change, only settings; not measured. `camera_shadow.py` does the sums for any camera. Views in other directions, such as talks and wide views, need the old settings back.
- **Models as a few pictures with depth: dropped by the sums.** At a fixed distance a model never needs more triangles than it has pixels. A 2 m statue is about 200 pixels tall, and an ordinary simplified mesh of some ten thousand triangles already reaches that. Layered pictures (Shade 1998, Jeschke 2002) would save nearly nothing on the card, and must also be made to work with light, shadows and cutaways.
- **Things that no allowed camera place can ever see** could be left out of the main picture ahead of time and kept for shadows. Known ([baked visibility](https://docs.unity3d.com/2019.4/Documentation/Manual/OcclusionCulling.html)); worth it only if a count shows many such objects.

## Raised ground from one height per pixel: works, but not worth it

Two source texts gave the idea: sight lines over a skyline, and sums with a running maximum.

On level ground every raised point moves on the screen along a line to one fixed spot, the point straight below the camera. So one pass along these lines, carrying the highest row so far, finds what each pixel sees. No steps per pixel, one height per pixel, however many layers the ground material blends. The shadow of the bumps works the same way along lines toward the sun.

`ground_sweep.cpp`, cobbles, 1920 x 1080, compared with an exact ray cast. Mean error of the color, 0 to 255:

| Camera and height | Flat | Relief, 4 steps | Relief, 8 steps | Relief, 16 steps | Sweep |
| --- | ---: | ---: | ---: | ---: | ---: |
| 15 m, 45 degrees down, 6 cm | 21.0 | 2.6 | 1.2 | 0.5 | 3.4 |
| 10 m, 38 degrees down, 12 cm | 41.4 | 12.8 | 5.8 | 2.4 | 4.9 |
| 3.5 m, 25 degrees down, 6 cm | 32.7 | 11.6 | 7.2 | 4.1 | 8.2 |
| Heights read per pixel | 1 | 6 | 10 | 19 | 1, and 8 reads of a screen buffer |

![Flat, exact, relief with 8 steps, sweep](ground-sweep.jpg)

**FAIL as a speedup.** Ordinary relief with 8 steps, shadow included, is as good or better for about 10 cheap reads. The sweep's own weak spot is the sun shadow, which misses bumps thinner than a few pixels. **When to look again:** ground whose height is very costly to work out, such as many blended layers.

Close relatives: terrain drawn column by column since the 1990s, [shadows on height fields by line sweeps](https://diglib.eg.org/handle/10.2312/CGF.v29i2pp723-731) (Timonen and Westerholm 2010), and [relief marched in the finished picture](https://www.patreon.com/TechArtAlex/posts/screen-space-171617266), which also reads the height only once per pixel. We didn't find the sweep used for relief on a game's ground.

## Detail where the eye is

More detail on the hero and the target: see [detail/README.md](detail/README.md). Sharper sun shadows show clearly at a following camera's distance; bigger textures and finer models show only in close-ups.

**A zone of finer scene around the hero:** see [zone/README.md](zone/README.md). Denser grass, debris, raised ground and sharp shadows show clearly by day. The zone needs about 12 m with a soft edge of 4 m, so with a camera from above it is simpler to do it on all visible ground.

Light and movement at that distance: see [aura/README.md](aura/README.md). Light with shadows that the hero or a spell brings along shows most, then cloth, dust and footprints in motion.

## Known ideas, and which could still help

"Already published" only means that we may not call an idea new. It is no reason to leave it out of Mathdot.

**What this list is.** Our first report said "about 25 ideas, most already published". Only the ones marked * were written down at the time. The rest were short thoughts without notes, so that number can't be backed up item by item. The unmarked rows were collected afterwards, by going through the renderer of `mathdot-4.8` (70011c198d) and the ledgers for published methods in the same areas that it lacks.

Frame times to compare with, Radeon RX 9060 XT, Direct3D 12, 1080p, village square test scene, all extras off, 3.41 ms: opaque surfaces with their light 0.98, screen space reflections 0.34, glow 0.17, transparent things 0.14, ambient occlusion 0.10. With all extras on, 7.93 ms: opaque 1.59, traced reflections 1.37, bounced light 1.15. The real game hasn't been split into passes yet, so every gain below is an estimate until it is.

### Missing in Mathdot and worth a test, best first

| | Idea | What it could bring | Cheapest test |
| --- | --- | --- | --- |
| 1 | **In-between frames**, made from two real ones and their motion (AMD FSR Frame Generation 4.0 and others) | The only published idea here that raises the shown frame rate dramatically, and it helps even where the processor is the limit. Controls don't respond faster, and thin moving things, spells and text can smear. Needs a good real frame rate first. Not in the engine. It needs three things: a hook where the Direct3D 12 driver creates and presents the swapchain (`rendering_device_driver_d3d12.cpp`), AMD's frame generation library, and the interface drawn into its own picture | No code: switch on AMD's own version in the driver (Fluid Motion Frames) and play the city for five minutes. It knows nothing about the game's motion, so built in properly it should look better |
| 2 | **Far sun shadows drawn less often.** Each frame draws the shadow maps for near ground and only one of the far ones; the others keep their picture and their matrix | Today every shadow map of the sun is culled and drawn again in every frame (`renderer_scene_cull.cpp`, "Directional Shadows"). Saves processor time and card time where many objects cast shadows, so it fits the city. Shadows of people far away would move in small steps | Switch the sun's shadow off in the city and read processor and card time. That is the most it could ever save. Go on only if it is over 0.7 ms |
| 3 | **Smoke, fire and spells at half size**, blended back with the depth buffer | Transparent things are drawn at full internal size today. Helps only heavy fights, where many layers overlap. Soft effects lose little, thin sparks lose a lot and should stay at full size | Hide all particles in the heaviest fight and compare |
| 4 | **Resolution that follows the load** | Holds a steady frame rate in fights instead of dropping. Godot only has a fixed scale. No gain where the processor is the limit | A script of a few lines that changes `scaling_3d_scale`, if the FSR plugin allows it without a flash |
| 5 | **Planes in the depth pyramid for traced reflections** (*, Widmer and others 2015) | Reflections are the dearest extra, 1.3 ms. The plain depth pyramid is there, the planes aren't. Dots measured 40 to 65 % fewer reads, but the planes have to be built every frame | Set the number of ray steps to zero and time it. If finding the hit is under half of the 1.3 ms, forget it |

### Known, and little to win here

| Idea | Why not |
| --- | --- |
| Reuse the finished colors of the last frame * (Nehab and others 2007) | Next section |
| Reuse only the light of the last frame and read the texture fresh * | The half of that idea that holds up better, but in our test moving shadows and highlights eat the gain. A large change to a forward renderer |
| Soft shadows from a distance transform of the shadow map * (Rong and Tan 2006) | Missing. But the sun's soft shadow reads are a small part: a shortcut that removes many of them saved 2.9 to 3.5 % in the real game |
| Color and slope together in mipmaps * (Heitz and others 2013) | Missing. Godot already makes far away normal maps rougher, on import and on screen. What is left is a slight color shift on far, tilted, two-colored surfaces |
| Correct noise by its random numbers * (Sen and Darabi 2012 and others) | This was our failed test above |
| Ambient occlusion with a bit mask (Therrien and others 2023) | Missing. Better around thin things like railings, about as costly as the usual methods. The new bounced light replaces ambient occlusion where it is on |
| AMD Ray Regeneration, a trained noise filter | AMD gives 2.6 to 3.7 ms at 1080p on a faster card. Our reflections and bounced light cost 2.5 ms together, filters included |
| One random texture read instead of eight or more, smoothed over time (Fajardo and others 2023) | Missing. More noise for the upscaler. Test: anisotropic filtering at 1; if the frame hardly gets faster, forget it |

### Already there

| Idea | Where |
| --- | --- |
| Shade plain areas more coarsely | `VRS_ADAPTIVE`. With threshold 0.2 it saved 5 % of a palace frame at 1080p and 8 % at 4K, and cost 5 % in the city with the default threshold. **Nobody has judged the picture at 0.2 yet**, so this is the cheapest open question of all |
| Shadows for many lamps at one price | `review/claude-cloud-lamp-shadows-2`, not merged |
| Rays per pixel for bounced light and reflections, smoothed over time | `review/claude-cloud-visible-gi-3`, `-reflections-3`, not merged |
| Trails from walkers (Helbing and others 1997) | Our worn ground builds on it |

### Reusing last frame's shading, looked at closely

**What it would save.** At most the opaque pass, about 1 of 3.4 ms in the test scene. Reusing half of it, minus roughly 0.13 ms for finding out what can be reused (the price of the adaptive shading rates), leaves about 0.35 ms or 10 %. Mueller and others (2021) reused more than 57 % and got 1.1 to 3 times the speed on one screen, but by shading in texture space. Their version that moves the last picture along, which is the one that would fit Godot, gained nothing with a moving camera.

**FSR takes most of the rest away.** FSR gets its detail by looking at a slightly different point of every pixel in each frame. A reused pixel brings nothing new, so FSR has less to work with, and a color that was moved along is a little blurred each time. `reused_shading.py` tests that with a perfect stand-in for the upscaler (it knows all motion exactly). It is not FSR 4. Every column shades about the same number of pixels, and the numbers are errors, so lower is better:

| Scene, 67 % internal size (the camera moves in all but the first) | Everything shaded | Half: simply render fewer pixels | Half: reuse colors | Half: reuse only the light |
| --- | ---: | ---: | ---: | ---: |
| nothing moves | 0.024 | 0.039 | 0.052 | 0.024 |
| camera moves | 0.046 | 0.054 | 0.061 | 0.046 |
| with a normal map | 0.063 | 0.071 | 0.080 | 0.068 |
| with a walking shadow | 0.062 | 0.070 | 0.077 | 0.071 |
| with a flickering torch | 0.056 | 0.064 | 0.070 | 0.056 |
| with a highlight | 0.063 | 0.071 | 0.074 | 0.069 |
| all together | 0.094 | 0.104 | 0.110 | 0.108 |

Reusing finished colors is worse than rendering half the pixels (67 % internal size down to 47 %, about from FSR Quality to Performance) in all seven scenes, and fewer pixels also make every other pass cheaper. At 100 % internal size the two are even (all together: 0.091 and 0.091). So there is no reason to build it. Reusing only the light keeps the texture sharp and is nearly free of loss under even light, but with moving shadows, or with everything together, it is no better than fewer pixels either.

**Where it would ghost:** behind the shadows of moving people and leaves, around torches and spell flashes (the light stays a frame or more), in highlights and reflections on polished floors when the camera moves, on water, and where the cutaway opens a house.

Sources: [Nehab 2007](https://gfx.cs.princeton.edu/pubs/Nehab_2007_ARS/NehEtAl07.pdf), [Mueller 2021](https://arbook.icg.tugraz.at/schmalstieg/Schmalstieg_396.pdf), [FSR SDK](https://gpuopen.com/amd-fsr-sdk/), [Ray Regeneration](https://gpuopen.com/amd-fsr-rayregeneration/), [Therrien 2023](https://arxiv.org/abs/2301.11376), [scrolling shadow maps, 2012](https://advances.realtimerendering.com/s2012/insomniac/Acton-CSM_Scrolling(Siggraph2012).pdf), [shadows in Cyberpunk 2077](https://history.siggraph.org/wp-content/uploads/2022/06/2021-Talks-Dybisz_Shadows-Optimizations-in-Cyberpunk-2077.pdf).

## What was read

Both ledgers (138 entries on the main one, most by heading and opening lines, and all 23 of Bosun's), `FAILED_RESULTS.md`, a short summary of each of the 729 graphics studies, about 25 studies in more depth, all 248 texts with readings of public proof libraries in shortened form ([one line for each](math-batches-read.md)), and only the titles of about 94 tooling studies. The original papers and proofs behind the texts were not read.

**Verdict.** None of our own ideas raises frame rates dramatically, and reading the math batches one by one didn't change that. The large savings that are left are known ones: rendering at a lower size in front of FSR where that isn't used yet, frames made between two real ones, and fewer sun shadow maps.
