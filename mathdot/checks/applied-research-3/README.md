# Applied research, batch 3

Faults that the research found in the engine, and five more shader pieces.

## Repairs without a switch

These gave wrong results before, and nothing that worked changes. Each has an engine test in `modules/mathdot/tests/test_mathdot_fixes.h`, and each test fails when its repair is taken out.

| What went wrong | Research |
| --- | --- |
| **Root motion lost whole loops.** One step longer than a looping animation moved the character only by the part of a loop that was left over: 0 meters instead of 0.8 after a step of two loops. It happens after a long hitch, with very short loops, or when a game skips time. Position, turn and scale are right now, forward and backward, and equal to many small steps. Seeking doesn't move the character by whole loops, as before. | native-root-motion-multi-loop |
| **Changed meshes gave old collision shapes.** After `get_faces()` or a collision shape was made once, `ImmediateMesh` kept returning its old triangles, and so did `ArrayMesh.clear_surfaces()`. | dynamic-mesh-face-cache-invalidation |
| **Lines and points hid things.** Baking an occluder read their indices as triangles, so an outline around a gate could become a solid wall that hides what is behind it. They are left out now. Triangle strips are left out too; they were read wrongly before. | occluder-primitive-topology |

## Switches

Under `rendering/mathdot/`, off by default. With them off, nine scenes (five of batch 1, and decals, brushed metal, clearcoat and SSAO) give the same picture as the untouched engine (`880e4780`).

| Setting | Research | Pixels it changes, distance from the reference, before and after (of 255) |
| --- | --- | --- |
| `correct_decal_mipmaps` | decal-atlas-linear-premultiplication-roles | 5,808 pixels: 36.3, now 3.0. Reference: decals of one even color with the same light |
| `correct_anisotropy_flow` | anisotropy-signed-flow-grazing-guard | negative anisotropy, 32,920 pixels: 13.6, now 0.0. Reference: the same turn built into the mesh. Flow map without a direction, 42,781 pixels: 152.3, now 0.2. Reference: no flow map |
| `correct_clearcoat_probes` | clearcoat-probe-direction-no-sky | 37,000 pixels: 39.8, now 0.0. Reference: the same room with a black sky, which makes the engine compute the direction |

The decal switch averages color as light. The second part of that research, multiplying color by its alpha first, isn't built.

## Shader pieces

| Piece | Common way | Piece | Reference |
| --- | --- | --- | --- |
| `deep_relief`, how far the found point is off | 1.5 % of the texture on average, 16 % of the pixels by more than 1 % (32 steps, as in StandardMaterial3D) | 0.000 %, none | 8,000 steps per pixel. A hard case: steep view, one-texel ridges |
| `backlit_leaf`, light let through (green), lit from behind head-on and at 60° | 0.198 and 0.198 (BACKLIGHT at its strongest) | 0.565 and 0.283 | a million thin layers: 0.564 and 0.282 |
| `thin_film`, error of the reflected share, average and 99th percentile | none | bubble 0.003 and 0.041, oil on water 0.001 and 0.004, on iron 0.003 and 0.031 | all wavelengths from 380 to 780 nm |
| `wet_ground`, color of wet ground | none | within 0.0003 | two million random rays per color |
| `eye_iris` | the iris painted on the surface | exact refraction | the light's path is the quickest one, to 3e-9 |

Research: gln-bilinear-relief-crossing, thin-sheet-positive-transport, thin-film-optical-path-filter and google-quadratic-film-footprint, smooth-wet-film-separable-transport and terrain-puddle-volume-coverage, eye-conic-optics.

`wet_ground` takes the water level from the game. It doesn't work out where rain collects. `eye_iris` treats the front of the eye as part of the mesh, so a mesh with a bulging cornea looks best.

Made on 2026-12-30 with the software driver llvmpipe (Vulkan), 960 by 540. A Radeon RX 9060 XT gives the same results with Direct3D 12 and Vulkan. **Not known yet:** how the pieces look with real textures.

## Graphics card, 2026-12-30

AMD Radeon RX 9060 XT, Windows 11, 2560x1440, median of 6 runs each, off and on in turns, nothing else heavy running. Half a percent is the noise.

| Switch or piece | Direct3D 12, ms off → on | Vulkan, ms off → on |
| --- | --- | --- |
| `correct_anisotropy_flow` | 0.891 → 0.893 (+0.3 %) |  |
| `correct_clearcoat_probes` | 1.127 → 1.126 (-0.0 %) |  |
| `leaf` | 1.068 → 1.023 (-4.2 %) |  |
| `relief_time` | 0.878 → 1.724 (+96.4 %) |  |
| `wet` | 1.567 → 1.715 (+9.4 %) |  |
| `eye` | 1.127 → 1.135 (+0.7 %) |  |

For the shader pieces, "off" is the common way, and the piece fills the whole view. **`deep_relief` doubles the time of such a scene**, so use it near the camera only. `wet_ground` costs 9 %, `backlit_leaf` is a little cheaper than BACKLIGHT.

**Everything off** gives the same picture as `880e4780` on both drivers, compared in five more scenes (decals, flow maps, clearcoat). Where two runs of the old build already differ (TAA with contact shadows, fog), the new build differs by as much.

## Run it

```
python run.py path/to/engine                 # all checks, about 5 minutes without a graphics card; needs pillow and numpy
python run.py path/to/engine time d3d12      # about 6 minutes; a quiet PC, nothing else running
python wet_and_eye_math.py
```

`out/wet_*.png` and `out/eye_*.png` are for looking at: `godot` before, `mathdot` after.
