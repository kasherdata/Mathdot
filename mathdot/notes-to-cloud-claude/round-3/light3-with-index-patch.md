# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2026-12-30. GPU time in milliseconds, middle value of 300 frames.

| Row | d3d12 GPU ms | over first row | slowest 5 % | CPU ms | whole frame ms | memory MB | vulkan GPU ms | over first row | slowest 5 % | CPU ms | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light3-face-2-new | 3.98 |  | 4.30 | 44.98 | 4.31 | 852 | 4.07 |  | 4.13 | 37.40 | 4.44 | 713 |  |
| light3-hall-2-new | 4.18 |  | 4.42 | 30.11 | 4.61 | 849 | 4.24 |  | 4.57 | 28.89 | 4.79 | 712 |  |
| light3-hall-turned-2-new | 4.21 |  | 4.54 | 38.13 | 4.70 | 849 | 4.38 |  | 4.54 | 20.40 | 4.86 | 712 |  |
| light3-night-2-new | 3.57 |  | 3.69 | 43.73 | 3.90 | 860 | 3.77 |  | 3.86 | 29.28 | 4.17 | 720 |  |
| light3-above-2-new | 4.40 |  | 4.72 | 31.11 | 4.95 | 852 | 4.09 |  | 5.98 | 22.63 | 5.16 | 713 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | d3d12 Mathdot Lamp Shadows | vulkan Mathdot Lamp Shadows | d3d12 Motion Blur | vulkan Motion Blur | d3d12 Mathdot Detailed Bounced Light | vulkan Mathdot Detailed Bounced Light | d3d12 Process SSAO | vulkan Process SSAO | d3d12 Process SSIL | vulkan Process SSIL | d3d12 Trace Reflections | vulkan Trace Reflections | d3d12 Process SSR | vulkan Process SSR | d3d12 Mathdot Final Picture | vulkan Mathdot Final Picture | d3d12 Glow | vulkan Glow | d3d12 Auto exposure | vulkan Auto exposure | d3d12 Tonemap | vulkan Tonemap | d3d12 Setup Sky | vulkan Setup Sky | d3d12 Atmosphere | vulkan Atmosphere | d3d12 Render Sky | vulkan Render Sky | d3d12 Render Opaque Pass | vulkan Render Opaque Pass | d3d12 Render 3D Transparent Pass | vulkan Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light3-face-2-new |  |  |  |  | 1.20 | 1.62 |  |  |  |  |  |  | 0.39 | 0.35 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 0.98 | 0.89 | 0.00 | 0.00 |
| light3-hall-2-new |  |  |  |  | 1.24 | 1.66 |  |  |  |  |  |  | 0.61 | 0.54 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.04 | 0.92 | 0.83 | 0.00 | 0.00 |
| light3-hall-turned-2-new |  |  |  |  | 1.22 | 1.75 |  |  |  |  |  |  | 0.61 | 0.54 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 0.92 | 0.82 | 0.00 | 0.00 |
| light3-night-2-new |  |  |  |  | 1.09 | 1.56 |  |  |  |  |  |  | 0.61 | 0.53 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 0.56 | 0.54 | 0.00 | 0.00 |
| light3-above-2-new |  |  |  |  | 1.14 | 1.36 |  |  |  |  |  |  | 0.71 | 0.62 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 0.94 | 0.86 | 0.00 | 0.00 |

## Brightness in the hall

Average from 0 to 255 at five places that get no sun. Far off in any one place is worse than a little off in all.

| Picture | Left wall | Far wall | Ceiling | Wall with arches | Floor |
| --- | --- | --- | --- | --- | --- |
| d3d12/light3-hall-2-new | 59 | 40 | 37 | 72 | 17 |
| vulkan/light3-hall-2-new | 59 | 40 | 37 | 72 | 17 |
| d3d12/light3-hall-turned-2-new | 51 | 31 | 34 | 71 | 12 |
| vulkan/light3-hall-turned-2-new | 51 | 31 | 34 | 71 | 14 |
| cloud, plain Godot | 145 | 145 | 83 | 145 | 96 |
| cloud, Godot's best | 57 | 65 | 36 | 72 | 22 |
| cloud, new light, first version | 49 | 31 | 28 | 60 | 8 |
| path tracer with furniture | 53 | 37 | 31 | 60 | 14 |
| path tracer without, as in these rows | 57 | 41 | 32 | 61 | 15 |

## Against a path tracer

Average difference per color, 0 to 255, from a perfect render of the same room (`truth`).

- d3d12/light3-face-2-new: 5.7
- vulkan/light3-face-2-new: 5.72
- d3d12/light3-hall-2-new: 7.16
- vulkan/light3-hall-2-new: 7.06
- d3d12/light3-hall-turned-2-new: 7.54
- vulkan/light3-hall-turned-2-new: 7.23

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- light3-hall-turned-2-new: 0.55
- light3-hall-2-new: 0.48
- light3-face-2-new: 0.41
- light3-night-2-new: 0.28
- light3-above-2-new: 0.19
