# Lamps mirrored in polished floors

Off by default. The switch is timed on a graphics card; the glints were too slow there, and their faster version is not timed yet.

**What was missing.** Next to a path traced picture (Blender Cycles), polished stone looked duller in the engine. Drawn
apart, nearly all of the difference was the mirror image of lamps and glowing things in the uneven stone. Mirrored people
and walls hardly count: seen from 40 degrees above, stone mirrors about 5 percent, so only lamps are bright enough.

**Two causes, two repairs.**

1. `rendering/mathdot/correct_lamp_size_reflections` (needs a restart). Godot adds the lamp's size to the angle in its
   highlight formula. The disc gets twice as wide as it should, and every point of it gets the full brightness of a point
   lamp. On polished stone (roughness 0.12) a ball of 0.3 radians reflects hundreds of times too much light. The new
   formula is exact for a round lamp facing the surface and close elsewhere: seen from the mirror direction, the gloss is
   an evenly covered sphere and the lamp a circle on it, so its share is the area of a spherical cap. One square root, no
   loop. The sphere view of GGX is known (Dupuy, Heitz, Belcour, *A Spherical Cap Preserving Parameterization for
   Spherical Distributions*, 2017); the stretching for slanted views is ours and approximate.
2. Shader piece `glinting_floor` in `MathdotShaders`. One pixel covers several bumps of the normal map. Averaging the
   bumps first removes their glints. The piece reads eight places in the pixel and adds up their light. It works with the
   slopes of the bumps instead of directions, four at a time, and stops early for a lamp whose mirror image is far from all
   eight slopes (under a hundredth of what a gray floor scatters). It needs the lamp's
   size, so `light()` has a new value `LIGHT_DISC`: 1 minus the cosine of the lamp's half angle, 0.0 without a size.
   The piece holds its own copy of the formula, so it works without the switch, too.

**Results** (Sponza hall, 960 x 648 pixels at the scale of 1080p, against Cycles; clipped brightness, 1.00 is Cycles):

| Region | Engine now | Both repairs |
| --- | --- | --- |
| Light under the glowing ball | 0.72 | 1.06 |
| Glints under the ball | 0.58 | 1.04 |
| Light around the lamp | 0.77 | 0.87 |
| Glints around the lamp | 0.79 | 0.96 |

- "Engine now" mirrors the ball with screen-space reflections, and its light has `light_specular` 0. With the ball's
  light mirrored by today's formula the light was 2.17 times too much even after clipping, a white disc with a hard edge.
- `round_lamp.py` compares the formula with random directions: total light within 4 percent for roughness 0.12 to 0.5
  and lamps of 0.02 to 0.3 radians, mean error up to 9 percent of the lobe. Godot's is 1.0 to 500 times too bright.
- Walking sideways at 3.5 m/s with TAA: pixels of the floor that flash for one frame 0.15 percent now, 0.19 with the piece.
- Tried and not needed: larger screen-space reflection settings, roughness limiter off, sharper mipmaps (none closes the
  gap), and a mirrored second drawing of the floor at half size (works, no visible gain, also not on a wet floor of
  roughness 0.04). With both repairs, screen-space reflections can be off for such a floor: same picture. Not tested:
  bright windows, metal floors and low cameras, which mirror more.

**How to use it.** Switch on, give each lamp a `light_size` as big as its flame or bulb and `light_specular` 1.0, use the
piece on the floor's material. A glowing mesh at the lamp should be transparent (alpha), or screen-space reflections show it
a second time. A `light_size` also makes a shadowed lamp use soft shadows, which cost more; `shadow_blur` 0 avoids that.
Not covered: anisotropic materials, clearcoat, and area lights, which have their own formula.

**Time it:** `godot --path mathdot/checks/lamp-reflections -s floor.gd -- [glints] [plain] [out=picture.png]`, with the
switch in its `project.godot`. The floor fills nearly the whole picture, under eight lamps.

Radeon RX 9060 XT, 1080p, graphics card milliseconds, middle of three rounds, commit 257d1627b1 (first glint version):

| | Direct3D 12 | Vulkan |
| --- | ---: | ---: |
| Lamps without a size | 0.53 | 0.48 |
| Lamps with a size, switch off | 0.59 | 0.59 |
| Switch on | 0.70 | 0.69 |
| Switch on, first glints | 2.10 | 1.96 |
| Switch off, first glints | 2.10 | 1.97 |

The switch costs 0.10 ms, the first glints 1.4 ms more. The last two rows are the same picture, because the piece has its own
copy of the formula. Compiles on Direct3D 12 without errors, same look.

**The faster glints** (now in the piece; its functions and the lines to paste have changed): with the software driver, 1080p,
the extra time over a floor without glints fell from 176 to 26 ms. That shows less work, not what a graphics card needs. Against the first version 0.15 percent of
the pixels differ by more than 20 of 255. In the Sponza hall the four numbers are 1.08, 1.00, 0.86 and 0.95 (first version 1.06,
1.04, 0.87, 0.96), and flashes while walking are the same (0.16 percent over 10 frames, 0.09 without glints).
`fast_glints.py` compares the slope formula with random directions: total light 0.93 to 1.01, for bumps up to 0.3 in slope.
