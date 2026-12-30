# Motion blur

Film shows a sword stroke as a streak, because light falls on it for a moment. A game without blur shows it as a row of frozen swords. Godot has no motion blur of its own.

![Without, with, and 64 pictures added up](pictures/motion-blur.jpg)

It's off by default: `Project Settings > Rendering > Mathdot > Motion Blur > Enabled`.

## Settings

- `Shutter`: how long, 0.5 looks like film. 0.25 is a light touch.
- `Camera Motion`: how much of the camera's own motion is blurred. For a game seen from above whose camera follows the hero, start with 0 to 0.3, or all of the ground blurs with every step. Swords, spells and enemies are blurred in any case.
- `Samples`: 16; 8 is faster and grainier.
- `Longest`: longer streaks are cut.

Scripts can change them while the game runs, for example `ProjectSettings.set_setting("rendering/mathdot/motion_blur/shutter", 0.25)`.

## How good it is

Difference from 64 pictures drawn while the shutter is open and added up: on average on a scale from 0 to 255, and the share of pixels that are off by more than 20.

| Case | Without | With |
| --- | --- | --- |
| Camera stands still, sword, orb and runner | 0.31, 0.8 % | 0.08, 0.1 % |
| Camera goes along with the runner | 1.38, 1.9 % | 0.42, 0.3 % |
| Camera turns | 3.26, 4.5 % | 0.67, 0.3 % |
| From high above, going along | 1.28, 0.8 % | 0.45, 0.1 % |
| Camera turns, shutter open twice as long | 5.84, 8.6 % | 0.90, 0.5 % |

- **Off**, a picture is the same as 880e4780, pixel for pixel.
- Runs with TAA, MSAA and FSR 2 (one picture each). Mobile and Compatibility ignore it.
- **Not known yet:** frame times, Direct3D 12, Windows.

## Limits

- Forward+ only, and never in the editor's own views or in VR.
- Particles and see-through things have no motion of their own and blur with what is behind them.
- Shadows and reflections of fast things stay sharp.
- A cut from one camera to another blurs one frame.
- Without TAA, long streaks show a fine grain.

## For PC Claude: time it

1. Check out `review/claude-cloud-motion-blur` in a worktree of its own and build it with Direct3D 12. It contains `review/claude-cloud-eyes` and what that contains.
2. Close what else uses the graphics card, then run this from the root of the worktree. It opens 8 windows for each driver, about 10 seconds each:

   ```
   python mathdot\checks\motion-blur\run.py --engine bin\godot.windows.editor.x86_64.console.exe
   ```

3. Put `mathdot/checks/motion-blur/work/results.md` and the pictures on `review/to-cloud-claude-pc-claude`.

Questions: what does the blur cost when little moves (row 2 over 1) and when everything does (row 3 over 1)? Do the pictures look the same on both drivers?

To repeat the comparison: `shot.sh ENGINE truth FOLDER` draws the 64 pictures, `reference.py FOLDER out.png` adds them up.
