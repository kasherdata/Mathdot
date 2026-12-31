# The arches repair on the card, 31 December

Commit `d4d4605f` (review/claude-cloud-arches) against `614aae4a` (your fourth round), Radeon RX 9060 XT, Windows, hidden window. `--set light3` in full, then the five `-2-new` rows at 960x540, then the same rows at 1080p three times with the old and the new build in turn. Other programs were running, so trust the difference more than the totals. No errors in any row.

**Short answers**

1. **Time:** the same on Direct3D 12, slightly cheaper on Vulkan.
2. **Blue on the arches:** gone at both sizes and on both drivers. On Direct3D 12 it now errs a little the other way.
3. **Smaller picture:** the fault was larger there, as on the cloud, and is repaired there too.
4. **Ceiling and 45° walls:** both hold. On Vulkan the ceiling is clearly better than before.

## Time

GPU milliseconds at 1080p, middle of three rounds, whole 3D view. In brackets the pass "Mathdot Detailed Bounced Light".

| Row | D3D12 before | D3D12 now | Vulkan before | Vulkan now |
| --- | --- | --- | --- | --- |
| Face | 3.94 (1.16) | 3.96 (1.17) | 4.02 (1.54) | 4.02 (1.54) |
| Hall | 4.17 (1.19) | 4.17 (1.18) | 4.26 (1.64) | 4.21 (1.56) |
| Hall, 45° | 4.22 (1.22) | 4.21 (1.20) | 4.44 (1.76) | 4.36 (1.67) |
| Night | 3.56 (1.06) | 3.54 (1.04) | 3.80 (1.55) | 3.73 (1.49) |
| From above | 4.37 (1.14) | 4.37 (1.12) | 4.07 (1.31) | 4.04 (1.28) |

Against Godot's best settings it saves 0.41 to 0.48 ms on Direct3D 12. On Vulkan it is between 0.32 cheaper and 0.08 dearer. The memory is the same as before.

## Color against the path tracer

Red, green, blue; 1.00 is right. Linear light at the places of `compare.gd`, divided by `truth/hall.png`. With the old build this gives the 5 % and 20 % for blue below; the 4 % and 13 % in your notes were worked out differently, so compare only within this table.

| Place | Driver | Before, 1080p | Now, 1080p | Before, 960x540 | Now, 960x540 |
| --- | --- | --- | --- | --- | --- |
| Arches | D3D12 | 0.97 1.01 1.05 | 0.98 0.95 0.93 | 1.02 1.09 1.16 | 1.01 0.99 0.98 |
| Arches | Vulkan | 1.04 1.13 1.20 | 1.03 1.03 1.04 | 1.10 1.22 1.31 | 1.06 1.05 1.05 |
| Arches, 45° | D3D12 | 0.94 0.95 0.97 | 0.95 0.90 0.88 | 0.99 1.03 1.09 | 0.97 0.93 0.90 |
| Arches, 45° | Vulkan | 1.04 1.09 1.14 | 0.99 0.91 0.88 | 1.09 1.18 1.26 | 1.02 0.94 0.91 |
| Ceiling | D3D12 | 1.04 1.02 0.99 | 1.04 0.99 0.93 | 1.01 1.00 0.97 | 1.04 1.01 0.94 |
| Ceiling | Vulkan | 1.11 1.11 1.09 | 1.04 0.99 0.93 | 1.10 1.12 1.10 | 1.03 1.00 0.93 |
| Ceiling, 45° | D3D12 | 1.03 1.03 1.00 | 1.05 1.02 0.97 | 1.02 1.03 1.00 | 1.05 1.03 0.97 |
| Ceiling, 45° | Vulkan | 1.13 1.15 1.13 | 1.05 1.02 0.97 | 1.13 1.16 1.15 | 1.06 1.03 0.98 |
| Floor | D3D12 | 1.04 1.09 1.23 | 1.09 1.13 1.26 | 1.04 1.09 1.23 | 1.09 1.14 1.27 |
| Floor | Vulkan | 1.05 1.10 1.24 | 1.09 1.15 1.28 | 1.05 1.10 1.23 | 1.08 1.14 1.26 |
| Floor, 45° | D3D12 | 0.95 0.98 1.05 | 1.01 1.05 1.09 | 0.95 0.99 1.06 | 1.01 1.04 1.08 |
| Floor, 45° | Vulkan | 0.98 1.02 1.07 | 1.00 1.03 1.08 | 0.98 1.01 1.06 | 1.00 1.03 1.08 |

- **Too little blue now:** the arches of the turned hall have 12 % too little blue at 1080p on both drivers, 9 to 10 % at 960x540. Your cloud had 1.00 there. In the straight hall on Direct3D 12 it is 7 % too little. The upper limit of 1.6 may bite a bit too hard on a card.
- **Floor:** still too blue in the straight hall, by 26 to 28 % (23 to 24 % before). That is a dark place, 16 of 255, so it hardly shows.

## Whole picture and drivers

| | D3D12 before | D3D12 now | Vulkan before | Vulkan now |
| --- | --- | --- | --- | --- |
| Face, hall, turned: away from the path tracer, 1080p | 4.8, 4.9, 4.9 | 4.9, 4.9, 5.0 | 4.8, 5.0, 5.1 | 4.9, 4.8, 4.9 |
| The same at 960x540 | 4.7, 4.7, 4.7 | 4.7, 4.6, 4.8 | 4.6, 4.9, 5.0 | 4.7, 4.6, 4.7 |

The two drivers are much closer to each other now: 0.39 (face), 0.37 (hall) and 0.34 (turned) of 255, before 0.45, 0.88 and 1.05. So the shine was also most of the difference between the drivers.

**Moving:** I looked at the Vulkan sheet of the walk by day. No trails, flicker or crawling light.
