# Results

AMD Radeon RX 9060 XT, 1920x1080 unless a row says otherwise, 2026-12-30. GPU time in milliseconds, middle value of 300 frames.

| Row | vulkan GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | d3d12 GPU ms | over first row | slowest 5 % | whole frame ms | memory MB | Trouble |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| together-1-all-off | 2.37 | +0.00 | 2.66 | 2.88 | 755 | 2.88 | +0.00 | 3.18 | 3.39 | 932 |  |
| together-2-reflections | 3.28 | +0.92 | 3.53 | 3.70 | 876 | 3.88 | +1.00 | 4.02 | 4.16 | 1052 |  |
| together-3-sky | 2.80 | +0.43 | 3.09 | 3.34 | 777 | 3.46 | +0.58 | 3.65 | 3.81 | 954 |  |
| together-4-film-look | 2.62 | +0.26 | 2.89 | 3.07 | 756 | 3.23 | +0.35 | 3.42 | 3.61 | 933 |  |
| together-5-water | 3.06 | +0.70 | 3.26 | 3.64 | 798 | 3.60 | +0.72 | 3.73 | 4.14 | 974 |  |
| together-6-all-on | 4.72 | +2.36 | 4.88 | 5.63 | 971 | 5.24 | +2.36 | 5.36 | 5.95 | 1147 |  |
| together-7-all-on-full-rays | 5.03 | +2.67 | 5.16 | 5.67 | 1013 | 5.53 | +2.65 | 5.66 | 6.09 | 1189 |  |
| reflections-palace-1-none | 2.41 | +0.00 | 2.69 | 2.75 | 571 | 2.74 | +0.00 | 3.02 | 3.24 | 708 |  |
| reflections-palace-2-godot | 3.23 | +0.82 | 3.40 | 3.58 | 624 | 3.69 | +0.95 | 3.83 | 3.97 | 760 |  |
| reflections-palace-3-traced | 5.53 | +3.12 | 5.69 | 6.11 | 767 | 5.68 | +2.94 | 5.83 | 6.21 | 904 |  |
| reflections-palace-4-traced-quarter-rays | 4.66 | +2.25 | 4.82 | 5.18 | 725 | 4.96 | +2.21 | 5.11 | 5.46 | 862 |  |
| reflections-palace-5-traced-rough-0.5 | 4.29 | +1.89 | 4.50 | 4.79 | 767 | 4.64 | +1.90 | 4.79 | 5.05 | 904 |  |
| reflections-palace-6-traced-rough-0.3 | 4.28 | +1.87 | 4.42 | 4.61 | 767 | 4.62 | +1.88 | 4.77 | 5.12 | 904 |  |
| reflections-street-1-godot | 2.38 | +0.00 | 2.61 | 2.80 | 573 | 2.65 | +0.00 | 2.92 | 2.99 | 709 |  |
| reflections-street-2-traced | 3.86 | +1.48 | 3.97 | 4.17 | 716 | 4.01 | +1.36 | 4.14 | 4.44 | 852 |  |
| sky-vista-1-godot | 2.85 | +0.00 | 3.10 | 3.28 | 201 | 3.00 | +0.00 | 3.25 | 3.42 | 228 |  |
| sky-vista-2-new-no-haze | 3.36 | +0.51 | 3.55 | 3.72 | 223 | 3.56 | +0.56 | 3.74 | 3.86 | 250 |  |
| sky-vista-3-new | 3.42 | +0.56 | 3.59 | 3.80 | 223 | 3.65 | +0.65 | 3.81 | 3.97 | 250 |  |
| sky-vista-4-new-no-clouds | 3.01 | +0.15 | 3.26 | 3.47 | 223 | 3.24 | +0.24 | 3.45 | 3.56 | 250 |  |
| sky-vista-5-new-32-steps | 3.19 | +0.34 | 3.34 | 3.53 | 223 | 3.43 | +0.43 | 3.63 | 3.71 | 250 |  |
| sky-vista-6-new-96-steps | 3.51 | +0.66 | 3.69 | 3.80 | 223 | 3.69 | +0.69 | 3.87 | 4.00 | 250 |  |
| sky-game-1-godot | 2.86 | +0.00 | 3.14 | 3.26 | 201 | 2.96 | +0.00 | 3.25 | 3.34 | 228 |  |
| sky-game-2-new | 3.19 | +0.32 | 3.36 | 3.54 | 223 | 3.27 | +0.31 | 3.52 | 3.56 | 250 |  |
| look-hall-1-godot | 3.16 | +0.00 | 3.35 | 3.56 | 877 | 3.85 | +0.00 | 3.98 | 4.20 | 1025 |  |
| look-hall-2-godot-auto-exposure | 3.16 | +0.00 | 3.40 | 3.58 | 878 | 3.84 | -0.01 | 3.97 | 4.18 | 1025 |  |
| look-hall-3-film | 3.54 | +0.39 | 3.70 | 3.88 | 879 | 4.07 | +0.22 | 4.20 | 4.42 | 1026 |  |
| look-night-1-godot-auto-exposure | 3.15 | +0.00 | 3.37 | 3.60 | 445 | 3.63 | +0.00 | 3.83 | 3.93 | 481 |  |
| look-night-2-film | 3.42 | +0.27 | 3.59 | 3.77 | 446 | 3.86 | +0.23 | 4.03 | 4.15 | 483 |  |
| look-toon-1-godot | 1.31 | +0.00 | 1.54 | 1.59 | 280 | 1.49 | +0.00 | 1.78 | 1.74 | 310 |  |
| look-toon-2-painted | 1.53 | +0.22 | 1.74 | 1.86 | 282 | 1.66 | +0.17 | 1.88 | 1.95 | 311 |  |
| water-sea-1-none | 0.87 | +0.00 | 1.19 | 1.23 | 235 | 1.00 | +0.00 | 1.26 | 1.34 | 278 |  |
| water-sea-2-plain | 1.01 | +0.15 | 1.48 | 1.42 | 236 | 1.19 | +0.19 | 1.50 | 1.55 | 280 |  |
| water-sea-3-new | 2.36 | +1.50 | 2.62 | 2.90 | 306 | 2.58 | +1.58 | 2.76 | 3.10 | 349 |  |
| water-sea-4-new-no-reflections | 1.73 | +0.86 | 1.96 | 2.17 | 306 | 1.93 | +0.93 | 2.13 | 2.32 | 349 |  |
| water-sea-5-plain-1440p | 1.45 | +0.00 | 1.72 | 1.89 | 322 | 1.62 | +0.00 | 1.94 | 2.06 | 367 |  |
| water-sea-6-new-1440p | 3.85 | +2.40 | 4.01 | 4.37 | 419 | 4.11 | +2.49 | 4.28 | 4.62 | 464 |  |
| water-quay-1-plain | 1.04 | +0.00 | 1.52 | 1.45 | 236 | 1.22 | +0.00 | 1.47 | 1.58 | 280 |  |
| water-quay-2-new | 2.33 | +1.28 | 2.61 | 2.86 | 306 | 2.53 | +1.32 | 2.83 | 3.06 | 349 |  |
| water-rapids-1-plain | 1.02 | +0.00 | 1.23 | 1.30 | 212 | 1.19 | +0.00 | 1.37 | 1.40 | 242 |  |
| water-rapids-2-new | 1.60 | +0.58 | 1.88 | 2.13 | 271 | 1.81 | +0.62 | 2.05 | 2.28 | 300 |  |
| water-rapids-3-new-painted | 1.50 | +0.48 | 1.73 | 1.93 | 271 | 1.72 | +0.54 | 1.94 | 2.21 | 300 |  |
| walls-1-occlusion-off | 2.99 | +0.00 | 3.23 | 3.45 | 624 | 3.52 | +0.00 | 3.69 | 3.84 | 760 |  |
| walls-2-occlusion-on | 3.22 | +0.22 | 3.38 | 3.59 | 624 | 3.70 | +0.17 | 3.87 | 3.96 | 760 |  |

## Single passes

GPU milliseconds, for the passes that belong to a feature.

| Row | vulkan Trace Reflections | d3d12 Trace Reflections | vulkan Process SSR | d3d12 Process SSR | vulkan Mathdot Final Picture | d3d12 Mathdot Final Picture | vulkan Glow | d3d12 Glow | vulkan Auto exposure | d3d12 Auto exposure | vulkan Tonemap | d3d12 Tonemap | vulkan Setup Sky | d3d12 Setup Sky | vulkan Atmosphere | d3d12 Atmosphere | vulkan Render Sky | d3d12 Render Sky | vulkan Render Opaque Pass | d3d12 Render Opaque Pass | vulkan Render 3D Transparent Pass | d3d12 Render 3D Transparent Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| together-1-all-off |  |  | 0.22 | 0.24 |  |  | 0.12 | 0.17 |  |  | 0.10 | 0.09 | 0.00 | 0.00 |  |  | 0.02 | 0.02 | 0.62 | 0.72 | 0.10 | 0.11 |
| together-2-reflections | 1.15 | 1.13 | 0.03 | 0.03 |  |  | 0.12 | 0.17 |  |  | 0.10 | 0.09 | 0.00 | 0.00 |  |  | 0.03 | 0.02 | 0.61 | 0.69 | 0.10 | 0.10 |
| together-3-sky |  |  | 0.22 | 0.24 |  |  | 0.12 | 0.18 |  |  | 0.10 | 0.09 | 0.43 | 0.48 |  |  | 0.03 | 0.02 | 0.63 | 0.70 | 0.10 | 0.11 |
| together-4-film-look |  |  | 0.22 | 0.23 | 0.48 | 0.47 |  |  |  |  | 0.03 | 0.03 | 0.00 | 0.00 |  |  | 0.03 | 0.02 | 0.62 | 0.69 | 0.10 | 0.10 |
| together-5-water |  |  | 0.22 | 0.24 |  |  | 0.12 | 0.17 |  |  | 0.10 | 0.09 | 0.00 | 0.00 |  |  | 0.02 | 0.02 | 0.62 | 0.71 | 0.40 | 0.42 |
| together-6-all-on | 1.17 | 1.14 | 0.03 | 0.03 | 0.49 | 0.48 |  |  |  |  | 0.03 | 0.03 | 0.42 | 0.48 |  |  | 0.03 | 0.02 | 0.63 | 0.71 | 0.41 | 0.42 |
| together-7-all-on-full-rays | 1.42 | 1.40 | 0.04 | 0.05 | 0.50 | 0.48 |  |  |  |  | 0.03 | 0.03 | 0.42 | 0.48 |  |  | 0.03 | 0.02 | 0.63 | 0.70 | 0.40 | 0.42 |
| reflections-palace-1-none |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.43 | 0.47 | 0.00 | 0.00 |
| reflections-palace-2-godot |  |  | 0.67 | 0.81 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.46 | 0.48 | 0.00 | 0.00 |
| reflections-palace-3-traced | 2.91 | 2.66 | 0.04 | 0.05 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.03 | 0.01 | 0.46 | 0.49 | 0.00 | 0.00 |
| reflections-palace-4-traced-quarter-rays | 2.06 | 1.99 | 0.03 | 0.04 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.46 | 0.49 | 0.00 | 0.00 |
| reflections-palace-5-traced-rough-0.5 | 1.66 | 1.64 | 0.05 | 0.06 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.46 | 0.48 | 0.00 | 0.00 |
| reflections-palace-6-traced-rough-0.3 | 1.62 | 1.62 | 0.04 | 0.05 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.03 | 0.01 | 0.45 | 0.48 | 0.00 | 0.00 |
| reflections-street-1-godot |  |  | 0.46 | 0.51 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.31 | 0.32 | 0.00 | 0.00 |
| reflections-street-2-traced | 1.74 | 1.65 | 0.04 | 0.05 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.31 | 0.32 | 0.00 | 0.00 |
| sky-vista-1-godot |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.02 | 0.02 | 1.18 | 1.29 | 0.00 | 0.00 |
| sky-vista-2-new-no-haze |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 | 0.53 | 0.56 |  |  | 0.03 | 0.02 | 1.13 | 1.22 | 0.00 | 0.00 |
| sky-vista-3-new |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 | 0.53 | 0.57 |  |  | 0.03 | 0.02 | 1.18 | 1.29 | 0.00 | 0.00 |
| sky-vista-4-new-no-clouds |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 | 0.17 | 0.20 |  |  | 0.02 | 0.02 | 1.17 | 1.24 | 0.00 | 0.00 |
| sky-vista-5-new-32-steps |  |  |  |  |  |  |  |  |  |  | 0.05 | 0.04 | 0.40 | 0.43 |  |  | 0.03 | 0.02 | 1.13 | 1.26 | 0.00 | 0.00 |
| sky-vista-6-new-96-steps |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 | 0.65 | 0.69 |  |  | 0.03 | 0.02 | 1.16 | 1.25 | 0.01 | 0.00 |
| sky-game-1-godot |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 1.24 | 1.30 | 0.00 | 0.00 |
| sky-game-2-new |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.05 | 0.22 | 0.24 |  |  | 0.01 | 0.00 | 1.22 | 1.31 | 0.00 | 0.00 |
| look-hall-1-godot |  |  |  |  |  |  | 0.11 | 0.17 |  |  | 0.10 | 0.09 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 1.23 | 1.50 | 0.00 | 0.00 |
| look-hall-2-godot-auto-exposure |  |  |  |  |  |  | 0.12 | 0.16 | 0.03 | 0.02 | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.03 | 0.01 | 1.22 | 1.47 | 0.00 | 0.00 |
| look-hall-3-film |  |  |  |  | 0.50 | 0.48 |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.05 | 0.01 | 1.22 | 1.47 | 0.00 | 0.00 |
| look-night-1-godot-auto-exposure |  |  |  |  |  |  | 0.11 | 0.17 | 0.03 | 0.03 | 0.10 | 0.10 | 0.00 | 0.00 |  |  | 0.03 | 0.02 | 1.75 | 2.05 | 0.00 | 0.00 |
| look-night-2-film |  |  |  |  | 0.50 | 0.48 |  |  |  |  | 0.05 | 0.04 | 0.00 | 0.00 |  |  | 0.04 | 0.02 | 1.71 | 2.04 | 0.00 | 0.00 |
| look-toon-1-godot |  |  |  |  |  |  | 0.12 | 0.16 |  |  | 0.09 | 0.09 | 0.00 | 0.00 |  |  | 0.04 | 0.03 | 0.56 | 0.66 | 0.00 | 0.00 |
| look-toon-2-painted |  |  |  |  | 0.42 | 0.41 |  |  |  |  | 0.02 | 0.03 | 0.00 | 0.00 |  |  | 0.04 | 0.03 | 0.56 | 0.65 | 0.00 | 0.00 |
| water-sea-1-none |  |  |  |  |  |  |  |  |  |  | 0.03 | 0.03 | 0.00 | 0.00 |  |  | 0.04 | 0.03 | 0.33 | 0.39 | 0.00 | 0.00 |
| water-sea-2-plain |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.03 | 0.00 | 0.00 |  |  | 0.04 | 0.03 | 0.32 | 0.39 | 0.19 | 0.21 |
| water-sea-3-new |  |  |  |  |  |  |  |  |  |  | 0.05 | 0.03 | 0.00 | 0.00 |  |  | 0.05 | 0.04 | 0.32 | 0.39 | 1.24 | 1.30 |
| water-sea-4-new-no-reflections |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.03 | 0.00 | 0.00 |  |  | 0.05 | 0.04 | 0.32 | 0.38 | 0.60 | 0.65 |
| water-sea-5-plain-1440p |  |  |  |  |  |  |  |  |  |  | 0.09 | 0.05 | 0.00 | 0.00 |  |  | 0.08 | 0.06 | 0.47 | 0.58 | 0.31 | 0.34 |
| water-sea-6-new-1440p |  |  |  |  |  |  |  |  |  |  | 0.09 | 0.06 | 0.00 | 0.00 |  |  | 0.09 | 0.07 | 0.47 | 0.56 | 2.07 | 2.15 |
| water-quay-1-plain |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.03 | 0.00 | 0.00 |  |  | 0.03 | 0.03 | 0.38 | 0.47 | 0.17 | 0.18 |
| water-quay-2-new |  |  |  |  |  |  |  |  |  |  | 0.05 | 0.03 | 0.00 | 0.00 |  |  | 0.04 | 0.03 | 0.39 | 0.47 | 1.15 | 1.19 |
| water-rapids-1-plain |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.03 | 0.00 | 0.00 |  |  | 0.03 | 0.01 | 0.38 | 0.47 | 0.13 | 0.15 |
| water-rapids-2-new |  |  |  |  |  |  |  |  |  |  | 0.04 | 0.03 | 0.00 | 0.00 |  |  | 0.03 | 0.01 | 0.39 | 0.48 | 0.43 | 0.46 |
| water-rapids-3-new-painted |  |  |  |  |  |  |  |  |  |  | 0.03 | 0.03 | 0.00 | 0.00 |  |  | 0.02 | 0.01 | 0.36 | 0.45 | 0.38 | 0.46 |
| walls-1-occlusion-off |  |  | 0.69 | 0.81 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.00 | 0.46 | 0.48 | 0.00 | 0.00 |
| walls-2-occlusion-on |  |  | 0.67 | 0.81 |  |  |  |  |  |  | 0.04 | 0.04 | 0.00 | 0.00 |  |  | 0.01 | 0.01 | 0.46 | 0.48 | 0.00 | 0.00 |

## Walls that only get bounced light

Average brightness from 0 to 255 of a wall and of a pillar's shaded side, plain Godot light:

- walls-1-occlusion-off: wall 55.1, pillar 34.5
- walls-2-occlusion-on: wall 54.4, pillar 33.9
- For comparison: 47 and 34 on the cloud, 32 and 32 in the path tracer.

## Vulkan against Direct3D 12

Average difference per color, 0 to 255. Moving water and clouds differ by nature.

- water-rapids-2-new: 19.53
- reflections-palace-1-none: 15.96
- reflections-palace-2-godot: 15.02
- walls-2-occlusion-on: 15.0
- reflections-palace-6-traced-rough-0.3: 14.58
- reflections-palace-5-traced-rough-0.5: 13.91
- reflections-palace-4-traced-quarter-rays: 13.62
- reflections-palace-3-traced: 13.6
- water-rapids-3-new-painted: 12.64
- look-hall-3-film: 12.16
- look-hall-2-godot-auto-exposure: 9.47
- reflections-street-1-godot: 8.09
- reflections-street-2-traced: 6.35
- water-sea-6-new-1440p: 5.75
- water-quay-2-new: 4.55
- water-sea-3-new: 4.09
- look-hall-1-godot: 3.95
- water-sea-4-new-no-reflections: 3.72
- walls-1-occlusion-off: 3.41
- together-3-sky: 2.36
- together-7-all-on-full-rays: 2.33
- together-6-all-on: 2.29
- together-4-film-look: 2.06
- together-5-water: 1.61
- together-1-all-off: 1.59
- together-2-reflections: 1.24
- sky-vista-3-new: 0.56
- water-sea-5-plain-1440p: 0.48
- sky-vista-5-new-32-steps: 0.2
- sky-game-1-godot: 0.19
- sky-vista-2-new-no-haze: 0.19
- sky-vista-6-new-96-steps: 0.17
- sky-game-2-new: 0.15
- water-sea-2-plain: 0.15
- water-quay-1-plain: 0.14
- sky-vista-1-godot: 0.07
- sky-vista-4-new-no-clouds: 0.06
- water-rapids-1-plain: 0.03
- water-sea-1-none: 0.03
- look-night-1-godot-auto-exposure: 0.0
- look-night-2-film: 0.0
- look-toon-1-godot: 0.0
- look-toon-2-painted: 0.0

## Moving camera

Twelve pictures per sheet, every eighth frame:

- vulkan/moving-palace-traced.jpg
- vulkan/moving-street-traced.jpg
- vulkan/moving-sky.jpg
- vulkan/moving-together-all-on.jpg
- d3d12/moving-palace-traced.jpg
- d3d12/moving-street-traced.jpg
- d3d12/moving-sky.jpg
- d3d12/moving-together-all-on.jpg
