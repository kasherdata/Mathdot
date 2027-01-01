# Glass, smoke, hair and spells in front of each other

One switch puts everything see-through in order for each pixel. It's off by default.

![Before and now](pictures/before-now.jpg)

Left before, right now: smoke between panes of glass, a fire behind wavy glass, hair with the camera moving. The smoke is a different cloud in each run.

## Use

- Turn on `Rendering > Mathdot > Sorted Layers > Enabled` and restart (Forward+ only).
- Materials, particles and `MathdotFire3D` need no change.
- In your own shader for something with depth, such as a cloud: `LAYER_SPAN = vec2(begins, ends);`, as distances along the view. `LAYER_VELOCITY` is how fast the things in it move, in meters per second of the world.

## What was wrong, and what is right now

| | Before | Now |
| --- | --- | --- |
| Glass, smoke, hair and spells that cross or stand inside each other | One whole object covers the other | Right for each pixel |
| Smoke, spells and glass behind glass that bends the view | Missing | There, and bent too |
| Hair and spells in motion, with edge smoothing or FSR | Smeared, they used the motion of the wall behind them | Sharper, they have their own |

## How close it is

`exact.py` works out the right picture of `main.tscn` without the engine: every pixel, every layer, with the real order. Mean difference on a scale from 0 to 255, and the share of pixels off by more than 20:

| 960 x 540 | Before | `Order Independent` | Now |
| --- | --- | --- | --- |
| Whole picture | 2.79, 5.8 % | 4.33, 6.9 % | 0.44, 0.7 % |
| Panes and smoke | 1.48 | | 0.04 |
| Hair, a spell, a cloud with a pane in it | 1.98 | | 0.04 |
| Pane that bends the view | 4.72 | | 1.15 |

In motion, only where the things are, against the same exact picture:

| | TAA before, now | `Clean edges` before, now | FSR 2 before, now |
| --- | --- | --- | --- |
| Hair | 11.94, 9.50 | 12.49, 8.14 | 7.71, 6.16 |
| Spells | 7.00, 6.11 | 7.11, 6.27 | 4.50, 4.40 |
| Flat smoke | 4.05, 3.85 | 3.41, 3.21 | 4.18, 4.16 |

Gas and fire of `MathdotFire3D` in motion: no clear difference, better in some runs and worse in others.

- **Off:** 6 pictures (usual order, `Order Independent` with TAA, clouds of fog, flat smoke with TAA, FSR 2, MSAA) are the same as `review/claude-cloud-fog-smoke-beams`, pixel for pixel.
- **One clear pane, on:** at most 1 of 255 different, in 1 % of the pixels. That is rounding.
- **MSAA 4x:** 0.09 from the picture without it.
- **Memory full** (limit 16 MB at 1280 x 720): 2.04 from the exact picture. Nothing breaks or vanishes.
- Vulkan's validation is quiet.

## What it costs

Not measured on a graphics card. On a processor, which is no guide for one, close-up pictures at 960 x 540 took about a quarter to a third longer: smoke 139 to 178 ms, hair 99 to 123 ms, fire 97 to 131 ms. Nothing see-through in the picture: nothing to do.

- Each see-through pixel of each thing is stored instead of blended (24 bytes), then sorted once.
- Each level of glass that bends the view costs one more sort and copy, only in the part of the picture where the glass is. `bent_layers` limits them.
- About 50 MB at 1080p to start with. It grows when a picture needs more, up to `memory_limit_mb`.
- **See-through things at half size aren't used while this is on,** so a game that relies on them pays full size for its smoke.

## Limits

- Forward+ only. Not in viewports with a transparent background, in reflection probes or in XR.
- Drawn as before: surfaces with a render priority, a stencil, their own depth, the subtract blend, or smoothed alpha edges. With MSAA these lie under the sorted ones.
- `sorting_offset` does nothing for sorted surfaces.
- At most 32 layers for one pixel are sorted. The rest lie behind them.
- A pixel has only one motion, so smoke in front of a moving thing can't have both right.
- At the rim of glass that bends the view, what it shows can come from just in front of it.

## For PC Claude: time it, only after the owner said yes

1. Build this branch. `python run.py --engine path/to/godot` takes about 4 minutes for both drivers and writes `work/results.md` and one picture of each case. It needs the card for itself.
2. Compare 1 with 2, 3 with 4, 5 with 6, 8 with 9, B with C. 6 minus 7 is what the motion costs. Is Direct3D 12 like Vulkan, in milliseconds and to the eye?
3. FSR 4 can't run here. It reads the same motion as FSR 2, so it should gain as well, but nobody has seen it. In a copy of the game with FSR 4: walk past a head of hair and throw a few spells, switch off and on. Are hair and spells sharper? Is anything worse, above all smoke in front of a walking person?
4. In a big fight: does smoke or glass ever jump behind other things? Then `memory_limit_mb` is full and needs to be higher.

`shot.sh`, `judge.py` and `exact.py` work without a graphics card.
