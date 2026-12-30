# SMAA corner pattern: suppress exactly zero-weight endpoint reads

**Review-only, low-priority performance experiment, native GPU HOLD.** Pinned `80acbce3de5f80060be41e9946275293a84d410a`. No changed antialiasing math, quality, PC, renderer or defaults.

## Actual active source
* [effects/smaa_weight_calculation.glsl L290–319](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/shaders/effects/smaa_weight_calculation.glsl#L290-L319), blob b92ea29402c3fb2524ebf0dee268e32d76772d2c. Both horizontal and vertical corner helpers determine nearer edge endpoint via step(d.xy,d.yx), then four explicit LOD0 edge texture samples at fixed offsets, subtract weighted values from factors initially1. Source actual distance from horizontal/vertical search rounded abs FMA in main L322–377; diagonal path may bypass corner helper, no changes.
* [smaa.cpp L71–88, L156–157](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/effects/smaa.cpp#L71-L88), blob e016b09de3aa7a6270b2172a02f00c0ae47e7f37. Weight pass stencil-filtered edges, texture RG8_UNORM; L189–209 linear clamp edge sampler. Valid sample finite [0,1]. [renderer_scene_render_rd.cpp L819–858](https://github.com/kasherdata/Mathdot/blob/80acbce3de5f80060be41e9946275293a84d410a/servers/rendering/renderer_rd/renderer_scene_render_rd.cpp#L819-L858) actual SMAA enabled-mode calls. No impact for SMAA off.
* Original public [SMAA authors' page](https://iryoku.com/smaa/), [2012 SMAA paper §sharp geometric features](https://graphics.unizar.es/papers/SMAA-Enhanced-Subpixel-Morphological-Antialiasing.pdf#page=5) introduces two-pixel crossing edge corner treatment so genuine corners remain sharp. We do not alter pattern classification, corner rounding, diagonal detection or final weights.

## Exact finite arithmetic reduction

Source corner rounding norm=.25, so rounding weights r=(.75*step(d.xy,d.yx))/sum(step). For finite distances dx≠dy, exactly one step is1, the other0, thus r=(.75,0) or (0,.75). For tie r=(.375,.375), both endpoints required. Every edge sample finite nonnegative ≤1; factors remain [0.25,1], so subtracting zero is exact under ordinary F32 multiplication/subtraction or fused multiply subtraction. Skip the two reads weighted by exact zero only. Keep same factors, step/tie tests, same nonzero multiplications and subtraction order per component, clamp, final weights multiplication. Signed-zero area weights remain multiplied by the same positive factor. No altered UV, offsets, LOD, filter, wrap, edge count, antialiasing threshold or sample distances. Candidate code only adds two independent endpoint guards in each helper; do not combine offsets dynamically by adding normalized coordinates (could alter texture sampler precision). No nonfinite or invalid-coordinate claim.

Actual dynamic per-corner read count 4→2 where unequal, 4→4 on ties. Static shader still has four call sites because both required in tie/mixed lanes.

## Host exhaustive arithmetic & coherence

Run `node witness.mjs`: all 65² nonnegative rounded integer distance pairs (0–64 source search cap proxy), Cartesian product of five finite edge values [0,1/255,.25,.75,1] across four samples, two F32 separate/fused subtraction models. 5,281,250 cases. Additional 200,000 random finite sampled edge/area values, ties, zero/signed-zero weights, both arithmetic models. Total 5,481,250 cases and 10,962,500 output components; zero bit/signed-zero mismatches. Arithmetic-only helper, H/V share formula; actual sampling unchanged rather than simulated. Full `results.json`.

Synthetic line motifs with cap64 search-distance proxy (not actual search/diagonal classifier) in 512×64 image, stencil-active helper lanes only. 8×4 neighboring-pixel block estimates any-active subgroup sample issue, not actual GPU subgroup arrangement. Logical helper taps and any-active block reduction:

| pattern | logical reduction | block proxy |
|---|---:|---:|
| 3-pixel lines |33.33%|0%|
| 23-pixel lines |47.87%|35.94%|
| 83-pixel lines |49.38%|45.31%|
| long capped line512 |12.5%|12.5%|
| mixed variable lengths |49.52%|3.32%|
| all ties / singleton edges |0%|0%|

Mixed endpoints across a wave may issue both pairs despite per-lane savings. Long lines exceed search cap and may tie for interior, no savings there. These are controlled strata, not observed scene incidence. Actual stencil, edge/diagonal traffic and texture cache determine useful admission. Likely small fraction of overall render.

## Actual offline full fragment compile

`python3 compile.py` reads exact source blob, extracts complete native fragment section and replaces only two helper bodies. Both native and candidate compile with shaderc opt0/2. At opt2 static explicit-LOD sample ops 35→35, conditional branches31→35, module bytes16464→16936, static multiply/subtract counts unchanged. Runtime helper branch paths differ. This is full weight fragment compile, not production pipeline or GPU ISA. The branch overhead/texture cache may outweigh savings.

Native acceptance if actual SMAA timing merits it: compare same RG8 edge texture, sampler, weights target bytes and final AA image across real architecture edges, corners, long/short lines, diagonals/bypass, cap ties, noisy texture, thin foliage and camera motion; odd/even resolution, texture precision, same stencil coverage. Instrument real eligible corner-helper invocation frequency and endpoint branch coherence, compare warm GPU weight-pass and total SMAA timestamps, actual shader ISA/texture instructions and register pressure. Drop if negligible or branches regress. No need to prioritize over larger graphics work. No actual GPU execution, image or FPS claim.
