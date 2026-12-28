# Native UV-weighted LOD candidate validation — HOLD

2026-12-28 UTC, exact hardened review `7cfda0893e43793ee4565c91e23ddafbd77cc1fc`, all six changed blobs verified, native Windows build46.09s SHA256 `A4222B28559DE24FE0709F4F6E706EC539DAB695B5854E8F7B2E57D9288F607B`. Source used disposable prior engine; no clean main build claim. Candidate intentionally **not merged**. Native exact fixture 2139 checks0 failures, 14 expected invalid input/weight/pose/extent errors, verified normal/UV lengths, second invalid surface preservation, actual nonvacuous seams, morph and 4/8 bone fallback, missing channel parity and cache rebuild. Existing shadow guard source only, not script-bound; no cross-import guarantee. 
Native planar overlay audit across 5 families, weights .01,.1,1,4,16 and UV2 weights .1,1,4, all recorded LODs. 106 matched triangle-count pairs (max/RMS texel error classification using 1e-6 tolerance): 67 Pareto better, 20 equal, 9 both worse, 10 mixed; 6 count mismatches excluded. Weight1/4 often improve localized/smooth/diagonal, highfreq coarsest worse, .01 especially mixed. Weight16 tested matched14 better/4 equal but 2 mismatched counts, not a global best setting. Full numeric result summary in weighted_audit_summary.json. Numerical planar chart overlay not arbitrary 3D or screen-space proof, LOD sizes differ.
Native actual GPU **matched triangle count**, generated two 1024² textures, 24 512² captures of full, ordinary and weighted LOD at fixed camera, unshaded material. Image RMS codes versus full:

| Scene / LOD triangles / weight | checker old → weighted | smooth texture old → weighted |
|---|---:|---:|
| localized /512/1 | 11.927→2.592 | 1.754→.334 |
| smooth /256/4 | 57.775→15.044 | 12.213→1.832 |
| high frequency /128/1 | 94.216→97.179 | 32.284→35.487 |
| diagonal /128/1 | 54.941→.230 | 11.514→.111 |

Real Radeon Vulkan Forward+, no errors, no interpolation timing claim. Actual visual regression exists for high frequency, so preserve ordinary default and **do not promote** weighted engine API as unguarded universal improvement. Offline exact hybrid selector can only replace a verified planar authored LOD under strict same-count/UV/transition metrics, not generic material guarantee. Engine review build/source preserved separately then local source correctly restored; no engine main change. Reproduction requires exact review branch native test_uv_lods.gd dump, node parent audit_native.mjs, synthetic render_metrics.py prepare, render_probe.gd, render_metrics.py analyze in disposable project containing weighted-dump.json. All inputs synthetic; no asset access.
