# Shadows for every lamp

In official Godot, a lamp only casts shadows if it has a shadow map, and each map has to be drawn again whenever something moves in its light. So games give most lamps none, and people and furniture seem to float in a lamp-lit room.

This setting gives a shadow to all lamps without a map. The eight that bring the most light to the picture get a map by themselves (`Full Maps`). For the others, fine shadows come from the depth buffer, at one price for any number of lamps. Each of them also gets a small shadow map for what the camera doesn't see and for fog, and only two of those are drawn in a frame. It's off by default.

![Three pictures of a dungeon room](pictures/game-camera.jpg)

[The same from nearer](pictures/from-near.jpg) (both made before the small maps)

![At eye height and in fog](pictures/small-maps.jpg)

## Use

- Turn on `Rendering > Mathdot > Lamp Shadows > Enabled` (Forward+ only), together with TAA or another temporal anti-aliasing.
- Leave shadow maps on for the one or two lamps that matter most, and off for the rest.
- A soft light that follows the player shouldn't cast one. Turn off `Shadow > Contact Shadows > Allow` on it (in a script: `light.shadow_contact_shadows_allow = false`).

## How good it is

Difference from a shadow map for every lamp, on average and as the share of pixels that are off by more than 20, on a scale from 0 to 255:

| Camera | Lamps | Without shadows | Depth buffer only | With small maps |
| --- | --- | --- | --- | --- |
| From above, 14 m away | 11 | 7.4, 15.9 % | 2.3, 3.7 % | 1.0, 1.0 % |
| From above, people walking | 20 | 8.2, 17.2 % | 2.5, 3.5 % | 1.4, 1.1 % |
| At eye height | 11 | 4.0, 8.7 % | 2.6, 4.8 % | 0.9, 0.7 % |
| At eye height, fog | 11 | 10.4, 25.5 % | 9.5, 23.7 % | 0.5, 0.0 % |
| At eye height, spot lights | 11 | 1.1, 1.9 % | 1.8, 3.1 % | 0.2, 0.4 % |

- **What is left** is mostly softness: these lamps are 8 cm wide, those of the shadow maps are points.
- **Standing still**, a pixel varies by 0.14 of 255 on average (30 pictures), as with shadow maps. No trails were seen with a moving camera or walking people.
- **Off**, four pictures are the same as 880e4780, pixel for pixel.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Cheaper now

On a PC with a Radeon RX 9060 XT at 1080p, the first version took 1.7 ms of a frame, and shadow maps for 20 lamps 0.33 ms. So now the brightest lamps have maps, and the rest run at half the width and height. Here everything runs on a processor, so only the share counts:

| 20 lamps, 960 x 540, on a processor | Added to a frame |
| --- | --- |
| Before | 248 ms |
| Same picture, but skipping places without shadows (`Half Size` off, `Full Maps` 0) | 143 ms |
| At half the size (`Full Maps` 0) | 54 ms |
| At half the size with eight full maps (as it is now) | 200 ms |

The last row is so high because a processor draws shadow maps slowly. A graphics card doesn't.

Difference from a shadow map for every lamp, as above:

| Camera | Before | Half size, no full maps | With full maps |
| --- | --- | --- | --- |
| From above, 11 lamps | 1.0, 1.0 % | 1.5, 1.5 % | 0.2, 0.1 % (8 maps) |
| From above, 20 lamps, people walking | 1.4, 1.2 % | 2.0, 1.9 % | 1.1, 0.4 % (4 maps) |
| At eye height, 11 lamps | 0.9, 0.6 % | 1.3, 1.0 % | 0.6, 0.2 % (4 maps) |
| At eye height, spot lights | 0.2, 0.4 % | 0.3, 0.5 % | 0.1, 0.1 % (4 maps) |
| At eye height, fog | 0.5, 0.0 % | 0.6, 0.1 % | 0.2, 0.0 % (4 maps) |

It's as calm as before: standing still with 20 lamps, a pixel varies by 0.30 of 255 (0.38 before, 0.28 with a map for every lamp).

![Before, now, and a map for every lamp](pictures/cheaper.jpg)

## Limits

- When the camera moves on and another lamp becomes one of the eight, its shadow gets sharper at once, and the one that lost its place softer.

- Small maps are 256 pixels wide with Godot's default atlas, and there is room for 32 lamps at a time (64 spot lights). With more in the picture, the rest go without. Shadows of thin things outside the picture are missing or rough.
- A small map can be a few frames old. When many lamps wait for their turn, the shadow of someone who runs outside the picture comes late.
- Without small maps, the depth buffer has to guess how thick things are (`thickness`), and light goes through walls whose near side is hidden.
- Glass, smoke and other transparent things neither cast nor get these shadows.
- No area lights, no lights with negative energy, no XR.

## For PC Claude: time it

1. Check out `review/claude-cloud-cheaper` in a worktree of its own and build it with Direct3D 12.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 13 windows for each driver, about 15 seconds each:

   ```
   python mathdot\checks\lamp-shadows\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/lamp-shadows/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Rows 2 and 5 are the mix as it is now. Row A has only half size, row B only full maps, row C has the full size and no full maps, as the first version. Row 9 leaves the small maps out, row 0 has fog.

Questions: is row 5 or row B the better choice for 20 lamps? What do rows 2 and 5 cost over 1 and 4, and how much of that is the small maps (5 against 9)? What do the shadow maps in 3 and 6 cost in comparison? Do `-2` and `-5` look like `-3` and `-6` on both drivers? Any crawling or trails when you watch?

## Pictures

`shot.sh ENGINE MODE OUT.png` makes one on Linux without a graphics card. The first lines of `project/main.gd` list what can be changed.
