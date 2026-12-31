# Bounced light without what stands in front

`rendering/mathdot/separate_ssil_distances`, off by default. Forward+ only. From Dots' ssil-depth-conditioned-history, in a simpler form.

SSIL looks up the color of each surface it hits in the last frame, averaged over 32x32 pixels. A lantern close to the camera is in the same average as the wall far behind it, so that wall glows red without any light reaching it.

With the switch, a small compute pass (`ssil_history_layers.glsl`) splits each block of the last frame into a near and a far group and keeps the average color of both. The lookup then takes the group at the distance of the surface it hit. Blocks with a single surface keep the old lookup.

| Red poles near the camera, wall 6 m behind them | False light on the wall, of 255 | At most |
| --- | --- | --- |
| Switch off | 4.76 | 48 |
| Switch on | 0.37 | 5 |

The reference is the same room without the poles.

- Real light stays: poles right at the wall, and a glowing box at a wall, change by at most 1 of 255.
- Works with a moving camera, at half size and at Ultra quality (looked at, not measured).
- Off gives exactly the picture of the engine without this change (Vulkan, doorway).
- More than two distances in one block still mix. Something as near as the surface behind it can't be told apart.
- Memory at 1080p: about 50 KB. Reads: the pass reads a quarter of the pixels, and samples near edges take seven reads instead of one. **Not timed on a graphics card. Direct3D 12 not tried.** Time it before a game turns it on.

`python run.py path/to/engine` repeats all of it in about a minute. `case=cellar` is the scene with lanterns.
