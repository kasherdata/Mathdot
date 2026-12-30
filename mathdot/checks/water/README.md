# Water check

A harbor and a river, made by script, to compare the node `MathdotWaterBody3D` with a plain water plane. Nothing in them comes from a game.

![Harbor](pictures/harbor.jpg)
![River](pictures/river.jpg)

"Plain water plane" is what Godot offers by itself: a flat mesh with a see-through standard material and two layers of moving bumps. Both columns were drawn by Mathdot, which draws such a scene the same way as official Godot 4.8.

## Use

```
godot --path mathdot/checks/water -- scene=harbor camera=quay                     # just look
godot --path mathdot/checks/water -- scene=river look=1 camera=bank out=/tmp/a.png  # one picture
godot --path mathdot/checks/water -- scene=harbor camera=beach clip=96 out=/tmp/a.png # 96 pictures in a row
godot --path mathdot/checks/water --script res://numbers.gd                       # the math
python spectrum.py                                                               # wave heights against the formula (needs numpy)
```

- `water=none`, `plain` or `new`, and `look=0` (realistic) or `1` (painted).
- Harbor cameras: `quay`, `sea`, `beach`, `clear`, `above`. River cameras: `bank`, `rapids`, `pool`, `above`.
- `set=wind_speed:15.0,surf_height:1.0` changes properties of the node.

## Results, 2026-12-30

On a computer without a graphics card (Mesa's llvmpipe). So there are **no frame times**.

| Check | Result |
| --- | --- |
| Scenes without the node, before and after this module, 960x540, harbor and river | 0 pixels differ |
| Transform against sums done by hand, 180 places, 8 values each | largest error 4e-6 of values up to 9.9 |
| Wave height for wind 9 m/s and 30 km of open water | 0.994 m; the integral of the published formula gives 0.997 m |
| Light on the ground, 4 depths, calm and wavy | the mean stays 1.0000; calm water throws no pattern |
| 96 pictures in a row, beach and river | no jumps: the largest step is 1.4 times the mean step |
| Looking at the ground once, when the scene starts | 0.3 s for the harbor, 0.9 s for the river, on 4 cloud processor cores |
| Forward+, Mobile, and rendering in its own thread | same picture to the eye, no errors from the node |
| Compatibility | calm, flat water with color, reflections and shore foam, but no waves |

## For the PC

Please measure on the Radeon RX 9060 XT, in Vulkan and in Direct3D 12, at 1920x1080 and 2560x1440, each with `water=none`, `plain` and `new`:

1. `scene=harbor camera=sea` (the water fills half the picture) and `camera=quay`.
2. `scene=river camera=rapids`, with `look=0` and `look=1`.
3. The GPU time of the block "Mathdot water" in a frame capture. That is the wave and light math, and it doesn't depend on the resolution.
4. The same with `set=reflections:0.0`. Up to 30 steps for each pixel make this the likeliest expensive part.
5. In Direct3D 12, whether the light pattern and the waves show at all. They need image formats that not every driver can read back.
