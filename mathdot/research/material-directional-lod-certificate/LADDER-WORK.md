# Equal sampled-image quality geometry-work ladder

This follow-up addresses **GPU-bound** workloads: lower index/triangle and unique-vertex work at the same sampled texture/screen quality, rather than claiming a CPU optimization. It extends the preceding strict planar directional-material domain. It does not measure GPU time, pixel overdraw, shader cost or real game eligibility.

Held-out phases3–8, 54 nonaffine plane/stripe cases. Same exact vendored meshoptimizer, same normals and source flags, five normal/UV/directional modes. Instead of chained half steps, **every mode independently simplifies the original mesh** at 13 target triangle counts: 1024,896,768,640,512,448,384,320,256,224,192,160,128. This changes the baseline deliberately to a stronger conventional direct ladder, not literal native chained Godot importer. 3,510 rows, three software-rendered orthographic views with 2×2 sample filtering, no actual GPU. Output SHA256 `428f0658c0b0b36be5179e9e305c3d37afef4b9b5b7214e3aa8eccce1ea9f872` (no timings). Compile `ladder.cpp` same way as witness. `python ladder-summary.py` compares rows.

For each baseline case at target, choose the coarsest tested directional LOD whose **screen RMSE and texture RMSE both do not exceed** the baseline, silhouette mismatch does not increase, common covered sample count identical, and triangle count does not increase; else keep baseline. This is offline hindsight oracle using all three sampled views, NOT a deployable runtime selector. No hard claim on untested viewpoints.

| Direct standard normal weights target | fewer-triangle cases /54 | aggregate triangle reduction | unique referenced vertex reduction |
|---:|---:|---:|---:|
|1024|54|36.57%|32.45%|
|512|53|24.07%|19.20%|
|256|53|16.20%|10.75%|

A much stronger conventional baseline picks the best-rendered (minimum screen RMSE) of **normal, UV1, UV4, UV8** direct methods at that target independently per case. Then compare directional ladder under BOTH screen AND texture criteria above, preserving silhouette and same coverage:
| Best of four at fixed target | fewer-triangle cases /54 | fallback | aggregate triangle reduction | unique referenced vertex reduction |
|---:|---:|---:|---:|---:|
|1024|21|1|5.56%|4.93%|
|512|41|0|11.11%|8.86%|
|256|21|0|4.86%|3.22%|

This measured work reduction includes same sampled plane coverage: base/reference and candidate have identical foreground pixel masks at the tested views. No evidence of reducing material shading samples; actual fragment/helper invocations may change with triangle boundaries; only lower index count, unique referenced vertices (not actual post-transform cache misses) and triangle setup work are supported. Since user's actual game is GPU-bound, this may matter in dense scenes if geometry/index bandwidth or primitive setup is limiting; if shader/pixel cost dominates, no FPS gain should be promised.

## Proposed bounded offline selector for real benchmark

Generate candidate ladder offline only on eligible planar static directional-albedo surfaces, evaluate exact overlay appearance bound and unchanged geometry/normal coverage. Use authored material derivative bounds including both UV axes, all applicable texture sampling behavior, and texture revision. Reuse existing shader/geometry fallback whenever alias/UV/mip/override/material eligibility uncertain. Select lowest triangle-cost candidate meeting explicit visual quality threshold using offline validated comparisons, calibrate separate material LOD error metadata; do not blindly feed heavier attribute error into geometry threshold because it increases triangles at near views (README table).

Benchmark actual stylized scenery on matched native build with same camera/geometry and material settings. Report eligibility and wall-clock GPU main/depth/shadow pass time at equal visual quality, submitted triangles, vertex and fragment invocations / cache counters if available, frame p50/p95, identical no-occlusion baseline and visual silhouettes. Hold if low eligible fraction or GPU time unchanged; texture direction specialization only when its actual geometry cost saving outweighs material/metadata complexity. Actual renderer/PC not tested in this research.
