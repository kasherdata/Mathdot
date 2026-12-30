# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2026-12-30. GPU time in milliseconds, middle value of 300 frames.

| Row | vulkan GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | d3d12 GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| walls-1-occlusion-off | 3.00 | +0.00 | 3.11 | 6.20 | 624 | 3.42 | +0.00 | 3.55 | 7.53 | 760 |  |
| walls-2-occlusion-on | 3.11 | +0.11 | 3.25 | 5.13 | 624 | 3.58 | +0.15 | 3.79 | 6.04 | 760 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | vulkan Mathdot Detailed Bounced Light | d3d12 Mathdot Detailed Bounced Light | vulkan Process SSAO | d3d12 Process SSAO | vulkan Process SSIL | d3d12 Process SSIL | vulkan Trace Reflections | d3d12 Trace Reflections | vulkan Process SSR | d3d12 Process SSR | vulkan Mathdot Final Picture | d3d12 Mathdot Final Picture | vulkan Glow | d3d12 Glow | vulkan Auto exposure | d3d12 Auto exposure | vulkan Tonemap | d3d12 Tonemap | vulkan Setup Sky | d3d12 Setup Sky | vulkan Atmosphere | d3d12 Atmosphere | vulkan Render Sky | d3d12 Render Sky | vulkan Render Opaque Pass | d3d12 Render Opaque Pass | vulkan Render 3D Transparent Pass | d3d12 Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| walls-1-occlusion-off |  |  | 0.36 | 0.36 |  |  |  |  | 0.68 | 0.80 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 0.46 | 0.49 | 0.00 | 0.00 |
| walls-2-occlusion-on |  |  | 0.36 | 0.36 |  |  |  |  | 0.68 | 0.80 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 0.46 | 0.49 | 0.00 | 0.00 |

## Walls that only get bounced light

Average brightness from 0 to 255 of a wall and of a pillar's shaded side, plain Godot light:

- walls-1-occlusion-off: wall 55.1, pillar 34.5
- walls-2-occlusion-on: wall 54.4, pillar 33.9
- For comparison: 47 and 34 on the cloud, 32 and 32 in the path tracer.

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- walls-1-occlusion-off: 3.45
- walls-2-occlusion-on: 3.39
