# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2026-12-30. GPU time in milliseconds, middle value of 300 frames.

| Row | vulkan GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | d3d12 GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light-hall-1-plain-godot | 0.62 | +0.00 | 0.69 | 0.87 | 159 | 0.73 | +0.00 | 0.81 | 0.93 | 166 |  |
| light-hall-2-godot-best | 4.81 | +4.19 | 5.04 | 5.34 | 683 | 5.21 | +4.48 | 5.39 | 5.67 | 820 |  |
| light-hall-3-godot-best-no-ssao-ssil | 2.84 | +2.22 | 3.02 | 3.26 | 601 | 3.25 | +2.52 | 3.43 | 3.60 | 738 |  |
| light-hall-4-new | 8.86 | +8.24 | 9.16 | 9.52 | 809 | 7.83 | +7.10 | 8.10 | 8.44 | 945 |  |
| light-hall-5-new-quarter-rays | 4.52 | +3.90 | 4.70 | 5.02 | 660 | 4.56 | +3.83 | 4.80 | 5.07 | 797 |  |
| light-hall-6-new-four-rays | 19.22 | +18.60 | 19.98 | 20.29 | 809 | 13.41 | +12.68 | 13.95 | 14.24 | 945 |  |
| light-hall-7-godot-best-1440p | 9.33 | +0.00 | 9.68 | 10.09 | 892 | 10.03 | +0.00 | 10.35 | 10.57 | 1028 |  |
| light-hall-8-new-1440p | 15.52 | +6.18 | 15.92 | 16.46 | 1131 | 13.49 | +3.47 | 13.89 | 14.38 | 1268 |  |
| light-yard-1-plain-godot | 0.53 | +0.00 | 0.87 | 0.90 | 159 | 0.64 | +0.00 | 0.81 | 0.90 | 166 |  |
| light-yard-2-godot-best | 4.31 | +3.77 | 4.50 | 4.86 | 683 | 4.68 | +4.05 | 4.91 | 5.17 | 820 |  |
| light-yard-3-new | 7.31 | +6.78 | 7.56 | 7.85 | 809 | 6.65 | +6.01 | 6.84 | 7.15 | 945 |  |
| light-harbor-1-all-off | 2.35 | +0.00 | 2.59 | 2.85 | 755 | 2.87 | +0.00 | 3.11 | 3.27 | 932 |  |
| light-harbor-2-new | 6.46 | +4.11 | 6.62 | 7.03 | 949 | 6.11 | +3.24 | 6.35 | 6.65 | 1126 |  |
| light-harbor-3-other-four | 4.62 | +2.27 | 4.85 | 5.36 | 971 | 5.13 | +2.26 | 5.39 | 5.98 | 1147 |  |
| light-harbor-4-all-five | 8.77 | +6.42 | 9.07 | 9.42 | 1165 | 8.39 | +5.53 | 8.76 | 9.09 | 1342 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | vulkan Mathdot Detailed Bounced Light | d3d12 Mathdot Detailed Bounced Light | vulkan Process SSAO | d3d12 Process SSAO | vulkan Process SSIL | d3d12 Process SSIL | vulkan Trace Reflections | d3d12 Trace Reflections | vulkan Process SSR | d3d12 Process SSR | vulkan Mathdot Final Picture | d3d12 Mathdot Final Picture | vulkan Glow | d3d12 Glow | vulkan Auto exposure | d3d12 Auto exposure | vulkan Tonemap | d3d12 Tonemap | vulkan Setup Sky | d3d12 Setup Sky | vulkan Atmosphere | d3d12 Atmosphere | vulkan Render Sky | d3d12 Render Sky | vulkan Render Opaque Pass | d3d12 Render Opaque Pass | vulkan Render 3D Transparent Pass | d3d12 Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light-hall-1-plain-godot |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0.05 | 0.06 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.39 | 0.46 | 0.00 | 0.00 |
| light-hall-2-godot-best |  |  | 0.38 | 0.37 | 1.41 | 1.45 |  |  | 0.57 | 0.64 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.90 | 0.97 | 0.00 | 0.00 |
| light-hall-3-godot-best-no-ssao-ssil |  |  |  |  |  |  |  |  | 0.55 | 0.61 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.83 | 0.91 | 0.00 | 0.00 |
| light-hall-4-new | 6.14 | 4.68 |  |  |  |  |  |  | 0.54 | 0.64 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.82 | 0.94 | 0.00 | 0.00 |
| light-hall-5-new-quarter-rays | 1.73 | 1.39 |  |  |  |  |  |  | 0.55 | 0.64 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.83 | 0.92 | 0.00 | 0.00 |
| light-hall-6-new-four-rays | 16.67 | 10.39 |  |  |  |  |  |  | 0.52 | 0.61 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.80 | 0.91 | 0.00 | 0.00 |
| light-hall-7-godot-best-1440p |  |  | 0.65 | 0.65 | 3.86 | 4.06 |  |  | 0.96 | 1.07 |  |  |  |  |  |  | 0.07 | 0.06 | 0.00 | 0.00 |  |  | 0.03 | 0.01 | 1.50 | 1.61 | 0.00 | 0.00 |
| light-hall-8-new-1440p | 11.06 | 8.37 |  |  |  |  |  |  | 0.93 | 1.08 |  |  |  |  |  |  | 0.06 | 0.07 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 1.41 | 1.59 | 0.00 | 0.00 |
| light-yard-1-plain-godot |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0.05 | 0.06 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.34 | 0.39 | 0.00 | 0.00 |
| light-yard-2-godot-best |  |  | 0.38 | 0.37 | 1.26 | 1.28 |  |  | 0.52 | 0.59 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.03 | 0.01 | 0.72 | 0.79 | 0.00 | 0.00 |
| light-yard-3-new | 4.91 | 3.78 |  |  |  |  |  |  | 0.49 | 0.57 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.66 | 0.76 | 0.00 | 0.00 |
| light-harbor-1-all-off |  |  | 0.08 | 0.09 |  |  |  |  | 0.22 | 0.24 |  |  | 0.12 | 0.17 |  |  | 0.10 | 0.09 | 0.00 | 0.00 |  |  | 0.03 | 0.02 | 0.62 | 0.70 | 0.10 | 0.10 |
| light-harbor-2-new | 4.43 | 3.67 |  |  |  |  |  |  | 0.21 | 0.24 |  |  | 0.11 | 0.16 |  |  | 0.10 | 0.09 | 0.00 | 0.00 |  |  | 0.02 | 0.02 | 0.59 | 0.67 | 0.09 | 0.10 |
| light-harbor-3-other-four |  |  | 0.08 | 0.09 |  |  | 1.15 | 1.14 | 0.03 | 0.03 | 0.48 | 0.47 |  |  |  |  | 0.03 | 0.03 | 0.42 | 0.48 |  |  | 0.04 | 0.02 | 0.62 | 0.72 | 0.41 | 0.42 |
| light-harbor-4-all-five | 4.50 | 3.71 |  |  |  |  | 1.11 | 1.11 | 0.03 | 0.04 | 0.48 | 0.46 |  |  |  |  | 0.03 | 0.03 | 0.42 | 0.47 |  |  | 0.03 | 0.02 | 0.60 | 0.67 | 0.40 | 0.42 |

## Brightness in the hall

Average from 0 to 255 at five places that get no sun. Far off in any one place is worse than a little off in all.

| Picture | Left wall | Far wall | Ceiling | Wall with arches | Floor |
| --- | --- | --- | --- | --- | --- |
| d3d12/light-hall-1-plain-godot | 145 | 144 | 82 | 145 | 96 |
| vulkan/light-hall-1-plain-godot | 145 | 144 | 82 | 145 | 96 |
| d3d12/light-hall-2-godot-best | 45 | 31 | 57 | 62 | 2 |
| vulkan/light-hall-2-godot-best | 60 | 29 | 35 | 70 | 25 |
| d3d12/light-hall-3-godot-best-no-ssao-ssil | 48 | 35 | 65 | 44 | 3 |
| vulkan/light-hall-3-godot-best-no-ssao-ssil | 63 | 31 | 40 | 58 | 26 |
| d3d12/light-hall-4-new | 50 | 34 | 30 | 57 | 7 |
| vulkan/light-hall-4-new | 42 | 32 | 27 | 52 | 9 |
| d3d12/light-hall-5-new-quarter-rays | 50 | 34 | 30 | 57 | 7 |
| vulkan/light-hall-5-new-quarter-rays | 42 | 31 | 27 | 52 | 9 |
| d3d12/light-hall-6-new-four-rays | 50 | 34 | 30 | 57 | 7 |
| vulkan/light-hall-6-new-four-rays | 42 | 32 | 28 | 52 | 9 |
| d3d12/light-hall-7-godot-best-1440p | 45 | 31 | 57 | 60 | 2 |
| vulkan/light-hall-7-godot-best-1440p | 60 | 28 | 35 | 69 | 25 |
| d3d12/light-hall-8-new-1440p | 50 | 34 | 30 | 57 | 7 |
| vulkan/light-hall-8-new-1440p | 42 | 32 | 28 | 53 | 9 |
| cloud, plain Godot | 145 | 145 | 83 | 145 | 96 |
| cloud, Godot's best | 57 | 65 | 36 | 72 | 22 |
| cloud, new light | 49 | 31 | 28 | 60 | 8 |
| path tracer, how it should be | 53 | 37 | 31 | 60 | 14 |

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- light-hall-3-godot-best-no-ssao-ssil: 16.65
- light-hall-7-godot-best-1440p: 15.0
- light-hall-2-godot-best: 14.91
- light-yard-2-godot-best: 4.43
- light-hall-5-new-quarter-rays: 4.07
- light-hall-4-new: 4.06
- light-hall-6-new-four-rays: 3.97
- light-hall-8-new-1440p: 3.88
- light-harbor-4-all-five: 2.5
- light-harbor-3-other-four: 2.37
- light-harbor-1-all-off: 1.58
- light-yard-3-new: 1.58
- light-harbor-2-new: 1.31
- light-yard-1-plain-godot: 0.05
- light-hall-1-plain-godot: 0.03

## Moving camera

Twelve pictures per sheet, every eighth frame:

- vulkan/moving-light-hall.jpg
- vulkan/moving-light-harbor-all-five.jpg
- d3d12/moving-light-hall.jpg
- d3d12/moving-light-harbor-all-five.jpg
