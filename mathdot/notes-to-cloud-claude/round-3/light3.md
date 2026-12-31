# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2026-12-30. GPU time in milliseconds, middle value of 300 frames.

| Row | d3d12 GPU ms | over first row | slowest 5 % | CPU ms | whole frame ms | memory MB | vulkan GPU ms | over first row | slowest 5 % | CPU ms | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light3-face-1-godot-best | 4.44 | +0.00 | 4.68 | 30.75 | 4.89 | 827 | 4.11 | +0.00 | 4.37 | 47.64 | 4.61 | 689 |  |
| light3-face-2-new | 3.96 | -0.48 | 4.11 | 30.39 | 4.29 | 852 | 4.14 | +0.03 | 4.51 | 16.63 | 4.82 | 713 |  |
| light3-hall-1-godot-best | 4.59 | +0.00 | 4.73 | 28.60 | 5.03 | 824 | 4.24 | +0.00 | 4.49 | 33.11 | 4.73 | 687 |  |
| light3-hall-2-new | 4.18 | -0.41 | 4.36 | 32.18 | 4.63 | 849 | 4.25 | +0.01 | 4.34 | 27.38 | 4.76 | 712 |  |
| light3-hall-turned-1-godot-best | 4.61 | +0.00 | 4.77 | 34.79 | 5.08 | 824 | 4.26 | +0.00 | 4.33 | 30.26 | 4.70 | 687 |  |
| light3-hall-turned-2-new | 4.20 | -0.41 | 4.34 | 20.76 | 4.62 | 849 | 4.37 | +0.10 | 4.46 | 10.29 | 4.80 | 712 |  |
| light3-night-1-godot-best | 4.03 | +0.00 | 4.32 | 40.66 | 4.43 | 835 | 3.80 | +0.00 | 4.09 | 22.61 | 4.19 | 695 |  |
| light3-night-2-new | 3.58 | -0.45 | 3.79 | 27.77 | 3.90 | 860 | 3.77 | -0.03 | 4.07 | 9.42 | 4.13 | 720 |  |
| light3-above-1-godot-best | 4.82 | +0.00 | 5.13 | 35.88 | 5.34 | 827 | 4.35 | +0.00 | 4.53 | 30.26 | 4.90 | 689 |  |
| light3-above-2-new | 4.36 | -0.47 | 4.66 | 24.54 | 4.81 | 852 | 4.06 | -0.29 | 4.41 | 33.32 | 4.46 | 713 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | d3d12 Mathdot Lamp Shadows | vulkan Mathdot Lamp Shadows | d3d12 Motion Blur | vulkan Motion Blur | d3d12 Mathdot Detailed Bounced Light | vulkan Mathdot Detailed Bounced Light | d3d12 Process SSAO | vulkan Process SSAO | d3d12 Process SSIL | vulkan Process SSIL | d3d12 Trace Reflections | vulkan Trace Reflections | d3d12 Process SSR | vulkan Process SSR | d3d12 Mathdot Final Picture | vulkan Mathdot Final Picture | d3d12 Glow | vulkan Glow | d3d12 Auto exposure | vulkan Auto exposure | d3d12 Tonemap | vulkan Tonemap | d3d12 Setup Sky | vulkan Setup Sky | d3d12 Atmosphere | vulkan Atmosphere | d3d12 Render Sky | vulkan Render Sky | d3d12 Render Opaque Pass | vulkan Render Opaque Pass | d3d12 Render 3D Transparent Pass | vulkan Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light3-face-1-godot-best |  |  |  |  |  |  | 0.37 | 0.37 | 0.77 | 0.79 |  |  | 0.41 | 0.37 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 1.06 | 0.96 | 0.00 | 0.00 |
| light3-face-2-new |  |  |  |  | 1.19 | 1.69 |  |  |  |  |  |  | 0.39 | 0.37 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.04 | 0.99 | 0.92 | 0.00 | 0.00 |
| light3-hall-1-godot-best |  |  |  |  |  |  | 0.37 | 0.38 | 0.81 | 0.83 |  |  | 0.64 | 0.57 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 0.99 | 0.90 | 0.00 | 0.00 |
| light3-hall-2-new |  |  |  |  | 1.23 | 1.64 |  |  |  |  |  |  | 0.61 | 0.55 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.93 | 0.84 | 0.00 | 0.00 |
| light3-hall-turned-1-godot-best |  |  |  |  |  |  | 0.37 | 0.37 | 0.81 | 0.82 |  |  | 0.63 | 0.56 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.99 | 0.90 | 0.00 | 0.00 |
| light3-hall-turned-2-new |  |  |  |  | 1.22 | 1.72 |  |  |  |  |  |  | 0.61 | 0.55 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.92 | 0.83 | 0.00 | 0.00 |
| light3-night-1-godot-best |  |  |  |  |  |  | 0.37 | 0.37 | 0.80 | 0.82 |  |  | 0.64 | 0.57 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 0.60 | 0.60 | 0.00 | 0.00 |
| light3-night-2-new |  |  |  |  | 1.10 | 1.55 |  |  |  |  |  |  | 0.61 | 0.54 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 0.56 | 0.54 | 0.00 | 0.00 |
| light3-above-1-godot-best |  |  |  |  |  |  | 0.37 | 0.37 | 0.86 | 0.86 |  |  | 0.74 | 0.63 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 1.00 | 0.91 | 0.00 | 0.00 |
| light3-above-2-new |  |  |  |  | 1.14 | 1.33 |  |  |  |  |  |  | 0.70 | 0.59 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 0.94 | 0.83 | 0.00 | 0.00 |

## Brightness in the hall

Average from 0 to 255 at five places that get no sun. Far off in any one place is worse than a little off in all.

| Picture | Left wall | Far wall | Ceiling | Wall with arches | Floor |
| --- | --- | --- | --- | --- | --- |
| d3d12/light3-hall-1-godot-best | 48 | 28 | 34 | 69 | 14 |
| vulkan/light3-hall-1-godot-best | 61 | 29 | 35 | 71 | 25 |
| d3d12/light3-hall-2-new | 59 | 40 | 37 | 72 | 17 |
| vulkan/light3-hall-2-new | 49 | 35 | 35 | 66 | 11 |
| d3d12/light3-hall-turned-1-godot-best | 34 | 41 | 18 | 55 | 7 |
| vulkan/light3-hall-turned-1-godot-best | 36 | 41 | 19 | 55 | 11 |
| d3d12/light3-hall-turned-2-new | 51 | 31 | 34 | 71 | 12 |
| vulkan/light3-hall-turned-2-new | 41 | 25 | 32 | 67 | 8 |
| cloud, plain Godot | 145 | 145 | 83 | 145 | 96 |
| cloud, Godot's best | 57 | 65 | 36 | 72 | 22 |
| cloud, new light, first version | 49 | 31 | 28 | 60 | 8 |
| path tracer with furniture | 53 | 37 | 31 | 60 | 14 |
| path tracer without, as in these rows | 57 | 41 | 32 | 61 | 15 |

## Against a path tracer

Average difference per color, 0 to 255, from a perfect render of the same room (`truth`).

- d3d12/light3-face-1-godot-best: 12.86
- vulkan/light3-face-1-godot-best: 13.27
- d3d12/light3-face-2-new: 5.69
- vulkan/light3-face-2-new: 10.76
- d3d12/light3-hall-1-godot-best: 9.57
- vulkan/light3-hall-1-godot-best: 10.55
- d3d12/light3-hall-2-new: 7.17
- vulkan/light3-hall-2-new: 6.87
- d3d12/light3-hall-turned-1-godot-best: 15.3
- vulkan/light3-hall-turned-1-godot-best: 13.52
- d3d12/light3-hall-turned-2-new: 7.54
- vulkan/light3-hall-turned-2-new: 9.39

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- light3-face-2-new: 9.75
- light3-hall-1-godot-best: 5.07
- light3-hall-2-new: 3.99
- light3-hall-turned-2-new: 3.94
- light3-face-1-godot-best: 3.19
- light3-hall-turned-1-godot-best: 2.38
- light3-night-2-new: 1.55
- light3-above-2-new: 1.17
- light3-night-1-godot-best: 0.74
- light3-above-1-godot-best: 0.46
