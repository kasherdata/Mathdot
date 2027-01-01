# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2027-01-01. GPU time in milliseconds, middle value of 300 frames.

| Row | d3d12 GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | vulkan GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| palace-1-all-off | 6.41 | +0.00 | 6.76 | 7.35 | 857 | 6.20 | +0.00 | 6.48 | 6.69 | 715 |  |
| palace-2-stained-glass | 7.30 | +0.90 | 7.51 | 7.86 | 897 | 6.77 | +0.57 | 7.16 | 7.48 | 755 |  |
| palace-3-plant-clothing | 6.46 | +0.06 | 6.78 | 7.30 | 862 | 5.79 | -0.40 | 6.57 | 6.61 | 718 |  |
| palace-4-lamps-in-the-floor | 6.80 | +0.40 | 7.23 | 7.68 | 857 | 6.17 | -0.02 | 6.68 | 6.80 | 715 |  |
| palace-5-area-light-angles | 6.58 | +0.17 | 6.95 | 7.30 | 857 | 5.66 | -0.54 | 6.45 | 6.43 | 715 |  |
| palace-6-much-smoke | 18.35 | +11.94 | 19.75 | 19.64 | 865 | 17.03 | +10.83 | 18.12 | 18.13 | 719 |  |
| palace-7-much-smoke-half-size | 7.14 | +0.73 | 7.63 | 7.72 | 875 | 6.44 | +0.24 | 6.82 | 7.02 | 728 |  |
| palace-8-new-ones-together | 5.18 | -1.23 | 5.33 | 5.95 | 912 | 4.81 | -1.39 | 5.04 | 5.59 | 767 |  |
| palace-9-with-the-older-ones | 9.69 | +3.29 | 10.06 | 10.56 | 1155 | 9.38 | +3.19 | 9.71 | 10.09 | 1008 |  |
| palace-above-1-all-off | 5.25 | +0.00 | 5.68 | 5.67 | 857 | 4.67 | +0.00 | 4.97 | 5.16 | 715 |  |
| palace-above-2-all-on | 8.28 | +3.03 | 8.80 | 8.96 | 1155 | 8.02 | +3.35 | 8.53 | 8.90 | 1007 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | d3d12 Mathdot Lamp Shadows | vulkan Mathdot Lamp Shadows | d3d12 Motion Blur | vulkan Motion Blur | d3d12 Mathdot Detailed Bounced Light | vulkan Mathdot Detailed Bounced Light | d3d12 Process SSAO | vulkan Process SSAO | d3d12 Process SSIL | vulkan Process SSIL | d3d12 Trace Reflections | vulkan Trace Reflections | d3d12 Process SSR | vulkan Process SSR | d3d12 Mathdot Final Picture | vulkan Mathdot Final Picture | d3d12 Glow | vulkan Glow | d3d12 Auto exposure | vulkan Auto exposure | d3d12 Tonemap | vulkan Tonemap | d3d12 Setup Sky | vulkan Setup Sky | d3d12 Atmosphere | vulkan Atmosphere | d3d12 Render Sky | vulkan Render Sky | d3d12 Render Opaque Pass | vulkan Render Opaque Pass | d3d12 Render 3D Transparent Pass | vulkan Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| palace-1-all-off |  |  |  |  |  |  |  |  |  |  |  |  | 0.25 | 0.22 |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.02 | 1.04 | 1.06 | 3.23 | 3.27 |
| palace-2-stained-glass |  |  |  |  |  |  |  |  |  |  |  |  | 0.24 | 0.22 |  |  | 0.16 | 0.11 |  |  | 0.09 | 0.10 | 0.00 | 0.00 |  |  | 0.01 | 0.08 | 1.44 | 1.45 | 3.78 | 3.61 |
| palace-3-plant-clothing |  |  |  |  |  |  |  |  |  |  |  |  | 0.25 | 0.23 |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 1.09 | 1.12 | 3.18 | 3.01 |
| palace-4-lamps-in-the-floor |  |  |  |  |  |  |  |  |  |  |  |  | 0.26 | 0.23 |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.02 | 1.11 | 1.10 | 3.55 | 3.37 |
| palace-5-area-light-angles |  |  |  |  |  |  |  |  |  |  |  |  | 0.25 | 0.23 |  |  | 0.16 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.02 | 1.04 | 1.06 | 3.34 | 3.12 |
| palace-6-much-smoke |  |  |  |  |  |  |  |  |  |  |  |  | 0.26 | 0.23 |  |  | 0.16 | 0.12 |  |  | 0.09 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.05 | 1.02 | 1.04 | 15.42 | 14.23 |
| palace-7-much-smoke-half-size |  |  |  |  |  |  |  |  |  |  |  |  | 0.25 | 0.22 |  |  | 0.16 | 0.11 |  |  | 0.09 | 0.10 | 0.00 | 0.00 |  |  | 0.00 | 0.03 | 1.02 | 1.04 | 0.01 | 0.01 |
| palace-8-new-ones-together |  |  |  |  |  |  |  |  |  |  |  |  | 0.26 | 0.24 |  |  | 0.17 | 0.12 |  |  | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.01 | 0.03 | 1.65 | 1.67 | 0.01 | 0.01 |
| palace-9-with-the-older-ones |  |  |  |  | 1.21 | 1.56 |  |  |  |  | 1.79 | 1.77 | 0.03 | 0.04 | 0.47 | 0.47 |  |  |  |  | 0.04 | 0.03 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 2.57 | 2.38 | 0.01 | 0.01 |
| palace-above-1-all-off |  |  |  |  |  |  |  |  |  |  |  |  | 0.26 | 0.24 |  |  | 0.16 | 0.11 |  |  | 0.09 | 0.10 | 0.00 | 0.00 |  |  | 0.01 | 0.02 | 0.94 | 0.94 | 2.37 | 2.16 |
| palace-above-2-all-on |  |  |  |  | 1.00 | 1.27 |  |  |  |  | 1.55 | 1.54 | 0.03 | 0.03 | 0.45 | 0.47 |  |  |  |  | 0.03 | 0.03 | 0.00 | 0.00 |  |  | 0.01 | 0.04 | 2.27 | 2.09 | 0.00 | 0.01 |

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- palace-6-much-smoke: 4.02
- palace-7-much-smoke-half-size: 3.23
- palace-3-plant-clothing: 0.43
- palace-2-stained-glass: 0.41
- palace-5-area-light-angles: 0.4
- palace-1-all-off: 0.36
- palace-8-new-ones-together: 0.34
- palace-9-with-the-older-ones: 0.31
- palace-4-lamps-in-the-floor: 0.16
- palace-above-1-all-off: 0.15
- palace-above-2-all-on: 0.1

## Moving camera

Twelve pictures per sheet, every eighth frame:

- d3d12/moving-palace-all-on.jpg
- vulkan/moving-palace-all-on.jpg
