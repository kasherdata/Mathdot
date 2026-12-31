# Detail where the eye is

Question from Asad, 2026-12-31: players look at their character and its target, so can that part of the picture get more detail, moving along with them?

**Answer.** Yes, but not with textures or triangles while the camera is far away. There the screen is the limit. A sharper sun shadow shows clearly. Textures and models pay off when a face fills the screen, as in talks.

Seen by a following camera about 14 m away and by a nearer one at about 10 m, both with a 40 degree view. All numbers come from a small WebGL scene with a software renderer, not from Mathdot.

![Shadows and textures compared](../detail-on-the-hero.jpg)

## How much fits on the screen

| Camera | Screen | Size of a pixel at the hero | Hero, 1.8 m | Share of the picture |
| --- | --- | ---: | ---: | ---: |
| 14 m | 1080p | 9.6 mm | 167 x 57 pixels | 0.25 % |
| 14 m | 4K | 4.8 mm | 334 x 115 | 0.25 % |
| 10 m | 1080p | 6.4 mm | 263 x 86 | 0.6 % |
| 10 m | 4K | 3.2 mm | 526 x 172 | 0.6 % |
| 0.9 m, a talk | 1080p | 0.6 mm | a head is about 400 pixels tall | most of it |

## What shows

Pixels that differ clearly (by more than 20 of 255) from the best picture. The three objects cover very roughly 10,000 pixels in the first column.

| Change | 14 m, 1080p | 14 m, 4K | 10 m, 1080p | 10 m, 4K |
| --- | ---: | ---: | ---: | ---: |
| Textures at most 1024 wide (from 2048 on two of three objects) | 0 | 12 | 4 | 26 |
| Textures at most 512 | 5 | 214 | 70 | 894 |
| Textures at most 256 | 108 | 1622 | 672 | 5153 |
| Half the triangles (26,500 instead of 53,000 for all three) | 265 | 1587 | 816 | 4111 |
| Sun shadow map with steps of 38 mm | 1918 | 8390 | 4062 | 17071 |
| 15 mm | 444 | 2429 | 1056 | 5220 |
| 8 mm | 55 | 611 | 232 | 1519 |
| 2 mm | 0 | 0 | 0 | 5 |
| One sample per pixel, no smoothing over time | 1494 | 3169 | 2392 | 4392 |
| Four samples per pixel | 276 | 688 | 508 | 1009 |

The best picture for the shadows adds up 24 directions of a sun 0.53 degrees wide. The triangle counts were cut by a simplifier, which also moves the texture a little, so that row is on the strict side. We didn't have a model with more triangles to test the other direction.

## What to make richer, best first

1. **The sun shadow of the hero and the target.** Two ways:
   - **Settings only:** one map (Orthogonal) that ends where the picture ends, at 8192. For a view that ends at 40 m this gives 7.6 mm per step. Needs a time run, because the map is large.
   - **A small map of their own,** a box of a few meters around both, about 2 to 4 mm per step. Known: [CryEngine](https://www.cryengine.com/docs/static/engines/cryengine-5/categories/23756816/pages/26215320), Unreal, and [Unity's The Blacksmith](https://blogs.unity3d.com/fr/technology/unique-character-shadows-in-the-blacksmith) have it. For a following camera we found one saving: the first of the four sun maps covers ground that the camera never sees, so the box can take its place. Everything that stands toward the sun is drawn into it, so houses still shade the hero. Fade to the ordinary map at the edge of the box, and move the box in whole steps so the shadow doesn't crawl. Not built.
2. **Smoothing.** Four samples per pixel on two characters cost little, since they cover about 1 % of the picture. A smoother such as FSR already gathers samples over time, so the gain is only in fast movement. Not tested with FSR.
3. **Textures and models for talks.** At 0.9 m a texture dot of about one pixel (0.6 mm at 1080p) is the useful limit; twice as coarse is clearly visible. For a head that means 2K, and 4K only on a 4K screen. Load them in the background when the player comes near someone who can talk, and swap before the camera cuts. Godot already loads in the background (`ResourceLoader.load_threaded_request`).

A camera that eases closer in a duel does more than any of these: from 14 to 10 m the hero gets about twice the pixels. That changes how the game plays.

## What could pay for it

Coarser shading at the rim of the picture. But without an eye tracker nobody knows where the eye is, and it leaves the hero often: in shooters [up to 80 % of the looking time in fights](https://www.cg.tuwien.ac.at/research/publications/2013/sundstedt-2013-vag/sundstedt-2013-vag-Paper.pdf) went to enemies and explosions. We found no such numbers for a camera from above. `VRS_ADAPTIVE` looks at the picture instead of guessing the gaze, so it is the safer saving.

## Is it new?

No. Spending detail where the task draws the eye is known since at least [Cater and others, 2003](https://diglib.eg.org/items/c76e6fd2-337f-4e4e-b8a0-f2127f239860/full), and headsets shade the rim more coarsely. Putting the hero's box into the unused first sun map is a small practical step that we didn't find elsewhere.

## Run it

`scene.html` and `run.js` need three.js 0.170, meshoptimizer 0.22 and Playwright, plus Soldier.glb from the three.js examples and Corset and SciFiHelmet from Khronos glTF-Sample-Assets under `dl/`. `textures.js` and `shadows_models.js` draw, `a1.py` and `a2.py` compare. The distances in the scripts are rounded, so the numbers will differ a little.
