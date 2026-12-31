# Bounced light without what stands in front

`rendering/mathdot/separate_ssil_distances`, off by default. Forward+ only. From Dots' ssil-depth-conditioned-history, in a simpler form.

SSIL looks up the color of each surface it hits in the last frame, averaged over 32x32 pixels. A lantern close to the camera is in the same average as the wall far behind it, so that wall glows red without any light reaching it.

With the switch, a small compute pass (`ssil_history_layers.glsl`) splits each block of the last frame into a near and a far group and keeps the average color of both. The lookup then takes the group at the distance of the surface it hit. Places with a single surface get the old average.

| Red poles near the camera, wall 6 m behind them | False light on the wall, of 255 | At most |
| --- | --- | --- |
| Switch off | 4.76 | 48 |
| Switch on | 0.43 | 5 |
| Switch on, half size | 0.41 | 5 |
| Switch on, Ultra | 0.41 | 6 |
| Switch on, camera moving 3 cm per frame (off: 4.99, 53) | 0.92 | 9 |

The reference is the same room without the poles.

- Real light stays: poles right at the wall, and a glowing box at a wall, change by at most 1 of 255.
- Off gives exactly the picture of the engine without this change (Vulkan, doorway).
- More than two distances in one block still mix. Something as near as the surface behind it can't be told apart.
- Memory at 1080p: about 50 KB.

## Cost

The first version (commit 66677a9e2f) was timed on the PC's graphics card at 1080p, in ms per frame, the middle of three rounds:

| | Off | On | More |
| --- | --- | --- | --- |
| Direct3D 12, High, lamps | 1.245 | 1.609 | 0.36 |
| Direct3D 12, High, cellar | 1.200 | 1.469 | 0.27 |
| Direct3D 12, Ultra, lamps | 1.154 | 1.430 | 0.28 |
| Direct3D 12, Ultra, cellar | 1.075 | 1.318 | 0.24 |
| Vulkan, High, lamps | 1.287 | 1.776 | 0.49 |
| Vulkan, High, cellar | 1.180 | 1.588 | 0.41 |
| Vulkan, Ultra, lamps | 1.145 | 1.561 | 0.42 |
| Vulkan, Ultra, cellar | 0.948 | 1.392 | 0.44 |

One test build held this and other open branches, and other programs used the PC. Single pairs varied from 0.16 to 0.51 ms. Direct3D 12 and Vulkan gave the same picture there: false light of 0.64 on average and 11 at most, instead of the 0.37 and 5 of this version on a software driver. Why is not known. Rounding on flat walls was ruled out (forced both ways, still 0.37); the other branches in that build were not.

**The version here is newer and has not been timed, nor tried on Direct3D 12.** It should be cheaper, because it reads less:

| Reads | First version | Now |
| --- | --- | --- |
| Per block of the last frame, one surface | 1,024, one after another | 256, spread over 64 threads |
| Per block, two surfaces | 1,024 | 512 |
| Per sample, one surface | 3 | 1, as in Godot |
| Per sample near an edge | 7 | 3, or 10 where the blend holds another surface too |

In the cellar both versions differ by at most 2 of 255.

`python run.py path/to/engine` repeats all of it in about a minute. `case=cellar` is the scene with lanterns.
