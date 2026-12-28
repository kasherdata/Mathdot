# Actual native Face3 entrypoint audit, exact representable-input oracle (HOLD runtime changes)

Follow-up to Bosun's [point-triangle witness](../bosun-mathlab/point_triangle_distance_witness.mjs) at PR2 cbb66b1eefdf1dd3bb749c4e214d3e30c28b359e. Actual current engine `core/math/face3.cpp:282` computes Gram determinant in real_t. It is used in Godot native navigation and physics paths. This experiment tests the unchanged function, **not an engine fix**. A temporary small typed test class calls the actual Face3 function on four supplied Vector3s and returns native closest point and real_t distance. No runtime class or production code was retained. 
- Windows Radeon test PC, MSVC optimized editor build, real_t=32. Disposable test binary SHA256 EC692BB35F2A3D222CF06F53EB26922F48C835B25ED59B7EFAF60064913F4898; after test restored exact prior promoted binary 20886D61AA428DA5183B92F39E4BDFC67CE3FEA247B6D10E6E8E28E204B0772D and register source blob944f8220450f3a635a7e71bc4e2135181682e902; temporary wrapper removed. Source-only test files here not built automatically.

## Exact dyadic input and results

`oracle.py generate cases.bin cases.json` emits 1,368 binary32 query records covering 228 base cases, all six permutations. Oracle consumes exact actual decoded f32 values (rational integers with common power-of-two denominator), compares rational squared distances to interior projection and all three closed segments; exponent-rebased sqrt for reporting only. Baseline source inputs range from ordinary triangles to coincident and collinear, extremely thin, intentional quantization loss and extremely small/large scales. It does not infer restoration of rounded-away source geometry. A finite returned point is compared to exact nearest point and distance; an off-triangle returned point can report distance below true minimum. The internal native feature branch is **not** exposed; reported geometric feature class only describes a returned point when exact on triangle, otherwise uncertain.

Normal 36 permutation queries: all finite and within normalized tolerance1e-5, max scalar scaled error ~1.77e-15. Pathological data: 435 nonfinite closest points, 436 native distance nonfinite; 226 finite closest-point-derived scalar errors >1e-5 scaled, 229 point-coordinate errors >1e-5 scaled; max finite permutation distance spread .6415355, worst scaled scalar .6415355 in intentionally extreme randomized group. All six coincident-vertex permutations nonfinite despite exact answer finite; repeated vertex and collinear cases can produce large permutation-dependent distance errors. Thin axis family312:78 nonfinite. Some extreme input cases lose source detail on conversion; every oracle compares only representable inputs. 210 records have some intended-to-f32 change (including ordinary decimal rounding, not all catastrophic); 30 specifically exercise large-coordinate precision loss. No claims about frequency in authored game geometry or general failure on ordinary triangles.

## Public native navigation test (separate, negative finding)

The official NavigationServer3D closest-point map/region path uses Face3 internally but also geometry/map iteration. Initial test attempts failed to sync the first map (unavailable, **not counted**); valid test explicitly disables async map and region iterations and forces update. 448 moderate-coordinate synthetic queries including thin axis and near-tip vertex permutations, 444 had valid region owner; four all-coincident degenerates unavailable. **No** valid query exceeded 1e-6 absolute distance error; worst ordinary error9.05e-8, thin offplane1.23e-8, near-tip4.21e-8. No map vs region point differences. Degenerate edge-merge warnings from malformed fixtures recorded; no user navigation data modified. This public route did not reproduce the direct raw Face3 extreme failures, and must not be called proof of ordinary gameplay failure.

## Reproduce direct native audit in a disposable build only

Copy the source wrapper `mathdot_face3_probe.{h,cpp}` to temporary engine mathdot module, add `#include "mathdot_face3_probe.h"` and `GDREGISTER_ABSTRACT_CLASS(MathdotFace3Probe)` in scene initialization of register_types.cpp. Build editor with 32-bit real_t, create minimal project config_version=5 and copy probe.gd. Then:
```sh
python oracle.py generate cases.bin cases.json
godot --headless --path . --script res://probe.gd -- cases.bin native.bin
python oracle.py evaluate cases.bin cases.json native.bin report.json
```
Restore source and verified previous binary afterwards; do not publish or ship the diagnostic class. Output f64 binary preserves native NaN/Inf, no JSON coercion. Navigation probe source and generator also included, run headless with actual NavigationServer, engine source unchanged.

**Recommendation:** bounded explicit offline scalar/feature-uncertainty API using exact or conservatively outward interval bounds; no automatic closest-feature assertion on thin or degenerate triangles. Do not alter Face3/native navigation/physics defaults without independent correctness and performance tests in actual workloads. No private assets or topology in this artifact.
