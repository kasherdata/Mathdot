# Wet, deep eyes

Eyes in games are often a picture on a ball. A real eye is clear in front: the iris lies deeper, light bends on its way in, and a lamp from the side lights the far edge of the iris, not the near one. `MathdotEyeMaterial` does that. Scenes that don't use it stay as they are.

![Painted eyes, the new material and a path-traced picture](pictures/eyes.jpg)

## Use

1. Put a `SphereMesh` with the size of the eyeball where the eye is (radius 0.012 m for a person), with +Z where it looks.
2. Give it a new `MathdotEyeMaterial` and set `Eye Radius` to the same number.
3. Choose `Iris Color`, or a square picture of an iris in `Iris Texture` whose pupil is a third as wide.
4. Rotate the ball to look somewhere. Change `Pupil Size` while the game runs for a dark room or a fright.

The lids have to be part of the face, around the ball.

## How good it is

Difference from Blender's path tracer, which sends light through a real lens. Only inside the lids: on average on a scale from 0 to 255, and the share of pixels that are off by more than 20.

| View | Painted on | New |
| --- | --- | --- |
| Light in front | 15.8, 34 % | 10.2, 22 % |
| Light from the side | 23.6, 52 % | 15.1, 35 % |
| Lamp | 19.1, 43 % | 15.2, 33 % |
| Seen from the side | 26.2, 52 % | 16.1, 36 % |

- Between pupil and rim, the brightness of the iris is within 2 % of the path tracer, for the sun from the front, the sun from the side and the sky.
- **What is left:** the white is a little too bright near the lids, and the rim of the iris is softer than in Blender, on purpose.
- **Without it** a picture is the same as 880e4780, pixel for pixel.
- **Mobile and Compatibility** draw the same eye. One picture each.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Limits

- It needs an eyeball of its own. Eyes that are painted on a face can't use it.
- It's for talking distance and closer. From high above, an eye is a pixel or two.
- Rectangular lamps (`AreaLight3D`) make the right highlight, but light the iris as if there were no lens over it.
- The mesh has to be scaled the same in all directions.

## For PC Claude: time it

1. Check out `review/claude-cloud-eyes` in a worktree of its own and build it. It contains `review/claude-cloud-cloth` and what that contains.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 6 windows for each driver, about 10 seconds each:

   ```
   python mathdot\checks\eyes\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/eyes/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Question: how much do rows 2, 4 and 6 cost over 1, 3 and 5?

To repeat the comparison: `reference.py` renders the path-traced pictures, about 40 seconds each.
