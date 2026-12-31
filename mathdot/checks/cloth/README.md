# Moving cloth

In Godot, a cape or a robe on a character moves with the bones like a board. `MathdotCloth3D` lets it fall, fold, swing and trail behind, and keeps it off the body.

![A figure walking, running and turning, with bones alone and with cloth](pictures/cloth.jpg)

Without the node in a scene, nothing changes.

## Use

1. Select the `Skeleton3D` of the character and add a `MathdotCloth3D` as its last child.
2. Choose the character's `MeshInstance3D` in `Mesh Instance`. Special bones aren't needed.
3. Say what is loose, in `Loose From`:
   - **Height**: everything below `Loose Height`. Quickest for a robe or skirt. Choose the `Surface` of the clothes, or the legs get loose too.
   - **Texture**: a picture on the character's UVs, red where it's loose. For a mesh that is all one piece.
   - **Vertex Color**: red in the mesh, painted in Blender.
   - **Bones**: names of cape or skirt bones, if there are any.
4. Run the scene. It doesn't move in the editor.

`Reach` is how far cloth may leave its place in the animation. Lower it when legs come through, raise it for a big cape. `Body Motion` is how much of quick turns it feels. Call `reset()` after moving a character by hand.

**For many characters:** `Most Points` sets how many points are simulated for each. A few hundred are enough for people in the background. From close up their folds are larger and softer.

**Waiting:** with `Simulate Ahead` (on by default) other processor cores work out the next frame's cloth while this one is drawn. Turn it off for a cutscene in which a leg must never show for a single frame.

## What it costs

Cape and robe, 4190 points for each figure, measured on 4 cores of a server that also had to draw the picture. Before is 6da6b644.

| | Before | Now |
| --- | --- | --- |
| Six figures, added to the frame | 52 to 54 ms | 0.3 ms |
| One figure, on another core | – | 1.9 to 2.4 ms |
| One figure with `Most Points` 700, on another core | – | 0.4 ms |

On a PC with a Radeon RX 9060 XT, before was 4.4 ms for each figure. The new version hasn't been timed there. If all cores are busy, a frame may still have to wait for the cloth of the last one.

![Before and now](pictures/before-and-now.jpg)

## Checked

- **Solver alone** (`mathdot/research/cloth/test_solver.cpp`): a hanging sheet stretches 4 % at most and 1.5 % in length; a strip swings 2 % slower than theory; the angle in wind is 1.7 % off; no point gets into a bar. Shaken at 3 m/s, one thread in a hundred stretches more than 19 % (15 % before the threads were pulled four at a time).
- **Figure**: 180 frames of walking and 180 of running, 4190 points, none inside the thighs or shins with `Simulate Ahead` off. With it on, 1 of 180 frames of walking (3 points, 1 mm) and 6 of running (at most 27 points, 4 cm) had some, each for a single frame, when a leg changes its speed at once.
- **Without the node** the picture is the same as 880e4780, pixel for pixel.
- **Mobile and Compatibility** show the same cloth. One picture each.
- **Not known yet:** the new version on Windows and with Direct3D 12.

## Limits

- A piece can go through itself. A cape over a robe mostly stays outside, but small red spots show in fast steps.
- The mesh should be modeled with the cloth around the body, not cutting into it.
- Only capsules stand for the body, so shoulder pads or a sword on the back need a `SpringBoneCollisionSphere3D` or `SpringBoneCollisionCapsule3D` as a child of the node.
- Blend shapes that move the cloth itself are drawn but not felt.
- While it runs, the character has its own copy of the mesh.
- A character out of sight of the current camera rests. If a second camera shows it, turn `Rest Out Of Sight` off.

## For PC Claude: time it

1. Check out `review/claude-cloud-cheaper` in a worktree of its own and build it. It contains `review/claude-cloud-visible-gi-3` and what that contains.
2. Close what else is running, then run this from the root of the worktree. It opens 7 windows for each driver, about 8 seconds each:

   ```
   python mathdot\checks\cloth\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/cloth/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: how many CPU ms does row 2 cost over row 1, and row 4 over row 3 for each figure? The `Cloth` column is what all figures together made the frame wait. An `optimize=speed` build gives the fair number.
