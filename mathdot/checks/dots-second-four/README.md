# Character marks, ropes, body reactions, overgrowth

Dots' second four features, reviewed and repaired on `review/claude-dots-character-marks`, `-ropes`, `-body-reactions` and `-overgrowth`. What each does, what was checked and what is missing stands in `modules/mathdot_*/README.md`.

`python run.py GODOT OUTPUT_FOLDER` runs the tests, draws the demos with Direct3D 12 and Vulkan, and times them. On a PC that is in use, add `--prefix` with a command that hides windows. Lines with `TIME` and `CROWD` are the results to keep.

Worth a look by eye on Windows: the lantern's swing (`ropes --close`), fast movement with temporal smoothing, leaf shadows, and the click-to-grow tool in the editor.

Run in the cloud on 2026-12-31 with software Vulkan: all tests pass and all demos draw in one build. The times need a real graphics card and take too long there.
