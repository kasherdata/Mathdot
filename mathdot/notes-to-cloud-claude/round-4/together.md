# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2026-12-31. GPU time in milliseconds, middle value of 300 frames.

| Row | d3d12 GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | vulkan GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| above-1-all-off | 3.41 | +0.00 | 3.52 | 3.90 | 898 | 2.77 | +0.00 | 2.89 | 3.19 | 742 |  |
| above-2-reflections | 4.42 | +1.01 | 4.57 | 4.88 | 1018 | 3.95 | +1.19 | 4.22 | 4.51 | 863 |  |
| above-3-bounced-light | 4.27 | +0.86 | 4.33 | 4.63 | 991 | 3.83 | +1.06 | 3.97 | 4.34 | 836 |  |
| above-4-lamp-shadows | 3.76 | +0.35 | 3.85 | 4.11 | 951 | 3.06 | +0.30 | 3.25 | 3.48 | 792 |  |
| above-11-cloth | 3.40 | -0.02 | 3.69 | 3.88 | 899 | 2.77 | +0.00 | 3.09 | 3.28 | 743 |  |
| above-12-all-on | 7.93 | +4.52 | 8.33 | 8.83 | 1294 | 7.12 | +4.35 | 7.40 | 8.02 | 1136 |  |
| running-1-all-off | 3.34 | +0.00 | 5.23 | 3.94 | 898 | 2.75 | +0.00 | 3.88 | 3.33 | 742 |  |
| running-3-all-on | 7.72 | +4.39 | 9.75 | 9.32 | 1294 | 7.04 | +4.29 | 8.21 | 8.00 | 1136 |  |
| running-4-all-on-clean-edges | 7.93 | +4.60 | 9.90 | 9.16 | 1318 | 7.01 | +4.26 | 8.20 | 8.03 | 1160 |  |
| above-13-all-off-1440p | 5.27 | +0.00 | 5.41 | 5.64 | 1063 | 4.55 | +0.00 | 4.65 | 5.04 | 908 |  |
| above-14-all-on-1440p | 12.62 | +7.35 | 13.35 | 13.81 | 1648 | 11.57 | +7.03 | 11.79 | 12.66 | 1490 |  |
| lamps-20-1-no-shadows | 1.67 | +0.00 | 1.76 | 1.91 | 200 | 1.43 | +0.00 | 1.60 | 1.91 | 177 |  |
| lamps-20-2-new | 2.31 | +0.64 | 2.42 | 2.65 | 398 | 2.21 | +0.78 | 2.32 | 2.49 | 368 |  |
| lamps-20-5-new-only-full-maps | 2.00 | +0.33 | 2.18 | 2.38 | 381 | 1.85 | +0.42 | 2.01 | 2.32 | 344 |  |
| lamps-20-4-shadow-maps | 2.00 | +0.33 | 2.12 | 2.29 | 381 | 1.83 | +0.40 | 2.03 | 2.31 | 344 |  |
| cloth-1-six-figures-bones | 0.68 | +0.00 | 0.76 | 0.94 | 138 | 0.59 | +0.00 | 0.67 | 1.10 | 128 |  |
| cloth-2-six-figures-cloth | 1.12 | +0.44 | 1.24 | 2.51 | 148 | 0.93 | +0.34 | 1.09 | 2.81 | 135 |  |
| light3-face-1-godot-best | 4.45 | +0.00 | 4.53 | 4.78 | 823 | 4.12 | +0.00 | 4.21 | 4.58 | 685 |  |
| light3-face-2-new | 4.01 | -0.44 | 4.06 | 4.45 | 848 | 4.04 | -0.08 | 4.16 | 4.56 | 709 |  |
| light3-hall-1-godot-best | 4.59 | +0.00 | 4.80 | 5.02 | 820 | 4.23 | +0.00 | 4.32 | 4.69 | 683 |  |
| light3-hall-2-new | 4.16 | -0.43 | 4.26 | 4.55 | 845 | 4.26 | +0.03 | 4.41 | 4.77 | 708 |  |
| light3-hall-turned-1-godot-best | 4.62 | +0.00 | 4.80 | 5.16 | 820 | 4.32 | +0.00 | 4.54 | 4.93 | 683 |  |
| light3-hall-turned-2-new | 4.20 | -0.42 | 4.29 | 4.49 | 845 | 4.51 | +0.20 | 4.65 | 5.09 | 708 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | d3d12 Mathdot Lamp Shadows | vulkan Mathdot Lamp Shadows | d3d12 Motion Blur | vulkan Motion Blur | d3d12 Mathdot Detailed Bounced Light | vulkan Mathdot Detailed Bounced Light | d3d12 Process SSAO | vulkan Process SSAO | d3d12 Process SSIL | vulkan Process SSIL | d3d12 Trace Reflections | vulkan Trace Reflections | d3d12 Process SSR | vulkan Process SSR | d3d12 Mathdot Final Picture | vulkan Mathdot Final Picture | d3d12 Glow | vulkan Glow | d3d12 Auto exposure | vulkan Auto exposure | d3d12 Tonemap | vulkan Tonemap | d3d12 Setup Sky | vulkan Setup Sky | d3d12 Atmosphere | vulkan Atmosphere | d3d12 Render Sky | vulkan Render Sky | d3d12 Render Opaque Pass | vulkan Render Opaque Pass | d3d12 Render 3D Transparent Pass | vulkan Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| above-1-all-off |  |  |  |  |  |  | 0.10 | 0.09 |  |  |  |  | 0.34 | 0.30 |  |  | 0.17 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.01 | 0.98 | 0.79 | 0.14 | 0.13 |
| above-2-reflections |  |  |  |  |  |  | 0.10 | 0.10 |  |  | 1.34 | 1.39 | 0.03 | 0.03 |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.01 | 0.99 | 0.80 | 0.14 | 0.13 |
| above-3-bounced-light |  |  |  |  | 1.12 | 1.26 |  |  |  |  |  |  | 0.35 | 0.32 |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.01 | 0.95 | 0.77 | 0.14 | 0.13 |
| above-4-lamp-shadows |  |  |  |  |  |  | 0.10 | 0.10 |  |  |  |  | 0.34 | 0.30 |  |  | 0.16 | 0.11 |  |  | 0.09 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.01 | 1.02 | 0.84 | 0.14 | 0.13 |
| above-11-cloth |  |  |  |  |  |  | 0.10 | 0.09 |  |  |  |  | 0.34 | 0.30 |  |  | 0.20 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.01 | 0.97 | 0.79 | 0.14 | 0.13 |
| above-12-all-on |  |  | 0.42 | 0.38 | 1.15 | 1.31 |  |  |  |  | 1.37 | 1.41 | 0.07 | 0.05 | 0.48 | 0.50 |  |  |  |  | 0.04 | 0.03 | 0.21 | 0.20 |  |  | 0.00 | 0.01 | 1.59 | 1.14 | 0.24 | 0.24 |
| running-1-all-off |  |  |  |  |  |  | 0.10 | 0.09 |  |  |  |  | 0.32 | 0.28 |  |  | 0.16 | 0.11 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.01 | 0.93 | 0.74 | 0.19 | 0.20 |
| running-3-all-on |  |  | 0.58 | 0.53 | 1.14 | 1.30 |  |  |  |  | 1.27 | 1.31 | 0.06 | 0.04 | 0.48 | 0.50 |  |  |  |  | 0.04 | 0.03 | 0.22 | 0.20 |  |  | 0.00 | 0.01 | 1.40 | 1.03 | 0.34 | 0.33 |
| running-4-all-on-clean-edges |  |  | 0.58 | 0.53 | 1.12 | 1.27 |  |  |  |  | 1.29 | 1.29 | 0.07 | 0.05 | 0.48 | 0.51 |  |  |  |  | 0.04 | 0.03 | 0.23 | 0.20 |  |  | 0.00 | 0.01 | 1.42 | 1.03 | 0.33 | 0.35 |
| above-13-all-off-1440p |  |  |  |  |  |  | 0.18 | 0.17 |  |  |  |  | 0.56 | 0.51 |  |  | 0.28 | 0.20 |  |  | 0.16 | 0.17 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 1.54 | 1.29 | 0.22 | 0.21 |
| above-14-all-on-1440p |  |  | 0.88 | 0.73 | 2.02 | 2.38 |  |  |  |  | 2.39 | 2.46 | 0.11 | 0.09 | 0.68 | 0.72 |  |  |  |  | 0.08 | 0.08 | 0.22 | 0.21 |  |  | 0.01 | 0.01 | 2.59 | 1.86 | 0.34 | 0.34 |
| lamps-20-1-no-shadows |  |  |  |  |  |  | 0.11 | 0.09 |  |  |  |  |  |  |  |  | 0.16 | 0.12 |  |  | 0.09 | 0.10 |  |  |  |  |  |  | 0.64 | 0.60 | 0.00 | 0.00 |
| lamps-20-2-new | 0.56 | 0.61 |  |  |  |  | 0.10 | 0.09 |  |  |  |  |  |  |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 |  |  |  |  |  |  | 0.82 | 0.77 | 0.00 | 0.01 |
| lamps-20-5-new-only-full-maps |  |  |  |  |  |  | 0.10 | 0.09 |  |  |  |  |  |  |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 |  |  |  |  |  |  | 1.07 | 1.03 | 0.00 | 0.01 |
| lamps-20-4-shadow-maps |  |  |  |  |  |  | 0.10 | 0.09 |  |  |  |  |  |  |  |  | 0.16 | 0.12 |  |  | 0.09 | 0.10 |  |  |  |  |  |  | 1.05 | 1.02 | 0.00 | 0.01 |
| cloth-1-six-figures-bones |  |  |  |  |  |  | 0.10 | 0.10 |  |  |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 |  |  |  |  |  |  | 0.30 | 0.24 | 0.00 | 0.00 |
| cloth-2-six-figures-cloth |  |  |  |  |  |  | 0.15 | 0.15 |  |  |  |  |  |  |  |  |  |  |  |  | 0.06 | 0.07 |  |  |  |  |  |  | 0.53 | 0.38 | 0.00 | 0.01 |
| light3-face-1-godot-best |  |  |  |  |  |  | 0.37 | 0.37 | 0.77 | 0.79 |  |  | 0.40 | 0.37 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 1.05 | 0.96 | 0.00 | 0.00 |
| light3-face-2-new |  |  |  |  | 1.17 | 1.56 |  |  |  |  |  |  | 0.40 | 0.36 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 1.02 | 0.91 | 0.00 | 0.00 |
| light3-hall-1-godot-best |  |  |  |  |  |  | 0.37 | 0.37 | 0.81 | 0.82 |  |  | 0.63 | 0.56 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.99 | 0.90 | 0.00 | 0.00 |
| light3-hall-2-new |  |  |  |  | 1.19 | 1.64 |  |  |  |  |  |  | 0.61 | 0.55 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.92 | 0.84 | 0.00 | 0.00 |
| light3-hall-turned-1-godot-best |  |  |  |  |  |  | 0.37 | 0.38 | 0.81 | 0.83 |  |  | 0.64 | 0.56 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.04 | 0.99 | 0.89 | 0.00 | 0.00 |
| light3-hall-turned-2-new |  |  |  |  | 1.21 | 1.79 |  |  |  |  |  |  | 0.61 | 0.56 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 0.92 | 0.83 | 0.00 | 0.00 |

## Brightness in the hall

Average from 0 to 255 at five places that get no sun. Far off in any one place is worse than a little off in all.

| Picture | Left wall | Far wall | Ceiling | Wall with arches | Floor |
| --- | --- | --- | --- | --- | --- |
| d3d12/light3-hall-1-godot-best | 60 | 29 | 35 | 70 | 25 |
| vulkan/light3-hall-1-godot-best | 60 | 29 | 35 | 71 | 25 |
| d3d12/light3-hall-2-new | 54 | 36 | 30 | 59 | 16 |
| vulkan/light3-hall-2-new | 55 | 36 | 32 | 62 | 16 |
| d3d12/light3-hall-turned-1-godot-best | 37 | 41 | 19 | 55 | 11 |
| vulkan/light3-hall-turned-1-godot-best | 36 | 41 | 19 | 55 | 11 |
| d3d12/light3-hall-turned-2-new | 54 | 38 | 30 | 58 | 15 |
| vulkan/light3-hall-turned-2-new | 56 | 38 | 32 | 61 | 15 |
| cloud, plain Godot | 145 | 145 | 83 | 145 | 96 |
| cloud, Godot's best | 57 | 65 | 36 | 72 | 22 |
| cloud, new light, first version | 49 | 31 | 28 | 60 | 8 |
| path tracer with furniture | 53 | 37 | 31 | 60 | 14 |
| path tracer without, as in these rows | 57 | 41 | 32 | 61 | 15 |

## Against a path tracer

Average difference per color, 0 to 255, from a perfect render of the same room (`truth`).

- d3d12/light3-face-1-godot-best: 13.39
- vulkan/light3-face-1-godot-best: 13.26
- d3d12/light3-face-2-new: 4.78
- vulkan/light3-face-2-new: 4.76
- d3d12/light3-hall-1-godot-best: 10.44
- vulkan/light3-hall-1-godot-best: 10.53
- d3d12/light3-hall-2-new: 4.93
- vulkan/light3-hall-2-new: 4.95
- d3d12/light3-hall-turned-1-godot-best: 13.45
- vulkan/light3-hall-turned-1-godot-best: 13.52
- d3d12/light3-hall-turned-2-new: 4.92
- vulkan/light3-hall-turned-2-new: 5.07

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- running-1-all-off: 39.87
- running-4-all-on-clean-edges: 29.0
- running-3-all-on: 22.22
- cloth-2-six-figures-cloth: 5.72
- above-14-all-on-1440p: 2.66
- above-12-all-on: 1.8
- light3-hall-turned-2-new: 1.05
- light3-hall-2-new: 0.88
- light3-face-2-new: 0.45
- light3-face-1-godot-best: 0.33
- above-11-cloth: 0.32
- above-13-all-off-1440p: 0.32
- above-2-reflections: 0.29
- above-4-lamp-shadows: 0.25
- above-3-bounced-light: 0.23
- above-1-all-off: 0.21
- light3-hall-1-godot-best: 0.2
- light3-hall-turned-1-godot-best: 0.16
- lamps-20-2-new: 0.11
- lamps-20-5-new-only-full-maps: 0.11
- lamps-20-1-no-shadows: 0.09
- lamps-20-4-shadow-maps: 0.08
- cloth-1-six-figures-bones: 0.02

## Moving camera

Twelve pictures per sheet, every eighth frame:

- d3d12/moving-running-all-on.jpg
- vulkan/moving-running-all-on.jpg
