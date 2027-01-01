# Spatial pages validation

Run from the source checkout with:
```sh
bash mathdot/checks/spatial-pages/run.sh /path/to/godot
```

This creates a disposable project and calls the actual GDScript helper, actual
Mesh, MultiMesh, MultiMeshInstance3D and Camera3D APIs. The test checks every
ID round trip, page population, no omission/duplicates, input permutation,
negative/boundary origins, signed/nonuniform scale, shear and degenerate axes,
offset geometry, large-coordinate corner containment, high 64-bit IDs,
invalid input, and explicit rejection of dynamic/transparent batches. A real
Camera3D produces six frustum planes for each of 36 views. Independent corner
tests against every transformed AABB are compared with the union-page support
point classifier. Every oracle candidate must remain included in the paged
submission. Sphere candidates use the circumscribed sphere of each exact AABB.
Corner and sphere tests are conservative plane rejection tests, not exact
frustum/polyhedron SAT intersections or rendered visibility.

6,000 unique IDs, displacement bound 0.7, 256 population cap, seed 42.
Clustered and dispersed layouts have identical input count; each sampled
frustum is evaluated independently. The unpaged batch has 216,000 submitted
instances across 36 views and 36 visible batches in both scenes.

| Scene | Cell side | Pages total | Paged submitted instances | Visible page batches |
|---|---:|---:|---:|---:|
| clustered | 8 | 1331 | 58745 | 12918 |
| clustered | 24 | 315 | 62845 | 3116 |
| clustered | 64 | 84 | 66252 | 904 |
| clustered | 128 | 44 | 92552 | 651 |
| dispersed | 8 | 5136 | 53043 | 45096 |
| dispersed | 24 | 1051 | 60458 | 10313 |
| dispersed | 64 | 135 | 80791 | 1598 |
| dispersed | 128 | 46 | 105951 | 711 |

Exact per-instance AABB plane-test candidate counts: 55,813 clustered,
52,664 dispersed. Circumscribed sphere candidate counts: 57,165 / 53,888.
All counts match between official Godot and Mathdot application scripts.
No missing oracle candidates. At 64-unit cells, instance candidates fell
69.3% (clustered) and 62.6% (dispersed), with visible batch counts rising
25.1× and 44.4×. At 8-unit cells, especially dispersed, the draw-submission
tradeoff is likely unattractive. Don't infer frame-time improvement from
these numbers. Coarser pages are a more plausible starting point for a GPU
benchmark; select a size based on real view distribution and mesh complexity.

Planning timings included in the logs measure GDScript grouping and bounds
only, not resource allocation/upload or renderer performance. Actual
headless MultiMesh resource count, visible-instance default, and custom AABB
are verified. Headless dummy display does not prove GPU upload/culling or
images. Non-headless execution of check.gd additionally checks MultiMesh
transform readback. Before adopting, benchmark frame time, draw calls, visual
parity, shadows, lighting, culling, memory and update/upload costs on actual
hardware and the application's renderer. No stable engine source changes.

## Source identity

The relevant Godot public source paths were independently inspected in the
existing read-only checkout and GitHub connector hashes verified at stable
documentation head dd6612accaea09587c78d39f92832cc9dd1d3206 and source
baseline 89525fc. All three have identical blobs across both baseline refs
and the existing Mathdot editor source checkout:

- doc/classes/MultiMesh.xml: 4786457e8204e5d013442a1067614d202fa6674e
- core/math/transform_3d.h: 8c7406bd10ef2b6cc73a6cdb6510bd72231bc864
- doc/classes/Camera3D.xml: 682ebcb13e3e38a302dd3b7f8064291809cc6522

All delivered application helper and check paths are additions only. Existing
engine files and stable branches are unchanged.

Both runs passed **1,225,850 assertions, zero failures**. See the headless logs.
