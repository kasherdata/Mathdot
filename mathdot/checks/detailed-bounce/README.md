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

Take 1, one ray per four pixels: on a graphics card it looked the same as 2 (one per pixel) and 3 (four per pixel) and cost much less. Set the environment's `sdfgi_bounce_feedback` to 1.0. Restart after a change.

## Brightness against a path tracer

Hall of the look test, 1.00 is the path tracer's brightness (Cycles). SSAO, SSIL and SSR off, bounce feedback 1.0, 320x180, 50 frames.

| Place | SDFGI with both Mathdot switches | First version | Now |
| --- | --- | --- | --- |
| Left wall | 0.75 | 0.84 | 1.04 |
| Curtain | 0.79 | 0.76 | 1.00 |
| Far wall | 2.76 (green and blue stain) | 0.76 | 0.84 |
| Ceiling | 0.89 | 0.87 | 1.02 |
| Wall with the arches | 0.49 (red stain) | 1.11 | 1.21 |
| Floor | 0.70 | 0.61 | 1.05 |
| Carpet | 0.59 | 0.56 | 0.88 |
| Chair | 0.60 | 0.66 | 0.92 |

The first two columns are from an earlier run with 24 frames. SDFGI's occlusion makes no difference to the last column.

**Lamps only, at night** (three lamps in the same hall): the share of the bounced light that arrives, compared with the path tracer. Plain SDFGI 69 % on the left wall and 73 % on the floor, first version 73 and 62 %, now 107 and 101 %.

**Whole pictures**, average difference per color from the path tracer, 0 to 255, final settings, 640x360:

| Picture | Plain Godot | Godot's best settings | First version | Now |
| --- | --- | --- | --- | --- |
| Hall | 62.8 | 10.8 | 7.2 | 4.9 |
| Yard | 10.4 | 7.0 | 5.3 | 5.0 |
| Metal | 55.2 | 9.8 | 6.3 | 5.7 |
| Sofa | 69.8 | 8.5 | 5.0 | 3.2 |
| Plants | 15.9 | 9.4 | 7.9 | 8.1 |

## Third version: both drivers, and places at an angle

The hall and the face without furniture, as the card rendered them, against a path tracer's picture of exactly that. Red light, 1.00 is right. The card's pictures were turned back to linear light.

| Place | Second version, card, Vulkan | Second version, card, Direct3D 12 | Third version, cloud | Third, all turned by 45° | Second, turned by 45° |
| --- | --- | --- | --- | --- | --- |
| Left wall | 0.81 | 1.08 | 1.04 | 0.78 | 0.56 |
| Far wall | 0.75 | 0.92 | 1.08 | 0.69 | 0.45 |
| Ceiling | 1.15 | 1.25 | 1.12 | 0.97 | 0.81 |
| Wall with the arches | 1.08 | 1.26 | 1.14 | 0.95 | 0.85 |
| Floor | 0.63 | 1.04 | 1.06 | 0.82 | 0.53 |
| Face in the shade | 0.41 | 1.04 | 0.77 | 0.56 | 0.19 |
| Shirt in the shade | 0.43 | 1.06 | 0.87 | 0.66 | 0.26 |

(The columns for the cloud are from 320x180 pictures after 150 frames. The columns for 45° start the rays of the voxels in a slightly different way, which changes them by 0.03 at most.)

Average difference from the path tracer's picture, 0 to 255, 480x270, Godot's best settings and the third version: face 14.9 and 6.0, hall 11.9 and 5.3, hall turned by 45° 12.9 and 6.4.

**The cheaper filter** (45 samples in place of 100): a still picture flickers by 0.31 of 255 with both, and the pictures differ by 0.5 to 0.8.

**Off is off:** against the second version with setting 0, no pixel differs without SDFGI. With it, the difference is 0.005 of 255, the same as between two runs of one engine.

## Light that leaks into a closed room

A white room without any opening stands in the sun, so everything inside should be black. Average brightness inside, 1 is white:

| Turned by, walls | Plain SDFGI (4.8) | First version | Second | Third |
| --- | --- | --- | --- | --- |
| 0°, 10 cm | 0.247 | 0.041 | 0.007 | 0.009 |
| 0°, 4 cm | 0.301 | 0.075 | 0.014 | 0.016 |
| 27°, 10 cm | 0.315 | 0.065 | 0.018 | 0.036 |
| 27°, 4 cm | 0.647 | 0.182 | 0.103 | 0.134 |
| 45°, 10 cm | 0.358 | 0.083 | 0.031 | 0.056 |
| 45°, 4 cm | 0.381 | 0.100 | 0.038 | 0.066 |

The third version leaks more than the second at an angle, because walls at an angle now pass on all of the light they get. SDFGI's occlusion was off for this, because the software driver can't do it. With it, SDFGI may leak less.

## Things that move

A simple figure runs at 4 m/s through the hall, one ray per four pixels, TAA off: no trails, no visible noise. In a picture from above with the camera gliding at 6 m/s, the average difference from a camera that stands still is 0.8 of 255. The face of the figure in the shade has 0.90 of the path tracer's light, its neck 0.99, its shirt 1.04. A still picture flickers by 0.65 of 255 on average (first version 0.74).

## Off is off

Second version, setting 0, against the build of 80acbce3: with SDFGI off no pixel differs. With SDFGI on, old and new pictures differ by 0.06 to 0.09 of 255 on average, two pictures of the old build by 0.08, two of the new build by 0.08. (Before the merge of the applied research, which has its own switches.)

## Two traps in the software driver

Pictures made here with Mesa's lavapipe were wrong twice, in ways that a graphics card should not be. Both hit SDFGI:

1. **Sunlit walls are black in the voxels.** The driver rounds filtered 8 bit textures to 8 bits again. SDFGI's sun rays start where the distance is a little above one cell, that becomes exactly one, and each wall shades itself. Setting `GALLIVM_PERF=no_aos_sampling` cures it, at about half the speed.
2. **No second bounce with `sdfgi_use_occlusion`.** The driver lacks the texture format with 4 bits per channel (found by the reflections lane). Keep occlusion off there.

Confirmed on a Radeon RX 9060 XT on 2026-12-30: the sunlit walls are not black there.

## To measure on the PC

Any game or scene with SDFGI on, at its real resolution, Vulkan and Direct3D 12.

1. Debugger, Visual Profiler, GPU. Note the frame time with `mathdot_detailed_bounce` at 0, 1, 2 and 3. In the list, the new work is inside the GI part ("Detailed Bounced Light" in a capture).
2. With 0, leave SSAO and SSIL on; with 1 to 3, turn them off. The honest price is the difference of the whole frame.
3. Look at a face in shade, a dark room with one window, and a moving character. Is anything crawling, smearing or too dark?

A script does most of this: `python mathdot/checks/together/run.py --engine ... --set light3`.
