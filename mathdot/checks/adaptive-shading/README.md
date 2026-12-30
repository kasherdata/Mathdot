# Shading rates on Direct3D 12

`Viewport.vrs_mode` had no effect on Direct3D 12, neither with a texture nor adaptive. Official Godot 4.8 has the same code. Three faults in the driver, all corrected:

1. The texture with the shading rates is also drawn into, so the driver filed it as a color attachment and never as the one with the rates.
2. `RSSetShadingRateImage` was never called. The driver only said how rates are combined.
3. The render pass doesn't store that texture, so the driver discarded it after the first pass. The passes after it need the same rates.

Vulkan was right all along. With VRS off, nothing changes.

## Measured

2026-12-30, Radeon RX 9060 XT, Windows, 1920x1080, whole frame on the graphics card in ms. One wall with a costly shader; its left half is nearly plain, its right half has fine detail. The Direct3D 12 column for now was repeated on a quiet PC, with the same result within 0.002 ms.

| | Direct3D 12 before | Direct3D 12 now | Vulkan |
| --- | --- | --- | --- |
| off | 0.634 | 0.630 | 0.771 |
| texture, coarsest rate everywhere | 0.633 | 0.212 | 0.230 |
| adaptive | 0.765 | 0.592 | 0.679 |
| off, 4x MSAA | 0.835 | 0.834 | 1.002 |
| adaptive, 4x MSAA | 0.967 | 0.851 | 0.974 |

- Before, all pictures with VRS were the same as without it, bit for bit. Now the plain half differs by at most 1 of 255 with adaptive rates, and the half with detail not at all.
- Making the rates costs about 0.13 ms at this size. Adaptive shading pays only where plain areas save more than that.

## In a real game

2026-12-30, the same card, Direct3D 12, FSR 4, quiet PC, whole frame in ms.

| | off | adaptive |
| --- | --- | --- |
| city, 4K, threshold 0.02 (default) | 16.1 | 16.9 |
| palace, 1080p, threshold 0.2 | 6.38 | 6.07 |
| palace, 4K, threshold 0.2 | 19.86 | 18.20 |

With the default `rendering/vrs/adaptive_threshold` it costs more than it saves. At 0.2, its highest value, the palace gained 5 to 8 %. Whether the picture is still good there hasn't been judged yet.

## Run it

```
<engine> --path . --rendering-driver d3d12 -- off
<engine> --path . --rendering-driver d3d12 -- texture
<engine> --path . --rendering-driver d3d12 -- adaptive msaa
```

Each run prints its time and saves a picture in `out/`.
