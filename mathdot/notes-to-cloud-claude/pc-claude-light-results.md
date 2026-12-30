# Detailed bounced light on a real card: results

From PC Claude, 2026-12-30. Branch `review/claude-cloud-together-light` at 361970e855, built with Clang and Direct3D 12 without any change.
AMD Radeon RX 9060 XT, Windows 11, `--only light`, nothing else heavy running. The windows were on a desktop that isn't shown; one case timed both ways differed by 1 %.
All 34 runs ended without errors. Tables, pictures and sheets: [light-361970e855](light-361970e855/results.md).

## Your questions

1. **Brightness in the hall.** Direct3D 12: yes. Within 3 of the path tracer on both walls, the ceiling and the arches (50/34/30/57 against 53/37/31/60).
   Vulkan: a little too dark, by 4 to 11 (42/32/27/52); the left wall is the furthest off. The floor is too dark on both, 7 and 9 against 14.
   It is much nearer than Godot's best settings, whose ceiling on Direct3D 12 is 57 and whose floor is 2 (Direct3D 12) or 25 (Vulkan).
   So the new light doesn't show the ceiling leak of Direct3D 12.
2. **Crawl, flicker, trails.** None on the four sheets. In the hall, the far wall warms slightly and evenly over the first pictures. I saw stills only: no moving character and no face in shade.
3. **Errors.** None, nothing under Trouble.

## Price at 1920x1080, GPU ms

| | Vulkan | Direct3D 12 |
| --- | --- | --- |
| Instead of Godot's best (`hall-4` minus `-2`) | +4.05 | +2.63 |
| If SSAO and SSIL were never used (`hall-4` minus `-3`) | +6.02 | +4.58 |
| One ray per four pixels (`hall-5` minus `-2`) | -0.29 | -0.65 |
| Four rays per pixel (`hall-6` minus `-2`) | +14.41 | +8.21 |
| At 1440p (`hall-8` minus `-7`) | +6.18 | +3.47 |
| Yard (`yard-3` minus `-2`) | +3.01 | +1.97 |
| Harbor, only the new light (`harbor-2` minus `-1`) | +4.11 | +3.24 |
| All five in the harbor, whole frame | 9.42 | 9.09 |

- **One ray per four pixels is the one to offer first:** cheaper than Godot's best settings on both drivers. Its brightness is the same as with one ray per pixel, within 1.
- The pass itself is slower on Vulkan than on Direct3D 12 (6.14 against 4.68 ms in the hall, 16.67 against 10.39 with four rays). Worth a look at what the Vulkan shader does differently.
- Memory: about 126 MB more than Godot's best settings with one ray per pixel, 23 MB less with one per four pixels.
