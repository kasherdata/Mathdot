# Picture quality briefs, 135 to 141

“Brief” numbers above 141 or below 135 refer to a larger private collection.

## Briefs: eighteenth round, a better picture at the same cost

The bar in this round is equal cost: the same texture reads, the same memory and almost the same arithmetic. Accuracy is in decibels (dB) against a heavily supersampled picture. Each extra dB is about 11% less error. The scripts, patches and test scenes are in `checks/round18`. No real graphics card was used, so there are no frame times here.

### 135. Textures fitted to the graphics card: approximation theory

**Problem.** When a texture is shown larger than its own size, the card blends the four nearest texels. That blend blurs. Tools shrink the master image as if the blend did not exist, so detail is lost twice. Mipmaps have the same problem: Godot averages 2×2 blocks.

**Math.** The card’s blend can only draw certain pictures: those made of small flat-sided tents. Among all of them, one is closest to the master image. Finding it is a least squares problem, and the answer is a different set of texels from the averages. This is standard in [approximation theory](https://bigwww.epfl.ch/publications/blu0401.html), but I found no engine that bakes textures this way.

**Algorithm.** Offline, once per texture, in linear light.

1. Let `U` be the matrix that turns `n` texels into `n·f` master pixels with the card’s own linear blend, wrapping at the edges. It has two numbers per row.
2. For the top level, find texels `T` between 0 and 1 that minimise `|U T Uᵀ − G|²`, where `G` is the master. Start from a Lanczos shrink. Take 60 steps of projected accelerated gradient: step, clamp to 0..1, repeat.
3. For mipmap level `l`, use the same fit with a different target: `G` blurred by a box as wide as one texel of that level. Always fit from the master, never from the level above.
4. Convert to sRGB, round, and compress as usual. Nothing changes at run time.

**Tested.** Fourteen images, average accuracy in dB.

| Test | 2×2 average (Godot’s mipmaps) | Lanczos | Fitted | Four-read cubic, also fitted |
| --- | --- | --- | --- | --- |
| Shown at 2× size | 26.26 | 26.42 | **27.64** | 27.29 |
| Shown at 4× size | 22.67 | 22.78 | **23.35** | 23.17 |
| Shown at 2× size, after BC7 | 26.17 | 26.32 | **27.48** | not run |
| Mipmaps, one read a pixel | 33.60 | 34.45 | **35.09** | not run |
| Mipmaps, with anti-aliasing over 16 frames | 37.52 | 38.63 | **39.98** | not run |

One read of a fitted texture beat four reads of a fitted cubic. By interpolating between the first two rows, I estimate that a fitted texture looks like a usual one with 1.1 to 1.3 times the resolution on each side.

In official Godot 4.8 the gain at 4× was 0.8 dB on brick, 1.5 on gravel and 0.7 on grass. In a full moving scene, fitted mipmaps alone added only 0.1 to 0.4 dB. The picture shows usual, fitted and original.

**Limits.** The top level gains only if you have a larger master than the texture you ship. Otherwise only the mipmaps gain. Hard edges get a faint dark or bright rim, visible on the brick. One of the fourteen images, a chart of thin lines and text, came out up to 0.3 dB worse, so measure each texture and keep the better version. Normal, roughness and height maps were not tested. The scripts treat textures as tiling, so clamp the edges for ones that don’t.

**Accept when** the fitted texture beats the usual one in dB on your own set, after compression, and no rim is visible at normal viewing distance.

**Effort:** about 40 lines with a linear algebra library. The `fit` function in `tex.py` is the whole method.

### 136. Anti-aliasing that stays sharp in motion: repeated interpolation

**Problem.** Temporal anti-aliasing (TAA) blends each new frame with the old picture. When the camera moves, the old picture must be read between its pixels, and each such read blurs it a little. Godot 4.8 always keeps 15/16 of the old picture, so the blur piles up. In my tests a moving picture was *less* accurate after 48 frames than after 4.

**Math.** Two errors pull in opposite directions. Keeping more history averages away jagged edges. Keeping more history also applies the blur more times. The best balance depends on where each read lands. On a whole pixel there is no blur. Halfway between pixels it is worst. The read itself, a Catmull-Rom curve, is best for a single use, but not for one that is repeated.

**Algorithm.** Two changes to `taa_resolve.glsl`. The complete change is `taa.patch`.

1. Replace the Catmull-Rom weights with the same family at `C = 0.6` in place of 0.5. With `f` the position between pixels:
   - `w0 = −C·f·(1−f)²`
   - `w1 = 1 + f²·((C−3) + (2−C)·f)`
   - `w2 = f·(C + f·((3−2C) + (C−2)·f))`
   - `w3 = −C·f²·(1−f)`
2. Let `b = 4·f·(1−f)`, and take the larger of the two directions. Use the blend factor `mix(1/16, 1/6, b)` in place of a fixed 1/16.

The number of texture reads is unchanged. A still camera gives exactly the same picture as before.

**Tested in a copy of Godot’s formula**, on 7 images and 6 kinds of motion. Steadiness measures how little the error changes from frame to frame, so it falls when a picture flickers.

| Version | Accuracy | Steadiness |
| --- | --- | --- |
| No anti-aliasing | 27.6 | 24.2 |
| Godot 4.8 | 29.2 | 37.8 |
| Sharper read only | 30.2 | 37.7 |
| **Both changes, 1/6** | **32.9** | **37.8** |
| Both changes, 1/4 | 34.3 | 37.3 |

**Tested in a running Godot**, with the change built in, in a scene with bricks, gravel and thin wires.

| Camera | Godot 4.8’s formula | This brief |
| --- | --- | --- |
| Sliding | 29.7 | 31.4 |
| Walking forward | 26.2 | 28.9 |
| Turning | 27.2 | 29.9 |
| Still | 32.6 | 32.6 |

Switching on default sun shadows did not change this. The picture shows a turning camera: Godot today, this brief, and the truth.

I also tried keeping the history on whole pixels and reading it only once, for the final picture. It gained 4 dB for sideways scrolling, but lost 3 to 4 dB when zooming or turning. It could suit a side-scrolling game only.

**Limits.** Effects that rely on TAA to hide heavy noise, such as very wide soft shadows, will be noisier in motion. On a real card (RX 9060 XT) with a soft sun, a simple speckle measure while moving rose from 1.06 to 1.21 with a 5° sun, and from 1.24 to 1.27 with a 1° sun. In theory the leftover noise is up to 1.7 times larger. Use 1/8 if that shows. I built it in a 4.9 development copy, whose TAA shader was the same as 4.8’s. The patch also applies to 4.8. Godot’s separate wrong-neighbour fault (issue 126550) is still there, and should be fixed too. FSR 2 does not use this shader.

**Accept when** a still picture is identical to before, moving pictures gain at least 1.5 dB, and thin wires do not shimmer more.

**Effort:** about 10 lines.

### 137. Less grain in slightly soft sun shadows: sharing between neighbours

**Corrected on 27 December 2026 after tests on a real card** (RX 9060 XT, 1080p, one scene). This is worth using for a sun about 1° wide without TAA. My first claim, that 8 + 8 reads match 24 + 24, was too strong. It held only for a score over the whole picture.

| Case on the real card | What the eye sees | Distance from 24 + 24 reads near thin rails, today → first version |
| --- | --- | --- |
| Default sun, no width | No change | Not measured |
| 1° sun, no TAA, still | Clearly better, stray dots gone. 24 + 24 is still smoother | 10.1 → 3.0 |
| 1° sun, TAA, moving | Hardly any difference | 2.3 → 0.8 |
| 5° sun, no TAA | Less fine grain, but visible 2×2 blocks | Not measured |
| 5° sun, TAA, moving | Blotchier than today, so worse | 3.2 → 2.0 |

The distance is in brightness steps out of 255. In the last row the score improves while the picture looks worse. Sharing removes the fine grain but leaves the noise that is 2 to 4 pixels wide as strong as before, and that shows up as blotches.

**The fix, now in `shadow.patch`.** Sharing is only for suns up to about 2° wide. It is full up to 1.5° and fades to none at 2.5°, counted as the sun’s width times its shadow blur setting. The fade covers both the search for blockers and the finished shadow. An earlier fix limited only the finished shadow, and on the real card slanted streaks were still there with a 5° sun. In my 1080p runs, 3° and 5° suns with TAA and motion are now identical to today, pixel for pixel. At 1° and 1.5° the gain is unchanged, and at 2° it is still cleaner than today. So a wide sun gains nothing from this brief. This last version has not been seen on the real card yet.

**Problem.** With a sun that has a size, Godot reads the shadow map at 8 scattered points a pixel on its default setting. It does this twice: once to find what blocks the light, once to soften the edge. Eight points leave visible grain and dots.

**Math.** Graphics cards shade pixels in blocks of 2×2 and can already compare the four values. Each pixel turns its pattern by a different angle, so four neighbours hold four different estimates. Averaging them gives four times the points for no extra reads. This is a known trick, and Godot has a version written but switched off with the note “will investigate later”. The missing part is when to use it. Sharing is safe only if neighbours are close together compared with the blur.

**Algorithm.** The complete change is `shadow.patch`.

1. `share(v)`: with `side` = −0.5 or +0.5 for the pixel’s place in its block, `m = v − dFdxFine(v)·side.x`, then `m = m − dFdyFine(m)·side.y`.
2. `d` = the larger distance between neighbours on the shadow map, divided by the blur radius.
3. Use `mix(v, m, clamp(3 − 20·d, 0, 1))`. So share fully below `d = 0.1`, and not at all above 0.15.
4. Share the blocker count and the blocker depth before working out the blur size. Share the final shadow after, multiplied by clamp(16·d − 1, 0, 1), where d now uses the final blur radius. That is a fade between 8 and 16 pixels. Multiply both shares by the fade on the sun’s width given above.

**Tested in a running Godot**, first version, sun 2 degrees wide, 640 × 360. Accuracy over the whole picture in dB, against 32 reads at 16 times the pixels. Read it with the correction above.

| Reads (blocker + shadow) | Today | This brief | Today with TAA | This brief with TAA |
| --- | --- | --- | --- | --- |
| 8 + 8, the default | 34.3 | **36.4** | 43.8 | **46.4** |
| 12 + 12 | 35.7 | 36.5 | 46.2 | 46.4 |
| 24 + 24 | 36.5 | 36.6 | 46.4 | 46.4 |

The picture uses 8 + 8 reads without TAA: Godot today, this brief, and the truth.

**Limits.** It changed nothing for a sun without size, where the blur is narrower than the pixel spacing. Lamps use separate functions that I did not change. A pixel whose own search found no blocker now sometimes does the second set of reads, because a neighbour found one. At the border between two shadow map ranges, neighbours can disagree, and the distance test should then switch sharing off. I did not test that border closely.

**Accept when** a 1° sun without TAA has clearly less grain, a 5° sun with TAA looks no worse than today while moving, and shadows of a sun without size, or wider than 2.5°, are identical to before.

**Effort:** about 20 lines.

### What 16K textures can and can’t do

A 4K screen has 8.3 million pixels. A 16K texture has 268 million texels. So on any one frame at most about 3% of it can be seen, and usually far less. The rest only helps when the camera gets close.

- **What it costs if fully loaded:** about 360 MB for one 16K map with mipmaps in BC7, and about 1.4 GB for a material with four maps. A 4K map is about 22 MB.
- **What works today:** virtual texturing, which loads only the visible tiles. By my estimate, one 4K screen of four-map materials then needs roughly 130 MB, whatever the texture size, if about four times the visible texels are kept. I found no such module in official Godot 4.8.
- **Supersampling:** TAA already looks at 16 different points per pixel over 16 frames. Brief 136 keeps more of that detail while the camera moves.
- **Without the memory:** materials made from formulas (briefs 114 to 129) have no texel limit. Brief 135 adds the look of up to about 1.3 times the resolution for free.

Nothing can show detail finer than the screen’s own pixels. True 16K detail also has to come from somewhere: a scan, a formula, or invented detail.

### Tested in round eighteen, and the simple method won or tied

- **Detail noise that follows the texture’s own scaling law.** It places invented fine detail more strongly where the texture is already rough. It matched the true detail strength no better than even noise of the right overall strength (0.37 against 0.39 doublings of error; the plain blur had 0.81). Do use even noise, and measure the strength from the texture.
- **Shifted 3D grids for fog and light volumes.** Sphere packing, now being [formalised in Lean](https://thefundamentaltheor3m.github.io/Sphere-Packing-Lean), says every other layer should be shifted by half a cell. After fitting, error fell by 6% to 16%, but it needs two reads in place of one. Fitting the ordinary grid, as in brief 135, cut error by 5% to 18% with one read.
- **Fitted colour-grading tables.** Error nearly halved, but it was already under one step in 255. Nobody would see it.
- **Other jitter patterns for TAA.** A lattice and a golden-ratio pattern were within about 0.3 dB of Godot’s on average.
- **Moment shadow maps, better light probes from the same data, and one-texel random filtering.** Read, not raced. Brief 13 already does the second for lightmaps. The third ([paper](https://arxiv.org/html/2407.06107v1)) needs TAA to hide its noise.

### What was searched for this round

- **arXiv and graphics research:** texture filtering and mipmaps, stochastic filtering, shadow filtering, shadow map layout, temporal anti-aliasing, analytic edge coverage, neural texture compression, many lights and radiance probes, zonal harmonics, blue noise, fog and occlusion sampling, detail synthesis.
- **Lean:** the sampling theorem, approximation theory, low-discrepancy points, sphere packing, and rendering. The rendering projects I found are small ray tracers. A Lean proof shows that a statement is true. It rarely contains a new fast method, so arXiv, theses and older signal-processing papers gave more for graphics.
- **PhD theses:** shadow map warping (Lloyd) and recent rendering theses, by title and summary only.
- **Not covered yet:** hair and geometry detail. Reflections, SDFGI, sky and lamp shadows followed in round nineteen. Neural methods were only listed, because they need training and a real card.

**To time on a real card:** 136 (expected to cost almost nothing), 137 at 8 + 8 against today’s 8 + 8 and 24 + 24. Pictures of 137 are in; the timings are still to come. Brief 135 has no run-time cost to measure.

## Briefs: nineteenth round, bounced light, reflections, sky and lamp shadows

This round took the four areas that round eighteen left out. Each idea was raced against what Godot 4.8 does today, inside a running Godot. All four won. Two of the wins (138 and 141) are repairs to wrong math in Godot, and in one (140) a small table beat the deeper method I tried first. The patches fit the official 4.8 source. I ran them in a 4.9 development copy on a software renderer, so none has been timed on a real card.

### 138. Live bounced light: equal areas and true directions

**Problem.** SDFGI is Godot’s live bounced light. Around each probe it stores light in a small square picture that unfolds the whole sphere of directions. I found five small geometric mistakes in how that picture is filled and read. Together they make open areas too bright and shaded areas too dark, and they bend the direction the light comes from.

**Math.** Archimedes showed that equal slices of a sphere’s height have equal area. So to spread rays evenly, the height must be spread evenly. Godot’s formula crowds them towards the poles. The other repairs keep the sum of all directions at 4π, the true area of the unit sphere.

**Algorithm.** The complete change is `bounced.patch`, in three shaders.

1. **Even rays.** For a random `r`, use height `y = 1 − r²` and side length `√(1 − y²)`.
2. **Right total.** Weight the sum by π where the shader has 4, so all directions add up to 4π and not 16. Multiply the average that fog uses by `4/π`, so fog stays as it was.
3. **Texel centres.** Add half a texel when turning a texel’s place into a direction.
4. **True directions.** Store and read light by its real direction. Godot uses the direction after its probe grid has been squashed vertically (the Y scale setting, 75% by default).
5. **Surface direction at a hit.** Measure the slope over half a cell. Godot’s step of 0.001 is so small that about half of my test hits had no usable direction. Turn the result to face the ray, and use the ray’s own direction if the slope is zero.

**Tested in a running Godot**: a white ball in the open under a known sky. The truth is Godot’s own exact sky light.

| Light | Brightness today | Error today | Brightness, this brief | Error, this brief |
| --- | --- | --- | --- | --- |
| Even white sky | 1.25× | 27.7% | 1.00× | **0.1%** |
| Bright above | 1.08× | 29.3% | 1.00× | **2.3%** |
| From one side | 1.54× | 57.9% | 0.98× | **4.9%** |
| Glow overhead | 1.42× | 65.8% | 0.93× | **8.9%** |
| One bright patch | 1.20× | 30.6% | 1.03× | **8.1%** |
| Sunlit floor below | 0.67× | 35.4% | 0.86× | **15.8%** |

I also compared a whole yard with a slow, exact path tracer. In the shade the brightness rose from 0.48× to 0.76× of the truth, and the error fell from 56.8% to 34.5%. In the sun the error fell from 13.8% to 8.6%.

![Live bounced light in a yard: exact, Godot 4.8, and repaired](checks/round19/bounced.jpg)

**Limits.** Brightness changes, so a game tuned by eye to the old look will need its light energy set again. Shade is still too dark, because the probes are coarse. Light leaking through a 0.4 metre wall was slightly lower than before, but through a 0.1 metre wall it was slightly higher (0.091 to 0.119 of the sky). I tested two simple scenes, not a game.

**What added nothing.** Fitting the final light harmonics by least squares. Fitting the texels with a fixed 36 × 9 table lowered the error of a single-probe model from 4.2% to 2.7%. That is optional, and I did not build it.

**Accept when** the ball under an even white sky is within 1% of Godot’s plain sky light, and the time of the SDFGI pass does not change.

**Effort:** about 30 lines. No extra texture reads for the lighting itself.

### 139. Rough reflections rebuilt from one narrow and one wide read

**Problem.** Godot blurs the sky into a stack of pictures, one per roughness, as if you always looked straight at the surface. Real rough reflections stretch and lean towards the surface normal. Today’s shader makes up for that with one guess, `roughness²`.

**Math.** The real reflection lobe is close to a mix of two simple shapes: a narrower lobe, slightly turned, plus a very wide one. The widest picture in the stack is already read for ambient light. So the wide part can come almost for free, and the narrow part can be read from a sharper picture. I fitted the mix to the exact answer on eight photographed places, and scored it on angles and roughness values left out of the fit.

**Algorithm.** The complete change is `reflect.patch`. With roughness `r` and `v` = normal · view, each clamped to 0..1:

1. Turn: `t = r·(0.008 + 2.588r − 2.481r² − 1.233v + 1.056vr)`
2. Roughness to read: `q = r·(0.544 + 0.518r − 0.774r² + 0.269v + 0.314vr)`
3. Share of the wide read: `w = r·(0.035 + 0.113r + 1.291r² − 0.069v − 0.170vr)`
4. Read the stack in direction `normalize(mix(mirror, normal, t))` at roughness `q`. Mix in the widest picture, read along the normal, by `w`.

**Tested in a running Godot** with metal balls in three photographed places. Accuracy in dB, higher is better.

| Roughness | Quarry, today → this | Venice, today → this | Street, today → this |
| --- | --- | --- | --- |
| 0.20 | 24.8 → 25.0 | 21.3 → 20.9 | 19.0 → 18.7 |
| 0.35 | 31.4 → 31.6 | 29.6 → 30.2 | 27.5 → 28.3 |
| 0.50 | 36.5 → **37.8** | 35.0 → **39.3** | 34.9 → **36.9** |
| 0.65 | 31.9 → **35.9** | 30.7 → **38.7** | 31.9 → **35.3** |
| 0.80 | 31.1 → **37.2** | 30.7 → **40.2** | 31.3 → **36.4** |

**Limits.** The gain is for rough surfaces, above about 0.5. Below 0.35 there is nothing to gain, and it can be up to 0.4 dB worse. By eye it is a subtle change of shape and position. My patch makes a second read. A finished version should reuse the ambient read, which asks for the same texel. Without the wide read, a refitted formula gave under half the gain (2.0 of 5.1 dB in simulation). Reflection probes, clearcoat, screen-space reflections and the Mobile renderer are not changed.

**Accept when** roughness 0.65 and 0.8 gain at least 3 dB in your own scene, nothing loses more than 0.5 dB, and the ambient read is shared.

**Effort:** about 25 lines.

### 140. A clear sky from a small table, sunset and twilight included

**Problem.** `PhysicalSkyMaterial` uses a formula that ignores light scattered more than once. Its daytime sky is too grey, and it goes black as soon as the sun sets.

**Math.** Nearly all the sharp detail in a clear sky comes from two known formulas, one for air and one for haze. Divide those out, and what remains is so smooth that a 16 × 6 picture holds it for any one sun height. So do the slow physics once: march through the atmosphere, with later bounces added by [Hillaire’s 2020 method](https://sebh.github.io/publications/egsr2020.pdf). Then store 26 sun heights.

**Algorithm.** Ready to use, with no engine change: `clear_sky.gdshader`, `sky.gd` and `sky_table.bin` (60 KB) in `checks/round19/sky-ready`.

1. When the sun moves, blend the two nearest sun heights on a logarithmic scale. This gives two 16 × 6 pictures, one for air and one for haze.
2. In the sky shader, read both and multiply each by its own formula.
3. The table also gives the matching colour for the sun lamp.

**Tested in official Godot 4.8** against the slow calculation. Accuracy in dB, with `PhysicalSkyMaterial` given its best possible brightness.

| Sun height | PhysicalSkyMaterial | This brief |
| --- | --- | --- |
| 5.5° below the horizon | 3.6, black | **36.8** |
| 1.5° below | 3.0, black | **47.2** |
| 2.5° above | 25.6 | **53.6** |
| 9.5° above | 23.7 | **53.6** |
| 45° above | 19.0 | **54.0** |

![Clear sky at five sun heights: slow reference, PhysicalSkyMaterial, and the small table](checks/round19/sky.jpg)

**Where the simple method won.** I first compressed the table with a low-rank method, which stores a few mixes of base pictures. It gave 28 to 45 dB. Simply keeping all 26 sun heights gave 46 dB and is easier.

**Limits.** Clear sky at sea level only. No clouds, stars or sun disc. There is one kind of haze, and the haze setting only makes it stronger or weaker. The reference is a calculation, not a measured sky. For measured-quality skies see [the fitted model by Wilkie and others, 2021](https://cgg.mff.cuni.cz/publications/skymodel-2021/).

**Accept when** the sky costs no more than `PhysicalSkyMaterial` on a real card, and nothing jumps while the sun sets.

**Effort:** small. It is a shader and a script. Rename or remove the `class_name` if your project has rules about that.

### 141. Spot lamp shadows with the right softness

**Problem.** Give a spot lamp a size in Godot 4.8 and its shadows should be sharp near an object and soft far from it. Instead they stay nearly hard, and the softness depends on the lamp’s range setting. Others have reported this in [issue 80137](https://github.com/godotengine/godot/issues/80137) and [issue 84117](https://github.com/godotengine/godot/issues/84117). A proposed fix, [pull request 120772](https://github.com/godotengine/godot/pull/120772), was closed.

**Math.** Similar triangles. A shadow’s blur is the lamp size × (receiver distance − blocker distance) ÷ blocker distance. The shadow map stores a value based on 1 ÷ distance, not the distance. Godot’s code mixes the two, and multiplies where it should divide.

**Algorithm.** The complete change is `spot.patch`. Call the receiver’s distance along the lamp’s axis, divided by the range, `z`.

1. Search radius on the map: lamp size ÷ `z`, times the existing scale.
2. `k = max(range ÷ near, 1.0001)`, with the same near distance Godot uses for the lamp’s shadow map.
3. Blur: `max(d·z·(k − 1) − (1 − z), 0)`, where `d` is the average stored depth of the blockers. This is the triangle formula written in stored depth.

**Tested in a running Godot** against the average of 96 pictures with a point lamp moved over the lamp’s disc. Accuracy in dB.

| Lamp | Today, low / high quality | This brief, low / high quality |
| --- | --- | --- |
| 25 cm lamp, range 6 | 22.5 / 23.3 | **24.4 / 26.4** |
| 25 cm lamp, range 12 | 22.4 / 22.4 | **29.7 / 31.8** |
| 25 cm lamp, range 30 | 21.7 / 21.7 | **29.7 / 31.9** |
| 10 cm lamp, range 12 | 26.3 / 26.3 | **37.9 / 46.3** |

![Spot lamp shadows: exact, Godot 4.8, and repaired](checks/round19/spot.jpg)

**Limits.** Wide blurs show grain at low quality, as the picture shows. Large lamps at short range are still too dark in the core, the usual limit of this method. Shadows get softer, so scenes with a lamp size set will look different. Lamps without a size do not change. Round lamps (omni) are already right and need nothing. Area lamps were not tested. Sharing between neighbours (137) is not used here, because the lamp loop makes neighbour differences unreliable.

**Accept when** changing the range from 12 to 30 no longer changes the softness, and a lamp without a size gives the same picture as before.

**Effort:** about 5 lines. The same number of reads.

### What was searched and what is left after round nineteen

- **Tested and dropped:** low-rank sky tables, least-squares light harmonics, a changed divisor for the sun’s blur (no measurable difference at 1° and 4°), and reflections from a single read.
- **Open question:** a sun 4° wide gave a slightly narrower shadow edge in Godot than in my reference. I did not find out why.
- **Not covered yet:** screen-space reflections, reflection probes, area lamps, clouds, hair and geometry detail.

**To time on a real card, in this order:** 141 with one large spot lamp; 138, the SDFGI pass before and after; 139, a full screen of rough metal; 140 against `PhysicalSkyMaterial`. Time 137 with a 1° sun. 138, 139 and 141 already load on a real card without shader errors and visibly change the picture.
