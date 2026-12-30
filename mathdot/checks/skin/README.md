# Skin of real size

Light goes a few millimeters into skin before it comes out again. That makes shadows soft and red at their edge, and lets ears glow against the sun.

Godot blurs skin by the same part of the screen at any distance. Close up that's about right, but two steps away the blur is as wide as a cheek, and faces look like wax. It also blurs freckles and pores, and spreads light from a finger to the face behind it.

This setting spreads light in millimeters. It's off by default.

![The same head four times, from near and from two meters away](pictures/skin.jpg)

## Use

- Turn on `Rendering > Mathdot > Skin > Real Size` (Forward+ only), with TAA or another temporal anti-aliasing and without MSAA.
- In the material of the skin: `Subsurf Scatter` on, `Strength` 1.0 for real skin, `Skin Mode` on, and `Transmittance` on for ears and fingers. A shader of your own does the same with `render_mode sss_mode_skin`, `SSS_STRENGTH`, `SSS_TRANSMITTANCE_COLOR` and any `SSS_TRANSMITTANCE_DEPTH`.
- A model that was tuned with a lower strength against the wax can go back up to 1.0.

## How good it is

Difference from Blender's path tracer, only on the head: on average on a scale from 0 to 255, and the share of pixels that are off by more than 20.

| View | Hard surface | Godot's skin | New |
| --- | --- | --- | --- |
| Face, 0.6 m away | 11.5, 18.5 % | 9.3, 11.5 % | 8.8, 8.8 % |
| Face, sun behind it | 5.4, 10.3 % | 5.1, 8.2 % | 4.5, 6.5 % |
| Talking distance, 2.3 m | 10.3, 14.5 % | 10.0, 19.8 % | 8.7, 8.4 % |
| Game camera, 14 m | 11.0, 21.9 % | 12.3, 32.6 % | 11.0, 21.9 % |

- **From the game camera**, a head is 20 pixels high and skin is a hard surface again, as it should be. Godot's skin is worse there than none.
- **Standing still**, skin varies by 0.11 of 255 on average (24 pictures), as without it. No trails were seen with a moving camera.
- **Off**, two pictures (hard, Godot's skin) are the same as 880e4780, pixel for pixel.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Limits

- With MSAA, freckles are blurred too and nothing glows.
- Ears glow only in a sun, spot or point light with a shadow map, and weaker the coarser that map is.
- Only the brightness of the picture stays sharp. Its color is blurred by a few millimeters.
- Strengths are rounded to eighths.

## For PC Claude: time it

1. Check out `review/claude-cloud-skin-hair` in a worktree of its own and build it with Direct3D 12.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 5 windows for each driver, about 40 seconds each, because it makes the head first:

   ```
   python mathdot\checks\skin\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/skin/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what do rows 3 and 5 cost over 2 and 4? Do `-3` and `-5` look the same on both drivers? The head fills a third of the picture in rows 1 to 3.

## Pictures

`shot.sh ENGINE MODE OUT.png` makes one on Linux without a graphics card. `reference.py` makes the path traced ones, `kernel.py` the table in the shader. The first lines of `project/main.gd` list what can be changed.
