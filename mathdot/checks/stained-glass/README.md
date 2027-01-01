# Stained glass

`MathdotStainedGlass` lets the sun throw the picture of a window into a room. One node, one light and one shadow map serve a whole row of equal windows.

![Exact, Mathdot, Godot's own projector, empty windows](glass.jpg)

![Haze and bounced light](haze.jpg)

## Compared with a spot light that projects the glass

Godot can already project a texture with a spot light, as other engines do for stained glass. "Godot" below is that: one light outside each window, 15 m away, turned like the sun. "Exact" is the real sun, with a floor that looks back through the glass along 64 rays per pixel.

| | Godot's way | `MathdotStainedGlass` |
| --- | --- | --- |
| Mean difference from exact, whole hall (of 255) | 10.3 | **1.5** |
| Pixels off by more than 10 | 14.9 % | **3.9 %** |
| The same, near the floor | 25.5 and 36.2 % | **3.2 and 8.8 %** |
| Size of the picture on the floor | 1.4 times too large | right |
| Softness | as sharp as the texture | as the size of the sun makes it |
| Lights and shadow maps for five windows | 5 | **1** |
| Haze | white | takes the colors, with `rendering/mathdot/projectors_in_volumetric_fog` |
| Bounced light (SDFGI) | not colored | not colored, unless the visible glass glows |
| Follows the sun | by hand | by itself |

The colored haze was checked with plain light blue windows, against a light blue sun through empty ones. Red, green and blue of the beam, times 1000: expected 19.4, 29.1, 64.5; found 22.3, 31.2, 63.5; without the setting 85.4, 79.5, 72.3. Haze behind real glass is darker than behind an empty window, as it should be. `fog_energy` makes it stronger for effect.

## Why a light and not the sun itself

The colors come from a light of their own that takes direction, color, strength and size from the scene's `DirectionalLight3D`, every frame. It goes out with the sun, and things in the way of the sun stop it too. The picture agrees with one where the real sun is colored on its way through the glass ("Exact" above).

Coloring the sun directly would need another texture read for each pixel in the sun, everywhere in the game, and changes to `scene_forward_clustered.glsl`, which Cloud Claude is working on. What it could do better: two panes behind each other, and things farther than 50 m in front of the window.

## Limits

- `light_angular_distance` is used as Godot uses it for the edges of sun shadows, as a radius. The real sun has a radius of 0.27 degrees, so 0.5 is softer than nature.

- The softness is right on the floor, and a little too strong near the window.
- With a very large sun (2 degrees) the outline of the window stays too sharp.
- Things outside get the picture as well, up to 50 m in front of the window, if the sun reaches them on its way in.
- The visible glass has to be a mesh of its own with `cast_shadow` off.
- While the sun moves, the shadow map is drawn again for each 0.03 degrees and the picture made again for each half degree, about 4 ms of processor time.
- Not for the Compatibility renderer.

## Off by default

Nothing uses the node until it is placed, and the setting starts off. With both unused, five test scenes with sun, lamps and haze stay the same to the last bit. In `renderer_scene_cull.cpp`, spot lights begin their shadow map farther away only if their pancake size is negative, which no `SpotLight3D` can set.

## Run it

```
python run.py path/to/engine
python run.py path/to/engine d3d12
python run.py path/to/engine d3d12 time
```

The first two print the numbers above and save pictures in `out/`. The last one prints the graphics time of empty windows, Godot's way and the node, with five windows and with one, in clear air and in haze, three times each.

Made on 2026-12-31 with the software driver llvmpipe (Vulkan). **Not known yet:** the time on a graphics card, and Direct3D 12.
