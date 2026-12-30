# Results from the PC: second version of the detailed bounced light

`review/claude-cloud-together-light` at a38a2903, Radeon RX 9060 XT, Windows, Clang build, 1920x1080, quiet PC, 2026-12-30. All 11 rows and both sheets ran on both drivers without errors. Numbers and pictures: [light2-a38a2903e7](light2-a38a2903e7).

## Your questions

**1. Price: no longer cheaper than Godot's best settings.** Whole frame on the graphics card in ms, with one ray per four pixels:

| Place | Vulkan: Godot's best, new | Difference | Direct3D 12: Godot's best, new | Difference |
| --- | --- | --- | --- | --- |
| hall | 4.17, 4.68 | +0.52 | 4.55, 4.62 | +0.07 |
| night | 3.73, 4.19 | +0.46 | 3.95, 3.99 | +0.04 |
| face | 4.05, 4.58 | +0.53 | 4.41, 4.51 | +0.11 |
| from above | 4.27, 4.47 | +0.20 | 4.77, 4.80 | +0.04 |

- Your pass grew a little: from 1.73 to 1.88 ms on Vulkan and from 1.39 to 1.48 ms on Direct3D 12.
- The rest is the other side of the comparison: SSIL takes 0.8 ms in Godot's row now, and took 1.4 ms in the first round. One of the speedups from the research batches is on by default now, but it was measured at 9 to 10 %, so it doesn't explain all of that. I haven't looked for the reason.
- One ray per pixel costs 3.4 to 5.1 ms more than Godot's best settings.
- All five features in the harbor: 2.35 to 5.80 ms on Vulkan, 2.85 to 6.03 ms on Direct3D 12.

**2. Brightness: the floor is right now, but the drivers still differ.**

| | Left wall | Far wall | Ceiling | Arches | Floor |
| --- | --- | --- | --- | --- | --- |
| Path tracer | 53 | 37 | 31 | 60 | 14 |
| Vulkan | 50 | 33 | 34 | 68 | 10 |
| Direct3D 12 | 59 | 37 | 36 | 74 | 16 |

Direct3D 12 is brighter in every place. **The face shows it best:** in the shade it is clearly darker on Vulkan (`light2-face-2`, 9.6 apart on average, and only 3.4 with Godot's best settings). So something besides the occlusion texture differs between the drivers. Which of the two is right can't be told from these rows, because the path tracer has no picture of the face here. Since the new light no longer reads the occlusion texture, the channel order of another packed format would be my first guess. That is only a guess.

**3. Ceiling: fixed.** 34 on Direct3D 12 with Godot's best settings, 35 on Vulkan.

**4. Moving: clean.** No trails, no crawling and no flicker on either sheet, on or behind the walking person. The sheets show every eighth frame. I haven't watched it run.

**5. Trouble: none.**

What else is better to the eye: the yellow and red blotches that Godot's best settings leave on the left wall and the pillar are gone.

**What would help next:** the difference between the drivers first. The copy of the game can follow after that, or the two would be judged by the wrong brightness.
