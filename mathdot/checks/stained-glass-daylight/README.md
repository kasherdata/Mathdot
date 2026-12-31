# Stained glass in the light of the sun and the sky

Real stained glass colors a room softly even when the sun is somewhere else, because it always sees the sky. `MathdotStainedGlass.follow_daylight` (off by default) adds that. Direct sun, soft daylight, the brightness of the visible glass and the haze then come from the same sun and the same sky, for upright windows and for skylights.

![Left: without, right: with follow_daylight. Sun low into the window, from the side, behind the house, high through the skylight](room.jpg)

## What Godot's area light does with a picture

`palace.py` compares an `AreaLight3D` with exact light: every small piece of glass sends light straight to the surface, past the thickness of the wall. Four windows of 3 x 5 m, glass 0.45 m deep in the wall, an invented picture with black lead.

| | Share of the exact light, red / green / blue |
| --- | --- |
| A surface that sees nothing but the light | 1.000 |
| Without a picture (skylight, 10 x 9 m) | 1.00 |
| One light for the row, with the picture, floor 2 to 4 m from the wall | **0.36 / 0.38 / 0.27** |
| The same with `rendering/mathdot/correct_area_light_pictures` | 1.26 / 1.24 / 1.12 |
| The same, and less for the thickness of the wall (0.80) | 1.00 / 0.99 / 0.90 |

Godot averages the picture in sRGB. Black lead then counts far too much, and the light gets too dark and changes its color. The setting averages light instead. It is off by default, because it makes such lights brighter.

One light for the whole row is as good as one for each window. The black gaps between the windows do no harm.

## White light from above

`together.py` adds a skylight. White light doesn't take colored light away, it washes it out. Strength of the color, from 0 (white) to 1 (pure):

| | Exact | Our way | Godot's area light alone |
| --- | --- | --- | --- |
| Floor, 2 to 4 m from the wall | 0.45 | 0.46 | 0.24 |
| Floor, 4 to 8 m | 0.27 | 0.26 | 0.10 |
| A figure, 2 m away, side toward the window | 0.66 | 0.68 | 0.65 |
| A figure, side along the wall | 0.43 | 0.43 | 0.20 |

What goes straight through clear glass onto the floor comes from above the horizon, so it counts as sky only. With the average of sky and ground, everything was 20 to 30 % too dark.

## The node, for six places of the sun

`room.py`: one stained window (3 x 4 m), one clear skylight (3 x 3 m), a blue sky that is paler at the horizon. Light on the floor compared with exact:

| Sun | Red | Green | Blue | Without `follow_daylight`, outside the sun's patches |
| --- | --- | --- | --- | --- |
| 30° high, into the window | 0.98 | 0.94 | 0.89 | nothing |
| 40° high, from the side | 1.00 | 0.97 | 0.91 | nothing |
| 35° high, almost grazing | 1.04 | 0.95 | 0.87 | nothing |
| 35° high, behind the house | 1.04 | 0.95 | 0.87 | nothing |
| 75° high, through the skylight | 1.00 | 1.00 | 0.97 | nothing |
| below the horizon | 1.04 | 0.95 | 0.87 | nothing |

On a figure in front of the window: 0.84 to 0.96. The rest of the error comes from one brightness for each window, where the real sky is bluer overhead.

## The real sun, colored by each surface

The study `real-sun-stained-surface-fixture` (commit 4aaaaef0c9) colors the scene's own sun: a surface looks back through the glass along 16 or 64 rays, in its own shader. `receiver.py` does the same in this room. The sun's patch, 1 cm per point:

| | 30° high | 40° high, 20° to the side |
| --- | --- | --- |
| Off from exact, 1 ray | 20.8 % | 41.4 % |
| 16 rays | 3.0 % | 12.0 % |
| 64 rays | 1.7 % | 11.0 % |
| `MathdotStainedGlass` | 3.2 % | 9.9 % |

So both put the same picture in the same place. The node is simpler to use: every floor, carpet, statue and person takes its light without a shader of its own, and it reaches the haze. The study's way needs that code in each material and gives neither haze nor light from the sky. It is better for softness at heights other than the floor's, and it needs no shadow map.

## Limits

- **Shadows of the soft light are off.** Behind a person the floor should keep 48 % of it in the first half meter, 63 % up to one meter and 69 % up to two. Godot's shadow gives 41, 70 and 97 %, because it is cast from the middle of the light. Without a shadow, the light also shines through inner walls within `daylight_range`.
- Ceilings above the window get too much, because the glass counts the ground outside as sky there.
- Without the setting, the node makes up for Godot's average with a stronger light. From 2 m on that is about right. In the first meter, blue is about twice too strong.
- **Haze** from the soft light falls off faster than in nature with Godot's fog code for area lights. That was read in the code, not measured. Fog belongs to another line of work.
- Skies are measured when the sun has turned by 2 degrees, about 12 frames later. Clouds that move don't count until `update_daylight()`.
- Light that bounces from wall to wall is left out on both sides of the comparison.
- `outside_mask` was tried with one building that covers the sun and part of the sky.

## Cost

One more light for each row of windows: an area light without a shadow. Godot's documentation says that the first area light in view costs a little on everything. **Not timed on a graphics card, and not tried with Direct3D 12.** To time it, compare `room.tscn` with `mode=before` and `mode=daylight`.

With everything off, five test scenes and an area light with a picture stay the same to the last bit.

## Run it

```
python room.py path/to/engine         # First: it also draws the glass for the others.
python palace.py path/to/engine
python together.py path/to/engine
python receiver.py path/to/engine
python pictures.py path/to/engine     # Before and after, in out/room.jpg
```

Needs numpy, pillow and xvfb-run. Made on 2026-12-31 with the software driver llvmpipe (Vulkan).

## From our inventory

Used: exact light from a rectangle (Godot has it), the study `affine-area-projector-moments` for where its picture lookup is exact, `authored-slab-internal-reflection` for light that goes back and forth in a pane, and the form factor of two facing rectangles for the wall. Not used: the low-order harmonics of `sky-directional-ao-moment-hold`, because they need a change in the shader of all surfaces, and `textured-ltc-positive-tree`, because it costs many reads for a detail that soft light doesn't show.
