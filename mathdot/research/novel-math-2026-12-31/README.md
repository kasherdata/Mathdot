# Four ideas of our own, 2026-12-31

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
- Closest known work: planar tiles in a screen-space tree (Widmer and others, 2015); min/max pyramids for displacement (Oh and others, 2006; Thonat and others, 2021 and 2023). We found no relief mapping with sloped tiles, but it is a small step from these.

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

## Ideas that turned out to be known

Checked by search: soft shadows from a distance transform of the shadow map (Rong and Tan, 2006); shading only what the last frame can't provide (Nehab and others, 2007); keeping color and slope together in mipmaps (Heitz and others, 2013); planar tiles for screen-space rays (Widmer and others, 2015).
