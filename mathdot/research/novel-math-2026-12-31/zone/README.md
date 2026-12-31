# A zone of finer detail around the hero

Question from Asad, 2026-12-31: the player looks at the hero, so can everything near the hero be drawn finer than the rest? (Our first answer took "aura" for light and effects on the hero. That is a different subject, see [../aura](../aura/README.md).)

**Short answer.** Yes, it shows clearly, by day too. But with a camera that follows from above (about 14 m away, 40 degrees down) a small zone has a visible edge. A zone of 12 m that fades over its last 4 m hardly shows its edge. At that size it covers most of the picture, so the simpler choice is to do it on **all ground that the camera sees**, and thin only grass and debris toward the far end.

![As usual, 12 m, 8 m, everywhere](zone-of-detail.jpg)

Drawn in WebGL with a public model. Nothing ran in Mathdot, and nothing was timed on a graphics card.

## What gets finer

| Part | As usual | Finer | Pixels it changes alone |
| --- | --- | --- | ---: |
| Grass | about 20 blades per square meter on average | 170, moved aside by feet | 24 % |
| Ground | flat, with a normal map | real height up to 5 cm, shades itself, takes footprints | 19 % |
| Pebbles, leaves, twigs | about 2 per square meter | 42 | 16 % |
| Sun shadow | steps of 30 mm, soft | steps of 8 mm | 3 % |
| All together | | | 33 % |

A pixel counts as changed when its brightness differs by more than 12 of 255. Of these, grass shows most by eye, then the debris; the shadow changes few pixels, but they are next to the hero. The ground's height alone is modest at this distance. Darkening at the feet was the same in all pictures: ordinary contact darkening is enough. Dust was left out here.

## How wide, how soft

Everything stood still and only the zone moved 10 cm, one frame of running at 60 frames per second. A "spot" is a small patch that changes by more than 20 of 255 at once, so a visible pop.

| Radius | Spots, hard edge | Fade 2 m | Fade 4 m | Picture still unlike "everywhere" (4 m) |
| ---: | ---: | ---: | ---: | ---: |
| 4 m | 133 | 26 | 8 | 33 % |
| 6 m | 149 | 59 | 18 | 30 % |
| 8 m | 225 | 136 | 48 | 23 % |
| 12 m | 50 | 13 | 7 | 10 % |

- Popping is not the main problem once the fade is 4 m. The **edge itself** is: at 8 m, grass behind the hero visibly thins out as they walk away from it.
- Let blades and stones grow from the ground at different moments (a random number per blade), and never fade them by transparency.
- Lay the finer things over the usual ones. The usual blades never change, so nothing moves twice.

## What a zone saves

The camera sees about 525 square meters of ground. In view at once, with this scene's densities:

| | Blades | Pebbles, leaves, twigs |
| --- | ---: | ---: |
| As usual | 10,500 | 1,100 |
| 8 m, fading over 4 m | 27,000 | 5,500 |
| 12 m, fading over 4 m | 47,000 | 10,600 |
| Everywhere in view | 89,000 | 21,900 |

- **Grass and debris:** a 12 m zone saves about half of the finer pieces.
- **Ground:** its cost goes by pixels. The zone at 12 m covers about 80 % of the picture, so it saves little.
- **Shadow:** one map over the whole view needs about 37 m, so 4,700 steps at 8 mm. A map of 8192 has room to spare.
- The big saving is a different one: keep the finer pieces only for the few hundred square meters around the camera, made on the fly from the ground's map, and not for the whole level.

## Advice

1. One sharp sun shadow map and real ground height for all visible ground.
2. Dense grass and debris around the camera, full up to about 12 m from the hero, then thinner toward the top of the picture.
3. Closer cameras and talks see less ground, so the same rule covers them. Wide views need the usual thinning by distance.

Thinning by distance is an ordinary method; nothing here is new.

**Where the pictures flatter it.** The usual side is plain on purpose, and a real level may already have more grass. The scene has one kind of grass and simple props.

**Run it:** put three.js 0.170 under `npm/package` and `Soldier.glb` under `dl/`, make folders `o`, `pop`, `w0`, `w8`, `w12`, then `node stills.js`, `node walk.js 0 8 12`, `sheet.py`, `edge.py`, `video.py`. Camera distances in the scripts are rounded.
