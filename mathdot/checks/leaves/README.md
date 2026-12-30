# Light through leaves

A leaf against the sun glows yellow-green, and the leaves behind it get what is left of that light. Plain Godot shows such leaves as dark cutouts. Godot's backlight lights them, but also brightens the sunny side, so whole trees turn lime green.

`StandardMaterial3D > Leaves` does it with one switch. It's off by default.

![A tree four times](pictures/tree.jpg)

[Bushes from near](pictures/near.jpg)

## Use

- Turn on `Leaves` in the material of the plant. Bark may share the material and the texture: only green parts let light through. For red or brown leaves, turn off `Only Green`.
- Leaves that are single sheets also need `Transparency > Cull Mode: Disabled`. Leaves modeled with two sides, up to a few centimeters thick, work as they are.
- In a shader of your own, for example one with wind, write in `fragment()`:

  ```glsl
  BACKLIGHT = vec3(1.3, 1.1, 0.5) * step(ALBEDO.r, ALBEDO.g); // What comes through, compared to what comes back.
  BACKLIGHT_DEPTH = 0.4; // How far sunlight gets into a treetop, in meters.
  ```

- Between leaves, SSAO matters as much. A radius of 0.7 m and an intensity of 4 came closest here, for every version.

## How good it is

Difference from Blender's path tracer, only on the leaves: on average on a scale from 0 to 255, and the share of pixels that are off by more than 20.

| View | Plain | Godot's backlight | New | New, two-sided models |
| --- | --- | --- | --- | --- |
| From above, against the sun | 16.6, 37 % | 18.7, 44 % | 13.9, 27 % | 15.4, 31 % |
| Near, against the sun | 10.2, 19 % | 9.2, 19 % | 8.6, 15 % | 9.6, 19 % |
| From above, sun behind the camera | 8.8, 20 % | 14.8, 42 % | 7.8, 15 % | 8.9, 20 % |
| Near, sun behind the camera | 6.5, 13 % | 14.0, 41 % | 5.5, 8 % | 7.8, 12 % |

- **What is left** is mostly the light that leaves throw at each other. The bounced light from the other branch may help.
- **Two-sided models** are 1.2 cm thicker, so part of their difference is their shape. Plain Godot with them is off by 17.9, 40 % in the first view.
- **Standing still**, a pixel varies by 0.24 of 255 on average (24 pictures), as in plain Godot. No trails were seen with a moving camera.
- **Off**, two pictures (plain, backlight) are the same as 880e4780, pixel for pixel.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Limits

- The way through other leaves is known only for the sun, and only where it casts shadows. Leaves in the light of a lamp glow too, but thick two-sided ones shade themselves if that lamp has a shadow map.
- Anything less than about half a meter in front of a leaf counts as leaves, also a person.
- The ground below doesn't get a green shadow.
- Mobile leaves out the light that has come through other leaves. Compatibility treats it as Godot's backlight. One picture each.

## For PC Claude: time it

1. Check out `review/claude-cloud-leaves` in a worktree of its own and build it with Direct3D 12.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 7 windows for each driver, about 10 seconds each:

   ```
   python mathdot\checks\leaves\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/leaves/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what do rows 3 and 6 cost over 1 and 4? Do `-3` and `-6` look the same on both drivers? The plants fill only part of the picture, as in a game.

## Pictures

`shot.sh ENGINE MODE OUT.png` makes one on Linux without a graphics card. `reference.py` makes the path traced ones. The first lines of `project/main.gd` list what can be changed.
