# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2026-12-30. GPU time in milliseconds, middle value of 300 frames.

| Row | vulkan GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | d3d12 GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light2-hall-1-godot-best | 4.17 | +0.00 | 4.38 | 6.12 | 683 | 4.55 | +0.00 | 4.81 | 6.33 | 820 |  |
| light2-hall-2-new-quarter-rays | 4.68 | +0.52 | 4.79 | 6.27 | 708 | 4.62 | +0.07 | 4.84 | 7.59 | 845 |  |
| light2-hall-3-new-full-rays | 9.26 | +5.10 | 9.43 | 14.40 | 857 | 7.99 | +3.44 | 8.35 | 12.88 | 993 |  |
| light2-night-1-godot-best | 3.73 | +0.00 | 3.87 | 5.45 | 691 | 3.95 | +0.00 | 4.09 | 5.70 | 831 |  |
| light2-night-2-new-quarter-rays | 4.19 | +0.46 | 4.29 | 5.67 | 716 | 3.99 | +0.04 | 4.17 | 5.62 | 856 |  |
| light2-face-1-godot-best | 4.05 | +0.00 | 4.19 | 6.32 | 685 | 4.41 | +0.00 | 4.53 | 6.21 | 823 |  |
| light2-face-2-new-quarter-rays | 4.58 | +0.53 | 4.73 | 8.02 | 709 | 4.51 | +0.11 | 4.73 | 7.75 | 848 |  |
| light2-above-1-godot-best | 4.27 | +0.00 | 4.39 | 6.62 | 685 | 4.77 | +0.00 | 5.04 | 7.97 | 823 |  |
| light2-above-2-new-quarter-rays | 4.47 | +0.20 | 4.68 | 8.11 | 709 | 4.80 | +0.04 | 4.93 | 6.57 | 848 |  |
| light2-harbor-1-all-off | 2.35 | +0.00 | 2.46 | 2.61 | 755 | 2.85 | +0.00 | 2.96 | 3.08 | 932 |  |
| light2-harbor-2-all-five-quarter-rays | 5.80 | +3.44 | 5.97 | 12.17 | 1089 | 6.03 | +3.18 | 6.18 | 12.67 | 1265 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | vulkan Mathdot Detailed Bounced Light | d3d12 Mathdot Detailed Bounced Light | vulkan Process SSAO | d3d12 Process SSAO | vulkan Process SSIL | d3d12 Process SSIL | vulkan Trace Reflections | d3d12 Trace Reflections | vulkan Process SSR | d3d12 Process SSR | vulkan Mathdot Final Picture | d3d12 Mathdot Final Picture | vulkan Glow | d3d12 Glow | vulkan Auto exposure | d3d12 Auto exposure | vulkan Tonemap | d3d12 Tonemap | vulkan Setup Sky | d3d12 Setup Sky | vulkan Atmosphere | d3d12 Atmosphere | vulkan Render Sky | d3d12 Render Sky | vulkan Render Opaque Pass | d3d12 Render Opaque Pass | vulkan Render 3D Transparent Pass | d3d12 Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light2-hall-1-godot-best |  |  | 0.37 | 0.37 | 0.82 | 0.81 |  |  | 0.56 | 0.64 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.90 | 1.00 | 0.00 | 0.00 |
| light2-hall-2-new-quarter-rays | 1.88 | 1.48 |  |  |  |  |  |  | 0.55 | 0.63 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.85 | 0.95 | 0.00 | 0.00 |
| light2-hall-3-new-full-rays | 6.52 | 4.84 |  |  |  |  |  |  | 0.55 | 0.63 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.85 | 0.96 | 0.00 | 0.00 |
| light2-night-1-godot-best |  |  | 0.37 | 0.36 | 0.81 | 0.79 |  |  | 0.56 | 0.64 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.59 | 0.60 | 0.00 | 0.00 |
| light2-night-2-new-quarter-rays | 1.78 | 1.33 |  |  |  |  |  |  | 0.54 | 0.62 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.55 | 0.56 | 0.00 | 0.00 |
| light2-face-1-godot-best |  |  | 0.37 | 0.37 | 0.77 | 0.77 |  |  | 0.37 | 0.40 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 0.96 | 1.06 | 0.00 | 0.00 |
| light2-face-2-new-quarter-rays | 1.85 | 1.46 |  |  |  |  |  |  | 0.36 | 0.39 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 0.91 | 1.01 | 0.00 | 0.00 |
| light2-above-1-godot-best |  |  | 0.37 | 0.37 | 0.84 | 0.85 |  |  | 0.61 | 0.72 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 0.90 | 1.01 | 0.00 | 0.00 |
| light2-above-2-new-quarter-rays | 1.59 | 1.41 |  |  |  |  |  |  | 0.61 | 0.71 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 0.86 | 0.96 | 0.00 | 0.00 |
| light2-harbor-1-all-off |  |  | 0.08 | 0.09 |  |  |  |  | 0.22 | 0.23 |  |  | 0.12 | 0.16 |  |  | 0.10 | 0.09 | 0.00 | 0.00 |  |  | 0.02 | 0.02 | 0.62 | 0.70 | 0.10 | 0.11 |
| light2-harbor-2-all-five-quarter-rays | 1.47 | 1.30 |  |  |  |  | 1.13 | 1.12 | 0.03 | 0.03 | 0.48 | 0.47 |  |  |  |  | 0.03 | 0.03 | 0.44 | 0.49 |  |  | 0.03 | 0.02 | 0.65 | 0.70 | 0.41 | 0.42 |

## Brightness in the hall

Average from 0 to 255 at five places that get no sun. Far off in any one place is worse than a little off in all.

| Picture | Left wall | Far wall | Ceiling | Wall with arches | Floor |
| --- | --- | --- | --- | --- | --- |
| d3d12/light2-hall-1-godot-best | 48 | 28 | 34 | 68 | 13 |
| vulkan/light2-hall-1-godot-best | 60 | 29 | 35 | 71 | 25 |
| d3d12/light2-hall-2-new-quarter-rays | 59 | 37 | 36 | 74 | 16 |
| vulkan/light2-hall-2-new-quarter-rays | 50 | 33 | 34 | 68 | 10 |
| d3d12/light2-hall-3-new-full-rays | 59 | 38 | 36 | 74 | 16 |
| vulkan/light2-hall-3-new-full-rays | 50 | 33 | 34 | 68 | 10 |
| cloud, plain Godot | 145 | 145 | 83 | 145 | 96 |
| cloud, Godot's best | 57 | 65 | 36 | 72 | 22 |
| cloud, new light, first version | 49 | 31 | 28 | 60 | 8 |
| path tracer, how it should be | 53 | 37 | 31 | 60 | 14 |

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- light2-face-2-new-quarter-rays: 9.58
- light2-hall-1-godot-best: 5.17
- light2-hall-2-new-quarter-rays: 3.93
- light2-hall-3-new-full-rays: 3.92
- light2-face-1-godot-best: 3.36
- light2-harbor-2-all-five-quarter-rays: 1.91
- light2-night-2-new-quarter-rays: 1.63
- light2-harbor-1-all-off: 1.58
- light2-above-2-new-quarter-rays: 1.14
- light2-night-1-godot-best: 0.78
- light2-above-1-godot-best: 0.42

## Moving camera

Twelve pictures per sheet, every eighth frame:

- vulkan/moving-light2-walk-day.jpg
- vulkan/moving-light2-walk-night.jpg
- d3d12/moving-light2-walk-day.jpg
- d3d12/moving-light2-walk-night.jpg
