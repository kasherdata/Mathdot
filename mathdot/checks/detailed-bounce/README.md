# Check: detailed bounced light

How it works and the sources: [research/detailed-bounce](../../research/detailed-bounce/README.md). The scenes and scripts are in `checks/look-test`, branch `review/claude-cloud-scenes`.

## Turn it on

Project settings, with SDFGI on in the environment and SSAO and SSIL off:

```ini
[rendering]
global_illumination/gi/mathdot_detailed_bounce=2
global_illumination/sdfgi/mathdot_correct_directions=true
global_illumination/sdfgi/mathdot_correct_sky_energy=true
```

1 is one ray per four pixels, 2 one ray per pixel, 3 four rays per pixel. Restart after a change.

## Brightness against a path tracer

Hall of the look test, 1.00 is the path tracer's brightness (Cycles). Reflections, SSAO and SSIL off, bounce feedback 1.0, occlusion off (see below). 320x180, 24 frames.

| Place | SDFGI with both Mathdot switches | Detailed |
| --- | --- | --- |
| Left wall | 0.75 | 0.84 |
| Curtain | 0.79 | 0.76 |
| Far wall | 2.76 (green and blue stain) | 0.76 |
| Ceiling | 0.89 | 0.87 |
| Wall with the arches | 0.49 (red stain) | 1.11 |
| Floor | 0.70 | 0.61 |
| Carpet | 0.59 | 0.56 |
| Chair | 0.60 | 0.66 |

So the average isn't the gain. The gain is that no place is far off, and that the light has shapes. Part of what floor, carpet and curtain lack is their gloss, which was off for this table: without gloss the path tracer itself keeps 73, 60 and 73 % there.

## Off is off

With the setting at 0, a picture differs from the build of 80acbce3 without this change by as much as two pictures of that old build differ from each other (at most 12 of 255 steps, in about 15000 of 57600 pixels, from noise that depends on time).

## Two traps in the software driver

Pictures made here with Mesa's lavapipe were wrong twice, in ways that a graphics card should not be. Both hit SDFGI:

1. **Sunlit walls are black in the voxels.** The driver rounds filtered 8 bit textures to 8 bits again. SDFGI's sun rays start where the distance is a little above one cell, that becomes exactly one, and each wall shades itself. Setting `GALLIVM_PERF=no_aos_sampling` cures it, at about half the speed.
2. **No second bounce with `sdfgi_use_occlusion`.** The driver lacks the texture format with 4 bits per channel (found by the reflections lane). Keep occlusion off there.

Please confirm on a real card, once: debug view "SDFGI Cascades", sunlit walls must not be black, with occlusion on and off.

## To measure on the PC

Any game or scene with SDFGI on, at its real resolution, Vulkan and Direct3D 12.

1. Debugger, Visual Profiler, GPU. Note the frame time with `mathdot_detailed_bounce` at 0, 1, 2 and 3. In the list, the new work is inside the GI part ("Detailed Bounced Light" in a capture).
2. With 0, leave SSAO and SSIL on; with 1 to 3, turn them off. The honest price is the difference of the whole frame.
3. Look at a face in shade, a dark room with one window, and a moving character. Is anything crawling, smearing or too dark?
