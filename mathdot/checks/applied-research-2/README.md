# Applied research, batch 2

Picture quality and new abilities. The settings are under `rendering/`, off by default. With all of them off, five scenes of [batch 1](../applied-research-1/README.md) (sun, lamps, fog, soft sun, everything) give the same picture as a build without any of these changes (`880e4780`).

| Setting | Research it comes from | Result |
| --- | --- | --- |
| `mathdot/exact_color_lut` | color-lut-endpoint-coordinates | a neutral 3D table of 17 steps changed colors by up to 8 of 255 before, and changes nothing after |
| `mathdot/correct_cutout_coverage` | gln-bilinear-cutout-area | grass: the opaque part of small mipmaps grew by up to 10.1 points at 4 by 4 texels before, 1.7 after. Leaves: 1.8 before, 0.5 after, down to 8 by 8 |
| `mathdot/exact_bent_normal_occlusion` | bent-normal-spherical-lens | the estimate was up to 0.146 wrong and 0.018 on average (scale 0 to 1); exact now. Up to 14 of 255 in the picture |
| `mathdot/correct_primitive_normals` | hemisphere-hard-rim-normal-split, tube-trail-taper-normals | sharp edges on half spheres, and a tapered tube lit like the cone it is |
| `mathdot/taa_reset_offscreen` | taa-selective-disocclusion | the 1,841 pixels it changes in a fast turn: 20.2 of 255 from the picture without TAA before, 14.5 after |
| `mathdot/speed/single_exponent_fog` | standard-fog-max-exponential | identical picture |

`Mesh.create_outline()` has no setting, because it only failed before: meshes that mix surfaces with and without indices, start with a line surface, or carry custom arrays gave no outline or wrong triangles. Other meshes give the same outline as before. (mesh-outline-index-assembly)

**Shader pieces** (`MathdotShaders`), each against the exact normal of the surface it describes:

| Piece | Common way | Piece |
| --- | --- | --- |
| `triplanar_normal`, average and 99th percentile of the error | 4.00° and 20.3° (StandardMaterial3D's method) | 0.00° and 0.00° |
| `height_blend` | 0.64° and 4.8° (mixing the two bump maps) | 0.00° and 0.00° |
| `bending_grass` | 14.4° and 45° or more (shifting the vertices) | 0.82° and 6.5°; the blade keeps its length within 0.06 % up to 1.2 radians |
| `random_tiling`, contrast and likeness to the next tile | 40.3 and 1.00 (plain repeats); 34.8 and 0.07 (plain mix) | 40.1 and 0.09 |
| `cloth_sheen` | none | a white sheen reflects at most 98 % of the light; below a fuzz of 0.2 it would reach 129 % at a grazing view, so the piece stops there |

Research: triplanar-surface-gradient, terrain-logit-height-gradient, foliage-elastica-wind-normals, stochastic-material-covariance-tiling and frontier-stochastic-tiling, cloth-sheen-certified-basis.

Made on 2026-12-30 with the software driver llvmpipe (Vulkan), 960 by 540. A Radeon RX 9060 XT gives the same results with Direct3D 12 and Vulkan, apart from the last digit. **Not known yet:** how the pieces look with real textures.

## Graphics card, 2026-12-30

AMD Radeon RX 9060 XT, Windows 11, 2560x1440, median of 6 runs each, off and on in turns, nothing else heavy running. Half a percent is the noise.

| Switch or piece | Direct3D 12, ms off → on | Vulkan, ms off → on |
| --- | --- | --- |
| `single_exponent_fog` | 1.294 → 1.294 (+0.0 %) | 1.281 → 1.281 (+0.0 %) |
| `exact_color_lut` | 0.915 → 0.916 (+0.1 %) |  |
| `exact_bent_normal_occlusion` | 0.845 → 0.846 (+0.2 %) |  |
| `taa_reset_offscreen` | 1.630 → 1.622 (-0.5 %) |  |

The corrections cost nothing that can be measured. `single_exponent_fog` gains nothing either and is noted in [FAILED_RESULTS.md](../../research/FAILED_RESULTS.md).

**Everything off** gives the same picture as `880e4780` on both drivers, compared in five more scenes (fog, color table, bent normals, TAA). Where two runs of the old build already differ (TAA with contact shadows, fog), the new build differs by as much.

## Run it

```
python run.py path/to/engine                 # all checks; needs pillow and numpy
python run.py path/to/engine time d3d12      # about 6 minutes; a quiet PC, nothing else running
python bent_normal_math.py                   # the exact formula against integration
python shader_pieces_math.py                 # length of the grass blade, energy of the sheen
path/to/engine --headless --path . -s res://cutouts.gd
```

## What to look at in a real game

1. Import the leaf and grass textures again with `correct_cutout_coverage` on, and compare a forest far away.
2. If the game grades its colors with a texture, compare the darkest and brightest places with `exact_color_lut`.
3. Put `random_tiling` on a large floor or field, and look from high up. It is the change that is easiest to see.
